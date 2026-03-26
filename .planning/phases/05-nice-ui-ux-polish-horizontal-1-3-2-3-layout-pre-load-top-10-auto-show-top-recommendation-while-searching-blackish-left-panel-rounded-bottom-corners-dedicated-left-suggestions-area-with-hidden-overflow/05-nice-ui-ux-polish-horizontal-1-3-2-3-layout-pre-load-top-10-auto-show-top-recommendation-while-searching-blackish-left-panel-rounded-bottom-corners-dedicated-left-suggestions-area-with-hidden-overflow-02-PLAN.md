---
phase: 05-nice-ui-ux-polish-horizontal-1-3-2-3-layout-pre-load-top-10-auto-show-top-recommendation-while-searching-blackish-left-panel-rounded-bottom-corners-dedicated-left-suggestions-area-with-hidden-overflow
plan: 02
type: execute
wave: 2
depends_on:
  - 05-nice-ui-ux-polish-horizontal-1-3-2-3-layout-pre-load-top-10-auto-show-top-recommendation-while-searching-blackish-left-panel-rounded-bottom-corners-dedicated-left-suggestions-area-with-hidden-overflow-01
files_modified:
  - src/ui/app.py
  - tests/test_ui_app_keyboard_and_clickable.py
  - tests/test_ui_app_layout_polish.py
autonomous: false
requirements:
  - TBD
must_haves:
  truths:
    - "The UI uses a horizontal 1/3 (suggestions) + 2/3 (definition) layout"
    - "The left suggestions panel is blackish, has rounded bottom corners, and clips overflow"
    - "As the user types, the definition pane auto-previews the top recommendation after debounce"
    - "Suggestions area is dedicated (fixed) and shows up to 10 items without layout jitter"
  artifacts:
    - path: "src/ui/app.py"
      provides: "Polished UI layout and styling + SearchSession auto-preview enabled"
      contains: "auto_preview_top"
    - path: "tests/test_ui_app_layout_polish.py"
      provides: "Regression coverage for Phase 05 layout/styling contract"
      contains: "horizontal"
  key_links:
    - from: "src/ui/app.py"
      to: "src/search_session.py"
      via: "SearchSessionConfig(auto_preview_top=True)"
      pattern: "auto_preview_top=True"
    - from: "src/ui/app.py"
      to: "Flet layout"
      via: "Row expand=1/2 split"
      pattern: "ft\.Row\("
---

<objective>
Polish the Flet UI to match Phase 05’s layout and visual contract: horizontal 1/3–2/3 split, dedicated left suggestions panel with blackish background, rounded bottom corners, hidden overflow, and stable top-10 suggestion rendering.

Purpose: Make the UI feel tighter and more usable while preserving the existing keyboard-first flow.
Output: Updated `src/ui/app.py` layout + regression tests + manual verification gate.
</objective>

<execution_context>
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/workflows/execute-plan.md
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/ROADMAP.md
@.planning/STATE.md
@.planning/REQUIREMENTS.md

Existing UI implementation to modify:
@src/ui/app.py

Controller contract (auto-preview flag added in Plan 01):
@src/search_session.py

Existing UI regression tests (keep them passing):
@tests/test_ui_app_run_task_usage.py
@tests/test_ui_app_keyboard_and_clickable.py
</context>

<interfaces>

From src/search_session.py:
```python
@dataclass(frozen=True)
class SearchSessionConfig:
    min_chars: int = 2
    debounce_ms: int = 150
    limit: int = 10
    auto_preview_top: bool = False
```

</interfaces>

<tasks>

