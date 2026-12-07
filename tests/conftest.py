
"""Shared fixtures.

SAFETY: database tests run ONLY against TEST_DB_NAME (default
calcx_calculator_test). They refuse to run if that name equals the real
database or does not end with "_test", so production history can never
be wiped by a test run.
"""

import pytest

from config import load_database_config
from database.connection import Database, DatabaseError


def _assert_safe(db: Database) -> None:
    cfg = load_database_config()

    assert db.database_name != cfg.name, (
        "Refusing to run tests on the production database"
    )

    assert db.database_name.endswith("_test"), (
        "Test database name must end with _test"
    )


@pytest.fixture(scope="session")
def test_database():
    cfg = load_database_config()
    name = cfg.test_name

    if name == cfg.name or not name.endswith("_test"):
        pytest.skip(
            "TEST_DB_NAME must differ from DB_NAME and end with '_test'"
        )

    db = Database(cfg, database_name=name)

    try:
        db.initialize_schema()
    except DatabaseError as exc:
        db.close()
        pytest.skip(f"MySQL test database not available: {exc}")

    yield db

    db.close()


@pytest.fixture
def clean_db(test_database):
    """The test database, emptied before each test."""

    _assert_safe(test_database)

    with test_database.cursor(dictionary=False) as cur:
        cur.execute("DELETE FROM ai_explanations")
        cur.execute("DELETE FROM calculation_history")
        cur.execute("DELETE FROM user_settings")

    return test_database
