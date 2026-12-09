# Module 4: Validating data with schemas

> **You'll learn:** how Pydantic schemas control what may come **in** to your API and what goes
> **out**, and why that's a security feature, not just tidiness.
> **Time:** 1 h · **Builds on:** module 3 · **Branch:** `m04-schemas`

---

## How it works

### A schema is a contract

A **schema** describes the shape of data: which fields, which types, which rules. In this app
they're Pydantic classes in `app/schemas.py`:

```python
class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
```

When an endpoint has a parameter of a schema type, FastAPI reads the JSON **body** into it:

```python
async def create_task(data: TaskCreate, ...):   # ← body is validated before this runs
```

If the body doesn't fit, your function **never runs**. The client gets a 422 that lists every
problem. Your code can trust `data` completely.

### Input schemas and output schemas

| Kind | Example | Job |
|---|---|---|
| **Input** | `TaskCreate`, `TaskUpdate`, `UserCreate` | Reject anything that isn't allowed |
| **Output** | `TaskRead`, `UserRead` | Decide exactly what the client gets to see |

The output schema is set with `response_model=...` on the route. FastAPI passes your return value
through it, and **drops every field that isn't in the schema**.

### Schemas are not the database models

`app/models/user.py` (the database table) has `hashed_password`. `UserRead` (the API output) does
not. Keeping the two separate means the database can store things the API must never show, and
either can change without breaking the other. You'll see what happens without this protection in
Step 3.

### PATCH: "only change what was sent"

`TaskUpdate` makes every field optional (default `None`), and the service applies only the
fields the client **actually sent**:

```python
data.model_dump(exclude_unset=True)    # in app/services/tasks.py
```

`{"done": true}` changes only `done`; the title is left alone. Pydantic remembers which fields
were *set* and which just got their default. That's also why `TaskUpdate` has a validator that
rejects an explicit `{"title": null}`: "not sent" means "leave it alone", but an explicit `null`
would try to erase a required field.

---

## Find it in the code

- `app/schemas.py`: which rules apply to a new user's password? To a task title?
- `app/api/routes/auth.py`: which `response_model` does `/users/me` use? Which fields will the
  client see?
- `app/schemas.py`, `TaskUpdate._not_null_if_sent`: read its comment. Which fields does it
  protect, and why is `description` *not* in the list?

---

## Hands-on

```powershell
git switch -c m04-schemas
```

### Step 1: Find the bug

In `/docs`, log in and create a task with this body:

```json
{"title": "   "}
```

✅ **Check:** it's accepted (201), with a title that is just three spaces. Is that a valid task
title? `min_length=1` didn't stop it, because three spaces *are* three characters.

### Step 2: Write the test first

In `tests/test_tasks.py`, add a test: creating a task whose title is only spaces returns **422**.

✅ **Check:** your test **fails** (it gets 201). That failing test *is* the bug, written down.
Writing it before the fix proves the test can catch the bug.

### Step 3: Fix it

Pydantic can strip spaces from the start and end of every string *before* checking the rules.
Then `"   "` becomes `""`, which fails `min_length=1`.

<details><summary>Hint 1</summary>

Look for a setting in Pydantic's `ConfigDict` with "strip" and "whitespace" in its name.
`ORMModel` in the same file shows how `model_config = ConfigDict(...)` is used.
</details>

<details><summary>Hint 2</summary>

```python
model_config = ConfigDict(str_strip_whitespace=True)
```

Which schemas need it? Think about creating **and** changing a task.
</details>

✅ **Check:**
- your test passes, and the rest of `uv run pytest` still passes
- in `/docs`, `"   "` now gives 422 with `String should have at least 1 character`
- `"  hello  "` is saved as `"hello"`

Add two more tests: `"  hello  "` is stored as `"hello"`, and `PATCH` with `{"title": "  "}` also
gives 422.

### Step 4: An experiment: remove the output schema

This step shows why output schemas matter. **You'll undo it at the end.**

In `app/api/routes/auth.py`, change

```python
@router.get("/users/me", response_model=UserRead)
```

to

```python
@router.get("/users/me")
```

Wait for the reload. Then call `/users/me` in `/docs` (logged in).

✅ **Check:** the response now contains `hashed_password`, `updated_at`, and everything else
in the database row, something like:

```json
{"is_active": true, "id": 1, "updated_at": "...", "created_at": "...",
 "email": "alice@example.com", "hashed_password": "$argon2id$v=19$m=65536,t=3,p=4$Vuzj1+5a..."}
```

Without an output schema, FastAPI serializes whatever you return. One missing line leaks a
password hash to every client.

**Put `response_model=UserRead` back now.** Then write a test that guards against this ever
happening again: `/users/me` must not contain `hashed_password`.

<details><summary>Hint</summary>

`assert "hashed_password" not in r.json()`. There's already a similar check in
`tests/test_auth.py`, for registration. Find it, and do the same for `/users/me`.
</details>

✅ **Check:** your new test passes. Remove `response_model=UserRead` again for a moment: does
your test catch it? Then put it back for good.

### Step 5: Read a validation error carefully

Send this body to `POST /api/v1/auth/register`:

```json
{"email": "not-an-email", "password": "short"}
```

✅ **Check:** you get **one** 422 response that lists **both** problems in `details`, each with
its own `loc`. Validation doesn't stop at the first error, so the client can fix everything at once.

---

## Check your understanding

<details><summary>1. Why validate input with a schema instead of with `if` statements in the endpoint?</summary>

The rules are declared in one place, run before your code, produce consistent 422 errors, *and*
appear in `/docs` and `openapi.json` automatically. Hand-written checks give none of that.
</details>

<details><summary>2. What exactly does `response_model` protect against?</summary>

Accidentally sending fields the client must not see (like `hashed_password`), for example after
someone adds a column to the model. Only fields in the output schema leave the server.
</details>

<details><summary>3. In a PATCH, what's the difference between leaving out `title` and sending `"title": null`?</summary>

Left out: not set, so the title stays unchanged (`exclude_unset`). Sent as `null`: an explicit
request to set it to nothing, which `TaskUpdate` rejects, because a task must have a title.
</details>

## Done when

- [ ] Titles of only spaces are rejected when creating and when changing a task, with tests
- [ ] Surrounding spaces are stripped, with a test
- [ ] `/users/me` has `response_model=UserRead` again, and a test makes sure the hash never leaks
- [ ] `uv run pytest` and `uv run ruff check .` pass
- [ ] Committed and merged into `master`

---

**Next:** [Module 5: Layers and dependency injection](05-layers.md) · [Course overview](../LEARN.md)
