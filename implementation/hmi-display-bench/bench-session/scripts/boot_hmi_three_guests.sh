#!/usr/bin/env bash
# Boot and verify the 3-guest Cuttlefish HAR-over-IVI overlay stack for INC-HMI-001.
# Draft, bench-only, not yet validated on GCP.
#
#   boot_hmi_three_guests.sh render <out_dir>     render cvd load overlay JSON + manifest only
#   boot_hmi_three_guests.sh check  <out_dir>     verify Vulkan/SwiftShader ICD, images, and cvd binary
#   boot_hmi_three_guests.sh up     <out_dir>     boot vm0(HAR)+vm1(IVI)+vm2(Core), install APK, start cluster app
#   boot_hmi_three_guests.sh status               print cvd fleet and live crosvm count
#   boot_hmi_three_guests.sh down                 cleanly stop and remove the HMI overlay cvd group
#
# Run outside systemd --user units (use setsid nohup); systemd cgroups kill crosvm on unit exit.
set -euo pipefail

HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SESSION_DIR="$(cd -- "$HERE/.." && pwd)"
OVERLAY_GEN="$SESSION_DIR/cuttlefish_overlay.py"

: "${AOSP_HOST_OUT:=}"
: "${HAR_PRODUCT_OUT:=}"
: "${IVI_PRODUCT_OUT:=}"
: "${CORE_PRODUCT_OUT:=}"
: "${SCENE_APK:=}"
: "${CVD:=cvd}"
: "${ADB:=adb}"
: "${SCENE_LOOK:=chase}"
: "${SCENE_PALETTE:=dark}"
: "${HAR_HEARTBEAT_TARGET:=192.168.98.5:7000}"
: "${HEARTBEAT_ENABLED:=true}"
: "${HAR_GPU_MODE:=gfxstream_guest_angle_host_swiftshader}"
: "${BOOT_WAIT_S:=600}"
: "${ADB_TIMEOUT_S:=30}"
: "${BOOT_ALLOW_UNIT:=0}"
: "${CGROUP_PATH:=/proc/self/cgroup}"

