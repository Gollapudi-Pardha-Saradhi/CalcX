"""Left panel: persistent history from MySQL with search, reuse, delete, export."""

from __future__ import annotations

import logging
from tkinter import filedialog, messagebox
from typing import Callable

import customtkinter as ctk

from database.connection import DatabaseError
from database.history import HistoryEntry, HistoryRepository, export_history_csv

from . import theme

logger = logging.getLogger(__name__)


class HistoryPanel(ctk.CTkFrame):
    def __init__(self, master, repository: HistoryRepository,
                 on_reuse: Callable[[HistoryEntry], None],
                 on_explain: Callable[[HistoryEntry], None],
                 notify: Callable[[str, str], None]) -> None:
        super().__init__(master, fg_color=theme.PANEL, corner_radius=16)
        self.repository = repository
        self._on_reuse = on_reuse
        self._on_explain = on_explain
        self._notify = notify
        self._search_job = None
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(self, text="History", font=theme.font(16, "bold"),
                     text_color=theme.TEXT).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 4))

        self.search_entry = ctk.CTkEntry(
            self, placeholder_text="Search expressions or results", height=34,
            fg_color=theme.ENTRY_BG, border_color=theme.BORDER, text_color=theme.TEXT,
            corner_radius=10)
        self.search_entry.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 8))
        self.search_entry.bind("<KeyRelease>", self._on_search_key)

        self.list_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.list_frame.grid(row=2, column=0, sticky="nsew", padx=8, pady=0)
        self.list_frame.grid_columnconfigure(0, weight=1)

        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=3, column=0, sticky="ew", padx=16, pady=12)
        footer.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(footer, text="Export CSV", height=32, fg_color=theme.BUTTON,
                      hover_color=theme.BUTTON_HOVER, text_color=theme.TEXT,
                      corner_radius=10, command=self.export_csv).grid(
            row=0, column=0, padx=(0, 4), sticky="ew")
        ctk.CTkButton(footer, text="Clear all", height=32, fg_color=theme.BUTTON,
                      hover_color=theme.ERROR, text_color=theme.TEXT,
                      corner_radius=10, command=self.clear_all).grid(
            row=0, column=1, padx=(4, 0), sticky="ew")

    # ------------------------------------------------------------- rendering
    def refresh(self) -> None:
        term = self.search_entry.get().strip()
        try:
            entries = self.repository.search(term) if term else self.repository.list_recent()
        except DatabaseError as exc:
            self._render_message(f"History unavailable.\n{exc}", error=True)
            return
        if not entries:
            self._render_message("No matching calculations." if term
                                 else "No calculations yet.\nResults you calculate appear here.")
            return
        self._clear_list()
        for row, entry in enumerate(entries):
            self._add_card(row, entry)

    def _clear_list(self) -> None:
        for child in self.list_frame.winfo_children():
            child.destroy()

    def _render_message(self, text: str, error: bool = False) -> None:
        self._clear_list()
        ctk.CTkLabel(self.list_frame, text=text, wraplength=240, justify="left",
                     text_color=theme.ERROR if error else theme.TEXT_MUTED,
                     font=theme.font(12)).grid(row=0, column=0, padx=10, pady=20, sticky="w")

    def _add_card(self, row: int, entry: HistoryEntry) -> None:
        card = ctk.CTkFrame(self.list_frame, fg_color=theme.BUTTON, corner_radius=10)
        card.grid(row=row, column=0, sticky="ew", padx=4, pady=4)
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(card, text=entry.expression, anchor="w", justify="left", wraplength=230,
                     font=theme.font(13), text_color=theme.TEXT).grid(
            row=0, column=0, columnspan=3, sticky="w", padx=10, pady=(8, 0))
        ctk.CTkLabel(card, text=f"= {entry.result}", anchor="w", wraplength=230,
                     font=theme.font(15, "bold"), text_color=theme.ACCENT).grid(
            row=1, column=0, columnspan=3, sticky="w", padx=10)
        stamp = entry.created_at.strftime("%d %b %Y, %H:%M")
        ctk.CTkLabel(card, text=f"{entry.angle_mode}  \u00b7  {stamp}", anchor="w",
                     font=theme.font(10), text_color=theme.TEXT_MUTED).grid(
            row=2, column=0, columnspan=3, sticky="w", padx=10)

        actions = ctk.CTkFrame(card, fg_color="transparent")
        actions.grid(row=3, column=0, columnspan=3, sticky="ew", padx=6, pady=(2, 8))
        for col, (label, hover, command) in enumerate([
                ("Reuse", theme.ACCENT_HOVER, lambda e=entry: self._on_reuse(e)),
                ("Explain", theme.ACCENT_HOVER, lambda e=entry: self._on_explain(e)),
                ("\u2715", theme.ERROR, lambda e=entry: self.delete_entry(e))]):
            ctk.CTkButton(actions, text=label, width=58 if col < 2 else 32, height=24,
                          fg_color=theme.FUNCTION, hover_color=hover, text_color=theme.TEXT,
                          font=theme.font(11), corner_radius=8, command=command).grid(
                row=0, column=col, padx=3)

    # --------------------------------------------------------------- actions
    def _on_search_key(self, _event) -> None:
        if self._search_job is not None:
            self.after_cancel(self._search_job)
        self._search_job = self.after(250, self.refresh)

    def delete_entry(self, entry: HistoryEntry) -> None:
        try:
            self.repository.delete(entry.id)
        except DatabaseError as exc:
            self._notify(f"Could not delete: {exc}", "error")
            return
        self.refresh()
        self._notify("Entry deleted", "info")

    def clear_all(self) -> None:
        confirmed = messagebox.askyesno(
            "Clear all history",
            "Permanently delete ALL calculation history and saved AI explanations?\n\n"
            "This cannot be undone.", icon="warning", parent=self.winfo_toplevel())
        if not confirmed:
            return
        try:
            removed = self.repository.clear_all()
        except DatabaseError as exc:
            self._notify(f"Could not clear history: {exc}", "error")
            return
        self.refresh()
        self._notify(f"Deleted {removed} entries", "info")

    def export_csv(self) -> None:
        try:
            entries = self.repository.list_all()
        except DatabaseError as exc:
            self._notify(f"Could not read history: {exc}", "error")
            return
        if not entries:
            self._notify("History is empty - nothing to export", "info")
            return
        path = filedialog.asksaveasfilename(
            parent=self.winfo_toplevel(), defaultextension=".csv",
            filetypes=[("CSV file", "*.csv")], initialfile="calcx_history.csv")
        if not path:
            return
        try:
            count = export_history_csv(entries, path)
        except OSError as exc:
            self._notify(f"Could not write file: {exc}", "error")
            return
        self._notify(f"Exported {count} entries", "success")
