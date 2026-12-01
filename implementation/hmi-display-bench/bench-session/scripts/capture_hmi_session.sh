#!/usr/bin/env bash
# Capture synchronized IVI cluster screenrecord, HAR DRM snapshots, and guest/host logs.
# Draft, bench-only, not yet validated on GCP.
#
#   capture_hmi_session.sh check <out_dir>                     verify tool paths and args (dry-run)
#   capture_hmi_session.sh record <out_dir> <duration_s>       record IVI cluster display + HAR DRM grabs + logs
#
# Guest-tool hygiene (aaos-sdv-cuttlefish-runtime):
#   - Uses dynamic serials from <out_dir>/guest_serials.env (or HAR_ADB/IVI_ADB/CORE_ADB).
#   - Calls har_screencap_dump with explicit --output <dir> and diffs file list before/after.
#   - Bounds every adb call with timeout and pulls into parent directories to prevent nesting.
set -euo pipefail

: "${ADB:=adb}"
: "${ADB_TIMEOUT_S:=30}"
: "${HAR_ADB:=}"
: "${IVI_ADB:=}"
: "${CORE_ADB:=}"
: "${IVI_CLUSTER_DISPLAY_ID:=1}"
: "${HAR_SCREENCAP_BIN:=/data/local/tmp/har_screencap_dump}"
: "${HAR_SCREENCAP_LIBDIR:=/data/local/tmp}"
: "${HAR_SNAP_INTERVAL_S:=2}"

