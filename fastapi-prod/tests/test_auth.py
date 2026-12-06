from tests.conftest import register_and_login


async def test_health_and_request_id(client):
    r = await client.get("/health/live")
    assert r.status_code == 200
    assert r.headers["X-Request-ID"]

    r = await client.get("/health/ready", headers={"X-Request-ID": "abc123"})
    assert r.json() == {"status": "ok"}
    assert r.headers["X-Request-ID"] == "abc123"  # upstream ID is propagated


async def test_register_returns_user_without_password(client):
    r = await client.post(
        "/api/v1/auth/register", json={"email": "Bob@Example.com", "password": "longenough"}
    )
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "bob@example.com"
    assert "password" not in body and "hashed_password" not in body


async def test_duplicate_email_is_conflict(client):
    await register_and_login(client, "dup@example.com")
    r = await client.post(
        "/api/v1/auth/register", json={"email": "DUP@example.com", "password": "longenough"}
    )
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "conflict"


async def test_validation_error_shape(client):
    r = await client.post("/api/v1/auth/register", json={"email": "nope", "password": "x"})
    assert r.status_code == 422
    err = r.json()["error"]
    assert err["code"] == "validation_error"
    assert {tuple(d["loc"]) for d in err["details"]} == {("body", "email"), ("body", "password")}


async def test_login_wrong_password(client):
    await register_and_login(client, "carol@example.com")
    r = await client.post(
        "/api/v1/auth/token", data={"username": "carol@example.com", "password": "wrong-pass"}
    )
    assert r.status_code == 401
    assert r.headers["WWW-Authenticate"] == "Bearer"


async def test_me_requires_valid_token(client, auth_headers):
    assert (await client.get("/api/v1/users/me")).status_code == 401
    bad = await client.get("/api/v1/users/me", headers={"Authorization": "Bearer garbage"})
    assert bad.status_code == 401

    r = await client.get("/api/v1/users/me", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["email"] == "alice@example.com"
