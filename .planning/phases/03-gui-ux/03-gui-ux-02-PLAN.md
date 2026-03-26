---
phase: 03-gui-ux
plan: 02
type: execute
wave: 1
depends_on: []
files_modified:
  - src/ui/prefs.py
  - tests/test_ui_prefs.py
autonomous: true
requirements:
  - UX-01
  - UX-02
must_haves:
  truths:
    - "Theme mode (dark/light/system) can be persisted and restored deterministically"
    - "Window geometry (position) can be serialized/deserialized for persistence across launches"
  artifacts:
    - path: "src/ui/prefs.py"
      provides: "Preference keys + pure helpers for theme + window state"
      contains: "class WindowState"
    - path: "tests/test_ui_prefs.py"
      provides: "Unit tests for prefs roundtrips"
      contains: "theme_mode_from_pref"
  key_links:
    - from: "src/ui/prefs.py"
      to: "flet.ThemeMode"
      via: "theme conversion helpers"
      pattern: "ThemeMode"
---

<objective>
Create a small, tested preferences module for theme + window state persistence.

Purpose: UX-01 (dark mode w/ persistence) and UX-02 (remember window position) need a single source of truth for preference keys and serialization rules.
Output: `src/ui/prefs.py` + pytest coverage.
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

Flet enums/types used by the GUI:
@/home/workbox/Projects/Dictor/.venv/lib/python3.13/site-packages/flet/controls/services/shared_preferences.py
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Task 1: Add src/ui/prefs.py with stable keys and pure serialization helpers</name>
  <files>src/ui/prefs.py, tests/test_ui_prefs.py</files>
  <read_first>
    - .planning/REQUIREMENTS.md
    - src/ui/app.py
  </read_first>
  <behavior>
    - Test 1: theme_mode_to_pref(ft.ThemeMode.DARK) returns "DARK" and theme_mode_from_pref("DARK") returns ft.ThemeMode.DARK.
    - Test 2: Unknown/invalid stored theme values fall back to a caller-provided default (default should be DARK for Dictor).
    - Test 3: WindowState roundtrips to/from a dict of primitive values with ints or None.
  </behavior>
  <action>
    1) Create `src/ui/prefs.py` with:

       Preference key constants (exact names + values):
       - `THEME_MODE_KEY = "dictor.theme_mode"`
       - `WINDOW_LEFT_KEY = "dictor.window.left"`
       - `WINDOW_TOP_KEY = "dictor.window.top"`
       - `WINDOW_WIDTH_KEY = "dictor.window.width"`
       - `WINDOW_HEIGHT_KEY = "dictor.window.height"`

       A small dataclass:
       - `@dataclass(frozen=True) class WindowState:`
         - `left: int | None`
         - `top: int | None`
         - `width: int | None`
         - `height: int | None`

       Theme helpers:
       - `def theme_mode_to_pref(mode: ft.ThemeMode) -> str:`
         - return exactly one of: "SYSTEM", "LIGHT", "DARK" (use `mode.name`)
       - `def theme_mode_from_pref(value: object, *, default: ft.ThemeMode) -> ft.ThemeMode:`
         - if value is a string matching one of the ThemeMode names, return that enum
         - otherwise return `default`

       Window helpers:
       - `def window_state_to_prefs(state: WindowState) -> dict[str, int]:`
         - return a dict containing only keys for non-None values
       - `def window_state_from_prefs(prefs: dict[str, object]) -> WindowState:`
         - parse the 4 window keys if present; accept only `int` values; otherwise None

    2) Create `tests/test_ui_prefs.py` to cover the behaviors above.

    Constraints:
    - This module must be GUI-free except for importing flet types (no Page construction, no running an app).
    - All helpers must be pure (no IO, no calls to SharedPreferences).
  </action>
  <acceptance_criteria>
    - src/ui/prefs.py contains all 5 constants with exact string values listed above
    - src/ui/prefs.py contains `@dataclass(frozen=True) class WindowState`
    - tests/test_ui_prefs.py includes at least 3 tests covering the behaviors above
  </acceptance_criteria>
  <verify>
    <automated>uv run pytest -q</automated>
  </verify>
  <done>
    - A single, tested source of truth exists for theme + window preference keys and serialization rules.
  </done>
</task>

</tasks>

<verification>
- `uv run pytest -q` passes
</verification>

<success_criteria>
- Theme/window preference helpers are test-covered and ready to be used by the Flet UI.
</success_criteria>

<output>
After completion, create `.planning/phases/03-gui-ux/03-gui-ux-02-SUMMARY.md`
</output>
