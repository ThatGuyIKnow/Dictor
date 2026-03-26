from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from src.dictionary import DictionaryStore


def _create_fixture_db(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "CREATE TABLE entries(lemma TEXT PRIMARY KEY, payload_json TEXT NOT NULL)"
        )
        conn.executemany(
            "INSERT INTO entries (lemma, payload_json) VALUES (?, ?)",
            [
                ("dog", json.dumps({"lemma": "dog", "senses": []})),
                ("cat", json.dumps({"lemma": "cat", "senses": []})),
            ],
        )
        conn.commit()
    finally:
        conn.close()


def test_lookup_and_load_wordlist_from_fixture_db(tmp_path: Path) -> None:
    db_path = tmp_path / "fixture.db"
    _create_fixture_db(db_path)

    store = DictionaryStore(str(db_path))
    store.open()

    payload = store.lookup("dog")
    assert payload is not None
    assert payload["lemma"] == "dog"

    assert store.load_wordlist() == ["cat", "dog"]
