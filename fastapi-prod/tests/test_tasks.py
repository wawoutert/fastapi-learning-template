from tests.conftest import register_and_login

TASKS = "/api/v1/tasks"


async def test_task_crud(client, auth_headers):
    r = await client.post(TASKS, json={"title": "Write tests"}, headers=auth_headers)
    assert r.status_code == 201
    task = r.json()
    assert task["done"] is False

    r = await client.patch(f"{TASKS}/{task['id']}", json={"done": True}, headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["done"] is True
    assert r.json()["title"] == "Write tests"  # untouched field kept (PATCH semantics)

    r = await client.delete(f"{TASKS}/{task['id']}", headers=auth_headers)
    assert r.status_code == 204
    assert (await client.get(f"{TASKS}/{task['id']}", headers=auth_headers)).status_code == 404


async def test_pagination_and_filter(client, auth_headers):
    for i in range(5):
        await client.post(TASKS, json={"title": f"t{i}"}, headers=auth_headers)
    first = (await client.get(TASKS, params={"limit": 2}, headers=auth_headers)).json()
    await client.patch(
        f"{TASKS}/{first['items'][0]['id']}", json={"done": True}, headers=auth_headers
    )

    assert first["total"] == 5 and len(first["items"]) == 2
    assert first["items"][0]["title"] == "t4"  # newest first

    done = (await client.get(TASKS, params={"done": True}, headers=auth_headers)).json()
    assert done["total"] == 1

    too_big = await client.get(TASKS, params={"limit": 1000}, headers=auth_headers)
    assert too_big.status_code == 422


async def test_users_cannot_see_each_others_tasks(client, auth_headers):
    r = await client.post(TASKS, json={"title": "private"}, headers=auth_headers)
    task_id = r.json()["id"]

    mallory = await register_and_login(client, "mallory@example.com")
    assert (await client.get(f"{TASKS}/{task_id}", headers=mallory)).status_code == 404
    assert (
        await client.patch(f"{TASKS}/{task_id}", json={"done": True}, headers=mallory)
    ).status_code == 404
    assert (await client.delete(f"{TASKS}/{task_id}", headers=mallory)).status_code == 404
    assert (await client.get(TASKS, headers=mallory)).json()["total"] == 0


# ---- priority ----


async def test_priority_defaults_to_3(client, auth_headers):
    r = await client.post(TASKS, json={"title": "no priority given"}, headers=auth_headers)
    assert r.status_code == 201
    assert r.json()["priority"] == 3


async def test_priority_can_be_set_and_changed(client, auth_headers):
    r = await client.post(TASKS, json={"title": "urgent", "priority": 1}, headers=auth_headers)
    task_id = r.json()["id"]
    assert r.json()["priority"] == 1

    r = await client.patch(f"{TASKS}/{task_id}", json={"priority": 5}, headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["priority"] == 5
    assert r.json()["title"] == "urgent"  # other fields untouched


async def test_priority_out_of_range_is_rejected(client, auth_headers):
    for bad in (0, 6, -1, "high"):
        r = await client.post(TASKS, json={"title": "x", "priority": bad}, headers=auth_headers)
        assert r.status_code == 422, bad
        assert r.json()["error"]["details"][0]["loc"] == ["body", "priority"]


async def test_patch_rejects_explicit_null_for_required_fields(client, auth_headers):
    """Regression test: these used to crash with a 500 (NOT NULL constraint failed)."""
    r = await client.post(TASKS, json={"title": "x", "description": "d"}, headers=auth_headers)
    task_id = r.json()["id"]

    for field in ("title", "done", "priority"):
        r = await client.patch(f"{TASKS}/{task_id}", json={field: None}, headers=auth_headers)
        assert r.status_code == 422, field

    # description IS nullable, so null means "clear it"
    r = await client.patch(f"{TASKS}/{task_id}", json={"description": None}, headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["description"] is None
