def test_add_member_is_idempotent_and_lists_with_username(client, create_user, create_team):
    user = create_user("alice")
    team = create_team("Engineering")

    first = client.post(f"/teams/{team['id']}/members", json={"user_id": user["id"]})
    second = client.post(f"/teams/{team['id']}/members", json={"user_id": user["id"]})

    assert first.status_code == 200
    assert second.status_code == 200

    listed = client.get(f"/teams/{team['id']}/members")
    assert listed.status_code == 200
    assert listed.json() == [
        {
            "team_id": team["id"],
            "user_id": user["id"],
            "username": "alice",
            "joined_at": first.json()["joined_at"],
        }
    ]


def test_add_member_requires_existing_team_and_user(client, create_user, create_team):
    user = create_user("alice")
    team = create_team("Engineering")

    missing_team = client.post("/teams/999/members", json={"user_id": user["id"]})
    missing_user = client.post(f"/teams/{team['id']}/members", json={"user_id": 999})
    invalid_payload = client.post(f"/teams/{team['id']}/members", json={})

    assert missing_team.status_code == 404
    assert missing_user.status_code == 404
    assert invalid_payload.status_code == 422


def test_remove_member(client, create_user, create_team):
    user = create_user("alice")
    team = create_team("Engineering")
    assert client.post(f"/teams/{team['id']}/members", json={"user_id": user["id"]}).status_code == 200

    removed = client.delete(f"/teams/{team['id']}/members/{user['id']}")

    assert removed.status_code == 204
    assert client.get(f"/teams/{team['id']}/members").json() == []


def test_remove_member_returns_404_for_missing_resources_or_relation(client, create_user, create_team):
    user = create_user("alice")
    team = create_team("Engineering")

    assert client.delete(f"/teams/999/members/{user['id']}").status_code == 404
    assert client.delete(f"/teams/{team['id']}/members/999").status_code == 404
    assert client.delete(f"/teams/{team['id']}/members/{user['id']}").status_code == 404
