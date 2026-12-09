# Module 6: Databases and the ORM

> **You'll learn:** how data is stored in tables, how to read SQL, what SQLAlchemy does for you,
> and two classic bugs: a search that trusts user input, and times without a time zone.
> **Time:** 1.5 h · **Builds on:** module 5 · **Branch:** `m06-database`

---

## How it works

### Tables, rows and columns

A relational database stores data in **tables**. Each **row** is one record (one task); each
**column** is one property (its title). Columns have a type, and **constraints**: rules the
database itself enforces.

```
users                                         tasks
┌────┬───────────────────┬─────────────┐     ┌────┬──────────┬────────────┬───────┐
│ id │ email (UNIQUE)    │ hashed_pass │     │ id │ owner_id │ title      │ done  │
├────┼───────────────────┼─────────────┤     ├────┼──────────┼────────────┼───────┤
│  1 │ alice@example.com │ $argon2id.. │◄────│  7 │        1 │ Buy milk   │ false │
│  2 │ bob@example.com   │ $argon2id.. │◄─┐  │  8 │        1 │ Call mom   │ true  │
└────┴───────────────────┴─────────────┘  └──│  9 │        2 │ Fix bike   │ false │
                                             └────┴──────────┴────────────┴───────┘
```

| Concept | Meaning | In this app |
|---|---|---|
| **Primary key** | Unique id of a row | `id` |
| **Foreign key** | Points at a row in another table | `tasks.owner_id → users.id` |
| **UNIQUE** | No two rows may share this value | `users.email` |
| **NOT NULL** | Must have a value | `tasks.title` |
| **Index** | A lookup structure that makes searching a column fast | `tasks.owner_id`, `users.email` |

### SQL: the database's language

```sql
SELECT id, title FROM tasks WHERE owner_id = 1 AND done = 0 ORDER BY id DESC LIMIT 20 OFFSET 0;
INSERT INTO tasks (owner_id, title, done) VALUES (1, 'Buy milk', 0);
UPDATE tasks SET done = 1 WHERE id = 7;
DELETE FROM tasks WHERE id = 7;
```

### The ORM: Python objects instead of SQL strings

SQLAlchemy is an **ORM** (Object-Relational Mapper). A class in `app/models/` describes a
table; an object of that class is a row. You write Python, and SQLAlchemy writes the SQL:

```python
select(Task).where(Task.owner_id == owner_id).order_by(Task.id.desc())
#  →  SELECT ... FROM tasks WHERE tasks.owner_id = ? ORDER BY tasks.id DESC
```

### Sessions and transactions

A **session** (one per request, from `get_db`) collects your changes. `await session.commit()`
sends them to the database as one **transaction**: either *all* of them are saved, or (on an
error, or on `rollback()`) *none* are. There's never a half-done change.

### Bound parameters: why SQL injection can't happen here

See the `?` in the SQL above. SQLAlchemy never pastes your values into the SQL text; it sends the
SQL and the values **separately**. Even a "title" like `'; DROP TABLE tasks; --` is stored as a
harmless string. Building SQL by pasting strings together (`f"... WHERE title = '{title}'"`) is
how SQL injection happens. Never do that.

### Async: no hidden queries

With a normal (sync) ORM, reading an attribute that isn't loaded (for example, because a commit
marked the object as stale) quietly runs an extra query. In **async** SQLAlchemy that's not
allowed: a query has to be `await`ed. Reading data that isn't loaded raises `MissingGreenlet`
instead. That's why this app sets `expire_on_commit=False`
(`app/db/session.py`: objects stay usable after a commit) and sets timestamps in Python
(`app/db/base.py`). If you ever see `MissingGreenlet`, you've touched something that wasn't loaded.

### Connections are pooled

Opening a database connection is slow, so the engine keeps a **pool** of open connections and
lends one to each session. `pool_pre_ping=True` (`app/db/session.py`) tests a connection before
lending it, so a connection that broke (say, after a database restart) is replaced instead of
failing your request.

### SQLite now, PostgreSQL in production

SQLite keeps the whole database in one file (`app.db`): perfect for learning and tests.
Production uses PostgreSQL, a separate database server built for many simultaneous users.
SQLAlchemy hides most differences, but not all of them. You'll meet one in Step 6.

---

## Find it in the code

- `app/models/task.py`: which columns have an index? Which constraint does `ondelete="CASCADE"`
  belong to?
- `app/services/tasks.py`, `list_tasks`: there are **two** queries. What does each one ask the
  database for, and why are both needed for one page of results?
