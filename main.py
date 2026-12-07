
"""CalcX entry point: wires services together and starts the window."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler

from ai import AIExplainer
from calculator import CalculatorEngine, Memory
from config import (
    BASE_DIR,
    check_environment,
    load_app_config,
    load_database_config,
    load_openai_config,
)
from database.connection import Database, DatabaseError
from database.history import HistoryRepository
from database.settings import SettingsRepository
from database.conversations import ConversationRepository


def setup_logging() -> None:
    handler = RotatingFileHandler(
        BASE_DIR / "calcx.log",
        maxBytes=500_000,
        backupCount=2,
        encoding="utf-8",
    )
    logging.basicConfig(
        level=logging.INFO,
        handlers=[handler, logging.StreamHandler()],
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def load_saved_settings(settings: SettingsRepository, defaults) -> dict:
    """Read saved settings from MySQL; fall back to .env defaults on any problem."""

    values = {
        "angle_mode": defaults.default_angle_mode,
        "precision": defaults.decimal_precision,
        "scientific": False,
        "theme": defaults.theme,
        "memory": 0.0,
    }

    try:
        saved = settings.get_all()
    except DatabaseError:
        return values

    if saved.get("angle_mode") in ("DEG", "RAD"):
        values["angle_mode"] = saved["angle_mode"]

    if saved.get("precision", "").isdigit() and 0 <= int(saved["precision"]) <= 15:
        values["precision"] = int(saved["precision"])

    values["scientific"] = saved.get("scientific") == "1"

    if saved.get("theme") in ("dark", "light"):
        values["theme"] = saved["theme"]

    try:
        values["memory"] = float(saved.get("memory_value", 0.0))
    except ValueError:
        pass

    return values


def main() -> None:
    setup_logging()
    log = logging.getLogger("calcx")

    startup_messages = [
        p for p in check_environment() if "OPENAI" not in p
    ]
    ai_config = load_openai_config()

    database = Database(load_database_config())

    try:
        database.initialize_schema()
    except DatabaseError as exc:
        log.error("Database initialisation failed: %s", exc)
        startup_messages.append(
            f"Database offline - history will not be saved. {exc}"
        )

    # Initialize database repositories
    history = HistoryRepository(database)
    conversations = ConversationRepository(database)
    settings = SettingsRepository(database)

    # Load saved application settings
    saved = load_saved_settings(settings, load_app_config())

    # Initialize AI Assistant
    explainer = AIExplainer(ai_config)

    if not explainer.is_configured:
        startup_messages.append(
            "OpenAI API key not set - AI explanations are disabled."
        )

    # Import late because the application needs a display
    from interface.window import App, Services

    # Connect all services to the application
    services = Services(
        database=database,
        history=history,
        conversations=conversations,
        settings=settings,
        engine=CalculatorEngine(
            saved["angle_mode"],
            saved["precision"],
            saved["scientific"],
        ),
        memory=Memory(saved["memory"]),
        explainer=explainer,
        theme=saved["theme"],
    )

    notice = [" | ".join(startup_messages)] if startup_messages else []

    App(services, notice).mainloop()


if __name__ == "__main__":
    main()
