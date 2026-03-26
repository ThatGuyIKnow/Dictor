---
phase: 03-gui-ux
plan: 03
subsystem: ui
tags: [flet, python, ui, ux, preferences, clipboard]

# Dependency graph
requires:
  - phase: 02-search-definition
    provides: SearchSession debounce + keyboard navigation and DefinitionService retrieval
provides:
  - Flet UI wiring for live search + keyboard navigation + clipboard copy
  - Theme and window geometry persistence via shared preferences
affects: [03-gui-ux, 04-appimage-packaging, ui]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Async-only UI event model using page.run_task() + asyncio.to_thread()"
    - "Regression test guarding run_task(handler) vs run_task(handler())"

key-files:
  created:
    - tests/test_ui_app_run_task_usage.py
  modified:
    - src/ui/app.py
    - main.py

key-decisions:
  - "Use page.run_task() with coroutine *functions* (handlers) to avoid immediate runtime crashes"

patterns-established:
  - "Never call async functions inside page.run_task(...); pass the coroutine function instead"

requirements-completed: [UX-01, UX-02, UX-03]

# Metrics
duration: 7 min
completed: 2026-03-26
---

# Phase 03 Plan 03: Flet UI wiring + UX persistence Summary

**Live-search Flet UI with keyboard navigation, theme/window persistence, and Ctrl+Shift+C clipboard copy (with a regression fix for run_task scheduling).**

## Performance

- **Duration:** 7 min
- **Started:** 2026-03-26T14:35:53+01:00
- **Completed:** 2026-03-26T14:42:01+01:00
- **Tasks:** 2 (Task 2 is pending human re-verification)
- **Files modified:** 3

## Accomplishments

- Wired `SearchSession` into a compact Flet UI: live suggestions, highlight selection, and Enter/Escape handling.
- Implemented UX persistence: theme mode + window geometry stored in shared preferences.
- Added clipboard copy shortcut (Ctrl+Shift+C) using the plain-text formatter from Plan 01.

## Task Commits

Each task was committed atomically:

1. **Task 1: Update Flet UI to render live search + keyboard control + copy shortcut** - `0dff405` (feat)
2. **[Bugfix from Task 2 verification] Fix immediate crash in window event persistence** - `b11498c` (fix)
3. **[Bugfix from Task 2 verification] Make arrow navigation work while typing + make suggestions clickable** - `1adec59` (fix)
4. **[Bugfix from Task 2 verification] Fix caret pinning + SharedPreferences value types** - `13dd65d` (fix)
5. **[UX Polish] Let suggestion ink ripple finish before rendering definition** - `7417de2` (fix)

**Plan metadata:** _pending_ (will be updated after human verification is re-run)

## Files Created/Modified

- `src/ui/app.py` - UI layout + SearchSession wiring + persistence handlers + keyboard shortcuts.
- `main.py` - Flet app entry point.
- `tests/test_ui_app_run_task_usage.py` - AST regression test preventing `page.run_task(fn())` misuse.

## Decisions Made

- Use `page.run_task()` with coroutine function handlers; never pass an already-created coroutine object.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed `page.run_task()` misuse causing immediate runtime crash**
- **Found during:** Task 2 (Human verify GUI behaviors)
- **Issue:** `page.run_task(_persist_window_state())` passed a coroutine object; Flet expects a coroutine function (`TypeError: handler must be a coroutine function`).
- **Fix:** Updated run_task call sites to pass coroutine handlers (and used an async closure for copy).
- **Files modified:** `src/ui/app.py`, `tests/test_ui_app_run_task_usage.py`
- **Verification:** `uv run pytest -q` and `uv run python -m compileall main.py src/ui/app.py`
- **Committed in:** `b11498c`

---

**2. [UX Bug] Arrow navigation and suggestion clicking did not work in practice**
- **Found during:** Task 2 (Human verify GUI behaviors)
- **Issue:** Up/Down keys were being handled as TextField caret movement (and some key names were being ignored), and the suggestions list rows were not clickable.
- **Fix:** Accept `Up`/`Down`/`Esc` key variants; keep TextField caret pinned to end after arrow navigation; add clickable suggestion rows that load the selected definition and refocus the search field.
- **Files modified:** `src/ui/app.py`, `tests/test_ui_app_keyboard_and_clickable.py`
- **Verification:** `.venv/bin/python -m pytest -q` and `.venv/bin/python -m compileall main.py src/ui/app.py`
- **Committed in:** `1adec59`

---

**3. [Runtime Bug] Window persistence and caret pinning raised runtime errors**
- **Found during:** Task 2 (Human verify GUI behaviors)
- **Issues:**
  - SharedPreferences `.set()` rejected ints (`RuntimeError: type 'int' is not a subtype of type 'String'`).
  - `TextSelection(start=..., end=...)` is not a valid constructor in this Flet version.
- **Fix:** Store window geometry values as strings and parse them back to ints; use `TextSelection(base_offset=..., extent_offset=...)`.
- **Files modified:** `src/ui/prefs.py`, `src/ui/app.py`, `tests/test_ui_prefs.py`
- **Verification:** `.venv/bin/python -m pytest -q` and `.venv/bin/python -m compileall main.py src/ui/app.py src/ui/prefs.py`
- **Committed in:** `13dd65d`

---

**Total deviations:** 3 auto-fixed (3 bugs)
**Impact on plan:** Required for correctness; no scope creep beyond preventing immediate runtime crash.

## Issues Encountered

- Human verification initially hit an immediate crash (`TypeError: handler must be a coroutine function`) on window events; fixed in `b11498c`.
- Deprecation warnings observed (ft.app, ft.border.all, page.shared_preferences). Not treated as blockers for this plan.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- **Blocked:** Re-run Task 2 human verification checklist to confirm UX-01..03 end-to-end in the running GUI.