- `app/services/users.py`, `create_user`: what happens when `commit()` fails, and why does the
  code rely on the database to detect duplicate emails?

---

## Hands-on

```powershell
git switch -c m06-database
```

### Step 1: Look inside the database

Python comes with a small SQLite shell. In your second terminal:

```powershell
uv run python -m sqlite3 app.db
```

At the `sqlite>` prompt, type these one at a time (each ends with `;`):

```sql
SELECT name FROM sqlite_master WHERE type = 'table';
SELECT sql FROM sqlite_master WHERE name = 'tasks';
SELECT id, owner_id, title, done, created_at FROM tasks;
SELECT id, email, substr(hashed_password, 1, 30) FROM users;
```

Results appear as Python tuples, like `(1, 1, 'Learn HTTP', 0, '2026-12-09 22:20:16.384140')`.
Type `.quit` to leave. (This shell only knows SQL; shortcuts like `.tables` from other SQLite
tools don't work here.)

✅ **Check:**
- You see three tables. One of them, `alembic_version`, isn't one of the app's: module 7 explains it.
- In the `CREATE TABLE tasks` output, find the primary key and the foreign key.
- `done` is stored as `0` and `1`: SQLite has no real true/false type.
- Look closely at `created_at`. Remember what you see. It's important in Step 6.

> Prefer a graphical tool? "DB Browser for SQLite" (free) opens `app.db` too. SQLite allows only
> one writer at a time: if the app reports `database is locked`, the tool has unsaved changes.
> Write or revert them.

### Step 2: Watch the SQL the ORM writes

Add this line to your `.env`:

```
DB_ECHO=true
```

Restart the server (`Ctrl+C`, then start it again: `.env` changes need a restart). Log in in
`/docs`, and call `GET /api/v1/tasks?limit=5`. Look at the server terminal.

✅ **Check:** you see the SQL statements for that one request. Long statements span several
lines; each log entry ends with the same `request_id`. Shortened:

```
INFO    sqlalchemy.engine.Engine: BEGIN (implicit)
INFO    sqlalchemy.engine.Engine: SELECT users.id, users.email, users.hashed_password, ... FROM users WHERE users.id = ?
INFO    sqlalchemy.engine.Engine: [generated in 0.00047s] (1,)
INFO    sqlalchemy.engine.Engine: SELECT count(*) AS count_1 FROM (SELECT tasks.id AS id, ... FROM tasks WHERE tasks.owner_id = ?) AS anon_1
INFO    sqlalchemy.engine.Engine: [generated in 0.00050s] (1,)
INFO    sqlalchemy.engine.Engine: SELECT tasks.id, tasks.owner_id, tasks.title, ... FROM tasks WHERE tasks.owner_id = ? ORDER BY tasks.id DESC LIMIT ? OFFSET ?
INFO    sqlalchemy.engine.Engine: [generated in 0.00056s] (1, 5, 0)
INFO    app.request: request ... method=GET path=/api/v1/tasks status=200 duration_ms=15.57
INFO    sqlalchemy.engine.Engine: ROLLBACK
```

Match each statement to the Python line that caused it:
- The `users` query comes from `get_current_user` (`session.get(User, ...)`).
- The `count(*)` and the `LIMIT` query come from `list_tasks` in the service.
- The lines in brackets show the **values** sent separately: `(1, 5, 0)` is owner 1, limit 5, offset 0.

Why does a successful request end with `ROLLBACK`? Nothing was changed, so there's nothing to
commit; closing the session simply ends the transaction.

### Step 3: See a transaction fail

In `/docs`, register an email that **already exists**.

✅ **Check:** the SQL shows an `INSERT INTO users ...`, followed by `ROLLBACK`, and then the
request line with `status=409`. The database refused the duplicate (UNIQUE constraint), SQLAlchemy
raised an error, and `create_user` rolled back and turned it into a 409.

Notice something else in the `INSERT` parameters: the **password hash** is printed in the log.
That's why SQL logging must never be on in production.

**Set `DB_ECHO=false` (or remove the line) and restart the server.**

### Step 4: Add search, test first

Add a query parameter `q` to `GET /api/v1/tasks`: only tasks whose title **contains** `q`,
ignoring upper/lower case. So `?q=buy` finds "Buy milk" and "buy bread".

1. Write the test first (create a few tasks, search, check which titles come back). See it fail.
2. Add the parameter to the route (optional, `min_length=1`, `max_length=100`), pass it to the
   service, and add a `.where(...)` when it's given.

<details><summary>Hint 1</summary>

Look at how `done` is handled in both the route and the service: `q` works the same way.
</details>

<details><summary>Hint 2</summary>

SQL's `LIKE` matches patterns: `%` means "anything". `ILIKE` ignores case. In SQLAlchemy:
`Task.title.ilike(f"%{q}%")`.
</details>

✅ **Check:** your test passes.

### Step 5: Break your own search

Add one more line to your test: searching for `%` should find **nothing** (no title contains a
percent sign).

✅ **Check:** it fails. `%` finds **every** task!

Your search pastes the user's text into a `LIKE` pattern, so the user's `%` and `_` act as
wildcards. That isn't SQL injection (the value is still a bound parameter), but it's the same
family of mistake: user input is treated as *instructions* instead of *data*. On a large table, a
search for `%` scans everything, a cheap way to slow your database down.

<details><summary>Hint: the fix</summary>

The wildcards must be **escaped**. SQLAlchemy can do it for you:
`Task.title.icontains(q, autoescape=True)`.
</details>

✅ **Check:** all your search tests pass, including `%`.

### Step 6: Bug hunt: the missing time zone

Register a new user in `/docs`, and look at `created_at` in the response. Then log in and call
`/users/me`. Compare the two `created_at` values carefully.

✅ **Check:** they're the same moment, but one ends with `Z` and the other doesn't:

```
register:  2026-12-09T22:24:04.062515Z
users/me:  2026-12-09T22:24:04.062515
```

`Z` means "UTC". Without it, a client has to *guess* the time zone, and a client in Amsterdam
will usually assume local time: one hour off. Same API, same field, two formats. That's a bug.

**Why?** The app creates timestamps in UTC (see `utcnow` in `app/db/base.py`). Right after
registering, the response uses that Python value. But SQLite has no time zone support: it stores
the text you saw in Step 1, *without* a zone, and reads it back without one. PostgreSQL would keep
the zone, so this bug only shows up with SQLite.

1. Write a test: register a user, log in, call `/users/me`, and assert its `created_at` ends with `Z`.
   See it fail.
2. Fix it so that times read from the database always come back as UTC.

<details><summary>Hint 1: where to fix it</summary>

You could patch every schema, but the real problem is in *reading* from the database. Fix it there,
once, in `app/db/base.py`, where both timestamp columns are defined.
</details>

<details><summary>Hint 2: a custom column type</summary>

SQLAlchemy lets you wrap a column type and adjust values as they're read, with a
`TypeDecorator` and its `process_result_value` method. If a value comes back without a time zone
(`value.tzinfo is None`), give it UTC: `value.replace(tzinfo=UTC)`.
</details>

<details><summary>Hint 3: almost the answer</summary>

```python
class UTCDateTime(TypeDecorator):
    impl = DateTime(timezone=True)
    cache_ok = True

    def process_result_value(self, value, dialect):
        ...  # your code
```

Then use `UTCDateTime` instead of `DateTime(timezone=True)` for `created_at` and `updated_at`.
</details>

✅ **Check:** your test passes, all other tests still pass, and `/users/me` in `/docs` shows the `Z`.

This only changes how Python *reads* values; the table itself is unchanged, so no migration is
needed. (Module 7 shows how to verify that with `alembic check`. And `migrations/env.py` already
knows how to write custom types like this one into future migrations: see `render_item` there.)

---

## Check your understanding

<details><summary>1. Why does list_tasks run a count query and a LIMIT query?</summary>

The `LIMIT` query returns only one page of tasks. The client also needs the **total** number, to
show "page 1 of 7", so a second query counts all matching rows.
</details>

<details><summary>2. Why rely on the UNIQUE constraint for duplicate emails, instead of first checking whether the email exists?</summary>

Two requests can arrive at the same moment: both check, both see "not taken", both insert. Only
the database can decide atomically. The constraint makes the second insert fail, every time.
</details>

<details><summary>3. Is `Task.title.ilike(f"%{q}%")` vulnerable to SQL injection?</summary>

No: `q` is still sent as a bound parameter, never pasted into the SQL. But its `%` and `_` are
interpreted as wildcards, which is a different bug (Step 5).
</details>

## Done when

- [ ] You've read the app's SQL with `DB_ECHO`, and turned it off again
- [ ] `GET /api/v1/tasks?q=...` searches titles, case-insensitively, with tests (including `%`)
- [ ] `created_at` always ends with `Z`, with a test
- [ ] `uv run pytest` and `uv run ruff check .` pass
- [ ] Committed and merged into `master`

---

**Next:** [Module 7: Changing the schema: migrations](07-migrations.md) · [Course overview](../LEARN.md)
