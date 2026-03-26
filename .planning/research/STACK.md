# Stack Research: Dictor

**Project:** Offline desktop dictionary app (Python/Flet/Linux)
**Researched:** 2026-03-26
**Overall confidence:** MEDIUM-HIGH

---

## Recommended Stack

| Component | Choice | Version | Rationale | Confidence |
|-----------|--------|---------|-----------|------------|
| GUI framework | flet | 0.82.2 | Project constraint; current stable; Flutter-backed rendering | HIGH |
| Dictionary data | WordNet via `wn` package | wn 0.9.x | Rich definitions, synsets, POS tags; permissive license; ~35 MB uncompressed; no runtime download needed if pre-bundled | MEDIUM |
| Fuzzy matching | rapidfuzz | 3.14.3 | C++ backend, MIT license, ~2-4 MB wheel, `process.extract()` returns ranked candidates directly; best fit for live search | HIGH |
| AppImage packaging | briefcase (BeeWare) | 0.4.1 | Only Python-native tool with first-class AppImage output; works from pyproject.toml; no manual appimagetool wrangling | MEDIUM |
| Package manager | uv | current | Project constraint; `uv add` writes to pyproject.toml automatically | HIGH |
| Python runtime | CPython 3.13 | 3.13.x | Project constraint | HIGH |

---

## Dictionary Data Source

### Options Evaluated

#### 1. WordNet via NLTK (`nltk` + `nltk.download('wordnet')`)

- **Size:** ~10.3 MB compressed / ~34.7 MB uncompressed (wordnet corpus only)
- **License:** WordNet license — permissive, allows commercial use with attribution
- **Content:** 117,798 synsets, definitions, examples, lemmas, POS tags, semantic relations (hypernyms, hyponyms etc.)
- **API:** Requires downloading corpus at runtime unless manually pre-bundled; corpus download step is awkward in a packaged app
- **Verdict:** Rich data but NLTK is heavyweight (the `nltk` package itself is 500+ KB). The corpus must be placed in `nltk_data/` which complicates AppImage bundling.

#### 2. WordNet via `wn` package (standalone)

- **PyPI package:** `wn` — standalone WordNet library, not part of NLTK
- **Size:** The `wn` package downloads WordNet data on first run into a local SQLite cache (`~/.local/share/wn/`)
- **License:** MIT (package); WordNet license (data)
- **Content:** Same Princeton WordNet data as NLTK, accessed via clean Python API
- **API:** `wn.synsets('dog')`, `syn.definition()`, `syn.lemmas()` — cleaner than NLTK
- **Bundling:** Requires pre-populating the wn database during the build step (can be done in a build hook), then bundling the SQLite file with the app
- **Verdict:** Better than NLTK for a packaged app. The SQLite file is a single artifact to bundle. MEDIUM confidence on bundling workflow — needs verification during implementation phase.

#### 3. `english-words` package

- **Size:** ~8.2 MB
- **License:** MIT
- **Content:** Word *lists only* — no definitions. Combines GCIDE and web2 word lists (~170,000 words)
- **Verdict:** NOT SUITABLE. No definitions. Useful only as a spelling word list, not a dictionary.

#### 4. OPTED/SQLite dumps (eddydn/DictionaryDatabase or similar)

- **Source:** Conversion of 1913 Webster's Unabridged (public domain)
- **Size:** Varies; typically 10-30 MB as SQLite
- **License:** Public domain
- **Content:** ~176,000 entries with definitions — but based on 1913 edition (no modern vocabulary: "smartphone", "internet", etc.)
- **Verdict:** Acceptable for classical vocabulary but poor coverage of contemporary English. Maintenance concern: no active project maintains this for Python apps.

#### 5. PyDictionary

- **PyPI status:** The `PyDictionary` package at PyPI makes HTTP requests to online APIs — it is NOT offline. The offline fork `pydictionary` (aditeyabaral) wraps WordNet + Enchant.
- **Verdict:** NOT SUITABLE. Online dependency violates core requirement.

