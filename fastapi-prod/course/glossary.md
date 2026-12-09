# Glossary

The module where each term is explained in depth is in brackets.

| Term | Meaning |
|---|---|
| **API** | Application Programming Interface: a way for programs to talk to each other. Here: URLs that accept and return JSON. [1] |
| **ASGI** | The standard way Python web servers (uvicorn) talk to async web frameworks (FastAPI). [2] |
| **Authentication** | Proving *who* you are (password, token). Failure: 401. [8] |
| **Authorization** | Deciding what you're *allowed* to do. Failure: 403 or 404. [9] |
| **Bearer token** | A token sent as `Authorization: Bearer <token>`. Whoever *bears* it gets access, so keep it secret. [8] |
| **Body** | The data part of a request or response, here usually JSON. [1] |
| **CI** | Continuous Integration: a server that runs your checks (lint, tests) on every push. [13] |
| **Client** | The program that sends requests: browser, PowerShell, a mobile app, another server. [1] |
| **Commit (database)** | Make a transaction's changes permanent. The opposite is *rollback*. [6] |
| **Constraint** | A rule the database enforces, e.g. UNIQUE, NOT NULL, FOREIGN KEY, CHECK. [6] |
| **CORS** | Browser rule controlling which *websites* may call your API from JavaScript. [1] |
| **Coverage** | Which lines of code your tests actually run. [8] |
| **Dependency (FastAPI)** | A function that FastAPI runs *before* your endpoint to provide something it needs (session, user, settings). [5] |
| **Dependency injection** | Declaring what a function needs instead of creating it yourself; the framework provides it. [5] |
| **Endpoint / route** | One method + path combination, like `GET /api/v1/tasks`, and the function that handles it. [2] |
| **Environment variable** | A named setting given to a process by the operating system, e.g. `DATABASE_URL`. [10] |
| **Fixture (pytest)** | A function that prepares something a test needs (an app, a client, a logged-in user). [3] |
| **Foreign key** | A column that points at a row in another table, like `tasks.owner_id → users.id`. [6] |
| **Hash (password)** | A one-way scramble of a password. You can check a password against it, but not reverse it. [8] |
| **Header** | A `Name: value` line of metadata sent with a request or response. [1] |
| **Idempotent** | Doing it twice has the same effect as doing it once (`PUT`, `DELETE`; not `POST`). [1] |
| **IDOR** | Insecure Direct Object Reference: accessing someone else's data by changing an id. [9] |
| **Index** | A lookup structure that makes searching a column fast. [6] |
| **JSON** | The text format APIs use for data: `{"title": "Buy milk", "done": false}`. [1] |
| **JWT** | JSON Web Token: a signed, readable token carrying claims like the user id and expiry. [8] |
| **Lifespan** | Code that runs once when the app starts and once when it stops. [5] |
| **Middleware** | Code that runs around *every* request, before and after the endpoint. [11] |
| **Migration** | A versioned script that changes the database's structure. [7] |
| **Model (ORM)** | A Python class that describes a database table (`app/models/`). [6] |
| **ORM** | Object-Relational Mapper (SQLAlchemy): lets you work with rows as Python objects. [6] |
| **Path parameter** | A variable part of the URL path: the `42` in `/tasks/42`. [2] |
| **Query parameter** | A `?name=value` pair after the path: `/tasks?done=true`. [2] |
| **Rollback** | Undo everything a transaction did. [6] |
| **Salt** | Random data mixed into each password hash, so equal passwords get different hashes. [8] |
| **Schema (Pydantic)** | A class describing the shape of API input or output (`app/schemas.py`). [4] |
| **Server** | The program that receives requests and sends responses (uvicorn + the app). [1] |
| **Service** | A plain Python function with business logic, called by routes (`app/services/`). [5] |
| **Session (database)** | SQLAlchemy's unit of work: tracks your changes and talks to the database. [6] |
| **SQL** | The language for asking a relational database questions and giving it changes. [6] |
| **Status code** | The 3-digit result of a request: 200 OK, 404 Not Found, ... [1] |
| **Transaction** | A group of database changes that succeed or fail together. [6] |
| **Validation** | Checking input against rules before using it. [4] |
