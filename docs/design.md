# Gym Manager — v1 Design

Status: **Draft, awaiting approval** · 2026-12-01

## 1. Goal

Give coaches a coordination tool that's as fast as sending a message:

1. **Schedule + cover requests:** post "need a cover"; any coach claims it, first come first served. The schedule always shows who is actually teaching.
2. **Monthly theme + class logs:** an admin sets the theme; coaches log what they taught in under a minute.
3. **Auth:** coach and admin roles from day one.

Out of scope for v1: students, promotion readiness, MCP server, gym maintenance, any WhatsApp integration or share links.

## 2. Stack

| Layer | Choice | Why |
|---|---|---|
**Constraint: keep it cheap, with a hard ceiling of $30/month.** Free tiers come first. A paid resource is fine when it buys something specific, and its monthly cost is written down next to it.

| Layer | Choice | Why |
|---|---|---|
| Frontend | React + TypeScript, **client-side SPA** built with Vite, `vite-plugin-pwa` | Everything is behind login, so SSR buys nothing and would add a Node server to host. The SPA builds to static files, and service workers (needed for push) are simplest here. |
| FE libraries | React Router, **TanStack Query**, Tailwind + shadcn/ui, Vitest + Playwright | TanStack Query handles caching and optimistic updates, which is what makes the app feel instant. |
| API contract | **REST**, with a TS client generated from FastAPI's OpenAPI spec (`@hey-api/openapi-ts`) | Typed end to end without a GraphQL layer. A breaking backend change fails the frontend build in CI. |
| API | Python 3.15, FastAPI on **Lambda as a container image** (ECR), via the Lambda Web Adapter, exposed via a **Function URL behind CloudFront** | No API Gateway, which isn't always free. The SPA and API share one origin (`/api/*`), so there's no CORS. |
| DB | **Neon** Postgres (free plan), SQLAlchemy 2.0 + Alembic | Real Postgres that's free with no time limit. It scales to zero after 5 minutes idle and wakes in a few hundred ms. Use the pooled connection string and `NullPool` in Lambda. Pick the AWS region closest to the gym and run Lambda in the same region. |
| Async | SQS → sender Lambda; EventBridge Scheduler for daily jobs | Push fan-out happens off the request path, with retries and a DLQ. |
| Auth | **Cognito** user pool (Essentials tier), groups `admin` / `coach` | Free up to 10k MAU, permanently. |
| Config/secrets | SSM Parameter Store (SecureString) | Free, where Secrets Manager costs $0.40 per secret per month. |
| Email | SES (for Cognito invites and email OTP) | About $0.10 per 1,000 emails, effectively $0. |
| Networking | **No VPC.** Lambdas run in the default Lambda network with internet egress. | Neon is reached over TLS. This avoids NAT costs and the hardest early AWS topic. |
| IaC | **Terraform** (AWS provider), with state in S3 using native locking (`use_lockfile`) | Prior Terraform experience on GCP means the learning goes into AWS resources, not a new IaC tool. It's also portable on a résumé. State storage costs fractions of a cent. |
| CI/CD | GitHub Actions (public repo, so it's free), OIDC → IAM role | No long-lived AWS keys. |
| Tooling | `uv`, `ruff`, `pyrefly`, `pytest` + testcontainers Postgres, `docker compose` for local dev | |

**Decisions and alternatives considered:**
- **REST over GraphQL.** It's FastAPI's native model. One client with ~10 screens doesn't need GraphQL's flexibility. Per-route auth and logging are simpler.
- **Neon over RDS.** The smallest RDS option (`db.t4g.micro` + 20 GB) is about $14/mo on-demand, or about $8–10/mo with reserved instances. A private VPC adds about $4–7/mo for NAT or endpoints. The AWS Free plan only covers 6 months.
- **Neon over Aurora Serverless v2.** Aurora isn't $0, takes ~15 s to resume from pause, and needs a VPC or the Data API.
- **Neon over Aurora DSQL.** DSQL has a free tier, but it's only partly Postgres-compatible: no foreign keys, limited DDL, and optimistic concurrency.
- **Neon over self-hosted Postgres on EC2.** That's about $11/mo plus the ops work.
- **Neon over DynamoDB.** DynamoDB is free, but it gives up relational modeling and SQLAlchemy.
- **Container images over zip packages.** Local dev and prod run the same image, so there's no cross-compiling native deps for Lambda. The cost is ECR storage at a few cents per month: the one deliberate exception to $0. Lambda can only pull from a private ECR repo in the same region, so GHCR or ECR Public aren't options.
- **Terraform over CDK.** It builds on existing experience, so the new learning is AWS itself.
- *Possible later demo:* an RDS + VPC Terraform module, deployed briefly and then torn down, documented in an ADR.

**Est. cost:** about $0.05/mo. That's ECR storage for ~2 images at ~200 MB each ($0.10/GB-month), which may be covered by ECR's 500 MB first-year allowance, plus occasional cents for SES. AWS Budgets alerts at $5 (unexpected spend) and $25 (near the ceiling) are set up on day one.

## 3. Data model

All times are `timestamptz`. The gym timezone is config (e.g. `America/Los_Angeles`).

```
coach            id uuid PK, cognito_sub UNIQUE, display_name, email, active bool
program          id, name                        -- "Adult Gi", "No-Gi", "Kids"
class_template   id, program_id, title, weekday, start_time, duration_min,
                 default_coach_id, active_from, active_to        -- the recurring weekly slot
class_session    id, template_id NULL, program_id, starts_at, ends_at,
                 assigned_coach_id,              -- source of truth for "who's teaching"
                 status (scheduled|cancelled),
                 UNIQUE (template_id, starts_at)
cover_request    id, session_id, requested_by, note, status (open|claimed|cancelled),
                 claimed_by NULL, claimed_at NULL, created_at
                 -- partial unique: one live request per session
                 UNIQUE (session_id) WHERE status IN ('open','claimed')
monthly_theme    id, program_id, month (date, 1st of month), title, description,
                 UNIQUE (program_id, month)
class_log        id, session_id UNIQUE, coach_id, techniques text, notes text, created_at
push_subscription id, coach_id, endpoint UNIQUE, p256dh, auth, created_at, last_ok_at
```

- **Sessions are materialized** from templates on a rolling 8-week window. A daily EventBridge-scheduled Lambda does this, and it's idempotent through the unique constraint. This gives covers and logs a real row to point at, and one-off changes (holiday cancellations, extra seminars) are plain row edits.
- `class_log.theme` is derived from `session.program_id` + month, so it isn't stored.

## 4. Cover-claim flow

```
Coach A: POST /sessions/{id}/cover-requests      → row status=open
         → enqueue "cover.created" → push to all active coaches except A
           (tapping the notification opens the request in the app)
Coach B: POST /cover-requests/{id}/claim
```

The claim is one transaction:

```sql
UPDATE cover_request
   SET status = 'claimed', claimed_by = :me, claimed_at = now()
 WHERE id = :id AND status = 'open' AND requested_by <> :me
RETURNING session_id;
-- 0 rows → 409 Conflict, response includes who claimed it
UPDATE class_session SET assigned_coach_id = :me WHERE id = :session_id;
```

**Why this is atomic:** under READ COMMITTED, a second concurrent `UPDATE` blocks on the row lock. When the first transaction commits, Postgres re-checks the `WHERE` against the new row version, sees `status = 'claimed'`, and updates 0 rows. No `SELECT … FOR UPDATE` or serializable isolation is needed. A test fires N concurrent claims and asserts exactly one winner.

Other rules:
- **Requester cancels** an open request: status → `cancelled`.
- **Claimer releases** a claimed request: status → `open`, `assigned_coach_id` → back to the requester, and everyone is re-notified. *(See open question 2.)*
- **Admins** can reassign any session directly.
- Claiming a session that has already started → 409.

## 5. Monthly theme + class logs

- An admin sets a theme per program per month on a simple form.
- **Log in under a minute:** the "Log class" button appears on your sessions from the start time until 48h after. It opens with the session, program and theme prefilled. The form is one `techniques` textarea plus optional notes. It submits optimistically.
- **Cover context:** the claim screen and the session page show this month's theme and the last 3 logs for that program, so the covering coach knows where the class is in the theme.

## 6. Auth & roles

- Cognito user pool. **Self-signup is disabled.** Admins invite coaches through `AdminCreateUser` from an in-app admin screen.
- Sign-in uses **passkeys, with email OTP as the fallback** (Cognito Essentials tier). Nobody types a password on a phone mid-class. Refresh token validity is 90 days, so in practice you stay logged in.
- Groups are `admin` and `coach`; an admin is also a coach. The `cognito:groups` claim in the ID/access token drives authorization.
- A FastAPI dependency verifies the Cognito access token: signature checked against the pool's JWKS (cached), plus `iss`, `token_use` and `client_id`. It then resolves `sub` → `coach` row and enforces roles (`require_admin`).
- A post-confirmation trigger (or first-login upsert) creates the `coach` row.
- Students will be added later as a third group with no schema change to auth.

## 7. Notifications

- **Web Push with VAPID.** The keys live in SSM Parameter Store (SecureString). The service worker subscribes after the user taps "Enable notifications". The browser requires a user gesture for this.
- Events: `cover.created` goes to all active coaches except the requester. `cover.claimed` goes to the requester ("Ana is covering your Tue 6pm"). `cover.reopened` goes to everyone.
- The API commits, then sends a message to SQS. A sender Lambda uses `pywebpush` to fan out. A `404/410` from the push service deletes that subscription. Failures retry, then go to a DLQ.
- **iOS caveat:** web push works on iOS 16.4+ **only when the PWA is installed to the home screen.** Onboarding needs an "Add to Home Screen" step for iPhone users.
- **Known gap:** if SQS is unreachable right after commit, a notification is lost (it's logged). A transactional outbox would close that gap. I'm deferring it as a deliberate, documented trade-off.

## 8. Deploy & CI/CD

**Terraform layout:** a one-time `bootstrap/` root, applied by hand, creates the state bucket and the GitHub OIDC deploy role. The main `envs/prod` root composes modules `auth`, `api` and `web`.

**Lambda packaging: one container image** (`backend/Dockerfile`), built for arm64 and pushed to a private ECR repo tagged with the git SHA:
- The base is `python:3.15-slim` plus the **Lambda Web Adapter** extension. The API Lambda runs plain `uvicorn`, exactly as locally, and the adapter turns Function URL events into HTTP requests. There's no Mangum and no Lambda-specific code path for the API.
- The **worker Lambdas** (push sender, session materializer) use the same image with a different command: Lambda's runtime interface client (`awslambdaric`) calls a normal handler function. One image means one build and one set of dependencies.
- Local dev uses `docker compose` to run the same image against local Postgres, alongside the faster `make api` hot-reload loop.
- An ECR lifecycle policy keeps the last 3 images. Terraform sets each function's `image_uri` to the SHA tag, so one `terraform apply` ships infra and code together.

**AWS resources (by module):**
- **Auth:** Cognito user pool, app client, groups, SES identity.
- **Api:** ECR repository + lifecycle policy, API Lambda + Function URL, sender Lambda, SQS queue + DLQ, the session-materializer Lambda on an EventBridge Scheduler, SSM parameters.
- **Web:** private S3 bucket, plus CloudFront with two behaviors: default → S3, `/api/*` → Function URL. It's served on the free `*.cloudfront.net` domain; a custom domain can come later.

**Function URL auth:** `AuthType NONE`, and the app verifies the JWT on every request. CloudFront adds a secret header that the app checks, so direct hits on the Function URL are rejected. This avoids an awkward catch with CloudFront's signed access to Lambda (OAC): it would make the SPA compute a body hash on every POST and PUT.

**Database:** one Neon project with a `main` branch for prod. The connection string lives in SSM. Migrations run with Alembic **straight from CI**: Neon is reachable over the internet, so no migration Lambda is needed. A step before deploy runs `alembic upgrade head`, and migrations must stay backward-compatible with the running code (expand/contract). Migrations don't hardcode `down_revision`: [alembic-git-revisions](https://github.com/Mergifyio/alembic-git-revisions) chains them in git commit order after a static `0000_baseline`, so parallel branches (or parallel agents) never create multiple heads. Every job that runs Alembic needs a full-history checkout (`fetch-depth: 0`).

**Environments:** a single `prod` env, plus local dev via `docker compose` (Postgres) and `uvicorn`. Local auth uses a stub JWT. A `dev` env is nearly free to add later, using a second Neon branch and an `envs/dev` Terraform root.

**GitHub Actions:**
- **PR:** ruff, pyrefly, pytest (testcontainers Postgres, including the concurrent-claim test), a check that the generated TS client is up to date, frontend lint/typecheck/test/build, and an IaC plan/diff posted as a PR comment.
- **main:** the same checks, then build and push the image to ECR, then `alembic upgrade head`, then `terraform apply` with the new image tag, then upload frontend assets to S3 and invalidate CloudFront.
- Auth to AWS uses GitHub OIDC → a deploy role. Neon credentials live in GitHub Actions secrets.

**Day-one AWS account setup:** MFA on root, an IAM Identity Center user for daily use, AWS Budgets alerts at $5 and $25, and a decision on staying on the Free plan or upgrading to Paid. The Free plan suspends the account after 6 months.

## 9. Repo layout

```
backend/    FastAPI app, domain, Alembic, tests
frontend/   React PWA
infra/      Terraform: bootstrap/, modules/, envs/prod/
docs/       this doc + ADRs
.github/workflows/
```

## 10. Open questions

1. **Programs:** are themes per program (Gi / No-Gi / Kids), or one gym-wide theme? *(The design assumes per program.)*
2. **Release a claim:** can a claimer release a cover after claiming it, and if so, until how close to class?
3. **Cover requests:** do they ever target a specific coach ("can Ana cover?"), or are they always open to everyone? *(The design assumes always open.)*
4. **Custom domain:** buy one later? It costs ~$12/yr plus $0.50/mo for Route 53, or use a free DNS provider instead.
