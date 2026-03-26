---
phase: 01-data-foundation
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - pyproject.toml
  - uv.lock
  - src/__init__.py
  - src/assets/__init__.py
  - src/ui/__init__.py
  - tests/__init__.py
  - tests/test_sanity.py
autonomous: true
requirements: []
must_haves:
  truths:
    - "Project dependencies include flet (UI) + wn (data), and tests can be executed via pytest"
  artifacts:
    - path: "pyproject.toml"
      provides: "Runtime and dev dependencies"
      contains: "wn"
    - path: "src/"
      provides: "Importable application package"
    - path: "tests/test_sanity.py"
      provides: "Fast sanity test proving test runner works"
  key_links:
    - from: "tests/test_sanity.py"
      to: "src"
      via: "import"
      pattern: "import src"
---

<objective>
Set up Dictor's Phase 1 scaffolding: dependencies, package layout, and a fast test harness.

Purpose: Create the foundation needed to build and verify the offline dictionary DB and store without guesswork.
Output: Updated pyproject/lockfile, `src/` package skeleton, pytest runnable.
</objective>

<execution_context>
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/workflows/execute-plan.md
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/PROJECT.md
@.planning/ROADMAP.md
@.planning/STATE.md
@.planning/REQUIREMENTS.md
@.planning/research/SUMMARY.md
@.planning/research/STACK.md

Constraints to honor (from STATE.md + research):
- Use `wn` (not NLTK) for WordNet data.
- Use async-first model for Flet; avoid `threading.Thread` in app code (packaging freeze risk).
</context>

<tasks>

<task type="auto">
  <name>Task 1: Add runtime + dev dependencies via uv</name>
  <files>pyproject.toml, uv.lock</files>
  <read_first>
    - pyproject.toml
    - .planning/research/STACK.md
  </read_first>
  <action>
    1) Use uv to add runtime deps (pin minimums, allow patch updates):
       - flet>=0.82.2
       - wn>=1.1.0

    2) Use uv to add dev deps:
       - pytest>=8

    3) Ensure `pyproject.toml` ends with:
       - `[project]` has `dependencies = [...]` including flet and wn
       - a dev dependency group exists (uv style):
         `[dependency-groups]` with `dev = ["pytest>=8"]` (or equivalent uv-generated format)

    Notes:
    - Do NOT add NLTK.
    - Do NOT add rapidfuzz yet (Phase 2 owns fuzzy search).
  </action>
  <acceptance_criteria>
    - pyproject.toml contains a `[project]` table with `dependencies` including strings matching `flet` and `wn`
    - pyproject.toml contains `pytest` in a dev dependency group
    - uv.lock exists after dependency resolution
  </acceptance_criteria>
  <verify>
    <automated>uv run python -c "import wn, flet; print('deps-ok')"</automated>
  </verify>
  <done>
    - `uv run` can import wn and flet successfully
    - pytest dependency is present in lockfile
  </done>
</task>

<task type="auto">
  <name>Task 2: Create minimal importable package skeleton + sanity test</name>
  <files>src/__init__.py, src/assets/__init__.py, src/ui/__init__.py, tests/__init__.py, tests/test_sanity.py</files>
  <read_first>
    - .planning/research/ARCHITECTURE.md
  </read_first>
  <action>
    1) Create Python package skeleton:
       - `src/__init__.py`
       - `src/assets/__init__.py`
       - `src/ui/__init__.py`
       - `tests/__init__.py`

    2) Add `tests/test_sanity.py` with a single fast test proving:
       - `import src` works
       - `import wn` works

    Keep all files minimal; no business logic yet.
  </action>
  <acceptance_criteria>
    - Files exist: src/__init__.py, src/assets/__init__.py, src/ui/__init__.py
    - tests/test_sanity.py contains `def test_` and imports `src` and `wn`
  </acceptance_criteria>
  <verify>
    <automated>uv run pytest -q</automated>
  </verify>
  <done>
    - `uv run pytest -q` exits 0
  </done>
</task>

</tasks>

<verification>
- `uv run pytest -q` passes in under ~60s
</verification>

<success_criteria>
- Repo has a working dependency + testing baseline.
- A `src/` package exists for downstream modules (`data/`, store, UI).
</success_criteria>

<output>
After completion, create `.planning/phases/01-data-foundation/01-data-foundation-01-SUMMARY.md`
</output>
