# Module 7: Changing the schema: migrations

> **You'll learn:** how to change a table that already holds data, safely and repeatably, and how
> to make the tests catch a forgotten migration. Then you'll use the new column.
> **Time:** 2 h · **Builds on:** module 6 · **Branch:** `m07-migrations`

The feature: every task gets a **priority** from 1 (highest) to 5 (lowest), defaulting to 3.

---

## How it works

### Two descriptions of one table

There are **two** descriptions of the `tasks` table, and they must always agree:

| | Lives in | Changed by |
|---|---|---|
| The **model**: what Python *thinks* the table looks like | `app/models/task.py` | editing the file |
| The **real table**: what the database actually has | `app.db` | running a **migration** |

Editing the model does **not** change the database. SQLAlchemy simply trusts the model and writes
SQL for it. If the model has a column the table doesn't, every query using it fails.

### Migrations: versioned database changes

A **migration** is a small script in `migrations/versions/` with two functions:

- `upgrade()`: make the change (add a column)
- `downgrade()`: undo it (drop the column)

Every migration has an id and knows which one came before it, so they form a chain. The database
remembers how far along the chain it is, in the `alembic_version` table you saw in module 6.
`alembic upgrade head` runs every migration that hasn't run yet.

Because migrations are files in git, **every** database (yours, a colleague's, production's)
gets exactly the same changes in exactly the same order.

### Autogenerate writes a draft

`alembic revision --autogenerate` compares the models with the real database and writes a
migration for the difference. It's a **draft**: it can't see everything (renames look like
"drop + add"; CHECK constraints are invisible to it). Always read the file before applying it.

### Existing rows need a value

Adding a required column to a table with rows forces a question: what value do the existing rows
get? There are two kinds of default:

| | Filled in by | Used for |
|---|---|---|
| `default=3` | **Python**, when SQLAlchemy inserts a row | new rows created by the app |
| `server_default="3"` | **the database**, part of the column definition | *also* existing rows when the column is added, and rows inserted by anything else |

### Why the tests didn't notice

The tests build their database with `Base.metadata.create_all` (see `tests/conftest.py`):
straight from the models, never via migrations. So tests can pass while the real app is broken.
Part B fixes that.

---

## Hands-on

```powershell
git switch -c m07-migrations
```

## Part A: Add the column

### Step 1: The first test (it should fail)

Add to `tests/test_tasks.py`:

```python
async def test_priority_defaults_to_3(client, auth_headers):
    r = await client.post(TASKS, json={"title": "no priority given"}, headers=auth_headers)
    assert r.status_code == 201
    assert r.json()["priority"] == 3
```

✅ **Check:** `uv run pytest -k priority` fails with `KeyError: 'priority'`.

### Step 2: Add the column to the model

Make sure you have at least one task in your local database (create one in `/docs` if not).
You'll see what happens to it.

Add a `priority` column to the `Task` model: required, with **both** `default=3` and
`server_default="3"`.

<details><summary>Hint</summary>

Look at how `done` is declared. `server_default` takes a **string**, because it becomes part of
the SQL.
</details>

