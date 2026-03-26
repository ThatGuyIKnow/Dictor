from __future__ import annotations

from src.definition import DefinitionEntry


def format_definition_for_clipboard(entry: DefinitionEntry) -> str:
    lines: list[str] = [entry.lemma, ""]

    for idx, sense in enumerate(entry.senses, start=1):
        definition = sense.definition or ""
        lines.append(f"{idx}. [{sense.pos}] {definition}".rstrip())

        for ex in sense.examples:
            lines.append(f"   - {ex}".rstrip())

    if entry.synonyms or entry.antonyms:
        lines.append("")

        if entry.synonyms:
            lines.append(f"Synonyms: {', '.join(entry.synonyms)}")
        if entry.antonyms:
            lines.append(f"Antonyms: {', '.join(entry.antonyms)}")

    return "\n".join(lines) + "\n"
