---
phase: 04-appimage-packaging
plan: 01
subsystem: infra
tags: [appimage, packaging, smoke-test, sqlite]

# Dependency graph
requires:
  - phase: 01-data-foundation
    provides: bundled dictionary.db + wordlist.txt sidecar in src/assets
provides:
  - Packaging-safe dictionary asset resolution via DICTOR_ASSETS_DIR / APPDIR
  - Headless DICTOR_SMOKE=1 readiness check with 2000ms budget enforcement
  - Regression test for smoke mode using a tiny fixture DB
affects: [phase-04, packaging, verification]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - env-first asset resolution for packaged runtimes
    - machine-readable smoke mode for headless verification

key-files:
  created:
    - tests/test_packaging_smoke_mode.py
  modified:
    - src/dictionary.py
    - main.py

key-decisions:
  - "DictionaryStore.default_db_path resolution order: DICTOR_ASSETS_DIR → APPDIR → src/assets"
  - "Smoke mode prints key=value lines and exits 1 when smoke_ms > 2000"

patterns-established:
  - "Prefer env-driven resource paths for packaging (DICTOR_ASSETS_DIR/APPDIR)"

requirements-completed: [PKG-01]

# Metrics
duration: 3 min
completed: 2026-03-27
---

# Phase 04 Plan 01: AppImage Packaging Summary

**Headless DICTOR_SMOKE mode + env/AppImage-aware asset resolution for packaged verification**

## Performance

- **Duration:** 3 min
- **Started:** 2026-03-27T08:31:18Z
- **Completed:** 2026-03-27T08:34:56Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- Made dictionary asset resolution packaging-safe with DICTOR_ASSETS_DIR and APPDIR support
- Added DICTOR_SMOKE=1 headless readiness check (no Flet import) with 2000ms budget enforcement
- Added a fast regression test that runs smoke mode against a tiny fixture SQLite DB

## Task Commits

Each task was committed atomically:

1. **Task 1: Make DictionaryStore resolve assets via DICTOR_ASSETS_DIR / APPDIR before repo paths** - `3adc8f0` (feat)
2. **Task 2: Add DICTOR_SMOKE mode (no GUI) + regression tests using a tiny fixture DB** - `9e4b2ad` (feat)

**Plan metadata:** `docs(04-01): complete appimage packaging plan` (this commit)

## Files Created/Modified
- `src/dictionary.py` - Resolve dictionary.db via DICTOR_ASSETS_DIR/APPDIR with dev fallback
- `main.py` - Add headless DICTOR_SMOKE=1 readiness check that avoids importing Flet
- `tests/test_packaging_smoke_mode.py` - Subprocess test for smoke mode using tmp fixture assets

## Decisions Made
- Used a strict, deterministic asset resolution order to match packaging realities (env overrides → AppImage mountpoint → repo dev path).
- Smoke output is intentionally machine-readable (`key=value`) so CI/AppImage verification can parse and enforce the <2s budget.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

Ready for 04-appimage-packaging-02 (AppImage build scripting / packaging verification).

## Self-Check: PASSED

- FOUND: .planning/phases/04-appimage-packaging/04-appimage-packaging-01-SUMMARY.md
- FOUND: task commits 3adc8f0, 9e4b2ad
