# Pitfalls Research: Dictor

**Domain:** Offline desktop dictionary app (Python / Flet / Linux / AppImage)
**Researched:** 2026-03-26
**Overall confidence:** MEDIUM-HIGH (Flet-specific issues from GitHub issues; general patterns from official docs)

---

## Flet-Specific Pitfalls

### CRITICAL: threading.Thread in Built Executables Freezes the App

**What goes wrong:** Code that uses Python's `threading` module (or `signal` module) works fine with `flet run` but the built executable hangs indefinitely at `ft.app()` and never shows a window.

**Why it happens:** `flet build` produces a native Flutter-wrapped executable that is stricter about event loop ownership. The Python `threading` module interferes with Flet's internal asyncio event loop in the compiled context; `flet run` is more tolerant and handles the conflict silently.

**Warning signs:** App works during development but hangs on launch after `flet build linux`. No error output.

**Prevention:**
- Never use `threading.Thread` directly in Flet apps destined for `flet build`
- Use `page.run_task(async_func)` for background coroutines
- Use `asyncio.to_thread(blocking_func)` to offload blocking I/O without spawning raw threads
- Replace `threading.Lock` with `asyncio.Lock`
- Remove all `signal.signal()` calls from GUI code

**Phase to address:** Phase 1 (GUI foundation). Establish the async model from day one before any background search logic is added.

