---
phase: 02-search-definition
plan: 02
subsystem: database
tags: [sqlite, wordnet, wn, offline, python]

# Dependency graph
requires:
  - phase: 01-data-foundation
    provides: DictionaryStore + bundled offline SQLite payload
provides:
  - Bundled dictionary payload extended with synonyms/antonyms (lemma-level)
  - DefinitionService for parsing payload into stable, GUI-free models
affects: [02-search-definition-03, 03-gui-ux]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - Build-time WordNet (wn) extraction only; runtime reads bundled SQLite JSON
    - Deterministic payload shaping (sorted unique synonyms/antonyms)

key-files:
  created:
    - src/definition.py
    - tests/test_definition.py
  modified:
    - data/build_db.py
    - scripts/verify_db.py
    - src/assets/dictionary.db

key-decisions:
  - "Embed synonyms/antonyms in the build-time payload so runtime definition is fully offline."

patterns-established:
  - "Definition parsing is GUI-free and tested via temporary SQLite fixtures"

requirements-completed: [DEFN-01, DEFN-02, DEFN-03, DEFN-04]

# Metrics
duration: 1 min
completed: 2026-03-26
---

# Phase 02 Plan 02: Definition Payload + DefinitionService Summary

**Bundled WordNet SQLite payload now includes synonyms/antonyms, with a GUI-free DefinitionService that exposes POS, senses, examples, and thesaurus fields offline.**

## Performance

- **Duration:** 1 min
- **Started:** 2026-03-26T12:34:20Z
- **Completed:** 2026-03-26T12:36:13Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments

- Extended build-time DB builder to aggregate lemma-level synonyms and antonyms across all senses
- Tightened offline verifier to assert thesaurus fields exist in the bundled assets (including `"domestic dog"`)
- Added DefinitionService + stable dataclasses with unit tests using a temporary SQLite fixture

## Task Commits

Each task was committed atomically:

1. **Task 1: Extend build_db payload to include synonyms and antonyms (offline runtime)** - `5be4dbe` (feat)
2. **Task 2: Add DefinitionService that parses payload into a stable definition model**
   - `2153107` (test, RED)
   - `9a6b17d` (feat, GREEN)

**Plan metadata:** _pending_ (docs: complete plan)

## Files Created/Modified

- `data/build_db.py` - embeds lemma-level `synonyms`/`antonyms` into each entry payload
- `scripts/verify_db.py` - validates bundled payload includes thesaurus fields for lemma `dog`
- `src/assets/dictionary.db` - rebuilt bundled DB with extended payload
- `src/definition.py` - DefinitionEntry/DefinitionSense dataclasses + DefinitionService parsing API
- `tests/test_definition.py` - fixture DB tests for definition parsing (senses/examples/syn/ant)

## Decisions Made

- Embed synonyms/antonyms at build time to keep runtime definition retrieval fully offline and GUI-free.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Definition payload and parsing model are complete for DEFN-01..04.
- Ready to proceed with the headless debounce + keyboard navigation session (02-search-definition-03).

## Self-Check: PASSED

- Confirmed SUMMARY exists at `.planning/phases/02-search-definition/02-search-definition-02-SUMMARY.md`
- Confirmed task commits exist: `5be4dbe`, `2153107`, `9a6b17d`
