def test_list_crops(client):
    response = client.get("/v1/crops")

    assert response.status_code == 200
    assert response.json() == [
        {"id": "tomato", "name": "Tomato"},
        {"id": "bell-pepper", "name": "Bell pepper"},
    ]


def test_get_crop(client):
    assert client.get("/v1/crops/tomato").json() == {"id": "tomato", "name": "Tomato"}


def test_get_unknown_crop_returns_404_problem(client):
    response = client.get("/v1/crops/rice")

    assert response.status_code == 404
    assert response.json()["code"] == "NOT_FOUND"


def test_get_soil(client):
    assert client.get("/v1/soils/sand").json() == {
        "id": "sand", "name": "Sand", "available_water_mm_per_m": 83,
    }


def test_list_soils_has_three(client):
    assert len(client.get("/v1/soils").json()) == 3


def test_get_emitter(client):
    assert client.get("/v1/emitters/dripnet-pc-1.0").json() == {
        "id": "dripnet-pc-1.0", "name": "DripNet PC", "flow_lph": 1.0,
    }


def test_list_emitters_has_four(client):
    assert len(client.get("/v1/emitters").json()) == 4


def test_catalogues_reject_other_methods_with_405_problem(client):
    for path in ["/v1/crops", "/v1/crops/tomato", "/v1/soils", "/v1/soils/sand",
                 "/v1/emitters", "/v1/emitters/dripnet-pc-1.0"]:
        response = client.post(path, json={})

        assert response.status_code == 405
        assert response.headers["content-type"].startswith("application/problem+json")
        assert response.json()["status"] == 405
