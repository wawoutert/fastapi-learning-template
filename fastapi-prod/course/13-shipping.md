# Module 13: Shipping it: CI and deployment

> **You'll learn:** how to make GitHub check every push automatically, how the app is packaged to
> run on a server, and what production needs beyond this repository.
> **Time:** 1.5 h · **Builds on:** modules 0–12 · **Branch:** `m13-ci`

---

## How it works

### Continuous Integration (CI)

You run `uv run pytest` and `uv run ruff check .` before every commit... usually. CI makes it
*always*: on every push, a fresh machine at GitHub downloads your code, installs exactly the
versions in `uv.lock`, and runs your checks. The result appears next to the commit as a green ✓
or a red ✗. When you work in a team, a pull request with a red ✗ isn't merged.

CI also catches "works on my machine" problems: the CI machine has no `.env`, no `app.db`, and
nothing installed by hand. If the tests depend on something only your laptop has, CI finds out.

GitHub's CI is called **GitHub Actions**. You describe the steps in a YAML file in
`.github/workflows/`. YAML is a text format where **indentation is meaning**: two spaces deeper
means "belongs to the line above".

### Packaging: containers

On a server you don't run `uv sync` by hand. The app is packaged as a **container image**: a
snapshot with an operating system, Python, the exact packages, and your code. The same image runs
on your laptop, in staging and in production; only the environment variables differ (module 10).
The recipe for the image is the `Dockerfile`.

### Running it: more than one copy

In production you run several copies of the app (behind a **load balancer** that spreads requests
over them), so one crash or deploy doesn't take the site down. That's why:
- the app keeps no state in memory between requests: everything is in the database (module 1:
  stateless)
- migrations run **once**, as a separate step, before the new version starts, not in every copy
  at startup, where several copies would race to change the same tables
- health checks (module 11) tell the platform which copies can take traffic

---

## Find it in the code

- `Dockerfile`: why are `pyproject.toml` and `uv.lock` copied, and installed, **before** the code?
  (Think about what changes often and what doesn't.) Why `USER appuser`?
- `docker-compose.yml`: there are three services. What does each one do, and in which order do
  they start? Where does the `migrate` service's `command` come from?
- `.env.docker`: which `ENVIRONMENT` is it, and would the app start with it after your fix in
  module 10?

---

## Hands-on

```powershell
git switch -c m13-ci
```

## Part A: CI with GitHub Actions

### Step 1: Write the workflow

GitHub only looks for workflows in `.github/workflows/` at the **top of the repository**, which
is the `Template_App` folder, one level **above** `fastapi-prod`. Create
`Template_App/.github/workflows/ci.yml`:

```yaml
name: CI

on:
  push:
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: fastapi-prod    # run every command inside the app folder
    steps:
      - uses: actions/checkout@v7          # download the code
      - uses: astral-sh/setup-uv@v10       # install uv
        with:
          python-version: "3.13"
          enable-cache: true
      # Your steps go here. Each one looks like:
      # - run: <command>
```

Add steps that do what you do before every commit: install the exact locked dependencies, run the
linter, check the formatting, and run the tests.

<details><summary>Hint 1: which commands?</summary>

You've used all of them: `uv sync`, `uv run ruff check .`, `uv run ruff format --check .`,
`uv run pytest`. One of them needs an extra flag in CI. Which one, and why?
</details>

<details><summary>Hint 2: the extra flag</summary>

`uv sync --locked` fails if `uv.lock` doesn't match `pyproject.toml`, for example when someone
changed the dependencies and forgot to commit the updated lock file. Without it, CI would quietly
fix the lock file on its own machine and test something different from what you committed.
</details>

✅ **Check:** before pushing, run the same four commands locally, in the `fastapi-prod` folder.
All four pass.

### Step 2: Push and watch

```powershell
git add .
git commit -m "Add CI workflow"
git push -u origin m13-ci
```

Note: `git add .` in `fastapi-prod` doesn't include the `.github` folder one level up. Use
`git add ..\.github` as well (and check with `git status` before committing).

Open your repository on github.com and click the **Actions** tab.

✅ **Check:** a run for your commit appears. Click it to watch the steps live; after a minute or
two it turns green. If it's red, click the failed step and read its output, exactly like a local
traceback (module 0, troubleshooting).

### Step 3: Make it fail on purpose

A check you've never seen fail is a check you can't trust (module 3). Add an ugly line to any
Python file, for example in `app/api/routes/playground.py`:

```python
x=[1,2 ,3]
```

Commit and push.

✅ **Check:** the run fails at the **format** step, and the log shows which file would be
reformatted. Then fix it the easy way:

```powershell
uv run ruff format .
```

Remove the line, commit, push: green again.

### Step 4 (stretch): Pull requests

Instead of merging `m13-ci` into `master` locally, open a **pull request** on GitHub. The CI result
appears on the pull request itself. In the repository's settings (**Branches → Add branch
protection rule**) you can require the check to pass before anything is merged into `master`.
From then on, `master` can only receive code that passed CI.

