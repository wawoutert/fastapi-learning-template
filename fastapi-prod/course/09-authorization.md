# Module 9: Authorization: what may you do?

> **You'll learn:** the difference between *who you are* and *what you may do*, why the app answers
> 404 instead of 403 for other people's data, and how to add a role with its own permissions.
> **Time:** 1.5 h · **Builds on:** module 8 · **Branch:** `m09-authorization`

---

## How it works

### Authentication vs authorization

| | Question | Fails with |
|---|---|---|
| **Authentication** (module 8) | *Who* are you? | **401** Unauthorized: "log in first" |
| **Authorization** (this module) | *What* may you do? | **403** Forbidden: "you're logged in, but not allowed" |

(Yes, the names are confusing: HTTP's "401 Unauthorized" actually means *unauthenticated*.)

### Ownership: filter in the query

Every task belongs to a user (`owner_id`). Look at `get_task` in `app/services/tasks.py`:

```python
select(Task).where(Task.id == task_id, Task.owner_id == owner_id)
```

The ownership check is **part of the query**. Another user's task simply isn't found, so the
answer is **404**, not 403. A 403 would confirm "task 42 exists, it's just not yours", which
leaks information and lets an attacker map out your data by trying ids.

### IDOR: the most common API vulnerability

If that `owner_id` condition were missing, anyone could read any task by changing the number in
the URL. This is called **IDOR** (Insecure Direct Object Reference). "Broken access control" is
number one on the OWASP Top 10 list of web security risks. The defence: **every** query for
user data filters by owner, and **tests** prove it, as two different users.

### Roles

Some actions aren't about owning a thing but about *who you are*: an administrator may see all
users. That's a **role**. Here you'll add the simplest kind: a yes/no `is_admin` flag. For a
role check, 403 *is* the right answer: the endpoint's existence is no secret, and the client
needs to know that logging in again won't help.

### Permissions take effect immediately

`get_current_user` loads the user from the database on **every** request (module 8). So when you
make someone an admin, or deactivate them, it applies to their very next request, without them
logging in again. If the token itself carried "is_admin", the change would only apply when the
token expires.

---

## Find it in the code

- `app/services/tasks.py`: find every query that reads or changes tasks. Does each one filter by
  owner? (`update_task` and `delete_task` call `get_task`: does that count?)
- `tests/test_tasks.py`, `test_users_cannot_see_each_others_tasks`: which operations does it check?

---

## Hands-on

```powershell
git switch -c m09-authorization
```

### Step 1: Try it as two users

In `/docs`: log in as user A and create a task; note its id. Click **Authorize** → **Logout**,
log in as user B, and try `GET`, `PATCH` and `DELETE` on A's task.

✅ **Check:** all three give **404**, exactly as if the task didn't exist.

### Step 2: Break it on purpose

In `get_task` in `app/services/tasks.py`, remove `, Task.owner_id == owner_id` from the query.
Then:

```powershell
uv run pytest
```

✅ **Check:** exactly one test fails: `test_users_cannot_see_each_others_tasks`. That test is the
safety net: without it, this security hole would ship. Repeat Step 1 now: user B can read, change
and delete A's task.

**Put the condition back**, and confirm all tests pass.

### Step 3: Add the admin flag

Add an `is_admin` column to the `User` model (yes/no, default `False`), with a migration. Use
module 7: what must existing users get?

✅ **Check:** `alembic check` is clean, and `uv run pytest` passes.

### Step 4: A "forbidden" error

The app has error classes for 401, 404 and 409 in `app/core/exceptions.py`, but none for 403.
Add `PermissionDeniedError` with status 403 and code `"forbidden"`.

<details><summary>Hint</summary>

Copy `NotFoundError`, and change the status and the code. The existing handler for `AppError`
handles every subclass automatically. Why does that work?
</details>

### Step 5: An admin-only dependency

In `app/api/deps.py`, write a dependency `get_admin_user` that builds on `CurrentUser`: it returns
the user if they're an admin, and raises your `PermissionDeniedError` otherwise. Give it an alias
`AdminUser`, like `CurrentUser`.

<details><summary>Hint</summary>

A dependency can depend on another dependency: `async def get_admin_user(user: CurrentUser) -> User:`.
Then `AdminUser = Annotated[User, Depends(get_admin_user)]`.
</details>

### Step 6: The admin endpoint

Create `app/api/routes/admin.py` with `GET /api/v1/admin/users`: a list of all users (as
`UserRead`), for admins only. Include the router in `app/main.py` (module 2).

<details><summary>Hint: the endpoint</summary>

```python
@router.get("/users", response_model=list[UserRead])
async def list_users(admin: AdminUser, session: SessionDep):
    ...
```

The query: `select(User).order_by(User.id)`. Use `session.scalars(...)` and `.all()`, as in the
tasks service. A real app would put that query in a service; here it's fine to keep it short.
</details>

✅ **Check:** in `/docs`, the endpoint gives **403** with `"code": "forbidden"` for your user.

### Step 7: Make yourself an admin

There's no endpoint to make someone admin (and there shouldn't be one that anybody can call).
Use SQL:

```powershell
uv run python -m sqlite3 app.db
```
```sql
UPDATE users SET is_admin = 1 WHERE email = 'you@example.com';
```

✅ **Check:** call the endpoint again **with the same token**: now you get the list of users.
No new login was needed. Why? (See "Permissions take effect immediately".)

### Step 8: Tests

Write `tests/test_admin.py`:
1. A normal user gets 403 with code `forbidden`.
2. An admin sees all users.

For test 2, the test must make a user admin **in the test database**. The `app` fixture gives you
the app, and through it a database session.

<details><summary>Hint 1: a helper that makes someone admin</summary>

```python
from sqlalchemy import update
from app.models import User

async def make_admin(app, email):
    async with app.state.sessionmaker() as session:
        await session.execute(update(User).where(User.email == email).values(is_admin=True))
        await session.commit()
```
</details>

<details><summary>Hint 2: using it</summary>

A test can ask for both fixtures: `async def test_admin_sees_all_users(app, client):`. Register two
users with `register_and_login`, make one admin, and call the endpoint with that one's headers.
</details>

✅ **Check:** both pass. Remove the `if not user.is_admin` check for a moment: test 1 must fail.

---

## Check your understanding

<details><summary>1. User B asks for user A's task. Why 404 and not 403?</summary>

403 would confirm the task exists. 404 reveals nothing, so ids can't be probed.
</details>

<details><summary>2. A normal user calls the admin endpoint. Why is 403 fine here?</summary>

The endpoint's existence is no secret, and the answer depends on *who you are*, not on a hidden
object. 403 tells the client that logging in again won't help.
</details>

<details><summary>3. What's the risk of putting `is_admin` inside the JWT instead of reading it from the database?</summary>

Removing someone's admin rights wouldn't take effect until their token expires. The token would
keep saying "admin" for up to 30 minutes.
</details>

## Done when

- [ ] You've broken the owner check, seen the test catch it, and restored it
- [ ] `is_admin` exists, with a migration
- [ ] `GET /api/v1/admin/users` gives 403 for normal users and works for admins
- [ ] Tests for both, each seen failing once
- [ ] `uv run pytest` and `uv run ruff check .` pass; committed and merged into `master`

---

**Next:** [Module 10: Configuration and secrets](10-configuration.md) · [Course overview](../LEARN.md)