**Sources:** [GitHub Issue #5902](https://github.com/flet-dev/flet/issues/5902), [GitHub Issue #3571](https://github.com/flet-dev/flet/issues/3571)

---

### CRITICAL: Forgetting page.update() Makes UI Changes Invisible

**What goes wrong:** Modifying a control's value or content in a handler does nothing visible. The user sees a frozen/unresponsive interface.

**Why it happens:** Flet does not automatically re-render after control mutations. Every mutation cycle must end with `page.update()` or a targeted `control.update()` call.

**Warning signs:** Search results list never updates despite the handler running; debug prints show correct data.

**Prevention:**
- Call `page.update()` after every batch of control mutations
- Prefer targeted `control.update()` over full `page.update()` in search loops to reduce render churn
- In async handlers, batch mutations then call `await page.update_async()` once

**Phase to address:** Phase 1 (live search loop). Easy to miss during initial wiring.

**Sources:** [Flet Common Mistakes Guide](https://fletbuilder.com/flet-documents/flet-common-mistakes.html)

---

### MODERATE: Blocking the Event Loop with Synchronous Search

**What goes wrong:** Calling a slow fuzzy-match or database lookup synchronously inside `on_change` freezes the entire UI for the duration of the call. On a large wordlist this can be 100–500 ms per keypress, making the app feel broken.

**Why it happens:** Flet's UI runs on a single asyncio event loop. Any synchronous blocking call inside an async handler stalls the loop and prevents repaints.

**Warning signs:** UI becomes unresponsive while typing; input field stops accepting characters mid-word.

**Prevention:**
- Wrap CPU-bound search calls with `await asyncio.to_thread(search_func, query)`
- Implement debounce: cancel any pending search task when a new keypress arrives before the previous search completes
- Use `asyncio.sleep(0.15)` at the start of the search coroutine as a debounce delay, then check if the query has changed before proceeding

**Phase to address:** Phase 2 (search integration). Architecture decision must be made before wiring on_change to search.

---

### MODERATE: Creating New Control Instances Instead of Updating References

**What goes wrong:** Calling `page.add(new_list)` on every keypress instead of updating the existing list control's `controls` attribute and calling `.update()`. Causes "ghost controls" — stale, invisible controls accumulate in memory, and eventually page performance degrades.

**Why it happens:** Common beginner pattern of thinking of `page.add()` as a render call.

**Warning signs:** Memory grows with each search; UI slows down after many searches.

**Prevention:**
- Store references to the results ListView at initialization
- On search, clear `results_list.controls`, append new items, call `results_list.update()`
- Never call `page.add()` inside an event handler for a component that was already added at startup

**Phase to address:** Phase 1 (GUI layout). Establish the reference pattern before search logic.

---

### MODERATE: Rendering All Results at Once in a Large List

**What goes wrong:** Building 200+ `ft.ListTile` controls and adding them all to the results list in one update causes a visible stutter or multi-second freeze because Flet sends all control diffs to the Flutter renderer simultaneously.

**Why it happens:** Flet is a Flutter wrapper; Flutter's list rendering is fast but its Python-side control diff serialization is not free.

**Warning signs:** A 0.3–1 second pause after each keypress when results are large.

**Prevention:**
- Cap displayed fuzzy results at 8–12 items (also correct UX practice)
- Use `score_cutoff` in RapidFuzz to discard low-quality matches before building controls
- Never render more than ~20 list items in a search result component without pagination

**Phase to address:** Phase 2 (search integration).

---

### MINOR: Window Positioning and "Always on Top" Unreliable on Wayland

**What goes wrong:** Setting `page.window.top`, `page.window.left`, or `page.window.always_on_top` works on X11 but is silently ignored or behaves inconsistently on Wayland.

**Why it happens:** Wayland by design does not allow clients to set their own absolute coordinates or z-order; these properties require compositor cooperation that is not guaranteed.

**Warning signs:** App launches in an unpredictable position on Wayland desktops (GNOME, KDE with Wayland sessions).

**Prevention:**
- Do not rely on absolute window positioning for core UX
- Document that always-on-top behaviour depends on the compositor
- Test on both X11 and XWayland sessions
- For compact-form-factor design, use `page.window.center()` rather than hardcoded coordinates

**Phase to address:** Phase 1 (window setup). Test under both display servers early.

---

### MINOR: Mixing Async and Sync Models

**What goes wrong:** Calling `await` inside a synchronous function, or calling a synchronous function that internally calls `page.update()` from an async context. Leads to deadlocks or "coroutine was never awaited" warnings.

**Prevention:**
- Decide on async-first from the start and make all event handlers async
- Never mix `time.sleep()` and `asyncio.sleep()` — use only `asyncio.sleep()` in async handlers
- Do not call `page.run_thread()` from inside a coroutine; use `page.run_task()` instead

**Phase to address:** Phase 1 (architecture). Enforce async-only in code review.

---

## Dictionary Data Pitfalls

### CRITICAL: NLTK WordNet Requires a Runtime Downloader Step — Cannot Bundle Silently

**What goes wrong:** NLTK's WordNet corpus is not downloaded with the package. It requires a separate `nltk.download('wordnet')` call at runtime that writes to `~/nltk_data`. In a bundled AppImage or PyInstaller executable, this path lookup fails because the expected NLTK data directories do not exist in the portable environment.

**Why it happens:** NLTK was designed for research environments where data is downloaded on demand. Bundling tools (PyInstaller, flet build) do not automatically detect and include nltk_data.

**Warning signs:** `LookupError: Resource wordnet not found` when running the packaged app on a fresh system.

**Prevention:**
- Avoid NLTK WordNet as the primary data source for a bundled app
- If NLTK is used, pre-download wordnet, set `NLTK_DATA` environment variable to a bundled path, and explicitly add `nltk_data/` to the PyInstaller `datas` list
- Preferred alternative: Use a self-contained SQLite database (OPTED, DictionaryDatabase, or a curated word list) that requires no download step

**Phase to address:** Phase 1 (data source selection). This decision blocks all other work.

**Sources:** [NLTK Issue #3308](https://github.com/nltk/nltk/issues/3308), [PyInstaller Issue #3799](https://github.com/pyinstaller/pyinstaller/issues/3799)

---

### CRITICAL: Wiktionary Data Is Too Large to Bundle Naively

**What goes wrong:** The English Wiktionary XML dump is ~1.1 GB. Converting it to SQLite produces a database that may be 300–600 MB depending on what fields are retained. This is unacceptable as a bundled app asset.

**Prevention:**
- Do not use the raw Wiktionary dump
- Use a pre-curated, pre-filtered SQLite database containing only words + definitions (no etymology, no conjugation tables, no usage notes unless specifically desired)
- Target dictionary DB size of 20–60 MB after stripping extraneous data
- The OPTED database (Public Domain, ~16–30 MB as SQLite) and similar small datasets are appropriate choices

**Phase to address:** Phase 1 (data source selection). Size must be validated before committing to a data source.

---

### MODERATE: License Incompatibility with Bundled Dictionary Data

**What goes wrong:** Bundling copyrighted dictionary content inside a distributed binary without a valid license. WordNet is CC-BY, OPTED is public domain, but many "free" dictionary datasets found on GitHub carry unclear or restrictive licensing.

**Prevention:**
- Use only sources with explicit permissive or public domain licensing: WordNet (Princeton license, permits bundling with attribution), OPTED (public domain), `english-words` package (MIT)
- Read the LICENSE file of any GitHub dataset before bundling it
- Avoid datasets derived from Merriam-Webster, Oxford, or Collins without explicit commercial-use permission

**Phase to address:** Phase 1 (data source selection). Legal risk if bundled without clear license.

---

### MODERATE: Word List vs. Dictionary: Missing Definitions

**What goes wrong:** Using a simple word list (e.g., the `english-words` PyPI package) for fuzzy matching but having no associated definitions to display. The app can find similar words but cannot show what they mean.

**Prevention:**
- The data source must have both a word corpus (for fuzzy matching) and associated definition text
- `english-words` alone is insufficient — it is a word list with no definitions
- Ensure the chosen SQLite DB has a `definition` or `meaning` column

**Phase to address:** Phase 1 (data source selection).

---

### MINOR: SQLite FTS5 vs. Application-Level Fuzzy Matching — Conflating Two Needs

**What goes wrong:** Using SQLite FTS5 for fuzzy spell correction. FTS5 does full-text keyword matching (prefix search, stemming, BM25 ranking) but does not perform edit-distance fuzzy matching. Searching for "recieve" will not find "receive" with FTS5.

**Why it happens:** "Full-text search" and "fuzzy spell correction" sound similar but are different algorithms.

**Prevention:**
- Use FTS5 (or a simple `LIKE` prefix query) for definition keyword search if needed
- Use RapidFuzz (edit distance / Levenshtein) for spelling correction / word-similarity matching
- These are complementary, not interchangeable

**Phase to address:** Phase 2 (search logic). Clarify which algorithm handles which query type.

---

## AppImage Packaging Pitfalls

### CRITICAL: flet build linux Does Not Produce a Single AppImage by Default

**What goes wrong:** Running `flet build linux` produces a `build/linux/` directory with multiple files and folders — not a standalone `.AppImage` file. Users expecting a single distributable file are surprised.

**Why it happens:** Flet's Linux build uses Flutter's Linux desktop output, which is a folder-based bundle. AppImage creation requires a separate post-processing step using `appimagetool`.

**Warning signs:** User opens `build/linux/` and sees a folder tree instead of a `.AppImage`.

**Prevention:**
- Plan for a two-step packaging workflow: `flet build linux` to produce the folder, then `appimagetool` to wrap it as AppImage
- Document this workflow in the project's build instructions
- Investigate whether `flet build linux --format appimage` or similar flags exist in the current Flet version before implementing a manual pipeline

**Phase to address:** Phase 3 (packaging). Do not assume single-command AppImage output.

**Sources:** [GitHub Issue #5009](https://github.com/flet-dev/flet/issues/5009), [Flet Publish Docs](https://docs.flet.dev/publish/linux/)

---

### CRITICAL: glibc Version Mismatch — App Built on New Ubuntu Won't Run on Old Distros

**What goes wrong:** An AppImage built on Ubuntu 24.04 (glibc 2.39) will fail to run on Ubuntu 20.04 (glibc 2.31) or Debian 10 (glibc 2.28) with a cryptic error like `GLIBC_2.35 not found`.

**Why it happens:** glibc is backward compatible (old binaries run on new glibc) but not forward compatible. Binaries compiled against a newer glibc cannot run on systems with an older glibc.

**Warning signs:** App launches on the build machine but fails on other Linux systems.

**Prevention:**
- Build on the oldest supported distribution (e.g., Ubuntu 20.04 in Docker)
- Flet provides manylinux-tagged wheel variants targeting specific glibc versions — use the most conservative target that covers your user base
- Note: Flet's DeepWiki docs show it builds against multiple targets (Debian 10/glibc 2.28 through Ubuntu 24.04/glibc 2.39)
- Use the `flet-desktop-light` variant to reduce dependencies

**Phase to address:** Phase 3 (packaging). Build environment must be chosen before first AppImage is produced.

---

### MODERATE: PyInstaller Approach Has Known Issues with uv-Managed Environments

**What goes wrong:** PyInstaller may not correctly discover packages when the Python interpreter was installed by `uv` if it happens to collide with a system Python of the same version. The path resolution for site-packages differs from a standard venv.

**Prevention:**
- Run PyInstaller via `uv run pyinstaller ...` to ensure it uses the correct interpreter
- Use `flet build` (Flutter-based) rather than `flet pack` (PyInstaller-based) for new projects — it is the recommended path as of 2025
- If PyInstaller is required, use a `.spec` file with explicit `pathex` and `hiddenimports` rather than auto-analysis

**Phase to address:** Phase 3 (packaging). Decide between `flet build` and `flet pack` early.

**Sources:** [PyInstaller + uv deep dive](https://www.patb.fyi/resources/pyinstaller_deep_dive/)

---

### MODERATE: Missing Hidden Imports for Non-Pure Python Packages

**What goes wrong:** Packages with C extensions (e.g., `rapidfuzz`, `sqlite3`, codec libraries) may not be auto-detected by PyInstaller's static analysis, causing `ModuleNotFoundError` at runtime in the packaged app even though it works in development.

**Prevention:**
- Use `flet build` (which embeds the full venv) rather than PyInstaller when binary extensions are involved
- If using PyInstaller, add `hiddenimports=['rapidfuzz', 'rapidfuzz.distance']` in the spec file
- Test the packaged binary on a clean system (Docker or VM) before release
- Use PyInstaller's `xref-*.html` build artifact to inspect the import graph

**Phase to address:** Phase 3 (packaging). Always test on a clean machine.

---

### MODERATE: Large Bundle Size (~200+ MB) Due to Flutter Engine

**What goes wrong:** A minimal Flet app produces a `build/linux/` directory of ~200 MB because it bundles the entire Flutter engine runtime alongside Python. For a dictionary app this may surprise users.

**Why it happens:** Flet wraps Flutter, which bundles Skia/Impeller rendering engine. This is non-negotiable for Flet apps.

**Prevention:**
- Use `flet-desktop-light` (excludes media codecs) to reduce binary size
- Communicate the size expectation to users — AppImages at this size are normal for Electron/Flutter apps
- Do not add unnecessary Python dependencies (each adds to venv size)
- This is a known, accepted trade-off for Flet's cross-platform rendering capability

**Phase to address:** Phase 3 (packaging). Size is structural, not a bug — plan communication around it.

---

### MINOR: Font Rendering Differences Between Build and Target System

**What goes wrong:** Custom fonts or system fonts render differently (or fail to load) on the target system compared to the build machine because fonts are either missing from the AppImage or depend on system font paths.

**Prevention:**
- Bundle any custom fonts explicitly in the Flet app's assets directory
- Use Flet's font asset mechanism (`page.fonts`) rather than relying on system fonts
- Test on a distribution with a minimal font installation (e.g., a headless server with desktop added)

**Phase to address:** Phase 1 (GUI foundation). If custom fonts are used, verify asset bundling from the start.

---

### MINOR: Icon Not Appearing in AppImage

**What goes wrong:** The application icon is missing from the app launcher or taskbar when distributed as an AppImage.

**Why it happens:** AppImage requires a `.DirIcon` file and a properly structured `.desktop` file in the AppDir. `flet build linux` may not generate these correctly for all desktop environments.

**Prevention:**
- Provide an explicit icon via `flet build --icon path/to/icon.png`
- Verify the AppDir structure after building: ensure `AppRun`, `.desktop`, and `.DirIcon` are present
- Test icon display on the target desktop environment (GNOME/KDE) before release

**Phase to address:** Phase 3 (packaging).

---

## Performance Pitfalls

### CRITICAL: Full Fuzzy Scan of Entire Wordlist on Every Keypress

**What goes wrong:** Calling `rapidfuzz.process.extract(query, all_words)` where `all_words` is 100,000+ entries on every `on_change` event causes 100–500 ms latency per keypress, making live search feel broken.

**Why it happens:** Even with RapidFuzz's C++ backend, scanning 100K strings per keypress without cutoffs or pre-filtering is expensive enough to block perceived responsiveness.

**Prevention:**
- Always use `score_cutoff` (e.g., `score_cutoff=70`) to allow early termination in RapidFuzz
- Use `limit=10` to stop after finding the top 10 matches
- Pre-filter candidates: use a trie or prefix index to reduce the candidate set before fuzzy scoring
- Consider `rapidfuzz.process.cdist` for batch operations, but for interactive search prefer `extract` with cutoff
- For queries of 1–2 characters, do prefix match only; reserve fuzzy matching for queries of 3+ characters

**Phase to address:** Phase 2 (search integration). Performance must be validated before completing the feature.

---

### MODERATE: Slow Startup Due to Importing Heavy Libraries at Module Level

**What goes wrong:** Importing `nltk`, large word lists, or loading the SQLite database at module import time adds 1–3 seconds to startup before the window appears. Users think the app crashed.

**Why it happens:** Python's import system is synchronous. Heavy imports at the top of `main.py` block the process before Flet can show anything.

**Prevention:**
- Show the window first, then load data in an async `on_load` or post-window-open task
- Use lazy imports: import heavy modules only when first needed
- Load SQLite connection and pre-build any word index after the window is visible (show a "Loading..." state)
- For the word list used in fuzzy matching, load it once at startup into memory and cache it — do not reload on each search

**Phase to address:** Phase 1 (GUI foundation) / Phase 2 (data loading). Establish the lazy-load pattern early.

---

### MODERATE: SQLite Connection Re-Opened on Every Search Query

**What goes wrong:** Opening a new `sqlite3.connect()` inside the search handler on every keypress. SQLite connection setup has overhead; this adds 5–20 ms per query and also risks hitting OS file descriptor limits.

**Prevention:**
- Open the database connection once at app startup and keep it open
- Use a module-level or page-state connection object
- Use `check_same_thread=False` if the connection is accessed from async tasks (acceptable for single-writer read-heavy workloads)

**Phase to address:** Phase 2 (search integration).

---

### MINOR: Memory Growth from Accumulating Control Instances

**What goes wrong:** Each search creates new `ft.Text` / `ft.ListTile` controls that are appended but never freed. Over many searches, memory grows linearly.

**Prevention:**
- Reuse a fixed-size pool of result controls (e.g., always 10 ListTile instances, update their labels in place)
- Or: clear and rebuild the controls list but call `controls.clear()` before appending new ones

**Phase to address:** Phase 2 (search integration).

---

## uv + Build Tool Compatibility

### MODERATE: PyInstaller Does Not Auto-Detect uv's Python

**What goes wrong:** If the system has a matching Python version installed alongside uv's managed Python, PyInstaller may use the wrong interpreter, bundle the wrong site-packages, or fail to find shared libraries.

**Why it happens:** PyInstaller uses `sys.executable` to locate the interpreter and walks `sys.path` to find packages. When uv manages a hidden venv, the paths may not match PyInstaller's expectations unless explicitly activated.

**Prevention:**
- Always run PyInstaller through `uv run pyinstaller ...` (not a bare `pyinstaller` call)
- Or: `uv run python -m PyInstaller ...`
- Verify the build log shows the correct Python path and venv site-packages

**Sources:** [GitHub Discussion #9048](https://github.com/orgs/pyinstaller/discussions/9048)

---

### MODERATE: flet build Requires Flutter SDK — Not a uv Dependency

**What goes wrong:** `flet build linux` silently fails or produces errors if Flutter SDK is not installed at the system level. uv manages Python dependencies but cannot install Flutter.

**Why it happens:** Flet's build pipeline delegates to `flutter build` under the hood. Flutter SDK is a separate system-level install requirement.

**Warning signs:** `flet build linux` errors with "flutter not found" or similar.

**Prevention:**
- Install Flutter SDK separately and add it to PATH before attempting `flet build`
- Pin the Flutter version used for builds (Flutter updates can break Flet compatibility)
- Document the full build environment requirements: Python version + Flutter version + OS version

**Phase to address:** Phase 3 (packaging). Do not assume `uv install flet` is sufficient for packaging.

---

### MINOR: briefcase Is Not Compatible with uv's pyproject.toml Format

**What goes wrong:** briefcase (BeeWare) has its own `pyproject.toml` configuration schema under `[tool.briefcase]`. If the project was initialized with uv's pyproject.toml structure, briefcase may not recognize all fields, or dependency management conflicts with uv's lockfile approach.

**Prevention:**
- Do not mix briefcase with uv's project management
- If briefcase is used, treat it as a standalone build environment separate from the uv-managed development environment
- Given that `flet build` is the official Flet packaging path, prefer it over briefcase

**Phase to address:** Phase 3 (packaging). Decide on one tool; do not attempt to use both.

---

## Fuzzy Search UX Pitfalls

### CRITICAL: No Score Cutoff — Irrelevant Results Shown for Every Query

**What goes wrong:** With no `score_cutoff`, RapidFuzz returns matches for every word in the dictionary — even with scores of 20–40. A search for "cat" returns "caterpillar" but also "hat", "bat", "cast", "can", and hundreds more.

**Prevention:**
- Set a minimum score threshold (70–80 for `WRatio` / `partial_ratio`) to show only meaningfully similar words
- Use `score_cutoff` in `process.extract()` rather than post-filtering results
- For exact-prefix matches (query appears at start of word), show those first before fuzzy matches
- Progressive threshold: tighter cutoff for short queries (high false-positive risk), slightly looser for longer queries

**Phase to address:** Phase 2 (search integration). Tuning requires testing with real user queries.

---

### MODERATE: No Debounce — Every Keypress Triggers a Full Search

**What goes wrong:** `on_change` fires on every keystroke including backspace, modifier keys, and rapid typing. Triggering a full search on every event wastes CPU and makes the results flicker.

**Prevention:**
- Implement a 150–200 ms debounce: cancel the previous search task if a new keypress arrives within the window
- Pattern: store the current search task reference; on new keypress, cancel the old task with `task.cancel()`, create a new one
- `asyncio.sleep(0.15)` at the start of the search coroutine is the simplest approach for Flet's async model

**Phase to address:** Phase 2 (search integration).

---

### MODERATE: Showing Too Many Results Overwhelms the User

**What goes wrong:** Displaying 50+ fuzzy matches with no priority ordering. The user cannot find the intended word among noise.

**Why it happens:** Fuzzy matching returns scores for all candidates; without limiting and ranking, the raw list is not useful.

**Prevention:**
- Limit results to 5–10 items maximum (research consensus: 5–8 is optimal; beyond 10 users ignore the list)
- Rank by score descending; within the same score, rank by word frequency or alphabetically
- Exact match (if the typed word is in the dictionary) should always appear first regardless of score
- Prefix matches should appear before fuzzy matches in the ranked list

**Phase to address:** Phase 2 (search integration).

---

### MODERATE: No Feedback for Empty Results

**What goes wrong:** When no matches are found above the cutoff threshold, the results area is blank. The user does not know whether the app is still loading, crashed, or genuinely found nothing.

**Prevention:**
- Show an explicit "No matches found for [query]" message when the results list is empty
- Distinguish between "still searching" (debounce pending) and "search complete, nothing found"

**Phase to address:** Phase 2 (search integration).

---

### MINOR: Fuzzy Results Change Erratically During Typing

**What goes wrong:** Results list reshuffles completely on every keypress because score rankings change dramatically as the query grows. This creates a flickering, disorienting experience.

**Why it happens:** Fuzzy scoring with short queries is highly sensitive; adding one character changes which words score highest.

**Prevention:**
- Apply a minimum query length before enabling fuzzy search (e.g., require 3+ characters before showing fuzzy suggestions; for 1–2 characters, show prefix matches only)
- Consider animating list item transitions to reduce visual disruption

**Phase to address:** Phase 2 (search integration).

---

## Phase-Specific Warning Summary

| Phase | Topic | Likely Pitfall | Mitigation |
|-------|-------|---------------|------------|
| 1 — GUI Foundation | Async model | `threading.Thread` in built executable freezes app | Use `page.run_task()` and `asyncio.to_thread()` only |
| 1 — GUI Foundation | Window behavior | Wayland ignores position/always-on-top | Test on Wayland; use `page.window.center()` |
| 1 — Data Source | NLTK WordNet | Runtime download fails in bundled app | Use self-contained SQLite DB |
| 1 — Data Source | Wiktionary | DB too large (300–600 MB) | Use OPTED or curated 20–60 MB SQLite |
| 1 — Data Source | License | Bundling copyrighted dictionary data | Verify license before bundling |
| 2 — Search Logic | Performance | Full wordlist scan per keypress | Use `score_cutoff`, `limit`, and debounce |
| 2 — Search Logic | UX | Too many / too few results, wrong ranking | Cap at 8–10; rank exact > prefix > fuzzy |
| 2 — Search Logic | FTS5 confusion | Using FTS5 for spell correction | FTS5 for keyword search; RapidFuzz for typo correction |
| 3 — Packaging | AppImage | `flet build` produces folder, not `.AppImage` | Use `appimagetool` post-processing step |
| 3 — Packaging | glibc | App fails on older distros | Build on oldest supported distro (Ubuntu 20.04) |
| 3 — Packaging | uv + PyInstaller | Wrong Python selected | Run via `uv run pyinstaller` |
| 3 — Packaging | Flutter SDK | `flet build` requires separate Flutter install | Document and pre-install Flutter SDK |

---

## Sources

- [Flet Common Mistakes Guide](https://fletbuilder.com/flet-documents/flet-common-mistakes.html) — HIGH confidence (official-adjacent community resource)
- [GitHub Issue #5902: flet build freezes with threading](https://github.com/flet-dev/flet/issues/5902) — HIGH confidence (GitHub issue with confirmed repro)
- [GitHub Issue #3571: Unable to update page using Threading](https://github.com/flet-dev/flet/issues/3571) — HIGH confidence
- [Flet Async Apps Docs](https://flet.dev/docs/guides/python/async-apps/) — HIGH confidence (official docs)
- [Flet Linux Packaging](https://docs.flet.dev/publish/linux/) — HIGH confidence (official docs)
- [Flet Desktop Deployment DeepWiki](https://deepwiki.com/flet-dev/flet/5.4-android-and-desktop-deployment) — MEDIUM confidence (third-party aggregation of Flet source)
- [GitHub Issue #5009: flet packaging for linux](https://github.com/flet-dev/flet/issues/5009) — HIGH confidence (GitHub issue)
- [PyInstaller + uv Deep Dive (2025)](https://www.patb.fyi/resources/pyinstaller_deep_dive/) — MEDIUM confidence (community guide, 2025)
- [PyInstaller Discussion #9048: uv venv](https://github.com/orgs/pyinstaller/discussions/9048) — MEDIUM confidence
- [NLTK Issue #3308: wordnet not found](https://github.com/nltk/nltk/issues/3308) — HIGH confidence
- [RapidFuzz Process Docs](https://rapidfuzz.github.io/RapidFuzz/Usage/process.html) — HIGH confidence (official docs)
- [Baymard: Autocomplete UX Patterns](https://baymard.com/blog/autocomplete-design) — MEDIUM confidence (UX research)
- [Meilisearch: Fuzzy Search Guide](https://www.meilisearch.com/blog/fuzzy-search) — MEDIUM confidence
- [PyInstaller patb.fyi guide](https://www.patb.fyi/resources/pyinstaller_deep_dive/) — MEDIUM confidence
