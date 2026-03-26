---
phase: 01-data-foundation
plan: 03
type: execute
wave: 3
depends_on:
  - 01-data-foundation-01
  - 01-data-foundation-02
files_modified:
  - src/dictionary.py
  - scripts/bench_startup.py
  - src/ui/app.py
  - main.py
  - tests/test_dictionary_store.py
autonomous: false
requirements:
  - DATA-02
must_haves:
  truths:
    - "DictionaryStore can look up a lemma and return definition data with no network"
    - "Wordlist loads into memory in under 200ms (measured)"
    - "App window appears and search field is interactive within 2 seconds (verified)"
  artifacts:
    - path: "src/dictionary.py"
      provides: "DictionaryStore API over bundled SQLite"
    - path: "scripts/bench_startup.py"
      provides: "Automated startup + wordlist timing benchmark"
    - path: "src/ui/app.py"
      provides: "Minimal Flet window with interactive search field"
    - path: "main.py"
      provides: "Entry point launching Flet app"
  key_links:
    - from: "src/dictionary.py"
      to: "src/assets/dictionary.db"
      via: "Path(__file__).parent / 'assets' / 'dictionary.db'"
      pattern: "assets.*dictionary\\.db"
    - from: "src/dictionary.py"
      to: "src/assets/wordlist.txt"
      via: "prefer reading wordlist sidecar when present"
      pattern: "wordlist\\.txt"
    - from: "main.py"
      to: "src/ui/app.py"
      via: "ft.app(target=...)"
      pattern: "ft\\.app"
    - from: "scripts/bench_startup.py"
      to: "src/dictionary.py"
      via: "DictionaryStore() default paths -> open() -> lookup('dog') + load_wordlist()"
      pattern: "lookup('dog')"
---

<objective>
Implement the DictionaryStore abstraction and a minimal Flet startup path with measurable performance benchmarks.

Purpose: Ensure the app can start fast (DATA-02) and that definition lookup is possible against the bundled DB.
Output: `DictionaryStore`, benchmark script, smoke UI entry point, tests, and a human verification checkpoint.
</objective>

<execution_context>
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/workflows/execute-plan.md
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/ROADMAP.md
@.planning/research/SUMMARY.md
@.planning/research/PITFALLS.md

Key constraint: async-only model for Flet (avoid `threading.Thread`; use `page.run_task()` + `asyncio.to_thread()` only).
</context>

<tasks>

<task type="auto">
  <name>Task 1: Implement DictionaryStore + fast unit tests using a fixture DB</name>
  <files>src/dictionary.py, tests/test_dictionary_store.py</files>
  <read_first>
    - data/build_db.py
    - scripts/verify_db.py
  </read_first>
  <action>
    1) Create `src/dictionary.py` with a `DictionaryStore` class implementing:
       - `__init__(self, db_path: str | None = None)`
       - `open(self) -> None` (opens sqlite3 connection read-only; keep one connection)
       - `lookup(self, lemma: str) -> dict | None`
         - exact match on `entries.lemma`
         - returns parsed JSON dict from `payload_json`
       - `load_wordlist(self) -> list[str]`
         - Prefer fast load from bundled sidecar `wordlist.txt` if present:
           - Resolve `Path(__file__).parent / "assets" / "wordlist.txt"`
           - Read UTF-8 lines, strip newlines, ignore empty lines
         - Fallback if sidecar missing: `SELECT lemma FROM entries` ordered by lemma
         - Cache result in-memory for repeated calls
       - `default_db_path()` logic:
         - resolve to `Path(__file__).parent / "assets" / "dictionary.db"`
         - raise a clear error if missing

    2) Add `tests/test_dictionary_store.py` that does NOT depend on the full WordNet DB.
       - In the test, create a temporary sqlite db file with the minimal schema:
         - table `entries(lemma TEXT PRIMARY KEY, payload_json TEXT NOT NULL)`
       - Insert two rows (e.g., `dog`, `cat`) with small JSON payloads.
       - Assertions:
         - `lookup('dog')['lemma'] == 'dog'`
         - `load_wordlist()` returns sorted list `['cat', 'dog']`

    Notes:
    - Keep store code free of any Flet imports.
    - Use only stdlib: sqlite3, json, pathlib, time.
  </action>
  <acceptance_criteria>
    - src/dictionary.py defines `class DictionaryStore` and uses sqlite3
    - tests/test_dictionary_store.py creates a temporary sqlite file and asserts lookup + wordlist
  </acceptance_criteria>
  <verify>
    <automated>uv run pytest -q</automated>
  </verify>
  <done>
    - DictionaryStore behavior is covered by fast unit tests
  </done>
</task>

