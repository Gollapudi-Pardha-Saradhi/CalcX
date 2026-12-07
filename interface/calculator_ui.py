
"""Centre panel: displays, scientific keys, keypad, memory, DEG/RAD."""

from __future__ import annotations

import logging
from typing import Callable

import customtkinter as ctk

from calculator import CalculationResult, CalculatorEngine, CalculatorError, Memory
from calculator.engine import format_number

from . import theme

logger = logging.getLogger(__name__)

SCIENTIFIC_KEYS = [
    ("sin", "sin("), ("cos", "cos("), ("tan", "tan("), ("asin", "asin("),
    ("acos", "acos("), ("atan", "atan("), ("sinh", "sinh("),
    ("cosh", "cosh("), ("tanh", "tanh("), ("log", "log("), ("ln", "ln("),
    ("√x", "sqrt("), ("∛x", "cbrt("), ("x²", "**2"),
    ("x³", "**3"), ("xʸ", "**"), ("n!", "!"), ("|x|", "abs("),
    ("eˣ", "exp("), ("π", "pi"), ("e", "e"),
]

SCIENTIFIC_COLUMNS = 7

KEYPAD = [
    [("C", "clear", "clear"), ("(", "fn", "("), (")", "fn", ")"), ("⌫", "clear", "backspace")],
    [("7", "num", "7"), ("8", "num", "8"), ("9", "num", "9"), ("÷", "fn", "/")],
    [("4", "num", "4"), ("5", "num", "5"), ("6", "num", "6"), ("×", "fn", "*")],
    [("1", "num", "1"), ("2", "num", "2"), ("3", "num", "3"), ("−", "fn", "-")],
    [("0", "num", "0"), (".", "num", "."), ("=", "equals", "evaluate"), ("+", "fn", "+")],
]


