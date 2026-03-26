---
phase: 05-nice-ui-ux-polish-horizontal-1-3-2-3-layout-pre-load-top-10-auto-show-top-recommendation-while-searching-blackish-left-panel-rounded-bottom-corners-dedicated-left-suggestions-area-with-hidden-overflow
plan: 01
type: tdd
wave: 1
depends_on: []
files_modified:
  - src/search_session.py
  - tests/test_search_session.py
autonomous: true
requirements:
  - TBD
must_haves:
  truths:
    - "After debounce, the top suggestion’s definition auto-previews without needing Enter"
    - "Default behavior remains unchanged unless auto-preview is explicitly enabled"
  artifacts:
    - path: "src/search_session.py"
      provides: "Optional auto-preview behavior on poll()"
      contains: "auto_preview"
    - path: "tests/test_search_session.py"
      provides: "Unit tests for SearchSession auto-preview"
      contains: "auto_preview"
  key_links:
    - from: "src/search_session.py"
      to: "definitions.get"
      via: "poll() optional auto-preview"
      pattern: "definitions\.get"
---

<objective>
Add an optional SearchSession auto-preview mode so the UI can show the top recommendation while the user is searching.

Purpose: Enable Phase 05’s “auto-show top recommendation while searching” without baking UI-specific behavior into the UI layer.
Output: SearchSessionConfig flag + tested behavior; defaults unchanged.
</objective>

<execution_context>
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/workflows/execute-plan.md
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/ROADMAP.md
@.planning/STATE.md
@.planning/REQUIREMENTS.md

Existing contracts:
@src/search_session.py
@tests/test_search_session.py

Definition retrieval is synchronous (do not make it async in this plan):
@src/definition.py
</context>

<interfaces>

From src/search_session.py:
```python
@dataclass(frozen=True)
class SearchSessionConfig:
    min_chars: int = 2
    debounce_ms: int = 150
    limit: int = 10

class SearchSession:
    def on_text_changed(self, text: str, *, now_ms: int) -> None: ...
    def poll(self, *, now_ms: int) -> bool: ...
    def on_key(self, key: str, *, now_ms: int) -> None: ...

    # Public state:
    query: str
    results: SearchResults | None
    selected_index: int | None
    selected_lemma: str | None
    definition: DefinitionEntry | None
```

</interfaces>

<feature>
  <name>SearchSession auto-preview top suggestion on debounce</name>
  <files>src/search_session.py, tests/test_search_session.py</files>
  <behavior>
    - Case 1 (default): Given a SearchSession created with default config, after poll() executes, session.definition remains None until Enter is pressed.
    - Case 2 (enabled): Given a SearchSession created with SearchSessionConfig(auto_preview_top=True), after poll() executes and suggestions exist:
      - session.definition becomes non-None and matches the top suggestion’s lemma
      - session.selected_lemma remains None (only Enter sets selected_lemma)
    - Case 3 (no suggestions): If results.suggestions is empty, session.definition remains None even when auto-preview enabled.
  </behavior>
  <implementation>
    Update SearchSessionConfig to include a new boolean flag:
    - name: auto_preview_top
    - default: False

    Update SearchSession.poll() so that when the debounce fires:
    - it continues to compute results and set selected_index exactly as today
    - if config.auto_preview_top is True and results.suggestions is non-empty:
      - attempt to set self.definition = self._definitions.get(top_lemma)
      - DO NOT set self.selected_lemma (Enter remains the explicit “selection” action)
      - if definition lookup raises an exception, set definition back to None (do not raise)
  </implementation>
</feature>

<tasks>

<task type="auto" tdd="true">
  <name>Task 1 (RED): Add failing unit test for SearchSession auto-preview mode</name>
  <files>tests/test_search_session.py</files>
  <read_first>
    - src/search_session.py
    - tests/test_search_session.py
    - src/definition.py
  </read_first>
  <action>
    In `tests/test_search_session.py`, add a new test that constructs a SearchSession with a config flag enabling auto-preview (the flag does not exist yet), then:
    - calls on_text_changed("definaton", now_ms=0)
    - calls poll(now_ms=150) and asserts it returns True
    - asserts session.definition is not None and session.definition.lemma == "definition"
    - asserts session.selected_lemma is None

    This test MUST fail before implementation because the new config flag does not exist yet.
  </action>
  <acceptance_criteria>
    - tests/test_search_session.py contains a new test function whose name contains "auto_preview"
    - Running the test suite fails with a NameError/TypeError or assertion failure due to missing/incorrect auto-preview behavior (before Task 2)
  </acceptance_criteria>
  <verify>
    <automated>uv run pytest -q</automated>
  </verify>
  <done>
    - A new failing test exists that codifies the desired auto-preview behavior
  </done>
</task>

<task type="auto" tdd="true">
  <name>Task 2 (GREEN): Implement SearchSessionConfig.auto_preview_top and make tests pass</name>
  <files>src/search_session.py, tests/test_search_session.py</files>
  <read_first>
    - src/search_session.py
    - tests/test_search_session.py
  </read_first>
  <action>
    In `src/search_session.py`:
    1) Extend `SearchSessionConfig` with a new field:
       - `auto_preview_top: bool = False`

    2) In `SearchSession.poll()` after computing `self.results` and setting `self.selected_index`:
       - Keep resetting `self.selected_lemma = None` (as today)
       - Keep resetting `self.definition = None` by default
       - If `self._config.auto_preview_top is True` and `self.results` exists and has at least 1 suggestion:
         - set `top = self.results.suggestions[0].lemma`
         - set `self.definition = self._definitions.get(top)` inside a try/except
         - on exception, set `self.definition = None`

    3) Update/extend tests in `tests/test_search_session.py`:
       - Ensure existing tests still pass (default behavior unchanged).
       - Add at least one passing test that verifies auto-preview works when enabled.
  </action>
  <acceptance_criteria>
    - src/search_session.py defines SearchSessionConfig.auto_preview_top with default False
    - src/search_session.py poll() contains a conditional branch using auto_preview_top
    - tests/test_search_session.py includes at least one test asserting definition auto-populates when auto_preview_top=True
    - tests/test_search_session.py existing tests continue to pass (no changes in default semantics)
  </acceptance_criteria>
  <verify>
    <automated>uv run pytest -q && uv run python -m compileall src/search_session.py</automated>
  </verify>
  <done>
    - Default sessions behave exactly as before
    - When enabled, SearchSession auto-previews the top suggestion’s definition after debounce
  </done>
</task>

</tasks>

<verification>
  - `uv run pytest -q` passes
  - `uv run python -m compileall src/search_session.py` exits 0
</verification>

<success_criteria>
  - A downstream UI can enable auto-preview via config without changing SearchSession callers
</success_criteria>

<output>
After completion, create `.planning/phases/05-nice-ui-ux-polish-horizontal-1-3-2-3-layout-pre-load-top-10-auto-show-top-recommendation-while-searching-blackish-left-panel-rounded-bottom-corners-dedicated-left-suggestions-area-with-hidden-overflow/05-nice-ui-ux-polish-horizontal-1-3-2-3-layout-pre-load-top-10-auto-show-top-recommendation-while-searching-blackish-left-panel-rounded-bottom-corners-dedicated-left-suggestions-area-with-hidden-overflow-01-SUMMARY.md`
</output>
