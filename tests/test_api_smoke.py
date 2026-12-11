"""Smoke tests: the API boots and answers its basic endpoints."""


def test_health_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json().get("status") == "ok"


def test_docs_available(client):
    # OpenAPI docs should be served in development/test.
    r = client.get("/docs")
    assert r.status_code in (200, 404)  # 404 only if docs are disabled
    if r.status_code == 200:
        assert "swagger" in r.text.lower() or "html" in r.text.lower()


def test_unknown_route_404(client):
    r = client.get("/api/v1/does-not-exist")
    assert r.status_code == 404
