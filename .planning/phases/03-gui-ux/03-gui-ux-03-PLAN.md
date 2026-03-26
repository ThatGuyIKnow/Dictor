---
phase: 03-gui-ux
plan: 03
type: execute
wave: 2
depends_on:
  - 03-gui-ux-01
  - 03-gui-ux-02
files_modified:
  - src/ui/app.py
  - main.py
autonomous: false
requirements:
  - UX-01
  - UX-02
  - UX-03
must_haves:
  truths:
    - "User can type immediately on launch (cursor is in the search field; no click required)"
    - "Suggestions update live as the user types and are navigable with Up/Down + Enter"
    - "App can toggle dark/light mode and persist the chosen theme across restarts"
    - "App restores the window position on launch based on last saved position"
    - "User can copy the current definition to clipboard with a keyboard shortcut"
  artifacts:
    - path: "src/ui/app.py"
      provides: "Flet UI wiring over SearchSession + DefinitionService"
      contains: "page.on_keyboard_event"
    - path: "main.py"
      provides: "Flet app entry point"
      contains: "ft.app"
  key_links:
    - from: "src/ui/app.py"
      to: "src/search_session.py"
      via: "SearchSession used for debounce + key navigation"
      pattern: "SearchSession"
    - from: "src/ui/app.py"
      to: "page.shared_preferences"
      via: "persist theme + window state"
      pattern: "shared_preferences"
    - from: "src/ui/app.py"
      to: "page.clipboard"
      via: "copy shortcut"
      pattern: "clipboard"
---

<objective>
Wire the GUI-free search/definition logic into a compact Flet window and implement the Phase 3 UX requirements.

Purpose: Deliver the full user experience (live search + keyboard control) and satisfy UX-01..03 via theme persistence, window position persistence, and copy-to-clipboard shortcut.
Output: Updated Flet app with a real interface.
</objective>

<execution_context>
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/workflows/execute-plan.md
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/PROJECT.md
@.planning/ROADMAP.md
@.planning/REQUIREMENTS.md
@.planning/STATE.md

Existing UI entry point:
@main.py
@src/ui/app.py

GUI-free logic the UI must call (do not re-implement these):
@src/dictionary.py
@src/search_engine.py
@src/definition.py
@src/search_session.py

Helpers created in this phase (must be used, not duplicated):
@src/ui/definition_text.py
@src/ui/prefs.py
</context>

<interfaces>

From src/search_session.py:
```python
class SearchSession:
    def on_text_changed(self, text: str, *, now_ms: int) -> None: ...
    def poll(self, *, now_ms: int) -> bool: ...
    def on_key(self, key: str, *, now_ms: int) -> None: ...

    # Public state:
    query: str
    results: SearchResults | None
    selected_index: int | None
    selected_lemma: str | None
    definition: DefinitionEntry | None
```

From src/search_engine.py:
```python
@dataclass(frozen=True)
class SearchResults:
    query: str
    canonical: str | None
    suggestions: list[Suggestion]
```

From src/ui/prefs.py (created in Plan 02):
```python
THEME_MODE_KEY = "dictor.theme_mode"
WINDOW_LEFT_KEY = "dictor.window.left"
WINDOW_TOP_KEY = "dictor.window.top"
WINDOW_WIDTH_KEY = "dictor.window.width"
WINDOW_HEIGHT_KEY = "dictor.window.height"
```

</interfaces>

<tasks>

