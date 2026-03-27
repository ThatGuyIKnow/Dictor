from __future__ import annotations

import flet as ft


def test_theme_mode_roundtrips_dark() -> None:
    from src.ui.prefs import theme_mode_from_pref, theme_mode_to_pref

    assert theme_mode_to_pref(ft.ThemeMode.DARK) == "DARK"
    assert theme_mode_from_pref("DARK", default=ft.ThemeMode.LIGHT) == ft.ThemeMode.DARK


def test_theme_mode_from_pref_invalid_falls_back_to_default() -> None:
    from src.ui.prefs import theme_mode_from_pref

    assert (
        theme_mode_from_pref("NOT_A_MODE", default=ft.ThemeMode.DARK)
        == ft.ThemeMode.DARK
    )
    assert theme_mode_from_pref(123, default=ft.ThemeMode.DARK) == ft.ThemeMode.DARK


def test_window_state_roundtrips_and_filters_none_values() -> None:
    from src.ui.prefs import WindowState, window_state_from_prefs, window_state_to_prefs

    state = WindowState(left=10, top=None, width=800, height=600)

    prefs = window_state_to_prefs(state)

    assert prefs == {
        "dictor.window.left": "10",
        "dictor.window.width": "800",
        "dictor.window.height": "600",
    }
    assert window_state_from_prefs(prefs) == state


def test_window_state_from_prefs_accepts_only_ints() -> None:
    from src.ui.prefs import window_state_from_prefs

    state = window_state_from_prefs(
        {
            "dictor.window.left": "10",
            "dictor.window.top": 5.5,
            "dictor.window.width": 800,
            "dictor.window.height": None,
        }
    )

    assert state.left == 10
    assert state.top is None
    assert state.width == 800
    assert state.height is None


def test_sanitize_window_state_drops_out_of_range_geometry() -> None:
    from src.ui.prefs import WindowState, sanitize_window_state

    state = WindowState(left=999999, top=-999999, width=10, height=999999)
    assert sanitize_window_state(state) == WindowState(
        left=None, top=None, width=None, height=None
    )
