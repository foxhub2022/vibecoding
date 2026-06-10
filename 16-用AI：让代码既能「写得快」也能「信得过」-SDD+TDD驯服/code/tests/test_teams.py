def test_create_team_trims_name_and_lists_by_id(client):
    first = client.post("/teams", json={"name": "  Engineering  "})
    second = client.post("/teams", json={"name": "Design"})

    assert first.status_code == 201
    assert first.json()["name"] == "Engineering"
    assert second.status_code == 201

    listed = client.get("/teams")
    assert listed.status_code == 200
    assert [team["name"] for team in listed.json()] == ["Engineering", "Design"]


def test_create_team_rejects_invalid_name(client):
    invalid_payloads = [
        {"name": ""},
        {"name": "   "},
        {"name": "a" * 51},
        {},
    ]

    for payload in invalid_payloads:
        response = client.post("/teams", json=payload)
        assert response.status_code == 422


def test_create_team_rejects_duplicate_name(client):
    assert client.post("/teams", json={"name": "Engineering"}).status_code == 201

    duplicate = client.post("/teams", json={"name": "Engineering"})

    assert duplicate.status_code == 409
