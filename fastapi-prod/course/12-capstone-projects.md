# Module 12: Capstone: projects

> **You'll build:** **projects** that group tasks: a new table, a relationship between tables, a
> full set of endpoints, and the authorization rules that keep users out of each other's data.
> **Time:** 3 h · **Builds on:** modules 0–11 · **Branch:** `m12-projects`

This module has fewer hints: you've done every kind of step before, and each step says which
module to look back at. Commit after each part, so you can always go back.

---

## How it works

### A relationship between tables

A project has many tasks; a task is in at most one project. That's a **one-to-many**
relationship, stored as a foreign key on the "many" side:

```
users ──< projects ──< tasks
  1          n   1        n            (tasks.project_id → projects.id)
users ─────────────────< tasks         (tasks.owner_id → users.id, as before)
```

### Every reference is an authorization question

So far, users only touched their *own* objects by id. Now a task can **point at** another object
(`project_id`). That's a new place for the IDOR bug from module 9: what if the id you point at
belongs to someone else? Every id a client sends you must be checked, not only the id in the URL.

### Adding a feature in small, safe steps

Optional before required. Adding a nullable `project_id` works for every existing task (it gets
`NULL`). Making it required would force you to invent a project for every old task, in the same
migration. Real teams add things as optional first, and tighten later, once the data is ready.

---

## Hands-on

```powershell
git switch -c m12-projects
```

## Part A: Projects on their own

### A1. Model

Create `app/models/project.py` with a `Project` table: `id`, `owner_id` (foreign key to `users`,
indexed), `name` (required, at most 100 characters), plus the timestamps. Use `app/models/task.py`
as your template.

Then import it in `app/models/__init__.py`.

✅ **Check:** read the comment in `app/models/__init__.py`. What would happen in A2 if you forgot
the import?

### A2. Migration (module 7)

Generate, **read**, and apply the migration; then downgrade and upgrade again.

✅ **Check:** the generated file creates the `projects` table **and** an index on `owner_id`;
`alembic check` is clean; your migration test from module 7 passes.

### A3. Schemas (module 4)

Add `ProjectCreate`, `ProjectUpdate` and `ProjectRead` to `app/schemas.py`. Apply what you learned:
strip whitespace, no empty names, and `name` may not be set to null in an update.

### A4. Service (module 5)

Create `app/services/projects.py` with `list_projects`, `get_project`, `create_project`,
`update_project` and `delete_project`. Copy the patterns from `app/services/tasks.py`.

✅ **Check:** find the condition in `get_task` that makes another user's task a 404 (module 9).
Does your `get_project` have it?

### A5. Routes (module 2)

Create `app/api/routes/projects.py` with the prefix `/projects`, and include the router in
`app/main.py`.

✅ **Check:** the new endpoints appear in `/docs`, under their own tag.

### A6. Tests (modules 3 and 9)

Create `tests/test_projects.py`. At minimum:
- create, read, list, update and delete a project
- 422 for an empty (or only spaces) name
- **another user gets 404** on read, update and delete of your project. Model it on
  `test_users_cannot_see_each_others_tasks`.

✅ **Check:** everything passes. Break the owner check in `get_project` for a moment: your
"another user" test must fail. Commit.

---

## Part B: Tasks in projects

### B1. Design decisions

