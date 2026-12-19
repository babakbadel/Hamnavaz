from fastapi.testclient import TestClient

from app.main import api_app


def test_root():
    response = TestClient(api_app).get("/")
    assert response.status_code == 200
    assert response.json()["name"] == "Hamnavaz API"


def test_health():
    response = TestClient(api_app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_database_readiness():
    response = TestClient(api_app).get("/system/ready")
    assert response.status_code == 200 and response.json() == {"status": "ready"}
    assert response.headers["cache-control"] == "no-store"


def test_readiness_redacts_connection_errors(caplog):
    from app.database.session import get_db

    class Broken:
        def execute(self, query):
            raise RuntimeError("private-test-value")

    api_app.dependency_overrides[get_db] = Broken
    try:
        response = TestClient(api_app).get("/system/ready")
        assert response.status_code == 503
        assert response.json() == {"status": "unavailable"}
        assert "private-test-value" not in response.text + caplog.text
    finally:
        del api_app.dependency_overrides[get_db]
