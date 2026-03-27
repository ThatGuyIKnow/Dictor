# Requirements: Dictor

**Defined:** 2026-03-26
**Core Value:** Instant offline word lookup with fuzzy spell correction — no internet, no friction.

## v1 Requirements

### Search

- [x] **SRCH-01**: User can type a word and see the suggestions list update live (after 2 characters, ~150ms debounce)
- [x] **SRCH-02**: User sees a ranked list of fuzzy spelling suggestions when no exact match is found
- [x] **SRCH-03**: Correct canonical spelling is prominently displayed when a fuzzy match fires
- [x] **SRCH-04**: User can navigate the suggestions list with arrow keys, select with Enter, and clear the field with Escape

### Definition

- [x] **DEFN-01**: Selected word's definition shows part of speech (noun, verb, adj, adv)
- [x] **DEFN-02**: Selected word's definition shows all numbered senses (multiple meanings)
- [x] **DEFN-03**: Selected word's definition shows example sentences from WordNet where available
- [x] **DEFN-04**: Selected word's definition shows synonyms and antonyms from WordNet where available

### Window / UX

- [x] **UX-01**: App supports dark mode (default dark or toggle)
- [x] **UX-02**: App remembers window position across launches
- [x] **UX-03**: User can copy the current definition to clipboard via a keyboard shortcut

### Data & Packaging

- [x] **DATA-01**: App bundles an offline dictionary database (WordNet via `wn` package) — no internet required at runtime
- [x] **DATA-02**: App starts in under 2 seconds on a modern Linux desktop
- [x] **PKG-01**: App is distributed as a self-contained AppImage for Linux

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Polish

- **UX-04**: Highlight matched substring (bold/color) within each suggestion item
- **UX-05**: Always-on-top window option for use alongside other apps
- **DEFN-05**: Hypernym / word hierarchy display (e.g., "a dog is a kind of canine") — WordNet data

### Extended Data

- **DATA-03**: IPA or phonetic pronunciation data
- **DATA-04**: Etymology display (requires additional data source — not in WordNet)

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| Online dictionary API | User explicitly chose offline-first; adds network failure modes |
| Auto-correct (silent spelling fix) | User chose fuzzy suggestions over silent auto-correct |
| Bookmarks / word history | Shifts identity from lookup tool to study app; not requested |
| Text-to-speech | Hardware/driver dependency; not requested |
| Tabbed browsing | GoldenDict feature for multi-dict power users; contradicts compact form |
| Multi-dictionary format support | Dictor bundles one dict; not a GoldenDict replacement |
| Word of the Day | Notification/scheduling complexity; not requested |
| Splash screen | Adds perceived startup latency; antithetical to "instant" core value |
| Animations on definition render | Latency disguised as polish; definitions must appear immediately |
| Settings panel with many options | GoldenDict's Achilles heel; fewer than 5 settings max |
| User accounts / cloud sync | Nonsensical for a local tool |
| Thesaurus navigation (clicking synonyms navigates) | Turns lookup tool into navigation maze; show synonyms as copyable text only |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| DATA-01 | Phase 1 | Complete |
| DATA-02 | Phase 1 | Complete |
| SRCH-01 | Phase 2 | Complete |
| SRCH-02 | Phase 2 | Complete |
| SRCH-03 | Phase 2 | Complete |
| SRCH-04 | Phase 2 | Complete |
| DEFN-01 | Phase 2 | Complete |
| DEFN-02 | Phase 2 | Complete |
| DEFN-03 | Phase 2 | Complete |
| DEFN-04 | Phase 2 | Complete |
| UX-01 | Phase 3 | Complete |
| UX-02 | Phase 3 | Complete |
| UX-03 | Phase 3 | Complete |
| PKG-01 | Phase 4 | Complete |

**Coverage:**
- v1 requirements: 14 total
- Mapped to phases: 14
- Unmapped: 0

---
*Requirements defined: 2026-03-26*
*Last updated: 2026-03-26 after roadmap creation*
