# planner-service

Turns a plot, its soil and emitter (from registry-service), and the forecast (from weather-service)
into a daily irrigation plan.

## Run

```bash
cd services/planner-service
cp .env.example .env          # REGISTRY_URL, WEATHER_URL, UPSTREAM_TIMEOUT_SECONDS
uv sync
uv run uvicorn main:app --host 127.0.0.1 --port 8002
```

## Endpoint

`GET /v1/plots/{plot_id}/plan?days={1..7}` (default 7)

```json
{
  "plot_id": "c1000000-0000-4000-8000-000000000001",
  "days": [
    {
      "date": "2026-12-05", "et0_mm": 1.32, "kc": 0.9,
      "litres": 0.0, "run_minutes": 0, "stale": false, "bucket_level_mm": 104.4
    }
  ]
}
```

- `litres` and `run_minutes` are 0 when no irrigation is needed that day.
- `bucket_level_mm` is the water left in the root zone at the end of the day (out of `TAW`).
- `stale` is true for every day when the forecast came from an old cache.

## The calculation

Full write-up and the formulas are in `irrigation.py`. Summary:

```
ETc         = ET0 * Kc(stage)                       mm/day
depletion   = max(0, depletion + ETc - rain)        mm missing from the root zone
TAW         = available water (mm/m, from soil) * root depth (0.6 m)
irrigate    when depletion > TAW / 2, then refill to 0 depletion
litres      = depletion * area_m2                   (1 mm over 1 m2 = 1 L)
run_minutes = litres / (emitters * flow_lph) * 60,  emitters = area / (row_spacing * emitter_spacing)
```

Worked check: 1000 m2, Kc 1.15, ET0 6.0 mm gives 6900 L; with 1.0 L/h emitters at 1.5 m x 0.4 m spacing
that is 248 minutes.

### Simplifications (read before trusting the numbers)

- **Kc values and stage lengths are from memory of FAO-56 Tables 11-12, not checked against the source.**
  Tomato: initial 0.60 (30 d), development 0.90 (40 d), mid 1.15 (45 d), late 0.80 (30 d).
  Bell pepper: initial 0.60 (30 d), development 0.80 (35 d), mid 1.05 (40 d), late 0.90 (20 d).
  FAO-56 interpolates Kc between stages; this uses a constant value per stage.
- One root depth (0.6 m) for every crop.
- The bucket starts full on the first day of the plan. No history is stored, so rain before today is ignored.
- Rain beyond the depletion is lost; no runoff or drainage model.
- Efficiency, leaching, and wind are not modelled.

## Errors

| Case | Status | `code` |
|---|---|---|
| `days` outside 1 to 7 | 422 | `VALIDATION` |
| Plot not in registry | 404 | `NOT_FOUND` |
| registry-service or weather-service down, timeout, bad response | 503 | `UPSTREAM_UNAVAILABLE`, `detail` names the service |

The planner never returns a plan built from missing data.

## Flow

```mermaid
sequenceDiagram
    participant F as Frontend
    participant P as planner-service
    participant R as registry-service
    participant W as weather-service
    F->>P: GET /v1/plots/{id}/plan
    P->>R: GET /v1/plots/{id}
    alt registry 404
        P-->>F: 404 NOT_FOUND
    else registry down / bad
        P-->>F: 503 UPSTREAM_UNAVAILABLE (registry-service)
    else ok
        P->>R: GET /v1/soils/{soil}, /v1/emitters/{emitter}
        P->>W: GET /v1/forecast?lat&lon&days
        alt weather down / bad
            P-->>F: 503 UPSTREAM_UNAVAILABLE (weather-service)
        else ok
            P->>P: build plan (irrigation.py)
            P-->>F: 200 plan (stale per day)
        end
    end
```

## Test

```bash
uv run pytest
```

Registry and weather are faked at `httpx.get`. The engine is tested with pure function calls.
