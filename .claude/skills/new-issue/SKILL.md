---
name: new-issue
description: Turn a high-level request ("I want coaches to be able to cancel a cover request") into a well-scoped GitHub issue that another agent can pick up and finish without extra context. Use when the user wants to create, file, draft or plan an issue or task, or says "make an issue for…" or "add to the backlog".
---

# Create an agent-ready issue

The user describes work at a high level. Your job is to produce a GitHub issue that is **self-contained**: an agent starting cold, with only the repo and the issue, must be able to understand the goal, do the work in one PR, and know when it's done. Don't write code in this skill.

## 1. Understand the request

- Restate the goal in one sentence to yourself: what changes for the user, or for the codebase?
- Read the relevant context before drafting:
  - `docs/design.md`: data model, flows, decisions and open questions
  - `CLAUDE.md`: conventions
  - the code the change would touch (search for the relevant modules, models, endpoints and screens)
- Check for duplicates or related work: `gh issue list --state all --search "<keywords>"`. If a matching issue exists, tell the user instead of creating a new one.

## 2. Resolve ambiguity, briefly

- If a product decision is genuinely open (behavior, permissions, edge cases the user cares about), ask the user. Bundle all your questions into one message, and suggest a default for each.
- Don't ask about things the design doc, the code or the conventions already answer. Decide those and note them in the issue.
- If something is unresolved but minor, record it under **Open questions** instead of blocking on it.

## 3. Size it

- **One issue is one PR.** If the work needs more than one PR, or mixes unrelated concerns (e.g. infra plus a feature), propose splitting it into several issues, with dependencies noted (`Blocked by #N`).
- Respect "don't add tooling before it's needed": leave out speculative extras. Mention them as possible follow-ups instead.

## 4. Draft the issue

Title: imperative and specific, at most about 70 characters (e.g. "Let coaches claim an open cover request atomically").

Body, using this structure:

```markdown
## Goal
One or two sentences: what this delivers and why it matters (link the design doc section if there is one).

## Context
What a newcomer needs to know: relevant existing code (file paths), design decisions,
and constraints (budget, conventions). Assume the reader hasn't seen any prior conversation.

## Scope
**In scope**
- Concrete changes (endpoints, models, migrations, UI, infra, docs)

**Out of scope**
- Things that look related but belong to other issues

## Acceptance criteria
- [ ] Observable, verifiable outcomes (behavior, API responses, tests that must exist)
- [ ] `make check` passes; new behavior is covered by tests
- [ ] `frontend/openapi.json` regenerated (if the API changed)
- [ ] `docs/design.md` updated (if a decision changed)

## Implementation notes
Suggested approach, files to touch, conventions that apply (StrEnum, /api routes, generated
client, Typer CLI), pitfalls. These are guidance, not a script: the implementer may deviate with reason.

## Dependencies
Blocked by #N / Related to #M (or "None").

## Open questions
Anything unresolved, each with a proposed default (or "None").
```

Pick labels from the existing set (`gh label list`): usually `enhancement`, `bug` or `documentation`. Don't create new labels without asking.

## 5. Confirm, then create

- Show the user the title, labels and full body, and ask for approval or edits. **Don't create the issue before the user approves it.**
- Then create it with a body file, so formatting survives:
  ```sh
  gh issue create --title "<title>" --label "<label>" --body-file <scratch-file>
  ```
- If you're creating several issues that depend on each other, create the blockers first, then fill in their real numbers in the `Blocked by #N` lines.

## 6. Report

Give the user the issue URL(s) and a one-line summary of each. If you split the work, say what order to do it in.
