from __future__ import annotations

import sys
import statistics
import time
from pathlib import Path

# When invoked as `python scripts/bench_search.py`, Python puts `scripts/` on
# sys.path but not the repo root, so ensure the package import works.
REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.dictionary import DictionaryStore
from src.search_engine import SearchEngine


def main() -> int:
    wordlist = DictionaryStore().load_wordlist()
    engine = SearchEngine(wordlist)

    # Warm-up
    engine.suggest("definition")

    durations_ms: list[float] = []
    for _ in range(50):
        start = time.perf_counter()
        engine.suggest("definition")
        end = time.perf_counter()
        durations_ms.append((end - start) * 1000.0)

    p50_ms = int(round(statistics.median(durations_ms)))
    print(f"suggest_ms_p50={p50_ms}")
    print(f"entries_count={len(wordlist)}")

    return 0 if p50_ms <= 50 else 1


if __name__ == "__main__":
    raise SystemExit(main())
