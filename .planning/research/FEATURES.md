# Features Research: Dictor

**Domain:** Offline desktop dictionary / word-lookup tool
**Researched:** 2026-03-26
**Reference apps:** GoldenDict, GoldenDict-ng, Artha, WordNet Browser, GNOME Dictionary, WordWeb

---

## Table Stakes

Features users absolutely expect. Absence makes the app feel broken or unfinished.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Live-as-you-type search | Every modern search box works this way; submit button feels archaic | Low | Update results on each keystroke after 1-2 char minimum |
| Word suggestions list | Users expect to see candidates as they type, especially with partial/misspelled input | Low-Med | Ranked list of close matches, navigable with keyboard |
| Definition display | The whole point of the app | Low | Show definition for the selected/highlighted word |
| Part of speech label | Fundamental grammatical context — noun, verb, adjective, adverb | Low | Always shown with definition |
| Multiple senses per word | Most words have more than one meaning; showing only first sense is incomplete | Low | Numbered list; WordNet structures this natively |
| Fuzzy/spelling suggestions | Users type misspelled words constantly; "no results" with no suggestions is hostile | Med | Show ranked spelling alternatives when exact match fails |
| Correct spelling displayed | When fuzzy match fires, show the correct form clearly before the definition | Low | Critical for the app's stated purpose |
| Keyboard-first navigation | Tab through suggestions, Enter to select, Escape to clear | Low | Dictionary apps are keyboard tools; mouse is secondary |
| Instant startup | App must open in under 1-2 seconds; this is a quick-lookup tool not a document editor | Med | SQLite-backed dict loads fast; avoid heavy startup init |

---

## Differentiators

Features that separate a good dictionary app from a functional one. Not expected by default, but meaningfully improve the experience.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| Synonyms display | Expands vocabulary; contextually useful after finding a definition | Low | WordNet provides this data; show collapsed by default |
| Antonyms display | Paired naturally with synonyms; users expect it once synonyms exist | Low | Same data source as synonyms |
| Example sentences | Definitions alone often don't clarify usage; "I couldn't see the forest for the trees" | Low | WordNet includes usage examples (glosses) |
| Fuzzy match confidence indicators | Show how close each suggestion is (visual ranking cues, not exact scores) | Low | Order by edit distance descending; top match most visible |
| Highlight matched substring | Bold or highlight the matching portion in the suggestion list | Low | Strong UX cue; standard in modern search |
| Word pronunciation (phonetic) | IPA or respelling shows how to say the word; useful alongside definition | Low | WordNet does not include this; OPTED/edict data might |
| Hypernym / word hierarchy (WordNet) | "a dog is a kind of canine" — good for learners and writers | Med | WordNet data; only show if WordNet is the dict backend |
| Copy-to-clipboard on select | Single click or keyboard shortcut copies the definition | Low | Power user workflow; small effort, high value |
| Window always-on-top option | User can look up a word while reading a document without alt-tabbing away | Low | Useful for compact form-factor apps; optional setting |
| Persistent window position | Remembers where window was placed on screen across launches | Low | Tiny config file; eliminates repositioning annoyance |

---

## Anti-Features

Things that bloat the app, harm UX, or contradict the core value. Explicitly avoid building these.

