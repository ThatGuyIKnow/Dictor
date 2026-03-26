"""GUI-free fuzzy suggestion engine.

This module intentionally has no Flet/UI imports so it can be unit-tested and
benchmarked independently of rendering.
"""

from __future__ import annotations

from dataclasses import dataclass

from rapidfuzz import fuzz, process


@dataclass(frozen=True)
class Suggestion:
    lemma: str
    score: float  # 0..100 (rapidfuzz convention)


@dataclass(frozen=True)
class SearchResults:
    query: str
    canonical: str | None
    suggestions: list[Suggestion]


class SearchEngine:
    def __init__(self, wordlist: list[str]):
        self._wordlist = wordlist
        self._wordset = set(wordlist)

    def suggest(self, query: str, *, limit: int = 10) -> SearchResults:
        query_norm = query.strip()

        if limit <= 0:
            return SearchResults(query=query, canonical=None, suggestions=[])

        if len(query_norm) < 2:
            return SearchResults(query=query, canonical=None, suggestions=[])

        if query_norm in self._wordset:
            suggestions = [Suggestion(lemma=query_norm, score=100.0)]
            return SearchResults(
                query=query, canonical=query_norm, suggestions=suggestions
            )

        candidate_limit = max(limit * 10, 50)
        matches = process.extract(
            query_norm,
            self._wordlist,
            scorer=fuzz.WRatio,
            limit=candidate_limit,
        )

        q_len = len(query_norm)
        if q_len <= 4:
            min_len = 2
        else:
            min_len = max(3, q_len - 4)

        filtered: list[tuple[str, float]] = [
            (match, float(score))
            for match, score, _ in matches
            if len(match) >= min_len and float(score) >= 60.0
        ]
        if not filtered:
            filtered = [
                (match, float(score)) for match, score, _ in matches if len(match) >= 2
            ]

        filtered.sort(key=lambda item: (-item[1], item[0]))
        filtered = filtered[:limit]
        suggestions = [
            Suggestion(lemma=match, score=score) for match, score in filtered
        ]
        canonical = suggestions[0].lemma if suggestions else None
        return SearchResults(
            query=query,
            canonical=canonical,
            suggestions=suggestions,
        )