#### 6. Wiktionary dumps via `pyglossary`

- **Approach:** Download Wiktionary XML dump, convert to SQLite using pyglossary
- **Size:** Full English Wiktionary dump is ~22 GB XML (compressed ~2 GB); converted SQLite is hundreds of MB
- **License:** CC-BY-SA
- **Verdict:** NOT SUITABLE for bundling. Way too large. Also requires a pre-processing pipeline, not a simple `pip install`.

### Recommendation: `wn` package with pre-bundled WordNet SQLite

Use the `wn` Python package to access WordNet. During the build process, pre-populate the wn SQLite database and bundle it with the AppImage. This gives:
- ~35 MB of rich dictionary data
- Clean Python API
- No runtime internet access
- Single SQLite file as the bundle artifact

**Word list for fuzzy matching:** Extract the full word list from the wn database (all lemma strings) into a flat list at app startup. This feeds directly into rapidfuzz for spell suggestion.

**Fallback if wn bundling proves complex:** Use the `english-words` package as the *word list* for fuzzy matching only, and ship a separate bundled OPTED SQLite for definitions. This separates concerns at the cost of two data sources.

---

## Fuzzy Matching

### Options Evaluated

#### 1. `rapidfuzz` (RECOMMENDED)

- **Version:** 3.14.3 (released Nov 2025)
- **Python support:** 3.10–3.14
- **Backend:** C++ (Cython bindings), pre-built wheels
- **Wheel size:** ~0.8–4.3 MB depending on platform; Linux x86_64 wheel ~2 MB
- **License:** MIT
- **API fit:** `process.extract(query, word_list, scorer=fuzz.WRatio, limit=5)` returns a ranked list of `(word, score, index)` tuples — exactly what live search needs
- **Speed:** Processes millions of string comparisons per second; handles a 100k-word corpus in real time
- **Use case in Dictor:** On each keystroke, query the full word list (~100k entries from WordNet). rapidfuzz handles this within a few hundred milliseconds even without debouncing.

#### 2. `symspellpy`

- **Version:** 6.9.0 (released Mar 2025)
- **Size:** 2.6 MB wheel; includes `frequency_dictionary_en_82_765.txt` (82,765 words with frequency counts)
- **Algorithm:** Symmetric Delete — extremely fast for edit-distance-based suggestions, claims 1M words/second correction speed
- **Limitation:** Bundled frequency dictionary has only 82,765 entries. WordNet has ~147,000 lemmas. You'd need to load a custom frequency list, which partially negates the convenience advantage.
- **Best for:** Spell correction in text pipelines (autocorrect-style). Less suited for "suggest ranked candidates while typing" UX.
- **Verdict:** Good for pure spell-correct use case, but Dictor wants fuzzy *suggestions* ranked by similarity, not a single best correction. rapidfuzz is a better fit.

#### 3. `difflib` (stdlib)

- **Version:** stdlib, no install needed
- **Speed:** Pure Python, significantly slower than rapidfuzz on large word lists
- **API:** `difflib.get_close_matches(word, word_list, n=5, cutoff=0.6)` — simple and works
- **Verdict:** Viable for a small word list, but with 100k+ words, will produce noticeable lag on keystrokes. Acceptable only if word list is pre-filtered to a subset. NOT RECOMMENDED for production — use rapidfuzz.

#### 4. `pyspellchecker`

- **Version:** 0.8.x (check PyPI for current)
- **Algorithm:** Levenshtein distance with word frequency weighting
- **Dictionary:** Ships English frequency list (~82k words)
- **Limitation:** Designed for single-word spell checking (returns one "best" correction), not ranked candidate lists. Limited word coverage compared to WordNet.
- **Verdict:** Wrong tool for this use case. Use rapidfuzz.

### Recommendation: `rapidfuzz`

