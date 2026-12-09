# Module 10: Configuration and secrets

> **You'll learn:** how one codebase runs on your laptop, in tests and in production with different
> settings; how settings are checked; and how to fix a real security gap in this app, test first.
> **Time:** 1 h · **Builds on:** module 9 · **Branch:** `m10-configuration`

---

## How it works

### Settings come from the environment

The same code runs in many places: your laptop, the tests, a staging server, production. What
differs is **configuration**: which database, which secret, how much logging. The rule (from the
"12-factor app" guidelines): keep configuration **out of the code**, in **environment variables**.

An environment variable is a named value the operating system gives to a program when it starts.
In PowerShell:

```powershell
$env:LOG_LEVEL = "DEBUG"      # set it, for this terminal window only
$env:LOG_LEVEL                # read it
Remove-Item Env:LOG_LEVEL     # remove it
```

`.env` is a convenience for development: a file with the same `NAME=value` lines, read at startup.

### Who wins?

`app/core/config.py` uses **pydantic-settings**. For each setting it looks, in order:

1. a real **environment variable** with that name (case-insensitive), wins over...
2. a line in **`.env`**, which wins over...
3. the **default** in the `Settings` class

In production there's usually no `.env` at all: the hosting platform sets real environment variables.

### Settings are typed and checked

`Settings` is a Pydantic model, just like the schemas in module 4. `ACCESS_TOKEN_EXPIRE_MINUTES=abc`
isn't silently ignored or turned into 0: the app **refuses to start**, with a message saying which
setting is wrong. Failing at startup is far better than failing at 2 a.m. when the setting is first
used.

### Secrets stay secret

`jwt_secret` has the type `SecretStr`. Printing or logging it shows `**********`; the real value is
only available through `.get_secret_value()`, which you'd never call by accident.

### Environments

`ENVIRONMENT` is one of `local`, `test`, `staging`, `production`. Code uses it for decisions like
"publish `/docs`?" (not in production) and "readable or JSON logs?" (module 11). A **validator**
(`_refuse_insecure_production`) refuses to start staging or production with unsafe settings.

### Settings are read once

`get_settings()` has `@lru_cache`: the environment is read once, the first time it's called, and
then the same `Settings` object is reused. That's why `.env` changes need a server restart.

---

## Find it in the code

- `app/core/config.py`: list every setting and its default. Which ones would you *have* to change
  for production?
- `app/core/config.py`, `_refuse_insecure_production`: what exactly does it check? Read it
  carefully: you'll need this in Step 4.
- `app/main.py`: find two places where `settings` changes how the app is built.

---

## Hands-on

```powershell
git switch -c m10-configuration
```

### Step 1: Who wins?

Your `.env` says `LOG_LEVEL=INFO`. In a terminal:

```powershell
$env:LOG_LEVEL = "DEBUG"
uv run python -c "from app.core.config import get_settings; print(get_settings().log_level)"
Remove-Item Env:LOG_LEVEL
uv run python -c "from app.core.config import get_settings; print(get_settings().log_level)"
```

✅ **Check:** the first print says `DEBUG` (the environment variable wins), the second `INFO`
(from `.env`).

### Step 2: A wrong setting stops the app

```powershell
$env:ACCESS_TOKEN_EXPIRE_MINUTES = "abc"
uv run uvicorn app.main:app
```

✅ **Check:** the server doesn't start, and the error says exactly what's wrong:

```
pydantic_core._pydantic_core.ValidationError: 1 validation error for Settings
access_token_expire_minutes
  Input should be a valid integer, unable to parse string as an integer [type=int_parsing, input_value='abc', input_type=str]
```

Now try a list setting in the wrong format:

```powershell
Remove-Item Env:ACCESS_TOKEN_EXPIRE_MINUTES
$env:CORS_ORIGINS = "http://localhost:5173"
uv run uvicorn app.main:app
```

✅ **Check:** this also refuses to start; the last line of the error is:

```
pydantic_settings.exceptions.SettingsError: error parsing value for field "cors_origins" from source "EnvSettingsSource"
```

A little higher up you'll find the cause: a `JSONDecodeError`. List settings must be written as
JSON: `["http://localhost:5173"]`. That's a common surprise; look at how `.env.example` writes it.

```powershell
Remove-Item Env:CORS_ORIGINS
```

### Step 3: Secrets don't leak

