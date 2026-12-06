#!/usr/bin/env bash
# Scoped AAOS SDV guest staging, fast VSIDL-only sdv_core_cf rebuild, and ODDStatusPresentationApplication
# build on the protected AAOS guest host (GAP-ODD-002, owner scope 1A).
#
# Guardrails enforced fail-closed:
#   1. Defaults AOSP_ROOT to ${AOSP_TOP:-$HOME/aosp} (--aosp-root optional); refuses if AOSP root,
#      --topology-json, or system/software_defined_vehicle/samples/some_ip/catalog is missing, or
#      if free disk < DISK_FLOOR_GB.
#   2. Hashes every sibling catalog under system/software_defined_vehicle/samples/some_ip/catalog/
#      (0x4dee..0x4df3, excluding de4sdv_odd_monitor and agent/broker.vsidl) BEFORE and AFTER staging;
#      fails closed if the sibling hash list is empty OR if any sibling catalog file changed.
#   3. Copies existing Cuttlefish group logs off to OUT_DIR/prior_cvd_logs/ BEFORE any fresh guest boot.
#   4. Requires out/target/product/{sdv_core_cf,sdv_ivi_cf}/previous_build_config.mk and fails closed
#      if missing so variant mismatch never triggers installclean.
#   5. Uses fast VSIDL-only sdv_core_cf rebuild (com.android.sdv.someip -> vsomeip_config.json ->
#      productimage-nodeps -> vendorimage-nodeps -> vbmetasystemimage -> vbmetaimage ->
#      superimage-nodeps) when FAST_VSIDL=1 so super.img holds finalized partitions matching
#      vbmeta_system.img and vbmeta.img (preventing dm-verity boot loops).
#   6. Verifies crosvm == 0 before modifying images; runs set +eu before sourcing build/envsetup.sh.
#
# Usage:
#   odd_guest_stage_and_build.sh [--aosp-root <dir>] --topology-json <file> --out-dir <dir> [--dry-run]
set -Eeuo pipefail

HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
BENCH=$(cd -- "$HERE/../.." && pwd)
IVI_STATUS="$BENCH/ivi-status"
IVI_APP="$BENCH/ivi-status-app/app"

AOSP_ROOT="${AOSP_TOP:-$HOME/aosp}"
TOPOLOGY_JSON=""
OUT_DIR=""
DISK_FLOOR_GB="${DISK_FLOOR_GB:-32}"
FAST_VSIDL="${FAST_VSIDL:-1}"
DRY_RUN=0

while [ $# -gt 0 ]; do
  case "$1" in
    --aosp-root) AOSP_ROOT=${2:?--aosp-root requires a dir}; shift 2 ;;
    --topology-json) TOPOLOGY_JSON=${2:?--topology-json requires a file}; shift 2 ;;
    --out-dir) OUT_DIR=${2:?--out-dir requires a dir}; shift 2 ;;
    --disk-floor-gb) DISK_FLOOR_GB=${2:?--disk-floor-gb requires an integer}; shift 2 ;;
    --dry-run) DRY_RUN=1; shift ;;
    -h|--help) sed -n '2,24p' "$0"; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
done

[ -n "$AOSP_ROOT" ] && [ -d "$AOSP_ROOT" ] || { echo "ERROR: missing AOSP root dir: $AOSP_ROOT" >&2; exit 2; }
[ -n "$TOPOLOGY_JSON" ] && [ -f "$TOPOLOGY_JSON" ] || { echo "ERROR: missing --topology-json: $TOPOLOGY_JSON" >&2; exit 2; }
[ -n "$OUT_DIR" ] || { echo "ERROR: --out-dir is required" >&2; exit 2; }
[[ "$DISK_FLOOR_GB" =~ ^[0-9]+$ ]] || { echo "ERROR: invalid --disk-floor-gb '$DISK_FLOOR_GB'" >&2; exit 2; }

mkdir -p "$OUT_DIR"
AOSP_ROOT=$(cd -- "$AOSP_ROOT" && pwd -P)

