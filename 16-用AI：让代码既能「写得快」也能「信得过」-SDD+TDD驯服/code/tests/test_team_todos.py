from fastapi.testclient import TestClient

from app import app


def test_create_team_todo_trims_title_and_defaults_to_active(client, create_team):
    team = create_team("Engineering")

    response = client.post(f"/teams/{team['id']}/todos", json={"title": "  ship demo  "})

    assert response.status_code == 201
    todo = response.json()
    assert todo["team_id"] == team["id"]
    assert todo["title"] == "ship demo"
    assert todo["done"] is False


def test_create_team_todo_rejects_invalid_title_or_missing_team(client, create_team):
    team = create_team("Engineering")

    for payload in [{"title": ""}, {"title": "   "}, {"title": "a" * 101}, {}]:
        response = client.post(f"/teams/{team['id']}/todos", json=payload)
        assert response.status_code == 422

    missing_team = client.post("/teams/999/todos", json={"title": "ship demo"})
    assert missing_team.status_code == 404


def test_team_todos_are_isolated_and_filterable(client, create_team):
    engineering = create_team("Engineering")
    design = create_team("Design")

    active = client.post(f"/teams/{engineering['id']}/todos", json={"title": "api"}).json()
    done = client.post(f"/teams/{engineering['id']}/todos", json={"title": "docs"}).json()
    client.patch(f"/teams/{engineering['id']}/todos/{done['id']}", json={"done": True})
    client.post(f"/teams/{design['id']}/todos", json={"title": "mockup"})

    all_items = client.get(f"/teams/{engineering['id']}/todos")
    active_items = client.get(f"/teams/{engineering['id']}/todos", params={"status": "active"})
    done_items = client.get(f"/teams/{engineering['id']}/todos", params={"status": "done"})
    invalid_status = client.get(f"/teams/{engineering['id']}/todos", params={"status": "closed"})

    assert [todo["id"] for todo in all_items.json()] == [active["id"], done["id"]]
    assert [todo["id"] for todo in active_items.json()] == [active["id"]]
    assert [todo["id"] for todo in done_items.json()] == [done["id"]]
    assert invalid_status.status_code == 422


def test_update_team_todo_title_done_and_empty_payload(client, create_team):
    team = create_team("Engineering")
    todo = client.post(f"/teams/{team['id']}/todos", json={"title": "api"}).json()

    renamed = client.patch(
        f"/teams/{team['id']}/todos/{todo['id']}",
        json={"title": "  API v1  ", "done": True},
    )
    same_done = client.patch(f"/teams/{team['id']}/todos/{todo['id']}", json={"done": True})
    undone = client.patch(f"/teams/{team['id']}/todos/{todo['id']}", json={"done": False})
    empty = client.patch(f"/teams/{team['id']}/todos/{todo['id']}", json={})

    assert renamed.status_code == 200
    assert renamed.json()["title"] == "API v1"
    assert renamed.json()["done"] is True
    assert same_done.status_code == 200
    assert same_done.json()["done"] is True
    assert undone.status_code == 200
    assert undone.json()["done"] is False
    assert empty.status_code == 422


def test_update_team_todo_rejects_invalid_title_and_wrong_team(client, create_team):
    engineering = create_team("Engineering")
    design = create_team("Design")
    todo = client.post(f"/teams/{engineering['id']}/todos", json={"title": "api"}).json()

    for payload in [{"title": ""}, {"title": "   "}, {"title": "a" * 101}]:
        response = client.patch(f"/teams/{engineering['id']}/todos/{todo['id']}", json=payload)
        assert response.status_code == 422

    wrong_team = client.patch(f"/teams/{design['id']}/todos/{todo['id']}", json={"done": True})
    missing_team = client.patch("/teams/999/todos/999", json={"done": True})
    missing_todo = client.patch(f"/teams/{engineering['id']}/todos/999", json={"done": True})

    assert wrong_team.status_code == 404
    assert missing_team.status_code == 404
    assert missing_todo.status_code == 404


def test_delete_team_todo(client, create_team):
    team = create_team("Engineering")
    todo = client.post(f"/teams/{team['id']}/todos", json={"title": "api"}).json()

    deleted = client.delete(f"/teams/{team['id']}/todos/{todo['id']}")

    assert deleted.status_code == 204
    assert client.get(f"/teams/{team['id']}/todos").json() == []
    assert client.delete(f"/teams/{team['id']}/todos/{todo['id']}").status_code == 404


def test_delete_team_todo_rejects_wrong_or_missing_team(client, create_team):
    engineering = create_team("Engineering")
    design = create_team("Design")
    todo = client.post(f"/teams/{engineering['id']}/todos", json={"title": "api"}).json()

    assert client.delete(f"/teams/{design['id']}/todos/{todo['id']}").status_code == 404
    assert client.delete(f"/teams/999/todos/{todo['id']}").status_code == 404


def test_sqlite_persists_data_for_same_database(db_path, client, create_user, create_team):
    user = create_user("alice")
    team = create_team("Engineering")
    client.post(f"/teams/{team['id']}/members", json={"user_id": user["id"]})
    client.post(f"/teams/{team['id']}/todos", json={"title": "api"})

    with TestClient(app) as next_client:
        assert next_client.get("/users").json()[0]["username"] == "alice"
        assert next_client.get("/teams").json()[0]["name"] == "Engineering"
        assert next_client.get(f"/teams/{team['id']}/members").json()[0]["username"] == "alice"
        assert next_client.get(f"/teams/{team['id']}/todos").json()[0]["title"] == "api"
