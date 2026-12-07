"""Settings dialog: precision, scientific notation, default angle mode, theme."""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from . import theme


class SettingsDialog(ctk.CTkToplevel):
    def __init__(self, master, current: dict, on_save: Callable[[dict], None]) -> None:
        super().__init__(master)
        self.title("Settings")
        self.geometry("380x420")
        self.resizable(False, False)
        self.configure(fg_color=theme.BG)
        self.transient(master)
        self._on_save = on_save

        self.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(self, text="Settings", font=theme.font(18, "bold"),
                     text_color=theme.TEXT).grid(row=0, column=0, sticky="w", padx=24, pady=(20, 10))

        # decimal precision
        self.precision_label = ctk.CTkLabel(self, text="", text_color=theme.TEXT,
                                            font=theme.font(13))
        self.precision_label.grid(row=1, column=0, sticky="w", padx=24)
        self.precision_slider = ctk.CTkSlider(self, from_=0, to=15, number_of_steps=15,
                                              progress_color=theme.ACCENT,
                                              button_color=theme.ACCENT,
                                              button_hover_color=theme.ACCENT_HOVER,
                                              command=self._update_precision_label)
        self.precision_slider.set(current["precision"])
        self.precision_slider.grid(row=2, column=0, sticky="ew", padx=24, pady=(4, 14))
        self._update_precision_label(current["precision"])

        # scientific notation
        self.scientific_var = ctk.BooleanVar(value=current["scientific"])
        ctk.CTkSwitch(self, text="Scientific notation", variable=self.scientific_var,
                      progress_color=theme.ACCENT, text_color=theme.TEXT).grid(
            row=3, column=0, sticky="w", padx=24, pady=8)

        # angle mode
        ctk.CTkLabel(self, text="Angle mode", text_color=theme.TEXT, font=theme.font(13)).grid(
            row=4, column=0, sticky="w", padx=24, pady=(10, 2))
        self.angle_button = ctk.CTkSegmentedButton(self, values=["DEG", "RAD"],
                                                   selected_color=theme.ACCENT,
                                                   selected_hover_color=theme.ACCENT_HOVER)
        self.angle_button.set(current["angle_mode"])
        self.angle_button.grid(row=5, column=0, sticky="w", padx=24)

        # theme
        ctk.CTkLabel(self, text="Theme", text_color=theme.TEXT, font=theme.font(13)).grid(
            row=6, column=0, sticky="w", padx=24, pady=(14, 2))
        self.theme_button = ctk.CTkSegmentedButton(self, values=["Dark", "Light"],
                                                   selected_color=theme.ACCENT,
                                                   selected_hover_color=theme.ACCENT_HOVER)
        self.theme_button.set(current["theme"].capitalize())
        self.theme_button.grid(row=7, column=0, sticky="w", padx=24)

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.grid(row=8, column=0, sticky="e", padx=24, pady=24)
        ctk.CTkButton(buttons, text="Cancel", width=90, fg_color=theme.BUTTON,
                      hover_color=theme.BUTTON_HOVER, text_color=theme.TEXT,
                      command=self.destroy).grid(row=0, column=0, padx=6)
        ctk.CTkButton(buttons, text="Save", width=90, fg_color=theme.ACCENT,
                      hover_color=theme.ACCENT_HOVER, text_color="#FFFFFF",
                      command=self._save).grid(row=0, column=1)

        self.after(150, self._grab)

    def _grab(self) -> None:
        try:
            self.grab_set()
            self.focus_set()
        except Exception:  # noqa: BLE001 - window not viewable yet; harmless
            pass

    def _update_precision_label(self, value) -> None:
        self.precision_label.configure(text=f"Decimal places: {int(round(float(value)))}")

    def _save(self) -> None:
        self._on_save({
            "precision": int(round(self.precision_slider.get())),
            "scientific": bool(self.scientific_var.get()),
            "angle_mode": self.angle_button.get(),
            "theme": self.theme_button.get().lower(),
        })
        self.destroy()
