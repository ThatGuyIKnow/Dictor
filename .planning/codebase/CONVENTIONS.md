# Coding Conventions

**Analysis Date:** 2026-03-26

## Naming Patterns

**Files:**
- Lowercase with underscores for module names (e.g., `main.py`)
- Single-word entry point `main.py` at project root

**Functions:**
- Snake_case for function names (e.g., `def main():`)
- Descriptive names indicating purpose

**Variables:**
- Snake_case for variable names
- Not yet established - minimal codebase

**Types:**
- Not yet established - no type annotations currently in use

## Code Style

**Formatting:**
- No formatter configured (PEP 8 assumed as baseline)
- Standard indentation implied (4 spaces per Python convention)

**Linting:**
- No linter configured (flake8, ruff, pylint not present)
- Recommend adding ruff or flake8 for PEP 8 compliance

## Import Organization

**Order:**
- Not yet established due to minimal imports
- Standard Python convention: standard library imports first, then third-party, then local

**Path Aliases:**
- Not applicable - no aliases configured in current codebase

## Error Handling

**Patterns:**
- Not yet established in current codebase
- No error handling visible in `main.py`

## Logging

**Framework:**
- Not configured - only `print()` visible in current code
- Recommend implementing logging module for production code

**Patterns:**
- Currently using `print()` for output (e.g., `print("Hello from dictor!")` in `main.py`)

## Comments

**When to Comment:**
- Not yet established in codebase
- No comments or docstrings present

**JSDoc/TSDoc:**
- Not applicable - Python project using standard docstrings where needed

## Function Design

**Size:**
- Minimal functions in current state - `main()` is very simple

**Parameters:**
- Not yet established - `main()` takes no parameters

**Return Values:**
- Not yet established - `main()` has no return value

## Module Design

**Exports:**
- Entry point pattern: `if __name__ == "__main__":` guard used in `main.py`
- Single function entry point `main()`

**Barrel Files:**
- Not applicable - no package structure yet

---

*Convention analysis: 2026-03-26*
