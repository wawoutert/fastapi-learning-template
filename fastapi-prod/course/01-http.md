# Module 1: How the web works: HTTP

> **You'll learn:** what actually travels between a client and a server, and how to read it.
> **Time:** 45 min · **Builds on:** module 0 · **Branch:** none needed (no code changes)

---

## How it works

### Clients, servers and requests

Every interaction with a web app is a **request** from a **client** (a browser, PowerShell, a
phone app) to a **server**, followed by exactly one **response**. That's the whole model.
HTTP is the agreed format for those messages. It's plain text, so you can read it.

A request looks like this:

```
POST /api/v1/tasks?notify=true HTTP/1.1      ← method, path, query
Host: localhost:8000                          ← headers: one "Name: value" per line
Authorization: Bearer eyJhbGciOi...
Content-Type: application/json
                                              ← empty line: headers end here
{"title": "Buy milk"}                         ← body (optional)
```

And a response:

```
HTTP/1.1 201 Created                          ← status code + reason
content-type: application/json
x-request-id: 6a7ae638ba1744c3aac5ec9b4ec87595

{"id": 1, "title": "Buy milk", "done": false, ...}
```

### The URL

```
http://localhost:8000/api/v1/tasks?done=true&limit=5
└─┬─┘  └───┬───┘ └┬─┘└──────┬─────┘└────────┬───────┘
scheme   host   port     path            query string
```

`localhost` means "this computer". The port (8000) picks which program on the computer receives
the request: uvicorn listens on 8000.

### Methods: what you want to do

| Method | Meaning | Changes data? | Safe to repeat? |
|---|---|---|---|
| `GET` | Read something | No | Yes |
| `POST` | Create something new | Yes | **No**: twice = two tasks |
| `PATCH` | Change part of something | Yes | Yes |
| `PUT` | Replace something completely | Yes | Yes |
| `DELETE` | Remove something | Yes | Yes |

"Safe to repeat" is called **idempotent**. It matters when a network fails halfway: a client can
safely retry a `DELETE`, but retrying a `POST` might create a duplicate.

### Status codes: what happened

| Range | Meaning | Common ones in this app |
|---|---|---|
| 2xx | Success | 200 OK, 201 Created, 204 No Content (success, nothing to return) |
| 4xx | **The client** made a mistake | 401 not logged in, 403 not allowed, 404 not found, 405 wrong method, 409 conflict, 422 invalid input |
| 5xx | **The server** made a mistake | 500 internal error, 503 temporarily unavailable |

The difference between 4xx and 5xx matters: a 4xx means "fix your request"; a 5xx means
"we have a bug or an outage". Production teams get alerted on 5xx, not on 4xx.

### Headers: metadata

Headers carry everything that isn't the data itself. Some you'll meet in this course:

| Header | Direction | Purpose |
|---|---|---|
| `Content-Type: application/json` | both | "the body is JSON" |
| `Authorization: Bearer ...` | request | "this is who I am" (module 8) |
| `X-Request-ID` | both | an id for this one request, for tracing it in the logs (module 11) |
| `WWW-Authenticate: Bearer` | response | "you need to log in, and this is how" |
| `Allow: GET` | response | "these methods are allowed here" (with a 405) |
| `Vary: Origin` | response | added by the CORS settings, for browser caches |

### HTTP is stateless

The server doesn't remember you between requests. Every request must carry everything needed to
handle it, which is why your login token is sent in **every** request, not just once (module 8).

### JSON

APIs mostly send data as JSON: text that looks like Python dicts and lists, with `true`, `false`
and `null` instead of `True`, `False` and `None`.

---

## Find it in the code

- `app/api/routes/health.py`: the simplest endpoint in the app. Which **method** and **path** does
  `live()` respond to? Hint: the router's `prefix` plus the decorator's path.
- `app/api/routes/tasks.py`: find one endpoint for each of `GET`, `POST`, `PATCH`, `DELETE`.
  Which one returns **204**, and why does it have no body?

---

## Hands-on

Start the server (module 0, Step 4) if it isn't running.

### Step 1: See a raw response

`curl.exe` is a command-line HTTP client built into Windows. `-i` makes it show the status line
and headers, not just the body.

```powershell
curl.exe -i http://localhost:8000/health/live
```

✅ **Check:** you see something like this. Find the status code, the `content-type` header, the
`x-request-id` header, and the body:

```
HTTP/1.1 200 OK
date: Wed, 09 Dec 2026 22:19:23 GMT
server: uvicorn
content-length: 15
content-type: application/json
x-request-id: 6a7ae638ba1744c3aac5ec9b4ec87595
vary: Origin

{"status":"ok"}
```

