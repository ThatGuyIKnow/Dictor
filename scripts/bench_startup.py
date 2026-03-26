"""Startup performance benchmark for Dictor.

Measures:
  - import time for src.dictionary
  - time to load the full wordlist into memory

This script must not perform any network access.
"""

from __future__ import annotations

import importlib
import sys
import time
from pathlib import Path


def _ms(seconds: float) -> int:
    return int(round(seconds * 1000))


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    t0 = time.perf_counter()
    dictionary_mod = importlib.import_module("src.dictionary")
    import_ms = _ms(time.perf_counter() - t0)

    DictionaryStore = getattr(dictionary_mod, "DictionaryStore")
    store = DictionaryStore()

    t1 = time.perf_counter()
    store.open()

    if store.lookup("dog") is None:
        print("lookup('dog') returned None", file=sys.stderr)
        return 2

    wordlist = store.load_wordlist()
    wordlist_ms = _ms(time.perf_counter() - t1)

    entries_count = len(wordlist)

    # Machine-readable output (stdout).
    print(f"import_ms={import_ms}")
    print(f"wordlist_ms={wordlist_ms}")
    print(f"entries_count={entries_count}")

    if import_ms > 2000:
        print(f"import_ms threshold exceeded: {import_ms} > 2000", file=sys.stderr)
        return 1
    if wordlist_ms > 200:
        print(f"wordlist_ms threshold exceeded: {wordlist_ms} > 200", file=sys.stderr)
        return 1
    if "dog" not in set(wordlist):
        print("wordlist missing lemma: dog", file=sys.stderr)
        return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
