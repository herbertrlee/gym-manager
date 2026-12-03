---
name: issue
description: Pick up a GitHub issue by number and carry it through to a ready-to-review PR. Reads the issue, branches, implements with tests, verifies the acceptance criteria, runs `make check`, pushes (verified), opens a PR that closes the issue, and confirms CI on the pushed commit. Invoke as `/issue <number>`. Also use to continue an issue that already has a branch or PR (e.g. to address review feedback).
argument-hint: <issue-number>
---

# Work an issue end to end

Issue: **#$ARGUMENTS**

Invoking `/issue <n>` authorizes you to assign yourself, comment on the issue, push a branch and open a PR for it. It does **not** authorize merging, force-pushing, or touching AWS or Neon. Ask for those.

Follow the steps in order. If a step fails, stop and report it. Never skip a step to "get it green".

## 1. Load and vet the issue

```sh
gh issue view $ARGUMENTS --comments
gh pr list --state open --search "$ARGUMENTS in:body"
```

- If no issue number was given, or the issue is closed, stop and ask.
- **Existing work:** if an open PR or branch for this issue exists, continue on that branch (`git switch <branch> && git pull`) instead of starting over, and read any review comments (`gh pr view <n> --comments`).
- **Blocked:** if a `Blocked by #N` issue is still open, stop and report it. Don't work around a dependency.
- **Too vague to act on:** if it's missing a goal or acceptance criteria, propose a rewrite (using the `new-issue` structure) and ask. Don't guess at product behavior.

## 2. Claim it and set up a branch

Agents usually run in parallel, each in its own long-lived worktree (`claude-01`, `claude-02`, …; see `/reset-worktree`).

- **Clean tree:** if `git status --porcelain` shows changes, stop and ask. Don't mix this issue into someone else's work. In an agent worktree, suggest running `/reset-worktree` first.
- **Not already taken:** `git worktree list` shows every local branch in use. If a branch for this issue (`*/$ARGUMENTS-*`) is checked out in another worktree, another agent is on it: stop and report.
- Branch from the latest `origin/main` (not local `main`, which may be checked out in another worktree):
  ```sh
  git fetch origin
  git switch --no-track -c <type>/$ARGUMENTS-<short-slug> origin/main   # type: feat | fix | chore | docs | refactor
  ```
- Claim the issue on GitHub: `gh issue edit $ARGUMENTS --add-assignee @me`.

## 3. Plan

- Read what the issue points to: the `docs/design.md` sections, the referenced files, and `CLAUDE.md` conventions.
- Turn the acceptance criteria into your checklist. Each criterion must end up demonstrably met.
- If the criteria conflict with the code or the design doc, or need a product decision, ask the user once, with a suggested default. Otherwise proceed without asking.

## 4. Implement

- Stay inside the issue's **Scope**. Anything else you find (bugs, refactors, ideas) goes in your final report as a proposed new issue. Don't fold it into this PR.
- Follow `CLAUDE.md`:
  - `StrEnum` for value sets
  - routes under `/api`
  - the frontend uses only the generated client
  - new commands go in the Typer CLI
  - don't add tooling before it's needed
- Write tests alongside the code, covering the new behavior and the edge cases the issue names.
- If you changed the API, run `make openapi`.
- If a decision in `docs/design.md` changed, update it.
- Commit in logical steps. Each message gets an imperative subject (72 chars or fewer), a short "why" body, and the attribution trailer the session provides, if it provides one. Stage specific paths and check `git status --short` for strays.

## 5. Verify

```sh
make check
```

- `make check` must pass. Fix causes: don't weaken lint or type rules, and don't skip tests.
- Go through every acceptance criterion and confirm it's met, by running the code or a test where possible, not by assumption. If one can't be met, stop and explain why.

## 6. Push and open the PR

```sh
git push -u origin <branch>      # leave the output visible: never 2>/dev/null
git fetch origin && git log -1 --format=%h origin/<branch>
```

The remote SHA must equal your local `HEAD`. If it doesn't, the push failed: say so.

Then `gh pr create --base main` with a body file containing:
- `Closes #$ARGUMENTS`
- `## Summary`: what changed and why, as bullets
- `## Acceptance criteria`: the issue's checklist, each item ticked, with a note on how it was verified
- `## Test plan`: what you ran, plus `- [ ] CI is green`
- `## Follow-ups`: proposed new issues, if any
- the PR attribution line the session provides, if any

If you're continuing an existing PR, push to its branch and update the description if the change in scope warrants it.

## 7. Confirm CI on the pushed commit

```sh
gh pr checks <pr> --watch --interval 10
gh run list --branch <branch> --limit 1 --json headSha,conclusion --jq '.[0]'
```

Report CI as passing only if `headSha` matches the commit you pushed and every check passed. On failure, read the log with `gh run view <run-id> --log-failed`, fix the cause, and go back to step 5.

## 8. Report

Tell the user:
- the PR URL and the final commit SHA
- the CI result, and which commit it ran on
- the status of each acceptance criterion
- any decisions you made that the issue left open
- proposed follow-up issues; offer to create them with `new-issue`

Don't merge. Merging is the user's call.
