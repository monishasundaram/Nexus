import pytest
from fastapi.testclient import TestClient

from app import config, security
from app.main import app


def test_security_headers_are_on_every_api_response(client):
    r = client.get("/api/health")
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["x-frame-options"] == "DENY"
    assert r.headers["referrer-policy"] == "no-referrer" and r.headers["cache-control"] == "no-store"
    err = client.get("/api/environments/999999")
    assert err.status_code == 404 and err.headers["x-content-type-options"] == "nosniff"


def test_only_allowed_hosts_are_served(client):
    assert client.get("/api/health", headers={"host": "localhost:8000"}).status_code == 200
    assert client.get("/api/health", headers={"host": "127.0.0.1:8000"}).status_code == 200
    bad = client.get("/api/health", headers={"host": "evil.example"})
    assert bad.status_code == 400 and bad.json() == {"detail": "Invalid host header."}
    assert client.get("/api/health", headers={"host": "evil.example:8000"}).status_code == 400


def test_allowed_hosts_can_be_extended_by_configuration(client, monkeypatch):
    monkeypatch.setattr(config, "ALLOWED_HOSTS", ["localhost", "campus.lan"])
    assert client.get("/api/health", headers={"host": "campus.lan"}).status_code == 200
    assert client.get("/api/health", headers={"host": "127.0.0.1"}).status_code == 400


def test_oversized_bodies_are_refused_before_any_work(client, monkeypatch):
    monkeypatch.setattr(config, "MAX_BODY_BYTES", 500)
    big = {"name": "x" * 2000}
    r = client.post("/api/environments", json=big)
    assert r.status_code == 413 and "limit" in r.json()["detail"]
    assert client.get("/api/environments").json() == []                      # nothing was created
    assert client.post("/api/environments", json={"name": "small"}).status_code == 201


def test_streamed_bodies_without_a_declared_length_are_also_limited(client, monkeypatch):
    monkeypatch.setattr(config, "MAX_BODY_BYTES", 500)

    def chunks():
        for _ in range(10):
            yield b'{"name": "' + b"x" * 200 + b'"}'
    r = client.post("/api/environments", content=chunks(), headers={"content-type": "application/json"})
    assert r.status_code == 413 and client.get("/api/environments").json() == []


def test_heavy_endpoints_are_rate_limited_and_others_are_not(client, monkeypatch):
    monkeypatch.setattr(config, "HEAVY_LIMIT_PER_MINUTE", 3)
    security.limiter.reset()
    codes = [client.post("/api/scenarios/999/simulate").status_code for _ in range(5)]
    assert codes == [404, 404, 404, 429, 429]                                # the limiter counts before the route runs
    limited = client.post("/api/scenarios/999/simulate")
    assert limited.headers["retry-after"].isdigit() and int(limited.headers["retry-after"]) >= 1
    assert "Too many" in limited.json()["detail"]
    for _ in range(10):
        assert client.get("/api/health").status_code == 200                  # ordinary requests are never limited
    assert client.get("/api/environments").status_code == 200


def test_rate_limit_window_slides():
    t = [0.0]
    lim = security.RateLimiter(clock=lambda: t[0])
    assert [lim.check("a", 2) for _ in range(2)] == [None, None]
    wait = lim.check("a", 2)
    assert wait is not None and 59 <= wait <= 60
    assert lim.check("b", 2) is None                                         # another client is independent
    t[0] = 61.0
    assert lim.check("a", 2) is None


def test_cors_allows_the_app_origin_and_nobody_else(client):
    ok = client.options("/api/environments", headers={"origin": "http://localhost:5173",
                                                       "access-control-request-method": "POST"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    bad = client.options("/api/environments", headers={"origin": "http://evil.example",
                                                        "access-control-request-method": "POST"})
    assert "access-control-allow-origin" not in bad.headers


def test_an_unexpected_crash_returns_a_generic_error_and_no_internals(monkeypatch):
    @app.get("/api/_test_boom")
    def boom():
        raise RuntimeError("secret internal detail /home/user/.env")
    try:
        c = TestClient(app, base_url="http://localhost", raise_server_exceptions=False)
        r = c.get("/api/_test_boom")
        assert r.status_code == 500 and r.json() == {"detail": "Internal server error."}
        assert "secret" not in r.text and r.headers["x-content-type-options"] == "nosniff"
    finally:
        app.router.routes[:] = [x for x in app.router.routes if getattr(x, "path", "") != "/api/_test_boom"]


@pytest.mark.parametrize("path", ["/api/environments/abc", "/api/simulations/1.5", "/api/analyses/-"])
def test_malformed_ids_are_a_clean_422(client, path):
    r = client.get(path)
    assert r.status_code == 422 and "detail" in r.json()


@pytest.mark.parametrize("payload", [{"name": ""}, {"name": "x" * 500}, {"name": None}, {}, [], "text"])
def test_bad_environment_payloads_are_rejected(client, payload):
    assert client.post("/api/environments", json=payload).status_code == 422
    assert client.get("/api/environments").json() == []


def test_markup_in_names_is_stored_as_plain_text_and_returned_unchanged(client):
    env = client.post("/api/environments", json={"name": "<script>alert(1)</script>"}).json()
    got = client.get(f"/api/environments/{env['id']}").json()
    assert got["name"] == "<script>alert(1)</script>"                         # rendering escapes it; the API never executes it
    assert client.get(f"/api/environments/{env['id']}").headers["content-type"].startswith("application/json")
