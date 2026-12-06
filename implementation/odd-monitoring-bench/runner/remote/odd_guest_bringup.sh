#!/usr/bin/env bash
# Boot and inspect live AAOS SDV Cuttlefish guests (sdv_core_cf + sdv_ivi_cf) for INC-ODD-001 Stage 3.
#
# Subcommands:
#   up --out-dir <dir>          Save prior /var/tmp/cvd logs, launch fresh sdv_core_cf + sdv_ivi_cf
#                               with explicit --gpu_mode=guest_swiftshader and --display0 (required by
#                               CP2A crosvm_manager CF_EXPECT(display_configs.size() >= 1)), verify
#                               0x4df4 + de4sdv-odd-monitor-status inside booted sdv_core_cf.
#   neigh-flush --out-dir <dir> Flush eth1 neighbor cache on booted guests after vx98 VXLAN attach.
#   capture --out-dir <dir>     Dump sdv_core_cf logcat lines for 0x4df4 / SOME/IP broker before stop.
set -uo pipefail
export LC_ALL=C

ACTION=${1:-up}
shift || true

OUT_DIR=""
while [ $# -gt 0 ]; do
  case "$1" in
    --out-dir) OUT_DIR=${2:?--out-dir requires a dir}; shift 2 ;;
    -h|--help) sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
done

[ -n "$OUT_DIR" ] || { echo "ERROR: --out-dir is required" >&2; exit 2; }
mkdir -p "$OUT_DIR"

AOSP_TOP="${AOSP_TOP:-$HOME/aosp}"
ANDROID_HOST_OUT="${ANDROID_HOST_OUT:-$AOSP_TOP/out/host/linux-x86}"
ADB="${ADB:-$ANDROID_HOST_OUT/bin/adb}"
CVD="${CVD:-}"
if [ -z "$CVD" ]; then
  if [ -x "$ANDROID_HOST_OUT/bin/cvd" ]; then
    CVD="$ANDROID_HOST_OUT/bin/cvd"
  else
    CVD="$(command -v cvd || true)"
  fi
fi

CORE_PRODUCT="${CORE_PRODUCT:-sdv_core_cf}"
IVI_PRODUCT="${IVI_PRODUCT:-sdv_ivi_cf}"
CORE_INSTANCE="${CORE_INSTANCE:-2}"
IVI_INSTANCE="${IVI_INSTANCE:-3}"
CORE_CONFIG="${CORE_CONFIG:-sdv_core_instance1}"
IVI_CONFIG="${IVI_CONFIG:-sdv_ivi_instance2}"
CORE_ADB="${CORE_ADB:-0.0.0.0:6521}"
IVI_ADB="${IVI_ADB:-0.0.0.0:6522}"
BOOT_WAIT_S="${BOOT_WAIT_S:-600}"
LAUNCH_WAIT_S="${LAUNCH_WAIT_S:-480}"
ADB_TO_S="${ADB_TO_S:-30}"
CVD_ROOT="${ODD_CVD_ROOT:-/var/tmp/cvd}"
RECEIPTS="$OUT_DIR/guest_live_receipts.txt"

# AOSP sample dev-mesh boot identities (public sample values from device/google/sdv).
VVM_FACTORY_TRUST="${VVM_FACTORY_TRUST:-c779a73d0595a6814ba0414a419e99ad4026ad0feb603f2ad80ee6a9e4d1adb7}"
CORE_KEYMINT_HBK="${CORE_KEYMINT_HBK:-799da7577efd41d5b27810c5952fcec0291cbcfd687e77ac9a6cec8370651b1d}"
IVI_KEYMINT_HBK="${IVI_KEYMINT_HBK:-a3b876291ff7341d861e325406b96a0b58d0a3daf6b030681b8afc24b84d1160}"

