# Exercise 5: Add a priority to tasks

**Goal:** every task gets a priority from 1 (highest) to 5 (lowest), defaulting to 3. This is
your first change that touches **every layer**, including the database itself.

**Read first:** LEARN.md lessons 1 and 4 · **Builds on:** exercises 1–4 · **Branch:** `ex05-add-priority`

> **Already started?** If you've already added a `priority` line to `app/models/task.py`, keep
> your branch and go to Step 1. Step 2 asks you to revisit that line.

---

## The big picture: two descriptions of one table

There are **two** descriptions of the `tasks` table, and they must always agree:

| | Lives in | Changed by |
|---|---|---|
| The **model** (what Python *thinks* the table looks like) | `app/models/task.py` | editing the file |
| The **real table** (what the database actually has) | `app.db` | running a **migration** |

Editing the model does **not** change the database. A migration is a small script that changes
the real table to match, stored in `migrations/versions/` so every database (yours, a colleague's,
production's) gets exactly the same change.

The order of work in this exercise:

```
test (fails) → model → migration → apply → schemas → test (passes) → more tests
```

---

## Step 1: Write the first test (it should fail)

Add to `tests/test_tasks.py`:

```python
async def test_priority_defaults_to_3(client, auth_headers):
    r = await client.post(TASKS, json={"title": "no priority given"}, headers=auth_headers)
    assert r.status_code == 201
    assert r.json()["priority"] == 3
```

```powershell
uv run pytest -k priority
```

✅ **Check:** it **fails** with `KeyError: 'priority'`: the response has no such field yet. Good.
That's your goal, written down.

## Step 2: Add the column to the model

First, a design decision. Should a task be allowed to have *no* priority?

- **Optional** (`Mapped[int | None]`): simpler, but every piece of code that sorts or displays
  priority must handle "no value".
- **Required with a default** (`Mapped[int]`): every task always has 1–5. Less to think about later.

This exercise uses **required, default 3**. You need to know two different kinds of default:

| | Where the value is filled in | When it's used |
|---|---|---|
| `default=3` | In **Python**, when SQLAlchemy creates a new row | New tasks created by the app |
| `server_default="3"` | In the **database**, as part of the column definition | *Also* rows that **already exist** when the column is added, and rows inserted by anything other than the app |

Add the column to the `Task` model with **both**.

<details><summary>Hint</summary>

Look at how `done` is declared just above. `server_default` takes a **string**, because it
becomes part of the SQL, e.g. `server_default="3"`.
</details>

✅ **Check:** run `uv run pytest`. Your new test still fails (the API doesn't return priority
yet), and **all the other tests still pass.**

⚠️ **The trap:** now start the server and create a task in `/docs`. You get a **500**, and the
server terminal says:

```
sqlite3.OperationalError: table tasks has no column named priority
```

So why did the tests pass? The tests build a brand-new database **directly from the models**
(see `create_all` in `tests/conftest.py`). They never run migrations, so they can't notice one is
missing. Your real `app.db` still has the old table. Exercise 6 makes the tests catch this. For
now, the next step fixes it.

## Step 3: Generate the migration

```powershell
uv run alembic revision --autogenerate -m "add priority to tasks"
```

Alembic compares your models with the real database and writes a script for the difference.

✅ **Check:** the terminal says `Detected added column 'tasks.priority'` and names a new file in
`migrations/versions/`.

## Step 4: Read the migration before you apply it

Open the new file. **Autogenerate produces a draft, not a guarantee**, and the file is yours to fix.

✅ **Check:** answer these by reading the file:
1. What does `upgrade()` do? What does `downgrade()` do?
2. Does the `add_column` line contain `server_default='3'`?

If **#2 is no**, you used only `default=3` in Step 2. Applying it would fail with:

```
Cannot add a NOT NULL column with default value NULL
```

The database must give *existing* rows a value, and `default=3` lives only in Python, so the
database doesn't know about it. Fix it like this (safe, because this migration hasn't run yet):
1. Delete the generated file.
2. Add `server_default="3"` to the model.
3. Run Step 3's command again.

## Step 5: Apply it, and practise undoing it

