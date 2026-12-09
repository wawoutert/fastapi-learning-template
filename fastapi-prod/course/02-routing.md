# Module 2: Your first endpoints

> **You'll learn:** how a URL reaches your Python function, and how FastAPI reads path and query
> parameters from your type hints.
> **Time:** 45 min · **Builds on:** module 1 · **Branch:** `m02-routing`

---

## How it works

### From request to function

When a request arrives, FastAPI looks at its **method** and **path** and finds the function
registered for that combination. That pairing is a **route** (or **endpoint**):

```python
@router.get("/live")          # ← method GET + path "/live" (plus the router's prefix)
async def live():             # ← the function that handles it
    return {"status": "ok"}   # ← a dict becomes a JSON response body
```

The `@router.get(...)` line is a **decorator**: it registers the function below it with the router.
FastAPI never needs you to call `live()` yourself; it calls it when a matching request arrives.

### Routers and prefixes

Endpoints are grouped in **routers**, one file per topic in `app/api/routes/`. A router can have a
**prefix** that's put in front of all its paths. `app/main.py` then includes the routers, and can
add another prefix:

```
api_v1 = APIRouter(prefix="/api/v1")          # in main.py
tasks.router = APIRouter(prefix="/tasks")     # in routes/tasks.py
@router.get("/{task_id}")                     # in routes/tasks.py
                    ⇒  GET /api/v1/tasks/{task_id}
```

A new router file does nothing until it's **included** in `main.py`.

Why `/api/v1`? Once other programs use your API, you can't change it in a way that breaks them.
When you someday need to, you add `/api/v2` next to it, and old clients keep using v1.

### Where do the inputs come from? Your type hints decide

FastAPI reads your function's parameters and decides where each one comes from:

| You write | FastAPI takes it from | Example URL |
|---|---|---|
| a name that's in the path, `{number}` | the **path** | `/square/7` |
| a simple type (`int`, `str`, `bool`) not in the path | the **query string** | `/greet/Ann?times=3` |
| a Pydantic model | the JSON **body** | (module 4) |

It also **converts and checks** the values using the type hint: `number: int` turns the text `"7"`
into the number `7`, and answers **422** if the text isn't a number. You don't write that code.

`Query(ge=1, le=5)` adds rules: *greater or equal* 1, *less or equal* 5. `Annotated[int, Query(...)]`
is how you attach those rules to a type.

### async def

Endpoints here are `async def`. While one request waits (for the database, for example), the
server can work on others. For now, the rule is: **use `async def` for endpoints, and never do
slow blocking work inside one.** Module 8 shows an example of what that means.

### The docs are generated from your code

FastAPI builds `/openapi.json` (a machine-readable description of your API) from your routes and
type hints. `/docs` displays it. Add an endpoint, and it appears in `/docs` automatically.

---

## Find it in the code

- `app/api/routes/tasks.py`: which parameters of `list_tasks` come from the **query string**?
  Which part of `get_task` comes from the **path**?
- `app/main.py`: find where `tasks.router` is included. What's the full URL of `update_task`?

---

## Hands-on

```powershell
git switch -c m02-routing
```

Make sure the server is running **with `--reload`**.

### Step 1: A first endpoint

Create `app/api/routes/playground.py`. This file is your sandbox for learning; it's not a real
feature.

```python
from fastapi import APIRouter

router = APIRouter(prefix="/playground", tags=["playground"])


@router.get("/ping")
async def ping() -> dict[str, str]:
    return {"message": "pong"}
```

Open http://localhost:8000/api/v1/playground/ping.

✅ **Check:** you get **404**. Why? Look back at "Routers and prefixes" before opening the hint.

<details><summary>Hint</summary>

The router exists, but `main.py` doesn't include it yet. Add `playground` to the import from
`app.api.routes`, and an `api_v1.include_router(...)` line next to the other two.
</details>

✅ **Check:** after the fix (and after the reload finishes), you get `{"message":"pong"}`, and
`/docs` has a new **playground** section. `tags=["playground"]` is what names that section.

### Step 2: A path parameter

Add `GET /playground/square/{number}` that returns the number and its square:

```json
{"number": 7, "square": 49}
```

<details><summary>Hint</summary>

Put `{number}` in the path, and give the function a parameter with the **same name** and the
type `int`. The return type can be `dict[str, int]`.
</details>

✅ **Check:** `/api/v1/playground/square/7` returns 49. Then try `/api/v1/playground/square/abc`:

```json
{"error":{"code":"validation_error","message":"Request validation failed","request_id":"...",
 "details":[{"loc":["path","number"],"msg":"Input should be a valid integer, unable to parse string as an integer","type":"int_parsing"}]}}
```

Read `loc`: the problem is in the **path**, in the parameter **number**. You wrote no validation
code: the type hint did it.

### Step 3: A query parameter with rules

Add `GET /playground/greet/{name}` with an optional query parameter `times` (default 1, at
least 1, at most 5) that repeats the greeting:

```
/api/v1/playground/greet/Ann?times=3   →   {"message": "Hello Ann! Hello Ann! Hello Ann!"}
```

<details><summary>Hint 1</summary>

A parameter that isn't in the path, with a default value, becomes an optional query parameter.
</details>

<details><summary>Hint 2</summary>

```python
times: Annotated[int, Query(ge=1, le=5)] = 1
```

You'll need two more imports: `from typing import Annotated`, and `Query` from `fastapi`.
`" ".join([...] * times)` repeats a list of strings and joins them with spaces.
</details>

✅ **Check:**
- `?times=3` repeats three times; leaving `times` out gives one greeting.
- `?times=9` gives a 422 whose `loc` is `["query","times"]` and whose `msg` is
  `Input should be less than or equal to 5`.

### Step 4: See what FastAPI generated

Open http://localhost:8000/openapi.json and search (`Ctrl+F`) for `greet`.

✅ **Check:** find `"maximum": 5` near `times`. Your `le=5` was turned into documentation that any
client (or code generator) can read.

### Step 5: Watch the reload

Change `"pong"` into `"pong!"` and save. Watch the server terminal.

✅ **Check:** you see `WatchFiles detected changes in 'app\api\routes\playground.py'. Reloading...`,
followed a moment later by `Application startup complete`. Only then does the browser show `pong!`.
Change it back to `"pong"` (module 3 tests for it).

---

## Check your understanding

<details><summary>1. You add a new route file, but /docs doesn't show it. What's the most likely cause?</summary>

The router isn't included in `app/main.py`. (Second guess: the server isn't running with `--reload`.)
</details>

<details><summary>2. How does FastAPI know `number` comes from the path but `times` from the query string?</summary>

`{number}` appears in the path template, so it's a path parameter. `times` isn't in the path, and
it's a simple type, so it's a query parameter.
</details>

<details><summary>3. Why is a validation error a 422 and not a 500?</summary>

The client sent invalid input: that's the client's mistake (4xx), not a bug in the server (5xx).
FastAPI catches it *before* your function runs.
</details>

## Done when

- [ ] `ping`, `square` and `greet` work, and appear in `/docs`
- [ ] You've seen 422 errors for a path and a query parameter, and read their `loc`
- [ ] `uv run pytest` still passes, and `uv run ruff check .` reports no problems
- [ ] Committed (`git add .` then `git commit -m "Module 2: playground endpoints"`) and merged into `master`

---

**Next:** [Module 3: Automated tests](03-testing.md) · [Course overview](../LEARN.md)
