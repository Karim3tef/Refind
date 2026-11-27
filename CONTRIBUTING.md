# Contributing to Refind

How the 5-member team works together on one repository.

## 1. Setup

Follow **How to run** in the [README](README.md). Each member needs their own `.env` (copied from `.env.example`), and nobody commits it.

## 2. Branches

`main` always works. Nobody pushes to it directly.

Build every task on its own branch, created from the latest `main`:

```bash
git checkout main
git pull
git checkout -b <type>/<short-name>
```

| Type        | Use for | Example |
|-------------|---------|---------|
| `feature/`  | New functionality | `feature/send-request` |
| `fix/`      | Bug fixes | `fix/blur-png-upload` |
| `ui/`       | Templates, CSS, JS | `ui/browse-page` |
| `db/`       | Schema, queries, seed data | `db/similar-posts-query` |
| `test/`     | Console tests | `test/r5-daily-limit` |
| `docs/`     | README, diagrams | `docs/erd-diagram` |

Keep branches small and short-lived, and merge often.

## 3. Commits

- Start with the issue number and write in the imperative: `#12 Add R5 daily request limit`, not `added stuff`.
- Mention the rule or test when it applies: `#14 Enforce R2 duplicate request check (T2)`.
- Make one logical change per commit.

## 4. Pull requests

1. Push your branch and open a pull request into `main`.
2. Fill in the pull request template.
3. Get approval from your **review pair** (below).
4. **Backend 1** merges.

### Review pairs

| Author | Reviewer |
|--------|----------|
| Backend 1 | Backend 2 |
| Backend 2 | Backend 1 |
| Frontend 1 | Frontend 2 |
| Frontend 2 | Frontend 1 |
| Database | Backend 1 (the logic tier is the only code that calls the database) |

## 5. Agree on contracts first

The contracts live in [Docs/contracts.md](Docs/contracts.md). Before building a feature:

- **Database ↔ Backend:** write down the method names each tier offers, with their inputs and what they return.
- **Backend ↔ Frontend:** for every page, agree on the data the route passes to its template (for example `posts`, `filters`, `user`).

Frontend can then build pages with sample data while Backend builds the real routes.

## 6. Tier rules

These are the course's 3-tier requirement. Reviewers check them on every pull request.

- Templates never contain business logic. They only display what the route passes in.
- Routes never touch SQL. They call **one service method** inside `try/except` and flash the result.
- Only `data/database.py` talks to SQLite, and every query is parameterised.
- Business rules (R1–R11) live in `logic/`, never in JavaScript. JavaScript only adds comfort.
- Templates receive `to_public_dict()` for other users' posts, never the raw object (R9).

## 7. Tests before merging

Backend runs the full console test suite before every merge into `main`:

```bash
python -m tests.test_console
```

All 8 tests must print PASS.

## 8. File ownership

Each member owns their own files so that two people rarely edit the same file. See section 15 of the [project guideline](Docs/Refind_Project_Guideline.pdf) for the full table. If you need to change a file someone else owns, tell them first.

## 9. Using an AI agent

If you use an AI coding tool (Claude Code, Cursor, Codex, Copilot …), it must follow [AGENTS.md](AGENTS.md). Most tools read that file automatically, and `CLAUDE.md` points Claude Code to it. You own every line the agent writes, so read it, run it and make sure you can explain it at the discussion.

## 10. Never commit

- `.env` or any secret key
- `data/refind.db`
- Uploaded photos (`data/uploads/`, `static/uploads/`)
- Generated reports (`reports/`)

`.gitignore` already excludes these. Check `git status` before committing anyway.
