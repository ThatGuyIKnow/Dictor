from __future__ import annotations

import asyncio
import time
from typing import cast

import flet as ft

from src.dictionary import DictionaryStore
from src.definition import DefinitionEntry, DefinitionService
from src.search_engine import SearchEngine
from src.search_session import SearchSession
from src.ui.definition_text import format_definition_for_clipboard
from src.ui.prefs import (
    THEME_MODE_KEY,
    WINDOW_HEIGHT_KEY,
    WINDOW_LEFT_KEY,
    WINDOW_TOP_KEY,
    WINDOW_WIDTH_KEY,
    theme_mode_from_pref,
    theme_mode_to_pref,
    window_state_from_prefs,
    window_state_to_prefs,
)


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
    )

    suggestions_view = ft.ListView(
        spacing=0,
        padding=0,
        auto_scroll=False,
        expand=False,
        height=240,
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

    def _set_status(text: str) -> None:
        status.value = text

    def _keep_caret_at_end() -> None:
        # Arrow keys move the caret inside TextField; keep it pinned so arrows can
        # act as suggestion navigation without cursor jumps.
        val = cast(str, search.value) if search.value is not None else ""
        n = len(val)
        search.selection = ft.TextSelection(base_offset=n, extent_offset=n)

    def _render_suggestions() -> None:
        suggestions_view.controls.clear()

        if session is None or session.results is None:
            return

        for idx, sug in enumerate(session.results.suggestions[:10]):
            selected = session.selected_index == idx

            def _on_suggestion_click(_: ft.ControlEvent, *, _idx: int = idx) -> None:
                if session is None or session.results is None:
                    return
                session.selected_index = _idx

                async def _select_load_refocus() -> None:
                    # Let the ink ripple finish before we replace controls.
                    await asyncio.sleep(0.06)
                    session.on_key("Enter", now_ms=now_ms())
                    _render_all()
                    page.update()

                    await search.focus()
                    _keep_caret_at_end()
                    page.update()

                page.run_task(_select_load_refocus)

            suggestions_view.controls.append(
                ft.Container(
                    padding=ft.padding.symmetric(horizontal=10, vertical=6),
                    bgcolor=(
                        ft.Colors.with_opacity(0.16, ft.Colors.BLUE)
                        if selected
                        else None
                    ),
                    ink=True,
                    on_click=_on_suggestion_click,
                    content=ft.Row(
                        controls=[
                            ft.Text(
                                sug.lemma,
                                expand=True,
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                            ft.Text(
                                f"{sug.score:.0f}",
                                size=11,
                                color=ft.Colors.GREY_500,
                            ),
                        ],
                    ),
                )
            )

    def _definition_to_controls(entry: DefinitionEntry) -> list[ft.Control]:
        controls: list[ft.Control] = [
            ft.Text(entry.lemma, size=18, weight=ft.FontWeight.BOLD),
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

    async def _copy_definition_to_clipboard(text: str) -> None:
        await page.clipboard.set(text)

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

        # Window geometry (UX-02)
        prefs = {
            WINDOW_LEFT_KEY: await page.shared_preferences.get(WINDOW_LEFT_KEY),
            WINDOW_TOP_KEY: await page.shared_preferences.get(WINDOW_TOP_KEY),
            WINDOW_WIDTH_KEY: await page.shared_preferences.get(WINDOW_WIDTH_KEY),
            WINDOW_HEIGHT_KEY: await page.shared_preferences.get(WINDOW_HEIGHT_KEY),
        }
        state = window_state_from_prefs(prefs)
        if state.left is not None:
            page.window.left = state.left
        if state.top is not None:
            page.window.top = state.top
        if state.width is not None:
            page.window.width = state.width
        if state.height is not None:
            page.window.height = state.height

        page.update()

    page.run_task(_apply_prefs_on_startup)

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
            session = SearchSession(engine=engine, definitions=definitions)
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
    root = ft.Column(
        controls=[
            ft.Row(controls=[search, theme_toggle]),
            ft.Container(
                content=suggestions_view,
                border=ft.border.all(1, ft.Colors.with_opacity(0.15, ft.Colors.GREY)),
                border_radius=8,
            ),
            ft.Container(
                content=definition_view,
                border=ft.border.all(1, ft.Colors.with_opacity(0.10, ft.Colors.GREY)),
                border_radius=8,
                expand=True,
            ),
            status,
        ],
        expand=True,
        spacing=10,
    )

    page.add(root)

    # Background initialization.
    page.run_task(load_dictionary)
    page.run_task(poll_loop)
