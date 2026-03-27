# Dictor

## What This Is

Dictor is a small desktop dictionary application for Linux, inspired by GoldenDict. Users type a word — including misspelled ones — and instantly see fuzzy spelling suggestions and definitions pulled from an offline local dictionary. It runs as a compact, always-accessible form (like a calculator app) built with Python and the Flet GUI framework.

## Core Value

Instant offline word lookup with fuzzy spell correction — no internet, no friction.

## Requirements

### Validated

- [x] Offline local dictionary database bundled with the app (Validated in Phase 1: Data Foundation)
- [x] App starts in under 2 seconds on a modern Linux desktop (Validated in Phase 1: Data Foundation)
- [x] Fuzzy spell correction: show ranked list of close matches when input is misspelled (Validated in Phase 2: Search & Definition)
- [x] Definition display: show full definition for the selected/matched word (Validated in Phase 2: Search & Definition)
- [x] Flet-based GUI — compact form factor similar to a calculator app (Validated in Phase 3: GUI & UX)
- [x] Live search: results update as the user types (no submit button required) (Validated in Phase 3: GUI & UX)

### Active

- [ ] Correct spelling shown alongside or before definition
- [ ] AppImage packaging for Linux desktop distribution

### Out of Scope

- Online dictionary API — user explicitly chose offline-first
- Auto-correct (silently fixing spelling) — fuzzy suggestions preferred
- Multi-language support — English dictionary for v1
- Bookmarks / history — keep scope minimal
- Text-to-speech — not requested
- Mobile / Windows / macOS — Linux desktop only

## Context

- Project bootstrapped with `uv` and `pyproject.toml` (requires Python 3.13+)
- Entry point is `main.py` (minimal Flet app, async-only background loading)
- Offline dictionary is bundled as `src/assets/dictionary.db` (WordNet via `wn`), with `src/assets/wordlist.txt` for fast startup
- Core data access lives in `src/dictionary.py` (`DictionaryStore`)
- Build-time DB builder: `data/build_db.py`; runtime verifiers/bench: `scripts/verify_db.py`, `scripts/bench_startup.py`
- Fuzzy matching planned for Phase 2 (likely `rapidfuzz`)
- AppImage packaging planned for Phase 4 (tooling to be validated on Ubuntu 20.04)

Current UI state:
- Horizontal split Flet UI wired to `SearchSession` (stable suggestions panel + live definition preview)
- Theme persistence + window geometry persistence via shared preferences
- Ctrl+Shift+C copies the current definition as stable plain text

## Constraints

- **Tech stack**: Python 3.13+, Flet for GUI, uv for package management — not negotiable
- **Platform**: Linux desktop (AppImage target)
- **Offline**: No runtime internet dependency — dictionary must be bundled
- **Form factor**: Compact window, not a full-screen productivity app

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Offline dictionary | User chose local dict; internet not required | Use WordNet via `wn`; bundle SQLite DB + wordlist sidecar in `src/assets/` |
| Fuzzy suggestions over auto-correct | User preference; less surprising behavior | — Pending |
| AppImage distribution | Portable, no system install needed for Linux users | — Pending |
| Flet for GUI | User specified; Python-native, cross-platform capable | Minimal async-only smoke UI in Phase 1; full UX in Phase 3 |
| Async-only event model | Avoid packaging/runtime deadlocks from threads | Use `page.run_task()` + `asyncio.to_thread()`; avoid `threading.Thread` |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd:transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd:complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-03-27 after Phase 5 completion*
