# Roadmap: Dictor

## Overview

Dictor is built data-first. Phase 1 establishes the offline dictionary database and verifies it bundles correctly. Phase 2 builds the search and definition logic entirely without a GUI, so it can be unit-tested in isolation. Phase 3 wires that logic into a Flet window using async-only event handling and delivers the full user experience. Phase 4 isolates the highest-risk work — AppImage packaging and clean-system validation — so it does not block or pollute earlier phases.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Data Foundation** - Offline dictionary database built, bundled, and accessible with sub-2s startup verified (completed 2026-03-26)
- [x] **Phase 2: Search & Definition** - Fuzzy search and full definition retrieval working with unit tests, no GUI dependency
- [x] **Phase 3: GUI & UX** - Flet window delivers the complete user experience with keyboard nav, dark mode, and UX polish (completed 2026-03-26)
- [ ] **Phase 4: AppImage Packaging** - Self-contained AppImage runs on a clean Linux system without installation
- [x] **Phase 5: Nice UI/UX Polish** - Horizontal 1/3-2/3 layout, dedicated suggestions panel, and live top-recommendation auto-preview (completed 2026-03-27)

## Phase Details

### Phase 1: Data Foundation
**Goal**: The offline dictionary database exists, is queryable, and the app starts in under 2 seconds
**Depends on**: Nothing (first phase)
**Requirements**: DATA-01, DATA-02
**Success Criteria** (what must be TRUE):
  1. Running `build_db.py` produces a `dictionary.db` SQLite file containing all WordNet entries via the `wn` package
  2. `DictionaryStore` can look up a word and return its definition data without any network call
  3. The app window appears and the search field is interactive within 2 seconds of launch on a modern Linux desktop
  4. The wordlist can be loaded into memory at startup in under 200ms (basis for fuzzy engine performance)
**Plans**: TBD

### Phase 2: Search & Definition
**Goal**: Fuzzy search and full definition retrieval work correctly and quickly, verifiable without a GUI
**Depends on**: Phase 1
**Requirements**: SRCH-01, SRCH-02, SRCH-03, SRCH-04, DEFN-01, DEFN-02, DEFN-03, DEFN-04
**Success Criteria** (what must be TRUE):
  1. Typing a correctly spelled word returns it as the top result within 150ms (including debounce)
  2. Typing a misspelled word (e.g., "definaton") returns a ranked list of close matches capped at 10 results
  3. The canonical spelling of the matched word is available as a distinct field, separate from the query
   4. A selected word's definition includes: part of speech, all numbered senses, example sentences, and synonyms/antonyms — each populated from WordNet where available
   5. Arrow key navigation, Enter to select, and Escape to clear are handled at the service/event level (logic verified independently of rendering)
**Plans**: 5 plans

Plans:
- [x] 02-search-definition-01-PLAN.md — Rapidfuzz-based fuzzy suggestion engine + benchmark
- [x] 02-search-definition-02-PLAN.md — Definition payload completeness (synonyms/antonyms) + DefinitionService
- [x] 02-search-definition-03-PLAN.md — Headless debounce + keyboard navigation session (GUI-free)
- [x] 02-search-definition-04-PLAN.md — Fix fuzzy ranking quality on bundled wordlist + benchmark misspelling path
- [x] 02-search-definition-05-PLAN.md — Fix example sentence extraction + strengthen bundled-asset verification

### Phase 3: GUI & UX
**Goal**: Users experience the full Dictor interface — compact window, live search, readable definitions, and keyboard control
**Depends on**: Phase 2
**Requirements**: UX-01, UX-02, UX-03
**Success Criteria** (what must be TRUE):
   1. App launches in dark mode by default (or offers a dark/light toggle) and the theme persists across sessions
   2. Window position is saved on close and restored on next launch — the window opens where the user left it
   3. User can copy the current definition to clipboard using a keyboard shortcut without leaving the keyboard
   4. The cursor is in the search field immediately on launch — no click required to start typing
**Plans**: 3 plans
**UI hint**: yes

Plans:
- [x] 03-gui-ux-01-PLAN.md — Tested plain-text definition formatter for clipboard
- [x] 03-gui-ux-02-PLAN.md — Preferences helpers for theme + window state persistence
- [x] 03-gui-ux-03-PLAN.md — Flet UI wiring (live search + keyboard) + theme/window/copy UX requirements

### Phase 4: AppImage Packaging
**Goal**: Dictor ships as a self-contained AppImage that installs by download and runs on any supported Linux system
**Depends on**: Phase 3
**Requirements**: PKG-01
**Success Criteria** (what must be TRUE):
  1. The AppImage file runs on a clean Ubuntu 20.04 system (glibc 2.31) without any additional packages installed
  2. All dictionary data is bundled inside the AppImage — no network call or external file is needed at runtime
  3. Double-clicking the AppImage opens the Dictor window within 2 seconds with a populated, queryable dictionary
**Plans**: 3 plans

Plans:
- [ ] 04-appimage-packaging-01-PLAN.md — Make runtime asset resolution packaging-safe + add a headless smoke mode for AppImage validation
- [ ] 04-appimage-packaging-02-PLAN.md — Implement Dockerized Ubuntu 20.04 AppImage build + automated smoke verification
- [ ] 04-appimage-packaging-03-PLAN.md — Manual clean-system verification of AppImage double-click UX + <2s startup

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 4 → 5

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Data Foundation | 3/3 | Complete   | 2026-03-26 |
| 2. Search & Definition | 5/5 | Complete | 2026-03-26 |
| 3. GUI & UX | 3/3 | Complete | 2026-03-26 |
| 4. AppImage Packaging | 0/3 | Not started | - |
| 5. Nice UI/UX Polish | 2/2 | Complete | 2026-03-27 |

### Phase 5: Nice UI/UX polish: horizontal 1/3-2/3 layout; pre-load top 10; auto-show top recommendation while searching; blackish left panel; rounded bottom corners; dedicated left suggestions area with hidden overflow

**Goal:** The GUI feels polished: a stable horizontal 1/3 (suggestions) + 2/3 (definition) layout with a dedicated dark suggestions panel, and the top recommendation auto-previews while the user is searching.
**Requirements**: TBD
**Depends on:** Phase 3
**Plans:** 2 plans

Plans:
- [x] 05-nice-ui-ux-polish-horizontal-1-3-2-3-layout-pre-load-top-10-auto-show-top-recommendation-while-searching-blackish-left-panel-rounded-bottom-corners-dedicated-left-suggestions-area-with-hidden-overflow-01-PLAN.md — Add tested SearchSession auto-preview mode for top recommendation
- [x] 05-nice-ui-ux-polish-horizontal-1-3-2-3-layout-pre-load-top-10-auto-show-top-recommendation-while-searching-blackish-left-panel-rounded-bottom-corners-dedicated-left-suggestions-area-with-hidden-overflow-02-PLAN.md — Polish Flet UI layout/styling (horizontal split + dark clipped suggestions panel)
