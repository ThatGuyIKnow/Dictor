from __future__ import annotations

import sqlite3

from src.dictionary import DictionaryStore
from src.definition import DefinitionService


def _find_example_lemma() -> str:
    db_path = DictionaryStore.default_db_path()
    conn = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
    try:
        row = conn.execute(
            "SELECT lemma FROM entries "
            'WHERE payload_json LIKE \'%"examples":["%\' '
            "LIMIT 1"
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        assert False, "Bundled DB contains zero example sentences (DEFN-03 regression)"

    lemma = row[0]
    assert isinstance(lemma, str) and lemma
    return lemma


def test_bundled_db_contains_at_least_one_entry_with_examples() -> None:
    _find_example_lemma()


def test_definition_service_returns_examples_from_bundled_assets() -> None:
    lemma = _find_example_lemma()

    service = DefinitionService(DictionaryStore())
    entry = service.get(lemma)

    assert entry is not None
    assert any(s.examples for s in entry.senses)
