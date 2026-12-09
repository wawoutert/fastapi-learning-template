# Learn to build a production-grade web app with FastAPI

This repository is a small but complete **Task API**: people sign up, log in, and manage their
own to-do items. The features are deliberately simple, so you can focus on *how a real web app
works* and what makes it production-grade.

The course is a series of **modules** in [`course/`](course/). Each one explains a concept,
shows you where it lives in the code, and then has you **change the app with your own hands**.
The modules build on each other: each one only needs what came before it.

---

## The big picture

Everything in this course is part of this journey: a request comes in, travels through the app,
and a response goes back.

```
 Browser / PowerShell / another program          (the CLIENT)
        │  HTTP request:  GET /api/v1/tasks  + headers (+ body)
        ▼
 ┌──────────────────────────────────────────────────────────────────────┐
 │ uvicorn            the web SERVER: speaks HTTP over the network       │
 │ FastAPI app        (app/main.py)                                      │
 │   ├─ middleware    runs around every request: request ID, logging   → module 11
 │   ├─ router        finds the function for this method + path        → module 2
 │   ├─ dependencies  database session, logged-in user, settings       → modules 5, 8
 │   ├─ validation    checks the input against a schema                → module 4
 │   ├─ route         your endpoint function (thin)                    → module 2
 │   ├─ service       business logic (no HTTP here)                    → module 5
 │   └─ database      via SQLAlchemy; its shape changed by migrations  → modules 6, 7
 └──────────────────────────────────────────────────────────────────────┘
        │  HTTP response: status code + headers + JSON body
        ▼
 Back to the client
```

---

## The modules

| # | Module | You'll be able to... | Time |
|---|---|---|---|
| 0 | [Setup and first look](course/00-setup.md) | run the app and its tests, and find your way around | 30 min |
| 1 | [How the web works: HTTP](course/01-http.md) | read raw requests and responses; use status codes and headers | 45 min |
| 2 | [Your first endpoints](course/02-routing.md) | add endpoints with path and query parameters | 45 min |
| 3 | [Automated tests](course/03-testing.md) | write tests, run them, and read a failure | 45 min |
| 4 | [Validating data with schemas](course/04-schemas.md) | control what goes in and out of your API | 1 h |
| 5 | [Layers and dependency injection](course/05-layers.md) | follow a request through the code; write a dependency | 45 min |
| 6 | [Databases and the ORM](course/06-database.md) | read SQL, query the database, build a search | 1.5 h |
| 7 | [Changing the schema: migrations](course/07-migrations.md) | add a column safely, including to existing data | 2 h |
| 8 | [Authentication: who are you?](course/08-authentication.md) | explain passwords, hashing and tokens; test them | 1.5 h |
| 9 | [Authorization: what may you do?](course/09-authorization.md) | protect data per user; add an admin-only endpoint | 1.5 h |
| 10 | [Configuration and secrets](course/10-configuration.md) | configure environments safely; fix a real security gap | 1 h |
| 11 | [Errors, logs and observability](course/11-observability.md) | trace any request; find out *why* something broke | 1 h |
| 12 | [Capstone: projects](course/12-capstone-projects.md) | build a complete feature on your own | 3 h |
| 13 | [Shipping it: CI and deployment](course/13-shipping.md) | test every push automatically; know what production needs | 1.5 h |

New words are explained when they first appear, and collected in the [glossary](course/glossary.md).

### How each module works

1. **How it works**: the concept, in plain language. Read this first.
2. **Find it in the code**: where the concept lives in this app, with questions to answer.
3. **Hands-on**: numbered steps. Each ends with a **✅ Check**. Don't move on until it passes.
4. **Check your understanding**: a few questions. The answers are folded away.
5. **Done when**: a checklist, then commit.

Hints are folded away too (click ▶ to open them). They go from a nudge to almost the answer.
Try for 10–15 minutes before opening one. There are no full solutions: ask Claude to review
your work instead (`git diff master` shows everything you changed).

---

## How to work

**Open the course in VS Code** (or any Markdown viewer) so the folded hints work.
In VS Code: open a `.md` file and press `Ctrl+Shift+V` for the preview.

**Use two terminals**, both in the `fastapi-prod` folder:

| Terminal 1: the server | Terminal 2: everything else |
|---|---|
| `uv run uvicorn app.main:app --reload` | `uv run pytest`, `uv run alembic ...`, `git ...` |

**One branch per module**, so `master` always works:

```powershell
git switch master
git switch -c m02-routing
```

When the module's "Done when" list is complete:

```powershell
git add .
git commit -m "Module 2: playground endpoints"
git switch master
git merge m02-routing
```

---

## Troubleshooting

**Reading an error (a traceback).** The terminal running the server prints a long traceback when
something breaks. Read it like this:
1. **The last line** says *what* went wrong, e.g. `table tasks has no column named priority`.
2. **Lines with `fastapi-prod\app\` in the path** say *where* in your code. Skip lines under
   `.venv\Lib\site-packages`; that's library code.

**My change doesn't do anything.**
- Was the server started with `--reload`? Without it, code changes are ignored until you restart.
- After you save, wait until the server terminal shows `Application startup complete` again.
  Requests made during the reload still get the old code.
- Changes to `.env` are **not** picked up by `--reload`. Stop the server (`Ctrl+C`) and start it again.

**"Address already in use" / the server answers with old code.** An old server is still running.
Find out which process holds port 8000:

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen | Select-Object OwningProcess
```

Stop it with `Stop-Process -Id <number>`. Always stop servers with `Ctrl+C`: closing the terminal
window can leave a server process behind.

**The database is in a mess.** Delete `app.db`, then run `uv run alembic upgrade head`.
You lose your local test data, nothing else.

**Deleting a migration file.** First roll the database back with `uv run alembic downgrade -1`
(or delete `app.db`). Otherwise the database records a version that no longer exists in the code,
and Alembic refuses to run.

**Sending JSON from PowerShell.** `curl.exe -d '{"a":1}'` breaks in Windows PowerShell: it strips
the quotes, and the API answers `JSON decode error`. Use `Invoke-RestMethod` for sending JSON
(module 1 shows how), and `curl.exe -i` for *looking* at responses.

**`uv sync` fails with "path not found".** The folder path is too long for Windows. Move the
project to a short path, such as `C:\code\task-api`.

**Git says I have uncommitted changes when switching branches.** Commit them, or put them aside
with `git stash` (and get them back later with `git stash pop`).
