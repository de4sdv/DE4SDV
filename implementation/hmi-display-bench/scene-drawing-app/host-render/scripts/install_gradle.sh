#!/usr/bin/env bash
# install_gradle.sh <version> <sha256>: install the Gradle distribution gradle-<version>-bin.zip into
# $DE4SDV_TOOLS_DIR/gradle-<version>/ (default ~/tools), checked against the SHA-256 that Gradle publishes for it.
#
# - Refuses a download whose SHA-256 differs (exit 3) and leaves no target behind.
# - Idempotent: a second run with the same SHA-256 finds the install and downloads nothing.
# - Writes only inside the target (it downloads and unpacks in a temporary folder beside it, then renames).
# - DE4SDV_GRADLE_BASE_URL overrides the download folder (default https://services.gradle.org/distributions).
set -euo pipefail

usage() { echo "usage: install_gradle.sh <version: dotted digits> <sha256: 64 hex digits>" >&2; exit 2; }
[ $# -eq 2 ] || usage
VERSION=$1
SHA256=$2
[[ $VERSION =~ ^[0-9]+(\.[0-9]+)*$ ]] || usage
[[ $SHA256 =~ ^[0-9a-f]{64}$ ]] || usage

TOOLS=${DE4SDV_TOOLS_DIR:-$HOME/tools}
BASE=${DE4SDV_GRADLE_BASE_URL:-https://services.gradle.org/distributions}
NAME=gradle-$VERSION
TARGET=$TOOLS/$NAME
MARKER=$TARGET/.de4sdv-distribution-sha256

if [ -e "$TARGET" ]; then
  if [ -f "$MARKER" ] && [ "$(cat "$MARKER")" = "$SHA256" ] && [ -x "$TARGET/bin/gradle" ]; then
    echo "ALREADY $NAME $TARGET sha256=$SHA256"
    exit 0
  fi
  echo "ERROR: $TARGET exists but was installed from another SHA-256 (or is incomplete)" >&2
  exit 3
fi

mkdir -p "$TOOLS"
WORK=$(mktemp -d "$TOOLS/.$NAME.partial.XXXXXX")
trap 'rm -rf "$WORK"' EXIT
curl -fsSL --retry 3 -o "$WORK/$NAME-bin.zip" "$BASE/$NAME-bin.zip"
GOT=$(sha256sum "$WORK/$NAME-bin.zip" | cut -d' ' -f1)
if [ "$GOT" != "$SHA256" ]; then
  echo "ERROR: SHA-256 mismatch for $NAME-bin.zip: expected $SHA256, got $GOT" >&2
  rm -rf "$WORK"
  rmdir "$TOOLS" 2>/dev/null || true
  exit 3
fi
unzip -q "$WORK/$NAME-bin.zip" -d "$WORK/unpacked"
[ -x "$WORK/unpacked/$NAME/bin/gradle" ] || { echo "ERROR: the archive holds no $NAME/bin/gradle" >&2; exit 3; }
echo "$SHA256" > "$WORK/unpacked/$NAME/.de4sdv-distribution-sha256"
mv "$WORK/unpacked/$NAME" "$TARGET"
echo "INSTALLED $NAME $TARGET sha256=$SHA256"
