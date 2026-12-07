"""Database tests for CalcX.

These tests use the isolated test database configured through TEST_DB_NAME.
They must never connect to or modify the production database.
"""

import csv

import pytest

from config import load_database_config
from database.connection import (
    Database,
    DatabaseError,
    DatabaseUnavailableError,
)
from database.history import HistoryRepository, export_history_csv
from database.settings import SettingsRepository


@pytest.fixture
def repo(clean_db):
    return HistoryRepository(clean_db)


def test_insert_and_retrieve(repo):
    new_id = repo.add("sin(30)+cos(60)", "1", "DEG")

    entry = repo.get(new_id)

    assert entry.expression == "sin(30)+cos(60)"
    assert entry.result == "1"
    assert entry.angle_mode == "DEG"
    assert entry.created_at is not None


def test_list_recent_is_newest_first(repo):
    repo.add("1+1", "2", "DEG")
    repo.add("2+2", "4", "RAD")

    assert [
        entry.expression for entry in repo.list_recent()
    ] == ["2+2", "1+1"]


def test_search_by_expression_and_result(repo):
    repo.add("sin(30)", "0.5", "DEG")
    repo.add("10+20", "30", "DEG")

    assert [
        entry.expression for entry in repo.search("sin")
    ] == ["sin(30)"]

    assert [
        entry.expression for entry in repo.search("30")
    ] == ["10+20", "sin(30)"]

    assert repo.search("nothing-matches") == []


def test_search_treats_percent_and_underscore_literally(repo):
    repo.add("50%", "0.5", "DEG")
    repo.add("500", "500", "DEG")
    repo.add("value_name", "10", "DEG")

    assert [
        entry.expression for entry in repo.search("%")
    ] == ["50%"]

    assert [
        entry.expression for entry in repo.search("_")
    ] == ["value_name"]


def test_sql_injection_attempt_is_stored_as_plain_text(repo):
    nasty = "1'); DROP TABLE calculation_history; --"

    repo.add(nasty, "0", "DEG")

    latest = repo.list_recent()[0]

    assert repo.get(latest.id).expression == nasty
    assert repo.count() == 1
    assert repo.search("' OR '1'='1") == []


def test_delete_single_entry(repo):
    keep = repo.add("1+1", "2", "DEG")
    drop = repo.add("2+2", "4", "DEG")

    assert repo.delete(drop) is True
    assert repo.delete(drop) is False

    assert [
        entry.id for entry in repo.list_recent()
    ] == [keep]


def test_clear_all(repo):
    for i in range(3):
        repo.add(f"{i}+1", str(i + 1), "DEG")

    assert repo.clear_all() == 3
    assert repo.count() == 0


def test_history_persists_after_restart(clean_db):
    original_database_name = clean_db.database_name

    HistoryRepository(clean_db).add("5!", "120", "DEG")

    # Create a separate connection to simulate an application restart.
    # Do not close clean_db because it is shared with other tests.
    restarted = Database(
        load_database_config(),
        database_name=original_database_name,
    )

    try:
        entries = HistoryRepository(restarted).list_recent()

        assert [
            (entry.expression, entry.result)
            for entry in entries
        ] == [("5!", "120")]

    finally:
        restarted.close()


def test_initialize_schema_never_deletes_existing_rows(clean_db):
    repo = HistoryRepository(clean_db)

    repo.add("1+1", "2", "DEG")

    # This is what the application does during startup.
    clean_db.initialize_schema()

    assert repo.count() == 1


def test_ai_explanations_saved_and_cascade_deleted(repo):
    calc_id = repo.add("sqrt(144)", "12", "DEG")

    repo.add_explanation(calc_id, "Step 1 ...", "beginner")
    repo.add_explanation(calc_id, "More detail ...", "detailed")

    stored = repo.get_explanations(calc_id)

    assert [
        explanation.explanation_type for explanation in stored
    ] == ["beginner", "detailed"]

    repo.delete(calc_id)

    assert repo.get_explanations(calc_id) == []


def test_explanation_for_missing_calculation_is_rejected(repo):
    with pytest.raises(DatabaseError):
        repo.add_explanation(999999, "orphan", "beginner")


def test_failed_transaction_rolls_back(clean_db):
    repo = HistoryRepository(clean_db)

    with pytest.raises(RuntimeError):
        with clean_db.cursor() as cur:
            cur.execute(
                """
                INSERT INTO calculation_history
                    (expression, result, angle_mode)
                VALUES ('x', '1', 'DEG')
                """
            )

            raise RuntimeError("something went wrong mid-transaction")

    assert repo.count() == 0


def test_invalid_angle_mode_rejected_by_constraint(clean_db):
    with pytest.raises(DatabaseError):
        with clean_db.cursor() as cur:
            cur.execute(
                """
                INSERT INTO calculation_history
                    (expression, result, angle_mode)
                VALUES ('x', '1', 'BAD')
                """
            )


def test_export_csv(repo, tmp_path):
    repo.add("1+1", "2", "DEG")
    repo.add("sin(30)", "0.5", "RAD")

    path = tmp_path / "out.csv"

    exported_count = export_history_csv(
        repo.list_all(),
        path,
    )

    assert exported_count == 2

    with path.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.reader(file))

    assert rows[0] == [
        "id",
        "expression",
        "result",
        "angle_mode",
        "created_at",
    ]

    assert rows[1][1:4] == ["sin(30)", "0.5", "RAD"]


def test_settings_upsert(clean_db):
    settings = SettingsRepository(clean_db)

    assert settings.get("theme", "dark") == "dark"

    settings.set("theme", "light")
    settings.set("theme", "dark")
    settings.set("precision", "6")

    assert settings.get("theme") == "dark"

    assert settings.get_all() == {
        "theme": "dark",
        "precision": "6",
    }


def test_unreachable_database_raises_friendly_error():
    cfg = load_database_config()

    broken_config = type(cfg)(
        host="127.0.0.1",
        port=1,
        user="nobody",
        password="x",
        name=cfg.test_name,
        test_name=cfg.test_name,
    )

    broken = Database(broken_config)

    try:
        with pytest.raises(DatabaseUnavailableError):
            broken.connect()

        # The second attempt should fail quickly during the cooldown.
        with pytest.raises(DatabaseUnavailableError):
            broken.connect()

    finally:
        broken.close()
