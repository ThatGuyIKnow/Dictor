---
phase: 04-appimage-packaging
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - main.py
  - src/dictionary.py
  - tests/test_packaging_smoke_mode.py
autonomous: true
requirements:
  - PKG-01
must_haves:
  truths:
    - "Dictor can run a headless smoke check (DICTOR_SMOKE=1) that validates dictionary access and enforces a 2000ms budget"
    - "Dictor can locate dictionary assets via DICTOR_ASSETS_DIR or AppImage APPDIR-derived paths"
  artifacts:
    - path: "main.py"
      provides: "DICTOR_SMOKE mode (no GUI) that prints smoke_ok/smoke_ms and exits 0/1"
      contains: "DICTOR_SMOKE"
    - path: "src/dictionary.py"
      provides: "Packaging-safe dictionary asset resolution via DICTOR_ASSETS_DIR/APPDIR"
      contains: "DICTOR_ASSETS_DIR"
    - path: "tests/test_packaging_smoke_mode.py"
      provides: "Regression tests for DICTOR_SMOKE mode and env-based assets"
      contains: "smoke_ok=1"
  key_links:
    - from: "main.py"
      to: "src/dictionary.py"
      via: "DictionaryStore() used by smoke mode"
      pattern: "DictionaryStore\(\)"
    - from: "src/dictionary.py"
      to: "Process environment"
      via: "DICTOR_ASSETS_DIR / APPDIR"
      pattern: "DICTOR_ASSETS_DIR|APPDIR"
---

<objective>
Make Dictor packaging-safe by (1) resolving dictionary assets via environment/AppImage paths and (2) adding a headless smoke mode that validates the bundled dictionary and enforces a 2s “ready” budget.

Purpose: Phase 04 verification depends on being able to validate the packaged app on a clean system without a GUI.
Output: Updated asset resolution + smoke mode + regression tests.
</objective>

<execution_context>
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/workflows/execute-plan.md
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/ROADMAP.md
@.planning/STATE.md
@.planning/REQUIREMENTS.md
@.planning/phases/04-appimage-packaging/04-RESEARCH.md

Files to modify:
@main.py
@src/dictionary.py

Existing verifier (shows what “bundled data” means today):
@scripts/verify_db.py

Existing DictionaryStore tests (reuse fixture patterns):
@tests/test_dictionary_store.py
</context>

<interfaces>

From src/dictionary.py:
```python
class DictionaryStore:
    def __init__(self, db_path: str | None = None):
        ...

    @staticmethod
    def default_db_path() -> Path:
        ...

    def load_wordlist(self) -> list[str]:
        ...
```

</interfaces>

<tasks>

<task type="auto">
  <name>Task 1: Make DictionaryStore resolve assets via DICTOR_ASSETS_DIR / APPDIR before repo paths</name>
  <files>src/dictionary.py</files>
  <read_first>
    - src/dictionary.py
    - scripts/verify_db.py
    - tests/test_dictionary_store.py
  </read_first>
  <action>
    Update `src/dictionary.py` to make default asset resolution portable for AppImage.

    Implement a deterministic resolution order for the dictionary DB path:

    1) If `DICTOR_ASSETS_DIR` is set:
       - treat it as a directory
       - DB path must be `${DICTOR_ASSETS_DIR}/dictionary.db`
       - if missing, raise `FileNotFoundError` with an error message that includes the computed path

    2) Else if `APPDIR` is set (AppImage mountpoint):
       - check `${APPDIR}/usr/share/dictor/assets/dictionary.db`
       - if it exists, use it

    3) Else fall back to the current dev path:
       - `Path(__file__).parent / "assets" / "dictionary.db"`

    Keep `_resolved_wordlist_path()` behavior:
    - For non-bundled DB paths, it should still use `<db_dir>/wordlist.txt`.
    - This is important because AppImage will place `wordlist.txt` next to `dictionary.db`.

    Notes:
    - Do not introduce new dependencies.
    - This phase is packaging-focused; keep the change minimal and explicit.
  </action>
  <acceptance_criteria>
    - src/dictionary.py imports `os` (or equivalent) and reads `DICTOR_ASSETS_DIR`
    - src/dictionary.py reads `APPDIR` and checks for `usr/share/dictor/assets/dictionary.db`
    - src/dictionary.py still falls back to `Path(__file__).parent / "assets" / "dictionary.db"`
    - `DictionaryStore().load_wordlist()` still prefers a sidecar `wordlist.txt` next to the resolved DB path
  </acceptance_criteria>
  <verify>
    <automated>uv run pytest -q && uv run python -m compileall src/dictionary.py</automated>
  </verify>
  <done>
    - DictionaryStore can be pointed at AppImage-bundled assets using env vars without changing code
  </done>
