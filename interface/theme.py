"""Colours and fonts. Colours are (light, dark) pairs, so switching the
appearance mode re-colours every widget automatically."""

import customtkinter as ctk

BG = ("#F3F4F6", "#12141B")
PANEL = ("#FFFFFF", "#1B1F2A")
BUTTON = ("#E5E7EB", "#292F3D")
BUTTON_HOVER = ("#D1D5DB", "#363D50")
FUNCTION = ("#EDE9FE", "#2A2540")
FUNCTION_HOVER = ("#DDD6FE", "#383058")
ENTRY_BG = ("#F9FAFB", "#12141B")
BORDER = ("#D1D5DB", "#2B3140")
ACCENT = "#8B5CF6"
ACCENT_HOVER = "#7C3AED"
TEXT = ("#111827", "#FFFFFF")
TEXT_MUTED = ("#6B7280", "#9CA3AF")
SUCCESS = "#22C55E"
ERROR = "#EF4444"
DANGER_HOVER = "#DC2626"

FONT_FAMILY = "Segoe UI"


def font(size: int, weight: str = "normal") -> ctk.CTkFont:
    """Create a font. Must be called after the root window exists."""
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)