# Disk floor pre-check (POSIX df -Pk works on both Linux and macOS).
FREE_GB=$(df -Pk "$AOSP_ROOT" | awk 'NR==2 {print int($4 / 1048576)}')
echo "free_disk_gb=${FREE_GB:-0} floor_gb=${DISK_FLOOR_GB}"
[ "${FREE_GB:-0}" -ge "$DISK_FLOOR_GB" ] || { echo "ERROR: free disk ${FREE_GB:-0} GiB < floor ${DISK_FLOOR_GB} GiB" >&2; exit 3; }

sha256_file() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1"
  else
    shasum -a 256 "$1"
  fi
}

crosvm_count() {
  local n rc
  n=$(pgrep -c -x crosvm 2>/dev/null)
  rc=$?
  if [ "$rc" -le 1 ] && [[ "$n" =~ ^[0-9]+$ ]]; then
    echo "$n"
  else
    echo "unknown"
  fi
}

# Require real AOSP SDV SOME/IP catalog root (never stage into a wrong top-level samples/ path).
CATALOG_PARENT="$AOSP_ROOT/system/software_defined_vehicle/samples/some_ip/catalog"
[ -d "$CATALOG_PARENT" ] || { echo "ERROR: missing real AOSP SOME/IP catalog dir: $CATALOG_PARENT" >&2; exit 2; }

# Backup prior Cuttlefish logs if any exist (never delete prior logs before saving them).
CVD_ROOT="${ODD_CVD_ROOT:-/var/tmp/cvd}"
if [ -d "$CVD_ROOT" ]; then
  mkdir -p "$OUT_DIR/prior_cvd_logs"
  find "$CVD_ROOT" -maxdepth 4 -path "*/instances/*/logs" -type d 2>/dev/null | while IFS= read -r ldir; do
    rel=$(echo "$ldir" | tr '/' '_')
    cp -a "$ldir" "$OUT_DIR/prior_cvd_logs/$rel" 2>/dev/null || true
  done
fi

# Hash every sibling catalog directory (excluding de4sdv_odd_monitor and agent/broker.vsidl) BEFORE staging.
hash_siblings() {
  local out_file=$1
  (
    cd "$CATALOG_PARENT"
    find . -mindepth 2 -type f ! -path "./de4sdv_odd_monitor/*" ! -path "./agent/broker.vsidl" \
      | LC_ALL=C sort | while IFS= read -r f; do
          sha256_file "$f"
        done
  ) > "$out_file"
}
hash_siblings "$OUT_DIR/sibling_catalogs_before.sha256"
[ -s "$OUT_DIR/sibling_catalogs_before.sha256" ] || {
  echo "ERROR: zero sibling SOME/IP catalog files found under $CATALOG_PARENT; refusing blind staging" >&2
  exit 2
}

# Require both product previous_build_config.mk files BEFORE touching any tree files (prevent installclean).
# Supports both 3-part (<product>-<release>-<variant>) and real AOSP 2-part
# (`PREVIOUS_BUILD_CONFIG := <product>-<variant>`, combined with AOSP_RELEASE, default cp2a).
AOSP_RELEASE="${AOSP_RELEASE:-cp2a}"
detect_lunch_strict() {
  local product=$1 cfg detected raw variant
  cfg="$AOSP_ROOT/out/target/product/${product}/previous_build_config.mk"
  if [ ! -f "$cfg" ]; then
    echo "ERROR: missing $cfg; refusing to guess lunch variant (risk of installclean)" >&2
    return 6
  fi
  detected=$(grep -oE "${product}-[A-Za-z0-9_]+-(eng|userdebug|user)" "$cfg" | head -n 1 || true)
  if [ -n "$detected" ]; then
    echo "$detected"
    return 0
  fi
  raw=$(sed -n 's/^PREVIOUS_BUILD_CONFIG := *//p' "$cfg" | head -n 1 | tr -d '[:space:]')
  if [ -n "$raw" ] && [[ "$raw" == "${product}-"* ]]; then
    variant="${raw#"${product}-"}"
    variant="${variant##*-}"
    case "$variant" in
      eng|userdebug|user)
        echo "${product}-${AOSP_RELEASE}-${variant}"
        return 0
        ;;
    esac
  fi
  echo "ERROR: could not parse ${product} lunch target from $cfg" >&2
  return 6
}