## Part B: Run it like production (optional, needs Docker)

This part needs **Docker Desktop** (free for personal use). Skip it if you don't want to install it;
read the steps anyway.

```powershell
docker compose up --build
```

This builds the image, starts **PostgreSQL**, runs all your migrations on it (`migrate`), and then
starts the app. When it's up:

- http://localhost:8000/health/ready → `{"status":"ok"}`, so the app reaches PostgreSQL
- http://localhost:8000/docs → register a user and create tasks, against a real PostgreSQL

✅ **Check (think about it):** which of your earlier findings behave differently on PostgreSQL?

<details><summary>Answers</summary>

- **Time zones (module 6):** PostgreSQL stores the zone, so `created_at` has a `Z` even without
  your fix.
- **Foreign keys (module 12):** PostgreSQL always enforces `ondelete`.
- **Migrations (module 7):** all your SQLite migrations ran on PostgreSQL too. That's what
  `batch_alter_table` is for.
</details>

Stop it with `Ctrl+C`; `docker compose down` removes the containers (`docker compose down -v` also
deletes the database).

## Part C: What production needs beyond this repo

You now understand every part of this app. A real deployment adds these around it. You don't need
to build them now, but you should recognise each one:

| Area | What and why |
|---|---|
| **HTTPS** | Encrypts traffic, so tokens can't be read on the way. Usually handled by the load balancer or a proxy (Caddy, Nginx, the cloud provider). |
| **Secrets** | `JWT_SECRET` and the database password come from a secret manager (the platform's settings, Vault, AWS Secrets Manager), never from a committed file. |
| **Rate limiting** | Limit attempts on `/auth/token`, so passwords can't be guessed at machine speed (`slowapi`, or at the gateway). |
| **Database** | A managed PostgreSQL with automatic backups, and a restore you've actually **tested**. |
| **Monitoring** | Logs to a log platform (module 11), alerts on 5xx and slow requests, error tracking (Sentry), metrics (Prometheus), tracing (OpenTelemetry). |
| **Background jobs** | Sending email and other slow work goes to a queue (ARQ, Celery), not inside the request. |
| **Dependencies** | Dependabot or Renovate opens pull requests for updates; CI tells you whether they're safe. |
| **Tests on PostgreSQL** | Run the tests against real PostgreSQL in CI too (e.g. `testcontainers`), because SQLite differs in subtle ways, as you've seen. |
| **Safe migrations** | Never drop or rename a column in the same release that stops using it: first deploy code that no longer needs it, then remove it in a later release ("expand, then contract"). |

## Where to go next

Open challenges. These are not step by step: you design them yourself, using everything above.

- **Inactive users.** Add an admin endpoint that deactivates a user, and test that their existing
  token stops working immediately (`get_current_user` already checks `is_active`; no test covers it).
- **Refresh tokens.** Long-lived tokens (`"type": "refresh"`) exchanged at `POST /auth/refresh` for
  a new access token. Where are they stored, and how do you revoke one?
- **Rate-limit login.** Slow down password guessing on `/auth/token`.
- **Deploy it.** Fly.io, Render or Railway, with a managed PostgreSQL database. Run the migrations
  as a release step, and set `ENVIRONMENT=production` and the secrets in the platform's settings.
- **A frontend.** A small web page (plain JavaScript, or React with Vite) that logs in and lists
  tasks. You'll meet CORS for real: see `CORS_ORIGINS` in `.env.example`.

---

## Check your understanding

<details><summary>1. CI is green, but the app crashes in production. Name two things CI here doesn't check.</summary>

For example: migrations against PostgreSQL (the tests use SQLite), production settings
(the real secret, database URL), the Docker image itself, and anything about the real network
(HTTPS, the load balancer).
</details>

<details><summary>2. Why do migrations run as a separate step, and not when each copy of the app starts?</summary>

With several copies starting at once, they would all try to change the same tables at the same
time. And a failed migration should stop the deploy *before* any new code serves traffic.
</details>

<details><summary>3. Why does the Dockerfile install dependencies before copying the code?</summary>

Docker reuses ("caches") each step until its inputs change. The code changes in almost every
build; the dependencies rarely. So the slow install step is reused, and builds stay fast.
</details>

## Done when

- [ ] `.github/workflows/ci.yml` runs lint, format check and tests on every push
- [ ] You've seen it go red on purpose, and green again
- [ ] You can explain each line of the `Dockerfile` (and, optionally, you've run the stack)
- [ ] You can explain each row of the production table to someone else
- [ ] Merged into `master` and pushed

🎉 That's the course. You've built and secured a real API, and you know how it runs in production.

---

[Course overview](../LEARN.md)