<task type="auto">
  <name>Task 1: Update Flet UI to render live search + keyboard control + copy shortcut</name>
  <files>src/ui/app.py, main.py</files>
  <read_first>
    - src/ui/app.py
    - src/search_session.py
    - src/search_engine.py
    - src/definition.py
    - src/dictionary.py
    - src/ui/definition_text.py
    - src/ui/prefs.py
  </read_first>
  <action>
    Update `src/ui/app.py` from the current minimal smoke UI into the actual Dictor interface.

    A) App boot + layout

    - Keep the entry point the same (`main(page: ft.Page) -> None`) and keep `main.py` using `ft.app(target=ui_main)`.
    - Set compact window defaults:
      - `page.window.width = 520`
      - `page.window.height = 700`
      - `page.window.visible = True`
    - Build a compact layout:
      - Top row: search TextField + theme toggle control.
      - Middle: suggestions list (ListView) showing up to 10 suggestion rows.
      - Bottom: definition area (scrollable Column/ListView) with readable text.
      - Include a small status Text (e.g., "Loading dictionary…" / "Ready")

    - Search field requirements:
      - `autofocus=True`
      - no submit button (live updates)
      - `on_change` wired (see below)

    B) Initialize services (async-only, no threading.Thread)

    - Create `store = DictionaryStore()`.
    - Create `definitions = DefinitionService(store)`.
    - Start an async task via `page.run_task()` that:
      1) Loads the wordlist in the background using `await asyncio.to_thread(store.load_wordlist)`.
      2) Constructs `engine = SearchEngine(wordlist)`.
      3) Constructs `session = SearchSession(engine=engine, definitions=definitions)`.
      4) Updates status to "Ready" and triggers a first render based on whatever is currently in the search field.

    C) Live search + polling loop

    - In `on_change`, when session exists:
      - call `session.on_text_changed(search.value or "", now_ms=<int ms>)`.
      - do not directly call suggest() here; debounce is handled by SearchSession.

    - Start a second `page.run_task()` polling loop that runs forever:
      - every 25ms:
        - if session exists and `session.poll(now_ms=...)` returns True, re-render suggestions list.

    D) Keyboard control

    - Set `page.on_keyboard_event = on_keyboard` where `on_keyboard(e: ft.KeyboardEvent)`:
      - If the session exists and `e.key` is one of ArrowUp/ArrowDown/Enter/Escape:
        - call `session.on_key(e.key, now_ms=...)`.
        - after handling:
          - re-render suggestion selection highlight
          - if Enter selected a lemma and session.definition is now populated, re-render the definition area.
      - Copy shortcut (UX-03): If `e.ctrl is True` and `e.shift is True` and `e.key == "C"`:
        - If `session.definition` is not None:
          - compute `text = format_definition_for_clipboard(session.definition)`
          - copy via `page.run_task(async_copy(text))` where `async_copy` does `await page.clipboard.set(text)`
          - update status to something like "Copied definition" (optional)

    E) Theme persistence (UX-01)

    - Default to dark mode if no preference exists.
    - On startup, in an async `page.run_task()`:
      - `stored = await page.shared_preferences.get(THEME_MODE_KEY)`
      - apply `page.theme_mode = theme_mode_from_pref(stored, default=ft.ThemeMode.DARK)`
      - call `page.update()`
    - Add a toggle control:
      - When toggled, set `page.theme_mode` to LIGHT or DARK.
      - Persist with `await page.shared_preferences.set(THEME_MODE_KEY, theme_mode_to_pref(page.theme_mode))`.

    F) Window position persistence (UX-02)

    - On startup, after reading preferences:
      - read the 4 window keys with `await page.shared_preferences.get(...)`
      - create a dict and parse via `window_state_from_prefs(...)`
      - if left/top are present (non-None): apply `page.window.left = left` and `page.window.top = top`
      - (optional) if width/height present: apply them too

    - Register `page.window.on_event = on_window_event`:
      - On event types MOVED, RESIZED, and CLOSE:
        - capture current window left/top/width/height
        - persist non-None values using `page.run_task(...)` and `page.shared_preferences.set(...)` for each key.

    Constraints:
    - Do not import or use WordNet (`wn`) at runtime in the UI.
    - Keep all heavy work off the UI thread using `page.run_task()` + `asyncio.to_thread()` (no `threading.Thread`).
    - No animations.
  </action>
  <acceptance_criteria>
    - src/ui/app.py contains a `ft.TextField(..., autofocus=True, ...)` bound to an on_change handler
    - src/ui/app.py constructs `SearchEngine(...)` and `SearchSession(...)` after loading the wordlist via `asyncio.to_thread(store.load_wordlist)`
    - src/ui/app.py assigns `page.on_keyboard_event = ...` and handles ArrowUp/ArrowDown/Enter/Escape
    - src/ui/app.py handles Ctrl+Shift+C to copy via `await page.clipboard.set(...)` inside a page.run_task coroutine
    - src/ui/app.py reads/writes theme preference via `page.shared_preferences.get(THEME_MODE_KEY)` and `.set(THEME_MODE_KEY, ...)`
    - src/ui/app.py registers `page.window.on_event = ...` and persists window left/top on MOVED or CLOSE
  </acceptance_criteria>
  <verify>
    <automated>uv run pytest -q && uv run python -m compileall main.py src/ui/app.py</automated>
  </verify>
  <done>
    - UX-01: theme defaults to dark (or toggle) and persists via shared preferences
    - UX-02: window position restores based on saved preferences
    - UX-03: copy shortcut copies current definition text to clipboard
  </done>
</task>

<task type="checkpoint:human-verify" gate="blocking">
  <name>Task 2: Human verify GUI behaviors (theme, window position, copy shortcut)</name>
  <files>src/ui/app.py</files>
  <read_first>
    - .planning/ROADMAP.md
    - .planning/REQUIREMENTS.md
    - src/ui/app.py
  </read_first>
  <action>
    Run the app and confirm Phase 3 UX behaviors end-to-end. If any step fails, capture:
    - what you typed/pressed
    - what happened vs expected
    - any console traceback
  </action>
  <what-built>Phase 3 UI wiring with theme persistence, window position persistence, and clipboard shortcut</what-built>
  <how-to-verify>
    1) Run: `uv run flet run main.py`
    2) Confirm the cursor is immediately in the search field and you can type without clicking.
    3) Type: `definaton` and confirm suggestions appear without pressing Enter.
    4) Use ArrowDown/ArrowUp to change the highlighted suggestion; press Enter to load a definition.
    5) Press Ctrl+Shift+C and confirm the definition is copied (paste into a text editor to verify it contains the lemma and numbered senses).
    6) Toggle theme (dark/light). Close the app. Re-open and confirm the theme persisted.
    7) Move the window somewhere noticeable. Close the app. Re-open and confirm the window position restored.
  </how-to-verify>
  <acceptance_criteria>
    - The app launches with focus in the search field (no click required)
    - Live suggestions update while typing (no submit)
    - Keyboard navigation works (Up/Down/Enter/Escape)
    - Ctrl+Shift+C copies the current definition as plain text
    - Theme choice persists across restarts
    - Window position persists across restarts
  </acceptance_criteria>
  <verify>
    <automated>uv run pytest -q</automated>
  </verify>
  <done>
    - You have either (a) typed "approved" or (b) described specific issues to fix.
  </done>
  <resume-signal>Type "approved" or describe issues</resume-signal>
</task>

</tasks>

<verification>
- `uv run pytest -q` passes
- `uv run python -m compileall main.py src/ui/app.py` exits 0
</verification>

<success_criteria>
- Phase 3 success criteria from ROADMAP are satisfied in the running GUI.
</success_criteria>

<output>
After completion, create `.planning/phases/03-gui-ux/03-gui-ux-03-SUMMARY.md`
</output>
