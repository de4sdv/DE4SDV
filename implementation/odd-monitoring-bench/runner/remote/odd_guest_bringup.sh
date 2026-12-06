#!/usr/bin/env bash
# Boot and inspect live AAOS SDV Cuttlefish guests (sdv_core_cf + sdv_ivi_cf) for INC-ODD-001 Stage 3.
#
# Subcommands:
#   up --out-dir <dir>         Save prior /var/tmp/cvd logs, launch fresh guests via launch_two_vms.sh,
#                              wait for boot, verify 0x4df4 in booted sdv_core_cf, and write receipts.
#   neigh-flush --out-dir <dir> Flush eth1 neighbor cache on booted guests after vx98 VXLAN attach.
#   capture --out-dir <dir>    Dump sdv_core_cf logcat lines for 0x4df4 / SOME/IP broker before stop.
set -uo pipefail
export LC_ALL=C

ACTION=${1:-up}
shift || true

OUT_DIR=""
while [ $# -gt 0 ]; do
  case "$1" in
    --out-dir) OUT_DIR=${2:?--out-dir requires a dir}; shift 2 ;;
    -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
done

[ -n "$OUT_DIR" ] || { echo "ERROR: --out-dir is required" >&2; exit 2; }
mkdir -p "$OUT_DIR"

AOSP_TOP="${AOSP_TOP:-$HOME/aosp}"
DE4SDV_ROOT="${DE4SDV_ROOT:-$HOME/de4sdv-e8fa324a}"
ANDROID_HOST_OUT="${ANDROID_HOST_OUT:-$AOSP_TOP/out/host/linux-x86}"
ADB="${ADB:-$ANDROID_HOST_OUT/bin/adb}"
CORE_ADB="${CORE_ADB:-0.0.0.0:6521}"
IVI_ADB="${IVI_ADB:-0.0.0.0:6522}"
LAUNCH_SCRIPT="${LAUNCH_SCRIPT:-$DE4SDV_ROOT/implementation/score-broker-path-bench/scripts/launch_two_vms.sh}"
BOOT_WAIT_S="${BOOT_WAIT_S:-600}"
LAUNCH_WAIT_S="${LAUNCH_WAIT_S:-900}"
ADB_TO_S="${ADB_TO_S:-30}"
CVD_ROOT="${ODD_CVD_ROOT:-/var/tmp/cvd}"
RECEIPTS="$OUT_DIR/guest_live_receipts.txt"

export AOSP_TOP ANDROID_HOST_OUT
export PATH="$ANDROID_HOST_OUT/bin:$PATH"

adbt() {
  timeout --foreground --kill-after=10 "$ADB_TO_S" "$ADB" "$@"
}