<task type="auto">
  <name>Task 2: Add startup benchmark + minimal Flet smoke UI (async-only)</name>
  <files>scripts/bench_startup.py, src/ui/app.py, main.py</files>
  <read_first>
    - src/dictionary.py
    - src/assets/dictionary.db
    - src/assets/wordlist.txt
    - .planning/research/PITFALLS.md
  </read_first>
  <action>
    Part A — Automated benchmark:
    Create `scripts/bench_startup.py` that:
      - Measures wall-clock time for:
        1) Importing `src.dictionary` (baseline import cost)
        2) Opening the bundled DB and loading the full wordlist into memory
      - Prints machine-readable lines:
        - `import_ms=<int>`
        - `wordlist_ms=<int>`
        - `entries_count=<int>`
      - Enforces thresholds with exit code != 0 if exceeded:
        - import_ms <= 2000
        - wordlist_ms <= 200

    Implementation details:
      - Use `time.perf_counter()`.
      - Use `store = DictionaryStore()` with default bundled paths.
      - Call `store.open()` before queries.
      - Smoke-check bundled assets (fast, no network):
        - `assert store.lookup('dog') is not None` (exit non-zero if missing)
        - `wordlist = store.load_wordlist()` and ensure `dog` is present
      - Ensure the benchmark does not attempt any wn downloads.
      - NOTE: The intended fast path is loading the wordlist from `src/assets/wordlist.txt` (created in Plan 02). If this file is missing, the benchmark is allowed to be slower, but the repo should treat that as a build/artifact problem and fix Plan 02 output rather than micro-optimizing SQLite reads.

    Part B — Minimal Flet smoke UI (for human timing verification):
    1) Create `src/ui/app.py` with a `main(page: ft.Page)` (sync or async) that:
       - Sets `page.title = "Dictor"`
       - Adds controls:
         - `search = ft.TextField(hint_text="Type a word…")`
         - `status = ft.Text("Loading dictionary…")`
       - Calls `page.add(search, status)` exactly once at startup.
       - Ensures the TextField is immediately usable; dictionary loading must not block the UI.
       - Loads the wordlist in the background:
         - Use `page.run_task(coro)` to schedule an async coroutine.
         - Inside the coroutine, call `await asyncio.to_thread(store.load_wordlist)`.
         - When done, update `status.value` to `"Dictionary ready (entries=<N>)"` and call `status.update()`.

       Hard constraints (packaging-safety):
       - Do NOT use `threading.Thread`.
       - Do NOT use `time.sleep()`.
       - Do NOT open a new sqlite connection per keystroke (no keystroke logic yet, so just don't add it).

    2) Update root `main.py` to launch Flet:
       - `import flet as ft`
       - `from src.ui.app import main as ui_main`
       - `def main(): ft.app(target=ui_main)`
       - Keep `if __name__ == "__main__": main()`.
  </action>
  <acceptance_criteria>
    - scripts/bench_startup.py prints `import_ms=` and `wordlist_ms=` and exits 0 when thresholds met
    - scripts/bench_startup.py exits non-zero if `wordlist_ms` > 200
    - scripts/bench_startup.py exits non-zero if `lookup('dog')` fails or `dog` is missing from the loaded wordlist
    - src/ui/app.py contains `page.run_task` and `asyncio.to_thread`
    - src/ui/app.py does not contain `threading.Thread` or `time.sleep`
    - main.py contains `ft.app(` and imports `ui_main` from `src.ui.app`
  </acceptance_criteria>
  <verify>
    <automated>uv run python scripts/bench_startup.py</automated>
  </verify>
  <done>
    - Automated benchmark exists and provides a concrete signal for DATA-02
    - Minimal UI entry point exists for human timing verification
  </done>
</task>

<task type="checkpoint:human-verify" gate="blocking">
  <what-built>Minimal Flet app entry point for startup-time validation</what-built>
  <read_first>
    - main.py
    - src/ui/app.py
    - scripts/bench_startup.py
  </read_first>
  <acceptance_criteria>
    - Window becomes visible within ~2 seconds of launching the command below
    - The cursor can be placed in the TextField immediately (typing is responsive)
    - Status text transitions from "Loading dictionary…" to "Dictionary ready (entries=<N>)" within a reasonable time
  </acceptance_criteria>
  <how-to-verify>
    1) Run locally and time the first paint:
       - Command: `uv run flet run main.py`
       - Expectation: window appears and the cursor can be placed in the TextField within ~2 seconds.

    2) While app is open, type in the search field (no search behavior required yet) and confirm it is responsive during wordlist load.
  </how-to-verify>
  <resume-signal>Type "approved" or describe what was slow/broken</resume-signal>
</task>

</tasks>

<verification>
- Automated: `uv run pytest -q` passes
- Automated: `uv run python scripts/bench_startup.py` passes thresholds
- Human: minimal Flet window appears quickly and input is responsive
</verification>

<success_criteria>
- DATA-02 satisfied with measurable startup/wordlist load benchmarks and a human-confirmed UI launch.
</success_criteria>

<output>
After completion, create `.planning/phases/01-data-foundation/01-data-foundation-03-SUMMARY.md`
</output>
