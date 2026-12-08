# Building a production-grade FastAPI app — a guided tour

This repo is a small **Task API** (users sign up, log in, and manage their own to-do items).
The feature set is deliberately boring so you can focus on what makes an app
*production-grade*: structure, configuration, data safety, security, errors, observability,
testing, and deployment.

Work through the lessons in order. Each one points at real files and explains the *why*.
To practise, do the step-by-step exercises in [exercises/](exercises/README.md). Each lesson
below says which exercises go with it. Don't skip them: that's where it sticks.

---

## 0. Run it

```powershell
uv sync                                   # install deps into .venv
Copy-Item .env.example .env               # local config
uv run alembic upgrade head               # create the database schema
uv run uvicorn app.main:app --reload      # start the dev server
```

Open http://localhost:8000/docs. Register a user, click **Authorize**, log in
(username = your email), then create some tasks. Run the tests with `uv run pytest`
and the linter with `uv run ruff check .`.

> **Windows tip:** if `uv sync` fails with "path not found", your folder path is too long
> for Windows. Move the project to a short path like `C:\code\task-api`.

---

## 1. Project structure: layers with one job each

```
app/
  main.py            app factory: wires everything together
  core/              cross-cutting concerns: config, logging, security, errors, middleware
  db/                engine, sessions, Base model
  models/            SQLAlchemy tables      (database shape)
  schemas.py         Pydantic models        (API shape / contract)
  services/          business logic         (plain Python, no HTTP)
  api/deps.py        dependency injection   (session, current user, settings)
  api/routes/        HTTP endpoints         (thin: validate -> call service -> respond)
migrations/          Alembic schema migrations
tests/
```

A request flows **route → service → database**. Routes never write SQL; services never
know about HTTP. Why bother?

- You can test business rules without HTTP, and swap HTTP for a CLI or a queue worker later.
- Each file is small, so changes are local and reviews are easy.
- **Models vs. schemas** are separate on purpose: `User` has `hashed_password`; `UserRead`
  doesn't, so it is *impossible* to leak it in a response.

**Practice:** [exercise 5](exercises/05-add-priority.md) takes one change through every layer;
[exercise 8](exercises/08-add-projects.md) adds a whole new resource.

---

## 2. Configuration — `app/core/config.py`

All config comes from **environment variables**, parsed and validated by `pydantic-settings`.
The same Docker image then runs in dev, staging and prod with different env vars
(the "12-factor app" rule).

Things to notice:
- Types are enforced at startup. `ACCESS_TOKEN_EXPIRE_MINUTES=abc` crashes on boot, not at 2am.
- `SecretStr` keeps secrets out of logs and tracebacks (`repr` shows `**********`).
- The validator **refuses to start** in staging/production with the built-in default JWT secret
  or SQLite. Fail fast and loud beats running insecurely. (It has a gap, though:
  [exercise 4](exercises/04-harden-config.md) has you find and fix it.)
- `create_app(settings)` takes settings as an argument, so tests inject their own.

**Practice:** [exercise 1](exercises/01-explore-the-app.md), step 6 (replace the development
secret), and [exercise 4](exercises/04-harden-config.md).

---

## 3. The app factory and lifespan — `app/main.py`

- **`create_app()`** builds a fresh app. Tests create one per test with an isolated DB.
- **`lifespan`** runs once per worker process at startup and shutdown. Create shared
  resources here (DB engine/pool, HTTP clients, caches) and close them on shutdown. Never
  create them at import time, and never per request.
- Routes live under **`/api/v1`**. When you need breaking changes, ship `/api/v2` alongside.
- `/docs` and `/openapi.json` are switched **off in production**.

---

## 4. Database: async SQLAlchemy 2.0 + Alembic

**Sessions** (`app/api/deps.py: get_db`): one session per request, always closed, rolled back
on error. Services call `commit()` explicitly so a unit of work is obvious.

**Connection pooling** (`app/db/session.py`): `pool_pre_ping` drops dead connections
(e.g. after a DB failover). Pool size is *per worker*: `workers × (pool_size + max_overflow)`
must stay under Postgres's `max_connections`.

**Async gotcha:** in async SQLAlchemy, touching an unloaded attribute raises
`MissingGreenlet` instead of silently querying. That's why sessions use
`expire_on_commit=False` and timestamps are set in Python (`app/db/base.py`).

**Migrations (Alembic)** — never `create_all()` in production. Schema changes are versioned
files you review and commit:

```powershell
uv run alembic revision --autogenerate -m "add priority to tasks"   # generate
# READ the generated file in migrations/versions/ -- autogenerate is a draft, not gospel
uv run alembic upgrade head                                         # apply
uv run alembic downgrade -1                                         # roll back one
```

In deployment, migrations run as a **separate one-off step** before new app versions start
(see the `migrate` service in `docker-compose.yml`), not inside every replica's startup,
where several replicas would race to migrate.

**Safe migration habits:** add columns as nullable or with a server default; never rename or
drop a column in the same release that stops using it (expand → migrate data → contract).

**Watch out:** the tests build their database with `create_all()`, straight from the models, so
they stay green even when a migration is missing. `uv run alembic check` tells you whether the
models and migrations agree.

**Practice:** [exercise 5](exercises/05-add-priority.md) (your first migration) and
[exercise 6](exercises/06-catch-missing-migrations.md) (make the tests catch missing migrations).

---

## 5. Authentication and authorization

Files: `app/core/security.py`, `app/services/users.py`, `app/api/deps.py`.

- **Passwords** are hashed with **Argon2id** (`pwdlib`). Never store or log plaintext; never use
  MD5/SHA for passwords.
