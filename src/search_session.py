"""GUI-free search session/controller.

This module implements the debounce + keyboard navigation logic for Dictor's
search experience without any GUI dependencies.

Time is injected (now_ms) for deterministic unit tests.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING


if TYPE_CHECKING:
    from src.definition import DefinitionEntry, DefinitionService
    from src.search_engine import SearchEngine, SearchResults


@dataclass(frozen=True)
class SearchSessionConfig:
    min_chars: int = 2
    debounce_ms: int = 150
    limit: int = 10
    auto_preview_top: bool = False


class SearchSession:
    def __init__(
        self,
        *,
        engine: "SearchEngine",
        definitions: "DefinitionService",
        config: SearchSessionConfig | None = None,
    ) -> None:
        self._engine = engine
        self._definitions = definitions
        self._config = config or SearchSessionConfig()

        # Public state (simple attributes; UI layer reads these).
        self.query: str = ""
        self.results: "SearchResults" | None = None
        self.selected_index: int | None = None
        self.selected_lemma: str | None = None
        self.definition: "DefinitionEntry" | None = None

        # Internal deterministic debounce scheduling.
        self._scheduled_at_ms: int | None = None

    def on_text_changed(self, text: str, *, now_ms: int) -> None:
        self.query = text

        if len(text.strip()) < self._config.min_chars:
            # Clear state but keep the raw query so the UI can render what was typed.
            self.clear()
            return

        self._scheduled_at_ms = now_ms + self._config.debounce_ms

    def poll(self, *, now_ms: int) -> bool:
        if self._scheduled_at_ms is None or now_ms < self._scheduled_at_ms:
            return False

        self.results = self._engine.suggest(
            self.query.strip(),
            limit=self._config.limit,
        )
        self.selected_index = 0 if self.results.suggestions else None
        self.selected_lemma = None
        self.definition = None

        if (
            self._config.auto_preview_top
            and self.results is not None
            and self.results.suggestions
        ):
            top = self.results.suggestions[0].lemma
            try:
                self.definition = self._definitions.get(top)
            except Exception:
                self.definition = None

        self._scheduled_at_ms = None
        return True

    def on_key(self, key: str, *, now_ms: int) -> None:
        if key in {"ArrowDown", "Down"}:
            if self.results is None or not self.results.suggestions:
                return
            if self.selected_index is None:
                self.selected_index = 0
                return
            last = len(self.results.suggestions) - 1
            self.selected_index = min(self.selected_index + 1, last)
            return

        if key in {"ArrowUp", "Up"}:
            if self.results is None or not self.results.suggestions:
                return
            if self.selected_index is None:
                self.selected_index = 0
                return
            self.selected_index = max(self.selected_index - 1, 0)
            return

        if key in {"Enter"}:
            if self.results is None or not self.results.suggestions:
                return
            if self.selected_index is None:
                return

            self.selected_lemma = self.results.suggestions[self.selected_index].lemma
            self.definition = self._definitions.get(self.selected_lemma)
            return

        if key in {"Escape", "Esc"}:
            self.query = ""
            self.clear()
            return

    def clear(self) -> None:
        self.results = None
        self.selected_index = None
        self.selected_lemma = None
        self.definition = None
        self._scheduled_at_ms = None
