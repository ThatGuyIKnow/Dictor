from __future__ import annotations

from src.definition import DefinitionEntry, DefinitionSense
from src.ui.definition_text import format_definition_for_clipboard


def _entry_with_two_senses(
    *, synonyms: list[str], antonyms: list[str]
) -> DefinitionEntry:
    return DefinitionEntry(
        lemma="definition",
        senses=[
            DefinitionSense(
                pos="n",
                definition="a statement of the exact meaning of a word",
                examples=[
                    "The dictionary included a definition.",
                    "Can you give a clear definition?",
                ],
            ),
            DefinitionSense(
                pos="v",
                definition="to explain the meaning of",
                examples=["She defined the term carefully."],
            ),
        ],
        synonyms=synonyms,
        antonyms=antonyms,
    )


def test_includes_lemma_and_numbered_senses_in_order() -> None:
    entry = _entry_with_two_senses(
        synonyms=["meaning", "explanation"], antonyms=["nonsense"]
    )

    text = format_definition_for_clipboard(entry)
    lines = text.splitlines()

    assert lines[0] == "definition"
    assert lines[1] == ""
    assert "1. [n] a statement of the exact meaning of a word" in lines
    assert "2. [v] to explain the meaning of" in lines


def test_examples_render_as_indented_bullets_under_each_sense() -> None:
    entry = _entry_with_two_senses(
        synonyms=["meaning", "explanation"], antonyms=["nonsense"]
    )

    text = format_definition_for_clipboard(entry)
    lines = text.splitlines()

    i1 = lines.index("1. [n] a statement of the exact meaning of a word")
    assert lines[i1 + 1] == "   - The dictionary included a definition."
    assert lines[i1 + 2] == "   - Can you give a clear definition?"

    i2 = lines.index("2. [v] to explain the meaning of")
    assert lines[i2 + 1] == "   - She defined the term carefully."


def test_synonyms_and_antonyms_render_as_single_line_lists_when_present() -> None:
    entry = _entry_with_two_senses(
        synonyms=["meaning", "explanation"], antonyms=["nonsense"]
    )
    text = format_definition_for_clipboard(entry)

    assert "\n\nSynonyms: meaning, explanation\n" in text
    assert text.endswith("\nAntonyms: nonsense\n")


def test_synonyms_antonyms_omitted_when_empty_and_output_is_stable() -> None:
    entry = _entry_with_two_senses(synonyms=[], antonyms=[])

    text1 = format_definition_for_clipboard(entry)
    text2 = format_definition_for_clipboard(entry)

    assert text1 == text2
    assert "Synonyms:" not in text1
    assert "Antonyms:" not in text1
    assert text1.endswith("\n")
    assert not text1.endswith("\n\n")

    # No trailing whitespace-only lines or trailing spaces
    for line in text1.splitlines():
        assert line == line.rstrip()
