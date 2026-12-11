import pytest

from app import create_app


@pytest.fixture
def client(tmp_path):
    return create_app(str(tmp_path / "t.db")).test_client()


def auth(client, name):
    creds = {"name": name, "password": "long-test-password"}
    client.post("/register", json=creds)
    token = client.post("/login", json=creds).get_json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_owner_can_read_note(client):
    alice = auth(client, "alice")
    note = client.post("/notes", json={"body": "hi"}, headers=alice).get_json()
    assert client.get(f"/notes/{note['id']}", headers=alice).get_json()["body"] == "hi"


def test_other_user_cannot_read_note(client):
    alice, bob = auth(client, "alice"), auth(client, "bobby")
    note = client.post("/notes", json={"body": "secret"}, headers=alice).get_json()
    assert client.get(f"/notes/{note['id']}", headers=bob).status_code == 404


def test_requires_token(client):
    assert client.get("/notes/1").status_code == 401


def test_rejects_weak_password(client):
    r = client.post("/register", json={"name": "carol", "password": "123"})
    assert r.status_code == 400