CORE_LUNCH_TARGET=$(detect_lunch_strict sdv_core_cf) || exit 6
IVI_LUNCH_TARGET=$(detect_lunch_strict sdv_ivi_cf) || exit 6

# Stage de4sdv_odd_monitor (0x4df4) idempotently into catalog + broker.vsidl + someip_acl.textproto + vsomeip_config.json.
bash "$IVI_STATUS/scripts/stage_sdv_core_odd_interop.sh" "$AOSP_ROOT" "$TOPOLOGY_JSON"

# Stage ODDStatusPresentationApplication Android app sources.
APP_DST="$AOSP_ROOT/packages/apps/ODDStatusPresentationApplication"
mkdir -p "$APP_DST"
cp -a "$IVI_APP/." "$APP_DST/"

# Prove zero modification to sibling 0x4dee..0x4df3 catalogs.
hash_siblings "$OUT_DIR/sibling_catalogs_after.sha256"
if ! diff -u "$OUT_DIR/sibling_catalogs_before.sha256" "$OUT_DIR/sibling_catalogs_after.sha256" > "$OUT_DIR/sibling_diff.txt"; then
  echo "ERROR: sibling SOME/IP catalog files changed during staging! See $OUT_DIR/sibling_diff.txt" >&2
  exit 4
fi
rm -f "$OUT_DIR/sibling_diff.txt"

cat > "$OUT_DIR/guest_stage_facts.txt" <<EOF
detected_core_lunch=${CORE_LUNCH_TARGET}
detected_ivi_lunch=${IVI_LUNCH_TARGET}
free_disk_gb=${FREE_GB:-0}
fast_vsidl=${FAST_VSIDL}
app_target=ODDStatusPresentationApplication
EOF

if [ "$DRY_RUN" = 1 ]; then
  echo "ODD_GUEST_STAGE_DRY_RUN_OK siblings_unchanged=true core_lunch=${CORE_LUNCH_TARGET} ivi_lunch=${IVI_LUNCH_TARGET}"
  exit 0
fi

# Refuse to rebuild images while any Cuttlefish guest is still running (crosvm must be verified 0).
N_CROSVM=$(crosvm_count)
if [ "$N_CROSVM" != "0" ]; then
  echo "ERROR: refusing live AOSP image rebuild while crosvm_count=${N_CROSVM} (stop Cuttlefish guests first)" >&2
  exit 5
fi

# Live AOSP build step on the guest host (executed only after explicit owner GO).
# Use set +eu inside the subshell because AOSP build/envsetup.sh references unset variables.
CORE_OUT="$AOSP_ROOT/out/target/product/sdv_core_cf"
IVI_OUT="$AOSP_ROOT/out/target/product/sdv_ivi_cf"
STACK_SRC="$AOSP_ROOT/system/software_defined_vehicle/some_ip/vsomeip_stack/vsomeip_config.json"
STACK_INSTALLED="$CORE_OUT/vendor/etc/someip/vsomeip_config.json"

ivi_img_stat() {
  local img
  for img in super.img vbmeta.img; do
    if [ -f "$IVI_OUT/$img" ]; then
      stat -c '%n %s %Y' "$IVI_OUT/$img" 2>/dev/null || stat -f '%N %z %m' "$IVI_OUT/$img"
    fi
  done
}
ivi_img_stat > "$OUT_DIR/ivi_images_before.stat"

(
  set +eu
  cd "$AOSP_ROOT" || exit 1
  # shellcheck disable=SC1091
  source build/envsetup.sh || exit 1
  if [ "$FAST_VSIDL" = 1 ]; then
    lunch "$CORE_LUNCH_TARGET" || exit 1
    m com.android.sdv.someip vsomeip_config.json || exit 1
    cmp -s "$STACK_SRC" "$STACK_INSTALLED" || { echo "ERROR: installed vendor vsomeip_config.json does not match staged tree config" >&2; exit 1; }
    m productimage-nodeps vendorimage-nodeps || exit 1
    m vbmetasystemimage || exit 1
    m vbmetaimage || exit 1
    # Repack super.img AFTER vbmetasystemimage/vbmetaimage so super.img holds the exact
    # finalized system/system_ext/product/vendor partitions signed in vbmeta_system.img & vbmeta.img.
    m superimage-nodeps || exit 1
    echo "FAST_VSIDL_CORE_REBUILD_DONE"
  else
    lunch "$CORE_LUNCH_TARGET" || exit 1
    m || exit 1
    cmp -s "$STACK_SRC" "$STACK_INSTALLED" || { echo "ERROR: installed vendor vsomeip_config.json does not match staged tree config" >&2; exit 1; }
  fi
  lunch "$IVI_LUNCH_TARGET" || exit 1
  m ODDStatusPresentationApplication || exit 1
) > "$OUT_DIR/aosp_odd_build.log" 2>&1 || {
  tail -n 40 "$OUT_DIR/aosp_odd_build.log" >&2 || true
  echo "ERROR: AOSP ODD guest build failed (see $OUT_DIR/aosp_odd_build.log)" >&2
  exit 1
}

