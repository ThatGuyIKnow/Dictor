from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path


def _create_fixture_assets_dir(assets_dir: Path) -> None:
    assets_dir.mkdir(parents=True, exist_ok=True)

    db_path = assets_dir / "dictionary.db"
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "CREATE TABLE entries(lemma TEXT PRIMARY KEY, payload_json TEXT NOT NULL)"
        )
        conn.executemany(
            "INSERT INTO entries (lemma, payload_json) VALUES (?, ?)",
            [
                ("dog", json.dumps({"lemma": "dog", "senses": []})),
                ("cat", json.dumps({"lemma": "cat", "senses": []})),
            ],
        )
        conn.commit()
    finally:
        conn.close()

    (assets_dir / "wordlist.txt").write_text("cat\ndog\n", encoding="utf-8")


def test_smoke_mode_runs_headless_against_fixture_db(tmp_path: Path) -> None:
    assets_dir = tmp_path / "assets"
    _create_fixture_assets_dir(assets_dir)

    repo_root = Path(__file__).resolve().parents[1]
    env = os.environ.copy()
    env["DICTOR_SMOKE"] = "1"
    env["DICTOR_ASSETS_DIR"] = str(assets_dir)
    env.pop("APPDIR", None)

    proc = subprocess.run(
        [sys.executable, "main.py"],
        cwd=repo_root,
        env=env,
        capture_output=True,
        text=True,
        timeout=5,
    )

    assert proc.returncode == 0, (
        f"smoke mode failed:\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
    )
    assert "smoke_ok=1" in proc.stdout
    assert "dog_found=1" in proc.stdout
    assert "smoke_ms=" in proc.stdout
    assert "wordlist_len=" in proc.stdout