CORE_BOOTCONFIG="androidboot.sdv.instance_name=instance1 androidboot.sdv.boot_mode=unlocked androidboot.virt.address=3 androidboot.sdv.init_open_dice.sample_file=dice_handover_instance1 androidboot.sdv.vvmfactorytrust=${VVM_FACTORY_TRUST} androidboot.sdv.keymint.rpc.hbk=${CORE_KEYMINT_HBK} androidboot.sdv.preprovisioned_vvmtruststore=img androidboot.sdv.ignore_avb_state=true androidboot.sdv.someip.enable=true"
IVI_BOOTCONFIG="androidboot.sdv.instance_name=instance2 androidboot.sdv.boot_mode=unlocked androidboot.virt.address=4 androidboot.sdv.init_open_dice.sample_file=dice_handover_instance2 androidboot.sdv.vvmfactorytrust=${VVM_FACTORY_TRUST} androidboot.sdv.keymint.rpc.hbk=${IVI_KEYMINT_HBK} androidboot.sdv.preprovisioned_vvmtruststore=img androidboot.sdv.ignore_avb_state=true androidboot.sdv.someip.enable=false"

export AOSP_TOP ANDROID_HOST_OUT
export PATH="$ANDROID_HOST_OUT/bin:$PATH"

adbt() {
  timeout --foreground --kill-after=10 "$ADB_TO_S" "$ADB" "$@"
}

