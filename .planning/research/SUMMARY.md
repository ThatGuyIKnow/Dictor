# Research Summary: Dictor

**Synthesized:** 2026-03-26
**Sources:** STACK.md, FEATURES.md, ARCHITECTURE.md, PITFALLS.md, PROJECT.md

---

## Recommended Stack

| Component | Choice | Rationale |
|-----------|--------|-----------|
| GUI framework | flet 0.82.2 | Project constraint; current stable; Flutter-backed native rendering on Linux |
| Dictionary data | `wn` 0.9.x + pre-built SQLite | Rich Princeton WordNet data (~35 MB), clean Python API, single file to bundle |
| Fuzzy matching | `rapidfuzz` 3.14.3 | C++ backend, MIT license; `process.extract()` returns ranked candidates in ~20-50ms over 100k words |
| Packaging | `flet build linux` + `appimagetool` | `flet build` is the official Flet path; produces a folder that appimagetool wraps into an AppImage |
| Package manager | uv (current) | Project constraint; `uv add` manages pyproject.toml automatically |
| Python runtime | CPython 3.13.x | Project constraint |

**Briefcase alternative:** Briefcase 0.4.1 produces a native AppImage in one step but requires maintaining a duplicate dependency list in `pyproject.toml` separate from uv's `[project.dependencies]`. Prefer `flet build` + appimagetool to stay in the Flet-native path; fall back to briefcase only if `flet build` proves incompatible.

**What not to use:** NLTK (runtime download breaks AppImage), PyDictionary (requires internet), difflib (too slow at 100k words), Wiktionary dump (300-600 MB uncompressed), `flet pack` (deprecated).

---

## Table Stakes Features

Must ship in v1. Absence makes the app feel broken.

- Live-as-you-type search — results update on each keystroke, no submit button
- Fuzzy spelling suggestions — ranked list of close matches when exact lookup fails
- Correct spelling shown prominently — headword displayed before or alongside definition
- Definition display — headword, part of speech, numbered senses, example sentences
- Multiple senses per word — WordNet structures this natively; do not truncate to first sense only
- Keyboard-first navigation — Down arrow into suggestions list, Enter to select, Escape to clear, cursor starts in search field on launch
- Instant startup — window open in under 2 seconds; no splash screen; no visible loading before the search field appears

**Phase 2 polish (not blockers):** Synonyms and antonyms, highlighted matched substring in suggestions, persistent window position, dark mode toggle.

**Defer indefinitely:** Bookmarks, history, word of the day, TTS, online lookup, multi-dictionary support, settings panel with more than 5 options.

---

## Architecture in One Page

### Component Map

```
┌──────────────────────────────────────────────────────┐
│  GUI Layer  (src/ui/)                                │
│  app.py · search_bar.py · results_list.py            │
│  definition_panel.py                                 │
│  TextField on_change → asyncio debounce (150ms)      │
└─────────────────────┬────────────────────────────────┘
                      │ calls (no Flet imports below)
┌─────────────────────▼────────────────────────────────┐
│  Search Service  (src/search.py)                     │
│  Accepts raw query string                            │
│  Merges FTS5 prefix results + fuzzy candidates       │
│  Returns ranked list[tuple[str, int]]                │
└──────────┬──────────────────────┬────────────────────┘
           │                      │
┌──────────▼──────────┐  ┌────────▼───────────────────┐
│  Fuzzy Engine       │  │  Dictionary Store           │
│  src/fuzzy.py       │  │  src/dictionary.py          │
│  rapidfuzz wrapper  │  │  sqlite3 (stdlib)           │
│  in-memory wordlist │  │  FTS5 prefix search         │
│  (loaded once)      │  │  + definition fetch         │
└─────────────────────┘  └────────────┬───────────────┘
                                       │
                              ┌────────▼───────────────┐
                              │  src/assets/            │
                              │  dictionary.db          │
                              │  (bundled at build time)│
                              └────────────────────────┘
```

### Data Flow (keystroke to definition)

1. User types → `TextField.on_change` fires
2. Async debounce: `asyncio.sleep(0.15)` — previous task cancelled if new keystroke arrives
3. Query sanitized: strip, lowercase, skip if `len < 2`
4. FTS5 prefix query on SQLite (~10-30ms) — exact/prefix matches
5. `rapidfuzz.process.extract(query, wordlist, scorer=WRatio, limit=10, score_cutoff=70)` over in-memory list (~20-50ms)
6. Search Service merges: prefix matches score=100, fuzzy by score; deduplicate; cap at 10-15 results
7. GUI updates `results_list.controls` in place, calls `results_list.update()`
8. User selects word (or top result auto-highlighted) → single SQLite row fetch (<5ms)
9. Definition panel renders: headword, POS, senses, examples, synonyms

### Loading Strategy

- **Startup:** Open SQLite read-only (WAL mode), `SELECT word FROM words` → load into `list[str]` (~1-2 MB RAM, ~50-100ms). Show window first, load data in async post-open task.
- **Per query:** FTS5 prefix + rapidfuzz over in-memory wordlist. Never re-open the connection.
- **On selection:** Single `SELECT definition FROM words WHERE word = ?`.

### Build Order (data → search → GUI → packaging)

