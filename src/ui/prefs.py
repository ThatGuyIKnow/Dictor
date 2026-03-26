from __future__ import annotations

from dataclasses import dataclass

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


def theme_mode_to_pref(mode: ft.ThemeMode) -> str:
    return mode.name


def theme_mode_from_pref(value: object, *, default: ft.ThemeMode) -> ft.ThemeMode:
    if isinstance(value, str) and value in ft.ThemeMode.__members__:
        return ft.ThemeMode[value]
    return default


def window_state_to_prefs(state: WindowState) -> dict[str, int]:
    prefs: dict[str, int] = {}

    if state.left is not None:
        prefs[WINDOW_LEFT_KEY] = state.left
    if state.top is not None:
        prefs[WINDOW_TOP_KEY] = state.top
    if state.width is not None:
        prefs[WINDOW_WIDTH_KEY] = state.width
    if state.height is not None:
        prefs[WINDOW_HEIGHT_KEY] = state.height

    return prefs


def _pref_int(value: object) -> int | None:
    if type(value) is int:  # bool is a subclass of int; reject it.
        return value
    return None


def window_state_from_prefs(prefs: dict[str, object]) -> WindowState:
    return WindowState(
        left=_pref_int(prefs.get(WINDOW_LEFT_KEY)),
        top=_pref_int(prefs.get(WINDOW_TOP_KEY)),
        width=_pref_int(prefs.get(WINDOW_WIDTH_KEY)),
        height=_pref_int(prefs.get(WINDOW_HEIGHT_KEY)),
    )
