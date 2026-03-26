from __future__ import annotations

import ast
from pathlib import Path


def test_ui_app_accepts_up_down_and_escape_keys() -> None:
    src_path = Path("src/ui/app.py")
    src = src_path.read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(src_path))

    # Find: if <key> not in {...}: return
    allowed_sets: list[set[str]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Compare):
            continue
        if len(node.ops) != 1 or not isinstance(node.ops[0], ast.NotIn):
            continue
        if isinstance(node.left, ast.Attribute):
            if node.left.attr != "key":
                continue
        elif isinstance(node.left, ast.Name):
            if node.left.id != "key":
                continue
        else:
            continue
        if len(node.comparators) != 1:
            continue
        comp = node.comparators[0]
        if not isinstance(comp, (ast.Set, ast.Tuple, ast.List)):
            continue

        values: set[str] = set()
        for elt in comp.elts:
            if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                values.add(elt.value)
        if values:
            allowed_sets.append(values)

    assert allowed_sets, "Could not find the keyboard allowlist in src/ui/app.py"
    allowed = set().union(*allowed_sets)
    assert {"Up", "Down", "Escape", "ArrowUp", "ArrowDown"}.issubset(allowed)


def test_ui_app_suggestion_rows_are_clickable() -> None:
    src = Path("src/ui/app.py").read_text(encoding="utf-8")
    assert "on_click=_on_suggestion_click" in src
