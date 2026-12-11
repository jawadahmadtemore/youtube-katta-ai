"""Auth: register / login / protected routes (real backend.app.api.auth).

RegisterRequest: {email, password (min 8 chars), full_name,
organization_name}. LoginRequest: {email, password} -> {access_token}.
Register returns 201; duplicate email 400; bad login 401.
"""
import uuid


def _email():
    return f"tester-{uuid.uuid4().hex[:8]}@example.com"


def test_register_then_login(client):
    email = _email()
    r = client.post("/api/v1/auth/register",
                    json={"email": email, "password": "correct-horse-battery-staple",
                          "full_name": "Tester"})
    assert r.status_code == 201, r.text
    assert r.json()["email"] == email
    login = client.post("/api/v1/auth/login",
                        json={"email": email, "password": "correct-horse-battery-staple"})
    assert login.status_code == 200
    assert login.json().get("access_token")
    assert login.json().get("token_type") == "bearer"


def test_register_duplicate_email_400(client):
    email = _email()
    payload = {"email": email, "password": "correct-horse-battery-staple",
               "full_name": "Tester"}
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    assert client.post("/api/v1/auth/register", json=payload).status_code == 400


def test_register_short_password_rejected(client):
    r = client.post("/api/v1/auth/register",
                    json={"email": _email(), "password": "short",
                          "full_name": "Tester"})
    assert r.status_code == 422


def test_login_wrong_password_rejected(client):
    email = _email()
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "correct-horse-battery-staple",
                      "full_name": "Tester"})
    r = client.post("/api/v1/auth/login",
                    json={"email": email, "password": "wrong-password"})
    assert r.status_code == 401


def test_me_requires_auth(client):
    assert client.get("/api/v1/auth/me").status_code == 401


def test_me_with_token(authed_client):
    client, token, _ = authed_client
    r = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert "@example.com" in r.json()["email"]
