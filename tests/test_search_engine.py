from __future__ import annotations


from src.search_engine import SearchEngine


def test_exact_match_returns_exact_as_top_suggestion_and_canonical() -> None:
    engine = SearchEngine(["cat", "dog"])

    results = engine.suggest("cat")

    assert results.query == "cat"
    assert results.canonical == "cat"
    assert results.suggestions
    assert results.suggestions[0].lemma == "cat"
    assert results.suggestions[0].score == 100.0


def test_misspelled_query_returns_ranked_suggestions_and_canonical_differs() -> None:
    engine = SearchEngine(["definition", "definite", "deflation", "destination"])

    results = engine.suggest("definaton")

    assert results.query == "definaton"
    assert results.suggestions
    assert results.canonical == results.suggestions[0].lemma
    assert results.canonical != results.query

    # Ranked best-first (rapidfuzz convention: higher score is better).
    scores = [s.score for s in results.suggestions]
    assert scores == sorted(scores, reverse=True)


def test_misspelling_ranking_avoids_short_token_false_positives() -> None:
    engine = SearchEngine(
        ["at", "in", "definition", "definite", "deflation", "destination"]
    )

    results = engine.suggest("definaton")

    assert results.canonical == "definition"
    assert results.suggestions
    assert len(results.suggestions[0].lemma) >= 5


def test_suggestions_are_capped_to_10_items() -> None:
    wordlist = [f"word{i}" for i in range(25)]
    engine = SearchEngine(wordlist)

    results = engine.suggest("wrd", limit=10)

    assert len(results.suggestions) <= 10


def test_queries_shorter_than_2_chars_return_empty_suggestions() -> None:
    engine = SearchEngine(["cat", "dog"])

    results = engine.suggest("a")

    assert results.query == "a"
    assert results.canonical is None
    assert results.suggestions == []
