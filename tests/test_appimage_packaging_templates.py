from __future__ import annotations

from pathlib import Path


def _read(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def test_apprun_exports_assets_dir() -> None:
    s = _read("packaging/appimage/AppRun")
    assert "export DICTOR_ASSETS_DIR=" in s
    assert "usr/share/dictor/assets" in s


def test_desktop_entry_has_required_fields() -> None:
    s = _read("packaging/appimage/dictor.desktop")
    assert "Name=Dictor" in s
    assert "Exec=Dictor" in s
    assert "Icon=dictor" in s
    assert "Terminal=false" in s


def test_verify_script_sets_extract_and_smoke_env() -> None:
    s = _read("scripts/verify_appimage_ubuntu2004.sh")
    assert "APPIMAGE_EXTRACT_AND_RUN=1" in s
    assert "DICTOR_SMOKE=1" in s
