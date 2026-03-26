from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from src.dictionary import DictionaryStore
from src.definition import DefinitionService


def _create_fixture_db(db_path: Path) -> None:
    payload = {
        "lemma": "dog",
        "senses": [
            {
                "pos": "n",
                "definition": "a domesticated carnivorous mammal",
                "examples": ["The dog barked."],
            },
            {
                "pos": "v",
                "definition": "to follow persistently",
                "examples": [],
            },
        ],
        "synonyms": ["dog", "domestic dog"],
        "antonyms": ["cat"],
    }

    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "CREATE TABLE entries(lemma TEXT PRIMARY KEY, payload_json TEXT NOT NULL)"
        )
        conn.execute(
            "INSERT INTO entries (lemma, payload_json) VALUES (?, ?)",
            ("dog", json.dumps(payload)),
        )
        conn.commit()
    finally:
        conn.close()


def test_definition_service_returns_none_for_empty_or_missing_lemma(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "fixture.db"
    _create_fixture_db(db_path)

    service = DefinitionService(DictionaryStore(str(db_path)))

    assert service.get("") is None
    assert service.get("   ") is None
    assert service.get("missing") is None


def test_definition_service_parses_senses_examples_synonyms_antonyms(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "fixture.db"
    _create_fixture_db(db_path)

    service = DefinitionService(DictionaryStore(str(db_path)))

    entry = service.get("dog")
    assert entry is not None
    assert entry.lemma == "dog"

    # Stable sense order and POS per-sense (DEFN-01/02)
    assert [s.pos for s in entry.senses] == ["n", "v"]
    assert [s.definition for s in entry.senses] == [
        "a domesticated carnivorous mammal",
        "to follow persistently",
    ]

    # Examples preserved when present (DEFN-03)
    assert entry.senses[0].examples == ["The dog barked."]

    # Synonyms/antonyms parsed as lists of strings (DEFN-04)
    assert entry.synonyms == ["dog", "domestic dog"]
    assert entry.antonyms == ["cat"]
