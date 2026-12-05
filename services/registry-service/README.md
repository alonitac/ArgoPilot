# registry-service

Farms, plots, and the read-only catalogues (crops, soils, emitters). FastAPI + SQLAlchemy.

## Run

```bash
cd services/registry-service
cp .env.example .env          # DATABASE_URL=sqlite:///./registry.db
uv sync
uv run python seed.py         # creates the tables and loads the 15 seed rows
uv run uvicorn main:app --host 127.0.0.1 --port 8000
```

`seed.py` drops and recreates all tables. Do not run it against a database with real data.

Switching to PostgreSQL is a config change only: set `DATABASE_URL` to a
`postgresql+psycopg://...` URL, install `psycopg`, and run `seed.py` against the empty database.
Not verified in this repo; SQLite is the only database tested.

## Test

```bash
uv run pytest
```

Tests use an in-memory SQLite database and reseed before each test.

## API

See the spec in the project task. Every error is `application/problem+json` with a `code`
of `VALIDATION`, `NOT_FOUND`, `CONFLICT`, or `UNAVAILABLE`.

Decisions the spec did not cover:

- `POST /v1/plots` with an unknown `farm_id` returns `422 VALIDATION` ("Unknown farm"), like an unknown crop.
- A wrong method on a catalogue route returns `405` with `code: VALIDATION`, since the spec's codes do not include one for 405.
- The `/health` and `/health2` endpoints and the legacy `tests/test_product_count.py` predate this work. `test_product_count.py` tests a `PRODUCTS` list that does not exist, so its two tests error.