class CalculatorPanel(ctk.CTkFrame):

    def __init__(
        self,
        master,
        engine: CalculatorEngine,
        memory: Memory,
        on_result: Callable[[CalculationResult], None],
        on_error: Callable[[str, str], None],
        on_mode_change: Callable[[str], None],
        notify: Callable[[str, str], None],
    ) -> None:

        super().__init__(
            master,
            fg_color=theme.PANEL,
            corner_radius=18,
            border_width=1,
            border_color=theme.BORDER,
        )

        self.engine = engine
        self.memory = memory
        self._on_result = on_result
        self._on_error = on_error
        self._on_mode_change = on_mode_change
        self._notify = notify

        self._last_result: CalculationResult | None = None

        self._build()

    # --------------------------------------------------------------- build

    def _build(self) -> None:

        self.grid_columnconfigure(0, weight=1)

        for row in range(6):
            self.grid_rowconfigure(row, weight=0)

        self.grid_rowconfigure(5, weight=1)

        # Calculator heading
        header = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )

        header.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=20,
            pady=(18, 8),
        )

        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Calculator",
            font=theme.font(19, "bold"),
            text_color=theme.TEXT,
        ).grid(
            row=0,
            column=0,
            sticky="w",
        )

        self.memory_label = ctk.CTkLabel(
            header,
            text="",
            font=theme.font(12, "bold"),
            text_color=theme.ACCENT,
            width=24,
        )

        self.memory_label.grid(
            row=0,
            column=1,
            padx=8,
        )

        self.mode_button = ctk.CTkButton(
            header,
            text=self.engine.angle_mode,
            width=72,
            height=32,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            text_color="#FFFFFF",
            font=theme.font(12, "bold"),
            corner_radius=12,
            command=self.toggle_mode,
        )

        self.mode_button.grid(
            row=0,
            column=2,
        )

        # Expression input
        self.entry = ctk.CTkEntry(
            self,
            height=58,
            font=theme.font(25),
            justify="right",
            fg_color=theme.ENTRY_BG,
            border_color=theme.BORDER,
            border_width=1,
            text_color=theme.TEXT,
            placeholder_text="Type or tap an expression",
            corner_radius=14,
        )

        self.entry.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=20,
            pady=(8, 5),
        )

        self.entry.bind("<Return>", self._enter_pressed)
        self.entry.bind("<KP_Enter>", self._enter_pressed)
        self.entry.bind("<Escape>", self._escape_pressed)

        # Result display
        result_frame = ctk.CTkFrame(
            self,
            fg_color=theme.ENTRY_BG,
            corner_radius=14,
            border_width=1,
            border_color=theme.BORDER,
        )

        result_frame.grid(
            row=2,
            column=0,
            sticky="ew",
            padx=20,
            pady=(6, 10),
        )

        result_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            result_frame,
            text="RESULT",
            font=theme.font(10, "bold"),
            text_color=theme.TEXT_MUTED,
        ).grid(
            row=0,
            column=0,
            sticky="w",
            padx=14,
            pady=(10, 0),
        )

        self._result_font = theme.font(32, "bold")
        self._error_font = theme.font(14)

        self.result_label = ctk.CTkLabel(
            result_frame,
            text="0",
            font=self._result_font,
            text_color=theme.TEXT,
            anchor="e",
            justify="right",
            wraplength=440,
        )

        self.result_label.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=14,
            pady=(0, 10),
        )

        # Memory controls
        tools = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )

        tools.grid(
            row=3,
            column=0,
            sticky="ew",
            padx=18,
            pady=(2, 10),
        )

        for col in range(5):
            tools.grid_columnconfigure(
                col,
                weight=1,
                uniform="tools",
            )

        memory_buttons = [
            ("MC", self._memory_clear),
            ("MR", self._memory_recall),
            ("M+", lambda: self._memory_change(+1)),
            ("M−", lambda: self._memory_change(-1)),
            ("Copy", self.copy_result),
        ]

        for col, (label, command) in enumerate(memory_buttons):

            self._make_button(
                tools,
                label,
                command,
                "fn",
                34,
                12,
            ).grid(
                row=0,
                column=col,
                padx=3,
                sticky="ew",
            )

        # Scientific functions
        sci = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )

        sci.grid(
            row=4,
            column=0,
            sticky="ew",
            padx=18,
            pady=(0, 10),
        )

        for col in range(SCIENTIFIC_COLUMNS):
            sci.grid_columnconfigure(
                col,
                weight=1,
                uniform="sci",
            )

        for index, (label, text) in enumerate(SCIENTIFIC_KEYS):

            button = self._make_button(
                sci,
                label,
                lambda t=text: self.insert_text(t),
                "fn",
                36,
                12,
            )

            button.grid(
                row=index // SCIENTIFIC_COLUMNS,
                column=index % SCIENTIFIC_COLUMNS,
                padx=3,
                pady=3,
                sticky="ew",
            )

        # Main number keypad
        pad = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )

        pad.grid(
            row=5,
            column=0,
            sticky="nsew",
            padx=18,
            pady=(0, 18),
        )

        for col in range(4):
            pad.grid_columnconfigure(
                col,
                weight=1,
                uniform="pad",
            )

        for row in range(5):
            pad.grid_rowconfigure(
                row,
                weight=1,
                uniform="padrow",
            )

        for row, keys in enumerate(KEYPAD):

            for col, (label, kind, action) in enumerate(keys):

                command = (
                    getattr(self, action)
                    if hasattr(self, action)
                    else lambda t=action: self.insert_text(t)
                )

                self._make_button(
                    pad,
                    label,
                    command,
                    kind,
                    48,
                    17,
                ).grid(
                    row=row,
                    column=col,
                    padx=4,
                    pady=4,
                    sticky="nsew",
                )

        self.refresh_memory_indicator()
        self.entry.focus_set()

    # --------------------------------------------------------------- buttons

    def _make_button(
        self,
        parent,
        text,
        command,
        kind,
        height,
        size,
    ):

        colors = {
            "num": (
                theme.BUTTON,
                theme.BUTTON_HOVER,
                theme.TEXT,
            ),
            "fn": (
                theme.FUNCTION,
                theme.FUNCTION_HOVER,
                theme.TEXT,
            ),
            "clear": (
                theme.BUTTON,
                theme.ERROR,
                theme.TEXT,
            ),
            "equals": (
                theme.ACCENT,
                theme.ACCENT_HOVER,
                "#FFFFFF",
            ),
        }[kind]

        def run():
            command()
            self.entry.focus_set()

        return ctk.CTkButton(
            parent,
            text=text,
            command=run,
            height=height,
            fg_color=colors[0],
            hover_color=colors[1],
            text_color=colors[2],
            font=theme.font(
                size,
                "bold" if kind == "equals" else "normal",
            ),
            corner_radius=12,
        )

    # ---------------------------------------------------------- text editing

    def insert_text(self, text: str) -> None:
        self.entry.insert("insert", text)

    def set_expression(self, text: str) -> None:
        self.entry.delete(0, "end")
        self.entry.insert(0, text)
        self.entry.icursor(len(text))
        self.entry.focus_set()

    def clear(self) -> None:
        self.entry.delete(0, "end")
        self._show_result("0")
        self._last_result = None

    def backspace(self) -> None:
        position = self.entry.index("insert")

        if position > 0:
            self.entry.delete(position - 1)

    def _enter_pressed(self, _event) -> str:
        self.evaluate()
        return "break"

    def _escape_pressed(self, _event) -> str:
        self.clear()
        return "break"

    # ----------------------------------------------------------- evaluation

    def evaluate(self) -> None:

        text = self.entry.get()

        try:
            result = self.engine.evaluate(text)

        except CalculatorError as exc:
            self._show_error(str(exc))
            self._on_error(text.strip(), str(exc))
            return

        except Exception:  # noqa: BLE001
            logger.exception(
                "Unexpected error evaluating %r",
                text,
            )

            self._show_error(
                "Unexpected error. Please check your expression."
            )

            return

        self._last_result = result
        self._show_result(result.formatted)
        self._on_result(result)

    def _show_result(self, text: str) -> None:

        self.result_label.configure(
            text=text,
            text_color=theme.TEXT,
            font=self._result_font,
        )

    def _show_error(self, message: str) -> None:

        self.result_label.configure(
            text=message,
            text_color=theme.ERROR,
            font=self._error_font,
        )

    def _current_value(self):

        text = self.entry.get().strip()

        if not text and self._last_result is not None:
            return self._last_result.value

        try:
            return self.engine.evaluate(text).value

        except CalculatorError as exc:
            self._show_error(str(exc))
            return None

    # --------------------------------------------------------------- memory

    def refresh_memory_indicator(self) -> None:
        self.memory_label.configure(
            text="M" if self.memory.has_value else ""
        )

    def _memory_clear(self) -> None:

        self.memory.clear()
        self.refresh_memory_indicator()

        self._notify(
            "Memory cleared",
            "info",
        )

    def _memory_recall(self) -> None:

        value = self.memory.recall()
        text = format_number(value, 12, False)

        self.insert_text(
            f"({text})" if value < 0 else text
        )

    def _memory_change(self, sign: int) -> None:

        value = self._current_value()

        if value is None:
            return

        if sign > 0:
            self.memory.add(float(value))
        else:
            self.memory.subtract(float(value))

        self.refresh_memory_indicator()

        self._notify(
            f"Memory = {format_number(self.memory.value, 10, False)}",
            "info",
        )

    # --------------------------------------------------------- mode / clipboard

    def toggle_mode(self) -> None:

        self.set_mode(
            "RAD" if self.engine.angle_mode == "DEG" else "DEG"
        )

    def set_mode(self, mode: str) -> None:

        self.engine.angle_mode = mode
        self.mode_button.configure(text=mode)
        self._on_mode_change(mode)

    def refresh_mode(self) -> None:
        self.mode_button.configure(
            text=self.engine.angle_mode
        )

    def copy_result(self) -> None:

        if self._last_result is None:
            self._notify(
                "Nothing to copy yet",
                "info",
            )
            return

        self.clipboard_clear()
        self.clipboard_append(self._last_result.formatted)

        self._notify(
            f"Copied {self._last_result.formatted}",
            "success",
        )
