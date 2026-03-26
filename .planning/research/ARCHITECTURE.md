# Architecture Research: Dictor

**Domain:** Offline desktop dictionary app (Python/Flet/Linux)
**Researched:** 2026-03-26
**Confidence:** HIGH (core patterns), MEDIUM (Flet-specific async debounce)

---

## Component Map

Dictor has four distinct layers. Each layer should be a separate Python module. Layers only communicate downward — the GUI never touches the database directly.

```
┌─────────────────────────────────────────────────────┐
│                    GUI Layer                        │
│  src/ui/  — Flet controls, layout, event wiring    │
│  TextField (on_change) → debounce → search call     │
└──────────────────┬──────────────────────────────────┘
                   │ calls
┌──────────────────▼──────────────────────────────────┐
│               Search Service                        │
│  src/search.py — orchestrates fuzzy + exact lookup  │
│  Accepts raw query string, returns ranked results   │
└──────────┬───────────────────────┬──────────────────┘
           │ fuzzy candidates      │ exact/prefix lookup
┌──────────▼──────────┐  ┌─────────▼──────────────────┐
│   Fuzzy Engine      │  │    Dictionary Store         │
│  src/fuzzy.py       │  │  src/dictionary.py          │
│  rapidfuzz wrapper  │  │  SQLite (stdlib sqlite3)    │
│  ranks candidates   │  │  + FTS5 virtual table       │
└─────────────────────┘  └─────────────────────────────┘
                                    │
                         ┌──────────▼──────────────────┐
                         │       Data File              │
                         │  src/assets/dictionary.db   │
                         │  SQLite file, bundled at     │
                         │  build time                  │
                         └─────────────────────────────┘
```

### Component Responsibilities

| Component | Module | Responsibility | Couples To |
|-----------|--------|---------------|------------|
| GUI Layer | `src/ui/app.py` | Layout, TextField, results list, definition panel | Search Service only |
| Search Service | `src/search.py` | Query orchestration, result ranking, cache | Dictionary Store + Fuzzy Engine |
| Fuzzy Engine | `src/fuzzy.py` | `rapidfuzz.process.extract` over in-memory wordlist | Nothing (pure function) |
| Dictionary Store | `src/dictionary.py` | SQLite open/query, FTS5 prefix search, definition fetch | `assets/dictionary.db` |
| Data File | `src/assets/dictionary.db` | Bundled offline word+definition database | Nothing |

### What Must Be Decoupled

- **GUI from data**: The Flet UI must never import `sqlite3` or `rapidfuzz` directly. All data access goes through the Search Service. This makes the GUI testable with a mock service.
- **Fuzzy engine from database**: Fuzzy matching operates on an in-memory Python list of words. It does not query SQLite. After fuzzy candidates are found, the Store fetches their definitions separately.
- **Search Service from Flet**: The Search Service is pure Python with no Flet imports. This makes it usable in tests and later CLI tools.

### What Can Be Coupled

- The Dictionary Store can hold the SQLite connection as instance state (single connection, single file, read-only).
- The Fuzzy Engine can hold the wordlist as module-level state loaded once at startup.
- The Search Service can couple tightly to both the Store and the Engine since it orchestrates them.

---

## Data Flow

A user keystroke flowing from input to rendered definition:

```
1. User types character in TextField
        │
        ▼
2. on_change fires → async handler called
        │
        ▼
3. Debounce: await asyncio.sleep(150ms)
   If new keystroke arrives, previous sleep is cancelled
   (cancel-and-restart pattern via asyncio.Task)
        │
        ▼
4. Search Service receives query string
        │
        ├──► FTS5 prefix query on SQLite (exact/prefix matches)
        │    Returns: [("word", "definition"), ...]
        │
        └──► Fuzzy Engine: rapidfuzz.process.extract(query, wordlist, limit=10)
             Operates on in-memory Python list
             Returns: [("word", score), ...]
        │
        ▼
5. Search Service merges results:
   - Exact prefix matches ranked first (score = 100)
   - Fuzzy matches ranked by similarity score
   - Deduplication by word key
        │
        ▼
6. GUI receives list of (word, score) tuples
   Updates suggestion ListView
        │
        ▼
7. User selects suggestion (or top result auto-selected)
        │
        ▼
8. Dictionary Store fetches full definition by exact word key
        │
        ▼
9. GUI renders definition in text panel
```

