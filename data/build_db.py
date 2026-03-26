"""Build a bundled offline dictionary DB from WordNet (wn) into SQLite.

This script is intended to run at build time (network allowed if downloading
the lexicon). The resulting SQLite DB and wordlist are bundled as offline
assets and must be queryable without any network at runtime.
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import tempfile
from collections.abc import Iterable
from dataclasses import dataclass

import wn


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build WordNet -> SQLite dictionary DB"
    )
    parser.add_argument("--lexicon", default="oewn:2025+", help="wn lexicon specifier")
    parser.add_argument(
        "--output", default="src/assets/dictionary.db", help="output SQLite DB path"
    )
    parser.add_argument(
        "--sample",
        type=int,
        default=None,
        metavar="N",
        help="if set, build only N lemmas for fast verification",
    )
    parser.add_argument(
        "--no-download",
        action="store_true",
        help="do not download the lexicon; error if missing locally",
    )
    return parser.parse_args(argv)


def _ensure_lexicon_available(lexicon: str, *, no_download: bool) -> wn.Wordnet:
    if not no_download:
        # Allowed to use network during build.
        wn.download(lexicon)
    try:
        return wn.Wordnet(lexicon)
    except Exception as exc:  # noqa: BLE001 - wn raises custom errors
        msg = (
            f"Failed to load lexicon '{lexicon}'. "
            + ("--no-download was set; " if no_download else "")
            + f"original_error={exc!r}"
        )
        raise RuntimeError(msg) from exc


def _wordlist_path_for_db(db_path: str) -> str:
    return os.path.join(os.path.dirname(os.path.abspath(db_path)), "wordlist.txt")


def _maybe_call(value):
    return value() if callable(value) else value


@dataclass
class _SenseAgg:
    pos: str
    definition: str | None
    examples: set[str]


def _iter_sense_rows(
    word,
    *,
    synonyms: set[str] | None = None,
    antonyms: set[str] | None = None,
) -> Iterable[tuple[str, str | None, list[str]]]:
    # Word API per wn docs: word.senses() -> list[Sense]
    for sense in word.senses():
        synset = sense.synset()

        if synonyms is not None:
            try:
                synset_words_attr = getattr(synset, "words", None)
                synset_words = _maybe_call(synset_words_attr)
            except Exception:  # noqa: BLE001 - wn may raise custom errors
                synset_words = None

            if synset_words and isinstance(synset_words, Iterable):
                for w in synset_words:
                    try:
                        lemma_attr = getattr(w, "lemma", None)
                        lemma_val = _maybe_call(lemma_attr)
                    except Exception:  # noqa: BLE001
                        continue
                    if lemma_val:
                        synonyms.add(str(lemma_val))

        if antonyms is not None:
            try:
                related = sense.get_related("antonym")
            except Exception:  # noqa: BLE001
                related = None

            if related and isinstance(related, Iterable):
                for rel in related:
                    try:
                        rel_word = rel.word()
                        rel_lemma = rel_word.lemma()
                    except Exception:  # noqa: BLE001
                        continue
                    if rel_lemma:
                        antonyms.add(str(rel_lemma))
        pos = getattr(synset, "pos", None)
        pos = _maybe_call(pos)
        if pos is None:
            pos = "?"

        definition_attr = getattr(synset, "definition", None)
        definition_val = (
            _maybe_call(definition_attr) if definition_attr is not None else None
        )
        definition = str(definition_val) if definition_val is not None else None

        # Robust example extraction: WordNet may attach examples to either
        # the Sense or the Synset depending on lexicon implementation.
        examples_srcs: list[object] = []
        for obj in (sense, synset):
            try:
                examples_attr = getattr(obj, "examples", None)
                if examples_attr is None:
                    continue
                examples_val = _maybe_call(examples_attr)
            except Exception:  # noqa: BLE001 - wn may raise custom errors
                continue
            if examples_val is not None:
                examples_srcs.append(examples_val)

        examples: list[str] = []
        for src in examples_srcs:
            # Strings are iterable but represent a single example.
            if isinstance(src, (str, bytes)):
                s = str(src)
                if s:
                    examples.append(s)
                continue

            if isinstance(src, Iterable):
                for item in src:
                    if not item:
                        continue
                    s = str(item)
                    if s:
                        examples.append(s)
            else:
                s = str(src)
                if s:
                    examples.append(s)

        yield (str(pos), definition, sorted(set(examples)))


def _build_payloads(
    en: wn.Wordnet, *, sample: int | None
) -> tuple[dict[str, dict], list[str]]:
    """Return mapping lemma -> JSON payload dict and a sorted lemma list."""
    lemma_to_senses: dict[str, dict[tuple[str, str | None], _SenseAgg]] = {}
    lemma_to_synonyms: dict[str, set[str]] = {}
    lemma_to_antonyms: dict[str, set[str]] = {}
    all_lemmas: set[str] = set()

    if sample is not None:
        if sample <= 0:
            return ({}, [])

        words = list(en.words())
        all_lemmas = {w.lemma() for w in words}
        sorted_lemmas = sorted(all_lemmas)
        sample_lemmas = set(sorted_lemmas[:sample])

        for word in words:
            lemma = word.lemma()
            if lemma not in sample_lemmas:
                continue
            senses_by_key = lemma_to_senses.setdefault(lemma, {})
            syn_set = lemma_to_synonyms.setdefault(lemma, set())
            ant_set = lemma_to_antonyms.setdefault(lemma, set())
            for pos, definition, examples in _iter_sense_rows(
                word, synonyms=syn_set, antonyms=ant_set
            ):
                key = (pos, definition)
                agg = senses_by_key.get(key)
                if agg is None:
                    agg = _SenseAgg(pos=pos, definition=definition, examples=set())
                    senses_by_key[key] = agg
                agg.examples.update(examples)

        final_lemmas = sorted(sample_lemmas)
    else:
        for word in en.words():
            lemma = word.lemma()
            all_lemmas.add(lemma)
            senses_by_key = lemma_to_senses.setdefault(lemma, {})
            syn_set = lemma_to_synonyms.setdefault(lemma, set())
            ant_set = lemma_to_antonyms.setdefault(lemma, set())
            for pos, definition, examples in _iter_sense_rows(
                word, synonyms=syn_set, antonyms=ant_set
            ):
                key = (pos, definition)
                agg = senses_by_key.get(key)
                if agg is None:
                    agg = _SenseAgg(pos=pos, definition=definition, examples=set())
                    senses_by_key[key] = agg
                agg.examples.update(examples)

        final_lemmas = sorted(all_lemmas)

    payloads: dict[str, dict] = {}
    for lemma in final_lemmas:
        senses_by_key = lemma_to_senses.get(lemma, {})
        senses_list: list[dict] = []
        for (pos, definition), agg in sorted(
            senses_by_key.items(), key=lambda kv: (kv[0][0], kv[0][1] or "")
        ):
            senses_list.append(
                {
                    "pos": pos,
                    "definition": definition,
                    "examples": sorted(agg.examples),
                }
            )
        payloads[lemma] = {
            "lemma": lemma,
            "senses": senses_list,
            "synonyms": sorted(lemma_to_synonyms.get(lemma, set())),
            "antonyms": sorted(lemma_to_antonyms.get(lemma, set())),
        }

    return payloads, final_lemmas


def _init_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS entries (
          lemma TEXT PRIMARY KEY,
          payload_json TEXT NOT NULL
        )
        """
    )


