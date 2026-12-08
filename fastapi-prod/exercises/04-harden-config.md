# Exercise 4: Harden the production config check

**Goal:** fix a real security gap in this app, the test-first way: write a failing test that
proves the bug, then fix the code until the test passes.

**Read first:** LEARN.md lesson 2 · **Builds on:** exercise 3 · **Branch:** `ex04-harden-config`

---

## The bug

`app/core/config.py` is meant to refuse to start in staging or production with an insecure
`JWT_SECRET`. Read `_refuse_insecure_production`. What does it actually check?

It only rejects **one exact string**, the built-in default. But `.env.example`, the file people
copy to get started, contains `JWT_SECRET=change-me`. Someone who copies it and deploys would get a
9-character secret, and the app would happily start in production.

## Step 1: Prove the bug with a test

Create `tests/test_config.py`. Write a test that builds production settings with
`jwt_secret="change-me"` and a PostgreSQL URL, and **expects an error**.

<details><summary>Hint 1: building settings in a test</summary>

```python
from app.core.config import Settings

Settings(
    _env_file=None,  # don't read your real .env
    environment="production",
    jwt_secret="change-me",
    database_url="postgresql+asyncpg://user:pass@db/app",
)
```

The URL doesn't need to work; nothing connects to it here.
</details>

<details><summary>Hint 2: expecting an error</summary>

```python
import pytest
from pydantic import ValidationError

with pytest.raises(ValidationError):
    ...  # the code that should fail
```
</details>

✅ **Check:** the test **fails** with something like `DID NOT RAISE`. That failure is the bug, written down.

## Step 2: Decide what "secure enough" means

Before you code, decide on the rule. Options:
- a minimum length (the warning you saw in exercise 1 says HS256 wants at least 32 bytes)
- a list of known placeholders (`change-me`, `secret`, ...)
- both

Pick one and write it down in one sentence. There's no single right answer, but a minimum
length alone already catches `change-me`.

## Step 3: Fix the validator

Change `_refuse_insecure_production` so your test passes.

<details><summary>Hint</summary>

`self.jwt_secret` is a `SecretStr`. Get the actual text with `.get_secret_value()`. A good error
message tells the reader what to do, not just what's wrong.
</details>

✅ **Check:** your new test passes **and** all the other tests still pass (`uv run pytest`).

## Step 4: Test the other side

A test that only checks "bad input is rejected" can be fooled by code that rejects *everything*.
Add tests for:
- production with a **good** secret and PostgreSQL → no error
- production with a good secret but **SQLite** → error (the existing check)
- `local` with `change-me` → no error (developers must still be able to work)

✅ **Check:** all pass. Rerun coverage: `app\core\config.py` is now at 100%.

## Step 5: Fix the source of the problem

`.env.example` is where `change-me` came from. Update it so a copied file doesn't trap the next
person. For example, add a comment above `JWT_SECRET` with the command from exercise 1, step 6.

✅ **Check:** read `.env.example` as if you'd never seen this project. Is it obvious what to do?

## Done when

- [ ] A test that failed before your fix and passes after it
- [ ] Tests for the "should be accepted" cases too
- [ ] `config.py` at 100% coverage
- [ ] `.env.example` updated
- [ ] Committed with a message that explains the *why*, e.g.
      `Reject short JWT secrets outside local/test`
