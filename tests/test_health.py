from app.main import app


def test_health_mengembalikan_status_ok(monkeypatch):
    monkeypatch.setenv("APP_VERSION", "v9.9.9")
    client = app.test_client()
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {
        "status": "ok",
        "layanan": "portal-nusantara",
        "versi": "v9.9.9",
    }


def test_health_versi_default_dev(monkeypatch):
    monkeypatch.delenv("APP_VERSION", raising=False)
    client = app.test_client()
    response = client.get("/health")

    assert response.get_json()["versi"] == "dev"
