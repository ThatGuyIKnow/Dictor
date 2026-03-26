"""Fast offline integrity verification for bundled dictionary assets.

This verifier must NOT perform any network operations.
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path


def _fail(msg: str) -> int:
    print(msg, file=sys.stderr)
    return 1


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    db_path = repo_root / "src" / "assets" / "dictionary.db"
    wordlist_path = repo_root / "src" / "assets" / "wordlist.txt"

    if not db_path.exists():
        return _fail(f"Missing DB: {db_path}")

    # Basic SQLite header check.
    header = db_path.read_bytes()[:16]
    if header != b"SQLite format 3\x00":
        return _fail(f"Not a SQLite DB (bad header): {db_path}")

    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    except Exception as exc:  # noqa: BLE001
        return _fail(f"Failed to open DB: {db_path} ({exc!r})")

    try:
        # Table exists.
        row = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='entries'"
        ).fetchone()
        if row is None:
            return _fail("Missing required table: entries")

        # Scale sanity check.
        (count,) = conn.execute("SELECT COUNT(*) FROM entries").fetchone()
        if int(count) <= 100_000:
            return _fail(f"Unexpected entries count (expected > 100000): {count}")

        # Sample payload sanity.
        row = conn.execute(
            "SELECT payload_json FROM entries WHERE lemma = ?", ("dog",)
        ).fetchone()
        if row is None:
            return _fail("Missing required lemma: dog")

        payload = json.loads(row[0])
        senses = payload.get("senses", [])
        if not isinstance(senses, list) or not senses:
            return _fail("Lemma 'dog' has no senses payload")

        if "synonyms" not in payload or "antonyms" not in payload:
            return _fail("Lemma 'dog' payload missing synonyms/antonyms keys")

        synonyms = payload.get("synonyms")
        if not isinstance(synonyms, list) or not synonyms:
            return _fail("Lemma 'dog' payload synonyms is not a non-empty list")
        if not all(isinstance(s, str) for s in synonyms):
            return _fail("Lemma 'dog' payload synonyms contains non-string items")
        if "domestic dog" not in synonyms:
            return _fail("Lemma 'dog' payload synonyms missing: domestic dog")

        antonyms = payload.get("antonyms")
        if not isinstance(antonyms, list):
            return _fail("Lemma 'dog' payload antonyms is not a list")
        if not all(isinstance(a, str) for a in antonyms):
            return _fail("Lemma 'dog' payload antonyms contains non-string items")

        has_definition = any(
            isinstance(s.get("definition"), str) and s["definition"].strip()
            for s in senses
            if isinstance(s, dict)
        )
        if not has_definition:
            return _fail("Lemma 'dog' payload contains no non-empty definition")

        # Assert examples exist somewhere in the bundled DB.
        like_pat = '%"examples":["%'
        (entries_with_examples,) = conn.execute(
            "SELECT COUNT(*) FROM entries WHERE payload_json LIKE ?",
            (like_pat,),
        ).fetchone()
        entries_with_examples = int(entries_with_examples)
        print(f"entries_with_examples={entries_with_examples}")
        if entries_with_examples == 0:
            return _fail(
                "Bundled DB contains zero example sentences (expected at least one). "
                "This blocks DEFN-03; rebuild assets after fixing build-time extraction."
            )

        row = conn.execute(
            "SELECT lemma, payload_json FROM entries WHERE payload_json LIKE ? LIMIT 1",
            (like_pat,),
        ).fetchone()
        if row is None:
            return _fail("Expected at least one entry with examples, but none found")

        example_lemma, example_payload_json = row
        try:
            example_payload = json.loads(example_payload_json)
        except Exception as exc:  # noqa: BLE001
            return _fail(
                f"Failed to parse example payload_json for lemma={example_lemma!r}: {exc!r}"
            )

        example_senses = example_payload.get("senses", [])
        has_examples = any(
            isinstance(s, dict)
            and isinstance(s.get("examples"), list)
            and any(isinstance(e, str) and e.strip() for e in s["examples"])
            for s in example_senses
        )
        if not has_examples:
            return _fail(
                f"Example lemma payload had examples-like JSON but no non-empty examples: {example_lemma}"
            )

        print(f"example_lemma={example_lemma}")
    finally:
        conn.close()

    if not wordlist_path.exists():
        return _fail(f"Missing wordlist: {wordlist_path}")

    lines = 0
    found_dog = False
    with wordlist_path.open("r", encoding="utf-8") as f:
        for line in f:
            lines += 1
            if line == "dog\n" or line.rstrip("\n") == "dog":
                found_dog = True

    if lines <= 100_000:
        return _fail(f"Unexpected wordlist line count (expected > 100000): {lines}")
    if not found_dog:
        return _fail("Wordlist missing lemma as full line: dog")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
