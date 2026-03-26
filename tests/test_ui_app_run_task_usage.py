from __future__ import annotations

import ast
from pathlib import Path


def test_page_run_task_is_passed_coroutine_function_not_coroutine_object() -> None:
    """Regression test for flet.Page.run_task() API.

    Flet expects a coroutine *function* (e.g. `page.run_task(fn)`), not an
    already-created coroutine object (e.g. `page.run_task(fn())`). Passing a
    coroutine object crashes immediately at runtime with:
    `TypeError: handler must be a coroutine function`.
    """

    src_path = Path("src/ui/app.py")
    src = src_path.read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(src_path))

    bad: list[tuple[int, str]] = []

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if not isinstance(node.func, ast.Attribute):
            continue
        if node.func.attr != "run_task":
            continue
        if not node.args:
            continue

        first_arg = node.args[0]
        if isinstance(first_arg, ast.Call):
            segment = ast.get_source_segment(src, node) or "page.run_task(<unknown>)"
            bad.append((node.lineno, segment.strip()))

    assert not bad, (
        "page.run_task must be passed a coroutine function (no parentheses). "
        "Found coroutine objects passed to run_task:\n"
        + "\n".join(f"- line {lineno}: {segment}" for lineno, segment in bad)
    )
