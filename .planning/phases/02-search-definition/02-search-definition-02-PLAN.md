---
phase: 02-search-definition
plan: 02
type: execute
wave: 1
depends_on: []
files_modified:
  - data/build_db.py
  - src/assets/dictionary.db
  - src/assets/wordlist.txt
  - scripts/verify_db.py
  - src/definition.py
  - tests/test_definition.py
autonomous: true
requirements:
  - DEFN-01
  - DEFN-02
  - DEFN-03
  - DEFN-04
must_haves:
  truths:
    - "A selected lemma yields a structured definition containing POS, numbered senses, examples, and synonyms/antonyms"
    - "Definition retrieval is offline and reads only from the bundled SQLite payload"
  artifacts:
    - path: "data/build_db.py"
      provides: "Build-time WordNet -> SQLite builder producing definition payloads"
      contains: "synonyms"
    - path: "src/assets/dictionary.db"
      provides: "Bundled offline dictionary DB with synonyms/antonyms embedded"
    - path: "src/definition.py"
      provides: "GUI-free definition parsing/normalization API"
      contains: "class DefinitionService"
    - path: "tests/test_definition.py"
      provides: "Unit tests for definition parsing"
  key_links:
    - from: "src/definition.py"
      to: "src/dictionary.py"
      via: "DictionaryStore.lookup"
      pattern: "DictionaryStore"
    - from: "data/build_db.py"
      to: "wn"
      via: "sense.synset().words + sense.get_related('antonym')"
      pattern: "get_related\(\"antonym\"\)"
---

<objective>
Ensure the bundled dictionary payload supports the full definition requirements (including synonyms/antonyms) and provide a GUI-free DefinitionService with unit tests.

Purpose: Make definition retrieval complete (DEFN-01..04) and offline-verifiable without any GUI.
Output: Updated DB builder + bundled DB asset, DefinitionService implementation, and tests.
</objective>

<execution_context>
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/workflows/execute-plan.md
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/ROADMAP.md
@.planning/REQUIREMENTS.md
@.planning/phases/02-search-definition/02-RESEARCH.md

Existing offline store + payload schema source:
@src/dictionary.py
@data/build_db.py
@scripts/verify_db.py
</context>

<tasks>

