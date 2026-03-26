---
phase: 02-search-definition
plan: 04
subsystem: search
tags: [python, rapidfuzz, fuzzy-search, benchmarking]

# Dependency graph
requires:
  - phase: 02-search-definition
    provides: SearchEngine + bundled wordlist loader from earlier Phase 2 plans
provides:
  - Fuzzy suggestion ranking that filters short-token false positives (definaton → definition)
  - Benchmark coverage for both exact-match and fuzzy/misspelling suggestion paths with p50 budgets
affects: [search-session, phase-03-gui-ux]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - Length + score cutoffs for fuzzy candidates before ranking
    - Deterministic sort (score desc, lemma asc) for stable suggestion ordering
    - Separate latency budgets for exact vs fuzzy suggestion paths

key-files:
  created: []
  modified:
    - src/search_engine.py
    - tests/test_search_engine.py
    - scripts/bench_search.py

key-decisions:
  - "Filter fuzzy candidates using a dynamic minimum length and score cutoff, with a len>=2 fallback to avoid empty results"
  - "Benchmark and budget the misspelling/fuzzy path separately from exact-match latency"

patterns-established:
  - "candidate_limit = max(limit * 10, 50) to allow post-filtering without starving results"

requirements-completed: [SRCH-02]

# Metrics
duration: 2 min
completed: 2026-03-26
---

# Phase 02 Plan 04: Fix fuzzy ranking quality on bundled wordlist + benchmark misspelling path Summary

**Misspelling suggestions now prefer true close spellings (definaton → definition) and the benchmark enforces p50 budgets for both exact and fuzzy paths.**

## Performance

- **Duration:** 2 min
- **Started:** 2026-03-26T13:54:15+01:00
- **Completed:** 2026-03-26T12:56:21Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments

- Fixed fuzzy ranking to filter short-token false positives so canonical selection matches user intent on misspellings.
- Added a regression test that fails on the prior behavior (`definaton` canonical becoming `at`).
- Updated `bench_search.py` to measure and enforce latency budgets for both exact and misspelling/fuzzy suggestion paths.

## Task Commits

Each task was committed atomically:

1. **Task 1: Adjust SearchEngine ranking to filter short-token false positives (regression: definaton → definition)**
   - `7ba96d0` (test) add failing regression for short-token fuzzy ranking
   - `891056f` (feat) filter/score-cutoff + deterministic ranking in `SearchEngine.suggest()`
2. **Task 2: Update search benchmark to measure misspelling/fuzzy path (not just exact match)** - `d786932` (perf)

**Plan metadata:** (added after execution)

## Files Created/Modified

- `src/search_engine.py` - Requests extra candidates, filters by dynamic min length + score cutoff, sorts deterministically, and falls back when filtering would otherwise return nothing.
- `tests/test_search_engine.py` - Regression coverage for misspelling ranking when short lemmas exist in the wordlist.
- `scripts/bench_search.py` - Benchmarks p50 for exact and fuzzy paths separately and enforces budgets via exit code.

## Decisions Made

- Filter candidates before ranking to prevent very short lemmas from outranking true close spellings on the bundled wordlist.
- Treat misspelling/fuzzy suggestion latency as a separate budgeted path from exact matches.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- SRCH-02 gap (misspelling canonical correctness) is now covered by regression tests and benchmarked on bundled assets.
- Remaining Phase 2 gap is DEFN-03 example sentence extraction (tracked for Plan 05).

## Self-Check: PASSED

- FOUND: `.planning/phases/02-search-definition/02-search-definition-04-SUMMARY.md`
- FOUND commits: `7ba96d0`, `891056f`, `d786932`
