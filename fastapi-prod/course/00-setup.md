# Module 0: Setup and first look

> **You'll learn:** what the pieces of this project are, and how to run the app and its tests.
> **Time:** 30 min · **Branch:** none needed (you only create a local `.env`)

---

## How it works

A web app like this one is a few programs working together:

| Piece | What it does | Where |
|---|---|---|
| **uv** | Installs Python packages into a private folder (`.venv`), and runs commands with them (`uv run ...`) | `pyproject.toml`, `uv.lock` |
| **uvicorn** | The web **server**: listens on a network port and speaks HTTP | started from the terminal |
| **FastAPI** | The **framework**: turns HTTP requests into calls to your Python functions | `app/` |
| **SQLite** | The **database**: here, a single file on disk | `app.db` |
| **Alembic** | Creates and changes the database's tables | `migrations/` |
| **pytest** | Runs the automated tests | `tests/` |

**`uv.lock`** records the *exact* version of every package. Everyone who runs `uv sync` gets
identical versions, which is why "it works on my machine" problems are rare.

**`.env`** holds settings for *your* machine, including a secret key. It's never committed to git
(see `.gitignore`). `.env.example` is the template you copy it from.

---

## Hands-on

### Step 1: Install the dependencies

In a terminal, in the `fastapi-prod` folder:

```powershell
uv sync
```

✅ **Check:** it ends without errors, and a `.venv` folder exists.

### Step 2: Create your settings file

```powershell
Copy-Item .env.example .env
```

Open `.env`. `JWT_SECRET=change-me` is a placeholder. The app signs login tokens with this
secret, and a short secret can be guessed (module 8 explains how). Generate a strong one:

```powershell
uv run python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Replace `change-me` with the output, and save.

✅ **Check:** the `JWT_SECRET` line in `.env` is about 64 random characters.

### Step 3: Create the database

```powershell
uv run alembic upgrade head
```

✅ **Check:** the output ends with `Running upgrade  -> e26982aa3adc, create users and tasks`
and an `app.db` file appears. (If it says nothing about upgrading, the database already existed.
That's fine.)

### Step 4: Start the server

```powershell
uv run uvicorn app.main:app --reload
```

`app.main:app` means: in the file `app/main.py`, use the variable `app`. `--reload` restarts
the server whenever you save a Python file.

✅ **Check:** the terminal shows lines like these:

```
2026-12-09 23:19:23,896 INFO    uvicorn.error: Started server process [34956]
2026-12-09 23:19:23,948 INFO    app: Starting Task API (local)
2026-12-09 23:19:23,948 INFO    uvicorn.error: Application startup complete.
```

Don't worry about `uvicorn.error`: that's just the *name* of uvicorn's main log channel. These
lines are not errors; the `INFO` level tells you that.

Leave this terminal running. Open a **second terminal** in the same folder for everything else.

### Step 5: Talk to it

Open http://localhost:8000/health/live in your browser.

✅ **Check:** you see `{"status":"ok"}`, and the server terminal shows a new line:

```
2026-12-09 23:19:24,492 INFO    app.request: request request_id=25d792dde1dc44629e8e1fa08f475528 method=GET path=/health/live status=200 duration_ms=10.62
```

That's one line per request: which request (`request_id`), what was asked (`method`, `path`),
the result (`status`), and how long it took. Module 11 is all about these.

Now open http://localhost:8000/docs. This page is generated **automatically** from the code.
Every endpoint of the API is listed there, and you can try each one.

### Step 6: Run the tests

In the second terminal:

```powershell
uv run pytest
```

✅ **Check:** the last line says `10 passed` (or more).

The tests don't need the server: they start their own copy of the app with an empty database.
Module 3 explains how.

### Step 7: Take a tour of the folders

Open each of these and read the comment at the top (if there is one). Don't try to understand
everything yet; just get a feel for where things are.

```
app/main.py            ← start here: builds the app and connects all the parts
app/api/routes/        ← the endpoints (one file per topic)
app/schemas.py         ← the shapes of data going in and out
app/services/          ← the business logic
app/models/            ← the database tables
app/core/              ← cross-cutting things: settings, logging, security, errors
tests/                 ← the automated tests
migrations/versions/   ← the history of database changes
```

✅ **Check:** in `app/main.py`, find the line that makes every API URL start with `/api/v1`.

---

## Check your understanding

<details><summary>1. What's the difference between uvicorn and FastAPI?</summary>

uvicorn is the server: it handles the network and HTTP. FastAPI is the framework: it decides which
of *your* functions handles a request, and checks the input and output. uvicorn calls FastAPI for
every request.
</details>

<details><summary>2. Why is .env not in git, but .env.example is?</summary>

`.env` contains secrets and machine-specific settings. Committing it would leak the secret to
anyone with access to the repository. `.env.example` has no real secrets; it shows which settings
exist.
</details>

<details><summary>3. Why do the tests not need the server to be running?</summary>

They create their own app in memory and send requests to it directly, without a network (module 3).
That makes them fast, and independent of your local data.
</details>

## Done when

- [ ] The server runs, and `/health/live` answers `{"status":"ok"}`
- [ ] You've opened `/docs`
- [ ] `uv run pytest` passes
- [ ] Your `.env` has a long random `JWT_SECRET`

Nothing to commit: `.env` and `app.db` are deliberately ignored by git.

---

**Next:** [Module 1: How the web works: HTTP](01-http.md) · [Course overview](../LEARN.md)