<task type="auto">
  <name>Task 1: Extend build_db payload to include synonyms and antonyms (offline runtime)</name>
  <files>data/build_db.py, scripts/verify_db.py, src/assets/dictionary.db, src/assets/wordlist.txt</files>
  <read_first>
    - data/build_db.py
    - scripts/verify_db.py
    - .planning/phases/02-search-definition/02-RESEARCH.md
  </read_first>
  <action>
    1) Update `data/build_db.py` to embed lemma-level synonyms/antonyms into the JSON payload written to SQLite.

       New payload contract (must implement for every lemma):
       - Existing fields remain:
         - `lemma: str`
         - `senses: list[{pos, definition, examples}]`
       - Add new fields:
         - `synonyms: list[str]`  # sorted, unique, may include the lemma itself
         - `antonyms: list[str]`  # sorted, unique, possibly empty

       Extraction rules (per lemma, aggregated across ALL senses of ALL Word objects for that lemma):
       - Synonyms:
         - For each sense, get `synset = sense.synset()`
         - For each `w` in `synset.words()`, add `w.lemma()` to synonyms
       - Antonyms:
         - For each sense, for each related sense in `sense.get_related("antonym")`, add `related.word().lemma()` to antonyms
       - Deduplicate with sets, then sort for determinism.

       Constraints:
       - Do NOT add any runtime wn usage (this remains build-time only).
       - Keep sampling mode deterministic.

    2) Update `scripts/verify_db.py` to validate the new payload fields on the bundled assets:
       - For lemma `dog`, assert payload has keys `synonyms` and `antonyms`.
       - Assert `synonyms` is a non-empty list of strings.
       - Assert the string `"domestic dog"` is present in `synonyms` for lemma `dog`.
       - Assert `antonyms` is a list (may be empty).
       - Keep existing checks (count thresholds, definitions present).

    3) Rebuild the bundled DB asset so the repo actually contains the new payload:
       - Command: `uv run python data/build_db.py --output src/assets/dictionary.db`
       - This should also regenerate `src/assets/wordlist.txt` (same as Phase 1 pattern).

    Notes:
    - This build may take minutes; this is acceptable. The *verification* step is the fast verifier.
  </action>
  <acceptance_criteria>
    - data/build_db.py writes JSON payloads that include top-level keys: `lemma`, `senses`, `synonyms`, `antonyms`
    - scripts/verify_db.py asserts `"domestic dog" in payload['synonyms']` for lemma `dog`
    - Running the verifier succeeds against the committed bundled assets
  </acceptance_criteria>
  <verify>
    <automated>uv run python scripts/verify_db.py</automated>
  </verify>
  <done>
    - Bundled dictionary payload supports DEFN-04 data needs (synonyms/antonyms available offline)
  </done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Add DefinitionService that parses payload into a stable definition model</name>
  <files>src/definition.py, tests/test_definition.py</files>
  <read_first>
    - src/dictionary.py
    - data/build_db.py
    - .planning/REQUIREMENTS.md
  </read_first>
  <behavior>
    - Test 1: Service returns None for empty lemma or missing lemma.
    - Test 2: Returned model contains part-of-speech per sense and preserves all senses in stable order (indexable/numberable).
    - Test 3: Example sentences are present when provided in payload.
    - Test 4: Synonyms and antonyms are returned as lists of strings (possibly empty for antonyms).
  </behavior>
  <action>
    1) Create `src/definition.py` implementing a GUI-free definition model and service.

       Export these names (exact):
       - `@dataclass(frozen=True) class DefinitionSense:`
         - `pos: str`              # e.g., 'n', 'v', 'a', 'r', '?'
         - `definition: str | None`
         - `examples: list[str]`

       - `@dataclass(frozen=True) class DefinitionEntry:`
         - `lemma: str`
         - `senses: list[DefinitionSense]`
         - `synonyms: list[str]`
         - `antonyms: list[str]`

       - `class DefinitionService:`
         - `def __init__(self, store: "DictionaryStore"):`
         - `def get(self, lemma: str) -> DefinitionEntry | None:`

       `DefinitionService.get()` rules:
       - If `lemma.strip()` is empty: return None.
       - Call `store.lookup(lemma_norm)`.
       - If payload is None: return None.
       - Parse `payload['senses']` (list of dicts). For each sense dict:
         - pos = sense.get('pos') or '?' (string)
         - definition = sense.get('definition') (string or None)
         - examples = sense.get('examples') if list else []
       - Parse `payload['synonyms']` and `payload['antonyms']`:
         - If missing, treat as [] (backward-compatible with older DBs)
         - Ensure result types are lists of strings (filter non-strings)
       - Return a `DefinitionEntry`.

       Constraints:
       - No Flet imports.
       - No network.
       - Do NOT import `wn` here.

    2) Add `tests/test_definition.py` using a temporary fixture SQLite DB (same pattern as tests/test_dictionary_store.py):
       - Create a DB with a single lemma row containing a payload that includes:
         - multiple senses with different `pos`
         - examples list
         - synonyms and antonyms lists
       - Assert:
         - senses length matches payload senses length (supports DEFN-02 numbered senses)
         - each sense has pos/definition/examples (DEFN-01/02/03)
         - synonyms/antonyms lists match expected (DEFN-04)
  </action>
  <acceptance_criteria>
    - src/definition.py exports `DefinitionSense`, `DefinitionEntry`, `DefinitionService`
    - src/definition.py does not import `wn` or `flet`
    - tests/test_definition.py creates a temporary sqlite fixture and asserts parsing behavior
  </acceptance_criteria>
  <verify>
    <automated>uv run pytest -q</automated>
  </verify>
  <done>
    - DEFN-01..04 are satisfiable from the offline payload via DefinitionService
  </done>
</task>

</tasks>

<verification>
- `uv run python scripts/verify_db.py` passes (fast, offline)
- `uv run pytest -q` passes
</verification>

<success_criteria>
- Bundled assets contain synonyms/antonyms and DefinitionService exposes them in a stable model.
</success_criteria>

<output>
After completion, create `.planning/phases/02-search-definition/02-search-definition-02-SUMMARY.md`
</output>