def _write_db(db_path: str, payloads: dict[str, dict], *, lexicon: str) -> int:
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # Write to a temp file then replace for atomic-ish updates.
    tmp_dir = os.path.dirname(os.path.abspath(db_path))
    with tempfile.NamedTemporaryFile(
        prefix="dictionary-", suffix=".db", dir=tmp_dir, delete=False
    ) as tf:
        tmp_path = tf.name

    try:
        conn = sqlite3.connect(tmp_path)
        try:
            conn.execute("PRAGMA journal_mode=OFF")
            conn.execute("PRAGMA synchronous=OFF")
            _init_schema(conn)
            conn.execute("BEGIN")

            # Insert in deterministic order.
            rows: list[tuple[str, str]] = []
            for lemma in sorted(payloads.keys()):
                payload = payloads[lemma]
                rows.append(
                    (
                        lemma,
                        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
                    )
                )
            conn.executemany(
                "INSERT INTO entries (lemma, payload_json) VALUES (?, ?)", rows
            )
            conn.execute("COMMIT")

            (count,) = conn.execute("SELECT COUNT(*) FROM entries").fetchone()
            entries_count = int(count)
        finally:
            conn.close()

        os.replace(tmp_path, db_path)
        return entries_count
    except Exception:
        # Clean up temp file if any error.
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def _write_wordlist(wordlist_path: str, lemmas: list[str]) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(wordlist_path)), exist_ok=True)
    with open(wordlist_path, "w", encoding="utf-8", newline="\n") as f:
        for lemma in lemmas:
            f.write(lemma)
            f.write("\n")


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(sys.argv[1:] if argv is None else argv)

    try:
        en = _ensure_lexicon_available(args.lexicon, no_download=args.no_download)
    except Exception as exc:  # noqa: BLE001
        print(str(exc), file=sys.stderr)
        return 2

    payloads, lemmas = _build_payloads(en, sample=args.sample)

    try:
        entries_count = _write_db(args.output, payloads, lexicon=args.lexicon)
    except Exception as exc:  # noqa: BLE001
        print(f"Failed to write db: {exc!r}", file=sys.stderr)
        return 3

    wordlist_path = _wordlist_path_for_db(args.output)
    try:
        _write_wordlist(wordlist_path, lemmas)
    except Exception as exc:  # noqa: BLE001
        print(f"Failed to write wordlist: {exc!r}", file=sys.stderr)
        return 4

    print(f"wordlist_path={wordlist_path}")
    print(f"entries_count={entries_count}")
    print(f"lexicon={args.lexicon}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
