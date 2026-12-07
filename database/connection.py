"""MySQL connection management.

Features:
  * one lazily-opened connection, re-opened automatically if it drops
  * a short cool-down after a failure, so the UI never freezes retrying
  * ``cursor()`` context manager = a transaction (commit on success,
    rollback on any error)
  * all MySQL errors are converted into our own DatabaseError types
"""

from __future__ import annotations

import logging
import re
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional

import mysql.connector
from mysql.connector import errors as mysql_errors

from config import DatabaseConfig

logger = logging.getLogger(__name__)

SCHEMA_PATH = Path(__file__).with_name("schema.sql")
RECONNECT_COOLDOWN_SECONDS = 10
_SAFE_NAME = re.compile(r"^[A-Za-z0-9_]{1,64}$")


class DatabaseError(Exception):
    """A query or transaction failed."""


class DatabaseUnavailableError(DatabaseError):
    """MySQL cannot be reached (down, wrong password, unknown database...)."""


def load_schema_statements(path: Path = SCHEMA_PATH) -> list[str]:
    """Read schema.sql and return the table statements.

    CREATE DATABASE / USE lines are skipped: the code creates and selects the
    configured database itself (so tests can use a different database name).
    """
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines()
             if not ln.strip().startswith("--")]
    statements = []
    for raw in "\n".join(lines).split(";"):
        statement = raw.strip()
        if not statement:
            continue
        head = statement.upper()
        if head.startswith("CREATE DATABASE") or head.startswith("USE "):
            continue
        statements.append(statement)
    return statements


class Database:
    def __init__(self, config: DatabaseConfig, database_name: Optional[str] = None) -> None:
        self._config = config
        self.database_name = database_name or config.name
        if not _SAFE_NAME.match(self.database_name):
            raise ValueError("Database name may only contain letters, digits and _")
        self._connection = None
        self._lock = threading.RLock()
        self._last_failure: Optional[float] = None

    # ---- connection handling ---------------------------------------------
    def _open(self, with_database: bool):
        if not self._config.user:
            raise DatabaseUnavailableError("DB_USER is not set. Check your .env file.")
        params = dict(
            host=self._config.host,
            port=self._config.port,
            user=self._config.user,
            password=self._config.password,
            connection_timeout=5,
            charset="utf8mb4",
        )
        if with_database:
            params["database"] = self.database_name
        try:
            return mysql.connector.connect(**params)
        except mysql_errors.Error as exc:
            raise DatabaseUnavailableError(f"Cannot connect to MySQL: {exc}") from exc

    def connect(self) -> None:
        with self._lock:
            if self._connection is not None:
                try:
                    if self._connection.is_connected():
                        return
                except mysql_errors.Error:
                    pass
                self._drop_connection()

            if (self._last_failure is not None
                    and time.monotonic() - self._last_failure < RECONNECT_COOLDOWN_SECONDS):
                raise DatabaseUnavailableError(
                    "Database is unavailable right now. Retrying automatically in a few seconds."
                )
            try:
                self._connection = self._open(with_database=True)
                self._last_failure = None
            except DatabaseUnavailableError:
                self._last_failure = time.monotonic()
                raise

    def _drop_connection(self) -> None:
        if self._connection is not None:
            try:
                self._connection.close()
            except mysql_errors.Error:
                pass
        self._connection = None

    def close(self) -> None:
        with self._lock:
            self._drop_connection()

    def is_available(self) -> bool:
        try:
            self.connect()
            return True
        except DatabaseError:
            return False

    # ---- transactions ----------------------------------------------------
    @contextmanager
    def cursor(self, dictionary: bool = True) -> Iterator:
        """Yield a cursor inside a transaction."""
        with self._lock:
            self.connect()
            conn = self._connection
            try:
                cur = conn.cursor(dictionary=dictionary)
            except mysql_errors.Error as exc:
                self._drop_connection()
                raise DatabaseUnavailableError(f"Lost connection to MySQL: {exc}") from exc

            try:
                yield cur
                conn.commit()
            except mysql_errors.Error as exc:
                self._rollback(conn)
                logger.error("Database error: %s", exc)
                if isinstance(exc, (mysql_errors.InterfaceError, mysql_errors.OperationalError)):
                    self._drop_connection()
                    self._last_failure = time.monotonic()
                    raise DatabaseUnavailableError(f"Lost connection to MySQL: {exc}") from exc
                raise DatabaseError(f"Database operation failed: {exc}") from exc
            except Exception:
                self._rollback(conn)
                raise
            finally:
                try:
                    cur.close()
                except mysql_errors.Error:
                    pass

    @staticmethod
    def _rollback(conn) -> None:
        try:
            conn.rollback()
        except mysql_errors.Error:
            pass

    # ---- schema ----------------------------------------------------------
    def initialize_schema(self) -> None:
        """Create the database and tables if missing. Never deletes anything."""
        statements = load_schema_statements()

        server_conn = self._open(with_database=False)
        try:
            cur = server_conn.cursor()
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{self.database_name}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            server_conn.commit()
            cur.close()
        except mysql_errors.Error as exc:
            raise DatabaseError(f"Could not create database: {exc}") from exc
        finally:
            server_conn.close()

        self._last_failure = None
        with self.cursor(dictionary=False) as cur:
            for statement in statements:
                cur.execute(statement)
