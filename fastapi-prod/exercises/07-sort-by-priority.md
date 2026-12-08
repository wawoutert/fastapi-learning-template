# Exercise 7: Sort tasks by priority

**Goal:** `GET /api/v1/tasks?sort=priority` returns the most important tasks first. Anything other
than an allowed value is rejected with 422. No database changes are needed.

**Read first:** LEARN.md lesson 1 · **Builds on:** exercise 5 · **Branch:** `ex07-sort`

---

## Step 1: Design the parameter

Decide before you code:
- **Name:** `sort`
- **Allowed values:** `newest` (the current behavior: highest id first) and `priority`
  (1 first, then 2, ...)
- **Default:** `newest`, so existing clients see no change

**Think about it:** why is changing the default behavior of an existing endpoint risky, even if
the new order is "better"?

## Step 2: Write the tests first

In `tests/test_tasks.py`:
1. Create tasks with priorities 3, 1, 5, 2 (in that order).
2. `GET` with `sort=priority` → the priorities come back as `[1, 2, 3, 5]`.
3. `GET` with no `sort` → still newest first (the task with priority 2 first).
4. `GET` with `sort=banana` → 422.

Look at `test_pagination_and_filter` for how to pass query parameters (`params={...}`).

✅ **Check:** test 2 fails (the order is wrong) and test 4 fails (you get 200, because an unknown
query parameter is ignored by default). Test 3 already passes. Why?

## Step 3: Accept the parameter in the route

Open `list_tasks` in `app/api/routes/tasks.py`. Add a `sort` parameter that only allows the two values.

<details><summary>Hint 1</summary>

Python's `typing.Literal` lists the exact allowed values. FastAPI validates it for you and
returns 422 for anything else.
</details>

<details><summary>Hint 2</summary>

```python
from typing import Literal

sort: Literal["newest", "priority"] = "newest",
```

Then pass it on to the service, just like `done`.
</details>

✅ **Check:** the `banana` test passes. Also look at `/docs`: the parameter shows up as a
dropdown, because FastAPI documents the allowed values for you.

## Step 4: Order the query in the service

Open `list_tasks` in `app/services/tasks.py`. It currently always orders by `Task.id.desc()`.
Make the ordering depend on `sort`.

<details><summary>Hint 1</summary>

`.order_by()` accepts several columns: `order_by(Task.priority, Task.id.desc())`.
</details>

<details><summary>Hint 2: why the second column matters</summary>

Many tasks share the same priority. If you sort by priority alone, the database may return tasks
with equal priority in **any** order, and that order may differ between requests. With pagination,
a task could then appear on page 1 *and* page 2, or on neither. A unique **tie-breaker**
(`Task.id`) makes the order stable.
</details>

✅ **Check:** all your new tests pass.

## Step 5: Add a test for the tie-breaker

Create several tasks with the **same** priority, fetch them with `sort=priority` and `limit=2`,
then with `offset=2`. Make sure no task appears twice across the pages.

✅ **Check:** passes. Then run the full `pytest` and `ruff check`.

## Done when

- [ ] `sort=priority` and `sort=newest` work; the default is unchanged
- [ ] Unknown values give 422
- [ ] Ordering is stable across pages
- [ ] Tests, lint, committed

**Stretch:** with thousands of tasks per user, this query needs an index. Which columns would it
cover, and in which order? (Hint: the query filters on `owner_id`, then sorts.) Adding an index
is a migration, so use what you learned in exercise 5.