| Anti-Feature | Why Avoid | What to Do Instead |
|--------------|-----------|-------------------|
| Online dictionary integration | Contradicts offline-first premise; adds network failure modes; out of scope | Stick to bundled local database |
| Bookmarks / word history | Shifts app identity from "lookup tool" to "study app"; scope creep | Keep it a quick lookup; out of scope in PROJECT.md |
| Word of the Day | Notification/scheduling complexity; no user asked for it | Not this app |
| Text-to-speech audio | Hardware/driver dependency; startup weight; no user request | Out of scope explicitly |
| Tabbed browsing | GoldenDict has this; useful for multi-dictionary power users, not for this compact tool | Single-word-at-a-time focus; no tabs |
| Multi-dictionary format support | GoldenDict's defining feature; Dictor bundles one dict — reinventing this is not the goal | Bundle one good dictionary |
| User accounts / cloud sync | Absurd for a local tool | Hard no |
| Settings panel with 30+ options | GoldenDict's Achilles heel — users call initial setup "technically complex" | Fewer than 5 meaningful settings |
| Regular expression / wildcard search | Power-user feature that competes with live fuzzy search; adds UI complexity | Fuzzy matching already handles typo cases |
| Splash screen | Adds perceived startup latency; dictionary apps must feel instant | Open directly to the search field |
| Animations / transitions on definition render | Latency disguised as polish; definition should appear immediately | Render synchronously, no fade-in |
| Auto-correct (silent spelling fix) | PROJECT.md explicitly chose fuzzy suggestions over silent autocorrect | Show suggestions, let user choose |
| Thesaurus-mode navigation (clicking synonyms navigates like a browser) | Elegant in Artha but turns a lookup tool into a navigation maze | Show synonyms as text; clicking copies, doesn't navigate |

---

## UX Patterns

How the best dictionary apps handle core interactions. Based on GoldenDict, Artha, and general search UX research.

### Live Search Behavior

- Begin searching after the user has typed at least 2 characters (1-char searches have too many results and feel noisy)
- Debounce input at ~150-200ms — fast enough to feel instant, slow enough not to thrash on every keystroke
- Show the word list updating in real time; no loading spinner needed for local SQLite queries
- When the input exactly matches a dictionary word, show that word first in the list and load its definition immediately without requiring the user to click it (GoldenDict does this — it auto-selects the best match)
- Empty input state: show a short placeholder hint, not an empty list

### Fuzzy Matching Display

- When input doesn't exactly match any word, show a ranked list of spelling suggestions sorted by edit distance (closest match first)
- Label the suggestions section clearly: "Did you mean:" or "Spelling suggestions" above the list
- Do not mix fuzzy matches and exact prefix matches silently — visually distinguish them
- Show 5-8 suggestions max (research consensus); more is overwhelming, fewer is unhelpful
- First suggestion should be the most likely correction, auto-highlighted so pressing Enter immediately looks it up

### Suggestions List Behavior (GoldenDict pattern)

GoldenDict established a two-panel pattern:
- **Left/top panel**: search input + word list (prefix matches + fuzzy matches)
- **Right/bottom panel**: full definition of the selected word

