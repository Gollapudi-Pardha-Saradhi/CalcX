"""Calculator memory (MC / MR / M+ / M-).

The class is persistence-agnostic: pass ``on_change`` and the app can store
the value wherever it likes (we use the MySQL user_settings table).
"""

from __future__ import annotations

from typing import Callable, Optional


class Memory:
    def __init__(self, value: float = 0.0,
                 on_change: Optional[Callable[[float], None]] = None) -> None:
        self._value = float(value)
        self.on_change = on_change

    @property
    def value(self) -> float:
        return self._value

    @property
    def has_value(self) -> bool:
        return self._value != 0

    def _set(self, value: float) -> None:
        self._value = float(value)
        if self.on_change is not None:
            self.on_change(self._value)

    def clear(self) -> None:          # MC
        self._set(0.0)

    def recall(self) -> float:        # MR
        return self._value

    def add(self, amount: float) -> None:       # M+
        self._set(self._value + float(amount))

    def subtract(self, amount: float) -> None:  # M-
        self._set(self._value - float(amount))
