from tests.conftest import DEMO_FARM


def assert_problem(response, status, code):
    assert response.status_code == status
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["status"] == status
    assert body["code"] == code


def test_create_farm_returns_201_with_id_and_name(client):
    response = client.post("/v1/farms", json={"name": "New farm"})

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "New farm"
    assert "id" in body
    assert set(body) == {"id", "name"}


def test_create_farm_rejects_empty_name(client):
    assert_problem(client.post("/v1/farms", json={"name": ""}), 422, "VALIDATION")


def test_list_farms_returns_seeded_farms(client):
    response = client.get("/v1/farms")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_list_farms_returns_empty_array_when_none(client):
    for plot in client.get("/v1/plots").json():
        assert client.delete(f"/v1/plots/{plot['id']}").status_code == 204
    for farm in client.get("/v1/farms").json():
        assert client.delete(f"/v1/farms/{farm['id']}").status_code == 204

    response = client.get("/v1/farms")

    assert response.status_code == 200
    assert response.json() == []


def test_get_farm_by_id(client):
    response = client.get(f"/v1/farms/{DEMO_FARM}")

    assert response.status_code == 200
    assert response.json() == {"id": DEMO_FARM, "name": "Demo cooperative"}


def test_get_unknown_farm_returns_404(client):
    assert_problem(client.get("/v1/farms/does-not-exist"), 404, "NOT_FOUND")


def test_patch_farm_changes_only_given_fields(client):
    response = client.patch(f"/v1/farms/{DEMO_FARM}", json={"name": "Renamed"})

    assert response.status_code == 200
    assert response.json() == {"id": DEMO_FARM, "name": "Renamed"}


def test_patch_farm_rejects_empty_name(client):
    assert_problem(client.patch(f"/v1/farms/{DEMO_FARM}", json={"name": ""}), 422, "VALIDATION")


def test_patch_unknown_farm_returns_404(client):
    assert_problem(client.patch("/v1/farms/nope", json={"name": "x"}), 404, "NOT_FOUND")


def test_delete_farm_without_plots_returns_204(client):
    created = client.post("/v1/farms", json={"name": "Empty"}).json()

    response = client.delete(f"/v1/farms/{created['id']}")

    assert response.status_code == 204
    assert client.get(f"/v1/farms/{created['id']}").status_code == 404


def test_delete_farm_with_plots_returns_409(client):
    assert_problem(client.delete(f"/v1/farms/{DEMO_FARM}"), 409, "CONFLICT")


def test_delete_unknown_farm_returns_404(client):
    assert_problem(client.delete("/v1/farms/nope"), 404, "NOT_FOUND")
