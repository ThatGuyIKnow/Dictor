---
phase: 03-gui-ux
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - src/ui/definition_text.py
  - tests/test_ui_definition_text.py
autonomous: true
requirements:
  - UX-03
must_haves:
  truths:
    - "A definition can be converted into a stable plain-text representation suitable for copying to clipboard"
  artifacts:
    - path: "src/ui/definition_text.py"
      provides: "format_definition_for_clipboard(DefinitionEntry) -> str"
      contains: "def format_definition_for_clipboard"
    - path: "tests/test_ui_definition_text.py"
      provides: "Unit tests for clipboard text formatting"
      contains: "format_definition_for_clipboard"
  key_links:
    - from: "src/ui/definition_text.py"
      to: "src/definition.py"
      via: "DefinitionEntry / DefinitionSense dataclasses"
      pattern: "from src\\.definition import"
---

<objective>
Add a tested, stable plain-text formatter for copying a definition to the clipboard.

Purpose: UX-03 requires a keyboard shortcut to copy the current definition; this plan provides the exact text payload to copy.
Output: A small UI helper module + pytest coverage.
</objective>

<execution_context>
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/workflows/execute-plan.md
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/PROJECT.md
@.planning/ROADMAP.md
@.planning/REQUIREMENTS.md
@.planning/STATE.md

Definition model (source of truth for fields to render/copy):
@src/definition.py
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Task 1: Add format_definition_for_clipboard() + unit tests</name>
  <files>src/ui/definition_text.py, tests/test_ui_definition_text.py</files>
  <read_first>
    - src/definition.py
  </read_first>
  <behavior>
    - Test 1: Given a DefinitionEntry with multiple senses, the formatted text includes a numbered list ("1.", "2.") and each sense definition.
    - Test 2: Examples render as indented bullet lines under the sense they belong to.
    - Test 3: Synonyms/antonyms render as single-line lists when present; they are omitted when empty.
    - Test 4: Output is stable (deterministic ordering and no trailing whitespace-only lines).
  </behavior>
  <action>
    1) Create `src/ui/definition_text.py` with a single public function:

       - `def format_definition_for_clipboard(entry: DefinitionEntry) -> str:`

       Output rules (implement exactly):
       - First line: the entry lemma exactly as `entry.lemma`.
       - Then a blank line.
       - Then render senses in order (`entry.senses`) as:
         - `{i}. [{pos}] {definition}` where `i` is 1-based.
         - `pos` comes from `sense.pos` (use `?` if falsy).
         - `definition` is `sense.definition` or an empty string.
         - If a sense has examples, render each example on its own line immediately after the sense line, prefixed with `   - `.
       - After all senses:
         - If `entry.synonyms` is non-empty: append a blank line and `Synonyms: <comma+space joined list>`.
         - If `entry.antonyms` is non-empty: append a blank line and `Antonyms: <comma+space joined list>`.
       - Always end the string with exactly one trailing newline (`\n`).
       - Do not include any ANSI styling or GUI markup.

    2) Create `tests/test_ui_definition_text.py` with tests that build a `DefinitionEntry` using the dataclasses from `src/definition.py`.
       Use a minimal entry containing:
       - lemma="definition"
       - two senses with different pos values and example sentences
       - synonyms=["meaning", "explanation"], antonyms=["nonsense"]

    Constraints:
    - Keep this module GUI-free (no `import flet as ft`).
    - Keep it side-effect-free (pure function).
  </action>
  <acceptance_criteria>
    - src/ui/definition_text.py contains `def format_definition_for_clipboard(entry: DefinitionEntry) -> str:`
    - tests/test_ui_definition_text.py has at least 4 tests matching the behaviors above
    - `format_definition_for_clipboard(...)` returns a string ending with exactly one `\n`
  </acceptance_criteria>
  <verify>
    <automated>uv run pytest -q</automated>
  </verify>
  <done>
    - A stable, tested clipboard text formatter exists and can be used by the GUI to implement UX-03.
  </done>
</task>

</tasks>

<verification>
- `uv run pytest -q` passes
</verification>

<success_criteria>
- Clipboard formatting is deterministic and covered by unit tests.
</success_criteria>

<output>
After completion, create `.planning/phases/03-gui-ux/03-gui-ux-01-SUMMARY.md`
</output>