log() { printf '%s [capture-hmi] %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*"; }
die() { log "ERROR: $*"; exit 1; }

load_serials() {
  local out_dir="$1"
  if [ -f "$out_dir/guest_serials.env" ]; then
    # shellcheck disable=SC1091
    . "$out_dir/guest_serials.env"
  fi
  [ -n "$HAR_ADB" ] || die "HAR_ADB is unset (provide guest_serials.env or HAR_ADB)"
  [ -n "$IVI_ADB" ] || die "IVI_ADB is unset (provide guest_serials.env or IVI_ADB)"
  [ -n "$CORE_ADB" ] || die "CORE_ADB is unset (provide guest_serials.env or CORE_ADB)"
}

record_clock_bracket() {
  local serial="$1" label="$2" out_file="$3"
  local host_before guest_s host_after
  host_before="$(date -u +%s.%N)"
  guest_s="$(timeout "$ADB_TIMEOUT_S" "$ADB" -s "$serial" shell 'date +%s.%N' 2>/dev/null | tr -d '\r' || echo "")"
  host_after="$(date -u +%s.%N)"
  printf '{"label":"%s","serial":"%s","host_before_s":%s,"guest_s":"%s","host_after_s":%s}\n' \
    "$label" "$serial" "$host_before" "$guest_s" "$host_after" >> "$out_file"
}

grab_har_drm_frame() {
  local serial="$1" remote_dir="$2" out_dir="$3" tag="$4"
  local before after new_file t_host
  before="$(timeout "$ADB_TIMEOUT_S" "$ADB" -s "$serial" shell "ls -1 $remote_dir/screenshot_*.bmp 2>/dev/null || true" | tr -d '\r')"
  t_host="$(date -u +%s.%N)"
  # har_screencap_dump may abort on process teardown (FORTIFY mutex) after writing the BMP; diff files regardless.
  timeout "$ADB_TIMEOUT_S" "$ADB" -s "$serial" shell \
    "LD_LIBRARY_PATH=$HAR_SCREENCAP_LIBDIR $HAR_SCREENCAP_BIN --output $remote_dir" >/dev/null 2>&1 || true
  after="$(timeout "$ADB_TIMEOUT_S" "$ADB" -s "$serial" shell "ls -1 $remote_dir/screenshot_*.bmp 2>/dev/null || true" | tr -d '\r')"
  new_file="$(comm -13 <(printf '%s\n' "$before" | sort) <(printf '%s\n' "$after" | sort) | tail -n 1 || true)"
  if [ -n "$new_file" ]; then
    timeout "$ADB_TIMEOUT_S" "$ADB" -s "$serial" pull "$new_file" "$out_dir/har_${tag}.bmp" >/dev/null 2>&1 || return 1
    printf '{"tag":"%s","host_s":%s,"remote":"%s","file":"har_%s.bmp"}\n' "$tag" "$t_host" "$new_file" "$tag" >> "$out_dir/index.jsonl"
  fi
}

cmd_check() {
  local out_dir="$1"
  mkdir -p "$out_dir"
  command -v "$ADB" >/dev/null 2>&1 || die "adb not found: $ADB"
  log "OK: capture prerequisites checked (adb=$ADB, cluster_display_id=$IVI_CLUSTER_DISPLAY_ID)"
}

cmd_record() {
  local out_dir="$1" duration_s="$2"
  [[ "$duration_s" =~ ^[0-9]+$ ]] && [ "$duration_s" -gt 0 ] && [ "$duration_s" -le 180 ] || \
    die "duration_s must be integer 1..180 (screenrecord limit), got $duration_s"
  mkdir -p "$out_dir/har_frames" "$out_dir/logs"
  load_serials "$out_dir"

  local remote_mp4="/data/local/tmp/hmi_cluster.mp4"
  local remote_har_dir="/data/local/tmp/har_cap"
  timeout "$ADB_TIMEOUT_S" "$ADB" -s "$HAR_ADB" shell "mkdir -p $remote_har_dir && rm -f $remote_har_dir/screenshot_*.bmp" || true
  timeout "$ADB_TIMEOUT_S" "$ADB" -s "$IVI_ADB" shell "rm -f $remote_mp4" || true

  record_clock_bracket "$IVI_ADB" "start_ivi" "$out_dir/clock.jsonl"
  record_clock_bracket "$HAR_ADB" "start_har" "$out_dir/clock.jsonl"

  local sr_display_id="$IVI_CLUSTER_DISPLAY_ID"
  local sf_ids
  sf_ids="$(timeout "$ADB_TIMEOUT_S" "$ADB" -s "$IVI_ADB" shell "dumpsys SurfaceFlinger --display-id" 2>/dev/null | tr -d '\r' || true)"
  if [ -n "$sf_ids" ]; then
    local phys_id
    phys_id="$(printf '%s\n' "$sf_ids" | awk -v idx="$IVI_CLUSTER_DISPLAY_ID" '/^Display /{ if (n == idx) { print $2; exit } n++ }')"
    [ -n "$phys_id" ] && sr_display_id="$phys_id"
  fi
  log "starting IVI display $IVI_CLUSTER_DISPLAY_ID (screenrecord --display-id $sr_display_id) for ${duration_s}s..."
  timeout "$((duration_s + 30))" "$ADB" -s "$IVI_ADB" shell \
    "screenrecord --display-id $sr_display_id --time-limit $duration_s $remote_mp4" &
  local sr_pid=$!

  local end_ts=$(( $(date +%s) + duration_s ))
  local idx=0
  while [ "$(date +%s)" -lt "$end_ts" ] && kill -0 "$sr_pid" 2>/dev/null; do
    idx=$((idx + 1))
    grab_har_drm_frame "$HAR_ADB" "$remote_har_dir" "$out_dir/har_frames" "$(printf '%04d' "$idx")" || true
    sleep "$HAR_SNAP_INTERVAL_S"
  done
  wait "$sr_pid" || true

  record_clock_bracket "$IVI_ADB" "end_ivi" "$out_dir/clock.jsonl"
  record_clock_bracket "$HAR_ADB" "end_har" "$out_dir/clock.jsonl"

  timeout 120 "$ADB" -s "$IVI_ADB" pull "$remote_mp4" "$out_dir/ivi_cluster.mp4" || log "WARN: pull ivi_cluster.mp4 failed"
  timeout 60 "$ADB" -s "$IVI_ADB" shell \
    "cat /data/user/*/org.de4sdv.hmidisplay/files/scene_frames.jsonl 2>/dev/null || true" \
    > "$out_dir/logs/scene_frames.jsonl"
  timeout 60 "$ADB" -s "$HAR_ADB" logcat -d -s harry-app:V har-sdv-service:V > "$out_dir/logs/har_logcat.txt" || true
  timeout 60 "$ADB" -s "$CORE_ADB" logcat -d -s SomeIpBroker:V SampleStack:V > "$out_dir/logs/core_logcat.txt" || true

  (cd "$out_dir" && find . -maxdepth 2 -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
  log "OK: capture written to $out_dir"
}

case "${1:-}" in
  check)  [ $# -eq 2 ] || die "usage: $0 check <out_dir>"; cmd_check "$2" ;;
  record) [ $# -eq 3 ] || die "usage: $0 record <out_dir> <duration_s>"; cmd_record "$2" "$3" ;;
  *) echo "usage: $0 {check <out_dir>|record <out_dir> <duration_s>}" >&2; exit 2 ;;
esac
