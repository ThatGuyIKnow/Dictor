---
phase: 02-search-definition
plan: 03
type: execute
wave: 2
depends_on:
  - 02-search-definition-01
  - 02-search-definition-02
files_modified:
  - src/search_session.py
  - tests/test_search_session.py
autonomous: true
requirements:
  - SRCH-01
  - SRCH-04
must_haves:
  truths:
    - "After 2+ characters, suggestions update via ~150ms debounce (logic-level, GUI-free)"
    - "Arrow keys navigate suggestions, Enter selects, Escape clears (service-level events)"
  artifacts:
    - path: "src/search_session.py"
      provides: "Headless search session/controller with debounce + key handling"
      contains: "class SearchSession"
    - path: "tests/test_search_session.py"
      provides: "Unit tests covering debounce and key navigation"
  key_links:
    - from: "src/search_session.py"
      to: "src/search_engine.py"
      via: "SearchEngine.suggest"
      pattern: "SearchEngine"
    - from: "src/search_session.py"
      to: "src/definition.py"
      via: "DefinitionService.get"
      pattern: "DefinitionService"
---

<objective>
Implement the headless event/controller layer for Phase 2: debounce-driven live search + keyboard navigation and selection, fully unit-testable without GUI.

Purpose: Satisfy SRCH-01 and SRCH-04 at the service/event level so Phase 3 only needs rendering and Flet wiring.
Output: SearchSession controller module + tests.
</objective>

<execution_context>
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/workflows/execute-plan.md
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/ROADMAP.md
@.planning/REQUIREMENTS.md
@.planning/phases/02-search-definition/02-RESEARCH.md

Upstream interfaces this plan must use (do not re-invent):
@src/search_engine.py
@src/definition.py
@src/dictionary.py
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Task 1: Implement SearchSession debounce + key handling (Up/Down/Enter/Escape)</name>
  <files>src/search_session.py, tests/test_search_session.py</files>
  <read_first>
    - src/search_engine.py
    - src/definition.py
    - src/dictionary.py
    - .planning/REQUIREMENTS.md
  </read_first>
  <behavior>
    - Test 1 (SRCH-01): Typing fewer than 2 characters yields no suggestions and no scheduled search.
    - Test 2 (SRCH-01): Typing 2+ characters schedules a search for `now_ms + 150`; polling before then does not update results; polling at/after then updates results.
    - Test 3 (SRCH-04): ArrowDown increments selected index (clamped), ArrowUp decrements (clamped).
    - Test 4 (SRCH-04): Enter selects current suggestion and loads definition via DefinitionService.
    - Test 5 (SRCH-04): Escape clears query, suggestions, selection, and definition.
  </behavior>
  <action>
    1) Create `src/search_session.py` implementing a deterministic, headless controller.

       Export these names (exact):

       - `@dataclass(frozen=True) class SearchSessionConfig:`
         - `min_chars: int = 2`
         - `debounce_ms: int = 150`
         - `limit: int = 10`

       - `class SearchSession:`
         - `def __init__(self, *, engine: "SearchEngine", definitions: "DefinitionService", config: SearchSessionConfig | None = None):`
         - Public state fields (simple attributes, no properties required):
           - `query: str`
           - `results: "SearchResults" | None`
           - `selected_index: int | None`
           - `selected_lemma: str | None`
           - `definition: "DefinitionEntry" | None`
         - `def on_text_changed(self, text: str, *, now_ms: int) -> None:`
         - `def poll(self, *, now_ms: int) -> bool:`  # returns True if it executed a debounced search
         - `def on_key(self, key: str, *, now_ms: int) -> None:`
         - `def clear(self) -> None:`

       Required behavior (implement exactly):

       - `on_text_changed(text, now_ms)`:
         - set `self.query = text`
         - if `len(text.strip()) < config.min_chars`:
           - call `self.clear()` but keep `self.query = text` (so UI can still show what's typed)
           - cancel any pending debounce
           - return
         - else schedule a search for `scheduled_at_ms = now_ms + config.debounce_ms` and store it internally.

       - `poll(now_ms)`:
         - if no scheduled search or `now_ms < scheduled_at_ms`: return False
         - run `self.results = engine.suggest(self.query.strip(), limit=config.limit)`
         - set `selected_index = 0` if there is at least one suggestion else None
         - set `selected_lemma = None` (selection only happens on Enter)
         - set `definition = None` (definition only loads on Enter)
         - clear the scheduled search
         - return True

       - `on_key(key, now_ms)` keys:
         - If key in {"ArrowDown", "Down"}:
           - if results/suggestions exist, increment selected_index, clamped to last index
         - If key in {"ArrowUp", "Up"}:
           - if results/suggestions exist, decrement selected_index, clamped to 0
         - If key in {"Enter"}:
           - if results/suggestions exist and selected_index is not None:
             - set `selected_lemma = results.suggestions[selected_index].lemma`
             - set `definition = definitions.get(selected_lemma)`
         - If key in {"Escape", "Esc"}:
           - set `self.query = ""` and call `clear()`

       - `clear()`:
         - sets `results=None`, `selected_index=None`, `selected_lemma=None`, `definition=None`, and cancels pending debounce.

       Constraints:
       - No Flet imports.
       - No asyncio timers; time must be injected (`now_ms`) for test determinism.

    2) Add `tests/test_search_session.py`:
       - Build a tiny wordlist (e.g., ["definition", "definite", "deflation", "destination"]).
       - Create a temporary fixture sqlite DB with a payload for lemma `definition` that includes:
         - at least 1 sense with pos/definition/examples
         - synonyms/antonyms lists
       - Create:
         - `store = DictionaryStore(str(db_path))`
         - `definitions = DefinitionService(store)`
         - `engine = SearchEngine(wordlist)`
         - `session = SearchSession(engine=engine, definitions=definitions)`

       Tests must explicitly simulate time:
       - Call `session.on_text_changed("de", now_ms=0)` then `session.poll(now_ms=149)` -> no results, then `session.poll(now_ms=150)` -> results set.
       - Call `session.on_text_changed("definaton", now_ms=1000)` then `poll(now_ms=1150)` -> results, canonical is "definition".
       - ArrowDown/ArrowUp update selected_index.
       - Enter loads definition and sets selected_lemma.
       - Escape clears everything and query becomes empty string.
  </action>
  <acceptance_criteria>
    - src/search_session.py exports `SearchSessionConfig` and `SearchSession`
    - src/search_session.py references `debounce_ms` with default value 150
    - tests/test_search_session.py contains tests that call `poll(now_ms=...)` and assert behavior
    - `uv run pytest -q` passes
  </acceptance_criteria>
  <verify>
    <automated>uv run pytest -q</automated>
  </verify>
  <done>
    - SRCH-01 implemented as deterministic debounce + min-chars gate
    - SRCH-04 implemented as key-event handlers without any GUI dependency
  </done>
</task>

</tasks>

<verification>
- `uv run pytest -q` passes
</verification>

<success_criteria>
- Phase 2 is fully testable without a GUI: search debounce + keyboard control works via SearchSession.
</success_criteria>

<output>
After completion, create `.planning/phases/02-search-definition/02-search-definition-03-SUMMARY.md`
</output>
