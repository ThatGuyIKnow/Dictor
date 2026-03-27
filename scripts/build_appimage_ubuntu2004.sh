#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)

DOCKER_BIN=${DOCKER_BIN:-docker}
UBUNTU_IMAGE=${UBUNTU_IMAGE:-ubuntu:20.04}

APPIMAGE_TOOL_URL=${APPIMAGE_TOOL_URL:-https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage}

# NOTE: the output AppImage is always written to: dist/Dictor-x86_64.AppImage
APPIMAGE_OUT_REL="dist/Dictor-x86_64.AppImage"

echo "Building Dictor AppImage using $UBUNTU_IMAGE via $DOCKER_BIN" >&2

"$DOCKER_BIN" run --rm -t \
  -v "$REPO_ROOT:/work" \
  -w /work \
  "$UBUNTU_IMAGE" \
  bash -lc "set -euo pipefail
    DIST_DIR=/work/dist
    FLET_OUT_DIR=\"\$DIST_DIR/flet-linux\"
    APPDIR_DIR=\"\$DIST_DIR/Dictor.AppDir\"
    APPIMAGE_OUT=\"/work/$APPIMAGE_OUT_REL\"

    export DEBIAN_FRONTEND=noninteractive

    apt-get update
    apt-get install -y --no-install-recommends \
      ca-certificates curl git unzip xz-utils file gpg wget \
      clang llvm lld ninja-build pkg-config libgtk-3-dev liblzma-dev
    # Ubuntu 20.04 ships CMake 3.16; serious_python_linux requires >= 3.18.
    # Install a newer CMake from Kitware's official APT repo.
    wget -qO- https://apt.kitware.com/keys/kitware-archive-latest.asc \
      | gpg --dearmor > /usr/share/keyrings/kitware-archive-keyring.gpg
    echo 'deb [signed-by=/usr/share/keyrings/kitware-archive-keyring.gpg] https://apt.kitware.com/ubuntu/ focal main' \
      > /etc/apt/sources.list.d/kitware.list
    apt-get update
    apt-get install -y --no-install-recommends cmake
    rm -rf /var/lib/apt/lists/*

    # Install uv (Astral) and a compatible Python.
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH=\"\$HOME/.local/bin:\$PATH\"
    uv --version

    # Project requires Python >= 3.13 (see pyproject.toml).
    uv python install 3.13

    uv sync --frozen

    git config --global --add safe.directory '*'

    # Remove stale Flutter build artifacts so flet initialises a fresh project.
    # build/.hash stores template hashes; if present with no build/flutter flet
    # skips project creation entirely, causing package_python_app to fail.
    rm -rf /work/build/flutter /work/build/.hash

    mkdir -p \"\$DIST_DIR\" \"\$FLET_OUT_DIR\"
    uv run flet build linux --yes --compile-app --compile-packages --cleanup-app --cleanup-packages --project dictor --product Dictor --artifact Dictor -o \"\$FLET_OUT_DIR\" .

    # Find the bundle root that contains the Dictor executable at its root.
    dictor_bins=(\$(find \"\$FLET_OUT_DIR\" -maxdepth 5 -type f -name Dictor 2>/dev/null || true))
    if [ \"\${#dictor_bins[@]}\" -ne 1 ]; then
      echo \"ERROR: Expected exactly one Dictor executable under dist/flet-linux; found \${#dictor_bins[@]}\" >&2
      printf '%s\n' \"\${dictor_bins[@]}\" >&2 || true
      exit 1
    fi

    dictor_bin=\"\${dictor_bins[0]}\"
    bundle_root=\"\$(dirname \"\$dictor_bin\")\"
    if [ ! -f \"\$bundle_root/Dictor\" ]; then
      echo \"ERROR: Dictor executable is not at the root of the bundle: \$bundle_root\" >&2
      exit 1
    fi

    rm -rf \"\$APPDIR_DIR\"
    mkdir -p \"\$APPDIR_DIR/usr/bin\" \"\$APPDIR_DIR/usr/share/dictor/assets\"

    # AppDir templates
    install -m 0755 /work/packaging/appimage/AppRun \"\$APPDIR_DIR/AppRun\"
    install -m 0644 /work/packaging/appimage/dictor.desktop \"\$APPDIR_DIR/dictor.desktop\"
    install -m 0644 /work/packaging/appimage/dictor.svg \"\$APPDIR_DIR/dictor.svg\"

    # Copy bundle payload into usr/bin (preserve lib siblings next to Dictor)
    cp -a \"\$bundle_root/.\" \"\$APPDIR_DIR/usr/bin/\"

    # Copy offline assets into usr/share/dictor/assets
    install -m 0644 /work/src/assets/dictionary.db \"\$APPDIR_DIR/usr/share/dictor/assets/dictionary.db\"
    install -m 0644 /work/src/assets/wordlist.txt \"\$APPDIR_DIR/usr/share/dictor/assets/wordlist.txt\"

    # Build AppImage
    cd \"\$DIST_DIR\"
    curl -L \"$APPIMAGE_TOOL_URL\" -o /work/dist/appimagetool-x86_64.AppImage
    chmod +x /work/dist/appimagetool-x86_64.AppImage

    export ARCH=x86_64
    export APPIMAGE_EXTRACT_AND_RUN=1
    /work/dist/appimagetool-x86_64.AppImage \"\$APPDIR_DIR\" \"\$APPIMAGE_OUT\"

    echo \"\$APPIMAGE_OUT\"
  "