Write down your answers **before** coding (in your commit message, or a comment in the code):
1. Must every task be in a project, or is it optional? (Re-read "Adding a feature in small, safe
   steps".)
2. What happens to a project's tasks when the project is **deleted**: deleted too, or kept without
   a project?

### B2. Model and migration (module 7)

Add `project_id` to `Task`: a foreign key to `projects.id`, nullable if you chose optional, with
`ondelete` matching your answer to B1.2 (`"CASCADE"` or `"SET NULL"`), and an index.

✅ **Check:** the generated migration adds the column, an index, **and** a foreign key named
`fk_tasks_project_id_projects` (that name comes from the naming convention in `app/db/base.py`).
After upgrading, your existing tasks have `project_id` NULL (check with the SQL shell).

### B3. Schemas

Add `project_id` to `TaskCreate`, `TaskUpdate` and `TaskRead`. In `TaskUpdate`, `null` *is* a
valid value now: it means "take this task out of its project". So don't add it to the not-null
validator.

### B4. 🔒 The security step: don't skip this

Before writing more code, try this in `/docs`:
1. As user A, create a project. Note its id.
2. As user B, create a task with **user A's** `project_id`.

✅ **Check:** it works, and that's the bug. User B just put data into user A's project. (And
after B5, user A would see B's task when filtering by that project.)

Write the test first: user B + user A's project → rejected. See it fail. Then fix it in
`create_task` and `update_task`: if a `project_id` is given, it must belong to the same user.

<details><summary>Hint 1</summary>

You already wrote a function that finds a project *only if it belongs to the user*, and raises
`NotFoundError` otherwise: `get_project`. Call it.
</details>

<details><summary>Hint 2</summary>

Which status code should user B get: 404 or 422? Either can be defended, but whichever you choose
must **not** reveal whether project N exists for someone else. Test with a project id that exists
for user A *and* one that doesn't exist at all: the two responses must be identical.
</details>

### B5. Filter tasks by project

Add an optional `project_id` query parameter to `GET /api/v1/tasks`, like the `done` filter
(module 6), with a test.

### B6. Deleting a project

Implement your decision from B1.2, and test it through the API: create a project with a task,
delete the project, then fetch the task.

✅ **Check:** your test **fails**, even though the foreign key says `ondelete=...`. The task
still points at a project that no longer exists.

<details><summary>Why? And what to do</summary>

`ondelete="CASCADE"` / `"SET NULL"` is carried out **by the database**. PostgreSQL always does it.
SQLite only does it when each connection first runs `PRAGMA foreign_keys=ON`, and this app doesn't.
(Check: in the SQL shell, `PRAGMA foreign_keys;` returns `0`.) Two options:

- **Handle it in `delete_project` yourself**: update or delete the project's tasks first, in the
  same transaction. This works on every database. Recommended.
- **Turn on the pragma for the app's engine** (search "SQLAlchemy SQLite foreign key pragma
  event"). Careful: only for the engine in `app/db/session.py`. If you enable it for *every*
  engine, Alembic's SQLite table rebuilds (`batch_alter_table`) can trigger the cascades and
  silently delete rows during a migration.

Write down which you chose, and why.
</details>

✅ **Check:** the test passes, and so does everything else. Commit.

---

## Check your understanding

<details><summary>1. Why is checking the id in the URL not enough to prevent IDOR?</summary>

Clients also send ids **inside** request bodies and query strings (`project_id`). Every id that
refers to another object must be checked against the current user, wherever it comes from.
</details>

<details><summary>2. Why add `project_id` as nullable first?</summary>

Existing tasks have no project. A nullable column needs no made-up value for them, and the
migration is simple and safe. Making it required can be a later step, once all data is ready.
</details>

<details><summary>3. Your B6 test passed on SQLite with the pragma on. Will it pass on PostgreSQL?</summary>

Yes: PostgreSQL always enforces foreign keys, so the `ondelete` rule runs there too. (The reverse
was the problem: code that relied on `ondelete` would work in production but not on SQLite.)
</details>

## Done when

- [ ] Projects have full CRUD with owner-only access, with tests
- [ ] Tasks can belong to a project; users can't attach tasks to other users' projects (tested)
- [ ] Tasks can be filtered by project
- [ ] Deleting a project does what you decided, and a test proves it
- [ ] Migrations, `alembic check`, tests and lint all pass
- [ ] Committed and merged into `master`

Then ask Claude for a code review of the whole branch (`git diff master` shows everything you
changed), before you merge.

---

**Next:** [Module 13: Shipping it: CI and deployment](13-shipping.md) · [Course overview](../LEARN.md)
