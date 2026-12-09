# Module 11: Errors, logs and observability

> **You'll learn:** how errors become clean responses, how to trace one request through the logs,
> and how to find out *why* something broke on a server you can't debug on.
> **Time:** 1 h · **Builds on:** module 10 · **Branch:** `m11-observability`

---

## How it works

### From exception to response

Services raise plain Python exceptions like `NotFoundError("Task 7 not found")`. They don't know
about HTTP (module 5). **Exception handlers** in `app/core/exceptions.py` turn them into responses:

```
service raises NotFoundError      →  handler  →  404  {"error": {"code": "not_found", "message": "...", "request_id": "..."}}
FastAPI finds invalid input       →  handler  →  422  {"error": {"code": "validation_error", ..., "details": [...]}}
anything unexpected (a bug)       →  middleware → 500  {"error": {"code": "internal_error", "message": "Internal server error", ...}}
```

**Every** error has the same shape, so a client can handle all of them with one piece of code.
And for a 500, the client gets **no** details: a stack trace can reveal file paths, library
versions, even data. The details go to the **log**, where only you can see them.

### Middleware: around every request

**Middleware** is code that wraps *every* request. `request_context_middleware` in
`app/core/middleware.py`:

```
request in  →  pick a request ID, start a timer
                 → everything else: routing, dependencies, your endpoint
            ←  on an unexpected exception: log it, turn it into a 500
response out ← add X-Request-ID header, write one log line with status and duration
```

### Request IDs

When thousands of requests per second write to the same log, you need a way to find the lines of
*one* request. Each request gets an ID. If the incoming request already has an `X-Request-ID`
header (load balancers often add one), it's reused, so the same ID follows the request across
systems. The ID appears in the response header, in every error body, and on every log line. A user
reports "it failed", you ask for the ID, and you find the whole story.

How does a log line deep inside a service know the ID? Through a `ContextVar` (in
`app/core/logging.py`): a variable that holds a separate value for each request being handled,
even when many are handled at the same time.

### Log levels and formats

| Level | For |
|---|---|
| `DEBUG` | detail you only want while investigating |
| `INFO` | normal events: a request was handled, the app started |
| `WARNING` | something odd, but handled |
| `ERROR` | something failed |

Locally, logs are readable text. Everywhere else they're **JSON**, one object per line, because
log platforms (Datadog, Grafana Loki, CloudWatch, ...) can then search fields like
`status >= 500` or `duration_ms > 1000`.

### Health checks

Hosting platforms ask your app regularly "are you OK?":
- `/health/live`: *is the process alive?* Never checks anything else. If this fails, the platform
  restarts the app.
- `/health/ready`: *can you handle traffic?* Checks the database. If this fails, the platform
  stops sending requests to this copy of the app, but doesn't restart it.

Why the split? If "live" checked the database, a short database hiccup would make the platform
restart **every** copy of your app at once, turning a hiccup into an outage.

---

## Find it in the code

- `app/core/exceptions.py`: how many handlers are there? Which one adds a `WWW-Authenticate` header?
- `app/core/middleware.py`: find where the request ID is chosen, and where the 500 is made.
- `app/main.py`: when are logs JSON, and when text?

---

## Hands-on

```powershell
git switch -c m11-observability
```

### Step 1: Follow one request

Make any request in `/docs`, and copy the `x-request-id` from the **response headers**.

✅ **Check:** find that ID in the server terminal, on a line like:

```
2026-12-09 23:19:24,492 INFO    app.request: request request_id=25d792dde1dc44629e8e1fa08f475528 method=GET path=/health/live status=200 duration_ms=10.62
```

### Step 2: Bring your own ID

```powershell
curl.exe -i http://localhost:8000/health/live -H "X-Request-ID: my-first-trace"
```

✅ **Check:** the response header is `x-request-id: my-first-trace`, and so is the log line.

### Step 3: Cause a 500 on purpose

In `app/api/routes/playground.py`, make `ping` raise an error instead of returning:

```python
raise RuntimeError("boom")
```

Call it with your own request ID:

```powershell
curl.exe -i http://localhost:8000/api/v1/playground/ping -H "X-Request-ID: boom-test-1"
```

✅ **Check:** the client sees **only**:

```
HTTP/1.1 500 Internal Server Error
...
{"error":{"code":"internal_error","message":"Internal server error","request_id":"boom-test-1"}}
```