> Type `curl.exe`, not `curl`. In Windows PowerShell, `curl` is a different command
> (`Invoke-WebRequest`) that shows its output very differently.

### Step 2: Make the server say "no"

Predict the status code **before** you run each command, then check.

```powershell
curl.exe -i http://localhost:8000/api/v1/nope
curl.exe -i -X POST http://localhost:8000/health/live
curl.exe -i http://localhost:8000/api/v1/users/me
```

(`-X POST` changes the method.)

✅ **Check:** you got 404, 405 and 401. For each, find one **header** that's only in that
response, and explain why it's there.

<details><summary>Answer</summary>

- 404: nothing special; the path simply doesn't exist.
- 405: `allow: GET`. The path exists, but only for `GET`, so the server tells you what *is* allowed.
- 401: `www-authenticate: Bearer`. You need to log in, using a Bearer token.
</details>

All three bodies have the **same shape**: `{"error": {"code", "message", "request_id"}}`.
That's deliberate (module 11): clients can handle every error the same way.

### Step 3: Watch your browser do it

1. Open http://localhost:8000/docs, press `F12` to open the developer tools, and choose the
   **Network** tab.
2. Reload the page (`F5`).

✅ **Check:** find the request for `openapi.json` in the list. Click it, and find its status
code, its response headers, and its response (the full description of the API, as JSON). This is
how `/docs` knows what your API looks like.

### Step 4: Send JSON from PowerShell

To *send* data, use `Invoke-RestMethod`: it converts your data to JSON and parses the JSON
response into a PowerShell object.

```powershell
$body = @{ email = "http-test@example.com"; password = "password123" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/auth/register -ContentType "application/json" -Body $body
```

✅ **Check:** you see your new user, with an `id`. Now run the **same command again**.
It fails with an error that contains `(409) Conflict`. To see the error's JSON body:

```powershell
try { Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/auth/register -ContentType "application/json" -Body $body } catch { $_.ErrorDetails.Message }
```

✅ **Check:** the body says `Email is already registered`. You just saw that `POST` is not
idempotent, and how the server protects itself.

### Step 5: Log in and send a header

Logging in returns a token (module 8 explains what it is). You then send it in the
`Authorization` header with every request:

```powershell
$login = Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/auth/token -Body @{ username = "http-test@example.com"; password = "password123" }
$headers = @{ Authorization = "Bearer $($login.access_token)" }
Invoke-RestMethod http://localhost:8000/api/v1/users/me -Headers $headers
```

Notice that login is sent as a **form** (`-Body @{...}` without JSON), not as JSON. That's what the
OAuth2 standard requires (module 8).

✅ **Check:** `/users/me` shows your user. Now repeat the request with `curl.exe -i` and the
header, to see the raw response:

```powershell
curl.exe -i http://localhost:8000/api/v1/users/me -H "Authorization: Bearer $($login.access_token)"
```

### Step 6: Create, change and delete a task

Use `/docs` for this one (it's easier for JSON bodies). Click **Authorize** (top right), log in
with your email as `username`, then:

1. `POST /api/v1/tasks` with `{"title": "Learn HTTP"}`. Note the status code and the `id`.
2. `PATCH /api/v1/tasks/{task_id}` with `{"done": true}`.
3. `DELETE /api/v1/tasks/{task_id}`.
4. `GET /api/v1/tasks/{task_id}` for the deleted task.

✅ **Check:** you got 201, 200, 204, 404. For each request, `/docs` shows a **Curl** box: the
equivalent command. Read one: you can see the method, the URL, and the headers that were sent.

---

## Check your understanding

<details><summary>1. A client gets a 422. Whose fault is it, and what should the client do?</summary>

The client's (4xx). The input didn't pass validation; the response `details` say which field and
why. Fix the input and try again. Retrying the same request will fail the same way.
</details>

<details><summary>2. Why does every request need the Authorization header, instead of logging in once?</summary>

HTTP is stateless: the server doesn't remember earlier requests, so each request must prove who it
comes from.
</details>

<details><summary>3. A network error happens while you send a DELETE. Is it safe to retry? And a POST?</summary>

DELETE is idempotent: deleting twice leaves the same result, so retrying is safe (the second
attempt may return 404). POST is not: if the first one did arrive, a retry creates a duplicate.
</details>

## Done when

- [ ] You've read a raw response with `curl.exe -i` and can name its parts
- [ ] You've caused a 401, 404, 405 and 409, and explained each
- [ ] You've used a token in the `Authorization` header
- [ ] You've done create → change → delete on a task and seen 201, 200, 204, 404

Nothing to commit in this module.

---

**Next:** [Module 2: Your first endpoints](02-routing.md) · [Course overview](../LEARN.md)
