"""Plain-text formatting helpers for GUI clipboard copy.

This module is intentionally GUI-free and side-effect-free.
"""

from __future__ import annotations

from src.definition import DefinitionEntry


def format_definition_for_clipboard(entry: DefinitionEntry) -> str:
    lines: list[str] = []

    # Header
    lines.append(entry.lemma)
    lines.append("")

    # Senses
    for i, sense in enumerate(entry.senses, start=1):
        pos = sense.pos or "?"
        definition = sense.definition or ""

        lines.append(f"{i}. [{pos}] {definition}".rstrip())

        for example in sense.examples:
            lines.append(f"   - {example}".rstrip())

    # Synonyms/antonyms
    if entry.synonyms:
        lines.append("")
        lines.append(f"Synonyms: {', '.join(entry.synonyms)}")

    if entry.antonyms:
        lines.append("")
        lines.append(f"Antonyms: {', '.join(entry.antonyms)}")

    return "\n".join(lines) + "\n"