```powershell
uv run alembic upgrade head
```
```powershell
uv run alembic check
```

✅ **Check:** `alembic check` says `No new upgrade operations detected.` The database and the
models now agree. Restart the server and create a task: no more 500.

Now practise the undo. In real deployments, you must always be able to roll back:

```powershell
uv run alembic downgrade -1
```
```powershell
uv run alembic upgrade head
```

✅ **Check:** both run without errors.

## Step 6: Expose priority in the API

The database has the column, but the API doesn't show it yet. The schemas in `app/schemas.py`
are the API's contract, and each one has its own job:

| Schema | Used for | What `priority` should be |
|---|---|---|
| `TaskRead` | Every response | Always present |
| `TaskCreate` | `POST` body | Optional, default 3, only 1–5 allowed |
| `TaskUpdate` | `PATCH` body | Optional (only change what's sent), only 1–5 allowed |

Do `TaskRead` first.

✅ **Check:** `uv run pytest -k priority` passes. Your test from Step 1 is green.

Now `TaskCreate` and `TaskUpdate`.

<details><summary>Hint 1: limiting a number to 1–5</summary>

`title` uses `Field(min_length=..., max_length=...)` for strings. For numbers, `Field` has
`ge` (greater or equal) and `le` (less or equal).
</details>

<details><summary>Hint 2: TaskUpdate and null</summary>

Read the `_not_null_if_sent` validator in `TaskUpdate`. It exists because a client sending
`{"title": null}` used to cause a 500. Your new field needs the same protection. Which line do
you change?
</details>

You don't need to change the service or the routes. Look at `create_task` and `update_task` in
`app/services/tasks.py`: why does a new field just flow through?

## Step 7: Test the edges

Add tests for:
1. Creating with `"priority": 1` returns 1, and `PATCH {"priority": 5}` changes it **without**
   touching the title.
2. `0`, `6`, `-1` and `"high"` are each rejected with **422**.
3. `PATCH {"priority": null}` is rejected with **422**, not 500.

✅ **Check:** each new test fails at least once while you write it (for example, before you added
`ge`/`le`), then passes. Then run `uv run pytest` and `uv run ruff check .`, and everything passes.

## Step 8: Try it by hand

In `/docs`: list your tasks. Tasks created **before** this exercise show `"priority": 3`. That's
`server_default` at work. Then try creating a task with priority 9.

✅ **Check:** the 422 response names the field (`"loc": ["body", "priority"]`).

## Done when

- [ ] `alembic check` reports no differences
- [ ] Downgrading and upgrading both work
- [ ] Old tasks have priority 3
- [ ] Tests cover the default, changing it, invalid values, and null
- [ ] `pytest` and `ruff check` pass
- [ ] Committed, **including the migration file**: without it, nobody else's database gets the column

---

## Stretch: make the database enforce 1–5 too

The API rejects 9, but a script or admin tool writing straight to the database could still store
it. Production apps let the database enforce critical rules as a last line of defense, with a
**CHECK constraint**.

1. Add `CheckConstraint("priority BETWEEN 1 AND 5", name="priority_range")` to the model via
   `__table_args__ = (...,)`. Note the trailing comma: it must be a tuple.
2. Generate a **new** migration (`-m "check priority range"`).
   ✅ **Check:** read it. It's **empty**! Autogenerate cannot detect CHECK constraints.
3. Write the operation by hand, inside `with op.batch_alter_table("tasks") as batch_op:`
   (SQLite needs this "batch" mode to change existing tables).

<details><summary>Hint: the operations</summary>

```python
# upgrade
batch_op.create_check_constraint(op.f("ck_tasks_priority_range"), "priority BETWEEN 1 AND 5")
# downgrade
batch_op.drop_constraint(op.f("ck_tasks_priority_range"), type_="check")
```

The full name `ck_tasks_priority_range` comes from the naming convention in `app/db/base.py`.
`op.f()` means "use this name exactly".
</details>

**Why a new migration, and not an edit to the one from Step 3?** That one has already run on your
database. Alembic will never run it again, so edits to it would silently never happen. Once a
migration has been applied anywhere, treat it as frozen.
