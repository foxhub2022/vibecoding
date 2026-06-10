def test_create_user_trims_username_and_lists_by_id(client):
    first = client.post("/users", json={"username": "  alice  "})
    second = client.post("/users", json={"username": "bob"})

    assert first.status_code == 201
    assert first.json()["username"] == "alice"
    assert second.status_code == 201

    listed = client.get("/users")
    assert listed.status_code == 200
    assert [user["username"] for user in listed.json()] == ["alice", "bob"]


def test_create_user_rejects_invalid_username(client):
    invalid_payloads = [
        {"username": ""},
        {"username": "   "},
        {"username": "a" * 31},
        {},
    ]

    for payload in invalid_payloads:
        response = client.post("/users", json=payload)
        assert response.status_code == 422


def test_create_user_rejects_duplicate_username(client):
    assert client.post("/users", json={"username": "alice"}).status_code == 201

    duplicate = client.post("/users", json={"username": "alice"})

    assert duplicate.status_code == 409