### State Model

The GUI holds two pieces of mutable state:
- `current_query: str` — the live text field value
- `selected_word: str | None` — the word whose definition is shown

Everything else is derived from these via the search pipeline.

---

## Dictionary Loading Strategy

Three viable approaches compared for a ~100k-word English dictionary:

### Option A: Full Wordlist In-Memory + SQLite for Definitions

- On startup: load all word strings (not definitions) into a Python `list[str]` — approximately 1-2 MB RAM for 100k words
- Fuzzy engine operates on this list — no I/O per query
- SQLite opened but only queried for definitions (after word is selected) and prefix search
- Startup: ~50-100ms to load wordlist into memory

**Verdict: Recommended.** Fuzzy matching over 100k words with rapidfuzz takes ~20-50ms — fast enough for 150ms debounce. Definitions are large (can be KB each) so SQLite lazy-loads them on demand.

### Option B: SQLite Only (FTS5 for Everything)

- No in-memory wordlist
- Every keystroke triggers an FTS5 query: `SELECT word FROM words WHERE word MATCH 'query*'`
- FTS5 prefix indexes deliver ~10-30ms on moderate datasets (confirmed by SQLite docs)
- Fuzzy matching would require SQLite extension (spellfix1) or custom virtual table — complex to bundle in AppImage

**Verdict: Acceptable for prefix/exact search, but cannot do true edit-distance fuzzy matching without spellfix1.** Use FTS5 for prefix matching only, not as fuzzy replacement.

### Option C: Full Dictionary In-Memory (Words + Definitions)

- Load entire `{word: definition}` dict into memory at startup
- No SQLite queries at all
- Memory: 50-200 MB depending on definition verbosity
- Startup: 500ms-2s depending on format

**Verdict: Avoid.** Memory cost is unpredictable across dictionary sources. Violates compact app spirit. Definitions from WordNet or Wiktionary can be large.

### Recommended: Hybrid A

```
Startup:
  1. Open SQLite connection (read-only, WAL mode)
  2. SELECT word FROM words  →  load into list[str] (wordlist only)
  3. Flet window opens

Per-query:
  - FTS5 prefix query: SELECT word FROM fts_words WHERE fts_words MATCH 'q*' LIMIT 20
  - Fuzzy: rapidfuzz.process.extract(q, wordlist, scorer=WRatio, limit=10, score_cutoff=60)
  - Merge and rank

On selection:
  - SELECT definition FROM words WHERE word = ? (single row fetch)
```

SQLite FTS5 requires Python's built-in `sqlite3` module (stdlib, no extra dependency). FTS5 is compiled into CPython's sqlite3 on all major Linux distributions. Confirm at startup with `SELECT fts5_tokenize()` or catch the `OperationalError` if missing (fallback to LIKE prefix query).

---

## Fuzzy Search Pipeline

### Where Matching Happens

Fuzzy matching happens **in the Search Service**, not in the GUI and not in the Dictionary Store. The Store is responsible only for exact lookups and FTS5 prefix search. The Fuzzy Engine is a stateless module called by the Service.

### Debounce Implementation

Flet is async-first. The canonical pattern for debounced search in a Flet async app uses `asyncio.Task` cancel-and-restart:

```python
# src/ui/app.py (pseudocode — structure only, not implementation)

_search_task: asyncio.Task | None = None

async def on_search_change(e):
    global _search_task
    if _search_task:
        _search_task.cancel()
    _search_task = asyncio.create_task(_delayed_search(e.control.value))

async def _delayed_search(query: str):
    await asyncio.sleep(0.15)   # 150ms debounce window
    results = search_service.query(query)
    # update UI controls
    page.update()
```

