# Exercise 6: Make the tests catch missing migrations

**Goal:** in exercise 5, every test passed while the real app crashed, because the migration was
missing. Write a test that fails whenever the models and the migrations disagree. That way the
mistake can never reach production unnoticed.

**Read first:** LEARN.md lesson 4 · **Builds on:** exercise 5 · **Branch:** `ex06-migration-test`

---

## Step 1: Understand why the tests missed it

Open `tests/conftest.py` and find this line:

```python
await conn.run_sync(Base.metadata.create_all)
```

`create_all` builds tables **straight from the models**. The migration files are never used.
That's fast and fine for most tests, but it means nothing checks that the migrations exist and
are correct.

✅ **Check:** you can explain, in one sentence, why exercise 5 Step 2 had green tests and a broken app.

## Step 2: Reproduce the problem on purpose

1. Add a throwaway column to the `Task` model, for example
   `color: Mapped[str | None] = mapped_column(default=None)`. Don't create a migration.
2. Run `uv run pytest`. Everything passes, even though a real database would break.
3. Run `uv run alembic check`. It **fails** and names the `color` column.

✅ **Check:** pytest is green and `alembic check` is red. Keep the `color` column for now; it's
your test subject.

`alembic check` is exactly the safety net you want. The rest of this exercise runs it
**automatically, inside pytest**, so nobody has to remember to run it.

## Step 3: Write the test

Create `tests/test_migrations.py` with a test that:
1. points the app's settings at a **fresh, empty** SQLite file in a temporary folder
2. runs all migrations on it (`upgrade head`)
3. runs `check`, which raises an error if the models and migrations differ

Alembic can do all of this from Python, without the command line:

```python
from alembic import command
from alembic.config import Config

cfg = Config("alembic.ini")
command.upgrade(cfg, "head")
command.check(cfg)
```

The open question is step 1. How do you make Alembic use a temporary database instead of `app.db`?

<details><summary>Hint 1: where does Alembic get the database URL?</summary>

Open `migrations/env.py`. It calls `get_settings().database_url`, and settings come from
environment variables. So set `DATABASE_URL` for the duration of the test.
</details>

<details><summary>Hint 2: setting an environment variable in a test</summary>

pytest's built-in `monkeypatch` fixture sets an environment variable and undoes it after the test:

```python
def test_migrations_match_models(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{(tmp_path / 'm.db').as_posix()}")
```

`tmp_path` is another built-in fixture: a fresh, empty folder for each test.
</details>

<details><summary>Hint 3: "it still uses app.db!"</summary>

`get_settings()` has `@lru_cache`: it reads the environment **once** and then keeps returning
the same object. Call `get_settings.cache_clear()` *after* setting the variable, and again at the
end of the test, so the next test doesn't get your temporary URL.
</details>

<details><summary>Hint 4: "asyncio.run() cannot be called from a running event loop"</summary>

Write this test as a plain `def`, not `async def`. Alembic's `env.py` starts its own event loop,
and that's not allowed inside an async test, which already runs one.
</details>

✅ **Check:** run `uv run pytest tests/test_migrations.py`. With the throwaway `color` column it
**fails** (look for `New upgrade operations detected`).

## Step 4: Make it pass

Remove the `color` column from the model.

✅ **Check:** `uv run pytest` passes completely, *including* the new test.

## Step 5: Convince yourself

Run through the exercise 5 scenario once more, in your head or for real: add a column, forget the
migration, run `pytest`. What happens now?

**Think about it:** this test runs every migration from scratch on an empty database. What else
does that catch, apart from a *missing* migration? (Think of a migration file with a typo, or two
migrations that conflict.)

## Done when

- [ ] `tests/test_migrations.py` fails when a model change has no migration
- [ ] It passes when everything matches
- [ ] The throwaway column is gone
- [ ] Full test suite and `ruff check` pass
- [ ] Committed
