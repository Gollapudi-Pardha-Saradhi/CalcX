"""Persistent calculation history and saved AI explanations.

Rules enforced here:
  * every query is parameterized (no string-built SQL values)
  * rows are deleted ONLY by delete() or clear_all(), which the UI calls
    after an explicit user action. Nothing deletes on startup or shutdown.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable

from .connection import Database

_COLUMNS = "id, expression, result, angle_mode, created_at"


@dataclass(frozen=True)
class HistoryEntry:
    id: int
    expression: str
    result: str
    angle_mode: str
    created_at: datetime


@dataclass(frozen=True)
class StoredExplanation:
    id: int
    calculation_id: int
    explanation: str
    explanation_type: str
    created_at: datetime


def _entry(row: dict) -> HistoryEntry:
    return HistoryEntry(row["id"], row["expression"], row["result"],
                        row["angle_mode"], row["created_at"])


def _escape_like(term: str) -> str:
    """Make % and _ typed by the user match literally in a LIKE query."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class HistoryRepository:
    def __init__(self, database: Database) -> None:
        self._db = database

    # ---- create ----------------------------------------------------------
    def add(self, expression: str, result: str, angle_mode: str) -> int:
        with self._db.cursor() as cur:
            cur.execute(
                "INSERT INTO calculation_history (expression, result, angle_mode) "
                "VALUES (%s, %s, %s)",
                (expression, result, angle_mode),
            )
            return cur.lastrowid

    # ---- read ------------------------------------------------------------
    def list_recent(self, limit: int = 200, offset: int = 0) -> list[HistoryEntry]:
        with self._db.cursor() as cur:
            cur.execute(
                f"SELECT {_COLUMNS} FROM calculation_history "
                "ORDER BY id DESC LIMIT %s OFFSET %s",
                (int(limit), int(offset)),
            )
            return [_entry(r) for r in cur.fetchall()]

    def list_all(self) -> list[HistoryEntry]:
        with self._db.cursor() as cur:
            cur.execute(f"SELECT {_COLUMNS} FROM calculation_history ORDER BY id DESC")
            return [_entry(r) for r in cur.fetchall()]

    def search(self, term: str, limit: int = 200) -> list[HistoryEntry]:
        pattern = f"%{_escape_like(term)}%"
        with self._db.cursor() as cur:
            cur.execute(
                f"SELECT {_COLUMNS} FROM calculation_history "
                "WHERE expression LIKE %s ESCAPE '\\\\' OR result LIKE %s ESCAPE '\\\\' "
                "ORDER BY id DESC LIMIT %s",
                (pattern, pattern, int(limit)),
            )
            return [_entry(r) for r in cur.fetchall()]

    def get(self, entry_id: int) -> HistoryEntry | None:
        with self._db.cursor() as cur:
            cur.execute(f"SELECT {_COLUMNS} FROM calculation_history WHERE id = %s",
                        (entry_id,))
            row = cur.fetchone()
            return _entry(row) if row else None

    def count(self) -> int:
        with self._db.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS n FROM calculation_history")
            return int(cur.fetchone()["n"])

    # ---- delete (explicit user actions only) ------------------------------
    def delete(self, entry_id: int) -> bool:
        with self._db.cursor() as cur:
            cur.execute("DELETE FROM calculation_history WHERE id = %s", (entry_id,))
            return cur.rowcount > 0

    def clear_all(self) -> int:
        """Delete ALL history. Call only after the user confirmed."""
        with self._db.cursor() as cur:
            cur.execute("DELETE FROM calculation_history")
            return cur.rowcount

    # ---- AI explanations --------------------------------------------------
    def add_explanation(self, calculation_id: int, text: str, explanation_type: str) -> int:
        with self._db.cursor() as cur:
            cur.execute(
                "INSERT INTO ai_explanations (calculation_id, explanation, explanation_type) "
                "VALUES (%s, %s, %s)",
                (calculation_id, text, explanation_type),
            )
            return cur.lastrowid

    def get_explanations(self, calculation_id: int) -> list[StoredExplanation]:
        with self._db.cursor() as cur:
            cur.execute(
                "SELECT id, calculation_id, explanation, explanation_type, created_at "
                "FROM ai_explanations WHERE calculation_id = %s ORDER BY id",
                (calculation_id,),
            )
            return [StoredExplanation(r["id"], r["calculation_id"], r["explanation"],
                                      r["explanation_type"], r["created_at"])
                    for r in cur.fetchall()]


def export_history_csv(entries: Iterable[HistoryEntry], path: str | Path) -> int:
    """Write entries to a CSV file (UTF-8 with BOM so Excel opens it correctly)."""
    count = 0
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "expression", "result", "angle_mode", "created_at"])
        for e in entries:
            writer.writerow([e.id, e.expression, e.result, e.angle_mode,
                             e.created_at.strftime("%Y-%m-%d %H:%M:%S")])
            count += 1
    return count