For a compact form-factor like Dictor, adapt this to a stacked single-column layout:
- Top: search input field (always focused, always visible)
- Middle: word suggestions list (scrollable, keyboard-navigable, 4-6 visible items)
- Bottom: definition panel (expands to show selected word's full entry)

This maintains GoldenDict's browse-then-read flow without requiring horizontal screen space.

### Definition Layout (order of information)

Users scan definitions top-to-bottom. Put the most essential information first:

1. **Headword** (correct spelling, prominent) — especially important when a fuzzy match fires
2. **Part of speech** (noun, verb, adj...) — immediately after headword, small but always visible
3. **Primary definition** — first and most common sense
4. **Additional senses** — numbered list below primary; collapsed or visible depending on word count
5. **Example sentence** — under each sense if available; shows usage context
6. **Synonyms** — after the definition; smaller visual weight
7. **Antonyms** — paired with synonyms
8. **Hypernyms** (optional/WordNet only) — lowest priority, collapsible

Do not show etymology in v1. It adds complexity and the data source (WordNet) doesn't include it anyway.

### Keyboard Navigation (must work entirely without mouse)

- App opens with cursor in search field, ready to type
- Down arrow moves focus into the suggestions list
- Up/down arrows navigate the list
- Enter selects the highlighted suggestion and shows its definition
- Escape clears the search field and returns focus to it
- Tab between search field and definition panel if needed

---

## Small Form Factor Considerations

Dictor should feel like a calculator: focused, fast, uncluttered. Open it, look something up, close it.

| Consideration | Guidance |
|---------------|----------|
| Window size | Fixed or minimum ~320x480px; no need to be resizable in v1 |
| No menubar by default | Menubar takes precious vertical space; if needed, hide it (GoldenDict's menubar is rarely used for lookups) |
| Search field is the hero | Takes up top 15-20% of the window; always visible; cursor lands here on launch |
| Definition panel scrollable | Not fixed height — definition content varies; panel scrolls internally |
| No toolbar buttons | Icons for "translate clipboard" etc. add visual noise without value for a single-dict app |
| Font size matters | Default to a readable 14-16px for definitions; small screens exist |
| Dark mode support | Low-cost in Flet; dictionary apps are often used at night when reading |
| Word count in suggestions | 4-6 items visible at once before scrolling — enough to see candidates, not enough to overwhelm |
| No status bar | Unnecessary chrome; wastes vertical space |
| Window remembers position | Store last-used x/y coordinates; respects the "calculator-on-desktop" mental model |

---

## Feature Dependencies

```
Fuzzy suggestions → requires: spell correction library (rapidfuzz / pyspellchecker)
Definition display → requires: dictionary data source (WordNet/NLTK or SQLite bundle)
Synonyms/Antonyms → requires: WordNet backend specifically (not all dict formats have this)
Example sentences → requires: WordNet backend (gloss field)
Correct spelling shown → requires: word lookup to return canonical headword form
Copy-to-clipboard → requires: definition display (dependent on feature above)
Always-on-top option → requires: Flet window API support (verify capability)
Persistent window position → requires: small local config file (~/.config/dictor or similar)
```

---

## MVP Recommendation

**Build in Phase 1 (core value):**
1. Live search with prefix matching against bundled dictionary
2. Fuzzy spelling suggestions when no exact match found
3. Definition display — headword, part of speech, senses, example sentences
4. Keyboard navigation (arrows + Enter + Escape)
5. Correct spelling shown prominently when fuzzy match fires

**Build in Phase 2 (polish):**
1. Synonyms and antonyms display (if WordNet is the backend — free data)
2. Highlight matched substring in suggestions list
3. Persistent window position
4. Dark mode

**Defer indefinitely:**
- Bookmarks, history, word of the day, TTS, online lookup, multi-dict support

---

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Table stakes | HIGH | Consistent across all reviewed apps and user research |
| Anti-features | HIGH | Drawn from PROJECT.md constraints + user complaint patterns |
| UX patterns (GoldenDict layout) | HIGH | Directly documented from GoldenDict source and reviews |
| Small form factor guidance | MEDIUM | Calculator UX research + inferred from project constraints; no direct prior art for calculator-style dict app |
| WordNet-specific features (synonyms, hypernyms) | HIGH | WordNet data structure well-documented |

---

## Sources

- [GoldenDict GitHub](https://github.com/goldendict/goldendict)
- [GoldenDict-ng Documentation](https://xiaoyifang.github.io/goldendict-ng/)
- [Artha — Linux Magazine](https://www.linux-magazine.com/Online/Blogs/Productivity-Sauce/Artha-A-GUI-for-WordNet)
- [Artha features — It's FOSS](https://itsfoss.com/artha-thesaurus-app-linux/)
- [GoldenDict Features Analysis — AppMus](https://appmus.com/software/goldendict)
- [The 5 Best Dictionary Apps for Linux — MakeUseOf](https://www.makeuseof.com/best-dictionary-apps-linux/)
- [Slant: Best offline dictionaries for Linux](https://www.slant.co/topics/371/~best-offline-dictionaries-for-linux)
- [Hacker News: Why I built a dictionary app](https://news.ycombinator.com/item?id=32300466)
- [Search UX Best Practices — Algolia](https://www.algolia.com/blog/ux/how-to-streamline-your-search-ux-design)
- [Fuzzy Search 101 — Algolia](https://www.algolia.com/blog/engineering/fuzzy-search-101)
- [WordNet Documentation — Princeton](https://wordnet.princeton.edu/)
- [NN/g: Design Recommendations for Calculator Tools](https://www.nngroup.com/articles/recommendations-calculator/)
- [GoldenDict vs Artha — SaaSHub](https://www.saashub.com/compare-goldendict-vs-artha)
- [Artha vs WordWeb Comparison — AppMus](https://appmus.com/vs/artha-vs-wordweb)
