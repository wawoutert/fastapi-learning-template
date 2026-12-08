# Exercise 2: Measure test coverage

**Goal:** add a coverage tool, configure it correctly for async code, and find code that no test
ever runs. Exercises 3 and 4 then fix what you find.

**Read first:** LEARN.md lesson 8 · **Branch:** `ex02-coverage`

---

## Step 1: Run the tests you have

```powershell
uv run pytest
```

✅ **Check:** all tests pass. Note how many.

## Step 2: Add the coverage tool

`pytest-cov` is only needed during development, not in production, so add it as a **dev dependency**:

```powershell
uv add --dev pytest-cov
```

If you get a certificate error (`invalid peer certificate`), run it again with `--system-certs`
added. That makes uv trust the certificates Windows trusts.

✅ **Check:** open `pyproject.toml`. `pytest-cov` now appears under `[dependency-groups] dev`,
and `uv.lock` has changed (`git diff --stat`). Both files belong in your commit: the lock file is
what makes everyone get exactly the same versions.

## Step 3: Run coverage

```powershell
uv run pytest --cov=app --cov-report=term-missing
```

The `Missing` column lists line numbers that **no test executed**.

✅ **Check:** you see a table with one row per file, and a `TOTAL` line.

## Step 4: Spot the lie

Open `app/services/tasks.py` and look at the lines the report calls "missing". For example, find
the `done` filter in `list_tasks`. Is it *really* untested? Look at `test_pagination_and_filter` in
`tests/test_tasks.py`.

✅ **Check:** you've found at least one line that the report calls untested, but that a test clearly uses.

<details><summary>Hint 1: why does this happen?</summary>

Async SQLAlchemy runs database code inside *greenlets*, a kind of lightweight thread.
By default the coverage tool only watches normal code, so anything running in a greenlet is invisible to it.
</details>

<details><summary>Hint 2: the fix</summary>

Tell coverage to follow greenlets (and threads, because password hashing runs in one). Add this
to the end of `pyproject.toml`:

```toml
[tool.coverage.run]
concurrency = ["greenlet", "thread"]
```
</details>

## Step 5: Fix the measurement and rerun

Apply the fix from Hint 2 and run Step 3's command again.

✅ **Check:** `app\services\tasks.py` is now at 100%, and the total went up noticeably.

**Lesson:** a measurement tool can be wrong. When a number surprises you, check it against reality.

## Step 6: Read the real gaps

Look at what is *still* missing, and open each file at those lines. For each gap, write one
sentence: what behavior is untested, and could a bug hide there?

Pay special attention to these two. They're exercises 3 and 4:
- `app\core\security.py`: a branch in `decode_access_token`
- `app\core\config.py`: the production safety check

✅ **Check:** you can explain, in your own words, what each of those two untested branches is for.

## Done when

- [ ] `pytest-cov` is a dev dependency
- [ ] Coverage follows greenlets, and `services/tasks.py` shows 100%
- [ ] You've listed the remaining gaps and what each one means
- [ ] Committed: `pyproject.toml` and `uv.lock`
