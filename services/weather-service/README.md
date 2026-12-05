# weather-service

Serves a daily forecast (ET0 and rain) for a point, from Open-Meteo. FastAPI + httpx.
The service knows coordinates and dates only.

## Run

```bash
cd services/weather-service
cp .env.example .env
uv sync
uv run uvicorn main:app --host 127.0.0.1 --port 8001
```

## Endpoint

`GET /v1/forecast?lat={lat}&lon={lon}&days={1..7}`

```json
{
  "lat": 31.25, "lon": 34.79, "source": "open-meteo",
  "fetched_at": "2026-12-05T18:19:56Z", "stale": false,
  "days": [{ "date": "2026-12-05", "et0_mm": 1.32, "rain_mm": 0.6 }]
}
```

## Open-Meteo fields used

| Our field | Open-Meteo daily variable | Unit |
|---|---|---|
| `et0_mm` | `et0_fao_evapotranspiration` (FAO-56 reference ET0) | mm/day |
| `rain_mm` | `precipitation_sum` (rain, showers and snow) | mm/day |

These names are only used in `provider.py`.

## Caching and failures

- Forecasts are cached in process memory per 0.1° grid cell (`floor(lat*10), floor(lon*10)`). Restarting empties the cache.
- A cached forecast is fresh for `FORECAST_FRESH_SECONDS` (3 h). While fresh, the provider is not called.
- A provider failure (timeout, error status, non-JSON body, missing or invalid value, fewer days than asked) is retried `PROVIDER_RETRIES` times (2). If it still fails, the last cached forecast is served with `stale: true`.
- A cached forecast older than `FORECAST_MAX_STALE_SECONDS` (24 h) is not served, even as stale. Reason: after a day the forecast no longer describes the weather, and a plan built on it could be wrong without the grower noticing. With no usable forecast the response is `503 UNAVAILABLE` with `Retry-After`.
- Values are never defaulted. A `null`, a non-number, or a short list counts as a provider failure.

## Flow

```mermaid
sequenceDiagram
    participant C as Caller
    participant W as weather-service
    participant O as Open-Meteo
    C->>W: GET /v1/forecast
    alt cache fresh (< 3 h)
        W-->>C: 200, stale false
    else not fresh
        loop up to 3 attempts
            W->>O: GET /v1/forecast
            alt ok
                O-->>W: daily values
            else timeout / error / bad body
                O-->>W: failure
            end
        end
        alt provider ok
            W-->>C: 200, stale false (cache updated)
        else provider failed, cache < 24 h old
            W-->>C: 200, stale true (cached values)
        else provider failed, no usable cache
            W-->>C: 503 UNAVAILABLE, Retry-After
        end
    end
```

## Test

```bash
uv run pytest
```

The provider is faked at `httpx.get`; no network is used by tests.
