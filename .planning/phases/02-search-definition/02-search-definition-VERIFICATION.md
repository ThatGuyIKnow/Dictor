---
phase: 02-search-definition
verified: 2026-03-26T12:46:15Z
status: gaps_found
score: 3/5 must-haves verified
gaps:
  - truth: "Typing a misspelled word (e.g., 'definaton') returns a ranked list of close matches capped at 10 results"
    status: failed
    reason: "SearchEngine uses rapidfuzz.fuzz.WRatio over full wordlist; very short substrings (e.g., 'at', 'in') outrank the intended close match ('definition'), making canonical incorrect."
    artifacts:
      - path: "src/search_engine.py"
        issue: "WRatio ranks short tokens above close spellings on the bundled wordlist; 'definaton' canonical becomes 'at'."
      - path: "src/search_session.py"
        issue: "Session correctly debounces and caps, but inherits incorrect canonical/suggestions from SearchEngine."
    missing:
      - "Adjust fuzzy ranking to prefer true close spellings (e.g., change scorer, add length/score cutoffs, and/or filter overly-short candidates) so 'definition' outranks 'at' for query 'definaton' on bundled wordlist."
      - "Add/extend tests that include short candidate lemmas (or test against the bundled wordlist) to prevent regressions in real-word ranking." 
  - truth: "A selected word's definition includes: part of speech, all numbered senses, example sentences, and synonyms/antonyms — each populated from WordNet where available"
    status: failed
    reason: "Bundled SQLite payload contains no non-empty example sentences (0 entries match non-empty examples), so DEFN-03 cannot be satisfied from bundled assets."
    artifacts:
      - path: "data/build_db.py"
        issue: "Example extraction uses sense.examples(); bundled DB ends up with empty examples arrays everywhere."
      - path: "src/assets/dictionary.db"
        issue: "No payload contains a non-empty examples list (heuristic count returns 0)."
      - path: "scripts/verify_db.py"
        issue: "Verifier does not assert presence of any example sentences in bundled assets."
    missing:
      - "Fix build-time extraction to pull example sentences from the correct WordNet fields (so at least some entries have examples when available), rebuild src/assets/dictionary.db, and update scripts/verify_db.py to assert examples exist for at least one known lemma."
      - "Add a runtime-level test/spot-check that DefinitionService returns examples from the bundled DB for a lemma known to have them." 
---

# Phase 2: Search & Definition Verification Report

**Phase Goal:** Fuzzy search and full definition retrieval work correctly and quickly, verifiable without a GUI
**Verified:** 2026-03-26T12:46:15Z
**Status:** gaps_found
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---:|-------|--------|----------|
| 1 | Typing a correctly spelled word returns it as the top result within 150ms (including debounce) | ✓ VERIFIED | `SearchSessionConfig.debounce_ms == 150` in `src/search_session.py`; exact match path returns 100.0 score in `src/search_engine.py`; spot-check shows `definition -> canonical=definition` at `poll(now_ms=150)` |
| 2 | Typing a misspelled word (e.g., "definaton") returns a ranked list of close matches capped at 10 results | ✗ FAILED | Spot-check on bundled assets: `SearchEngine.suggest('definaton')` returns `canonical='at'` (top10 includes many short tokens); `definition` ranks 6th. Capped at 10, but not “close matches” as required. |
| 3 | The canonical spelling of the matched word is available as a distinct field, separate from the query | ✓ VERIFIED | `SearchResults(query, canonical, suggestions)` dataclass in `src/search_engine.py`; tests assert canonical differs from query on misspelling (`tests/test_search_engine.py`). |
| 4 | A selected word's definition includes: POS, all numbered senses, example sentences, and synonyms/antonyms — each populated from WordNet where available | ✗ FAILED | `DefinitionEntry/DefinitionSense` model supports fields, but bundled DB has **zero** non-empty examples (SQL LIKE heuristic count = 0). Therefore example sentences are not populated from bundled assets. |
| 5 | Arrow key navigation, Enter to select, and Escape to clear are handled at the service/event level (logic verified independently of rendering) | ✓ VERIFIED | `SearchSession.on_key()` implements Up/Down/Enter/Escape in `src/search_session.py`; unit tests cover navigation, selection, and clear (`tests/test_search_session.py`). |

**Score:** 3/5 truths verified

## Required Artifacts (existence + substance + wiring)

| Artifact | Expected | Status | Details |
|---|---|---|---|
| `src/search_engine.py` | GUI-free fuzzy suggestion engine | ✓ VERIFIED | Exists; substantive; used by `src/search_session.py`, `scripts/bench_search.py`, and tests |
| `src/search_session.py` | Headless debounce + key handling session | ✓ VERIFIED | Exists; substantive; logic-level key handling + deterministic debounce; exercised by tests |
| `src/definition.py` | GUI-free definition parsing/normalization | ✓ VERIFIED | Exists; substantive; uses `DictionaryStore.lookup()`; exercised by tests |
| `src/dictionary.py` | Offline store access (bundled assets) | ✓ VERIFIED | Opens bundled SQLite read-only; loads wordlist from `src/assets/wordlist.txt` |
| `src/assets/dictionary.db` | Bundled offline DB | ✓ VERIFIED (with gap) | DB is present and passes `scripts/verify_db.py`, but examples appear absent across all entries (see gaps) |
| `scripts/verify_db.py` | Fast offline verifier for bundled assets | ✓ VERIFIED (with gap) | Confirms synonyms/antonyms for `dog`; does not validate examples existence |
| `scripts/bench_search.py` | Bench for suggestion latency | ⚠️ WARNING | Measures **exact-match** path (`suggest('definition')`), not fuzzy/misspelled path; does not catch fuzzy p50 (~103ms) |

