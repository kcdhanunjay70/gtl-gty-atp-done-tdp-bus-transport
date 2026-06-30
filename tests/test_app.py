from app import app


def test_health_endpoint():
    client = app.test_client()
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["success"] is True


def test_routes_endpoint_has_gates_route():
    client = app.test_client()
    response = client.get("/api/routes")
    payload = response.get_json()
    assert response.status_code == 200
    assert any("GATES" in " ".join(route.get("via", [])) for route in payload["routes"])


def test_create_request_validation():
    client = app.test_client()
    response = client.post("/api/requests", json={})
    assert response.status_code == 400
    assert response.get_json()["success"] is False
