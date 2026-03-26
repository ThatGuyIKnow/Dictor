"""Offline dictionary access layer.

Runtime code must not rely on network. The database and wordlist are bundled
under src/assets/.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path


class DictionaryStore:
    def __init__(self, db_path: str | None = None):
        self._db_path = db_path
        self._conn: sqlite3.Connection | None = None
        self._wordlist_cache: list[str] | None = None

    @staticmethod
    def default_db_path() -> Path:
        db_path = Path(__file__).parent / "assets" / "dictionary.db"
        if not db_path.exists():
            raise FileNotFoundError(
                f"Bundled dictionary DB not found at: {db_path}. "
                "Expected src/assets/dictionary.db to exist."
            )
        return db_path

    def _resolved_db_path(self) -> Path:
        if self._db_path is None:
            return self.default_db_path()
        return Path(self._db_path).expanduser().resolve()

    def _resolved_wordlist_path(self) -> Path:
        """Prefer a sidecar wordlist next to the DB when present.

        For the bundled DB (default path), this resolves to src/assets/wordlist.txt.
        For custom DB paths (tests, tooling), this resolves to <db_dir>/wordlist.txt.
        """

        db_path = self._resolved_db_path()

        try:
            bundled_db = self.default_db_path().resolve()
        except FileNotFoundError:
            bundled_db = None

        if bundled_db is not None and db_path == bundled_db:
            return Path(__file__).parent / "assets" / "wordlist.txt"

        return db_path.with_name("wordlist.txt")

    def open(self) -> None:
        if self._conn is not None:
            return

        db_path = self._resolved_db_path()
        if not db_path.exists():
            raise FileNotFoundError(f"Dictionary DB not found at: {db_path}")

        # Open read-only, keep a single connection.
        uri = f"file:{db_path.as_posix()}?mode=ro"
        self._conn = sqlite3.connect(uri, uri=True, check_same_thread=False)

    def lookup(self, lemma: str) -> dict | None:
        if not lemma:
            return None

        self.open()
        assert self._conn is not None

        row = self._conn.execute(
            "SELECT payload_json FROM entries WHERE lemma = ?", (lemma,)
        ).fetchone()
        if row is None:
            return None

        try:
            return json.loads(row[0])
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON payload for lemma={lemma!r}") from exc

    def load_wordlist(self) -> list[str]:
        if self._wordlist_cache is not None:
            return self._wordlist_cache

        wordlist_path = self._resolved_wordlist_path()
        if wordlist_path.exists():
            words: list[str] = []
            with wordlist_path.open("r", encoding="utf-8") as f:
                for line in f:
                    w = line.strip("\n").strip()
                    if w:
                        words.append(w)
            # wordlist.txt is written in sorted order, but enforce it for safety.
            words.sort()
            self._wordlist_cache = words
            return words

        # Fallback: query DB for lemmas.
        self.open()
        assert self._conn is not None

        rows = self._conn.execute("SELECT lemma FROM entries ORDER BY lemma").fetchall()
        words = [r[0] for r in rows if r and r[0]]
        self._wordlist_cache = words
        return words
