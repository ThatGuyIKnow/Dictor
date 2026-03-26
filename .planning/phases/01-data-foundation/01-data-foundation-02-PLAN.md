---
phase: 01-data-foundation
plan: 02
type: execute
wave: 2
depends_on:
  - 01-data-foundation-01
files_modified:
  - data/build_db.py
  - src/assets/dictionary.db
  - src/assets/wordlist.txt
  - scripts/verify_db.py
autonomous: true
requirements:
  - DATA-01
must_haves:
  truths:
    - "Running the build script produces a local SQLite dictionary DB from WordNet via wn"
    - "The DB can be opened and queried without network"
  artifacts:
    - path: "data/build_db.py"
      provides: "Deterministic DB builder for WordNet -> SQLite"
    - path: "src/assets/dictionary.db"
      provides: "Bundled offline dictionary database"
    - path: "src/assets/wordlist.txt"
      provides: "Bundled newline-delimited lemma list for fast startup"
    - path: "scripts/verify_db.py"
      provides: "Fast DB integrity + sample lookup verification"
  key_links:
    - from: "data/build_db.py"
      to: "src/assets/dictionary.db"
      via: "filesystem write"
      pattern: "dictionary\.db"
    - from: "data/build_db.py"
      to: "src/assets/wordlist.txt"
      via: "filesystem write"
      pattern: "wordlist\.txt"
    - from: "scripts/verify_db.py"
      to: "src/assets/dictionary.db"
      via: "sqlite3.connect"
      pattern: "sqlite3\.connect"
---

<objective>
Build and verify the bundled offline dictionary SQLite database from WordNet using `wn`.

Purpose: Satisfy offline-first data requirements (DATA-01) with a single local DB artifact.
Output: `data/build_db.py`, generated `src/assets/dictionary.db`, and a fast verifier.
</objective>

<execution_context>
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/workflows/execute-plan.md
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/ROADMAP.md
@.planning/REQUIREMENTS.md
@.planning/research/SUMMARY.md

wn API reference (for correct usage patterns):
- https://pypi.org/project/wn/
- https://wn.readthedocs.io/en/latest/api/wn.html
</context>

<tasks>

<task type="auto">
  <name>Task 1: Implement WordNet -> SQLite builder script (full + sample modes)</name>
  <files>data/build_db.py</files>
  <read_first>
    - pyproject.toml
    - .planning/ROADMAP.md
  </read_first>
  <action>
    Create `data/build_db.py` as a CLI tool that builds a SQLite DB at `src/assets/dictionary.db`.

    CLI contract (must implement exactly):
    - `--lexicon` (default: `oewn:2025+`)
    - `--output` (default: `src/assets/dictionary.db`)
    - `--sample N` (optional; if provided, build only N lemmas for fast verification)
    - `--no-download` (optional; if set, do NOT download lexicon; error if missing)

    Implementation requirements:
    1) Ensure lexicon is available:
       - If `--no-download` is false: call `wn.download(LEXICON)`.
       - Instantiate `en = wn.Wordnet(LEXICON)`.

     2) Create SQLite schema (idempotent for clean file):
        - Table `entries`:
          - `lemma TEXT PRIMARY KEY`
          - `payload_json TEXT NOT NULL`  (UTF-8 JSON)
        - NOTE: Do NOT create any FTS5 tables in Phase 1. (FTS is deferred; Phase 1 only needs exact lookup + bundled assets.)

    3) Data extraction:
       - Iterate `en.words()` (Word objects), group by `word.lemma()`.
       - For each Word's senses:
         - `sense.synset().pos` as POS
         - `sense.synset().definition()` (string or None)
         - `sense.examples()` (list[str])
       - Build one JSON payload per lemma:
         {
           "lemma": "dog",
           "senses": [
             {"pos": "n", "definition": "...", "examples": ["..."]},
             ...
           ]
         }
       - Deduplicate senses by `(pos, definition)`; keep examples merged.

     4) Insert into SQLite efficiently:
        - Use one transaction.
        - Use `executemany`.
        - Populate only `entries`.

     5) Write a bundled wordlist sidecar file for fast startup:
        - Write `wordlist.txt` to the same directory as the DB output:
          - If `--output` is `src/assets/dictionary.db`, write `src/assets/wordlist.txt`.
        - Content: sorted lemmas, one per line, UTF-8, trailing newline.
        - Print to stdout: `wordlist_path=<path>`.

     6) Sampling mode (`--sample N`):
        - Deterministic: pick the first N distinct lemmas in sorted(lemma) order.
        - Build DB only for that subset.

     7) Script output to stdout:
        - Print final row count: `entries_count=<int>`
        - Print lexicon used: `lexicon=<specifier>`

    Constraints:
    - The builder may use network during build time, but runtime must not.
    - Keep the DB file self-contained (no external references).
  </action>
  <acceptance_criteria>
    - data/build_db.py exists and contains argparse options: --lexicon, --output, --sample, --no-download
    - Running with `--sample 200` prints lines matching `entries_count=` and `lexicon=`
    - The produced SQLite file contains table `entries`
    - When output is `/tmp/dictor-sample.db`, a sibling `/tmp/wordlist.txt` file is created
  </acceptance_criteria>
  <verify>
    <automated>uv run python data/build_db.py --sample 200 --output /tmp/dictor-sample.db</automated>
  </verify>
  <done>
    - A sample DB can be produced in under ~60s on a dev machine
  </done>
</task>

<task type="auto">
  <name>Task 2: Generate the bundled full dictionary.db asset and add a fast verifier</name>
  <files>src/assets/dictionary.db, src/assets/wordlist.txt, scripts/verify_db.py</files>
  <read_first>
    - data/build_db.py
  </read_first>
  <action>
    1) Create `scripts/verify_db.py` (fast, no network) that:
       - Opens `src/assets/dictionary.db` via sqlite3
       - Asserts `entries` table exists
       - Asserts `SELECT COUNT(*) FROM entries` is > 100_000
       - Looks up lemma `dog` and asserts payload_json contains a non-empty "definition" somewhere
       - Asserts `src/assets/wordlist.txt` exists and has > 100_000 lines
       - Asserts `dog` appears as a full line in `src/assets/wordlist.txt`
       - Exits with code 0 on success, non-zero on failure

    2) Build the full DB into `src/assets/dictionary.db`:
       - Command: `uv run python data/build_db.py --output src/assets/dictionary.db`

     3) Ensure the wordlist sidecar is present:
        - `data/build_db.py` must have written `src/assets/wordlist.txt` as part of the build.

    Notes:
    - Building full WordNet may take minutes; this is acceptable once per repo update.
    - The verifier must run fast (< 5s) and must not download anything.
  </action>
  <acceptance_criteria>
    - scripts/verify_db.py contains `sqlite3.connect` and queries COUNT(*) from entries
    - src/assets/dictionary.db exists and is a valid SQLite file (sqlite header)
  </acceptance_criteria>
  <verify>
    <automated>uv run python scripts/verify_db.py</automated>
  </verify>
  <done>
    - Repo contains a bundled DB asset and a fast, repeatable integrity check
  </done>
</task>

</tasks>

<verification>
- `uv run python scripts/verify_db.py` passes
- DB row count is in the expected WordNet scale (>100k lemmas)
</verification>

<success_criteria>
- DATA-01 satisfied: an offline DB is present and queryable with no runtime downloads.
</success_criteria>

<output>
After completion, create `.planning/phases/01-data-foundation/01-data-foundation-02-SUMMARY.md`
</output>
