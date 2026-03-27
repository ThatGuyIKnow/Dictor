from __future__ import annotations

from pathlib import Path


def test_ui_app_phase_05_layout_polish_contract_strings_present() -> None:
    src = Path("src/ui/app.py").read_text(encoding="utf-8")

    # Horizontal layout: main content uses a Row.
    assert "ft.Row(" in src

    # 1/3–2/3 split.
    assert "expand=1" in src
    assert "expand=2" in src

    # Left panel overflow hidden.
    assert "clip_behavior=ft.ClipBehavior.HARD_EDGE" in src

    # Left panel blackish background.
    assert "ft.Colors.with_opacity(0.92, ft.Colors.BLACK)" in src

    # Rounded bottom corners.
    assert "ft.border_radius.only" in src
    assert "bottom_left" in src
    assert "bottom_right" in src

    # SearchSession auto-preview enabled.
    assert "auto_preview_top=True" in src