<task type="auto">
  <name>Task 1: Update Flet UI layout (horizontal 1/3–2/3) + left panel styling + stable top-10 suggestion rows</name>
  <files>src/ui/app.py</files>
  <read_first>
    - src/ui/app.py
    - src/search_session.py
    - tests/test_ui_app_run_task_usage.py
    - tests/test_ui_app_keyboard_and_clickable.py
  </read_first>
  <action>
    Update `src/ui/app.py` to implement the Phase 05 UI/UX polish contract.

    A) Enable SearchSession auto-preview (depends on Plan 01)
    - When constructing the session, pass a config that enables auto-preview:
      - `SearchSessionConfig(auto_preview_top=True)`
    - Keep the existing debounce/poll loop architecture.

    B) Horizontal split layout (1/3 suggestions, 2/3 definition)
    - Keep the overall root as a Column with:
      1) a top row containing the search field + theme toggle
      2) a main content Row containing:
         - left panel: suggestions
         - right panel: definition
      3) status text at the bottom
    - Implement the split using expand weights:
      - left panel container: `expand=1`
      - right panel container: `expand=2`

    C) Left suggestions panel styling
    - Make the left panel visually distinct:
      - `bgcolor` should be “blackish” (use an explicit value, e.g. `ft.Colors.with_opacity(0.92, ft.Colors.BLACK)`)
      - Apply rounded *bottom* corners (explicitly use bottom_left + bottom_right)
      - Ensure overflow is clipped (so long rows/ripple/inner content never bleeds outside):
        - set `clip_behavior=ft.ClipBehavior.HARD_EDGE` on the left panel container

    D) Dedicated left suggestions area + pre-loaded top 10 rows
    - Interpret “pre-load top 10” as: pre-create 10 row controls once and update their text/visibility in-place.
      This avoids clearing/rebuilding controls on every render and keeps the suggestions area stable.
    - Create 10 row containers up front, each with:
      - a left Text for lemma (ellipsis overflow)
      - a right Text for score (small, grey)
      - clickable behavior calling `_on_suggestion_click` (KEEP the literal `on_click=_on_suggestion_click` so existing tests remain valid)
    - In `_render_suggestions()`:
      - do NOT clear and append new controls each time
      - instead, update the pre-created 10 rows (values + selected highlight + visibility)
      - enforce `max 10` render regardless of session limit
    - Keep “hidden overflow” on the left panel container (clip_behavior) and keep per-row lemma text using `max_lines=1` and ellipsis overflow.

    E) Rounded bottom corners
    - Ensure the left suggestions panel has rounded bottom corners.
    - Also apply rounded bottom corners to the definition container for symmetry (same radius) unless it causes visible artifacts.

    Constraints:
    - Do not add animations.
    - Do not change SearchSession debounce semantics.
    - Keep existing keyboard allowlist logic so tests continue to pass.
    - Keep `page.run_task(...)` calls passing coroutine *functions* (no parentheses) — existing AST regression test must pass.
  </action>
  <acceptance_criteria>
    - src/ui/app.py constructs SearchSession with SearchSessionConfig(auto_preview_top=True)
    - src/ui/app.py main layout contains a `ft.Row(` used for the horizontal main content
    - src/ui/app.py uses expand weights 1 and 2 for the left/right panels (1/3–2/3)
    - src/ui/app.py left panel container sets `bgcolor=ft.Colors.with_opacity(0.92, ft.Colors.BLACK)` (or an equivalent explicit “blackish” value)
    - src/ui/app.py left panel container sets `clip_behavior=ft.ClipBehavior.HARD_EDGE`
    - src/ui/app.py uses `ft.border_radius.only(` with `bottom_left=` and `bottom_right=` on the left panel
    - src/ui/app.py contains a pre-created list of exactly 10 suggestion row controls (not recreated each render)
  </acceptance_criteria>
  <verify>
    <automated>uv run pytest -q && uv run python -m compileall src/ui/app.py</automated>
  </verify>
  <done>
    - UI layout and styling match Phase 05 contract
    - Existing UI AST/string regression tests still pass
  </done>
</task>

