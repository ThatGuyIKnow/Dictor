# Phase 04: AppImage Packaging — Research

**Date:** 2026-03-27
**Purpose:** Identify the safest way to ship Dictor as a self-contained AppImage that runs on a clean Ubuntu 20.04 system with bundled dictionary data and <2s “ready” startup.

## Locked constraints (from .planning/PROJECT.md + .planning/STATE.md)

- **Offline-first runtime:** no network operations in runtime code.
- **Bundled data:** dictionary DB + wordlist are committed under `src/assets/` and must be accessible inside the packaged app.
- **Async-only UI pattern:** no `threading.Thread`; keep `page.run_task()` + `asyncio.to_thread()`.
- **Target compatibility:** validate on Ubuntu 20.04 (glibc 2.31) because it is the lowest supported baseline.

## Domain findings

### 1) AppImage packaging model

AppImages are produced from an **AppDir** folder structure, then converted into a single `.AppImage` file using `appimagetool`.

Minimum structure:

```
Dictor.AppDir/
  AppRun
  dictor.desktop
  dictor.svg
  usr/
    bin/<app>
    share/dictor/assets/{dictionary.db,wordlist.txt}
```

`AppRun` is the real entrypoint for execution. It is the right place to set environment variables that make the app relocatable (no hardcoded paths).

### 2) AppImage runtime constraints (FUSE)

Some environments lack FUSE, which can prevent direct execution of AppImages.

For **automated verification** (CI/docker), use:

- `APPIMAGE_EXTRACT_AND_RUN=1` when running the AppImage.

This makes the AppImage self-extract and run without requiring FUSE.

### 3) Dictor asset resolution is currently path-sensitive

`src/dictionary.py` currently resolves bundled assets via `Path(__file__).parent / "assets" / ...`.

That may break in packaged layouts where:
- sources are relocated, or
- the runtime layout is not `src/assets/...`.

**Packaging-safe approach:** introduce an environment-driven asset root:

- `DICTOR_ASSETS_DIR=/path/to/assets` (highest priority)
- or, inside AppImage, derive from `$APPDIR/usr/share/dictor/assets`

Then update `DictionaryStore.default_db_path()` to use those before falling back to the repo path.

### 4) Verification strategy that does not require a GUI

To validate “bundled data” and “ready within 2s” on a clean system without needing an X server, add a headless smoke mode:

- `DICTOR_SMOKE=1 uv run python main.py` (dev)
- `DICTOR_SMOKE=1 APPIMAGE_EXTRACT_AND_RUN=1 ./Dictor.AppImage` (packaged)

Smoke mode should:
- load the dictionary wordlist (same code path as the UI)
- perform a lookup (e.g., `dog`)
- print machine-readable metrics like `smoke_ok=1` and `smoke_ms=...`
- **exit non-zero if `smoke_ms > 2000`** to enforce the Phase 04 performance requirement

### 5) Build compatibility guidance

To avoid glibc incompatibilities, the *final AppImage payload* should be built on Ubuntu 20.04.

Practical approach:
- Use a Dockerized Ubuntu 20.04 builder to run `uv run flet build linux ...`.
- Then assemble the AppDir + run `appimagetool` in the same container.

## Common pitfalls / gotchas

- **FUSE dependency:** AppImages may fail to run in minimal environments; prefer `APPIMAGE_EXTRACT_AND_RUN=1` for automated checks.
- **Hardcoded paths:** anything like `.../src/assets/...` inside the packaged app will break portability. Use env + `$APPDIR`.
- **Build time:** Flet’s Linux build can be slow due to Flutter/toolchain downloads; scripts should be deterministic even if they take time.