This pattern is idiomatic for Flet async apps. `asyncio.sleep` is non-blocking and does not freeze the Flet event loop. `time.sleep` must never be used in a Flet async event handler.

### Search Pipeline Detail

```
raw query (str)
    │
    ▼
Sanitize: strip, lowercase
    │
    ├── len < 2? → return empty results
    │
    ▼
FTS5 prefix query (SQLite, ~10-30ms)
    Returns: ["word1", "word2", ...]   (exact prefix matches)
    │
    ▼
Fuzzy extract (rapidfuzz, ~20-50ms for 100k words)
    scorer: fuzz.WRatio (handles abbreviations + misspellings)
    limit: 10 candidates
    score_cutoff: 60 (suppress irrelevant matches)
    Returns: [("word", score), ...]
    │
    ▼
Merge: prefix matches score=100, fuzzy by score
    Deduplicate by word key
    Final list: up to 15 candidates sorted by score desc
    │
    ▼
Return to GUI: list[tuple[str, int]]
```

### Performance Targets

| Operation | Target | Basis |
|-----------|--------|-------|
| Debounce delay | 150ms | Standard for live-search UX |
| FTS5 prefix query | <30ms | SQLite FTS5 with prefix index |
| Fuzzy extract 100k words | <50ms | rapidfuzz C++ backend |
| Total pipeline | <80ms | Well within 150ms debounce window |
| Definition fetch | <5ms | Single row SQLite lookup by primary key |

---

## Module Structure

Aligned with Flet's recommended project layout and AppImage packaging requirements. Flet's `flet build` wraps PyInstaller and expects `src/main.py` as the entry point.

```
dictor/
├── pyproject.toml               # uv/build config, dependencies
├── main.py                      # entry point: calls flet.app(target=ui.app.main)
│                                # kept at root for `flet build` compatibility
├── src/
│   ├── __init__.py
│   ├── ui/
│   │   ├── __init__.py
│   │   ├── app.py               # ft.app() setup, page config, root layout
│   │   ├── search_bar.py        # TextField + debounce handler
│   │   ├── results_list.py      # ListView of fuzzy suggestions
│   │   └── definition_panel.py  # Text area for selected word definition
│   ├── search.py                # SearchService: orchestrates fuzzy + store
│   ├── fuzzy.py                 # FuzzyEngine: rapidfuzz wrapper, wordlist holder
│   ├── dictionary.py            # DictionaryStore: SQLite connection + queries
│   └── assets/
│       └── dictionary.db        # Bundled SQLite file (built by data pipeline)
├── data/
│   └── build_db.py              # One-time script: source → dictionary.db
│                                # Not included in AppImage, run at dev time
└── tests/
    ├── test_search.py
    ├── test_fuzzy.py
    └── test_dictionary.py
```

### Key Module Notes

**`main.py` at root:** Flet build expects `main.py` at project root by default. Keep it thin — it only calls into `src/ui/app.py`. Do not put business logic here.

**`src/assets/dictionary.db`:** SQLite file checked into the repo (or generated as build artifact). Flet's `flet build` command bundles the `assets/` directory into the package automatically. Ensure the file path is resolved relative to the module using `importlib.resources` or `__file__` — not a hardcoded path — so it works both in development and inside an AppImage.

**`data/build_db.py`:** The script that converts the raw dictionary source (WordNet NLTK data, OPTED text files, or Wiktionary XML) into `dictionary.db`. This is a dev-only tool, not shipped with the app. Run once at dev time, commit the resulting `.db` file.

**`src/fuzzy.py`:** Loads wordlist at import time into a module-level `list[str]`. This is intentional — the wordlist is read-only and must be available before the first search request. Module-level state is acceptable here because it is immutable after loading.

### Path Resolution in AppImage