...while the server terminal shows `Unhandled error` with `request_id=boom-test-1`, and a full
traceback ending in `RuntimeError: boom`, including the file and line in `playground.py`.

Now run `uv run pytest`. ✅ **Check:** your `test_ping` from module 3 fails. Your tests caught the
"bug". Restore `ping`.

### Step 4: Choose the log format yourself

Right now, the format depends only on `ENVIRONMENT`. Sometimes you want JSON locally (to test
what production will see), or readable text on a server while debugging. Add a setting
`LOG_FORMAT` with the values `text` or `json`. When it's not set, keep the current behavior.

<details><summary>Hint 1: the setting</summary>

In `Settings`: `log_format: Literal["text", "json"] | None = None`. `None` means "not set".
</details>

<details><summary>Hint 2: using it</summary>

In `create_app`, `configure_logging` gets `json_logs=...`. Make that: use `log_format` if it's
set, otherwise the existing rule based on `environment`.
</details>

✅ **Check:** with `LOG_FORMAT=json` in `.env` (and a restart), the request lines look like:

```
{"ts": "2026-12-09T22:20:45.436688+00:00", "level": "INFO", "logger": "app.request", "msg": "request", "request_id": "f457c16506c840cca6adf0928e030eea", "method": "GET", "path": "/health/live", "status": 200, "duration_ms": 8.98}
```

Remove `LOG_FORMAT` again (or set it to `text`). Add a test, too: settings with `log_format="json"`
in `local` must lead to JSON logs. (Tip: put the decision in a small function of its own, so it's
easy to test without starting anything.)

### Step 5: Who made this request?

The request log line says what happened, but not **who** did it. Add the user's id to the request
log line (for requests by a logged-in user).

The user is known in `get_current_user` (a dependency), but the log line is written in the
middleware. How do you get the id from one to the other?

**Try it with a ContextVar first**, the same mechanism the request ID uses:
1. In `app/core/logging.py`, add `user_id_ctx: ContextVar[int | None] = ContextVar("user_id", default=None)`.
2. In `get_current_user`, call `user_id_ctx.set(user.id)` before returning.
3. In the middleware, add `"user_id": user_id_ctx.get()` to the logged fields.

✅ **Check:** call `/users/me` while logged in. The log line says `user_id=None`. It doesn't work!

<details><summary>Why not?</summary>

The middleware runs the rest of the request (your endpoint and its dependencies) as a **separate
task**. A task gets a *copy* of the context variables when it starts: it can see the request ID
(set before it started), but changes it makes don't flow back to the middleware.
The request ID works only because it's set *before* the rest starts.
</details>

**Now do it with `request.state`**: a place on the request object itself, which the middleware and
the dependencies share.

<details><summary>Hint</summary>

Give `get_current_user` a `request: Request` parameter (FastAPI fills it in automatically), and set
`request.state.user_id = user.id`. In the middleware: `getattr(request.state, "user_id", None)`
(not every request has a logged-in user). Remove the ContextVar attempt.
</details>

✅ **Check:** the line for `/users/me` now ends with `user_id=1` (your id); for `/health/live` it
says `user_id=None`.

### Step 6: Ready?

```powershell
curl.exe -i http://localhost:8000/health/ready
```

✅ **Check:** `{"status":"ok"}`. Read `ready()` in `app/api/routes/health.py`: what would make it
answer 503, and why does it log the error instead of returning it to the caller?

---

## Check your understanding

<details><summary>1. Why does the client get no details about a 500?</summary>

Details like stack traces leak internals (paths, versions, sometimes data) to anyone, including
attackers. The client gets a request ID; the details are in the log, linked by that ID.
</details>

<details><summary>2. Why are production logs JSON?</summary>

So log platforms can search and filter on fields (status, duration, user id) instead of grepping
text, and so multi-line content like tracebacks stays inside one log record.
</details>

<details><summary>3. Why should /health/live never check the database?</summary>

A failing liveness check makes the platform restart the app. If it checked the database, a brief
database problem would restart every copy of the app at once, making things worse, not better.
</details>

## Done when

- [ ] You can find any request in the logs by its ID, including your own IDs
- [ ] You've caused a 500 and found its traceback by ID; `ping` is restored
- [ ] `LOG_FORMAT` works, with a test
- [ ] Request log lines include the user id, via `request.state`
- [ ] `uv run pytest` and `uv run ruff check .` pass; committed and merged into `master`

---

**Next:** [Module 12: Capstone: projects](12-capstone-projects.md) · [Course overview](../LEARN.md)
