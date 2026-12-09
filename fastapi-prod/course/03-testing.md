# Module 3: Automated tests

> **You'll learn:** how the tests in this project work, how to write your own, and how to read a
> failing test.
> **Time:** 45 min · **Builds on:** module 2 · **Branch:** `m03-testing`

---

## How it works

### Why automated tests?

In module 2 you checked your endpoints by hand. That works once. But every later change could
break them, and you won't re-check everything by hand every time. A test is a small program that
checks one behavior, and runs in milliseconds, as often as you like. From now on, **every module
ends with tests**.

### How pytest finds and runs tests

`uv run pytest` looks in the `tests/` folder for files named `test_*.py`, and in them for
functions named `test_*`. It runs each one. A test **fails** if an `assert` is false or an error
is raised; otherwise it **passes**.

```python
async def test_ping(client):                       # 1. ask for what you need (a fixture)
    r = await client.get("/api/v1/playground/ping")  # 2. do the thing
    assert r.status_code == 200                      # 3. check the result
    assert r.json() == {"message": "pong"}
```

This **arrange → act → assert** pattern is in almost every test.

### Fixtures: things a test needs, prepared for it

`client` above is a **fixture**. You ask for it by naming it as a parameter, and pytest provides
it. The fixtures for this project live in `tests/conftest.py` (pytest loads that file
automatically):

| Fixture | What you get |
|---|---|
| `app` | A brand-new app with an **empty database** in a temporary folder, already started |
| `client` | An HTTP client connected to that app |
| `auth_headers` | Headers for a freshly registered and logged-in user (`alice@example.com`) |

Every test gets its **own** app and database. Tests can't affect each other, and your own
`app.db` is never touched.

### No server, no network

`client` sends requests **directly** into the app in memory (that's what `ASGITransport` does).
Nothing goes over the network, so it's fast, and you don't need uvicorn running. But the request
still goes through *everything*: routing, validation, your function, the database, the response.

### async tests

Because the client is async, test functions are `async def` and use `await`. pytest is configured
to handle that (`asyncio_mode = "auto"` in `pyproject.toml`).

---

## Find it in the code

- `tests/conftest.py`: find where the temporary database URL is made. Why does each test get a new
  one? What does `create_all` do (look at its comment in module 7 if you're curious)?
- `tests/test_tasks.py`: read `test_task_crud`. Label its arrange, act and assert parts.

---

## Hands-on

```powershell
git switch -c m03-testing
```

### Step 1: Your first test

Create `tests/test_playground.py` with `test_ping` from above.

```powershell
uv run pytest tests/test_playground.py
```

✅ **Check:** `1 passed`.

### Step 2: Prove it can fail

A test that can never fail protects nothing. Change the expected message in your test to `"pang"`
and run it again.

✅ **Check:** it fails. Find these two lines in the output:

```
>       assert r.json() == {"message": "pang"}
E       AssertionError: assert {'message': 'pong'} == {'message': 'pang'}
```

`>` points at the line that failed; `E` shows the **actual** value next to the **expected** value.
The output also contains "Captured stdout" and "Captured log" sections: the app's log lines during
the test. They're useful when debugging; skip them for now. (In tests, logs are JSON, because the
test environment isn't `local`. Module 11 explains why.)

Fix the test again.

### Step 3: Test the error cases

Add tests for:
1. `/playground/square/abc` → 422, with `loc` equal to `["path", "number"]`
2. `/playground/greet/Ann?times=2` → the greeting twice
3. `/playground/greet/Ann?times=9` → 422

<details><summary>Hint: where is loc?</summary>

The body is `{"error": {..., "details": [{"loc": [...], ...}]}}`, so:
`r.json()["error"]["details"][0]["loc"]`
</details>

<details><summary>Hint: query parameters</summary>

Either put them in the URL, or (cleaner) let the client build it:
`await client.get("/api/v1/playground/greet/Ann", params={"times": 2})`
</details>

✅ **Check:** each new test fails at least once while you write it (for example, by asserting the
wrong number first), then passes.

### Step 4: Run tests in different ways

Try each of these and notice the difference:

```powershell
uv run pytest                          # everything, short output
uv run pytest -v                       # one line per test, with its name
uv run pytest -k greet                 # only tests whose name contains "greet"
uv run pytest -x                       # stop at the first failure
uv run pytest tests/test_playground.py::test_ping   # exactly one test
```

✅ **Check:** you can run just your `greet` tests, by name.

### Step 5: Debug with print

Add `print(r.json())` to one of your tests and run it with `-s` (which shows printed output):

```powershell
uv run pytest -k ping -s
```

✅ **Check:** you see the printed response between the log lines. Remove the `print` afterwards.

---

## Check your understanding

<details><summary>1. Why does every test get its own empty database?</summary>

So tests are independent: they can run in any order, and one test's data can't make another test
pass or fail by accident. And your own `app.db` stays untouched.
</details>

<details><summary>2. Your new test passes on the first try. Why should you still make it fail once?</summary>

To prove it actually checks something. A test with a mistake (wrong URL, an assert that's always
true) can pass without testing anything.
</details>

<details><summary>3. Do the tests need `uv run uvicorn ...` running?</summary>

No. The `client` fixture calls the app directly in memory.
</details>

## Done when

- [ ] `tests/test_playground.py` tests all three playground endpoints, including the 422 cases
- [ ] You've seen each test fail once, and can read `>` and `E` lines
- [ ] `uv run pytest` and `uv run ruff check .` pass
- [ ] Committed and merged into `master`

---

**Next:** [Module 4: Validating data with schemas](04-schemas.md) · [Course overview](../LEARN.md)
