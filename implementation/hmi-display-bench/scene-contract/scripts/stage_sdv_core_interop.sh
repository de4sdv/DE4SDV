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
: "${VSIDL_TARGETS_BP:=$SAMPLES/some_ip/vsidl_provider_targets/Android.bp}"
: "${CORE_SERVICES_MK:=$AOSP_TOP/device/google/sdv/sdv_core_base/sdv_samples_core_services.mk}"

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
  grep -q 'sdv_topic_parameterization' "$MAPPING_SRC" || { log "ERROR: missing SOA sdv_topic_parameterization"; rc=1; }
  grep -q 'topic: "vehicle-speed-ext"' "$MAPPING_SRC" || { log "ERROR: missing vehicle-speed-ext topic"; rc=1; }
  grep -q 'topic: "collision-warning-ext"' "$MAPPING_SRC" || { log "ERROR: missing collision-warning-ext topic"; rc=1; }
  grep -q 'topic: "current-gear-ext"' "$MAPPING_SRC" || { log "ERROR: missing current-gear-ext topic"; rc=1; }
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

  if [ -f "$VSIDL_TARGETS_BP" ] && [ -f "$CORE_SERVICES_MK" ]; then
    backup_once "$VSIDL_TARGETS_BP" "vsidl_targets_Android.bp"
    backup_once "$CORE_SERVICES_MK" "sdv_samples_core_services.mk"
    if ! grep -q "vehicledata_catalog_files-vsidl-config.binpb" "$VSIDL_TARGETS_BP"; then
      cat >> "$VSIDL_TARGETS_BP" <<'BP'

// DE4SDV INC-HMI-001: ship display_safety publication descriptors in /etc/vsidl_v1/vsidl_config
// so someip_broker_agent resolves VehicleSpeed, TellTaleStatus, and CurrentGear for 0x4df3.
prebuilt_etc {
    name: "vehicledata_catalog_files-vsidl-config.binpb",
    sub_dir: "vsidl_v1/vsidl_config",
    src: ":generate_vsidl_files_vehicledata_catalog_files{vsidl-config.binpb}",
}

genrule {
    name: "generate_vsidl_files_vehicledata_catalog_files",
    tools: ["vsidl_rc_generator"],
    srcs: [
        ":sdv_v1_catalog_files",
        ":sdv_vsidl_v1_protos",
        ":vehicledata_catalog_files",
    ],
    cmd: "$(location vsidl_rc_generator) " +
        " --vsidl-path  system/software_defined_vehicle/vsidl/language/src/protos" +
        " --catalog-path packages/services/display_safety/service/vehicledata/sdv_vehicledata_catalog_v1" +
        " --output-path $(genDir) " +
        " --target-api pdk29",
    out: [
        "someip-config.binpb",
        "vsidl-config.binpb",
    ],
}
BP
    fi
    if ! grep -q "vehicledata_catalog_files-vsidl-config.binpb" "$CORE_SERVICES_MK"; then
      python3 - "$CORE_SERVICES_MK" <<'MKPY'
import pathlib, sys
mk = pathlib.Path(sys.argv[1])
txt = mk.read_text(encoding="utf-8")
anchor = "    someip_catalog_protos_with_bp_file-vsidl-config.binpb \
"
if anchor in txt:
    txt = txt.replace(anchor, anchor + "    vehicledata_catalog_files-vsidl-config.binpb \
", 1)
    mk.write_text(txt, encoding="utf-8")
MKPY
    fi
  fi
  log "staged HMI display SDV Core interop into $AOSP_TOP (peer $SCORE_SOMEIP_PEER)"
}

revert() {
  rm -rf "$CATALOG_DIR"
  [ -f "$BACKUP/broker.vsidl" ] && cp -p "$BACKUP/broker.vsidl" "$BROKER_VSIDL"
  [ -f "$BACKUP/someip_acl.textproto" ] && cp -p "$BACKUP/someip_acl.textproto" "$BROKER_ACL"
  [ -f "$BACKUP/vsomeip_config.json" ] && cp -p "$BACKUP/vsomeip_config.json" "$STACK_CONFIG"
  [ -f "$BACKUP/vsidl_targets_Android.bp" ] && cp -p "$BACKUP/vsidl_targets_Android.bp" "$VSIDL_TARGETS_BP"
  [ -f "$BACKUP/sdv_samples_core_services.mk" ] && cp -p "$BACKUP/sdv_samples_core_services.mk" "$CORE_SERVICES_MK"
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
