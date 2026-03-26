# Phase 02: Search & Definition — Research

**Date:** 2026-03-26
**Purpose:** Identify the safest/fastest way to implement Phase 2 (search + definition) so it is verifiable without a GUI.

## Locked constraints (from .planning/PROJECT.md + .planning/STATE.md)

- Offline-first at runtime: no network operations in app code.
- GUI is Flet, but Phase 2 must be GUI-free.
- Use `wn` (not NLTK) as the WordNet source.
- Use `rapidfuzz` for fuzzy matching on a ~100k+ wordlist.

## Domain findings

### 1) Fuzzy matching approach (rapidfuzz)

- `rapidfuzz.process.extract(query, choices, scorer=fuzz.WRatio, limit=10)` returns ranked matches.
- Return shape includes `(match, score, index)` tuples (index into `choices`).
- Exact match should short-circuit and return immediately (avoids scoring the whole list).

**Perf expectation:** With a cached in-memory `wordlist` and `rapidfuzz` C++ backend, scoring against ~100k items should be interactive. Still, we should add a benchmark script that loads the bundled wordlist and times a few representative queries.

### 2) WordNet synonyms + antonyms extraction (wn)

Phase 1's bundled DB payload currently includes only:

```json
{ "lemma": "dog", "senses": [ {"pos":"n","definition":"…","examples":["…"]} ] }
```

To satisfy **DEFN-04** (synonyms/antonyms), the cleanest offline runtime approach is to embed synonyms/antonyms into the SQLite payload during **build time** (data/build_db.py), so runtime lookup is a DB read only.

**Working API probes (local):**

- Synonyms: for a `sense`, `sense.synset().words()` returns Word objects; `word.lemma()` yields lemma strings in the same synset.
- Antonyms: `sense.relations()` includes an `"antonym"` key; `sense.get_related("antonym")` yields related Sense objects.

**Recommended payload extension (minimal, stable):**

At the lemma level (aggregated across all senses for the lemma):

```json
{
  "lemma": "dog",
  "senses": [ ... ],
  "synonyms": ["Canis familiaris", "domestic dog", "dog"],
  "antonyms": []
}
```

Notes:
- Keep `synonyms`/`antonyms` as lists of strings; sort + dedupe deterministically.
- Do not require antonyms to be non-empty (many lemmas have none).

### 3) Keyboard navigation + debounce without GUI

To make SRCH-01 and SRCH-04 verifiable without Flet:

- Implement a headless controller/session that:
  - accepts text-change events with a supplied `now_ms` (fake clock in tests)
  - performs a debounced search after ~150ms
  - supports key events: Up/Down/Enter/Escape
- Expose state (query, suggestions, selected_index, selected_lemma, definition) as plain Python fields.

## Validation strategy (Phase 2)

- Unit tests (pytest) for:
  - fuzzy ranking correctness and max 10 suggestions
  - canonical spelling field separate from query
  - definition parsing/format shape (pos, senses, examples, synonyms, antonyms)
  - controller behavior for debounce + key navigation
- Benchmark scripts (non-GUI):
  - `scripts/bench_search.py`: loads bundled wordlist and times `suggest()` calls; prints `suggest_ms_p50=...` and exits non-zero if over threshold.

## Pitfalls / gotchas

- **Runtime must not call `wn.download()`** (network). Keep `wn` usage confined to `data/build_db.py` (build time).
- Updating bundled `src/assets/dictionary.db` in-repo is large; if repo policy later changes, prefer generating in CI or release pipeline. For now, follow existing Phase 1 pattern (committed artifact).
- Benchmarks can be flaky on slow machines. Prefer median-of-many and warm-up runs.
