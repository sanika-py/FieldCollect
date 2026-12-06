import asyncio
import fcntl
import os

import pytest
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient

from app.core.config import MONGO_URL
from app.core.indexes import INDEXES, SECURITY_INDEXES

PASSWORDS = {"SEED_PASSWORD_MANAGER": "test-manager-pw", "SEED_PASSWORD_AGENT": "test-agent-pw", "SEED_PASSWORD_ADMIN": "test-admin-pw"}
TEST_DB = f"fc_test_{os.environ.get('PYTEST_XDIST_WORKER', 'main')}"


@pytest.fixture(scope="session", autouse=True)
def _drop_test_db_when_finished():
    yield
    assert TEST_DB.startswith("fc_test_")
    MongoClient(MONGO_URL).drop_database(TEST_DB)  # one throwaway test database per worker, never the app database


@pytest.fixture
def run_db():
    """Runs an async test body against this worker's throwaway test database, emptied first."""

    def runner(body):
        async def wrapped():
            assert TEST_DB.startswith("fc_test_")
            client = AsyncIOMotorClient(MONGO_URL, tz_aware=True)
            try:
                db = client[TEST_DB]
                for name in [*INDEXES, *SECURITY_INDEXES]:
                    await db[name].delete_many({})
                return await body(db)
            finally:
                client.close()

        return asyncio.run(wrapped())

    return runner


@pytest.fixture
def live_db_lock():
    """Serialises tests that read or reset the shared app database across xdist workers."""
    with open("/tmp/fc_live_db.lock", "w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def pytest_collection_modifyitems(config, items):
    import os

    if os.environ.get("RUN_LIVE") == "1":
        return
    skip = pytest.mark.skip(reason="reads the live demo data, which the reset tests wipe; run alone with RUN_LIVE=1 on a freshly primed demo (scripts/prime_demo.sh)")
    for item in items:
        if "_live" in item.fspath.basename:
            item.add_marker(skip)
