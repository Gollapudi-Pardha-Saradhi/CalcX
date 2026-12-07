"""Key/value application settings stored in MySQL (user_settings table)."""

from __future__ import annotations

from typing import Optional

from .connection import Database


class SettingsRepository:
    def __init__(self, database: Database) -> None:
        self._db = database

    def get(self, name: str, default: Optional[str] = None) -> Optional[str]:
        with self._db.cursor() as cur:
            cur.execute("SELECT setting_value FROM user_settings WHERE setting_name = %s",
                        (name,))
            row = cur.fetchone()
            return row["setting_value"] if row and row["setting_value"] is not None else default

    def set(self, name: str, value: str) -> None:
        with self._db.cursor() as cur:
            cur.execute(
                "INSERT INTO user_settings (setting_name, setting_value) VALUES (%s, %s) "
                "ON DUPLICATE KEY UPDATE setting_value = %s",
                (name, str(value), str(value)),
            )

    def get_all(self) -> dict[str, str]:
        with self._db.cursor() as cur:
            cur.execute("SELECT setting_name, setting_value FROM user_settings")
            return {r["setting_name"]: r["setting_value"] for r in cur.fetchall()}
