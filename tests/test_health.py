from app.main import app


def test_health_mengembalikan_status_ok():
    client = app.test_client()
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok", "layanan": "portal-nusantara", "versi": "1.2.2"}