group_for_instance() {
  local want=$1
  timeout --foreground --kill-after=10 30 "$CVD" fleet 2>/dev/null | python3 -c '
import json, sys
raw = sys.stdin.read()
s = raw.find("{")
if s < 0:
    raise SystemExit(0)
try:
    fleet = json.loads(raw[s:])
except ValueError:
    raise SystemExit(0)
for g in fleet.get("groups", []):
    for i in g.get("instances", []):
        if str(i.get("instance_name")) == sys.argv[1]:
            print(g.get("group_name", ""))
            raise SystemExit(0)
' "$want" || true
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

launch_one_guest() {
  local label=$1 product=$2 instance=$3 config=$4 bootcfg=$5 cpus=$6 mem=$7 display=$8
  local log_f="$OUT_DIR/launch_${label}.log"
  echo "Launching $label ($product instance=$instance config=$config display=$display)..."
  ANDROID_PRODUCT_OUT="$AOSP_TOP/out/target/product/$product" \
    timeout --foreground --kill-after=10 "$LAUNCH_WAIT_S" \
      "$CVD" create \
        --base_instance_num="$instance" \
        --config="$config" \
        --cpus="$cpus" \
        --memory_mb="$mem" \
        --gpu_mode=guest_swiftshader \
        --display0="$display" \
        --extra_bootconfig_args="$bootcfg" \
        --report_anonymous_usage_stats=n \
    > "$log_f" 2>&1 || {
      echo "=== launch_${label}.log (tail 80) ===" >&2
      tail -n 80 "$log_f" >&2 || true
      echo "ERROR: cvd create failed for $label" >&2
      return 1
    }
  echo "Launched $label cleanly."
}

case "$ACTION" in
  up)
    [ -x "$ADB" ] || { echo "ERROR: missing adb at $ADB" >&2; exit 1; }
    [ -n "$CVD" ] && [ -x "$CVD" ] || { echo "ERROR: missing cvd binary" >&2; exit 1; }

    # Save any prior Cuttlefish logs BEFORE removing prior groups.
    if [ -d "$CVD_ROOT" ]; then
      mkdir -p "$OUT_DIR/prior_cvd_logs"
      find "$CVD_ROOT" -maxdepth 4 -path "*/instances/*/logs" -type d 2>/dev/null | while IFS= read -r ldir; do
        rel=$(echo "$ldir" | tr '/' '_')
        cp -a "$ldir" "$OUT_DIR/prior_cvd_logs/$rel" 2>/dev/null || true
      done
    fi

    # Stop and remove any stale Cuttlefish groups holding instances 2 or 3.
    for inst in "$CORE_INSTANCE" "$IVI_INSTANCE"; do
      grp=$(group_for_instance "$inst")
      if [ -n "$grp" ]; then
        timeout --foreground --kill-after=10 120 "$CVD" --group_name="$grp" stop >/dev/null 2>&1 || true
        timeout --foreground --kill-after=10 60 "$CVD" --group_name="$grp" remove >/dev/null 2>&1 || true
        echo "Removed prior group $grp (instance $inst)"
      fi
    done

    launch_one_guest sdv_core "$CORE_PRODUCT" "$CORE_INSTANCE" "$CORE_CONFIG" "$CORE_BOOTCONFIG" 4 4096 "width=1280,height=720,dpi=160" || exit 1
    launch_one_guest sdv_ivi "$IVI_PRODUCT" "$IVI_INSTANCE" "$IVI_CONFIG" "$IVI_BOOTCONFIG" 8 8192 "width=1920,height=1080,dpi=160" || exit 1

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
        echo "${role}_boot_mode=$(adbt -s "$s" shell getprop ro.boot.sdv.boot_mode 2>/dev/null | tr -d '\r')"
        echo "${role}_someip_enable=$(adbt -s "$s" shell getprop ro.boot.sdv.someip.enable 2>/dev/null | tr -d '\r')"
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
      echo "=== POST_CAMPAIGN_SDV_CORE_SOMEIP_SUMMARY $(date -u +%Y-%m-%dT%H:%M:%SZ) ==="
      adbt connect "$CORE_ADB" >/dev/null 2>&1 || true
      echo "sdv_core_svc_broker=$(adbt -s "$CORE_ADB" shell getprop init.svc.sdv_someip_broker_agent 2>/dev/null | tr -d '\r')"
      echo "sdv_core_svc_stack=$(adbt -s "$CORE_ADB" shell getprop init.svc.sdv_someip_stack_agent 2>/dev/null | tr -d '\r')"
      CORE_LC="$OUT_DIR/.sdv_core_logcat_full.txt"
      adbt -s "$CORE_ADB" logcat -d 2>/dev/null | tr -d '\r' > "$CORE_LC" || true
      echo "stack_4df4_register_event_count=$(grep -cE 'sdv_someip_stack_agent:.*REGISTER EVENT.*4df4' "$CORE_LC" 2>/dev/null || echo 0)"
      echo "stack_4df4_subscribe_count=$(grep -cE 'sdv_someip_stack_agent:.*SUBSCRIBE.*4df4' "$CORE_LC" 2>/dev/null || echo 0)"
      echo "stack_4df4_unsubscribe_count=$(grep -cE 'sdv_someip_stack_agent:.*UNSUBSCRIBE.*4df4' "$CORE_LC" 2>/dev/null || echo 0)"
      echo "stack_4df4_local_port_zero_count=$(grep -cE 'local reliable port is zero:.*4df4' "$CORE_LC" 2>/dev/null || echo 0)"
      echo "broker_odd_line_count=$(grep -ciE 'sdv_someip_broker_agent.*(4df4|19956|de4sdv-odd-monitor-status|MonitorStatusNotification)' "$CORE_LC" 2>/dev/null || echo 0)"
      echo "=== POST_CAMPAIGN_SDV_CORE_BROKER_LOGCAT ==="
      grep -iE 'sdv_someip_broker_agent|SomeIpBroker|de4sdv-odd-monitor-status|MonitorStatusNotification' "$CORE_LC" \
        | tail -n 300 || true
      echo "=== POST_CAMPAIGN_SDV_CORE_STACK_4DF4_LOGCAT ==="
      grep -iE 'sdv_someip_stack_agent.*(4df4|30514)|4df4\.0001' "$CORE_LC" \
        | tail -n 200 || true
      rm -f "$CORE_LC"
    } >> "$RECEIPTS"
    echo "ODD_GUEST_CAPTURE_OK"
    ;;

  *)
    echo "Usage: $0 {up|neigh-flush|capture} --out-dir <dir>" >&2
    exit 2
    ;;
esac