## Key Link Verification (from plan must_haves)

| From | To | Via | Status | Details |
|---|---|---|---|---|
| `src/search_engine.py` | `rapidfuzz` | process.extract scorer | ✓ WIRED | gsd-tools: pattern found |
| `src/definition.py` | `src/dictionary.py` | DictionaryStore.lookup | ✓ WIRED | gsd-tools: pattern found |
| `data/build_db.py` | `wn` | get_related("antonym") | ✓ WIRED | gsd-tools: target referenced |
| `src/search_session.py` | `src/search_engine.py` | SearchEngine.suggest | ✓ WIRED | gsd-tools: pattern found |
| `src/search_session.py` | `src/definition.py` | DefinitionService.get | ✓ WIRED | gsd-tools: pattern found |

## Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|---|---|---|---|---|
| `SearchSession.results` | `results.canonical/suggestions` | `SearchEngine.suggest()` over bundled `wordlist.txt` | Yes, but ranking quality incorrect for misspellings | ⚠️ HOLLOW — correct wiring, wrong output for misspells |
| `DefinitionService.get()` | `DefinitionEntry.senses/synonyms/antonyms/examples` | `DictionaryStore.lookup()` → bundled `dictionary.db` JSON payload | POS/senses/syn/ant populated; examples effectively never populated | ⚠️ PARTIAL — examples missing from bundled assets |

## Behavioral Spot-Checks (GUI-free)

| Behavior | Command | Result | Status |
|---|---|---|---|
| Offline DB integrity (syn/ant present for dog) | `uv run python scripts/verify_db.py` | exit 0 | ✓ PASS |
| Full test suite | `uv run pytest -q` | `14 passed` | ✓ PASS |
| Exact match via session after debounce | (python snippet) | `canonical definition; top definition 100.0` at `poll(now_ms=150)` | ✓ PASS |
| Misspelling suggestion quality on bundled assets | (python snippet) | `canonical at; definition_rank 6` for `definaton` | ✗ FAIL |
| Any example sentences exist in bundled DB | (SQL LIKE heuristic) | `entries_with_examples_like 0` | ✗ FAIL |
| Fuzzy compute latency sanity (misspell) | (timing snippet) | `p50_ms 103` for `suggest('definaton')` | ⚠️ WARNING (unbudgeted) |

## Requirements Coverage

| Requirement | Source Plan(s) | Description | Status | Evidence |
|---|---|---|---|---|
| SRCH-01 | 03 | Suggestions update live after 2 chars with ~150ms debounce | ✓ SATISFIED | `SearchSessionConfig(min_chars=2, debounce_ms=150)` + `tests/test_search_session.py::test_debounce...` |
| SRCH-02 | 01 | Ranked fuzzy suggestions when no exact match | ✗ BLOCKED | On bundled wordlist, misspelling ranks short tokens above close spellings (`definaton -> at`); not “close matches” |
| SRCH-03 | 01 | Canonical spelling separate from query | ✓ SATISFIED | `SearchResults.canonical` separate from `query`; unit test asserts canonical differs from query for misspell |
| SRCH-04 | 03 | Keyboard navigation Up/Down, Enter select, Escape clear | ✓ SATISFIED | `SearchSession.on_key()` + tests for navigation/selection/clear |
| DEFN-01 | 02 | Definition shows POS | ✓ SATISFIED | `DefinitionSense.pos` from payload; fixture test asserts POS list |
| DEFN-02 | 02 | Definition shows all numbered senses | ✓ SATISFIED | `DefinitionEntry.senses` preserves full list; fixture includes 2 senses; bundled dog has 8 senses |
| DEFN-03 | 02 | Definition shows example sentences where available | ✗ BLOCKED | Bundled DB contains zero non-empty examples (heuristic count = 0) |
| DEFN-04 | 02 | Definition shows synonyms and antonyms where available | ✓ SATISFIED | `scripts/verify_db.py` asserts synonyms/antonyms keys and synonyms non-empty for `dog`; `DefinitionService` parses lists |

## Anti-Patterns Found

No obvious TODO/FIXME/placeholder stubs detected in the phase’s core service modules (`src/search_engine.py`, `src/search_session.py`, `src/definition.py`).

## Human Verification Required

None for the identified blockers: failures are reproducible via GUI-free scripts/spot-checks.

## Gaps Summary

Phase 2 has the intended headless architecture (SearchEngine + SearchSession + DefinitionService) and all unit tests pass, but the phase goal is **not achieved** because:

1) **Fuzzy suggestion quality fails on the real bundled wordlist**: misspellings like `definaton` produce an incorrect canonical (`at`) due to the chosen rapidfuzz scorer and lack of filtering.

2) **Bundled definitions contain no example sentences**: although the runtime model supports examples, the built DB payload does not populate them anywhere, blocking DEFN-03 and the roadmap’s definition completeness criterion.

---

_Verified: 2026-03-26T12:46:15Z_
_Verifier: gsd-verifier_
