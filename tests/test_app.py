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


def test_services_endpoint_has_bus_types_and_gates_timings():
    client = app.test_client()
    response = client.get("/api/services")
    payload = response.get_json()
    service_types = {service["serviceType"] for service in payload["services"]}
    assert response.status_code == 200
    assert {"Palle Velugu", "Deluxe", "Super Luxury"}.issubset(service_types)
    assert all(service.get("gatesTime") for service in payload["services"])


def test_create_request_validation():
    client = app.test_client()
    response = client.post("/api/requests", json={})
    assert response.status_code == 400
    assert response.get_json()["success"] is False
