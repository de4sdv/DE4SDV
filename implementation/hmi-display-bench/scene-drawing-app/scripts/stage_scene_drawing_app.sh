#!/usr/bin/env bash
# Stage, verify, and install SceneDrawingApplication (INC-HMI-001) into an AOSP tree and IVI guest.
# Draft, bench-only, not yet validated. Mirrors driver-assistance-bench/ivi-warning-app/scripts/.
#
#   stage_scene_drawing_app.sh check        verify contract/ACL/manifest/build-file alignment
#   stage_scene_drawing_app.sh stage        copy app, proto, and Gateway Java sources into AOSP_TOP
#   stage_scene_drawing_app.sh install      adb-push built APK + IVI ACLs onto IVI guest
#   stage_scene_drawing_app.sh revert       remove staged directory from AOSP_TOP
set -euo pipefail

HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
APP_ROOT="$(cd -- "$HERE/.." && pwd)"
CONTRACT_ROOT="$(cd -- "$APP_ROOT/../scene-contract" && pwd)"
IDS="$CONTRACT_ROOT/service_ids.json"
PROTO_SRC="$CONTRACT_ROOT/contract/de4sdv_hmi_display_scene.proto"
ACLS="$CONTRACT_ROOT/interop/acl"

: "${AOSP_TOP:=$HOME/aosp}"
: "${AOSP_HOST_OUT:=$AOSP_TOP/out/host/linux-x86}"
: "${IVI_PRODUCT:=sdv_ivi_cf}"
: "${ADB:=$AOSP_HOST_OUT/bin/adb}"
: "${IVI_ADB:=0.0.0.0:6522}"
: "${ADB_TIMEOUT_S:=120}"
: "${GATEWAY_JAVA_SRC:=$AOSP_TOP/system/software_defined_vehicle/sdv_gateway/libsdvgatewayclient_java/src}"
: "${ACL_ROOT:=/product/etc/sdv_authz_acls}"

SAMPLES="$AOSP_TOP/system/software_defined_vehicle/samples"
STAGED="$SAMPLES/de4sdv_hmi_scene_drawing"
APP_MODULE="De4sdvHmiSceneDrawingApp"
APK="$AOSP_TOP/out/target/product/$IVI_PRODUCT/vendor/priv-app/$APP_MODULE/$APP_MODULE.apk"
GUEST_DIR="/vendor/priv-app/$APP_MODULE"
SUBSCRIBER="$APP_ROOT/app/src/org/de4sdv/hmidisplay/ivi/SceneGatewaySubscriber.java"

