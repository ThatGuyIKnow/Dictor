from __future__ import annotations

import asyncio
from dataclasses import dataclass
import os
import time
from typing import cast

import flet as ft

from src.dictionary import DictionaryStore
from src.definition import DefinitionEntry, DefinitionService
from src.search_engine import SearchEngine
from src.search_session import SearchSession, SearchSessionConfig
from src.ui.definition_text import format_definition_for_clipboard
from src.ui.prefs import (
    THEME_MODE_KEY,
    WINDOW_HEIGHT_KEY,
    WINDOW_LEFT_KEY,
    WINDOW_TOP_KEY,
    WINDOW_WIDTH_KEY,
    theme_mode_from_pref,
    theme_mode_to_pref,
    sanitize_window_state,
    window_state_from_prefs,
    window_state_to_prefs,
)


@dataclass
class _SuggestionRow:
    container: ft.Container
    lemma: ft.Text
    score: ft.Text


def main(page: ft.Page) -> None:
    page.title = "Dictor"

    # Compact window defaults.
    page.window.width = 520
    page.window.height = 700
    page.window.visible = True

    def now_ms() -> int:
        return int(time.monotonic() * 1000)

    store = DictionaryStore()
    definitions = DefinitionService(store)
    session: SearchSession | None = None

    # UI controls (constructed once and updated in-place).
    status = ft.Text("Loading dictionary…")
    search = ft.TextField(
        hint_text="Type a word…",
        autofocus=True,
        expand=True,
    )

    def _set_status(text: str) -> None:
        status.value = text

    async def _copy_definition_to_clipboard(text: str) -> None:
        await page.clipboard.set(text)

    def _keep_caret_at_end() -> None:
        # Arrow keys move the caret inside TextField; keep it pinned so arrows can
        # act as suggestion navigation without cursor jumps.
        val = cast(str, search.value) if search.value is not None else ""
        n = len(val)
        search.selection = ft.TextSelection(base_offset=n, extent_offset=n)

    def _on_suggestion_click(e: ft.ControlEvent) -> None:
        nonlocal session
        if session is None or session.results is None:
            return
        idx = e.control.data
        if not isinstance(idx, int):
            return

        session.selected_index = idx

        async def _select_load_refocus() -> None:
            # Let the ink ripple finish before we replace controls.
            await asyncio.sleep(0.06)
            session.on_key("Enter", now_ms=now_ms())
            _render_all()
            page.update()

        page.run_task(_select_load_refocus)

    suggestion_rows: list[_SuggestionRow] = []
    for i in range(10):
        lemma = ft.Text(
            "",
            expand=True,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        score = ft.Text(
            "",
            size=11,
            color=ft.Colors.GREY_500,
        )
        row = ft.Container(
            padding=ft.padding.symmetric(horizontal=10, vertical=6),
            ink=True,
            data=i,
            visible=False,
            on_click=_on_suggestion_click,
            content=ft.Row(controls=[lemma, score]),
        )
        suggestion_rows.append(_SuggestionRow(container=row, lemma=lemma, score=score))

    suggestions_view = ft.Column(
        spacing=0,
        controls=[r.container for r in suggestion_rows],
        expand=True,
    )

    definition_view = ft.ListView(
        spacing=6,
        padding=12,
        auto_scroll=False,
        expand=True,
    )

    theme_toggle = ft.IconButton(
        icon=ft.Icons.DARK_MODE,
        tooltip="Toggle theme",
    )

    LEFT_BG_DARK = ft.Colors.with_opacity(0.92, ft.Colors.BLACK)
    LEFT_BG_LIGHT = ft.Colors.with_opacity(0.04, ft.Colors.BLACK)

    def _render_suggestions() -> None:
        # Pre-created stable 10-row suggestions list (update in-place).
        if session is None or session.results is None:
            for r in suggestion_rows:
                r.container.visible = False
            return

        suggestions = session.results.suggestions[:10]
        for idx in range(10):
            r = suggestion_rows[idx]
            if idx >= len(suggestions):
                r.container.visible = False
                continue

            sug = suggestions[idx]
            r.lemma.value = sug.lemma
            r.score.value = f"{sug.score:.0f}"
            r.container.visible = True
            r.container.bgcolor = (
                ft.Colors.with_opacity(0.18, ft.Colors.BLUE)
                if session.selected_index == idx
                else None
            )

    def _definition_to_controls(entry: DefinitionEntry) -> list[ft.Control]:
        controls: list[ft.Control] = [
            ft.Text(
                entry.lemma,
                size=18,
                weight=ft.FontWeight.BOLD,
                selectable=True,
            ),
        ]

        for idx, sense in enumerate(entry.senses, start=1):
            definition = (sense.definition or "").strip()
            line = f"{idx}. [{sense.pos}] {definition}".rstrip()
            controls.append(ft.Text(line, selectable=True))

            for ex in sense.examples:
                controls.append(
                    ft.Text(f"• {ex}".rstrip(), italic=True, selectable=True)
                )

        if entry.synonyms:
            controls.append(ft.Divider(height=12))
            controls.append(
                ft.Text(
                    f"Synonyms: {', '.join(entry.synonyms)}",
                    selectable=True,
                    color=ft.Colors.GREY_600,
                )
            )
        if entry.antonyms:
            controls.append(
                ft.Text(
                    f"Antonyms: {', '.join(entry.antonyms)}",
                    selectable=True,
                    color=ft.Colors.GREY_600,
                )
            )

        return controls

    def _render_definition() -> None:
        definition_view.controls.clear()

        if session is None or session.definition is None:
            return

        definition_view.controls.extend(_definition_to_controls(session.definition))

    def _render_all() -> None:
        _render_suggestions()
        _render_definition()

    def on_change(e: ft.ControlEvent) -> None:
        nonlocal session
        if session is None:
            # Allow typing while the dictionary is still loading.
            _set_status("Loading dictionary…")
            status.update()
            return

        text = cast(str, e.control.value) if e.control.value is not None else ""
        session.on_text_changed(text, now_ms=now_ms())

        if len(text.strip()) < 2:
            _render_all()
        _set_status("Ready")
        page.update()

    search.on_change = on_change

    def on_keyboard(e: ft.KeyboardEvent) -> None:
        nonlocal session
        if session is None:
            return

        # UX-03: Copy shortcut.
        if e.ctrl is True and e.shift is True and e.key == "C":
            if session.definition is None:
                return
            text = format_definition_for_clipboard(session.definition)

            async def _do_copy() -> None:
                await _copy_definition_to_clipboard(text)

            page.run_task(_do_copy)
            _set_status("Copied definition")
            status.update()
            return

        key = e.key
        # Flet key labels vary by platform/runtime.
        key = {
            "Arrow Down": "ArrowDown",
            "Arrow Up": "ArrowUp",
            "Esc": "Escape",
        }.get(key, key)

        if key not in {
            "ArrowUp",
            "ArrowDown",
            "Up",
            "Down",
            "Enter",
            "Escape",
        }:
            return

        session.on_key(key, now_ms=now_ms())

        if key == "Escape":
            search.value = ""
            search.selection = ft.TextSelection(base_offset=0, extent_offset=0)
        elif key in {"ArrowUp", "ArrowDown", "Up", "Down"}:
            _keep_caret_at_end()

        _render_all()
        page.update()

    page.on_keyboard_event = on_keyboard

    async def _apply_prefs_on_startup() -> None:
        # Theme (UX-01)
        stored_theme = await page.shared_preferences.get(THEME_MODE_KEY)
        page.theme_mode = theme_mode_from_pref(stored_theme, default=ft.ThemeMode.DARK)
        theme_toggle.icon = (
            ft.Icons.DARK_MODE
            if page.theme_mode == ft.ThemeMode.DARK
            else ft.Icons.LIGHT_MODE
        )
        _apply_left_panel_theme()

        # Window geometry (UX-02)
        if os.environ.get("DICTOR_RESET_WINDOW", "") == "1":
            # Escape hatch: clear persisted geometry if the window ends up off-screen.
            for k in (
                WINDOW_LEFT_KEY,
                WINDOW_TOP_KEY,
                WINDOW_WIDTH_KEY,
                WINDOW_HEIGHT_KEY,
            ):
                await page.shared_preferences.remove(k)
            await page.window.center()
            page.update()
            return

        prefs = {
            WINDOW_LEFT_KEY: await page.shared_preferences.get(WINDOW_LEFT_KEY),
            WINDOW_TOP_KEY: await page.shared_preferences.get(WINDOW_TOP_KEY),
            WINDOW_WIDTH_KEY: await page.shared_preferences.get(WINDOW_WIDTH_KEY),
            WINDOW_HEIGHT_KEY: await page.shared_preferences.get(WINDOW_HEIGHT_KEY),
        }
        state = window_state_from_prefs(prefs)
        state = sanitize_window_state(state)
        if state.left is not None:
            page.window.left = state.left
        if state.top is not None:
            page.window.top = state.top
        if state.width is not None:
            page.window.width = state.width
        if state.height is not None:
            page.window.height = state.height

        page.update()

    async def _persist_theme() -> None:
        mode = page.theme_mode or ft.ThemeMode.DARK
        await page.shared_preferences.set(THEME_MODE_KEY, theme_mode_to_pref(mode))

    def on_theme_toggle(_: ft.ControlEvent) -> None:
        page.theme_mode = (
            ft.ThemeMode.LIGHT
            if page.theme_mode == ft.ThemeMode.DARK
            else ft.ThemeMode.DARK
        )
        theme_toggle.icon = (
            ft.Icons.DARK_MODE
            if page.theme_mode == ft.ThemeMode.DARK
            else ft.Icons.LIGHT_MODE
        )
        page.run_task(_persist_theme)
        _apply_left_panel_theme()
        page.update()

    theme_toggle.on_click = on_theme_toggle

    def _number_to_int(value: object) -> int | None:
        if type(value) is int:  # bool is a subclass of int; reject it.
            return value
        if type(value) is float:
            return int(value)
        return None

    async def _persist_window_state() -> None:
        from src.ui.prefs import WindowState

        state = WindowState(
            left=_number_to_int(page.window.left),
            top=_number_to_int(page.window.top),
            width=_number_to_int(page.window.width),
            height=_number_to_int(page.window.height),
        )
        state = sanitize_window_state(state)
        for k, v in window_state_to_prefs(state).items():
            await page.shared_preferences.set(k, v)

    def on_window_event(e: ft.WindowEvent) -> None:
        if e.type not in {
            ft.WindowEventType.MOVED,
            ft.WindowEventType.RESIZED,
            ft.WindowEventType.CLOSE,
        }:
            return
        page.run_task(_persist_window_state)

    page.window.on_event = on_window_event

    async def load_dictionary() -> None:
        nonlocal session
        try:
            wordlist = await asyncio.to_thread(store.load_wordlist)
            engine = SearchEngine(wordlist)
            session = SearchSession(
                engine=engine,
                definitions=definitions,
                config=SearchSessionConfig(auto_preview_top=True),
            )
            _set_status("Ready")

            # Trigger a first render based on current query.
            session.on_text_changed(search.value or "", now_ms=now_ms())
            _render_all()
        except Exception as exc:  # noqa: BLE001
            _set_status(f"Failed to load dictionary: {exc!r}")
        page.update()

    async def poll_loop() -> None:
        while True:
            await asyncio.sleep(0.025)
            if session is None:
                continue
            if session.poll(now_ms=now_ms()):
                _render_all()
                page.update()

    # Layout
    left_header = ft.Container(
        padding=ft.padding.symmetric(horizontal=8, vertical=8),
        content=ft.Row(controls=[search, theme_toggle], spacing=6),
    )

    left_content = ft.Column(
        controls=[
            left_header,
            ft.Container(
                content=suggestions_view,
                expand=True,
                padding=ft.padding.only(left=0, right=0, top=0, bottom=0),
            ),
        ],
        spacing=0,
        expand=True,
    )

    left_panel = ft.Container(
        content=left_content,
        bgcolor=LEFT_BG_DARK,
        border=ft.border.all(1, ft.Colors.with_opacity(0.15, ft.Colors.GREY)),
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        expand=1,
    )

    right_panel = ft.Container(
        content=definition_view,
        border=ft.border.all(1, ft.Colors.with_opacity(0.10, ft.Colors.GREY)),
        expand=2,
    )

    body = ft.Container(
        content=ft.Column(
            controls=[
                ft.Row(
                    controls=[left_panel, right_panel],
                    expand=True,
                    spacing=10,
                ),
                status,
            ],
            expand=True,
            spacing=10,
        ),
        border_radius=ft.border_radius.only(
            top_left=10,
            top_right=10,
            bottom_left=10,
            bottom_right=10,
        ),
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        expand=True,
    )

    def _apply_left_panel_theme() -> None:
        # Ensure left panel is readable in both dark/light theme modes.
        is_light = page.theme_mode == ft.ThemeMode.LIGHT
        left_panel.bgcolor = LEFT_BG_LIGHT if is_light else LEFT_BG_DARK
        lemma_color = ft.Colors.BLACK if is_light else ft.Colors.WHITE
        score_color = ft.Colors.GREY_700 if is_light else ft.Colors.GREY_400
        for r in suggestion_rows:
            r.lemma.color = lemma_color
            r.score.color = score_color

    root = ft.Column(controls=[body], expand=True, spacing=10)

    page.add(root)

    # Apply preferences after the controls exist.
    page.run_task(_apply_prefs_on_startup)

    # Background initialization.
    page.run_task(load_dictionary)
    page.run_task(poll_loop)
