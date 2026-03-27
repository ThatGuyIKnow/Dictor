---
phase: 05-nice-ui-ux-polish-horizontal-1-3-2-3-layout-pre-load-top-10-auto-show-top-recommendation-while-searching-blackish-left-panel-rounded-bottom-corners-dedicated-left-suggestions-area-with-hidden-overflow
plan: 02
subsystem: ui
tags: [python, flet, ui, layout, ux, pytest]

# Dependency graph
requires:
  - phase: 05-nice-ui-ux-polish-horizontal-1-3-2-3-layout-pre-load-top-10-auto-show-top-recommendation-while-searching-blackish-left-panel-rounded-bottom-corners-dedicated-left-suggestions-area-with-hidden-overflow
    provides: SearchSessionConfig.auto_preview_top
provides:
  - Horizontal 1/3-2/3 layout with dedicated suggestions panel
  - Auto-preview of top recommendation while typing
affects: [ui, phase-05]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - Stable 10-row suggestions list updated in-place
    - Theme-aware left panel colors

key-files:
  created:
    - tests/test_ui_app_layout_polish.py
  modified:
    - src/ui/app.py
    - src/ui/prefs.py
    - tests/test_ui_prefs.py
    - tests/test_ui_app_keyboard_and_clickable.py

key-decisions:
  - "Auto-preview updates definition without selecting lemma (Enter still selects)"
  - "Persisted window geometry is sanitized to avoid off-screen window hide"
  - "Suggestion click does not forcibly refocus search to allow text selection/copy"

requirements-completed:
  - TBD

# Metrics
duration: 0 min
completed: 2026-03-27
---

# Phase 05 Plan 02: UI polish + auto-preview Summary

**The UI is now a stable horizontal 1/3 (search + suggestions) / 2/3 (definition) layout with a dedicated suggestions area, theme-safe styling, and live top-recommendation auto-preview.**

## Accomplishments

- Implemented a dedicated left panel containing the search header + a fixed suggestions area (no dropdown behavior).
- Pre-created 10 suggestion rows and update them in-place (stable region; clipped overflow).
- Enabled `SearchSessionConfig(auto_preview_top=True)` so the definition pane updates live to the top suggestion after debounce.
- Improved readability across dark/light mode by applying theme-aware left panel + suggestion text colors.
- Fixed edge cases found during manual verification:
  - sanitize persisted window geometry to prevent off-screen window hide
  - optional `DICTOR_RESET_WINDOW=1` escape hatch to clear/center window
  - selectable lemma header for copy, and removed forced refocus after suggestion click

## Task Commits

1. **Task 1: Update Flet UI layout + styling + stable top-10 suggestion rows** - `106b987` (feat)
2. **Task 2: Add Phase 05 UI layout polish regression tests** - `58c0e2a` (test)
3. **Task 3 (Human verify + fixes): Address runtime/layout issues found in manual testing** - `f11ac89`, `f35885a`, `a3ca1a9`, `d61792e` (fix)

## Files Created/Modified

- `src/ui/app.py` - New left-panel header + dedicated suggestions area, horizontal split, auto-preview, theme-safe colors, rounded/clipped body.
- `tests/test_ui_app_layout_polish.py` - Static contract test for Phase 05 layout/styling requirements.
- `src/ui/prefs.py` + `tests/test_ui_prefs.py` - Window geometry sanitization helpers.

## Manual Verification

Approved by user after running `uv run flet run main.py` and verifying:
- window stays visible (including reset escape hatch when needed)
- horizontal layout + rounded bottom corners
- readable left panel in both light/dark mode
- top suggestion auto-previews without pressing Enter
- suggestion click works; lemma header can be selected and copied

## Self-Check: PASSED

- `.venv/bin/python -m pytest -q`
- `.venv/bin/python -m compileall src/ui/app.py`
