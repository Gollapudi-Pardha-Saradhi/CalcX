
"""Main window: builds the layout and wires the panels together."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

import customtkinter as ctk

from ai import AIExplainer, CalculationContext
from calculator import CalculationResult, CalculatorEngine, Memory
from database.connection import Database, DatabaseError
from database.history import HistoryEntry, HistoryRepository
from database.settings import SettingsRepository
from database.conversations import ConversationRepository

from . import theme
from .ai_ui import AIPanel
from .calculator_ui import CalculatorPanel
from .history_ui import HistoryPanel
from .settings_ui import SettingsDialog

logger = logging.getLogger(__name__)


@dataclass
class Services:
    """Everything the window needs, created once in main.py."""

    database: Database
    history: HistoryRepository
    conversations: ConversationRepository
    settings: SettingsRepository
    engine: CalculatorEngine
    memory: Memory
    explainer: AIExplainer
    theme: str = "dark"


class App(ctk.CTk):

    def __init__(
        self,
        services: Services,
        startup_messages: list[str] | None = None,
    ) -> None:

        super().__init__()

        self.services = services

        # Application branding
        self.title("CalcX - AI Scientific Calculator")

        icon_path = (
            Path(__file__).resolve().parent.parent
            / "assets"
            / "calcx.ico"
        )

        if icon_path.exists():
            try:
                self.iconbitmap(str(icon_path))
                logger.info("CalcX application icon loaded successfully.")
            except Exception as exc:
                logger.warning("Could not load CalcX icon: %s", exc)
        else:
            logger.warning("CalcX application icon not found: %s", icon_path)

        self.geometry("1320x820")
        self.minsize(1040, 700)
        self.configure(fg_color=theme.BG)

        ctk.set_appearance_mode(services.theme)

        self._status_job = None
        self._chats_visible = False
        self._history_visible = False

        # Main window grid
        for column in range(4):
            self.grid_columnconfigure(column, weight=0, minsize=0)

        self.grid_rowconfigure(1, weight=1)

        self._build_header()

        # Status bar must exist before panels are initialized.
        self.status_label = ctk.CTkLabel(
            self,
            text="",
            anchor="w",
            font=theme.font(12),
            text_color=theme.TEXT_MUTED,
        )

        self.status_label.grid(
            row=2,
            column=0,
            columnspan=4,
            sticky="ew",
            padx=20,
            pady=(0, 8),
        )

        # Chat history sidebar
        self.chat_sidebar = ctk.CTkFrame(
            self,
            fg_color=theme.PANEL,
            corner_radius=14,
        )

        self.chat_sidebar.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self.chat_sidebar,
            text="Chat History",
            font=theme.font(18, "bold"),
            text_color=theme.TEXT,
        ).grid(
            row=0,
            column=0,
            sticky="w",
            padx=16,
            pady=(18, 10),
        )

        ctk.CTkLabel(
            self.chat_sidebar,
            text="Your saved conversations will appear here.",
            font=theme.font(12),
            text_color=theme.TEXT_MUTED,
            wraplength=190,
            justify="left",
        ).grid(
            row=1,
            column=0,
            sticky="nw",
            padx=16,
            pady=6,
        )

        # Calculator history panel
        self.history_panel = HistoryPanel(
            self,
            services.history,
            self._reuse_entry,
            self._explain_entry,
            self.notify,
        )

        # Calculator panel
        self.calculator_panel = CalculatorPanel(
            self,
            services.engine,
            services.memory,
            self._on_result,
            self._on_error,
            self._on_mode_change,
            self.notify,
        )

        self.calculator_panel.grid(
            row=1,
            column=2,
            sticky="nsew",
            padx=8,
            pady=8,
        )

        # AI Assistant panel
        self.ai_panel = AIPanel(
            self,
            services.explainer,
            services.history,
            services.conversations,
            self.notify,
            chat_sidebar=self.chat_sidebar,
        )

        self.ai_panel.grid(
            row=1,
            column=3,
            sticky="nsew",
            padx=(4, 14),
            pady=8,
        )

        self._update_layout()

        services.memory.on_change = self._save_memory

        self.protocol(
            "WM_DELETE_WINDOW",
            self._on_close,
        )

        self.after(
            100,
            self.history_panel.refresh,
        )

        for message in startup_messages or []:
            self.notify(message, "error")

    # ------------------------------------------------------------------ UI

    def _build_header(self) -> None:

        header = ctk.CTkFrame(
            self,
            fg_color=theme.PANEL,
            corner_radius=14,
        )

        header.grid(
            row=0,
            column=0,
            columnspan=4,
            sticky="ew",
            padx=14,
            pady=(12, 4),
        )

        header.grid_columnconfigure(1, weight=1)

        # Application name
        ctk.CTkLabel(
            header,
            text="CalcX",
            font=theme.font(25, "bold"),
            text_color=theme.ACCENT,
        ).grid(
            row=0,
            column=0,
            sticky="w",
            padx=(16, 0),
            pady=12,
        )

        # Application subtitle
        ctk.CTkLabel(
            header,
            text="AI-powered scientific calculator",
            font=theme.font(12),
            text_color=theme.TEXT_MUTED,
        ).grid(
            row=0,
            column=1,
            sticky="w",
            padx=(12, 0),
        )

        # Navigation buttons
        button_style = {
            "height": 34,
            "fg_color": theme.BUTTON,
            "hover_color": theme.BUTTON_HOVER,
            "text_color": theme.TEXT,
            "font": theme.font(12, "bold"),
            "corner_radius": 10,
        }

        self.chats_button = ctk.CTkButton(
            header,
            text="Chats",
            width=86,
            command=self._toggle_chats,
            **button_style,
        )

        self.chats_button.grid(
            row=0,
            column=2,
            padx=(6, 0),
        )

        self.history_button = ctk.CTkButton(
            header,
            text="History",
            width=86,
            command=self._toggle_history,
            **button_style,
        )

        self.history_button.grid(
            row=0,
            column=3,
            padx=(6, 0),
        )

        ctk.CTkButton(
            header,
            text="Settings",
            width=92,
            command=self.open_settings,
            **button_style,
        ).grid(
            row=0,
            column=4,
            padx=(6, 14),
        )

    # --------------------------------------------------------- sidebars

    def _toggle_chats(self) -> None:

        self._chats_visible = not self._chats_visible

        if self._chats_visible:
            self.chat_sidebar.grid(
                row=1,
                column=0,
                sticky="nsew",
                padx=(14, 6),
                pady=8,
            )

            self.chats_button.configure(
                text="Hide Chats",
                fg_color=theme.ACCENT,
                hover_color=theme.ACCENT_HOVER,
                text_color="#FFFFFF",
            )

        else:
            self.chat_sidebar.grid_remove()

            self.chats_button.configure(
                text="Chats",
                fg_color=theme.BUTTON,
                hover_color=theme.BUTTON_HOVER,
                text_color=theme.TEXT,
            )

        self._update_layout()

    def _toggle_history(self) -> None:

        self._history_visible = not self._history_visible

        if self._history_visible:
            self.history_panel.grid(
                row=1,
                column=1,
                sticky="nsew",
                padx=6,
                pady=8,
            )

            self.history_button.configure(
                text="Hide History",
                fg_color=theme.ACCENT,
                hover_color=theme.ACCENT_HOVER,
                text_color="#FFFFFF",
            )

            self.history_panel.refresh()

        else:
            self.history_panel.grid_remove()

            self.history_button.configure(
                text="History",
                fg_color=theme.BUTTON,
                hover_color=theme.BUTTON_HOVER,
                text_color=theme.TEXT,
            )

        self._update_layout()

    # --------------------------------------------------------- layout

    def _update_layout(self) -> None:

        # Chat sidebar
        self.grid_columnconfigure(
            0,
            weight=1 if self._chats_visible else 0,
            minsize=200 if self._chats_visible else 0,
        )

        # Calculator history
        self.grid_columnconfigure(
            1,
            weight=1 if self._history_visible else 0,
            minsize=210 if self._history_visible else 0,
        )

        # Calculator receives slightly more space
        self.grid_columnconfigure(
            2,
            weight=5,
            minsize=420,
        )

        # AI Assistant
        self.grid_columnconfigure(
            3,
            weight=4,
            minsize=320,
        )

    # --------------------------------------------------------- notifications

    def notify(
        self,
        message: str,
        kind: str = "info",
    ) -> None:

        """Show a message in the status bar for a few seconds."""

        if not hasattr(self, "status_label"):
            logger.warning(
                "Notification before status bar initialization: %s",
                message,
            )
            return

        colors = {
            "info": theme.TEXT_MUTED,
            "success": theme.SUCCESS,
            "error": theme.ERROR,
        }

        self.status_label.configure(
            text=message,
            text_color=colors.get(kind, theme.TEXT_MUTED),
        )

        if self._status_job is not None:
            try:
                self.after_cancel(self._status_job)
            except Exception:  # noqa: BLE001
                pass

        self._status_job = self.after(
            7000,
            lambda: self.status_label.configure(text=""),
        )

    # ------------------------------------------------------------ callbacks

    def _on_result(
        self,
        result: CalculationResult,
    ) -> None:

        calculation_id = None

        try:
            calculation_id = self.services.history.add(
                result.expression,
                result.formatted,
                result.angle_mode,
            )

            self.history_panel.refresh()

        except DatabaseError as exc:
            self.notify(
                f"History not saved: {exc}",
                "error",
            )

        self.ai_panel.set_target(
            CalculationContext.from_result(result),
            calculation_id,
        )

    def _on_error(
        self,
        expression: str,
        message: str,
    ) -> None:

        if not expression:
            return

        context = CalculationContext(
            expression,
            self.services.engine.angle_mode,
            error=message,
        )

        self.ai_panel.set_target(
            context,
            None,
        )

    def _on_mode_change(
        self,
        mode: str,
    ) -> None:

        self._save_setting(
            "angle_mode",
            mode,
        )

        self.notify(
            f"Angle mode: {mode}",
            "info",
        )

    def _reuse_entry(
        self,
        entry: HistoryEntry,
    ) -> None:

        if entry.angle_mode != self.services.engine.angle_mode:
            self.calculator_panel.set_mode(entry.angle_mode)

        self.calculator_panel.set_expression(
            entry.expression,
        )

    def _explain_entry(
        self,
        entry: HistoryEntry,
    ) -> None:

        """Rebuild the trace with the entry's own angle mode."""

        trace: tuple[str, ...] = ()

        try:
            engine = CalculatorEngine(
                entry.angle_mode,
                self.services.engine.precision,
                self.services.engine.scientific,
            )

            trace = tuple(
                engine.evaluate(entry.expression).trace_lines()
            )

        except Exception:  # noqa: BLE001
            logger.warning(
                "Could not rebuild trace for history entry %s",
                entry.id,
            )

        context = CalculationContext(
            entry.expression,
            entry.angle_mode,
            result=entry.result,
            trace=trace,
        )

        self.ai_panel.set_target(
            context,
            entry.id,
        )

    # ------------------------------------------------------------- settings

    def open_settings(self) -> None:

        engine = self.services.engine

        current = {
            "precision": engine.precision,
            "scientific": engine.scientific,
            "angle_mode": engine.angle_mode,
            "theme": self.services.theme,
        }

        SettingsDialog(
            self,
            current,
            self._apply_settings,
        )

    def _apply_settings(
        self,
        values: dict,
    ) -> None:

        engine = self.services.engine

        engine.precision = values["precision"]
        engine.scientific = values["scientific"]
        engine.angle_mode = values["angle_mode"]

        self.services.theme = values["theme"]

        ctk.set_appearance_mode(
            values["theme"],
        )

        self.calculator_panel.refresh_mode()

        for name, value in (
            ("precision", values["precision"]),
            ("scientific", int(values["scientific"])),
            ("angle_mode", values["angle_mode"]),
            ("theme", values["theme"]),
        ):

            self._save_setting(
                name,
                str(value),
            )

        self.notify(
            "Settings saved",
            "success",
        )

    def _save_setting(
        self,
        name: str,
        value: str,
    ) -> None:

        try:
            self.services.settings.set(
                name,
                value,
            )

        except DatabaseError as exc:
            self.notify(
                f"Setting not saved: {exc}",
                "error",
            )

    def _save_memory(
        self,
        value: float,
    ) -> None:

        self._save_setting(
            "memory_value",
            repr(value),
        )

    # ------------------------------------------------------------- lifecycle

    def report_callback_exception(
        self,
        exc,
        val,
        tb,
    ) -> None:

        """Tk callback error handler."""

        logger.error(
            "Unhandled UI error",
            exc_info=(exc, val, tb),
        )

        self.notify(
            "An unexpected error occurred. Details were written to calcx.log.",
            "error",
        )

    def _on_close(self) -> None:

        """Close the DB connection. Nothing is deleted on shutdown."""

        self.services.database.close()
        self.destroy()
