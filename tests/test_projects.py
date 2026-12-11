"""Projects: CRUD and ownership (real backend.app.api.projects).

ProjectCreate: {title, description, niche, language, type,
target_duration_seconds, channel_id}. IDs are ints; projects are
scoped to the user's organization — another org's project is 404.
"""
from tests.conftest import auth_headers


def _create(client, token, title="Finance 101"):
    return client.post("/api/v1/projects", headers=auth_headers(token),
                       json={"title": title, "niche": "personal finance",
                             "language": "en", "type": "long_form"})


def test_create_and_list_project(authed_client):
    client, token, _ = authed_client
    r = _create(client, token)
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    assert r.json()["title"] == "Finance 101"
    assert r.json()["stage"] == "IDEA"
    listed = client.get("/api/v1/projects", headers=auth_headers(token))
    assert listed.status_code == 200
    assert any(p["id"] == pid for p in listed.json())


def test_create_project_requires_auth(client):
    r = client.post("/api/v1/projects", json={"title": "Nope", "niche": "x"})
    assert r.status_code == 401


def test_get_missing_project_404(authed_client):
    client, token, _ = authed_client
    assert client.get("/api/v1/projects/999999",
                      headers=auth_headers(token)).status_code == 404


def test_update_and_delete_project(authed_client):
    client, token, _ = authed_client
    pid = _create(client, token).json()["id"]
    patched = client.patch(f"/api/v1/projects/{pid}", headers=auth_headers(token),
                           json={"title": "Finance 102"})
    assert patched.status_code == 200
    assert patched.json()["title"] == "Finance 102"
    assert client.delete(f"/api/v1/projects/{pid}",
                         headers=auth_headers(token)).status_code == 204
    assert client.get(f"/api/v1/projects/{pid}",
                      headers=auth_headers(token)).status_code == 404
