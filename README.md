# Dictor

An offline desktop dictionary for Linux. Type a word and get instant fuzzy-matched suggestions backed by [WordNet (OEWN 2025)](https://en-word.net/). No network required at runtime — the full lexicon is bundled as a local SQLite database.

Built with [Flet](https://flet.dev/) (Flutter/Dart) and [uv](https://docs.astral.sh/uv/).

---

## Features

- Fuzzy search across the full WordNet lexicon (rapidfuzz)
- Offline — all data bundled, zero network calls at runtime
- Packaged as a self-contained x86-64 AppImage

---

## Requirements

### Running the AppImage

- Linux x86-64
- No other dependencies — the AppImage is self-contained

### Development

- [uv](https://docs.astral.sh/uv/) (Astral)
- Python 3.13 (managed by uv)

### Building the AppImage

- Docker (any recent version)
- x86-64 host
- Internet access (downloads Ubuntu packages, Flutter, and appimagetool on first run)

---

## Quickstart (development)

```bash
# Install dependencies
uv sync

# Run the app
uv run python main.py

# Run tests
uv run pytest
```

---

## Building the AppImage

The AppImage is built inside a Docker container (Ubuntu 20.04) for broad Linux compatibility. The output is written to `dist/Dictor-x86_64.AppImage`.

```bash
bash scripts/build_appimage_ubuntu2004.sh
```

**First run** takes ~10–20 minutes — it downloads Ubuntu packages, installs Flutter 3.x, and compiles the app with AOT Dart compilation. Subsequent runs are faster because Docker layer caching reuses the base image.

### What the build does

1. Spins up an `ubuntu:20.04` Docker container with the repo mounted at `/work`
2. Installs system dependencies: `clang`, `llvm`, `lld`, `ninja-build`, `pkg-config`, `libgtk-3-dev`, `liblzma-dev`
3. Installs CMake ≥ 3.18 from [Kitware's APT repo](https://apt.kitware.com/) (Ubuntu 20.04 ships 3.16, which is too old)
4. Installs `uv` and Python 3.13
5. Runs `flet build linux` with AOT compilation (`--compile-app --compile-packages`)
6. Assembles an AppDir and packages it with [appimagetool](https://github.com/AppImage/AppImageKit)

### Environment overrides

| Variable | Default | Description |
|---|---|---|
| `DOCKER_BIN` | `docker` | Docker binary to use (e.g. `podman`) |
| `UBUNTU_IMAGE` | `ubuntu:20.04` | Base image for the build container |
| `APPIMAGE_TOOL_URL` | AppImageKit continuous release | URL for `appimagetool-x86_64.AppImage` |

Example using Podman:

```bash
DOCKER_BIN=podman bash scripts/build_appimage_ubuntu2004.sh
```

### Output

```
dist/Dictor-x86_64.AppImage   # ~170 MB, self-contained executable
```

Make it executable and run it:

```bash
chmod +x dist/Dictor-x86_64.AppImage
./dist/Dictor-x86_64.AppImage
```

---

## Project layout

```
main.py                     # Entry point (also exposes DICTOR_SMOKE mode)
pyproject.toml              # Project metadata and dependencies
src/
  dictionary.py             # SQLite dictionary access layer (offline)
  search_engine.py          # Fuzzy search via rapidfuzz
  search_session.py         # Debounced async search session
  definition.py             # Definition formatting
  ui/
    app.py                  # Flet UI — main window
    definition_text.py      # Rich text rendering for definitions
    prefs.py                # Persistent window state and theme prefs
  assets/
    dictionary.db           # Bundled WordNet SQLite database
    wordlist.txt            # Sorted word list for fast fuzzy matching
data/
  build_db.py               # One-time script to (re)build dictionary.db from WordNet
packaging/
  appimage/
    AppRun                  # AppImage entry point script
    dictor.desktop          # XDG desktop entry
    dictor.svg              # App icon
scripts/
  build_appimage_ubuntu2004.sh   # AppImage build script (Docker-based)
  verify_appimage_ubuntu2004.sh  # Post-build smoke test
tests/                      # pytest suite
```

---

## Rebuilding the dictionary

The bundled `src/assets/dictionary.db` was built from OEWN 2025. To rebuild it (requires network access):

```bash
uv run python data/build_db.py
```

Options:

```
--lexicon LEXICON     wn lexicon specifier (default: oewn:2025+)
--output PATH         output SQLite DB path (default: src/assets/dictionary.db)
--sample N            build only N lemmas for quick verification
--no-download         skip network download; error if lexicon not cached
```

---

## Dependencies

| Package | Role |
|---|---|
| `flet` | UI framework (Flutter-based) |
| `rapidfuzz` | Fast fuzzy string matching |
| `wn` | WordNet access (used at DB build time only) |

---

## License

See [LICENSE](LICENSE) if present, or consult individual dependency licenses.
