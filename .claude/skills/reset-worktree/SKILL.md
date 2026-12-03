---
name: reset-worktree
description: Prepare one of the long-lived agent worktrees (claude-01, claude-02, …) for new work. Switches back to the worktree's home branch, merges the latest origin/main into it, and reinstalls backend and frontend dependencies. Run before `/issue <n>` in a worktree.
---

# Reset this worktree

Each parallel agent has a long-lived git worktree whose **home branch** has the same name as the directory (e.g. `claude-01`). Home branches are local only: never push them. Feature work happens on per-issue branches that `/issue` creates from `origin/main`.

Stop and report if any step fails.

## 1. Find the home branch

```sh
basename "$(git rev-parse --show-toplevel)"
```

- The home branch is that name. If it doesn't start with `claude-`, you're in the main checkout and not in an agent worktree: stop and tell the user.

## 2. Make sure nothing is lost

```sh
git status --porcelain
git branch --show-current
```

- **Uncommitted changes:** stop and show them. Don't stash or discard work without asking.
- **On a feature branch:** check that every commit is pushed (`git log --oneline @{u}..HEAD` prints nothing). If there are unpushed commits or no upstream, stop and report them.

## 3. Merge the latest main

```sh
git fetch origin --prune
git switch <home-branch>
git merge --ff-only origin/main || git merge --no-edit origin/main
```

- Home branches should never have their own commits, so this is normally a fast-forward. If it isn't, the plain merge keeps any local-only commits.
- On a merge conflict, run `git merge --abort` and report. Don't resolve it on your own.

## 4. Reinstall dependencies

```sh
cd backend && uv sync
cd frontend && npm ci
```

- Use `npm ci`, not `npm install`, so the installed packages match `package-lock.json` exactly and the lockfile doesn't change.
- If a new dev or console script was added to `backend/pyproject.toml`, `uv sync` picks it up.

## 5. Report

Tell the user:
- the worktree and home branch
- the `origin/main` commit it's now at (`git log --oneline -1`)
- that dependencies are installed

Then it's ready for `/issue <n>`.
