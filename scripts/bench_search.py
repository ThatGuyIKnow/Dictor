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

    engine.suggest("definaton")

    def measure_p50_ms(query: str, *, runs: int = 50) -> int:
        durations_ms: list[float] = []
        for _ in range(runs):
            start = time.perf_counter()
            engine.suggest(query)
            end = time.perf_counter()
            durations_ms.append((end - start) * 1000.0)
        return int(round(statistics.median(durations_ms)))

    p50_exact_ms = measure_p50_ms("definition", runs=50)
    p50_fuzzy_ms = measure_p50_ms("definaton", runs=50)

    print(f"suggest_exact_ms_p50={p50_exact_ms}")
    print(f"suggest_fuzzy_ms_p50={p50_fuzzy_ms}")
    print(f"entries_count={len(wordlist)}")

    return 0 if (p50_exact_ms <= 50 and p50_fuzzy_ms <= 150) else 1


if __name__ == "__main__":
    raise SystemExit(main())