For Dictor's live-search fuzzy suggestion use case, rapidfuzz is the clear choice. Extract all lemma strings from the wn word list at startup into a Python list. On each `on_change` event, call:

```python
from rapidfuzz import process, fuzz

suggestions = process.extract(
    query,
    word_list,
    scorer=fuzz.WRatio,
    limit=10,
    score_cutoff=60
)
# Returns list of (word, score, index) tuples, sorted by score desc
```

For short queries (<3 characters), skip fuzzy search and return empty or an exact prefix match instead to avoid noise.

---

## GUI Framework

### Flet

- **Current stable version:** 0.82.2 (released March 10, 2026) — HIGH confidence (verified PyPI)
- **Python requirement:** >=3.10 (Python 3.13 is supported)
- **Rendering backend:** Flutter (Dart/Skia) — native window, not a web view
- **Desktop support:** Linux (Ubuntu 20.04+, Debian 10+), Windows, macOS

### Compact Window Setup

Flet uses `page.window` (introduced in ~v0.21, replacing deprecated `page.window_*` flat properties) to control window dimensions.

Known pattern for a fixed compact window (420x580 px calculator-style):

```python
import flet as ft

def main(page: ft.Page):
    page.title = "Dictor"
    page.window.width = 420
    page.window.height = 580
    page.window.min_width = 420
    page.window.max_width = 420
    page.window.min_height = 580
    page.window.max_height = 580
    page.window.resizable = False
    page.update()
```

