# Technology Stack

**Analysis Date:** 2026-03-26

## Languages

**Primary:**
- Python 3.13 - Core application language, specified in `.python-version`

## Runtime

**Environment:**
- Python 3.13+

**Package Manager:**
- pip/setuptools via pyproject.toml
- Lockfile: Not detected (uses uv-compatible pyproject.toml)

## Frameworks

**Core:**
- Standard Library only - No external frameworks currently used

**Testing:**
- Not detected

**Build/Dev:**
- Not detected

## Key Dependencies

**Critical:**
- None - Project currently uses only Python standard library

**Infrastructure:**
- None

## Configuration

**Environment:**
- `.python-version` - Specifies Python 3.13
- No environment variables currently required or documented

**Build:**
- `pyproject.toml` - Modern Python project configuration
  - Project name: dictor
  - Version: 0.1.0
  - Requires Python >= 3.13
  - Empty dependencies list

## Platform Requirements

**Development:**
- Python 3.13 or later
- Standard development tools (pip, venv)

**Production:**
- Python 3.13 or later
- No external service dependencies detected

## Entry Point

- `main.py` - Primary executable, contains `main()` function invoked via `if __name__ == "__main__"`

---

*Stack analysis: 2026-03-26*