```python
# src/dictionary.py (pattern — not implementation)
import importlib.resources as pkg_resources

def _db_path() -> str:
    # Works in development, installed package, and AppImage
    ref = pkg_resources.files("src.assets").joinpath("dictionary.db")
    with pkg_resources.as_file(ref) as path:
        return str(path)
```

Alternatively, resolve relative to `__file__`:
```python
from pathlib import Path
DB_PATH = Path(__file__).parent / "assets" / "dictionary.db"
```

The `Path(__file__)` approach is simpler and works correctly inside PyInstaller bundles (which is what `flet build` uses). Prefer it over `importlib.resources` for this use case.

---

## Build Order

Ordered by dependency: components with no dependencies come first. The GUI is built last because it requires everything else to be testable first.

### Phase 1 — Data Foundation

**Goal:** Produce a working `dictionary.db` with schema and data.

1. Define SQLite schema: `words(word TEXT PRIMARY KEY, definition TEXT)` + FTS5 virtual table
2. Write `data/build_db.py` to ingest chosen dictionary source
3. Populate and verify the `.db` file
4. Write `DictionaryStore` with open, prefix query, and definition fetch methods
5. Unit test the Store in isolation

**Why first:** Everything depends on data. Building the Store before the GUI forces clean API design.

### Phase 2 — Search Layer

**Goal:** Working fuzzy + prefix search with no UI.

1. Implement `FuzzyEngine`: load wordlist, `rapidfuzz.process.extract` wrapper
2. Implement `SearchService`: merge FTS5 prefix results + fuzzy results, deduplicate
3. Tune debounce delay and score cutoff based on perf measurements
4. Unit test Service and Engine independently

**Why second:** The Search Service can be fully validated in the terminal before any Flet code is written. Performance problems discovered here are far cheaper to fix than after UI is integrated.

### Phase 3 — GUI Layer

**Goal:** Flet window that wires to the working search layer.

1. Scaffold Flet app: window size, compact layout, title bar
2. Implement `SearchBar` with `on_change` and async debounce
3. Implement `ResultsList` (ListView of suggestion rows)
4. Implement `DefinitionPanel` (selected word + definition text)
5. Wire GUI to `SearchService`
6. Manual integration testing

**Why third:** GUI is the thinnest layer — it only calls the already-tested service. Flet UI code is harder to unit test, so keeping it thin reduces testing surface.

### Phase 4 — Packaging

**Goal:** Distributable AppImage.

1. Configure `pyproject.toml` for `flet build` (entry point, assets, dependencies)
2. Run `flet build linux` and validate bundle
3. Test AppImage on a clean system (no Python installed)
4. Document build steps

**Why last:** Packaging issues surface only after the app works. Attempting to package early wastes time on incomplete code.

### Dependency Graph

```
dictionary.db
    └── DictionaryStore
            └── FuzzyEngine (independent, loads wordlist from Store)
                    └── SearchService (uses Store + FuzzyEngine)
                            └── GUI Layer (uses SearchService)
                                    └── AppImage packaging
```

---

## Sources

- [Flet Publishing Documentation](https://docs.flet.dev/publish/) — project structure, `flet build`, asset handling
- [Flet Async Apps](https://flet.dev/docs/getting-started/async-apps/) — `asyncio.sleep`, `page.run_task`, async event handlers
- [RapidFuzz Documentation](https://rapidfuzz.github.io/RapidFuzz/) — `process.extract`, scorer options, performance characteristics
- [SQLite FTS5 Extension](https://www.sqlite.org/fts5.html) — prefix indexes, 10-30ms query performance, tokenization
- [GoldenDict-ng Architecture](https://xiaoyifang.github.io/goldendict-ng/architecture/) — reference: index structure, lookup pipeline separation
- [SQLite Performance Tips](https://remusao.github.io/posts/few-tips-sqlite-perf.html) — WAL mode, connection reuse, in-memory vs disk tradeoffs
- [Flet Common Mistakes Guide](https://fletbuilder.com/flet-documents/flet-common-mistakes.html) — avoiding UI freeze in event handlers