wait_boot() {
  local serial=$1 end
  end=$(( $(date +%s) + BOOT_WAIT_S ))
  while [ "$(date +%s)" -lt "$end" ]; do
    adbt connect "$serial" >/dev/null 2>&1 || true
    if [ "$(adbt -s "$serial" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = "1" ]; then
      return 0
    fi
    sleep 5
  done
  return 1
}

case "$ACTION" in
  up)
    [ -x "$ADB" ] || { echo "ERROR: missing adb at $ADB" >&2; exit 1; }
    [ -f "$LAUNCH_SCRIPT" ] || { echo "ERROR: missing launch script at $LAUNCH_SCRIPT" >&2; exit 1; }

    # Save any prior Cuttlefish logs BEFORE launch_two_vms.sh down removes prior groups.
    if [ -d "$CVD_ROOT" ]; then
      mkdir -p "$OUT_DIR/prior_cvd_logs"
      find "$CVD_ROOT" -maxdepth 4 -path "*/instances/*/logs" -type d 2>/dev/null | while IFS= read -r ldir; do
        rel=$(echo "$ldir" | tr '/' '_')
        cp -a "$ldir" "$OUT_DIR/prior_cvd_logs/$rel" 2>/dev/null || true
      done
    fi

    timeout --foreground --kill-after=10 "$LAUNCH_WAIT_S" \
      bash -c "bash $(printf '%q' "$LAUNCH_SCRIPT") down; bash $(printf '%q' "$LAUNCH_SCRIPT") up" \
      > "$OUT_DIR/guest_launch.log" 2>&1 || {
        tail -n 30 "$OUT_DIR/guest_launch.log" >&2 || true
        echo "ERROR: launch_two_vms.sh failed" >&2
        exit 1
      }

    for s in "$CORE_ADB" "$IVI_ADB"; do
      wait_boot "$s" || { echo "ERROR: guest $s did not boot within ${BOOT_WAIT_S}s" >&2; exit 1; }
      adbt -s "$s" root >/dev/null 2>&1 || true
      sleep 2
      adbt connect "$s" >/dev/null 2>&1 || true
      wait_boot "$s" || { echo "ERROR: guest $s lost after adb root" >&2; exit 1; }
    done

    {
      echo "=== GUEST_BOOT_RECEIPTS $(date -u +%Y-%m-%dT%H:%M:%SZ) ==="
      for s in "$CORE_ADB" "$IVI_ADB"; do
        role="ivi"; [ "$s" = "$CORE_ADB" ] && role="sdv_core"
        echo "${role}_serial=${s}"
        echo "${role}_product=$(adbt -s "$s" shell getprop ro.product.name 2>/dev/null | tr -d '\r')"
        echo "${role}_build_id=$(adbt -s "$s" shell getprop ro.build.id 2>/dev/null | tr -d '\r')"
        echo "${role}_fingerprint=$(adbt -s "$s" shell getprop ro.build.fingerprint 2>/dev/null | tr -d '\r')"
        echo "${role}_vbmeta_digest=$(adbt -s "$s" shell getprop ro.boot.vbmeta.digest 2>/dev/null | tr -d '\r')"
        echo "${role}_getenforce=$(adbt -s "$s" shell getenforce 2>/dev/null | tr -d '\r')"
      done
      N_4DF4=$(adbt -s "$CORE_ADB" shell "grep -c '4df4' /vendor/etc/someip/vsomeip_config.json" 2>/dev/null | tr -d '\r' || echo 0)
      N_ODD_UNIT=$(adbt -s "$CORE_ADB" shell "grep -a -c 'de4sdv-odd-monitor-status' /apex/com.android.sdv.someip/etc/vsidl_provider/someip-config.binpb" 2>/dev/null | tr -d '\r' || echo 0)
      N_CW_UNIT=$(adbt -s "$CORE_ADB" shell "grep -a -c 'de4sdv-driving-warning-request' /apex/com.android.sdv.someip/etc/vsidl_provider/someip-config.binpb" 2>/dev/null | tr -d '\r' || echo 0)
      echo "sdv_core_vsomeip_4df4_count=${N_4DF4:-0}"
      echo "sdv_core_binpb_odd_unit_count=${N_ODD_UNIT:-0}"
      echo "sdv_core_binpb_cw_unit_count=${N_CW_UNIT:-0}"
    } > "$RECEIPTS"
    cat "$RECEIPTS"

    [ "${N_4DF4:-0}" -ge 1 ] 2>/dev/null || { echo "ERROR: booted sdv_core_cf lacks 0x4df4 in vsomeip_config.json" >&2; exit 1; }
    [ "${N_ODD_UNIT:-0}" -ge 1 ] 2>/dev/null || { echo "ERROR: booted sdv_core_cf broker APEX lacks de4sdv-odd-monitor-status" >&2; exit 1; }
    echo "ODD_GUEST_BRINGUP_OK"
    ;;

  neigh-flush)
    for s in "$CORE_ADB" "$IVI_ADB"; do
      adbt connect "$s" >/dev/null 2>&1 || true
      adbt -s "$s" root >/dev/null 2>&1 || true
      adbt -s "$s" shell "ip neigh flush dev eth1" >/dev/null 2>&1 || true
    done
    echo "ODD_GUEST_NEIGH_FLUSHED"
    ;;

  capture)
    {
      echo "=== POST_CAMPAIGN_SDV_CORE_SOMEIP_LOGCAT $(date -u +%Y-%m-%dT%H:%M:%SZ) ==="
      adbt connect "$CORE_ADB" >/dev/null 2>&1 || true
      adbt -s "$CORE_ADB" logcat -d 2>/dev/null | tr -d '\r' \
        | grep -iE '4df4|de4sdv-odd-monitor-status|MonitorStatusNotification|someip_broker_agent|SomeIpBroker' \
        | tail -n 120 || true
    } >> "$RECEIPTS"
    echo "ODD_GUEST_CAPTURE_OK"
    ;;

  *)
    echo "Usage: $0 {up|neigh-flush|capture} --out-dir <dir>" >&2
    exit 2
    ;;
esac
