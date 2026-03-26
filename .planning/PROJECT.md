# Dictor

## What This Is

Dictor is a small desktop dictionary application for Linux, inspired by GoldenDict. Users type a word — including misspelled ones — and instantly see fuzzy spelling suggestions and definitions pulled from an offline local dictionary. It runs as a compact, always-accessible form (like a calculator app) built with Python and the Flet GUI framework.

## Core Value

Instant offline word lookup with fuzzy spell correction — no internet, no friction.

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] Offline local dictionary database bundled with the app
- [ ] Flet-based GUI — compact form factor similar to a calculator app
- [ ] Live search: results update as the user types (no submit button required)
- [ ] Fuzzy spell correction: show ranked list of close matches when input is misspelled
- [ ] Definition display: show full definition for the selected/matched word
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

- Project bootstrapped with `uv` and `pyproject.toml` (Python 3.13+)
- Entry point is `main.py` — currently a stub, ready to be replaced
- No external dependencies yet; Flet and a dictionary library need to be added
- Offline dictionary source to be researched — candidates include WordNet (NLTK), the `english-words` package, or bundled SQLite from Wiktionary/OPTED
- Fuzzy matching library candidates: `rapidfuzz`, `difflib` (stdlib), or `pyspellchecker`
- AppImage tooling candidates: `briefcase` (BeeWare), `pyinstaller` + `appimagetool`, or Flet's built-in packaging

## Constraints

- **Tech stack**: Python 3.13+, Flet for GUI, uv for package management — not negotiable
- **Platform**: Linux desktop (AppImage target)
- **Offline**: No runtime internet dependency — dictionary must be bundled
- **Form factor**: Compact window, not a full-screen productivity app

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Offline dictionary | User chose local dict; internet not required | — Pending |
| Fuzzy suggestions over auto-correct | User preference; less surprising behavior | — Pending |
| AppImage distribution | Portable, no system install needed for Linux users | — Pending |
| Flet for GUI | User specified; Python-native, cross-platform capable | — Pending |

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
*Last updated: 2026-03-26 after initialization*
