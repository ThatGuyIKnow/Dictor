"""GUI-free definition parsing/normalization.

This module converts the raw dictionary DB payload (JSON) into a stable,
typed model that is easy to render in a GUI later.

Runtime constraints:
- Offline only (no network)
- No WordNet (wn) usage at runtime
- No GUI framework imports
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING


if TYPE_CHECKING:
    from src.dictionary import DictionaryStore


@dataclass(frozen=True)
class DefinitionSense:
    pos: str  # e.g., 'n', 'v', 'a', 'r', '?'
    definition: str | None
    examples: list[str]


@dataclass(frozen=True)
class DefinitionEntry:
    lemma: str
    senses: list[DefinitionSense]
    synonyms: list[str]
    antonyms: list[str]


class DefinitionService:
    def __init__(self, store: "DictionaryStore"):
        self._store = store

    def get(self, lemma: str) -> DefinitionEntry | None:
        lemma_norm = lemma.strip()
        if not lemma_norm:
            return None

        payload = self._store.lookup(lemma_norm)
        if payload is None:
            return None

        senses_raw = payload.get("senses", [])
        senses: list[DefinitionSense] = []
        if isinstance(senses_raw, list):
            for s in senses_raw:
                if not isinstance(s, dict):
                    continue

                pos_val = s.get("pos")
                pos = pos_val if isinstance(pos_val, str) and pos_val else "?"

                def_val = s.get("definition")
                definition = def_val if isinstance(def_val, str) else None

                examples_val = s.get("examples")
                examples: list[str] = []
                if isinstance(examples_val, list):
                    examples = [e for e in examples_val if isinstance(e, str)]

                senses.append(
                    DefinitionSense(pos=pos, definition=definition, examples=examples)
                )

        def _parse_str_list(key: str) -> list[str]:
            raw = payload.get(key, [])
            if not isinstance(raw, list):
                return []
            return [v for v in raw if isinstance(v, str)]

        synonyms = _parse_str_list("synonyms")
        antonyms = _parse_str_list("antonyms")

        lemma_from_payload = payload.get("lemma")
        entry_lemma = (
            lemma_from_payload if isinstance(lemma_from_payload, str) else lemma_norm
        )

        return DefinitionEntry(
            lemma=entry_lemma,
            senses=senses,
            synonyms=synonyms,
            antonyms=antonyms,
        )
