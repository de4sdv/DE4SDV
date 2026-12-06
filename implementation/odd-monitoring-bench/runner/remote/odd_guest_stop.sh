#!/usr/bin/env bash
# Cleanly stop all Cuttlefish guest groups on the protected AAOS guest host and verify crosvm == 0.
#
# Always prints a final status line:
#   crosvm_processes_after_stop: <N>
# where <N> is "unknown" whenever pgrep fails (rc > 1 or non-numeric output).
# Exits 0 ONLY when verified crosvm_processes_after_stop == 0.
set -uo pipefail

AOSP_TOP="${AOSP_TOP:-$HOME/aosp}"
CVD_BIN="${CVD:-}"
STOP_TRIES="${STOP_TRIES:-2}"
STOP_SETTLE_S="${STOP_SETTLE_S:-5}"

if [ -z "$CVD_BIN" ]; then
  if [ -x "$AOSP_TOP/out/host/linux-x86/bin/cvd" ]; then
    CVD_BIN="$AOSP_TOP/out/host/linux-x86/bin/cvd"
  else
    CVD_BIN=$(command -v cvd || true)
  fi
fi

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

list_groups() {
  [ -n "$CVD_BIN" ] || return 0
  "$CVD_BIN" fleet 2>/dev/null | python3 -c '
import json, sys
raw = sys.stdin.read()
idx = raw.find("{")
if idx < 0:
    raise SystemExit(0)
try:
    fleet = json.loads(raw[idx:])
except ValueError:
    raise SystemExit(0)
for g in fleet.get("groups", []):
    name = g.get("group_name")
    if name:
        print(name)
'
}

echo "cvd=${CVD_BIN:-none} crosvm_before=$(crosvm_count)"
for try_idx in $(seq 1 "$STOP_TRIES"); do
  while IFS= read -r grp; do
    [ -n "$grp" ] || continue
    echo "+ $CVD_BIN --group_name=$grp stop"
    "$CVD_BIN" --group_name="$grp" stop 2>&1 | tail -n 3 || echo "WARNING: cvd stop $grp failed"
  done < <(list_groups)
  sleep "$STOP_SETTLE_S"
  [ "$(crosvm_count)" = "0" ] && break
  echo "crosvm still running after try $try_idx"
done

N=$(crosvm_count)
echo "crosvm_processes_after_stop: $N"
[ "$N" = "0" ]