1. **Data foundation** — SQLite schema + `data/build_db.py` + `DictionaryStore` + unit tests
2. **Search layer** — `FuzzyEngine` + `SearchService` + merge logic + unit tests (no Flet yet)
3. **GUI layer** — Flet window, layout, async debounce wiring, integration with SearchService
4. **Packaging** — `flet build linux` + appimagetool wrapping + clean-system test

### File Layout

```
dictor/
├── pyproject.toml
├── main.py                      # thin entry point → src/ui/app.py
├── src/
│   ├── ui/
│   │   ├── app.py               # page config, root layout
│   │   ├── search_bar.py        # TextField + debounce
│   │   ├── results_list.py      # ListView of suggestions
│   │   └── definition_panel.py  # definition text area
│   ├── search.py                # SearchService
│   ├── fuzzy.py                 # FuzzyEngine (module-level wordlist)
│   ├── dictionary.py            # DictionaryStore
│   └── assets/
│       └── dictionary.db        # bundled SQLite
├── data/
│   └── build_db.py              # dev-only: source → dictionary.db
└── tests/
```

---

## Top 5 Pitfalls to Avoid

**1. `threading.Thread` in built executables freezes the app**
Works fine with `flet run` but causes `ft.app()` to hang indefinitely after `flet build linux` — use `page.run_task()` and `asyncio.to_thread()` exclusively, and establish this async-only model before writing any background search logic.

**2. Missing `page.update()` after control mutations**
Flet does not auto-render; every mutation cycle must end with `page.update()` or a targeted `control.update()` — use `results_list.update()` not `page.update()` inside the search loop to avoid full-page render churn.

**3. No `score_cutoff` in rapidfuzz produces irrelevant results for every query**
Without a minimum threshold, `process.extract` returns matches for every word in the dictionary at any score — set `score_cutoff=70` (or tighter for short queries) and `limit=10` from day one, and reserve fuzzy matching for queries of 3+ characters.

**4. NLTK WordNet runtime download breaks inside AppImage**
NLTK's `nltk.download('wordnet')` writes to `~/nltk_data`, which does not exist in a portable AppImage environment — use the `wn` package instead and pre-build the SQLite file at dev time, or bundle a self-contained OPTED SQLite directly.

**5. glibc version mismatch — AppImage built on new Ubuntu silently fails on older distros**
A binary compiled against glibc 2.39 (Ubuntu 24.04) will not run on Ubuntu 20.04 (glibc 2.31) — build the AppImage on the oldest supported distribution (Ubuntu 20.04 in Docker) to maximize portability.

---

## Open Questions

These are unresolved decisions that require validation during implementation, not before.

1. **wn SQLite bundling workflow** — Pre-populating the `wn` SQLite cache during the build step requires a custom build hook or a pre-committed `.db` file. The approach (build hook vs. commit the artifact) needs prototyping. Fallback: bundle a pre-built OPTED SQLite that requires no Python integration.

2. **flet build + AppImage gap** — `flet build linux` produces a folder tree, not an AppImage. Whether `appimagetool` wraps it cleanly without additional system library dependencies (libGL, libEGL) needs verification on a clean Ubuntu 20.04 environment.

3. **Flet window sizing reliability** — Open upstream Flet bugs (#5988, #1651) as of early 2026 report that `page.window.width/height` is not reliably respected before content loads. The min/max lock workaround (`page.window.min_width = page.window.max_width = 420`) is documented but must be verified on the target Ubuntu version.

4. **FTS5 availability** — FTS5 is compiled into CPython's sqlite3 on all major Linux distros but should be verified at startup and a `LIKE` prefix query fallback planned if missing.

5. **Flet `SearchBar` control fit** — Flet ships a built-in `SearchBar` control with a styled suggestion list. Whether it fits Dictor's compact layout or a plain `TextField` plus custom `ListView` is preferable should be evaluated in Phase 3 before building custom components.

---

## Key Decisions Already Made

| Decision | Outcome | Source |
|----------|---------|--------|
| Offline dictionary — no runtime internet | Hard requirement; all data bundled | PROJECT.md |
| Fuzzy suggestions, not silent autocorrect | User preference; show candidates, let user choose | PROJECT.md |
| AppImage distribution target | Portable; no system install needed | PROJECT.md |
| Flet for GUI | Non-negotiable project constraint | PROJECT.md |
| uv for package management | Non-negotiable project constraint | PROJECT.md |
| Python 3.13 | Non-negotiable project constraint | PROJECT.md |
| `rapidfuzz` over difflib / pyspellchecker | C++ backend handles 100k-word corpus at interactive speed; difflib is too slow | STACK.md |
| `wn` package over NLTK for WordNet access | NLTK corpus download is hostile to AppImage bundling; `wn` produces a single SQLite artifact | STACK.md |
| In-memory wordlist for fuzzy matching | Load all word strings (~1-2 MB) at startup; definitions fetched on-demand from SQLite | ARCHITECTURE.md |
| Async-first event model | `time.sleep()` and `threading.Thread` must never appear in Flet event handlers | PITFALLS.md |
| Cap fuzzy results at 8-10 items | Research consensus: more than 10 results are ignored; fewer than 5 are unhelpful | FEATURES.md |
| No bookmarks, history, TTS, or multi-dict | Explicitly out of scope per PROJECT.md; confirmed by anti-features analysis | FEATURES.md |
| Build on Ubuntu 20.04 for AppImage | Required to target glibc 2.31 and avoid forward-compatibility failures on older distros | PITFALLS.md |