log() { printf '%s %s\n' "$(date -u +%FT%T.%3NZ)" "$*"; }
ids() { python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print(eval(sys.argv[2], {}, {'d': d}))" "$IDS" "$1"; }
ivi_adb() { timeout "$ADB_TIMEOUT_S" "$ADB" -s "$IVI_ADB" "$@"; }

APP_PACKAGE="$(ids "d['lane_choices']['ivi_subscriber']['package']")"
APP_BUNDLE="$(ids "d['lane_choices']['ivi_subscriber']['bundle']")"
BROKER_PACKAGE="$(ids "d['lane_choices']['sdv_core_broker']['package']")"
BROKER_BUNDLE="$(ids "d['lane_choices']['sdv_core_broker']['bundle']")"
MESSAGE="$(ids "d['icd']['data_tunnel']['message']")"
UNIT="$(ids "d['icd']['data_tunnel']['service_unit']")"

check() {
  local rc=0 f
  for f in "$APP_ROOT/app/Android.bp" "$APP_ROOT/app/AndroidManifest.xml" \
           "$APP_ROOT/contract/Android.bp" "$SUBSCRIBER" "$PROTO_SRC" \
           "$ACLS/ivi_scene_subscriber.textproto" "$ACLS/ivi_broker_object_policy.textproto" \
           "$APP_ROOT/sepolicy/de4sdv_hmi_scene_app.te"; do
    [ -f "$f" ] || { log "ERROR: missing $f"; rc=1; }
  done
  [ "$rc" = 0 ] || return 1
  grep -q "package=\"$APP_PACKAGE\"" "$APP_ROOT/app/AndroidManifest.xml" || { log "ERROR: manifest package mismatch"; rc=1; }
  grep -q "SUBJECT_PACKAGE = \"$APP_PACKAGE\"" "$SUBSCRIBER" || { log "ERROR: subscriber SUBJECT_PACKAGE mismatch"; rc=1; }
  grep -q "SUBJECT_BUNDLE = \"$APP_BUNDLE\"" "$SUBSCRIBER" || { log "ERROR: subscriber SUBJECT_BUNDLE mismatch"; rc=1; }
  grep -q "PUBLISHER_PACKAGE = \"$BROKER_PACKAGE\"" "$SUBSCRIBER" || { log "ERROR: subscriber PUBLISHER_PACKAGE mismatch"; rc=1; }
  grep -q "PUBLISHER_BUNDLE = \"$BROKER_BUNDLE\"" "$SUBSCRIBER" || { log "ERROR: subscriber PUBLISHER_BUNDLE mismatch"; rc=1; }
  grep -q "MESSAGE_NAME = \"$MESSAGE\"" "$SUBSCRIBER" || { log "ERROR: subscriber MESSAGE_NAME mismatch"; rc=1; }
  grep -q "UNIT = \"$UNIT\"" "$SUBSCRIBER" || { log "ERROR: subscriber UNIT mismatch"; rc=1; }
  grep -q "message: \"$MESSAGE\"" "$ACLS/ivi_scene_subscriber.textproto" || { log "ERROR: subscriber ACL message"; rc=1; }
  grep -q "topic: \"$UNIT\"" "$ACLS/ivi_scene_subscriber.textproto" || { log "ERROR: subscriber ACL topic"; rc=1; }
  grep -q "include: \"$APP_PACKAGE.$APP_BUNDLE\"" "$ACLS/ivi_broker_object_policy.textproto" || { log "ERROR: broker object policy reader"; rc=1; }
  grep -q "name: \"$UNIT\"" "$ACLS/ivi_broker_object_policy.textproto" || { log "ERROR: broker object policy unit"; rc=1; }
  if grep -qE '^[[:space:]]*soong_namespace[[:space:]]*\{' "$APP_ROOT/app/Android.bp" "$APP_ROOT/contract/Android.bp"; then
    log "ERROR: soong_namespace must not appear in Android.bp"
    rc=1
  fi
  return "$rc"
}

stage() {
  check
  [ -d "$SAMPLES" ] || { log "ERROR: $SAMPLES not found (set AOSP_TOP)"; return 1; }
  [ -d "$GATEWAY_JAVA_SRC" ] || { log "ERROR: $GATEWAY_JAVA_SRC not found"; return 1; }

  rm -rf "$STAGED"
  mkdir -p "$STAGED/app" "$STAGED/contract" "$STAGED/sepolicy"
  cp -a "$APP_ROOT/app/Android.bp" "$APP_ROOT/app/AndroidManifest.xml" "$APP_ROOT/app/src" "$APP_ROOT/app/resources" "$APP_ROOT/app/tests" "$STAGED/app/"
  cp -a "$GATEWAY_JAVA_SRC/." "$STAGED/app/src/"
  cp -a "$APP_ROOT/contract/Android.bp" "$STAGED/contract/"
  cp -a "$PROTO_SRC" "$STAGED/contract/"
  cp -a "$APP_ROOT/sepolicy/." "$STAGED/sepolicy/"
  log "staged $APP_MODULE into $STAGED"
}

install_guest() {
  check
  [ -f "$APK" ] || { log "ERROR: APK not built: $APK"; return 1; }
  ivi_adb root >/dev/null
  ivi_adb remount >/dev/null
  ivi_adb shell "mkdir -p $GUEST_DIR /vendor/etc/permissions /product/etc/permissions $ACL_ROOT/$APP_PACKAGE $ACL_ROOT/$BROKER_PACKAGE"
  ivi_adb push "$APK" "$GUEST_DIR/$APP_MODULE.apk"
  ivi_adb push "$APP_ROOT/app/privapp-permissions-org.de4sdv.hmidisplay.xml" "/vendor/etc/permissions/privapp-permissions-org.de4sdv.hmidisplay.xml"
  ivi_adb push "$APP_ROOT/app/privapp-permissions-org.de4sdv.hmidisplay.xml" "/product/etc/permissions/privapp-permissions-org.de4sdv.hmidisplay.xml"
  ivi_adb push "$ACLS/ivi_scene_subscriber.textproto" "$ACL_ROOT/$APP_PACKAGE/$APP_BUNDLE.textproto"
  ivi_adb push "$ACLS/ivi_broker_object_policy.textproto" "$ACL_ROOT/$BROKER_PACKAGE/$BROKER_BUNDLE.textproto"
  log "installed $APP_MODULE APK and IVI ACLs onto $IVI_ADB (reboot IVI to reload SD agent ACLs)"
}

revert() {
  rm -rf "$STAGED"
  log "removed $STAGED"
}

case "${1:-}" in
  check) check ;;
  stage) stage ;;
  install) install_guest ;;
  revert) revert ;;
  *) echo "usage: $0 {check|stage|install|revert}" >&2; exit 2 ;;
esac