ivi_img_stat > "$OUT_DIR/ivi_images_after.stat"
if ! diff -u "$OUT_DIR/ivi_images_before.stat" "$OUT_DIR/ivi_images_after.stat" >/dev/null 2>&1; then
  echo "ERROR: sdv_ivi_cf images changed during ODDStatusPresentationApplication module build (installclean?)" >&2
  exit 7
fi

# Record exact post-build receipts into guest_stage_facts.txt (fetched automatically by odd_live_session.sh).
{
  echo "siblings_sha256_before=$(sha256_file "$OUT_DIR/sibling_catalogs_before.sha256" | awk '{print $1}')"
  echo "siblings_sha256_after=$(sha256_file "$OUT_DIR/sibling_catalogs_after.sha256" | awk '{print $1}')"
  echo "ivi_images_unchanged=true"
  echo "installed_vsomeip_sha256=$(sha256_file "$STACK_INSTALLED" | awk '{print $1}')"
  BINPB=$(find "$AOSP_ROOT/out/soong/.intermediates/system/software_defined_vehicle/samples/some_ip/vsidl_provider_targets/generate_vsidl_files_someip_catalog_protos_with_bp_file" -name 'someip-config.binpb' 2>/dev/null | head -n 1 || true)
  if [ -n "$BINPB" ]; then
    echo "someip_config_binpb=$BINPB"
    echo "someip_config_binpb_sha256=$(sha256_file "$BINPB" | awk '{print $1}')"
    echo "someip_config_has_odd_unit=$(grep -a -c 'de4sdv-odd-monitor-status' "$BINPB" 2>/dev/null || echo 0)"
    echo "someip_config_has_cw_unit=$(grep -a -c 'de4sdv-driving-warning-request' "$BINPB" 2>/dev/null || echo 0)"
  fi
  for img in super.img vbmeta.img vbmeta_system.img system.img system_ext.img product.img vendor.img; do
    if [ -f "$CORE_OUT/$img" ]; then
      echo "core_${img}_sha256=$(sha256_file "$CORE_OUT/$img" | awk '{print $1}')"
    fi
  done
  if [ -f "$CORE_OUT/super.img" ] && [ -f "$CORE_OUT/vbmeta.img" ] && [ -f "$CORE_OUT/vbmeta_system.img" ]; then
    SUPER_FRESH=true
    for pimg in system.img system_ext.img product.img vendor.img; do
      if [ -f "$CORE_OUT/$pimg" ] && [ "$CORE_OUT/$pimg" -nt "$CORE_OUT/super.img" ]; then
        SUPER_FRESH=false
      fi
    done
    echo "core_super_newer_than_partitions=${SUPER_FRESH}"
  fi
  APK_PATH=$(find "$IVI_OUT" -path '*/ODDStatusPresentationApplication/ODDStatusPresentationApplication.apk' 2>/dev/null | head -n 1 || true)
  if [ -n "$APK_PATH" ]; then
    echo "odd_app_apk=$APK_PATH"
    echo "odd_app_apk_sha256=$(sha256_file "$APK_PATH" | awk '{print $1}')"
  fi
} >> "$OUT_DIR/guest_stage_facts.txt"

echo "ODD_GUEST_STAGE_AND_BUILD_OK siblings_unchanged=true core_lunch=${CORE_LUNCH_TARGET} ivi_lunch=${IVI_LUNCH_TARGET}"
