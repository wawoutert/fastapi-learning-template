# Exercise 8: Add projects

**Goal:** users can create **projects** and put tasks in them. This is a whole new resource:
a new table, a relationship, a new set of endpoints, and, most importantly, the authorization
rules that keep users out of each other's data.

**Read first:** all of LEARN.md · **Builds on:** exercises 1–7 · **Branch:** `ex08-projects`

This exercise is longer and gives fewer hints: you've done each kind of step before. Commit after
each part, so you can always go back.

---

## Part A: Projects on their own

### A1. Model

Create `app/models/project.py` with a `Project` table: `id`, `owner_id` (foreign key to `users`),
`name` (required, max 100 characters), plus timestamps. Use `app/models/task.py` as your template.

Then import it in `app/models/__init__.py`.

✅ **Check:** why must every model be imported in `__init__.py`? Find the comment there. (If you
forget, the autogenerate in A2 won't see your new table at all.)

### A2. Migration

Generate, **read**, and apply the migration: exercise 5, Steps 3–5.

✅ **Check:** `alembic check` reports no differences, and downgrading and upgrading both work.

### A3. Schemas

Add `ProjectCreate` (`name`), `ProjectUpdate` (`name`, optional, not null if sent) and
`ProjectRead` to `app/schemas.py`.

### A4. Service

Create `app/services/projects.py` with `list_projects`, `get_project`, `create_project`,
`update_project` and `delete_project`. Copy the patterns from `app/services/tasks.py`.

✅ **Check:** find the line in `get_task` that makes another user's task return 404. Does your
`get_project` have the same protection?

### A5. Routes

Create `app/api/routes/projects.py` with prefix `/projects`. Then register the router in
`app/main.py`; look for where `tasks.router` is included.

✅ **Check:** the new endpoints appear in `/docs`.

### A6. Tests

Create `tests/test_projects.py`. At minimum: create/read/update/delete, a 422 for an empty name,
and **another user gets 404** on every endpoint for your project. Copy
`test_users_cannot_see_each_others_tasks`.

✅ **Check:** everything passes, including the migration test from exercise 6. Commit.

---

## Part B: Putting tasks in projects

### B1. Design decisions

Decide, and write down your answers before coding:
1. Must every task be in a project, or is it optional? (Optional is kinder to existing tasks.
   Why?)
2. What happens to its tasks when a project is **deleted**: deleted too, or kept without a project?

### B2. Model and migration

Add `project_id` to `Task`: a foreign key to `projects.id`, nullable if you chose optional.
Generate, read, apply.

<details><summary>Hint: what about existing tasks?</summary>

If the column is nullable, existing tasks simply get `NULL` (no project). If you made it required,
what value would existing tasks get? This is why "optional" is usually the right first step.
</details>

### B3. Schemas

Add `project_id` to `TaskCreate`, `TaskUpdate` and `TaskRead`.

### B4. 🔒 The security step: don't skip this

Try this in `/docs` before writing more code:
1. As user A, create a project. Note its id.
2. As user B, create a task with **user A's** `project_id`.

If that works, user B just put data into user A's project. This bug class is called **IDOR**
(Insecure Direct Object Reference), and it's one of the most common API vulnerabilities.

Fix it in `create_task` and `update_task`: if a `project_id` is given, check that the project
belongs to the same user.

<details><summary>Hint 1</summary>

You already wrote a function that finds a project *only if it belongs to the user*, and raises
`NotFoundError` otherwise. Call it.
</details>

<details><summary>Hint 2</summary>

Which status code should user B get: 404 or 422? There's no single right answer, but whatever
you choose must **not** reveal whether project N exists for someone else.
</details>

✅ **Check:** write the test first (user B + user A's project → rejected), see it fail, then fix.

### B5. Filter tasks by project

Add an optional `project_id` query parameter to `GET /api/v1/tasks`, like the `done` filter.

### B6. Deleting a project

Implement your decision from B1, question 2, and test it.

<details><summary>Hint: "ondelete didn't do anything!"</summary>

`ondelete="CASCADE"` / `"SET NULL"` on a foreign key is carried out **by the database**. SQLite
ignores foreign keys unless each connection runs `PRAGMA foreign_keys=ON`. PostgreSQL always
enforces them. Two options:
- handle it in `delete_project` yourself (update or delete the tasks first), which works everywhere
- or enable the pragma for SQLite (search for "SQLAlchemy SQLite foreign key pragma event")

Either is fine. Write down which you chose, and why.
</details>

## Done when

- [ ] Projects have full CRUD with owner-only access
- [ ] Tasks can belong to a project; users can't attach tasks to other users' projects
- [ ] Tasks can be filtered by project
- [ ] Deleting a project does what you decided, and a test proves it
- [ ] Migrations, tests, lint all pass; committed

Then ask Claude for a code review of the whole branch: `git diff master` shows everything you changed.
