# Module 8: Authentication: who are you?

> **You'll learn:** how passwords are stored safely, what a login token really is, and how to
> prove with tests that forged or expired tokens are refused. You'll also measure which code your
> tests don't reach.
> **Time:** 1.5 h · **Builds on:** module 7 · **Branch:** `m08-authentication`

---

## How it works

### Storing passwords: hash, don't encrypt

The app never stores your password. It stores a **hash**: the result of a one-way function.
Checking a password means hashing what was typed and comparing. Nobody, not even the app, can turn
the hash back into the password. If the database leaks, the passwords don't.

Two extra ingredients make hashes safe:

- **Salt**: a random value mixed into each hash. The same password gives a **different** hash for
  every user, so an attacker can't use precomputed tables, or see who shares a password.
- **Slowness**: Argon2 (used here) is *deliberately* slow and memory-hungry. Checking one password
  takes a fraction of a second, which is fine for a login. But trying billions of guesses becomes
  impractical. Fast hashes like MD5 or SHA-256 are the wrong tool for passwords.

Because hashing is slow CPU work, the app runs it in a separate thread (`run_in_threadpool` in
`app/services/users.py`). Inside an `async def`, slow work would freeze *every* request on that
server process. This is the "never block in an async function" rule from module 2.

### Logging in: get a token

HTTP is stateless (module 1), so after logging in, the client needs something to prove who it is
on every request: a **token**. This app uses the **OAuth2 password flow**:

```
POST /api/v1/auth/token   (form fields: username, password)
  → {"access_token": "eyJhbGciOi...", "token_type": "bearer"}

GET /api/v1/tasks
  Authorization: Bearer eyJhbGciOi...
```

That's also what the **Authorize** button in `/docs` does: log in once, then add the header to
every request.

### What's in a token: JWT

The token is a **JWT** (JSON Web Token): three parts, separated by dots.

```
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9 . eyJzdWIiOiIyIiwidHlwZSI6ImFjY2Vzcy... . wCLtky2RNf0SOMoF1M-gvKx1pGHUD8m...
└──────────── header ──────────────┘   └────────────── payload ───────────┘   └──────────── signature ───────────┘
```

- **Header**: `{"alg": "HS256", "typ": "JWT"}`
- **Payload** (the "claims"): `{"sub": "2", "type": "access", "iat": 1796855137, "exp": 1796856937}`:
  the user id (`sub`, "subject"), when it was issued (`iat`), and when it expires (`exp`), in
  seconds since 1 January 1970
- **Signature**: computed from the header, the payload and the app's `JWT_SECRET`

Header and payload are only *encoded* (base64), **not encrypted**: anyone holding the token can
read them. Never put secrets in a token. What makes a token trustworthy is the **signature**: only
someone with `JWT_SECRET` can produce a valid one. Change a single character of the payload, and
the signature no longer matches. That's why a weak secret is dangerous (module 0): whoever guesses
it can create tokens for *any* user.

The server checks the signature, the expiry and the `type` on every request
(`decode_access_token` in `app/core/security.py`). Anything wrong means **401**.

---

## Find it in the code

- `app/services/users.py`, `authenticate`: an unknown email still runs `verify_password` against a
  `DUMMY_HASH`. Why? (Think about how long the response takes in each case.)
- `app/core/security.py`, `decode_access_token`: find the three reasons a token is refused.
  Why does it pass `algorithms=[...]` explicitly instead of trusting the token's header?
- `app/api/deps.py`, `get_current_user`: after the token is valid, the user is still loaded from
  the database. What does that make possible? (Module 9.)

---

## Hands-on

```powershell
git switch -c m08-authentication
```

### Step 1: Look at real hashes

Register two users with **the same password** (in `/docs`, or with `Invoke-RestMethod` as in
module 1). Then look at their hashes:

```powershell
uv run python -m sqlite3 app.db
```
```sql
SELECT email, hashed_password FROM users;
```

✅ **Check:** the two hashes are **different**, although the passwords are the same. Each looks like:

```
$argon2id$v=19$m=65536,t=3,p=4$Q4w+qIVux11/ubQq9Oq1Gg$ulsYNEvBYHhuYZnelLtYequeKR+povglZpY+FMOiJ8U
 └──┬───┘     └───────┬──────┘ └────────┬─────────┘ └──────────────── the hash ───────────────┘
 algorithm    cost settings          the salt
```

`m=65536` is 64 MB of memory per check, `t=3` is three passes. The salt is stored right in the
string, so the app can redo the calculation when checking a password.

### Step 2: Read a token

Get a token in PowerShell (use one of your users):

```powershell
$login = Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/auth/token -Body @{ username = "you@example.com"; password = "password123" }
$token = $login.access_token
$token
```

Decode its payload **locally** (never paste real tokens into websites):

```powershell
uv run python -c "import jwt, sys; print(jwt.get_unverified_header(sys.argv[1])); print(jwt.decode(sys.argv[1], options={'verify_signature': False}))" $token
```

✅ **Check:** you see something like:

```
{'alg': 'HS256', 'typ': 'JWT'}
{'sub': '2', 'type': 'access', 'iat': 1796855137, 'exp': 1796856937}
```