- Hashing is intentionally slow CPU work, so it runs in a **threadpool** (`run_in_threadpool`).
  CPU-heavy or blocking code inside `async def` freezes *every* request on that worker.
- **Login** returns the same error for "no such user" and "wrong password", and does a dummy
  hash for unknown emails so response time doesn't reveal which emails exist.
- **JWT access tokens** are short-lived (30 min), signed with a secret, and decoded with an
  explicit `algorithms=[...]` list (so an attacker can't pick `none`).
- **`CurrentUser`** is a dependency: adding `user: CurrentUser` to a route makes it require login.
- **Authorization** is enforced in the query itself (`Task.owner_id == owner_id`). Another
  user's task returns **404, not 403**, so attackers can't probe which IDs exist.
  `tests/test_tasks.py::test_users_cannot_see_each_others_tasks` guards this. Broken access
  control is the #1 web vulnerability (OWASP Top 10), so always test it.
- Duplicate emails are caught by the **database UNIQUE constraint**, not by "check, then insert"
  (which races when two requests arrive at once).

**Practice:** [exercise 3](exercises/03-test-bad-tokens.md) (prove bad tokens are rejected) and
[exercise 8](exercises/08-add-projects.md), part B4 (an authorization bug you'll create and then fix).

---

## 6. Errors — `app/core/exceptions.py`

Every error has **one JSON shape**, so clients can handle errors generically:

```json
{"error": {"code": "not_found", "message": "Task 999 not found", "request_id": "2a19..."}}
```

- Services raise **domain exceptions** (`NotFoundError`, `ConflictError`, ...). They don't know
  about HTTP status codes; the handlers translate.
- Validation errors (422) use the same shape, with `details` per field.
- Unexpected exceptions become a generic **500**. The stack trace is logged on the server
  (with the request ID) and is **never** sent to the client.

---

## 7. Observability: logs, request IDs, health checks

- **Structured logs** (`app/core/logging.py`): readable locally, **one JSON object per line**
  everywhere else so your log platform can search `status>=500` or `duration_ms>1000`.
- **Request IDs** (`app/core/middleware.py`): each request gets an ID (or reuses the incoming
  `X-Request-ID` from your load balancer). It's on every log line, in every error body, and in the
  response header. A user reports an error → you search for one ID → you see the whole story.
- **Health checks** (`app/api/routes/health.py`):
  - `/health/live`: "process is up". Never checks dependencies; otherwise a DB blip makes your
    orchestrator restart every container at once.
  - `/health/ready`: "can serve traffic". Checks the DB; failing it just stops traffic routing.

**Next steps when you're ready:** metrics (Prometheus via `prometheus-fastapi-instrumentator`),
tracing (OpenTelemetry), and error tracking (Sentry). All three plug in at `create_app()`.

---

## 8. Testing — `tests/`

- `conftest.py` builds a **fresh app and empty database per test**, and runs the real lifespan.
  Tests can't affect each other and run in any order.
- Tests go through **HTTP** (`httpx.AsyncClient` + `ASGITransport`, with no real server), so they
  cover routing, validation, auth, serialization and the DB together.
- Test the unhappy paths: bad input, wrong password, someone else's data, page too large.

**Practice:** [exercise 2](exercises/02-measure-coverage.md) (find untested code),
[exercise 3](exercises/03-test-bad-tokens.md) (security tests) and
[exercise 6](exercises/06-catch-missing-migrations.md) (testing the migrations).

> Production teams usually also run the test suite against **real PostgreSQL** in CI
> (e.g. via `testcontainers`), because SQLite differs in subtle ways (types, locking, FK enforcement).

---

## 9. Deployment — `Dockerfile`, `docker-compose.yml`

- **Multi-stage build:** dependencies install in a builder stage. The final image contains only the
  venv and code, with no compilers or uv cache.
- **Layer caching:** `pyproject.toml` + `uv.lock` are copied before the code, so code changes don't
  reinstall dependencies.
- **Non-root user**, a `HEALTHCHECK`, and `--proxy-headers` (trust `X-Forwarded-*` from your load
  balancer, so you get the real client IP and scheme).
- **Workers:** a few uvicorn workers per container. To scale, run **more containers**, not
  bigger ones.
- `uv.lock` pins exact versions, so the image you tested is the image you ship.

```powershell
docker compose up --build        # Postgres + migration job + API
```

Then go to http://localhost:8000/docs (`.env.docker` uses `ENVIRONMENT=staging`, which keeps docs on).

---

## 10. Production checklist (beyond this repo)

| Area | What to add |
|---|---|
| CI | GitHub Actions: `ruff check`, `ruff format --check`, `pytest` (on Postgres), build the image on every PR |
| Secrets | Load from a secret manager (AWS Secrets Manager, Vault, Doppler); never commit `.env` |
| HTTPS | Terminate TLS at the load balancer / reverse proxy (Caddy, Nginx, cloud LB) |
| Rate limiting | Especially on `/auth/token` (e.g. `slowapi`, or at the gateway) to stop password guessing |
| Background jobs | Emails and slow work go to a queue (ARQ, Celery, Dramatiq), not inside the request |
| Caching | Redis for hot reads / sessions / rate-limit counters |
| Security headers | HSTS, `X-Content-Type-Options`, etc. at the proxy |
| Type checking | `mypy` or `pyright` in CI |
| Dependency hygiene | Dependabot / Renovate + `pip-audit` |
| Backups | Automated Postgres backups, and a **tested** restore procedure |
| Graceful shutdown | Orchestrator sends SIGTERM; uvicorn finishes in-flight requests; lifespan closes the pool |

---

## What next

Work through [the exercises](exercises/README.md) in order. After exercise 8 you'll find open
challenges there (refresh tokens, rate limiting, CI, deployment) that you design yourself.