**Known issue:** As of early 2026 there are open GitHub issues (flet-dev/flet#5988, #1651) where window size is not respected reliably if set before content loads. The workaround is to also set `min`/`max` values equal to the target size to lock the window. Flag this for verification during implementation.

### Live Search Pattern

Use `TextField.on_change` callback. For a 100k word list, rapidfuzz is fast enough to search synchronously on each keystroke without debouncing. However, adding a 150 ms debounce via `threading.Timer` is best practice to avoid redundant searches during rapid typing:

```python
import threading

_debounce_timer = None

def on_search_change(e):
    global _debounce_timer
    if _debounce_timer:
        _debounce_timer.cancel()
    _debounce_timer = threading.Timer(0.15, perform_search, args=[e.control.value])
    _debounce_timer.start()
```

Flet also has a `SearchBar` control (docs.flet.dev/controls/searchbar/) which provides a styled search input with suggestions list built in — evaluate whether this fits the design before using a plain `TextField`.

---

## Packaging

### Options Evaluated

#### 1. `flet build linux` (RECOMMENDED with caveats)

- **What it produces:** A native binary executable with shared libraries in `build/linux/`
- **How it works:** Uses Flutter SDK to embed the Python runtime and all Python dependencies directly into the binary — no separate Python interpreter needed on the target machine
- **Requirements:** Flutter SDK must be installed on the build machine (adds significant build setup overhead ~1.5 GB)
- **Output format:** NOT an AppImage out of the box. Produces a directory tree (binary + shared libs + data). You would need a subsequent step to wrap this in appimagetool to create an AppImage.
- **uv compatibility:** flet build uses its own dependency resolution; it reads from pyproject.toml but manages a separate virtual environment during build. Interaction with uv lockfile is unclear — MEDIUM confidence, needs testing.
- **Advantage:** Produces the smallest, fastest runtime (Flutter/native, no Python overhead in the outer shell)

#### 2. `briefcase build linux appimage` (RECOMMENDED — cleaner AppImage path)

- **Version:** 0.4.1 (released March 9, 2026) — HIGH confidence (verified PyPI)
- **What it produces:** A genuine AppImage file that bundles Python + all dependencies
- **How it works:** Uses manylinux Docker containers to build a portable binary; wraps output in AppImage format natively
- **uv compatibility:** Known friction point. Briefcase manages its own internal pip-based dependency resolution. It reads `[tool.briefcase]` section in pyproject.toml, which is separate from `[project.dependencies]`. You must duplicate dependency lists. An open uv GitHub issue (#6604) documents this conflict — as of Aug 2024, unresolved. Workaround: treat briefcase configuration as a separate build-time concern and maintain both `[project.dependencies]` (for uv) and `[tool.briefcase.app.dictor]` requires list (for briefcase).
- **Advantage:** Native AppImage output, no manual appimagetool step

#### 3. `flet pack` (legacy, PyInstaller-based)

- **Status:** Deprecated in favor of `flet build`; uses PyInstaller under the hood
- **Output:** Standalone binary (one-file or one-dir). NOT AppImage natively.
- **Verdict:** Skip. Superseded by `flet build`.

#### 4. PyInstaller + appimagetool (manual)

- **PyInstaller version:** 6.x (supports Python 3.8–3.14, confirmed 3.13 compatible)
- **Workflow:** `pyinstaller main.py --onefile` → produces `dist/dictor` binary → wrap with `appimagetool` or `linuxdeploy`
- **Complexity:** High. Requires manually setting up AppDir structure, `.desktop` file, icon, then running appimagetool. Brittle across glibc versions.
- **Verdict:** Works but requires significant manual plumbing. Use briefcase instead.

#### 5. Nuitka

- **What it does:** Compiles Python to C, then to native binary
- **AppImage:** Not natively; needs same wrapping step as PyInstaller
- **Build time:** Very long compile times
- **Verdict:** Overkill for this app. Performance gain is unnecessary when rapidfuzz already handles the hot path in C++.

### Recommendation: Two-phase approach

**Phase 1 (development/testing):** Use `flet run` for local development (no packaging needed).

**Phase 2 (distribution):** Use `briefcase build linux appimage`. Accept that briefcase requires maintaining a parallel dependency list in `pyproject.toml`. This is a one-time setup cost for a genuine AppImage artifact.

**If briefcase proves incompatible with flet:** Fall back to `flet build linux` + manual appimagetool step. Flag this as a packaging risk in PITFALLS.

---

## uv Integration

### Current State

The project has a minimal `pyproject.toml`:

```toml
[project]
name = "dictor"
version = "0.1.0"
description = "Add your description here"
readme = "README.md"
requires-python = ">=3.13"
dependencies = []
```

### Adding Runtime Dependencies

```bash
uv add flet
uv add rapidfuzz
uv add wn
```

This updates `pyproject.toml` `[project.dependencies]` and `uv.lock` automatically.

### Adding Dev/Build Dependencies

```bash
uv add --dev briefcase
```

### Target pyproject.toml shape

```toml
[project]
name = "dictor"
version = "0.1.0"
description = "Offline desktop dictionary with fuzzy spell correction"
readme = "README.md"
requires-python = ">=3.13"
dependencies = [
    "flet>=0.82.2",
    "rapidfuzz>=3.14.3",
    "wn>=0.9",
]

[project.scripts]
dictor = "main:main"

[dependency-groups]
dev = [
    "briefcase>=0.4.1",
]

# Briefcase packaging config (maintained separately from uv deps)
[tool.briefcase]
project_name = "Dictor"
bundle = "com.dictor"
version = "0.1.0"
url = "https://github.com/user/dictor"
license = "MIT"
author = "Your Name"

[tool.briefcase.app.dictor]
formal_name = "Dictor"
description = "Offline desktop dictionary"
sources = ["main"]
requires = [
    "flet>=0.82.2",
    "rapidfuzz>=3.14.3",
    "wn>=0.9",
]

[tool.briefcase.app.dictor.linux.appimage]
manylinux = "manylinux2014"
```

### Workflow commands

```bash
# Development
uv run main.py          # run in uv-managed venv
uv run flet run main.py # run with Flet hot-reload dev server

# Packaging (run inside uv-managed venv)
uv run briefcase build linux appimage
uv run briefcase run linux appimage     # test the built AppImage
```

### uv + briefcase compatibility note

briefcase 0.4.1 uses pip internally for its own build environment — it does NOT use uv for resolving the app bundle's dependencies even when invoked via `uv run`. The `[project.dependencies]` list is for uv's venv; the `[tool.briefcase.app.dictor].requires` list is what gets bundled into the AppImage. Keep them in sync manually. LOW confidence that future briefcase versions will integrate uv natively (upstream issue open but unresolved as of writing).

---

## What NOT to Use

| Library/Tool | Reason to Avoid |
|---|---|
| `PyDictionary` (PyPI) | Makes HTTP requests — violates offline requirement |
| `english-words` | Word lists only, no definitions |
| `difflib.get_close_matches` | Pure Python, too slow for 100k word list on keystrokes |
| `pyspellchecker` | Returns single best-correction, not ranked candidates; limited word coverage |
| Wiktionary dump | Hundreds of MB uncompressed; requires complex pre-processing pipeline |
| OPTED/1913 Webster | 1913 vocabulary only; no modern words; no active Python integration |
| `flet pack` | Deprecated; superseded by `flet build` |
| Nuitka | Compile time cost not justified; no AppImage output natively |
| NLTK (full) | 1.5 GB all-data; even wordnet-only download is awkward to pre-bundle in AppImage |

---

## Open Questions / Risks

1. **wn bundling workflow:** Pre-populating the wn SQLite cache during `briefcase build` requires a custom build hook. This is feasible but needs prototyping. If complex, fallback is bundling a pre-built SQLite file directly.

2. **flet + briefcase compatibility:** Flet uses Flutter-based rendering which may have native library dependencies (libGL, libEGL, etc.) that briefcase's manylinux container does not include by default. May need `system_requires` entries in briefcase config. Flag as high-risk for packaging phase.

3. **flet window sizing reliability:** Open upstream bugs as of early 2026. The min/max lock workaround is known but should be verified on the target Ubuntu version during implementation.

4. **Flutter SDK requirement for flet build:** If briefcase path fails, `flet build linux` requires Flutter SDK (~1.5 GB) installed on the CI/build machine. This is acceptable but should be documented.

---

## Sources

- Flet PyPI: https://pypi.org/project/flet/ (verified 0.82.2, March 2026)
- Flet Linux packaging: https://docs.flet.dev/publish/linux/
- Flet flet-pack docs: https://docs.flet.dev/cli/flet-pack/
- RapidFuzz PyPI: https://pypi.org/project/RapidFuzz/ (verified 3.14.3)
- RapidFuzz GitHub: https://github.com/rapidfuzz/RapidFuzz
- symspellpy PyPI: https://pypi.org/project/symspellpy/ (verified 6.9.0, March 2025)
- symspellpy docs: https://symspellpy.readthedocs.io/
- NLTK WordNet data sizes: https://www.nltk.org/nltk_data/ (verified ~10.3 MB compressed)
- WordNet license: https://wordnet.princeton.edu/license-and-commercial-use
- wn PyPI: https://pypi.org/project/wn/
- english-words PyPI: https://pypi.org/project/english-words/
- Briefcase PyPI: https://pypi.org/project/briefcase/ (verified 0.4.1, March 2026)
- Briefcase AppImage docs: https://briefcase.beeware.org/en/stable/reference/platforms/linux/appimage/
- uv + briefcase compatibility issue: https://github.com/astral-sh/uv/issues/6604
- uv dependency management: https://docs.astral.sh/uv/concepts/projects/dependencies/
- AppImage packaging for Python (AppImageKit wiki): https://github.com/AppImage/AppImageKit/wiki/Bundling-Python-apps
- Flet window sizing issues: https://github.com/flet-dev/flet/issues/5988
- Flet SearchBar control: https://flet.dev/docs/controls/searchbar/
- flet discussions live search: https://github.com/flet-dev/flet/discussions/965
