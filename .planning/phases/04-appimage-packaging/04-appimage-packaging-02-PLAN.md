---
phase: 04-appimage-packaging
plan: 02
type: execute
wave: 2
depends_on:
  - 04-appimage-packaging-01
files_modified:
  - packaging/appimage/AppRun
  - packaging/appimage/dictor.desktop
  - packaging/appimage/dictor.svg
  - scripts/build_appimage_ubuntu2004.sh
  - scripts/verify_appimage_ubuntu2004.sh
  - tests/test_appimage_packaging_templates.py
autonomous: true
requirements:
  - PKG-01
must_haves:
  truths:
    - "The repo can build a Dictor AppImage in an Ubuntu 20.04 environment"
    - "The built AppImage contains dictionary.db and wordlist.txt internally"
    - "The built AppImage passes DICTOR_SMOKE verification when run on Ubuntu 20.04 without extra packages (using APPIMAGE_EXTRACT_AND_RUN=1)"
  artifacts:
    - path: "scripts/build_appimage_ubuntu2004.sh"
      provides: "Reproducible AppImage build in a Dockerized Ubuntu 20.04 environment"
      contains: "ubuntu:20.04"
    - path: "scripts/verify_appimage_ubuntu2004.sh"
      provides: "Automated Ubuntu 20.04 smoke verification for the produced AppImage"
      contains: "APPIMAGE_EXTRACT_AND_RUN=1"
    - path: "packaging/appimage/AppRun"
      provides: "AppImage entrypoint exporting DICTOR_ASSETS_DIR"
      contains: "DICTOR_ASSETS_DIR"
  key_links:
    - from: "packaging/appimage/AppRun"
      to: "src/dictionary.py"
      via: "DICTOR_ASSETS_DIR points to usr/share/dictor/assets"
      pattern: "usr/share/dictor/assets"
    - from: "scripts/verify_appimage_ubuntu2004.sh"
      to: "main.py"
      via: "DICTOR_SMOKE=1"
      pattern: "DICTOR_SMOKE=1"
---

<objective>
Add a reproducible Ubuntu 20.04 AppImage build + verification pipeline: build Dictor’s Linux bundle, assemble an AppDir with bundled dictionary assets, convert it to an AppImage, and verify it headlessly on Ubuntu 20.04.

Purpose: Phase 04’s highest risk is packaging correctness on a clean system.
Output: Packaging templates + Dockerized build script + automated smoke verification script.
</objective>

<execution_context>
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/workflows/execute-plan.md
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/ROADMAP.md
@.planning/phases/04-appimage-packaging/04-RESEARCH.md

Runtime contracts this plan relies on:
@main.py
@src/dictionary.py

New files created by this plan:
@packaging/appimage/
@scripts/build_appimage_ubuntu2004.sh
@scripts/verify_appimage_ubuntu2004.sh
</context>

<tasks>

<task type="auto">
  <name>Task 1: Create AppDir templates (AppRun + .desktop + icon) and a Dockerized Ubuntu 20.04 AppImage build script</name>
  <files>packaging/appimage/AppRun, packaging/appimage/dictor.desktop, packaging/appimage/dictor.svg, scripts/build_appimage_ubuntu2004.sh</files>
  <read_first>
    - .planning/phases/04-appimage-packaging/04-RESEARCH.md
    - src/dictionary.py
    - main.py
  </read_first>
  <action>
    A) Create AppDir templates under `packaging/appimage/`:

    1) `packaging/appimage/dictor.desktop`
       - Must contain (minimum):
         - `[Desktop Entry]`
         - `Name=Dictor`
         - `Exec=Dictor`
         - `Icon=dictor`
         - `Type=Application`
         - `Categories=Utility;`
         - `Terminal=false`

    2) `packaging/appimage/dictor.svg`
       - A simple SVG icon (text-based) named `dictor.svg`.
       - Keep it minimal; correctness matters more than aesthetics.

    3) `packaging/appimage/AppRun`
       - POSIX shell script.
       - Must:
         - set `APPDIR` to the AppDir root (dirname of AppRun)
         - export `DICTOR_ASSETS_DIR="$APPDIR/usr/share/dictor/assets"`
         - exec the bundled app binary at `$APPDIR/usr/bin/Dictor` passing through `"$@"`

    B) Create `scripts/build_appimage_ubuntu2004.sh` (host-run script) that builds the AppImage inside Docker.

    Script behavior (concrete contract):
    - Uses `ubuntu:20.04` as the build base image.
    - Mounts the repo into the container at `/work`.
    - Installs Linux desktop build dependencies required for Flet/Flutter Linux builds:
      - `clang`, `cmake`, `ninja-build`, `pkg-config`, `libgtk-3-dev`, `liblzma-dev`
      - plus `curl`, `ca-certificates`, `git`, `unzip`, `xz-utils`, `file`
    - Installs `uv` inside the container (download via curl) and runs:
      - `uv sync --frozen`
    - Builds the Linux bundle with Flet:
      - `uv run flet build linux --yes --compile-app --compile-packages --cleanup-app --cleanup-packages --project dictor --product Dictor --artifact Dictor -o /work/dist/flet-linux .`
    - Constructs an AppDir at `/work/dist/Dictor.AppDir`:
      - copies `packaging/appimage/AppRun`, `dictor.desktop`, `dictor.svg` into the AppDir root
      - copies the built Linux bundle directory contents into `/work/dist/Dictor.AppDir/usr/bin/`
        (IMPORTANT: preserve relative `./lib` and other siblings next to the `Dictor` executable)
      - copies `src/assets/dictionary.db` and `src/assets/wordlist.txt` into:
        `/work/dist/Dictor.AppDir/usr/share/dictor/assets/`
    - Downloads `appimagetool-x86_64.AppImage` inside the container and runs it to build:
      - `/work/dist/Dictor-x86_64.AppImage`
    - Prints (stdout) the final AppImage path on success.

    Implementation note:
    - If the built `Dictor` executable is not at the root of the Flet output, the script must fail fast with a clear error message.
    - Do NOT attempt to make the script “smart” beyond detecting the build output directory; we want determinism.
  </action>
  <acceptance_criteria>
    - packaging/appimage/dictor.desktop contains `Exec=Dictor` and `Icon=dictor`
    - packaging/appimage/AppRun exports `DICTOR_ASSETS_DIR="$APPDIR/usr/share/dictor/assets"`
    - scripts/build_appimage_ubuntu2004.sh references `ubuntu:20.04`
    - scripts/build_appimage_ubuntu2004.sh runs `uv run flet build linux` with `--artifact Dictor` and outputs to `dist/flet-linux`
    - scripts/build_appimage_ubuntu2004.sh creates `dist/Dictor.AppDir/usr/share/dictor/assets/` and copies dictionary.db + wordlist.txt into it
    - scripts/build_appimage_ubuntu2004.sh produces `dist/Dictor-x86_64.AppImage` (path referenced literally in script)
  </acceptance_criteria>
  <verify>
    <automated>bash -n scripts/build_appimage_ubuntu2004.sh</automated>
  </verify>
  <done>
    - A deterministic Dockerized build script exists that targets Ubuntu 20.04 and outputs an AppImage
  </done>