</task>

<task type="auto">
  <name>Task 2: Add DICTOR_SMOKE mode (no GUI) + regression tests using a tiny fixture DB</name>
  <files>main.py, tests/test_packaging_smoke_mode.py</files>
  <read_first>
    - main.py
    - src/dictionary.py
    - tests/test_dictionary_store.py
  </read_first>
  <action>
    A) Update `main.py` to support a headless smoke mode.

    Requirements for smoke mode:
    - Trigger: `DICTOR_SMOKE=1`
    - MUST run without importing or starting Flet (avoid GUI requirements in Docker/CI).
      Concretely: check `DICTOR_SMOKE` before `import flet as ft`.
    - Behavior:
      1) start timer (`time.monotonic()`)
      2) `store = DictionaryStore()`
      3) `wordlist = store.load_wordlist()`
      4) `payload = store.lookup("dog")`
      5) compute `smoke_ms` and print machine-readable lines:
         - `smoke_ok=1`
         - `smoke_ms=<int>`
         - `wordlist_len=<int>`
         - `dog_found=1` (only if payload is not None)
      6) Enforce the Phase 04 budget:
         - if `smoke_ms > 2000`, print `smoke_budget_exceeded=1` and exit with status 1
      7) Otherwise exit 0
    - On any exception, print `smoke_ok=0` and the exception repr, then exit 1.

    B) Add `tests/test_packaging_smoke_mode.py`.

    Tests must be fast and MUST NOT depend on the real `src/assets/dictionary.db`.
    - In the test, create a tiny SQLite DB in `tmp_path` with table `entries` and a `dog` row.
    - Create a `wordlist.txt` next to the fixture DB with at least `cat` and `dog`.
    - Run a subprocess using `sys.executable`:
      - env: `DICTOR_SMOKE=1`, `DICTOR_ASSETS_DIR=<tmp_assets_dir>`
      - command: `python main.py`
    - Assert:
      - return code is 0
      - stdout contains `smoke_ok=1`
      - stdout contains `dog_found=1`
      - stdout contains `smoke_ms=`
      - stdout contains `wordlist_len=`
  </action>
  <acceptance_criteria>
    - main.py checks `DICTOR_SMOKE` before importing `flet`
    - main.py prints `smoke_ok=1` and `smoke_ms=` in smoke mode
    - main.py exits non-zero when `smoke_ms > 2000`
    - tests/test_packaging_smoke_mode.py runs smoke mode via subprocess against a fixture DB and passes
  </acceptance_criteria>
  <verify>
    <automated>uv run pytest -q && uv run python -m compileall main.py</automated>
  </verify>
  <done>
    - Smoke mode is available for AppImage verification on headless systems
    - Smoke mode enforces the Phase 04 <2s “ready” constraint programmatically
  </done>
</task>

</tasks>

<verification>
  - `uv run pytest -q` passes
  - `DICTOR_SMOKE=1 DICTOR_ASSETS_DIR=/tmp/... uv run python main.py` exits 0 and prints `smoke_ok=1`
</verification>

<success_criteria>
  - Dictor can validate dictionary access and performance headlessly (no GUI) using smoke mode
</success_criteria>

<output>
After completion, create `.planning/phases/04-appimage-packaging/04-appimage-packaging-01-SUMMARY.md`
</output>