<task type="auto">
  <name>Task 2: Add layout/styling regression tests for Phase 05 UI polish</name>
  <files>tests/test_ui_app_layout_polish.py, tests/test_ui_app_keyboard_and_clickable.py</files>
  <read_first>
    - src/ui/app.py
    - tests/test_ui_app_keyboard_and_clickable.py
    - tests/test_ui_app_run_task_usage.py
  </read_first>
  <action>
    Add a new test file `tests/test_ui_app_layout_polish.py` that statically asserts (string-based) the Phase 05 layout contract in `src/ui/app.py`.

    The test should assert ALL of the following strings exist in the source:
    - "ft.Row(" (horizontal layout)
    - "expand=1" and "expand=2" (1/3–2/3 split)
    - "clip_behavior=ft.ClipBehavior.HARD_EDGE" (hidden overflow)
    - "ft.Colors.with_opacity(0.92, ft.Colors.BLACK)" (blackish left panel)
    - "ft.border_radius.only" AND "bottom_left" AND "bottom_right" (rounded bottom corners)
    - "auto_preview_top=True" (auto-preview enabled in UI)

    If Task 1 refactored suggestion rows, ensure the existing test `test_ui_app_suggestion_rows_are_clickable` still passes; if it fails due to substring mismatch, adjust `src/ui/app.py` to preserve the literal `on_click=_on_suggestion_click` substring.
  </action>
  <acceptance_criteria>
    - tests/test_ui_app_layout_polish.py exists
    - tests/test_ui_app_layout_polish.py contains assertions for all required strings listed above
    - tests/test_ui_app_keyboard_and_clickable.py still passes unchanged (or only changes are additive, not weakening)
  </acceptance_criteria>
  <verify>
    <automated>uv run pytest -q</automated>
  </verify>
  <done>
    - Phase 05 layout/styling contract is regression-tested
  </done>
</task>

<task type="checkpoint:human-verify" gate="blocking">
  <name>Task 3: Human verify Phase 05 UI polish behaviors</name>
  <files>src/ui/app.py</files>
  <read_first>
    - .planning/ROADMAP.md
    - src/ui/app.py
  </read_first>
  <action>
    Run the GUI and verify the Phase 05 layout/styling and auto-preview behavior end-to-end.
  </action>
  <what-built>Horizontal 1/3–2/3 layout + styled suggestions panel + auto-preview top recommendation while searching</what-built>
  <how-to-verify>
    1) Run: `uv run flet run main.py`
    2) Confirm the main content area is horizontal: suggestions panel on the left, definition on the right.
    3) Confirm the left panel is visually “blackish” and has rounded bottom corners.
    4) Confirm the suggestions area shows a stable list region (no jitter) and long lemmas do not overflow outside the panel.
    5) Type: `definaton` and wait ~150ms after pausing; confirm:
       - suggestions populate (up to 10)
       - the definition pane auto-updates to the top suggestion without pressing Enter
    6) Use ArrowDown/ArrowUp; confirm selection highlight moves and stays within the left panel.
  </how-to-verify>
  <acceptance_criteria>
    - Horizontal 1/3–2/3 layout is clearly visible
    - Left panel background is dark/blackish and bottom corners are rounded
    - Left panel clips overflow (no content bleeds outside the rounded corners)
    - While typing/searching, the definition auto-previews the top recommendation after debounce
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
  - `uv run python -m compileall src/ui/app.py` exits 0
</verification>

<success_criteria>
  - Phase 05 polish behaviors (layout + styling + auto-preview) are present in the running app
</success_criteria>

<output>
After completion, create `.planning/phases/05-nice-ui-ux-polish-horizontal-1-3-2-3-layout-pre-load-top-10-auto-show-top-recommendation-while-searching-blackish-left-panel-rounded-bottom-corners-dedicated-left-suggestions-area-with-hidden-overflow/05-nice-ui-ux-polish-horizontal-1-3-2-3-layout-pre-load-top-10-auto-show-top-recommendation-while-searching-blackish-left-panel-rounded-bottom-corners-dedicated-left-suggestions-area-with-hidden-overflow-02-SUMMARY.md`
</output>
