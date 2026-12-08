# Exercises

Hands-on practice for [LEARN.md](../LEARN.md). LEARN.md explains *why* the app is built the
way it is; these exercises have you change it yourself.

**Every exercise only needs what came before it.** If a step needs something new, the step
explains it right there, so you never have to jump ahead.

| # | Exercise | You'll learn | Read first | Time |
|---|---|---|---|---|
| 1 | [Explore the app](01-explore-the-app.md) | Running it, the docs page, logs, request IDs, secrets | LEARN 0, 2, 7 | 30 min |
| 2 | [Measure test coverage](02-measure-coverage.md) | Adding a dev tool, finding untested code | LEARN 8 | 30 min |
| 3 | [Test that bad tokens are rejected](03-test-bad-tokens.md) | Writing tests, how JWTs work | LEARN 5, 8 | 45 min |
| 4 | [Harden the production config check](04-harden-config.md) | Test-first bug fixing, settings validation | LEARN 2 | 45 min |
| 5 | [Add a priority to tasks](05-add-priority.md) | A change through every layer, including your first migration | LEARN 1, 4 | 1.5 h |
| 6 | [Make the tests catch missing migrations](06-catch-missing-migrations.md) | Guarding against the mistake that bites everyone | LEARN 4 | 45 min |
| 7 | [Sort tasks by priority](07-sort-by-priority.md) | Query parameters, allowed values, ordering | LEARN 1 | 45 min |
| 8 | [Add projects](08-add-projects.md) | A new resource with relationships and authorization | All | 3 h |

Exercises 1–4 change no database tables, so you get comfortable with the code and tests first.
Exercise 5 introduces migrations, with every step spelled out.

After that, see [Open challenges](#open-challenges): those are deliberately *not* step by step.

---

## How to work on an exercise

**1. Start from a clean `master`, on a new branch:**

```powershell
git switch master
```
```powershell
git switch -c ex05-add-priority
```

If `git switch master` complains about uncommitted changes, either commit them or set
them aside with `git stash`.

**2. Have two terminals open in the `fastapi-prod` folder:**
- Terminal 1 runs the server: `uv run uvicorn app.main:app --reload`
- Terminal 2 runs tests and commands: `uv run pytest`, `uv run alembic ...`

**3. Follow the steps in order.** Each step ends with a **✅ Check**. Don't move on until it passes.

**4. Hints are folded away.** Try for 10–15 minutes before opening one. They go from a nudge
(Hint 1) to almost the answer (Hint 3). There are no full solutions: ask Claude to review your
work instead.

**5. When "Done when" is all ticked, commit and merge:**

```powershell
git add .
```
```powershell
git commit -m "Exercise 5: add priority to tasks"
```
```powershell
git switch master
```
```powershell
git merge ex05-add-priority
```

## If you get lost

- `git diff` shows everything you've changed since your last commit.
- `git restore .` throws away all uncommitted changes in tracked files.
- Messed up the database? Delete `app.db`, then run `uv run alembic upgrade head`.
  You lose your local test data, but nothing else.

> ⚠️ **Exercise 5+ only:** if you delete a migration file, *first* roll the database back with
> `uv run alembic downgrade -1`. Otherwise the database records a version the code no longer
> has, and Alembic refuses to run. (Or delete `app.db` as above.)

## Reading an error

When a request fails, the terminal running the server shows a long traceback. Read it like this:

1. **The last line** says *what* went wrong, e.g. `table tasks has no column named priority`.
2. **Lines with `fastapi-prod\app\` in the path** say *where* in your code. Skip lines under
   `.venv\Lib\site-packages`; that's library code.

---

## Open challenges

Not step by step: you design these yourself. Do them after exercise 8.

- **Refresh tokens.** Long-lived tokens (`"type": "refresh"`) exchanged at `POST /auth/refresh`
  for a new access token. Think about where they're stored and how to revoke one.
- **Rate-limit login.** Slow down password guessing on `/auth/token` (look at `slowapi`).
- **Inactive users.** Add a way to deactivate a user, and test that their existing token stops
  working (`app/api/deps.py` already checks `is_active`; no test covers it yet).
- **Continuous integration.** A GitHub Actions workflow that runs `ruff check`,
  `ruff format --check` and `pytest` on every push.
- **Run on PostgreSQL.** Install Docker Desktop and run `docker compose up --build`.
  What behaves differently from SQLite?
- **Deploy it.** Fly.io, Render or Railway, with a managed PostgreSQL database.