log() { printf '%s [boot-hmi-3g] %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*"; }
die() { log "ERROR: $*"; exit 1; }

crosvm_count() {
  local n rc=0
  n="$(pgrep -c -x crosvm 2>/dev/null)" || rc=$?
  if [ "$rc" -le 1 ]; then
    printf '%s\n' "${n:-0}"
  else
    printf 'unknown\n'
  fi
}

check_not_systemd_unit() {
  if [ "$BOOT_ALLOW_UNIT" = "1" ] || [ ! -r "$CGROUP_PATH" ]; then
    return 0
  fi
  if grep -qE 'user@[0-9]+\.service/.*\.service' "$CGROUP_PATH"; then
    die "refusing to boot Cuttlefish inside a systemd --user unit; launch with setsid nohup"
  fi
}

require_paths() {
  [ -n "$AOSP_HOST_OUT" ] || die "AOSP_HOST_OUT is required"
  [ -n "$HAR_PRODUCT_OUT" ] || die "HAR_PRODUCT_OUT is required"
  [ -n "$IVI_PRODUCT_OUT" ] || die "IVI_PRODUCT_OUT is required"
  [ -n "$CORE_PRODUCT_OUT" ] || die "CORE_PRODUCT_OUT is required"
  for p in "$HAR_PRODUCT_OUT" "$IVI_PRODUCT_OUT" "$CORE_PRODUCT_OUT"; do
    [ -f "$p/super.img" ] && [ -f "$p/vbmeta.img" ] || die "missing super.img/vbmeta.img in $p"
  done
}

check_swiftshader_icd() {
  if [ "$HAR_GPU_MODE" != "gfxstream_guest_angle_host_swiftshader" ]; then
    return 0
  fi
  local icd="$AOSP_HOST_OUT/usr/share/vulkan/icd.d/vk_swiftshader_icd.json"
  [ -f "$icd" ] || die "SwiftShader ICD missing: $icd"
  if command -v vulkaninfo >/dev/null 2>&1; then
    local out
    out="$(VK_ICD_FILENAMES="$icd" VK_DRIVER_FILES="$icd" vulkaninfo --summary 2>&1 || true)"
    grep -qE 'deviceName *= *SwiftShader' <<< "$out" || die "vulkaninfo lists no SwiftShader device via $icd"
    log "OK: host Vulkan loader sees SwiftShader via $icd"
  else
    log "WARN: vulkaninfo not installed; verified SwiftShader ICD presence only ($icd)"
  fi
}

cmd_render() {
  local out_dir="$1"
  mkdir -p "$out_dir"
  [ -n "$AOSP_HOST_OUT" ] || die "AOSP_HOST_OUT is required"
  [ -n "$HAR_PRODUCT_OUT" ] || die "HAR_PRODUCT_OUT is required"
  [ -n "$IVI_PRODUCT_OUT" ] || die "IVI_PRODUCT_OUT is required"
  [ -n "$CORE_PRODUCT_OUT" ] || die "CORE_PRODUCT_OUT is required"
  python3 "$OVERLAY_GEN" \
    --host-package "$AOSP_HOST_OUT" \
    --har-product-out "$HAR_PRODUCT_OUT" \
    --ivi-product-out "$IVI_PRODUCT_OUT" \
    --core-product-out "$CORE_PRODUCT_OUT" \
    --har-gpu-mode "$HAR_GPU_MODE" \
    --out "$out_dir/hmi_three_guests_overlay.json" \
    --manifest-out "$out_dir/overlay_manifest.json"
  log "rendered $out_dir/hmi_three_guests_overlay.json"
}

cmd_check() {
  local out_dir="$1"
  check_not_systemd_unit
  command -v "$CVD" >/dev/null 2>&1 || die "cvd binary not found: $CVD"
  require_paths
  check_swiftshader_icd
  cmd_render "$out_dir"
  log "preflight OK (crosvm=$(crosvm_count))"
}

discover_serial() {
  local vm_name="$1"
  python3 - "$vm_name" <<'PY'
import json, subprocess, sys
want = sys.argv[1]
raw = subprocess.check_output(["cvd", "fleet"], text=True)
data = json.loads(raw)
for grp in data.get("groups", []):
    for inst in grp.get("instances", []):
        if inst.get("instance_name") == want or inst.get("name") == want:
            print(inst.get("adb_serial") or (f"0.0.0.0:{inst['adb_port']}" if inst.get("adb_port") else ""))
            raise SystemExit(0)
raise SystemExit(1)
PY
}

wait_boot_completed() {
  local serial="$1" label="$2" deadline
  deadline=$(( $(date +%s) + BOOT_WAIT_S ))
  while [ "$(date +%s)" -lt "$deadline" ]; do
    local val
    val="$(timeout "$ADB_TIMEOUT_S" "$ADB" -s "$serial" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)"
    if [ "$val" = "1" ]; then
      log "$label ($serial): sys.boot_completed=1"
      return 0
    fi
    sleep 5
  done
  die "$label ($serial): timed out waiting for sys.boot_completed=1 after ${BOOT_WAIT_S}s"
}

cmd_up() {
  local out_dir="$1"
  cmd_check "$out_dir"
  log "launching 3-guest overlay group via cvd load..."
  ANDROID_HOST_OUT="$AOSP_HOST_OUT" PATH="$AOSP_HOST_OUT/bin:$PATH" \
    "$CVD" load "$out_dir/hmi_three_guests_overlay.json"

  local har_serial ivi_serial core_serial
  har_serial="$(discover_serial vm0)" || die "cannot discover vm0 (HAR) adb serial from cvd fleet"
  ivi_serial="$(discover_serial vm1)" || die "cannot discover vm1 (IVI) adb serial from cvd fleet"
  core_serial="$(discover_serial vm2)" || die "cannot discover vm2 (Core) adb serial from cvd fleet"
  printf 'HAR_ADB=%s\nIVI_ADB=%s\nCORE_ADB=%s\n' "$har_serial" "$ivi_serial" "$core_serial" > "$out_dir/guest_serials.env"

  wait_boot_completed "$core_serial" "vm2-core"
  wait_boot_completed "$ivi_serial" "vm1-ivi"
  wait_boot_completed "$har_serial" "vm0-har"

  # Record runtime SELinux state on every guest.
  {
    printf 'vm0_har_getenforce=%s\n' "$(timeout "$ADB_TIMEOUT_S" "$ADB" -s "$har_serial" shell getenforce 2>/dev/null | tr -d '\r' || echo unknown)"
    printf 'vm1_ivi_getenforce=%s\n' "$(timeout "$ADB_TIMEOUT_S" "$ADB" -s "$ivi_serial" shell getenforce 2>/dev/null | tr -d '\r' || echo unknown)"
    printf 'vm2_core_getenforce=%s\n' "$(timeout "$ADB_TIMEOUT_S" "$ADB" -s "$core_serial" shell getenforce 2>/dev/null | tr -d '\r' || echo unknown)"
  } > "$out_dir/guest_selinux.txt"

  # Confirm HAR process is running on vm0.
  local harry_svc
  harry_svc="$(timeout "$ADB_TIMEOUT_S" "$ADB" -s "$har_serial" shell getprop init.svc.harry 2>/dev/null | tr -d '\r' || true)"
  [ "$harry_svc" = "running" ] || die "vm0 HAR init.svc.harry=${harry_svc:-unset} (expected running)"

  # Enable external SOME/IP topics on HAR SDV service when property is writable.
  timeout "$ADB_TIMEOUT_S" "$ADB" -s "$har_serial" shell \
    "setprop persist.com.sdv.google.display_safety.use_ext_variants true" >/dev/null 2>&1 || true

  # Install/update SceneDrawingApplication on vm1 and start it on display 1 (cluster overlay target).
  if [ -n "$SCENE_APK" ] && [ -f "$SCENE_APK" ]; then
    timeout 120 "$ADB" -s "$ivi_serial" install -r -d "$SCENE_APK"
    local installed_path
    installed_path="$(timeout "$ADB_TIMEOUT_S" "$ADB" -s "$ivi_serial" shell pm path org.de4sdv.hmidisplay | tr -d '\r' | sed 's/^package://')"
    timeout "$ADB_TIMEOUT_S" "$ADB" -s "$ivi_serial" shell sha256sum "$installed_path" | tr -d '\r' > "$out_dir/scene_apk_on_guest.sha256"
  fi
  timeout "$ADB_TIMEOUT_S" "$ADB" -s "$ivi_serial" shell am start \
    --display 1 \
    -n org.de4sdv.hmidisplay/org.de4sdv.hmidisplay.ivi.MainActivity \
    --es sceneLook "$SCENE_LOOK" \
    --es scenePalette "$SCENE_PALETTE" \
    --es harHeartbeatTarget "$HAR_HEARTBEAT_TARGET" \
    --ez heartbeatEnabled "$HEARTBEAT_ENABLED"
  log "OK: 3-guest overlay up and SceneDrawingApplication launched on IVI display 1"
}

cmd_status() {
  "$CVD" fleet
  log "crosvm=$(crosvm_count)"
}

cmd_down() {
  timeout 300 "$CVD" reset -y || true
  local nc
  nc="$(crosvm_count)"
  log "after down: crosvm=$nc"
  [ "$nc" = "0" ] || die "crosvm processes still running ($nc); refusing silent exit"
}

case "${1:-}" in
  render) [ $# -eq 2 ] || die "usage: $0 render <out_dir>"; cmd_render "$2" ;;
  check)  [ $# -eq 2 ] || die "usage: $0 check <out_dir>"; cmd_check "$2" ;;
  up)     [ $# -eq 2 ] || die "usage: $0 up <out_dir>"; cmd_up "$2" ;;
  status) cmd_status ;;
  down)   cmd_down ;;
  *) echo "usage: $0 {render <dir>|check <dir>|up <dir>|status|down}" >&2; exit 2 ;;
esac
