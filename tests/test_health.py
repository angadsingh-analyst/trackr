"""Health payload and /health route semantics without production configuration."""

from starlette.testclient import TestClient

from trackr.health import health_app, health_payload


class _FailingConnectable:
    def connect(self):
        raise ConnectionError("unavailable")


def _assert_safe_body(body: object) -> None:
    blob = str(body).lower()
    assert "postgresql" not in blob
    assert "password" not in blob
    assert "sqlite:///" not in blob
    assert "database_url" not in blob
    assert "trackr.db" not in blob


def test_reachable_database(engine):
    status, body = health_payload(engine)
    assert status == 200
    assert body == {"ok": True, "database": "reachable"}
    _assert_safe_body(body)


def test_unreachable_database():
    status, body = health_payload(_FailingConnectable())
    assert status == 503
    assert body == {"ok": False, "database": "unreachable"}
    _assert_safe_body(body)


def test_health_route_reachable(engine):
    client = TestClient(health_app(engine))
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"ok": True, "database": "reachable"}
    _assert_safe_body(response.json())
    _assert_safe_body(response.text)


def test_health_route_unreachable():
    client = TestClient(health_app(_FailingConnectable()))
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json() == {"ok": False, "database": "unreachable"}
    _assert_safe_body(response.json())