✅ **Check:** run `uv run pytest`. Your new test still fails (the API doesn't return priority yet),
and **all other tests pass**.

⚠️ **The trap.** Now create a task in `/docs`. You get a **500**, and the server terminal says:

```
sqlite3.OperationalError: table tasks has no column named priority
```

All tests green, the real app broken. This is the gap between the two descriptions of the table.

### Step 3: Generate the migration

```powershell
uv run alembic revision --autogenerate -m "add priority to tasks"
```

✅ **Check:** the output says `Detected added column 'tasks.priority'` and names a new file in
`migrations/versions/`.

### Step 4: Read it before you apply it

Open the new file and answer:
1. What does `upgrade()` do? And `downgrade()`?
2. Does the `add_column` line contain `server_default='3'`?
3. What does `down_revision` point at? (Compare with the first migration's `revision`.)

If **#2 is no**, you only used `default=3`. Applying it would fail with:

```
Cannot add a NOT NULL column with default value NULL
```

The database must give the *existing* rows a value, and `default=3` exists only in Python. Fix it
(safe, because this migration hasn't run yet): delete the generated file, add `server_default="3"`
to the model, and generate again.

`batch_alter_table` in the file is how Alembic changes tables in SQLite, which has very limited
support for altering tables. On PostgreSQL the same file works too.

### Step 5: Apply it, then check

```powershell
uv run alembic upgrade head
uv run alembic check
```

✅ **Check:** `alembic check` says `No new upgrade operations detected.`: models and database
agree. Create a task in `/docs` again: no more 500.

What happened to the task you created *before* the column existed? The API doesn't show priority
yet (that's Step 7), so look in the database:

```powershell
uv run python -m sqlite3 app.db
```
```sql
SELECT id, title, priority FROM tasks;
```

✅ **Check:** your old task has priority 3. That's `server_default` at work. (`.quit` to leave.)

### Step 6: Practise undoing

In real deployments you must be able to roll back:

```powershell
uv run alembic downgrade -1
uv run alembic upgrade head
```

✅ **Check:** both run without errors. Run `uv run alembic history` to see the chain of migrations.

### Step 7: Expose it in the API

| Schema | What `priority` should be |
|---|---|
| `TaskRead` | always present |
| `TaskCreate` | optional, default 3, only 1–5 allowed |
| `TaskUpdate` | optional (only change it when sent), only 1–5 allowed, **not null if sent** |

<details><summary>Hint 1: limiting a number</summary>

`Field` has `ge` (greater or equal) and `le` (less or equal), just like `Query` in module 2.
</details>

<details><summary>Hint 2: not null if sent</summary>

`TaskUpdate` already has a validator for fields that may not be set to null (module 4). Add
`priority` to its list.
</details>

You don't need to change the service or the route. Why does the new field just flow through?
(Look at `create_task` and `update_task` in the service.)

✅ **Check:** your Step 1 test passes. Add tests for: setting priority 1 on create and changing it
to 5 with PATCH (the title must stay the same); `0`, `6` and `"high"` each give 422;
`PATCH {"priority": null}` gives 422.

## Part B: Make the tests catch missing migrations

The trap in Step 2 will happen again, to you or a colleague. Let's make the tests catch it.

### Step 8: Write a migration test

Create `tests/test_migrations.py` with one test that:
1. points the settings at a fresh, empty SQLite file
2. runs all migrations on it (`upgrade head`)
3. runs `check`, which raises an error if models and migrations differ

Alembic can do this from Python:

```python
from alembic import command
from alembic.config import Config

cfg = Config("alembic.ini")
command.upgrade(cfg, "head")
command.check(cfg)
```

The open question is step 1.

<details><summary>Hint 1: where does Alembic get the database URL?</summary>

`migrations/env.py` calls `get_settings().database_url`, and settings come from environment
variables. Set `DATABASE_URL` during the test.
</details>

<details><summary>Hint 2: setting an environment variable in a test</summary>

The built-in `monkeypatch` fixture sets it and undoes it after the test; `tmp_path` is a fresh
empty folder per test:

```python
def test_migrations_match_models(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{(tmp_path / 'm.db').as_posix()}")
```
</details>

<details><summary>Hint 3: "it still uses app.db!"</summary>

`get_settings()` has `@lru_cache`: it reads the environment **once** and keeps returning that
result. Call `get_settings.cache_clear()` after setting the variable, and again at the end (in a
`try`/`finally`), so other tests don't get your temporary URL.
</details>

<details><summary>Hint 4: "asyncio.run() cannot be called from a running event loop"</summary>

Make it a plain `def` test, not `async def`. Alembic's `env.py` starts its own event loop, which
isn't allowed inside an async test.
</details>

✅ **Check:** the test passes.

### Step 9: Prove it catches the mistake

Add a throwaway column to the `Task` model without a migration, for example
`color: Mapped[str | None] = mapped_column(default=None)`.

✅ **Check:** `uv run pytest` now **fails**, in `test_migrations_match_models`, with
`New upgrade operations detected`. Remove the column; everything passes again.

## Part C: Use the column: sort by priority

### Step 10: Sorting, test first

Add a `sort` query parameter to `GET /api/v1/tasks`: `newest` (the current order, the default) or
`priority` (1 first). Anything else must give 422.

Tests first: create tasks with priorities 3, 1, 5, 2; `sort=priority` returns `[1, 2, 3, 5]`;
no `sort` still returns newest first; `sort=banana` gives 422.

<details><summary>Hint 1: allowing only certain values</summary>

`Literal["newest", "priority"]` from `typing`: FastAPI rejects everything else with 422, and
`/docs` shows a dropdown.
</details>

<details><summary>Hint 2: ordering by more than one column</summary>

`.order_by(Task.priority, Task.id.desc())`. Why the second column? See Step 11.
</details>

### Step 11: Stable pages

Many tasks share a priority. Sorted by priority **alone**, the database may return equal tasks in
any order, and that order can differ between requests. With pagination, a task could then show
up on page 1 *and* page 2, or on neither. A unique **tie-breaker** (`Task.id`) fixes that.

✅ **Check:** write a test: five tasks with the **same** priority; fetch with `sort=priority`,
`limit=2`, then `offset=2`, then `offset=4`. Every task appears exactly once.

---

## Stretch: let the database enforce 1–5

The API rejects 9, but a script writing straight to the database could still store it. Add a
**CHECK constraint**:

1. In the model: `__table_args__ = (CheckConstraint("priority BETWEEN 1 AND 5", name="priority_range"),)`
   (note the trailing comma: it must be a tuple).
2. Generate a **new** migration. ✅ **Check:** it's empty: autogenerate can't see CHECK constraints.
3. Write it by hand, inside `with op.batch_alter_table("tasks") as batch_op:`:

<details><summary>Hint: the operations</summary>

```python
# upgrade
batch_op.create_check_constraint(op.f("ck_tasks_priority_range"), "priority BETWEEN 1 AND 5")
# downgrade
batch_op.drop_constraint(op.f("ck_tasks_priority_range"), type_="check")
```

The full name comes from the naming convention in `app/db/base.py`; `op.f()` means "use this
name exactly".
</details>

✅ **Check:** in the SQLite shell, `UPDATE tasks SET priority = 9;` now fails with
`CHECK constraint failed`.

**Why a new migration, and not an edit to the one from Step 3?** That one already ran on your
database, and Alembic never runs a migration twice, so your edit would silently never happen.
Once a migration has run anywhere, treat it as frozen.

---

## Check your understanding

<details><summary>1. Why did the tests pass while the app crashed in Step 2?</summary>

The tests create tables from the models (`create_all`), so their database always matches the
models. The real database only changes through migrations, and there was none yet.
</details>

<details><summary>2. What's the difference between `default=3` and `server_default="3"`?</summary>

`default` is applied by SQLAlchemy in Python when the app inserts a row. `server_default` is part of
the column in the database: it also fills existing rows when the column is added, and rows
inserted by other tools.
</details>

<details><summary>3. Why does sorting need a tie-breaker when you paginate?</summary>

Rows with equal sort values have no guaranteed order, and it may differ between the queries for
page 1 and page 2. A unique column as the last sort key makes the order fully determined.
</details>

## Done when

- [ ] Tasks have a priority; old tasks got 3; `alembic check` is clean; downgrade and upgrade work
- [ ] Tests cover the default, changing it, invalid values and null
- [ ] `tests/test_migrations.py` fails when a migration is missing
- [ ] `sort=priority` works with a stable order, with tests
- [ ] `uv run pytest` and `uv run ruff check .` pass
- [ ] Committed **including the migration file**, and merged into `master`

---

**Next:** [Module 8: Authentication: who are you?](08-authentication.md) · [Course overview](../LEARN.md)
