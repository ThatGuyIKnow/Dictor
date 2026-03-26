from __future__ import annotations

import asyncio

import flet as ft

from src.dictionary import DictionaryStore


def main(page: ft.Page) -> None:
    page.title = "Dictor"

    search = ft.TextField(hint_text="Type a word…", autofocus=True)
    status = ft.Text("Loading dictionary…")

    # Add controls exactly once at startup.
    page.add(search, status)

    store = DictionaryStore()

    async def load_wordlist() -> None:
        try:
            wordlist = await asyncio.to_thread(store.load_wordlist)
            status.value = f"Dictionary ready (entries={len(wordlist)})"
        except Exception as exc:  # noqa: BLE001
            status.value = f"Failed to load dictionary: {exc!r}"
        status.update()

    # Load dictionary assets without blocking UI responsiveness.
    page.run_task(load_wordlist)
