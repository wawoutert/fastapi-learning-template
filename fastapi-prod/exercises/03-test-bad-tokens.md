# Exercise 3: Test that bad tokens are rejected

**Goal:** write tests proving the API rejects forged, expired and wrong-type tokens. You only
write **tests**; the app code should already behave correctly. Tests like these stop someone from
breaking security later without noticing.

**Read first:** LEARN.md lessons 5 and 8 · **Builds on:** exercise 2 · **Branch:** `ex03-bad-tokens`

---

## Background: what's in a token?

Log in at `/docs`, copy the `access_token`, and paste it into https://jwt.io. (This is fine for a
local test token; **never paste a real production token into a website.**)

You'll see three parts:
- a **header** (`alg: HS256`)
- a **payload**: `sub` (the user id), `type`, `iat` (issued at), `exp` (expires at)
- a **signature**, computed from the header, the payload and `JWT_SECRET`

Anyone can *read* the payload. Only someone who has the secret can produce a valid signature.
The server rejects a token if the signature doesn't match, if `exp` is in the past, or if
`type` isn't `"access"`. Find each of those checks in `decode_access_token` in `app/core/security.py`.

## Step 1: Create the test file

Create `tests/test_tokens.py`. Look at `tests/test_auth.py` and `tests/conftest.py` to see how
tests get a `client`, and how `register_and_login` works.

Start with a test that should obviously pass, to confirm your setup:

```python
async def test_valid_token_works(client, auth_headers):
    r = await client.get("/api/v1/users/me", headers=auth_headers)
    assert r.status_code == 200
```

✅ **Check:** `uv run pytest tests/test_tokens.py -v` shows 1 passed.

## Step 2: A token signed with a different secret

Write `test_token_signed_with_other_secret_is_rejected`:
1. Register a user (so user id 1 exists).
2. Build a token for that user, signed with a **different** secret.
3. Call `/api/v1/users/me` with it. Expect **401**.

<details><summary>Hint 1</summary>

`create_access_token(subject, settings)` in `app/core/security.py` signs with whatever settings
you give it. You can make your own `Settings` object in a test.
</details>

<details><summary>Hint 2</summary>

```python
from pydantic import SecretStr
from app.core.config import Settings

other = Settings(_env_file=None, jwt_secret=SecretStr("a-completely-different-secret-32-bytes!"))
```

`_env_file=None` stops it from reading your real `.env`.
</details>

<details><summary>Hint 3</summary>

The header must look like `{"Authorization": f"Bearer {token}"}`. Which subject should the token
have? Look at what `create_access_token` puts in `sub` during a normal login.
</details>

✅ **Check:** the test passes. Then **prove it can fail**: temporarily give `other` the *same*
secret the tests use (see `conftest.py`) and watch the test go red. Then change it back.

> Always see a new test fail at least once. A test that can't fail protects nothing.

## Step 3: An expired token

Write `test_expired_token_is_rejected`: same idea, but the token's `exp` must be in the past.

<details><summary>Hint 1</summary>

`create_access_token` computes `exp` from `settings.access_token_expire_minutes`.
What happens if that number is negative?
</details>

<details><summary>Hint 2</summary>

Use the **same secret** as the test app this time (see `conftest.py`). Otherwise the token is
rejected for the wrong reason, and your test proves nothing about expiry. The response message
is the same (`Invalid or expired token`) either way, so the message alone can't tell you which
check failed.
</details>

✅ **Check:** the test passes. Then prove it's really testing *expiry*: temporarily make the
expiry positive (for example `5`). The test must now fail, because the request succeeds with 200.
Change it back.

## Step 4: A token of the wrong type

Exercise 2 showed that the `type != "access"` branch in `decode_access_token` is never tested.
Write `test_wrong_token_type_is_rejected`: a correctly signed, unexpired token with
`"type": "refresh"`.

<details><summary>Hint 1</summary>

`create_access_token` always sets `type` to `"access"`, so you have to build this token yourself
with the `jwt` library: `jwt.encode(payload_dict, secret_string, algorithm="HS256")`.
</details>

<details><summary>Hint 2</summary>

The payload needs `sub`, `type` and `exp`. `exp` can be a `datetime`: use
`datetime.now(UTC) + timedelta(minutes=5)`.
</details>

✅ **Check:** passes. Rerun coverage from exercise 2: `security.py` is now at 100%.

**Think about it:** why does this check matter? Imagine a future version where refresh tokens are
valid for 30 days.

## Done when

- [ ] Four tests in `tests/test_tokens.py`, all passing
- [ ] You've seen each new test fail at least once
- [ ] `app\core\security.py` shows 100% coverage
- [ ] `uv run ruff check .` passes
- [ ] Committed