```powershell
uv run python -c "from app.core.config import get_settings; s = get_settings(); print(repr(s.jwt_secret)); print(s.model_dump()['jwt_secret'])"
```

✅ **Check:** you see `SecretStr('**********')` and `**********`: never your actual secret. Even
code that dumps *all* settings (for debugging, or in an error report) can't leak it by accident.

### Step 4: Find the security gap

Read `_refuse_insecure_production` again. It rejects **one exact string**: the built-in default.
But `.env.example`, the file everyone copies to get started, contains `JWT_SECRET=change-me`.
Someone who copies it, forgets to change the secret, and deploys gets a 9-character secret, and the
app happily starts in production. Module 8 showed what a guessable secret means: anyone can create
tokens for any user.

Your coverage report from module 8 also showed that these lines have **never** been run by a test.

Write the test first. In `tests/test_config.py`, build production settings with
`jwt_secret="change-me"` and a PostgreSQL URL, and **expect an error**.

<details><summary>Hint 1: building settings in a test</summary>

```python
Settings(
    _env_file=None,  # don't read your .env
    environment="production",
    jwt_secret="change-me",
    database_url="postgresql+asyncpg://user:pass@db/app",
)
```

The URL doesn't need to work: nothing connects to it.
</details>

<details><summary>Hint 2: expecting an error</summary>

```python
import pytest
from pydantic import ValidationError

with pytest.raises(ValidationError):
    ...  # the code that should fail
```
</details>

✅ **Check:** the test **fails** with `DID NOT RAISE`. That failure is the security gap, written down.

### Step 5: Fix it

Decide on a rule first. The JWT library itself warns (`InsecureKeyLengthWarning`) when an HS256
key is shorter than **32 bytes**. A minimum length catches `change-me` and every other short
placeholder.

<details><summary>Hint</summary>

`self.jwt_secret.get_secret_value()` gives the actual text. A good error message says what to do,
not just what's wrong. For example, include the command from module 0 that generates a secret.
</details>

✅ **Check:** your test passes, and all other tests still pass.

### Step 6: Test the other side

A check that only tests "bad is rejected" can be fooled by code that rejects *everything*. Add:
- production, a long secret, PostgreSQL → **no** error
- production, a long secret, but SQLite → error (the existing check)
- `local` with `change-me` → **no** error (developers must still be able to work)

✅ **Check:** all pass, and `uv run pytest --cov=app --cov-report=term-missing` shows
`app\core\config.py` at 100%.

### Step 7: Think about the placeholder

Someone on your team suggests: "Let's change `.env.example` to
`JWT_SECRET=please-replace-this-with-a-long-random-secret`, so developers don't get the
short-key warning locally." Before you read on, decide: is that a good idea now?

<details><summary>Answer</summary>

No. That placeholder is 45 characters, so it **passes** your new length check. Anyone who copies
`.env.example` to a server and forgets to change it gets a publicly known secret, and the app
starts without complaint. The short `change-me` is *safer*, precisely because your check refuses
it outside `local`/`test`. (If you want a long placeholder anyway, the check must also reject that
exact value.)

Good security checks and good defaults work together: the default should be something the check
is guaranteed to catch.
</details>

✅ **Check:** `.env.example` still says `JWT_SECRET=change-me`, and the comment above it already
shows how to generate a real one.

---

## Check your understanding

<details><summary>1. Production has `DATABASE_URL` as an environment variable, and a `.env` file with a different one. Which is used?</summary>

The environment variable. Environment variables win over `.env`, which wins over the defaults.
</details>

<details><summary>2. Why is crashing at startup on a bad setting a *good* thing?</summary>

You find out immediately, during the deploy, instead of hours later when the setting is first used,
possibly with corrupted data or a security hole in between.
</details>

<details><summary>3. Why does the fix need tests for settings that should be *accepted*?</summary>

Otherwise a validator that rejects everything would pass the tests too, and break every real
deployment.
</details>

## Done when

- [ ] You've seen environment variables win over `.env`, and a bad setting stop the app
- [ ] Short JWT secrets are refused outside `local`/`test`, with tests for both sides
- [ ] `config.py` has 100% coverage
- [ ] You can explain why the placeholder in `.env.example` should stay short
- [ ] Committed with a message that explains *why*, e.g. `Refuse short JWT secrets outside local/test`

---

**Next:** [Module 11: Errors, logs and observability](11-observability.md) · [Course overview](../LEARN.md)
