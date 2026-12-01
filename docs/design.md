# Gym Manager — v1 Design

Status: **Draft, awaiting approval** · 2026-12-01

## 1. Goal

Replace the coaches' WhatsApp coordination with something just as fast:

1. **Schedule + cover requests:** post "need a cover"; any coach claims it, first come first served. The schedule always shows who is actually teaching.
2. **Monthly theme + class logs:** an admin sets the theme; coaches log what they taught in under a minute.
3. **Auth:** coach and admin roles from day one.

Out of scope for v1: students, promotion readiness, MCP server, gym maintenance.

## 2. Stack

| Layer | Choice | Why |
|---|---|---|
| Frontend | React + TypeScript + Vite, `vite-plugin-pwa` | Installable PWA with a service worker (needed for web push). The most portfolio-legible frontend choice. |
| Hosting (FE) | S3 + CloudFront (+ ACM cert, Route 53) | Standard AWS static hosting; costs about nothing at this scale. |
| API | Python 3.13, FastAPI + Mangum on **Lambda**, **API Gateway HTTP API** | Your strongest language. Lambda + HTTP API is the core AWS serverless skill set. |
| DB | **RDS Postgres** (`db.t4g.micro`, single-AZ), SQLAlchemy 2.0 + Alembic | The data is relational, and later features (promotion readiness, "who's teaching Tuesday?") are query-heavy. Your Postgres expertise lets the learning budget go to AWS. |
| Async | SQS → sender Lambda | Push fan-out happens off the request path, with retries and a DLQ. |
| Auth | **Cognito** user pool, groups `admin` / `coach` | Your stated goal. The HTTP API's JWT authorizer validates tokens with no code. |
| Networking | VPC, private subnets for Lambda + RDS, **fck-nat** instance (t4g.nano) for egress | Lambdas need outbound access for web push and AWS APIs. A managed NAT Gateway costs ~$32/mo; fck-nat costs ~$3. |
| IaC | **AWS CDK (Python)** | IaC in a language you know. CDK is the AWS-native choice. |
| CI/CD | GitHub Actions, OIDC → IAM role | No long-lived AWS keys. |
| Tooling | `uv`, `ruff`, `pyright`, `pytest` + testcontainers Postgres | |

**Alternative considered: DynamoDB instead of RDS.** A conditional write handles the claim well. With no VPC, no NAT and no DB instance, the whole thing runs for about $1/mo. I'd still pick Postgres because of the relational data and future analytics. The cost of that choice is VPC/NAT complexity, which is itself good AWS learning. This is the decision most worth pushing back on.

**Est. cost:** about $5/mo during the RDS free-tier year, then about $20–25/mo. RDS is ~$15 including storage. The NAT instance plus its public IPv4 is ~$7. Everything else rounds to $0 at ~10 users. Cognito is free under 10k MAU.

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
                 claimed_by NULL, claimed_at NULL, share_token UNIQUE, created_at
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
Coach A: POST /sessions/{id}/cover-requests      → row status=open, share_token
         → enqueue "cover.created" → push to all active coaches except A
         → UI offers "Copy for WhatsApp":
           "🥋 Cover needed: Tue 3 Dec 6:00pm Fundamentals (Gi) — https://<app>/c/<token>"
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
- **Share link** `/c/<token>` opens the app on that request. Logged-out users go through login first. The WhatsApp text carries the details, so there's no Open Graph preview in v1.

## 5. Monthly theme + class logs

- An admin sets a theme per program per month on a simple form.
- **Log in under a minute:** the "Log class" button appears on your sessions from the start time until 48h after. It opens with the session, program and theme prefilled. The form is one `techniques` textarea plus optional notes. It submits optimistically.
- **Cover context:** the claim screen and the session page show this month's theme and the last 3 logs for that program, so the covering coach knows where the class is in the theme.

## 6. Auth & roles

- Cognito user pool. **Self-signup is disabled.** Admins invite coaches through `AdminCreateUser` from an in-app admin screen.
- Sign-in uses **passkeys, with email OTP as the fallback** (Cognito Essentials tier). Nobody types a password on a phone mid-class. Refresh token validity is 90 days, so in practice you stay logged in.
- Groups are `admin` and `coach`; an admin is also a coach. The `cognito:groups` claim in the ID/access token drives authorization.
- API Gateway's JWT authorizer rejects bad tokens. A FastAPI dependency resolves `sub` → `coach` row and enforces roles (`require_admin`).
- A post-confirmation trigger (or first-login upsert) creates the `coach` row.
- Students will be added later as a third group with no schema change to auth.

## 7. Notifications

- **Web Push with VAPID.** The keys live in SSM Parameter Store (SecureString). The service worker subscribes after the user taps "Enable notifications". The browser requires a user gesture for this.
- Events: `cover.created` goes to all active coaches except the requester. `cover.claimed` goes to the requester ("Ana is covering your Tue 6pm"). `cover.reopened` goes to everyone.
- The API commits, then sends a message to SQS. A sender Lambda uses `pywebpush` to fan out. A `404/410` from the push service deletes that subscription. Failures retry, then go to a DLQ.
- **iOS caveat:** web push works on iOS 16.4+ **only when the PWA is installed to the home screen.** Onboarding needs an "Add to Home Screen" step for iPhone users.
- **Known gap:** if SQS is unreachable right after commit, a notification is lost (it's logged). A transactional outbox would close that gap. I'm deferring it as a deliberate, documented trade-off.

## 8. Deploy & CI/CD

**CDK stacks:** `Network` (VPC, fck-nat) · `Data` (RDS, DB secret) · `Auth` (Cognito) · `Api` (HTTP API, Lambdas, SQS, EventBridge schedule) · `Web` (S3, CloudFront, cert, DNS).

**Migrations:** the DB is private, so Alembic runs inside a `migrate` Lambda. CI invokes it after deploying `Api` and before shifting traffic.

**Environments:** a single `prod` AWS account/env, plus local dev via `docker compose` (Postgres) and `uvicorn`. Local auth uses a stub JWT. A second `dev` env would double the RDS cost; it can be added later as a CDK stage.

**GitHub Actions:**
- **PR:** ruff, pyright, pytest (testcontainers Postgres, including the concurrent-claim test), frontend lint/typecheck/test/build, `cdk synth`, and `cdk diff` posted as a PR comment.
- **main:** the same checks, then `cdk deploy --all`, then invoke `migrate`, then upload frontend assets to S3 and invalidate CloudFront.
- Auth to AWS uses GitHub OIDC → a deploy role scoped to the CDK bootstrap roles.

## 9. Repo layout

```
backend/    FastAPI app, domain, Alembic, tests
frontend/   React PWA
infra/      CDK app (Python)
docs/       this doc + ADRs
.github/workflows/
```

## 10. Open questions

1. **Programs:** are themes per program (Gi / No-Gi / Kids), or one gym-wide theme? *(The design assumes per program.)*
2. **Release a claim:** can a claimer release a cover after claiming it, and if so, until how close to class?
3. **Cover requests:** do they ever target a specific coach ("can Ana cover?"), or are they always open to everyone? *(The design assumes always open.)*
4. **Domain:** do you have one? CloudFront plus ACM wants one for a clean PWA install.
5. **DynamoDB vs RDS:** are you OK with the ~$20/mo after year one, or do you want the near-free DynamoDB route?
