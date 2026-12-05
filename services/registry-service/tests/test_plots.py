from tests.conftest import DEMO_FARM, EAST_BLOCK_PLOT, EAST_FARM, NORTH_PLOT


def plot_body(**overrides):
    body = {
        "farm_id": DEMO_FARM,
        "name": "South block",
        "area_m2": 1000,
        "crop_id": "tomato",
        "planting_date": "2026-03-01",
        "soil_id": "loam",
        "row_spacing_m": 1.5,
        "emitter_spacing_m": 0.4,
        "emitter_id": "dripnet-pc-1.0",
        "lat": 31.25,
        "lon": 34.79,
    }
    body.update(overrides)
    return body


def assert_problem(response, status, code):
    assert response.status_code == status
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["status"] == status
    assert body["code"] == code


def test_create_plot_returns_201_with_exact_fields(client):
    response = client.post("/v1/plots", json=plot_body())

    assert response.status_code == 201
    body = response.json()
    assert set(body) == set(plot_body()) | {"id"}
    assert body["planting_date"] == "2026-03-01"


def test_create_plot_rejects_non_positive_area(client):
    assert_problem(client.post("/v1/plots", json=plot_body(area_m2=0)), 422, "VALIDATION")


def test_create_plot_rejects_non_positive_spacing(client):
    assert_problem(client.post("/v1/plots", json=plot_body(row_spacing_m=0)), 422, "VALIDATION")
    assert_problem(client.post("/v1/plots", json=plot_body(emitter_spacing_m=-1)), 422, "VALIDATION")


def test_create_plot_rejects_future_planting_date(client):
    assert_problem(
        client.post("/v1/plots", json=plot_body(planting_date="2999-01-01")), 422, "VALIDATION"
    )


def test_create_plot_rejects_out_of_range_coordinates(client):
    assert_problem(client.post("/v1/plots", json=plot_body(lat=91)), 422, "VALIDATION")
    assert_problem(client.post("/v1/plots", json=plot_body(lon=-181)), 422, "VALIDATION")


def test_create_plot_rejects_unknown_crop_soil_emitter(client):
    assert_problem(client.post("/v1/plots", json=plot_body(crop_id="rice")), 422, "VALIDATION")
    assert_problem(client.post("/v1/plots", json=plot_body(soil_id="mud")), 422, "VALIDATION")
    assert_problem(client.post("/v1/plots", json=plot_body(emitter_id="x")), 422, "VALIDATION")


def test_create_plot_rejects_unknown_farm(client):
    assert_problem(client.post("/v1/plots", json=plot_body(farm_id="nope")), 422, "VALIDATION")


def test_duplicate_name_on_same_farm_returns_409(client):
    response = client.post("/v1/plots", json=plot_body(name="North block"))

    assert_problem(response, 409, "CONFLICT")


def test_same_name_on_another_farm_is_allowed(client):
    response = client.post("/v1/plots", json=plot_body(farm_id=EAST_FARM, name="North block"))

    assert response.status_code == 201


def test_list_plots_filters_by_farm(client):
    response = client.get(f"/v1/plots?farm_id={EAST_FARM}")

    assert response.status_code == 200
    assert {p["id"] for p in response.json()} == {
        "c1000000-0000-4000-8000-000000000003",
        "c1000000-0000-4000-8000-000000000004",
    }


def test_list_plots_without_query_returns_all(client):
    assert len(client.get("/v1/plots").json()) == 4


def test_list_plots_for_farm_without_plots_returns_empty_array(client):
    created = client.post("/v1/farms", json={"name": "Bare"}).json()

    response = client.get(f"/v1/plots?farm_id={created['id']}")

    assert response.status_code == 200
    assert response.json() == []


def test_get_plot_by_id(client):
    response = client.get(f"/v1/plots/{NORTH_PLOT}")

    assert response.status_code == 200
    assert response.json()["name"] == "North block"


def test_get_unknown_plot_returns_404(client):
    assert_problem(client.get("/v1/plots/nope"), 404, "NOT_FOUND")


def test_patch_plot_changes_only_given_fields(client):
    response = client.patch(f"/v1/plots/{NORTH_PLOT}", json={"area_m2": 1200})

    assert response.status_code == 200
    body = response.json()
    assert body["area_m2"] == 1200
    assert body["name"] == "North block"
    assert body["crop_id"] == "tomato"


def test_patch_plot_revalidates_the_result(client):
    assert_problem(client.patch(f"/v1/plots/{NORTH_PLOT}", json={"area_m2": 0}), 422, "VALIDATION")
    assert_problem(client.patch(f"/v1/plots/{NORTH_PLOT}", json={"soil_id": "mud"}), 422, "VALIDATION")


def test_patch_plot_to_duplicate_name_returns_409(client):
    assert_problem(
        client.patch(f"/v1/plots/{EAST_BLOCK_PLOT}", json={"name": "North block"}), 409, "CONFLICT"
    )


def test_patch_unknown_plot_returns_404(client):
    assert_problem(client.patch("/v1/plots/nope", json={"area_m2": 5}), 404, "NOT_FOUND")


def test_delete_plot_returns_204(client):
    assert client.delete(f"/v1/plots/{NORTH_PLOT}").status_code == 204
    assert client.get(f"/v1/plots/{NORTH_PLOT}").status_code == 404


def test_delete_unknown_plot_returns_404(client):
    assert_problem(client.delete("/v1/plots/nope"), 404, "NOT_FOUND")
