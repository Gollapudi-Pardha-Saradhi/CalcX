
"""Central configuration loader for CalcX.

Every other module imports settings from here instead of reading
environment variables itself. One place = easy to maintain.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Folder that contains this file (the project root)
BASE_DIR = Path(__file__).resolve().parent

# Read KEY=value lines from .env into the process environment
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class DatabaseConfig:
    host: str
    port: int
    user: str
    password: str
    name: str
    test_name: str


@dataclass(frozen=True)
class OpenAIConfig:
    api_key: str
    model: str
    base_url: str = "http://localhost:11434/v1"
    timeout: float = 30.0


@dataclass(frozen=True)
class AppConfig:
    default_angle_mode: str
    decimal_precision: int
    theme: str


def _get_int(name: str, default: int) -> int:
    """Read an integer environment variable, falling back to a default."""
    raw = os.getenv(name, "")
    try:
        return int(raw)
    except ValueError:
        return default


def load_database_config() -> DatabaseConfig:
    return DatabaseConfig(
        host=os.getenv("DB_HOST", "localhost"),
        port=_get_int("DB_PORT", 3306),
        user=os.getenv("DB_USER", ""),
        password=os.getenv("DB_PASSWORD", ""),
        name=os.getenv("DB_NAME", "calcx_calculator"),
        test_name=os.getenv("TEST_DB_NAME", "calcx_calculator_test"),
    )


def load_openai_config() -> OpenAIConfig:
    return OpenAIConfig(
        api_key=os.getenv("OPENAI_API_KEY", "ollama"),
        model=os.getenv("OPENAI_MODEL", "qwen2.5:3b"),
        base_url=os.getenv(
            "OLLAMA_BASE_URL",
            "http://localhost:11434/v1",
        ),
    )


def load_app_config() -> AppConfig:
    """Optional defaults. Invalid values silently fall back to safe ones."""
    angle = os.getenv("ANGLE_MODE", "DEG").strip().upper()
    if angle not in ("DEG", "RAD"):
        angle = "DEG"

    precision = _get_int("DECIMAL_PRECISION", 10)
    if not 0 <= precision <= 15:
        precision = 10

    theme = os.getenv("THEME", "dark").strip().lower()
    if theme not in ("dark", "light"):
        theme = "dark"

    return AppConfig(angle, precision, theme)


def check_environment() -> list[str]:
    """Return human-readable problems. Empty list = all good."""
    problems: list[str] = []

    if not (BASE_DIR / ".env").exists():
        problems.append(".env file not found (copy .env.example to .env).")

    db = load_database_config()

    if not db.user:
        problems.append("DB_USER is missing in .env.")

    if not db.password:
        problems.append("DB_PASSWORD is missing in .env.")

    raw_port = os.getenv("DB_PORT", "3306")

    if not raw_port.isdigit():
        problems.append("DB_PORT must be a whole number.")

    ai = load_openai_config()

    if not ai.api_key or ai.api_key.startswith("your_"):
        problems.append(
            "OPENAI_API_KEY is missing (AI explanations disabled)."
        )

    return problems
