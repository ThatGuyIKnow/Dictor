from __future__ import annotations

import os
import sys
import time


def _run_smoke() -> int:
    start = time.monotonic()

    try:
        from src.dictionary import DictionaryStore

        store = DictionaryStore()
        wordlist = store.load_wordlist()
        payload = store.lookup("dog")

        smoke_ms = int((time.monotonic() - start) * 1000)
        print("smoke_ok=1")
        print(f"smoke_ms={smoke_ms}")
        print(f"wordlist_len={len(wordlist)}")
        if payload is not None:
            print("dog_found=1")

        if smoke_ms > 2000:
            print("smoke_budget_exceeded=1")
            return 1

        return 0
    except Exception as exc:  # noqa: BLE001
        print("smoke_ok=0")
        print(repr(exc))
        return 1


def main() -> None:
    if os.environ.get("DICTOR_SMOKE") == "1":
        raise SystemExit(_run_smoke())

    import flet as ft

    from src.ui.app import main as ui_main

    ft.app(target=ui_main)


if __name__ == "__main__":
    main()
