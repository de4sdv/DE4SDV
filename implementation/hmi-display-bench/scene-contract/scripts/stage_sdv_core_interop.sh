#!/usr/bin/env bash
# Stage the HMI display SDV Core SOME/IP interop (INC-HMI-001 slice 10b, services 0x4df2 & 0x4df3)
# into an AOSP tree. Additive beside INC-AEBS-010 (0x4dee), INC-DRIVING-001 (0x4df0), and
# INC-DRIVING-002 (0x4df1). Never builds an image, never starts a VM, never commits.
#
#   stage_sdv_core_interop.sh check           verify tree and contract artifacts (read-only)
#   stage_sdv_core_interop.sh render <file>   render vsomeip_config.json with SCORE_SOMEIP_PEER
#   stage_sdv_core_interop.sh stage           install overlay into AOSP_TOP (idempotent, backs up)
#   stage_sdv_core_interop.sh revert          restore backups and remove staged files
set -euo pipefail

HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd -- "$HERE/.." && pwd)"
IDS="$ROOT/service_ids.json"

: "${AOSP_TOP:=$HOME/aosp}"
: "${SCORE_SOMEIP_PEER:=}"
: "${RUN_DIR:=$ROOT/run}"
: "${BACKUP:=$RUN_DIR/core-originals}"

SAMPLES="$AOSP_TOP/system/software_defined_vehicle/samples"
CATALOG="$SAMPLES/some_ip/catalog"
: "${CATALOG_DIR:=$CATALOG/de4sdv_hmi_display}"
: "${BROKER_VSIDL:=$CATALOG/agent/broker.vsidl}"
: "${BROKER_ACL:=$SAMPLES/some_ip/config/broker_apex/someip_acl.textproto}"
: "${STACK_CONFIG:=$AOSP_TOP/system/software_defined_vehicle/some_ip/vsomeip_stack/vsomeip_config.json}"

PROTO_SRC="$ROOT/contract/de4sdv_hmi_display_scene.proto"
MAPPING_SRC="$ROOT/interop/de4sdv_hmi_display_scene.vsidl"
ACL_SRC="$ROOT/interop/broker_acl_append.textproto"
TEMPLATE="$ROOT/interop/vsomeip_config.json"

PROTO_DST="de4sdv_hmi_display_scene.proto"
MAPPING_DST="de4sdv_hmi_display_scene_someip.vsidl"

log() { printf '%s %s\n' "$(date -u +%FT%T.%NZ)" "$*"; }

render() {
  [ -n "$SCORE_SOMEIP_PEER" ] || { log "ERROR: export SCORE_SOMEIP_PEER (e.g. 192.168.98.1)"; return 1; }
  local current=()
  [ -n "${2:-}" ] && [ -f "$2" ] && current=(--current "$2")
  python3 "$HERE/render_stack_config.py" --template "$TEMPLATE" --peer "$SCORE_SOMEIP_PEER" --out "$1" "${current[@]}"
}

check() {
  local rc=0 f
  [ -d "$CATALOG" ] || { log "ERROR: AOSP catalog not found under $SAMPLES (set AOSP_TOP)"; return 1; }
  for f in "$PROTO_SRC" "$MAPPING_SRC" "$ACL_SRC" "$TEMPLATE" "$BROKER_VSIDL" "$BROKER_ACL" "$STACK_CONFIG"; do
    [ -f "$f" ] || { log "ERROR: missing $f"; rc=1; }
  done
  [ -e "$CATALOG_DIR/Android.bp" ] && { log "ERROR: $CATALOG_DIR/Android.bp exists; remove it"; rc=1; }
  python3 "$HERE/gen_scene_someip_vsidl.py" --check || rc=1
  grep -q 'message_translation_mode: REFLECTION' "$MAPPING_SRC" || { log "ERROR: missing REFLECTION mode"; rc=1; }
  grep -q 'de4sdv-hmi-display-scene' "$MAPPING_SRC" || { log "ERROR: missing scene service unit"; rc=1; }
  grep -q 'com-sdv-google-display-safety-vehicle-speed-vehicle-speed-ext' "$MAPPING_SRC" || { log "ERROR: missing speed-ext unit"; rc=1; }
  grep -q 'com-sdv-google-display-safety-tell-tale-status-collision-warning-ext' "$MAPPING_SRC" || { log "ERROR: missing collision-warning-ext unit"; rc=1; }
  return "$rc"
}

backup_once() {
  local src="$1" name="$2"
  mkdir -p "$BACKUP"
  [ -f "$BACKUP/$name" ] || cp -p "$src" "$BACKUP/$name"
}

stage() {
  check
  [ -n "$SCORE_SOMEIP_PEER" ] || { log "ERROR: export SCORE_SOMEIP_PEER"; return 1; }
  backup_once "$BROKER_VSIDL" "broker.vsidl"
  backup_once "$BROKER_ACL" "someip_acl.textproto"
  backup_once "$STACK_CONFIG" "vsomeip_config.json"

  local tmp_stack
  tmp_stack="$(mktemp)"
  trap 'rm -f "$tmp_stack"' RETURN
  render "$tmp_stack" "$STACK_CONFIG"

  mkdir -p "$CATALOG_DIR"
  cp "$PROTO_SRC" "$CATALOG_DIR/$PROTO_DST"
  cp "$MAPPING_SRC" "$CATALOG_DIR/$MAPPING_DST"

  python3 - "$BROKER_VSIDL" <<'PY'
import pathlib, sys
p = pathlib.Path(sys.argv[1])
text = p.read_text(encoding="utf-8")
messages = [
    "de4sdv.hmi.v1.DisplaySceneMessage",
    "com.sdv.google.display_safety.VehicleSpeed",
    "com.sdv.google.display_safety.TellTaleStatus",
]
insertions = [f'  publisher {{\n    message: "{m}"\n  }}' for m in messages if f'"{m}"' not in text]
if insertions:
    idx = text.rfind("}")
    if idx < 0:
        raise SystemExit("broker.vsidl missing closing brace")
    text = text[:idx].rstrip() + "\n\n" + "\n\n".join(insertions) + "\n}\n"
    p.write_text(text, encoding="utf-8")
PY

  if ! grep -q 'de4sdv-hmi-display-scene' "$BROKER_ACL"; then
    printf '\n' >> "$BROKER_ACL"
    cat "$ACL_SRC" >> "$BROKER_ACL"
  fi
  cp "$tmp_stack" "$STACK_CONFIG"
  log "staged HMI display SDV Core interop into $AOSP_TOP (peer $SCORE_SOMEIP_PEER)"
}

revert() {
  rm -rf "$CATALOG_DIR"
  [ -f "$BACKUP/broker.vsidl" ] && cp -p "$BACKUP/broker.vsidl" "$BROKER_VSIDL"
  [ -f "$BACKUP/someip_acl.textproto" ] && cp -p "$BACKUP/someip_acl.textproto" "$BROKER_ACL"
  [ -f "$BACKUP/vsomeip_config.json" ] && cp -p "$BACKUP/vsomeip_config.json" "$STACK_CONFIG"
  rm -rf "$BACKUP"
  log "reverted HMI display SDV Core interop in $AOSP_TOP"
}

case "${1:-}" in
  check) check ;;
  render) [ $# -ge 2 ] || { log "usage: $0 render <out> [current]"; exit 2; }; render "$2" "${3:-}" ;;
  stage) stage ;;
  revert) revert ;;
  *) echo "usage: $0 {check|render <out> [current]|stage|revert}" >&2; exit 2 ;;
esac
