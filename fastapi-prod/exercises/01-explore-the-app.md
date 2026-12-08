# Exercise 1: Explore the app

**Goal:** run the app, use every endpoint once, and learn to follow a single request through
the logs. You also replace the insecure development secret.

**Read first:** LEARN.md lessons 0, 2 and 7 · **Changes code?** No (only your `.env`)

---

## Step 1: Start the server

In the `fastapi-prod` folder:

```powershell
uv sync
```
```powershell
uv run alembic upgrade head
```
```powershell
uv run uvicorn app.main:app --reload
```

✅ **Check:** the terminal shows `Application startup complete`, and
http://localhost:8000/health/live shows `{"status":"ok"}`.

## Step 2: Register and log in

1. Open http://localhost:8000/docs.
2. Use `POST /api/v1/auth/register` (**Try it out** → edit the body → **Execute**) to create a
   user. Use a made-up password of at least 8 characters.
3. Click **Authorize** (top right). Put your **email in the `username` field**, plus your password.

✅ **Check:** `GET /api/v1/users/me` returns your user, *without* any password field.

## Step 3: Use every task endpoint

Create three tasks, list them, mark one done with `PATCH`, delete one, and list again with
`done=true`.

✅ **Check:** the final list shows exactly one task.

## Step 4: Trigger each kind of error

Find a request that produces each of these. Write down what you did and what the response body
looked like.

| Status | Meaning |
|---|---|
| 401 | Not logged in |
| 404 | Not found |
| 409 | Conflict |
| 422 | Invalid input |

✅ **Check:** all four responses have the **same shape**: `{"error": {"code", "message", "request_id"}}`.

<details><summary>Hint: can't find a 409?</summary>

What happens if you register the same email twice? Try different capitalisation too.
</details>

## Step 5: Follow one request through the logs

1. Make any request in `/docs` and copy the `x-request-id` value from the **response headers**.
2. Find that ID in the server terminal.

✅ **Check:** you found a log line with your ID, method, path, status and `duration_ms`.

**Think about it:** in production, thousands of requests per second all write to the same log.
How would you find "what went wrong for this user at 14:03" without that ID?

## Step 6: Replace the development secret

You may have seen this warning in the server terminal:

```
InsecureKeyLengthWarning: The HMAC key is 9 bytes long ...
```

Login tokens are signed with `JWT_SECRET` from your `.env`, which is still the placeholder
`change-me`. A short key can be brute-forced, and then anyone could forge a login token.

1. Generate a strong secret:
   ```powershell
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
2. Put it in `.env` as `JWT_SECRET=...` and save the file.
3. Restart the server (Ctrl+C, then start it again). `--reload` watches code files, not `.env`.

✅ **Check:** log in again. The warning is gone.

**Think about it:** the token you got *before* the change stopped working. Why? That's exactly what
happens in production when you rotate a leaked secret.

## Done when

- [ ] You've used every endpoint at least once
- [ ] You've seen 401, 404, 409 and 422 responses and they share one shape
- [ ] You can find a request in the logs by its ID
- [ ] `JWT_SECRET` in `.env` is long and random, and the warning is gone

Nothing to commit: `.env` is in `.gitignore` on purpose, because secrets never go into git.