</task>

<task type="auto">
  <name>Task 2: Add Ubuntu 20.04 headless AppImage verification script + template regression tests</name>
  <files>scripts/verify_appimage_ubuntu2004.sh, tests/test_appimage_packaging_templates.py</files>
  <read_first>
    - main.py
    - scripts/build_appimage_ubuntu2004.sh
    - packaging/appimage/AppRun
  </read_first>
  <action>
    A) Create `scripts/verify_appimage_ubuntu2004.sh`.

    Script contract (machine-checkable):
    - Accepts a path to the AppImage (default: `dist/Dictor-x86_64.AppImage`).
    - Verifies the AppImage bundles the dictionary assets by extracting it:
      - Run: `<AppImage> --appimage-extract` (in a temp directory)
      - Assert the extracted files exist:
        - `squashfs-root/usr/share/dictor/assets/dictionary.db`
        - `squashfs-root/usr/share/dictor/assets/wordlist.txt`
    - Runs the AppImage inside an `ubuntu:20.04` container with *no extra apt installs* using env:
      - `APPIMAGE_EXTRACT_AND_RUN=1`
      - `DICTOR_SMOKE=1`
    - Asserts stdout contains:
      - `smoke_ok=1`
      - `smoke_ms=`
      - `smoke_budget_exceeded=1` must NOT be present
    - Exits non-zero on any failure.

    B) Add `tests/test_appimage_packaging_templates.py` (string-based regression test) that asserts:
    - `packaging/appimage/AppRun` contains:
      - `export DICTOR_ASSETS_DIR=`
      - `usr/share/dictor/assets`
    - `packaging/appimage/dictor.desktop` contains:
      - `Name=Dictor`
      - `Exec=Dictor`
      - `Icon=dictor`
      - `Terminal=false`
    - `scripts/verify_appimage_ubuntu2004.sh` contains `APPIMAGE_EXTRACT_AND_RUN=1` and `DICTOR_SMOKE=1`
  </action>
  <acceptance_criteria>
    - scripts/verify_appimage_ubuntu2004.sh extracts the AppImage and checks for bundled dictionary.db + wordlist.txt
    - scripts/verify_appimage_ubuntu2004.sh runs the AppImage in `ubuntu:20.04` with `APPIMAGE_EXTRACT_AND_RUN=1 DICTOR_SMOKE=1`
    - tests/test_appimage_packaging_templates.py exists and asserts all required strings
  </acceptance_criteria>
  <verify>
    <automated>uv run pytest -q && bash -n scripts/verify_appimage_ubuntu2004.sh</automated>
  </verify>
  <done>
    - The repo contains an automated clean-system verification workflow for the AppImage
  </done>
</task>

</tasks>

<verification>
  - `uv run pytest -q` passes
  - `bash -n scripts/build_appimage_ubuntu2004.sh scripts/verify_appimage_ubuntu2004.sh` exits 0
</verification>

<success_criteria>
  - The repository contains scripts that can build and validate a Dictor AppImage on Ubuntu 20.04 using only Docker
</success_criteria>

<output>
After completion, create `.planning/phases/04-appimage-packaging/04-appimage-packaging-02-SUMMARY.md`
</output>
