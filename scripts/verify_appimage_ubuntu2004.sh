#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)

DOCKER_BIN=${DOCKER_BIN:-docker}
UBUNTU_IMAGE=${UBUNTU_IMAGE:-ubuntu:20.04}

APPIMAGE_PATH=${1:-dist/Dictor-x86_64.AppImage}

app_abs=$(python3 -c 'import os,sys; print(os.path.realpath(sys.argv[1]))' "$APPIMAGE_PATH")
if [ ! -f "$app_abs" ]; then
  echo "ERROR: AppImage not found: $APPIMAGE_PATH" >&2
  exit 1
fi

case "$app_abs" in
  "$REPO_ROOT"/*) ;;
  *)
    echo "ERROR: AppImage must be under repo root for container verification: $app_abs" >&2
    exit 1
    ;;
esac

app_rel=${app_abs#"$REPO_ROOT/"}

chmod +x "$app_abs" || true

tmp_dir=$(mktemp -d)
cleanup() { rm -rf "$tmp_dir"; }
trap cleanup EXIT

(
  cd "$tmp_dir"
  "$app_abs" --appimage-extract >/dev/null
)

if [ ! -f "$tmp_dir/squashfs-root/usr/share/dictor/assets/dictionary.db" ]; then
  echo "ERROR: bundled dictionary.db missing in extracted AppImage" >&2
  exit 1
fi

if [ ! -f "$tmp_dir/squashfs-root/usr/share/dictor/assets/wordlist.txt" ]; then
  echo "ERROR: bundled wordlist.txt missing in extracted AppImage" >&2
  exit 1
fi

echo "Running Ubuntu 20.04 smoke verification..." >&2

out=$(
  "$DOCKER_BIN" run --rm -t \
    -v "$REPO_ROOT:/work" \
    -w /work \
    -e APPIMAGE_EXTRACT_AND_RUN=1 \
    -e DICTOR_SMOKE=1 \
    "$UBUNTU_IMAGE" \
    bash -lc "chmod +x /work/$app_rel && /work/$app_rel"
)

printf '%s\n' "$out" >&2

if [[ "$out" != *"smoke_ok=1"* ]]; then
  echo "ERROR: smoke_ok=1 not found in output" >&2
  exit 1
fi

if [[ "$out" != *"smoke_ms="* ]]; then
  echo "ERROR: smoke_ms= not found in output" >&2
  exit 1
fi

if [[ "$out" == *"smoke_budget_exceeded=1"* ]]; then
  echo "ERROR: smoke_budget_exceeded=1 present in output" >&2
  exit 1
fi

echo "OK" >&2
