---
phase: 02-search-definition
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - pyproject.toml
  - uv.lock
  - src/search_engine.py
  - tests/test_search_engine.py
  - scripts/bench_search.py
autonomous: true
requirements:
  - SRCH-02
  - SRCH-03
must_haves:
  truths:
    - "Given a misspelled query, the service returns a ranked list of fuzzy suggestions capped at 10"
    - "Search results expose canonical spelling as a distinct field (separate from the user query)"
  artifacts:
    - path: "pyproject.toml"
      provides: "rapidfuzz dependency for fuzzy matching"
      contains: "rapidfuzz"
    - path: "src/search_engine.py"
      provides: "GUI-free fuzzy suggestion engine"
      contains: "class SearchEngine"
    - path: "tests/test_search_engine.py"
      provides: "Unit tests for ranking + canonical field"
  key_links:
    - from: "src/search_engine.py"
      to: "rapidfuzz"
      via: "process.extract scorer"
      pattern: "rapidfuzz"
---

<objective>
Add the fuzzy suggestion engine (rapidfuzz-based) with unit tests and a simple benchmark.

Purpose: Enable fast, ranked spelling suggestions (SRCH-02) and a canonical spelling field (SRCH-03) without any GUI dependency.
Output: rapidfuzz dependency, SearchEngine implementation, tests, and a bench script.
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
@.planning/phases/02-search-definition/02-RESEARCH.md

Existing data source (do not import Flet here):
@src/dictionary.py
</context>

<tasks>

<task type="auto">
  <name>Task 1: Add rapidfuzz dependency (Phase 2 fuzzy engine)</name>
  <files>pyproject.toml, uv.lock</files>
  <read_first>
    - pyproject.toml
    - .planning/phases/02-search-definition/02-RESEARCH.md
  </read_first>
  <action>
    Use uv to add the fuzzy matching library:

    - Add runtime dependency: `rapidfuzz>=3.11.0`

    Constraints:
    - Do NOT add any online API dependencies.
    - Keep existing deps (flet, wn) unchanged.
  </action>
  <acceptance_criteria>
    - pyproject.toml `[project].dependencies` contains a string matching `rapidfuzz>=3.11.0`
    - uv.lock is updated by uv
  </acceptance_criteria>
  <verify>
    <automated>uv run python -c "import rapidfuzz; print('rapidfuzz-ok')"</automated>
  </verify>
  <done>
    - `uv run python -c "import rapidfuzz"` succeeds
  </done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Implement SearchEngine.suggest() with ranking, cap=10, and canonical spelling field</name>
  <files>src/search_engine.py, tests/test_search_engine.py, scripts/bench_search.py</files>
  <read_first>
    - src/dictionary.py
    - .planning/REQUIREMENTS.md
  </read_first>
  <behavior>
    - Test 1: For an exact match query, the top suggestion is the exact lemma and `canonical == query`.
    - Test 2: For a misspelled query, `suggestions` is ranked best-first and `canonical` equals the top suggestion lemma (and differs from the query).
    - Test 3: Suggestions are capped at 10 items.
    - Test 4: Queries shorter than 2 characters return an empty suggestion list.
  </behavior>
  <action>
    1) Create `src/search_engine.py` implementing a GUI-free fuzzy suggestion engine:

       Data structures (export exactly these names):

       - `@dataclass(frozen=True) class Suggestion:`
         - `lemma: str`
         - `score: float`   # 0..100 (rapidfuzz convention)

       - `@dataclass(frozen=True) class SearchResults:`
         - `query: str`
         - `canonical: str | None`   # top match lemma, or None when no match
         - `suggestions: list[Suggestion]`  # ranked, length <= limit

       - `class SearchEngine:`
         - `def __init__(self, wordlist: list[str]):` store the wordlist and also a `set` for fast exact matches.
         - `def suggest(self, query: str, *, limit: int = 10) -> SearchResults:`

       `suggest()` rules (implement exactly):
       - Normalize `query_norm = query.strip()`.
       - If `len(query_norm) < 2`: return `SearchResults(query=query, canonical=None, suggestions=[])`.
       - If `query_norm` is an exact lemma in the wordlist:
         - return canonical=query_norm
         - suggestions starts with Suggestion(lemma=query_norm, score=100.0)
         - if you also compute fuzzy matches, de-duplicate so the exact lemma appears once
       - Otherwise (no exact match): use rapidfuzz to produce fuzzy matches:
         - `rapidfuzz.process.extract(query_norm, wordlist, scorer=rapidfuzz.fuzz.WRatio, limit=limit)`
         - Convert results to Suggestion objects with `lemma=<match>` and `score=<score>`.
         - canonical is the first suggestion lemma, or None if no suggestions.
       - Always cap to `limit` (default 10).

    2) Add `tests/test_search_engine.py` with deterministic unit tests using a small in-memory wordlist.
       Use example wordlists like:
       - exact-match list: ["cat", "dog"]
       - fuzzy list: ["definition", "definite", "deflation", "destination"]

    3) Add `scripts/bench_search.py` as a non-GUI benchmark:
       - Loads bundled wordlist via `DictionaryStore().load_wordlist()`
       - Creates `SearchEngine(wordlist)`
       - Warms up once (call suggest on "definition")
       - Times N=50 calls of `suggest("definition")` and prints:
         - `suggest_ms_p50=<int>` (median in ms)
         - `entries_count=<int>`
       - Exit code rules:
         - Exit 0 if `suggest_ms_p50 <= 50`
         - Exit 1 otherwise

       Rationale for 50ms threshold: Phase 2 also includes ~150ms debounce; keeping fuzzy compute well under that prevents UI lag when Phase 3 wires it.

    Constraints:
    - No Flet imports.
    - No network use.
  </action>
  <acceptance_criteria>
    - src/search_engine.py exports `Suggestion`, `SearchResults`, and `SearchEngine`
    - src/search_engine.py imports from `rapidfuzz`
    - tests/test_search_engine.py contains at least 4 tests covering the behaviors above
    - scripts/bench_search.py prints `suggest_ms_p50=` and `entries_count=`
  </acceptance_criteria>
  <verify>
    <automated>uv run pytest -q && uv run python scripts/bench_search.py</automated>
  </verify>
  <done>
    - SRCH-02: misspelling returns ranked suggestions capped at 10
    - SRCH-03: canonical spelling is available as `SearchResults.canonical`
    - Bench script enforces p50 suggest time <= 50ms on the bundled wordlist
  </done>
</task>

</tasks>

<verification>
- `uv run pytest -q` passes
- `uv run python scripts/bench_search.py` exits 0
</verification>

<success_criteria>
- A GUI-free fuzzy suggestion engine exists and is measurable (bench) + tested.
</success_criteria>

<output>
After completion, create `.planning/phases/02-search-definition/02-search-definition-01-SUMMARY.md`
</output>
