#!/usr/bin/env bash
# Apply, verify, or revert DE4SDV OEM HAR customizations on pinned AOSP display_safety (951af0fd).
# Never modifies framework/ crates; patches touch only reference/, service/, and utils/.
#
#   apply_har_patches.sh check <display_safety_dir>   verify pin, SHA256SUMS, and dry-run apply
#   apply_har_patches.sh apply <display_safety_dir>   apply patches + install default.protobuf
#   apply_har_patches.sh revert <display_safety_dir>  restore clean pin state
set -euo pipefail

HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd -- "$HERE/.." && pwd)"
PATCH_DIR="$ROOT/patches"
LOCALE_PB="$ROOT/assets/default.protobuf"
PIN="951af0fd68b691a69bab68542c981291ad4cf1c3"
TARGET_LOCALE="service/harry-prebuilt/data/assets/common/localization/locales/default.protobuf"
TARGET_DCF="service/harry-prebuilt/data/assets/common/figma/CuF1b1eAIukB6YszX6B5OZ"

log() { printf '%s %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*"; }

verify_digests() {
  if command -v sha256sum >/dev/null 2>&1; then
    (cd "$PATCH_DIR" && sha256sum -c SHA256SUMS >/dev/null)
  else
    (cd "$PATCH_DIR" && shasum -a 256 -c SHA256SUMS >/dev/null)
  fi
  python3 "$HERE/generate_metric_locale.py" --check
}

verify_repo() {
  local repo="$1"
  git -C "$repo" rev-parse --git-dir >/dev/null 2>&1 || { log "ERROR: not a git repo: $repo"; return 1; }
  local head
  head="$(git -C "$repo" rev-parse HEAD)"
  [ "$head" = "$PIN" ] || { log "ERROR: expected pin $PIN, got $head"; return 1; }
}

cmd_check() {
  local repo="$1"
  verify_digests
  verify_repo "$repo"
  if [ -n "$(git -C "$repo" status --porcelain)" ]; then
    log "ERROR: working tree is dirty: $repo"
    return 1
  fi
  local p
  for p in "$PATCH_DIR"/00*.diff; do
    if grep -qE '^\+\+\+ b/framework/' "$p"; then
      log "ERROR: patch touches forbidden framework/ path: $p"
      return 1
    fi
  done
  local tmp_idx
  tmp_idx="$(mktemp -u)"
  GIT_INDEX_FILE="$tmp_idx" git -C "$repo" read-tree HEAD
  for p in "$PATCH_DIR"/00*.diff; do
    if ! GIT_INDEX_FILE="$tmp_idx" git -C "$repo" apply --cached "$p"; then
      rm -f "$tmp_idx"
      return 1
    fi
  done
  rm -f "$tmp_idx"
  log "OK: patch series verified cleanly against $PIN"
}

cmd_apply() {
  local repo="$1"
  cmd_check "$repo"
  local p
  for p in "$PATCH_DIR"/00*.diff; do
    git -C "$repo" apply "$p"
  done
  cp "$LOCALE_PB" "$repo/$TARGET_LOCALE"
  python3 "$HERE/patch_warning_banner_dcf.py" "$repo/$TARGET_DCF"
  log "applied DE4SDV HAR customization series + metric/warning default.protobuf + warning banner DCF patch into $repo"
}

cmd_revert() {
  local repo="$1"
  verify_repo "$repo"
  git -C "$repo" checkout -- .
  log "reverted $repo to clean $PIN"
}

[ $# -eq 2 ] || { echo "usage: $0 {check|apply|revert} <display_safety_dir>" >&2; exit 2; }
case "$1" in
  check) cmd_check "$2" ;;
  apply) cmd_apply "$2" ;;
  revert) cmd_revert "$2" ;;
  *) echo "usage: $0 {check|apply|revert} <display_safety_dir>" >&2; exit 2 ;;
esac
