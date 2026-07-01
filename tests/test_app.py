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


def test_places_endpoint_lists_native_places():
    client = app.test_client()
    response = client.get("/api/places")
    payload = response.get_json()
    assert response.status_code == 200
    assert {"Guntakal", "Gooty", "Anantapur", "Tadipatri"}.issubset(set(payload["places"]))


def test_planner_finds_college_to_native_bus():
    client = app.test_client()
    response = client.get("/api/planner?nativePlace=Guntakal&direction=college_to_home&time=16:30")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["trip"]["from"] == "GATES Institute of Technology"
    assert payload["trip"]["to"] == "Guntakal"
    assert payload["trip"]["results"]
    assert payload["trip"]["results"][0]["fare"] > 0


def test_planner_finds_morning_native_to_college_bus():
    client = app.test_client()
    response = client.get("/api/planner?nativePlace=Guntakal&direction=home_to_college&time=07:00")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["trip"]["from"] == "Guntakal"
    assert payload["trip"]["to"] == "GATES Institute of Technology"
    assert any(result["boardTime"] >= "07:00" for result in payload["trip"]["results"])


def test_create_request_validation():
    client = app.test_client()
    response = client.post("/api/requests", json={})
    assert response.status_code == 400
    assert response.get_json()["success"] is False
