import os

# Must be set before the app modules read settings. In-memory SQLite keeps tests fast.
os.environ["DATABASE_URL"] = "sqlite://"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import seed  # noqa: E402
from main import app  # noqa: E402

DEMO_FARM = "b7e2c0a0-3c1d-4f0a-9a11-0c5d2e6f1001"
EAST_FARM = "b7e2c0a0-3c1d-4f0a-9a11-0c5d2e6f1002"
NORTH_PLOT = "c1000000-0000-4000-8000-000000000001"
EAST_BLOCK_PLOT = "c1000000-0000-4000-8000-000000000002"


@pytest.fixture(autouse=True)
def fresh_db():
    seed.main()


@pytest.fixture
def client():
    return TestClient(app)
