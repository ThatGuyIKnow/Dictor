from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from src.definition import DefinitionService
from src.dictionary import DictionaryStore
from src.search_engine import SearchEngine
from src.search_session import SearchSession, SearchSessionConfig


def _create_fixture_db(db_path: Path) -> None:
    payload = {
        "lemma": "definition",
        "senses": [
            {
                "pos": "n",
                "definition": "a concise explanation of the meaning of a word",
                "examples": ["The dictionary provided a clear definition."],
            }
        ],
        "synonyms": ["definition", "meaning"],
        "antonyms": ["misunderstanding"],
    }

    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "CREATE TABLE entries(lemma TEXT PRIMARY KEY, payload_json TEXT NOT NULL)"
        )
        conn.execute(
            "INSERT INTO entries (lemma, payload_json) VALUES (?, ?)",
            ("definition", json.dumps(payload)),
        )
        conn.commit()
    finally:
        conn.close()


@pytest.fixture()
def _session(tmp_path: Path) -> SearchSession:
    db_path = tmp_path / "fixture.db"
    _create_fixture_db(db_path)

    store = DictionaryStore(str(db_path))
    definitions = DefinitionService(store)
    engine = SearchEngine(["definition", "definite", "deflation", "destination"])

    return SearchSession(engine=engine, definitions=definitions)


def test_text_shorter_than_2_chars_clears_results_and_schedules_nothing(
    _session: SearchSession,
) -> None:
    _session.on_text_changed("d", now_ms=0)

    assert _session.query == "d"
    assert _session.results is None

    # Even far in the future, nothing should execute.
    assert _session.poll(now_ms=10_000) is False
    assert _session.results is None


def test_debounce_schedules_after_150ms_and_poll_executes_when_due(
    _session: SearchSession,
) -> None:
    _session.on_text_changed("de", now_ms=0)

    assert _session.poll(now_ms=149) is False
    assert _session.results is None

    assert _session.poll(now_ms=150) is True
    assert _session.results is not None
    assert _session.results.query == "de"
    assert _session.results.suggestions
    assert _session.selected_index == 0


def test_poll_after_debounce_returns_results_with_canonical_spelling(
    _session: SearchSession,
) -> None:
    _session.on_text_changed("definaton", now_ms=1000)

    assert _session.poll(now_ms=1149) is False
    assert _session.results is None

    assert _session.poll(now_ms=1150) is True
    assert _session.results is not None
    assert _session.results.canonical == "definition"


def test_default_poll_does_not_populate_definition_until_enter(
    _session: SearchSession,
) -> None:
    _session.on_text_changed("definaton", now_ms=0)
    assert _session.poll(now_ms=150) is True

    assert _session.definition is None
    assert _session.selected_lemma is None


def test_auto_preview_top_populates_definition_after_debounce_without_selection(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "fixture.db"
    _create_fixture_db(db_path)

    store = DictionaryStore(str(db_path))
    definitions = DefinitionService(store)
    engine = SearchEngine(["definition", "definite", "deflation", "destination"])

    session = SearchSession(
        engine=engine,
        definitions=definitions,
        config=SearchSessionConfig(auto_preview_top=True),
    )

    session.on_text_changed("definaton", now_ms=0)

    assert session.poll(now_ms=150) is True
    assert session.definition is not None
    assert session.definition.lemma == "definition"
    assert session.selected_lemma is None


def test_auto_preview_top_with_no_suggestions_keeps_definition_none(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "fixture.db"
    _create_fixture_db(db_path)

    store = DictionaryStore(str(db_path))
    definitions = DefinitionService(store)
    engine = SearchEngine([])

    session = SearchSession(
        engine=engine,
        definitions=definitions,
        config=SearchSessionConfig(auto_preview_top=True),
    )

    session.on_text_changed("zz", now_ms=0)
    assert session.poll(now_ms=150) is True

    assert session.results is not None
    assert not session.results.suggestions
    assert session.definition is None


def test_arrow_keys_navigate_suggestions_clamped(_session: SearchSession) -> None:
    _session.on_text_changed("definaton", now_ms=0)
    assert _session.poll(now_ms=150) is True
    assert _session.results is not None
    assert _session.selected_index == 0
    last_index = len(_session.results.suggestions) - 1

    _session.on_key("ArrowUp", now_ms=200)
    assert _session.selected_index == 0

    for _ in range(50):
        _session.on_key("ArrowDown", now_ms=200)
    assert _session.selected_index == last_index

    for _ in range(50):
        _session.on_key("ArrowUp", now_ms=200)
    assert _session.selected_index == 0


def test_enter_selects_current_suggestion_and_loads_definition(
    _session: SearchSession,
) -> None:
    _session.on_text_changed("definaton", now_ms=0)
    assert _session.poll(now_ms=150) is True
    assert _session.results is not None

    _session.on_key("Enter", now_ms=200)

    assert _session.selected_lemma == "definition"
    assert _session.definition is not None
    assert _session.definition.lemma == "definition"
    assert _session.definition.senses


def test_escape_clears_query_suggestions_selection_and_definition(
    _session: SearchSession,
) -> None:
    _session.on_text_changed("definaton", now_ms=0)
    assert _session.poll(now_ms=150) is True

    _session.on_key("Enter", now_ms=200)
    assert _session.definition is not None

    _session.on_key("Escape", now_ms=250)

    assert _session.query == ""
    assert _session.results is None
    assert _session.selected_index is None
    assert _session.selected_lemma is None
    assert _session.definition is None
