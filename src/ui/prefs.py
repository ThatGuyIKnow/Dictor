from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Mapping

import flet as ft

THEME_MODE_KEY = "dictor.theme_mode"

WINDOW_LEFT_KEY = "dictor.window.left"
WINDOW_TOP_KEY = "dictor.window.top"
WINDOW_WIDTH_KEY = "dictor.window.width"
WINDOW_HEIGHT_KEY = "dictor.window.height"


@dataclass(frozen=True)
class WindowState:
    left: int | None
    top: int | None
    width: int | None
    height: int | None


def sanitize_window_state(state: WindowState) -> WindowState:
    """Drop obviously-invalid persisted geometry values.

    This prevents a saved window position from moving the window fully off-screen
    (e.g., after a monitor topology change).
    """

    def _in_range(v: int | None, *, lo: int, hi: int) -> int | None:
        if v is None:
            return None
        if lo <= v <= hi:
            return v
        return None

    return WindowState(
        left=_in_range(state.left, lo=-5000, hi=20000),
        top=_in_range(state.top, lo=-5000, hi=20000),
        width=_in_range(state.width, lo=240, hi=4000),
        height=_in_range(state.height, lo=240, hi=4000),
    )


def theme_mode_to_pref(mode: ft.ThemeMode) -> str:
    return mode.name


def theme_mode_from_pref(value: object, *, default: ft.ThemeMode) -> ft.ThemeMode:
    if isinstance(value, str) and value in ft.ThemeMode.__members__:
        return ft.ThemeMode[value]
    return default


def window_state_to_prefs(state: WindowState) -> dict[str, str]:
    # Flet SharedPreferences stores values as strings.
    prefs: dict[str, str] = {}

    if state.left is not None:
        prefs[WINDOW_LEFT_KEY] = str(state.left)
    if state.top is not None:
        prefs[WINDOW_TOP_KEY] = str(state.top)
    if state.width is not None:
        prefs[WINDOW_WIDTH_KEY] = str(state.width)
    if state.height is not None:
        prefs[WINDOW_HEIGHT_KEY] = str(state.height)

    return prefs


def _pref_int(value: object) -> int | None:
    if type(value) is int:  # bool is a subclass of int; reject it.
        return value
    if type(value) is float:
        if value.is_integer():
            return int(value)
        return None
    if isinstance(value, str):
        s = value.strip()
        if s and (s.isdigit() or (s.startswith("-") and s[1:].isdigit())):
            try:
                return int(s)
            except ValueError:
                return None
    return None


def window_state_from_prefs(prefs: Mapping[str, object]) -> WindowState:
    return WindowState(
        left=_pref_int(prefs.get(WINDOW_LEFT_KEY)),
        top=_pref_int(prefs.get(WINDOW_TOP_KEY)),
        width=_pref_int(prefs.get(WINDOW_WIDTH_KEY)),
        height=_pref_int(prefs.get(WINDOW_HEIGHT_KEY)),
    )