`sub` is your user id. Calculate `exp - iat`: it's 1800 seconds. Where does that 30 minutes come
from? (`app/core/config.py`.)

### Step 3: Tamper with a token

Copy the token and change **one character in the middle of the last part** (the signature). Then
use it:

```powershell
curl.exe -i http://localhost:8000/api/v1/users/me -H "Authorization: Bearer <your changed token>"
```

✅ **Check:** **401** with `Invalid or expired token`. The original token still works.

(Change a character in the *middle*, not the last one: the final character of a base64 string can
carry unused padding bits, so changing it doesn't always change the signature.)

### Step 4: Test that bad tokens are refused

These tests stop anyone from weakening token checks later without noticing. Create
`tests/test_tokens.py` with four tests, each calling `/api/v1/users/me`:

| Test | Token | Expected |
|---|---|---|
| valid token works | from `auth_headers` | 200 |
| other secret | signed with a different secret | 401 |
| expired | correct secret, `exp` in the past | 401 |
| wrong type | correct secret, `"type": "refresh"` | 401 |

<details><summary>Hint 1: making tokens in a test</summary>

`create_access_token(subject, settings)` in `app/core/security.py` signs with whatever settings you
give it. Make your own:

```python
from pydantic import SecretStr
from app.core.config import Settings

other = Settings(_env_file=None, jwt_secret=SecretStr("a-completely-different-secret-32-bytes!"))
```

The test app's real secret is in `tests/conftest.py`. The user from `auth_headers` has id `"1"`.
</details>

<details><summary>Hint 2: an expired token</summary>

`create_access_token` computes `exp` from `access_token_expire_minutes`. What if that's negative?
Use the **correct** secret, or your test proves nothing about expiry.
</details>

<details><summary>Hint 3: a token of the wrong type</summary>

`create_access_token` always writes `"type": "access"`, so build this one yourself:

```python
import jwt
from datetime import UTC, datetime, timedelta

payload = {"sub": "1", "type": "refresh", "exp": datetime.now(UTC) + timedelta(minutes=5)}
token = jwt.encode(payload, "<the test secret>", algorithm="HS256")
```
</details>

✅ **Check:** all four pass. Then prove each "401" test can fail: for the expiry test, temporarily
make the expiry positive; the test must go red (200 instead of 401). The response message is the
same for wrong secret and expiry (`Invalid or expired token`), so the message alone can't tell you
which check refused the token. Only a test that is correct in every other way does.

### Step 5: Measure coverage

**Coverage** shows which lines of code your tests actually execute. Install the tool as a
**development** dependency (it's not needed in production):

```powershell
uv add --dev pytest-cov
```

(If you get `invalid peer certificate`, add `--system-certs` to the command.)

```powershell
uv run pytest --cov=app --cov-report=term-missing
```

The `Missing` column lists lines no test ran.

✅ **Check:** look at `app\services\tasks.py`. The report claims some lines are untested, such as
the `done` filter. But you *know* `test_pagination_and_filter` uses it. The report is wrong!

<details><summary>Why, and the fix</summary>

Async SQLAlchemy runs database code inside *greenlets* (a kind of lightweight thread), and by
default the coverage tool can't see inside them. Tell it to follow greenlets (and threads, for
password hashing) by adding this to `pyproject.toml`:

```toml
[tool.coverage.run]
concurrency = ["greenlet", "thread"]
```
</details>

✅ **Check:** after the fix, the `done` filter in `app\services\tasks.py` counts as tested (the file
should be at or near 100%, depending on how thoroughly you tested search and sorting), and
`app\core\security.py` is at 100% thanks to your new token tests. Before Step 4, its "wrong type"
check had never been run by any test.

Lesson: when a measurement surprises you, check it against reality. Tools can be wrong.

Look at the remaining gaps. `app\core\config.py` has untested lines: module 10 deals with those.

---

## Check your understanding

<details><summary>1. The database leaks. Why are the passwords still reasonably safe?</summary>

Only salted, slow Argon2 hashes are stored. They can't be reversed, the salt prevents precomputed
tables, and the slowness makes guessing billions of passwords impractical.
</details>

<details><summary>2. Can someone read the user id inside a JWT? Can they change it?</summary>

They can read it: the payload is only base64-encoded. They can't change it without the secret:
the signature would no longer match, and the server answers 401.
</details>

<details><summary>3. Why does login give the same error for "unknown email" and "wrong password"?</summary>

Different messages (or different response times) would let an attacker find out which emails
have an account. Hence the identical message, and the dummy hash for unknown emails.
</details>

## Done when

- [ ] You can explain salt and slowness, and you've seen both in real hashes
- [ ] You've decoded and tampered with a token
- [ ] `tests/test_tokens.py` has four tests, each seen failing once
- [ ] Coverage works with async code; `security.py` is at 100%
- [ ] `uv run pytest` and `uv run ruff check .` pass
- [ ] Committed (including `pyproject.toml` and `uv.lock`) and merged into `master`

---

**Next:** [Module 9: Authorization: what may you do?](09-authorization.md) · [Course overview](../LEARN.md)
