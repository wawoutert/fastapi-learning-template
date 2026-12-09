# Module 5: Layers and dependency injection

> **You'll learn:** how one request travels through the layers of the app, and how FastAPI's
> dependency injection hands each function what it needs.
> **Time:** 45 min · **Builds on:** module 4 · **Branch:** `m05-layers`

---

## How it works

### Layers: each with one job

```
route     app/api/routes/tasks.py     HTTP in, HTTP out. Thin: no SQL, no business rules.
  ↓
service   app/services/tasks.py       Business logic: plain Python, knows nothing about HTTP.
  ↓
database  app/models/ + SQLAlchemy    Tables and queries.
```

A route reads the request, calls a service, and returns the result. The service doesn't know
it's being called from a web request: it could just as well be called from a command-line script
or a background job. That separation keeps each file small, and lets you change one layer without
touching the others.

### Dependencies: "I need X", and FastAPI provides it

Look at this signature from `app/api/routes/tasks.py`:

```python
async def create_task(data: TaskCreate, user: CurrentUser, session: SessionDep):
```

The function doesn't create a database session or work out who's logged in. It **declares** that it
needs them, and FastAPI provides them. That's **dependency injection**. Behind the names
(in `app/api/deps.py`):

```python
SessionDep  = Annotated[AsyncSession, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]
```

`Depends(get_db)` means: "before calling the endpoint, call `get_db`, and pass in its result."
Dependencies can have dependencies themselves: `get_current_user` needs a token **and** a session.
FastAPI works out the whole tree and calls everything in the right order.

### Dependencies with setup and cleanup: `yield`

```python
async def get_db(request: Request):                            # (simplified)
    async with request.app.state.sessionmaker() as session:   # setup: open a session
        yield session                                          # ← the endpoint runs here
                                                               # cleanup: session is closed
```

Code before `yield` runs before the endpoint. When the endpoint has finished, the function
continues after `yield`, and the `async with` block closes the session. That cleanup happens even
if the endpoint raised an error. (The real `get_db` also rolls back in that case: see its
`except`.) Perfect for "open, use, always close".

### One result per request

If several functions in one request ask for the same dependency, FastAPI calls it **once** and
shares the result. `get_current_user` and your endpoint both ask for `SessionDep`, and they get
the **same** session. You'll see that in Step 1.

### Shared resources: the lifespan

The database **engine** (which manages a pool of connections) is created once, when the app
starts, in `lifespan()` in `app/main.py`, and closed when it stops. Creating it per request would
be slow; creating it when the module is imported would make it impossible for tests to use their
own database. Each request then gets a cheap **session** from that engine via `get_db`.

---

## Find it in the code

- `app/api/deps.py`: draw the dependency tree for `create_task` on paper. Which dependencies
  does `get_current_user` itself need?
- `app/main.py`: what does `lifespan` create, and what does it do at shutdown?
- `app/services/tasks.py`: confirm there's no `fastapi` import anywhere in the file.

---

## Hands-on

```powershell
git switch -c m05-layers
```

### Step 1: Trace a request

Add **temporary** `print` statements to see the order things happen in:

| File | Where | Print |
|---|---|---|
| `app/api/deps.py` | `get_db`, first line | `"1. get_db: opening session"` |
| `app/api/deps.py` | `get_db`, right after `yield session` | `"6. get_db: closing session"` |
| `app/api/deps.py` | `get_current_user`, first line | `"2. get_current_user: checking token"` |
| `app/api/routes/tasks.py` | `list_tasks`, first line | `"3. route: list_tasks called"` |
| `app/services/tasks.py` | `list_tasks`, first line | `"4. service: building query"` |
| `app/services/tasks.py` | `list_tasks`, before `return` | `"5. service: got rows"` |

Then call `GET /api/v1/tasks` in `/docs` (logged in), and look at the server terminal.

✅ **Check:** you see 1 to 6 in order:

```
1. get_db: opening session
2. get_current_user: checking token
3. route: list_tasks called
4. service: building query
5. service: got rows
6. get_db: closing session
```

Notice that `get_db` ran **once**, although both `get_current_user` and the route need a session.

Now call `GET /health/live`. ✅ **Check:** nothing is printed. Why not?

<details><summary>Answer</summary>

`live()` declares no dependencies, so no session is opened and no user is checked. Dependencies
only run for endpoints that ask for them.
</details>

**Remove all the prints** before you continue (`git diff` shows where they are).

### Step 2: Write your own dependency

`list_tasks` declares `limit` and `offset` itself. Every future list endpoint (users, projects...)
would need the same two parameters with the same rules. That's a job for a dependency.

In `app/api/deps.py`, create a **pagination dependency** that reads `limit` and `offset` from the
query string (with the same rules as now) and returns both. Then use it in `list_tasks`.

<details><summary>Hint 1: the shape</summary>

A dependency is just a function. Its parameters are read from the request exactly like an
endpoint's: so `limit: Annotated[int, Query(ge=1, le=100)] = 20` works in a dependency too.
Return an object with `limit` and `offset`. A small `@dataclass` is perfect.
</details>

<details><summary>Hint 2: the alias</summary>

Follow the pattern of `SessionDep`:

```python
PaginationDep = Annotated[Pagination, Depends(get_pagination)]
```

In the route: `page: PaginationDep`, then use `page.limit` and `page.offset`.
</details>

✅ **Check:**
- `uv run pytest` passes **without changing any test**. That's what a refactor is: different code,
  same behavior, and the tests prove it.
- `/docs` still shows `limit` and `offset` for `GET /api/v1/tasks`, with the same defaults and limits.
- `?limit=1000` still gives 422.

---

## Check your understanding

<details><summary>1. Why shouldn't a service function receive the `Request` object or raise `HTTPException`?</summary>

Then it would only work inside a web request. Services stay plain Python, so they can be reused
(scripts, background jobs) and tested without HTTP. They raise domain errors like `NotFoundError`,
and the error handlers translate those into HTTP responses (module 11).
</details>

<details><summary>2. What runs after `yield` in `get_db`, and when?</summary>

The `async with` block ends, which closes the session (and rolls back anything not committed).
It runs after the endpoint has finished, also when the endpoint raised an error.
</details>

<details><summary>3. Why is the engine created in `lifespan` and not at the top of a module?</summary>

Top-level code runs at import time, with whatever settings exist then. Tests couldn't give each
test its own database, and the connections couldn't be closed cleanly on shutdown.
</details>

## Done when

- [ ] You've traced a request and can explain the order 1–6
- [ ] All the trace prints are removed
- [ ] `list_tasks` uses your pagination dependency; all tests pass unchanged
- [ ] `uv run ruff check .` passes; committed and merged into `master`

---

**Next:** [Module 6: Databases and the ORM](06-database.md) · [Course overview](../LEARN.md)
