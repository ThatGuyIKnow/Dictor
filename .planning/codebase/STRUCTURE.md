# Codebase Structure

**Analysis Date:** 2026-03-26

## Directory Layout

```
/home/workbox/Projects/Dictor/
├── main.py             # Entry point
├── pyproject.toml      # Python project metadata
├── .python-version     # Python version constraint
├── README.md           # Project documentation
├── .gitignore          # Git ignore rules
└── .planning/          # Planning and documentation
    └── codebase/       # Architecture documents
```

## Directory Purposes

**Project Root:**
- Purpose: Main project container
- Contains: Entry point, configuration, documentation
- Key files: `main.py`, `pyproject.toml`

**.planning/codebase/:**
- Purpose: Architecture and design documentation
- Contains: ARCHITECTURE.md, STRUCTURE.md, and other analysis documents
- Generated: Yes
- Committed: Yes

## Key File Locations

**Entry Points:**
- `main.py`: Primary script entry point

**Configuration:**
- `pyproject.toml`: Python project metadata and dependencies (currently empty)
- `.python-version`: Python version requirement (3.13)

**Documentation:**
- `README.md`: Project overview (currently empty)

## Naming Conventions

**Files:**
- `main.py`: Entry point script uses lowercase with underscores
- Configuration files use standard Python naming (pyproject.toml, .gitignore)

**Directories:**
- `.planning/`: Hidden directory for planning documents (dot-prefix convention)
- `codebase/`: Lowercase descriptive name for architecture documents

## Where to Add New Code

**New Feature Implementation:**
- If simple functionality: Add to `main.py` initially
- If becoming complex: Create new modules in project root or new subdirectory

**New Modules/Packages:**
- Create new `.py` files in project root or organize into logical subdirectories (e.g., `src/`, `lib/`, `dictor/`)

**Utilities and Helpers:**
- Shared utilities: Create `utils.py` or `helpers.py` in project root or subdirectory
- Strongly typed utilities: Consider module-specific files as codebase grows

**Tests:**
- Test files: Create `tests/` directory with pattern `test_*.py` or `*_test.py`
- Example: `tests/test_main.py` for testing `main.py`

## Special Directories

**.git:**
- Purpose: Version control metadata
- Generated: Yes
- Committed: No (part of git internals)

**.claude:**
- Purpose: Claude AI-related context and configuration
- Generated: Yes
- Committed: No

**.planning:**
- Purpose: Project planning and architectural documentation
- Generated: Yes
- Committed: Yes

## Current Project State

This is an early-stage project with minimal structure. The recommended approach for expansion:

1. If building a CLI: Consider `argparse` and organize CLI commands into `cli/` subdirectory
2. If building a library: Reorganize into `dictor/` package directory with `__init__.py`
3. If becoming larger: Adopt standard package structure:
   ```
   dictor/
   ├── __init__.py
   ├── main.py or cli.py
   ├── core/
   ├── utils/
   └── config/
   tests/
   docs/
   ```

---

*Structure analysis: 2026-03-26*
