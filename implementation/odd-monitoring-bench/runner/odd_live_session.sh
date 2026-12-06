#!/usr/bin/env bash
# Lead-host live cloud session orchestrator for INC-ODD-001 Phase 10b-3.
#
# Enforces fail-closed pre-flight gates before starting ANY VM:
#   1. Explicit --go-decision-id verified APPROVED (and NOT HELD/NO-GO/REJECTED/BLOCKED/NOT APPROVED) in --decisions-file.
#   2. Frozen --freeze-manifest SHA256SUMS strictly verified against --freeze-root.
#   3. --owner-ok-guest-host required whenever the protected AAOS guest host is in scope.
#   4. Placeholder VM/project/zone/gcloud-config names refused in live (non-dry-run) runs.
#   5. Every target VM must already be TERMINATED (never adopts an already-RUNNING VM).
#   6. Expired Spot terminationTime refreshed via `instances set-scheduling` keeping `STOP`.
#
# During live execution:
#   - Waits for SSH readiness (re-checking VM status for Spot preemption) and uploads a SHA-256-verified
#     bench kit preserving scripts/export_odd_openodd_json.py + implementation/odd-monitoring-bench/.
#   - Arms systemd-run --on-active power-off safety nets on every started VM (never shutdown -h +N).
#   - Runs lead watchdog with --parent-pid and (when guest is in scope) --guest-stop-hook.
#   - Runs remote workloads in background + wait so SIGTERM/INT/HUP triggers immediate VM teardown.
#   - Keeps heartbeat fresh through bounded stop-path fetch slots until ended is written.
#   - Stops AAOS Cuttlefish guests cleanly and verifies crosvm == 0 BEFORE stopping the guest VM;
#     refuses to stop the guest VM and exits 11 (ESCALATE) if crosvm count is nonzero or unknown.
#
# Exit codes:
#   0  success (all started VMs confirmed TERMINATED)
#   2  refused before starting any VM
#   3  simulator host preempted / lost during settle
#   4  SSH/SCP, kit upload, or remote workload failure
#   10 cost cap reached
#   11 VM left running (or unsafe guest stop escalation)
#   129/130/143 signal termination (after EXIT trap cleanup)
set -uo pipefail
export LC_ALL=C

HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
BENCH=$(cd -- "$HERE/.." && pwd)
REPO_ROOT=$(cd -- "$BENCH/../.." && pwd)

MODE=""
GO_DECISION_ID=""
DECISIONS_FILE=""
FREEZE_MANIFEST=""
FREEZE_ROOT="$REPO_ROOT"
OWNER_OK_GUEST=0
WITHOUT_GUEST=0
CAP_EUR=""
SESSION_ID=""
OUT_ROOT=""
HOSTS_OVERRIDE=""
DRY=0
EXPORT_BUNDLE=""
TOPOLOGY_JSON=""
GUEST_BRINGUP_CMD=""
SCORE_CARLA_PY="${SCORE_CARLA_PY:-python3}"
BUILD_COMMIT="${BUILD_COMMIT:-}"
REMOTE_AOSP_ROOT="${REMOTE_AOSP_ROOT:-}"
REMOTE_SCORE_ROOT="${REMOTE_SCORE_ROOT:-/opt/odd-b2}"
REMOTE_KIT_ROOT="${REMOTE_KIT_ROOT:-}"
REMOTE_OUT_ROOT="${REMOTE_OUT_ROOT:-/tmp/odd-out}"
SAFETY_NET_S="${ODD_SAFETY_NET_S:-5400}"
SIM_SETTLE_S="${ODD_SIM_SETTLE_S:-30}"
SSH_WAIT_RETRIES="${ODD_SSH_WAIT_RETRIES:-24}"
SSH_WAIT_SLEEP_S="${ODD_SSH_WAIT_SLEEP_S:-5}"
STOP_VERIFY_RETRIES="${ODD_STOP_VERIFY_RETRIES:-12}"
STOP_VERIFY_SLEEP_S="${ODD_STOP_VERIFY_SLEEP_S:-5}"
HEARTBEAT_INTERVAL_S="${ODD_HEARTBEAT_INTERVAL_S:-15}"
HEARTBEAT_GRACE_S="${ODD_HEARTBEAT_GRACE_S:-180}"
WATCHDOG_POLL_S="${ODD_WATCHDOG_POLL_S:-30}"
ENABLE_WATCHDOG="${ODD_ENABLE_WATCHDOG:-1}"
SPOT_MIN_REMAINING_S="${ODD_SPOT_MIN_REMAINING_S:-7200}"
SPOT_EXTEND_S="${ODD_SPOT_EXTEND_S:-14400}"

for _arg in "$@"; do
  [ "$_arg" = "--dry-run" ] && DRY=1
done
export ODD_DRY_RUN="$DRY"

while [ $# -gt 0 ]; do
  case "$1" in
    --mode) MODE=${2:?--mode requires build-score|stage-guests|live-campaign}; shift 2 ;;
    --go-decision-id) GO_DECISION_ID=${2:?--go-decision-id requires an ID}; shift 2 ;;
    --decisions-file) DECISIONS_FILE=${2:?--decisions-file requires a path}; shift 2 ;;
    --freeze-manifest) FREEZE_MANIFEST=${2:?--freeze-manifest requires a file}; shift 2 ;;
    --freeze-root) FREEZE_ROOT=${2:?--freeze-root requires a dir}; shift 2 ;;
    --owner-ok-guest-host) OWNER_OK_GUEST=1; shift ;;
    --without-guest-host) WITHOUT_GUEST=1; shift ;;
    --cap-eur) CAP_EUR=${2:?--cap-eur requires a number}; shift 2 ;;
    --session-id) SESSION_ID=${2:?--session-id requires an id}; shift 2 ;;
    --out-root) OUT_ROOT=${2:?--out-root requires a dir}; shift 2 ;;
    --hosts-override) HOSTS_OVERRIDE=${2:?--hosts-override requires a file}; shift 2 ;;
    --export-bundle) EXPORT_BUNDLE=${2:?--export-bundle requires a local file}; shift 2 ;;
    --topology-json) TOPOLOGY_JSON=${2:?--topology-json requires a local file}; shift 2 ;;
    --guest-bringup-cmd) GUEST_BRINGUP_CMD=${2:?--guest-bringup-cmd requires a command}; shift 2 ;;
    --carla-python) SCORE_CARLA_PY=${2:?--carla-python requires a binary}; shift 2 ;;
    --build-commit) BUILD_COMMIT=${2:?--build-commit requires a sha}; shift 2 ;;
    --dry-run) DRY=1; shift ;;
    -h|--help) sed -n '2,32p' "$0"; exit 0 ;;
    *) echo "ERROR: unknown argument: $1" >&2; exit 2 ;;
  esac
done

if [ -n "$HOSTS_OVERRIDE" ]; then
  export ODD_HOSTS_OVERRIDE="$HOSTS_OVERRIDE"
fi
# shellcheck source=hosts.env
. "$HERE/hosts.env"

GCLOUD_BIN="${ODD_GCLOUD:-gcloud}"

# Validate mode and determine target VM roles + default cost cap.
ROLES=()
case "$MODE" in
  build-score)
    ROLES=(score)
    CAP_EUR="${CAP_EUR:-$CAP_EUR_BUILD_SCORE}"
    ;;
  stage-guests)
    ROLES=(guest)
    CAP_EUR="${CAP_EUR:-$CAP_EUR_STAGE_GUESTS}"
    ;;
  live-campaign)
    if [ "$WITHOUT_GUEST" = 1 ]; then
      ROLES=(sim score)
    else
      ROLES=(sim score guest)
    fi
    CAP_EUR="${CAP_EUR:-$CAP_EUR_LIVE_CAMPAIGN}"
    ;;
  *)
    echo "REFUSED: --mode must be build-score, stage-guests, or live-campaign" >&2
    exit 2
    ;;
esac

# Validate scalar identifiers strictly (prevent quoting / injection bugs in remote commands).
SESSION_ID="${SESSION_ID:-odd-$(date -u +%Y%m%dT%H%M%SZ)}"
[[ "$SESSION_ID" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || {
  echo "REFUSED: invalid --session-id '$SESSION_ID' (allowed: [A-Za-z0-9._-]+)" >&2
  exit 2
}
[[ "$SIM_CARLA_PORT" =~ ^[0-9]+$ ]] && [ "$SIM_CARLA_PORT" -ge 1 ] && [ "$SIM_CARLA_PORT" -le 65535 ] || {
  echo "REFUSED: invalid SIM_CARLA_PORT '$SIM_CARLA_PORT'" >&2
  exit 2
}
if [ -z "$BUILD_COMMIT" ]; then
  BUILD_COMMIT=$(git -C "$REPO_ROOT" rev-parse HEAD 2>/dev/null || echo "unknown")
fi
[[ "$BUILD_COMMIT" =~ ^[A-Za-z0-9._-]+$ ]] || {
  echo "REFUSED: invalid --build-commit '$BUILD_COMMIT'" >&2
  exit 2
}

# Gate 1: explicit GO decision ID verified APPROVED and NOT HELD/NO-GO/REJECTED/BLOCKED/NOT APPROVED.
[ -n "$GO_DECISION_ID" ] || { echo "REFUSED: --go-decision-id is required" >&2; exit 2; }
[ -n "$DECISIONS_FILE" ] && [ -f "$DECISIONS_FILE" ] || { echo "REFUSED: missing --decisions-file: $DECISIONS_FILE" >&2; exit 2; }
python3 - "$DECISIONS_FILE" "$GO_DECISION_ID" <<'PY' || exit 2
import re
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
did = sys.argv[2].strip()
pattern = re.compile(r"(?m)^(#{1,6})\s+.*?" + re.escape(did) + r"\b.*$")
m = pattern.search(text)
if not m:
    print(f"REFUSED: decision ID '{did}' not found in {sys.argv[1]}", file=sys.stderr)
    raise SystemExit(2)
level = len(m.group(1))
start = m.start()
next_hdr = re.search(r"(?m)^#{1," + str(level) + r"}\s+", text[m.end():])
block = text[start : m.end() + next_hdr.start()] if next_hdr else text[start:]
upper = block.upper()
for forbidden in ("HELD", "NO-GO", "REJECTED", "BLOCKED", "REVOKED", "NOT APPROVED", "UNAPPROVED", "DISAPPROVED"):
    if forbidden in upper:
        print(f"REFUSED: decision '{did}' contains blocking status '{forbidden}'", file=sys.stderr)
        raise SystemExit(2)
if not re.search(r"\bAPPROVED\b", upper):
    print(f"REFUSED: decision '{did}' is not marked APPROVED", file=sys.stderr)
    raise SystemExit(2)
print(f"GO_DECISION_VERIFIED id={did}")
PY

# Gate 2: strict SHA256SUMS verification of the frozen review package.
[ -n "$FREEZE_MANIFEST" ] && [ -f "$FREEZE_MANIFEST" ] || { echo "REFUSED: missing --freeze-manifest: $FREEZE_MANIFEST" >&2; exit 2; }
[ -d "$FREEZE_ROOT" ] || { echo "REFUSED: missing --freeze-root: $FREEZE_ROOT" >&2; exit 2; }
python3 - "$FREEZE_MANIFEST" "$FREEZE_ROOT" <<'PY' || exit 2
import hashlib
import sys
from pathlib import Path

manifest = Path(sys.argv[1])
root = Path(sys.argv[2]).resolve()
lines = [ln.strip() for ln in manifest.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.strip().startswith("#")]
if not lines:
    print("REFUSED: empty --freeze-manifest", file=sys.stderr)
    raise SystemExit(2)
for ln in lines:
    parts = ln.split(None, 1)
    if len(parts) != 2:
        print(f"REFUSED: malformed SHA256SUMS line: {ln}", file=sys.stderr)
        raise SystemExit(2)
    expected, rel = parts[0].lower(), parts[1].lstrip("*").strip()
    target = (root / rel).resolve()
    if not target.is_file():
        print(f"REFUSED: frozen file missing: {rel}", file=sys.stderr)
        raise SystemExit(2)
    actual = hashlib.sha256(target.read_bytes()).hexdigest()
    if actual != expected:
        print(f"REFUSED: SHA-256 mismatch for {rel}: expected {expected}, got {actual}", file=sys.stderr)
        raise SystemExit(2)
print(f"FREEZE_MANIFEST_VERIFIED entries={len(lines)}")
PY

# Gate 3: protected guest host & mode-specific input file checks BEFORE starting ANY VM.
role_in_scope() {
  local want=$1 r
  for r in ${ROLES[@]+"${ROLES[@]}"}; do
    [ "$r" = "$want" ] && return 0
  done
  return 1
}

if role_in_scope guest && [ "$OWNER_OK_GUEST" != 1 ]; then
  echo "REFUSED: --owner-ok-guest-host is required for mode=$MODE (protected AAOS guest host)" >&2
  exit 2
fi

if [ "$MODE" = "build-score" ]; then
  [ -n "$EXPORT_BUNDLE" ] && [ -f "$EXPORT_BUNDLE" ] || {
    echo "REFUSED: existing local --export-bundle file is required for mode=build-score" >&2
    exit 2
  }
fi

if [ "$MODE" = "stage-guests" ]; then
  [ -n "$TOPOLOGY_JSON" ] && [ -f "$TOPOLOGY_JSON" ] || {
    echo "REFUSED: existing local --topology-json file is required for mode=stage-guests" >&2
    exit 2
  }
fi

if [ "$MODE" = "live-campaign" ] && role_in_scope guest && [ -z "$GUEST_BRINGUP_CMD" ]; then
  echo "REFUSED: --guest-bringup-cmd is required for live-campaign with guest host (or pass --without-guest-host)" >&2
  exit 2
fi

# Validate cap is positive numeric.
python3 - "$CAP_EUR" <<'PY' || exit 2
import sys
try:
    v = float(sys.argv[1])
    assert v > 0.0
except Exception:
    print(f"REFUSED: invalid --cap-eur '{sys.argv[1]}'", file=sys.stderr)
    raise SystemExit(2)
PY

# Role accessors (bash 3.2 safe — no associative arrays).
role_vm() {
  case "$1" in
    sim) echo "$SIM_VM" ;;
    score) echo "$SCORE_VM" ;;
    guest) echo "$GUEST_VM" ;;
  esac
}
role_project() {
  case "$1" in
    sim) echo "$SIM_PROJECT" ;;
    score) echo "$SCORE_PROJECT" ;;
    guest) echo "$GUEST_PROJECT" ;;
  esac
}
role_zone() {
  case "$1" in
    sim) echo "$SIM_ZONE" ;;
    score) echo "$SCORE_ZONE" ;;
    guest) echo "$GUEST_ZONE" ;;
  esac
}
role_eur_h() {
  case "$1" in
    sim) echo "$SIM_EUR_H" ;;
    score) echo "$SCORE_EUR_H" ;;
    guest) echo "$GUEST_EUR_H" ;;
  esac
}
role_iap() {
  case "$1" in
    sim) echo "$SIM_SSH_IAP" ;;
    score) echo "$SCORE_SSH_IAP" ;;
    guest) echo "$GUEST_SSH_IAP" ;;
  esac
}

# Gate 4: refuse placeholder VM/project/zone/config names in live (non-dry-run) mode.
# Uses the real da-hosts.env schema (*_VM, *_PROJECT, *_ZONE, GCLOUD_CONFIGURATION) — never *_HOST.
if [ "$DRY" != 1 ]; then
  case "$GCLOUD_CONFIGURATION" in
    ""|bench-*) echo "REFUSED: placeholder/empty GCLOUD_CONFIGURATION '$GCLOUD_CONFIGURATION' in live mode" >&2; exit 2 ;;
  esac
  for r in ${ROLES[@]+"${ROLES[@]}"}; do
    for val in "$(role_vm "$r")" "$(role_project "$r")" "$(role_zone "$r")"; do
      case "$val" in
        ""|bench-*) echo "REFUSED: placeholder/empty host setting '$val' for role=$r in live mode" >&2; exit 2 ;;
      esac
    done
  done
fi

OUT_ROOT="${OUT_ROOT:-${TMPDIR:-/tmp}/de4sdv-odd-sessions}"
SESSION_DIR="$OUT_ROOT/$SESSION_ID"
mkdir -p "$SESSION_DIR/logs" "$SESSION_DIR/fetched"

REMOTE_KIT_ROOT="${REMOTE_KIT_ROOT:-/tmp/odd-kit-${SESSION_ID}}"
REMOTE_BENCH_DIR="$REMOTE_KIT_ROOT/implementation/odd-monitoring-bench"

HEARTBEAT_FILE="$SESSION_DIR/heartbeat"
ENDED_FILE="$SESSION_DIR/ended"
WATCHDOG_STATE="$SESSION_DIR/watchdog_state.json"
SUMMARY_FILE="$SESSION_DIR/session_summary.json"
STARTED_UTC=$(date -u +%Y-%m-%dT%H:%M:%SZ)

# Tracking arrays for cleanup (bash 3.2 safe indexed arrays).
STARTED_ROLES=()
STARTED_TIMESTAMPS=()
SAFETY_ARMED_ROLES=()
VXLAN_ROLES_UP=()
LEFT_RUNNING_ROLES=()
HEARTBEAT_PID=""
WATCHDOG_PID=""
WORKLOAD_PID=""
MAIN_RC=0
CLEANUP_RAN=0
LIVE_CARLA_IP=""
LIVE_SCORE_IP=""
LIVE_GUEST_IP=""

# ==============================================================================
# ALL EXIT-TRAP HELPER FUNCTIONS DEFINED BEFORE `trap cleanup EXIT`!
# ==============================================================================

shell_quote() {
  printf '%q' "$1"
}

local_sha256() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | awk '{print $1}'
  else
    shasum -a 256 "$1" | awk '{print $1}'
  fi
}

run_bounded() {
  local secs=$1; shift
  if command -v timeout >/dev/null 2>&1; then
    timeout --foreground --kill-after=10 "$secs" "$@"
  elif [ "$DRY" = 1 ]; then
    python3 -c 'import subprocess, sys
try:
    p = subprocess.run(sys.argv[2:], timeout=float(sys.argv[1]))
    sys.exit(p.returncode)
except subprocess.TimeoutExpired:
    sys.exit(124)' "$secs" "$@"
  else
    echo "ERROR: timeout binary is required for live execution" >&2
    return 127
  fi
}

gc() {
  local secs=$1 proj=$2; shift 2
  run_bounded "$secs" "$GCLOUD_BIN" "$@" \
    --configuration="$GCLOUD_CONFIGURATION" \
    --project="$proj" \
    </dev/null
}

ssh_role() {
  local secs=$1 role=$2 cmd=$3
  local vm proj zone iap
  vm=$(role_vm "$role")
  proj=$(role_project "$role")
  zone=$(role_zone "$role")
  iap=$(role_iap "$role")
  local iap_args=()
  if [ "$iap" = 1 ]; then
    iap_args=(--tunnel-through-iap)
  fi
  run_bounded "$secs" "$GCLOUD_BIN" compute ssh "$vm" \
    --configuration="$GCLOUD_CONFIGURATION" \
    --project="$proj" \
    --zone="$zone" \
    ${iap_args[@]+"${iap_args[@]}"} \
    --quiet \
    --command="$cmd" \
    </dev/null
}

scp_to_role() {
  local secs=$1 role=$2 local_path=$3 remote_path=$4
  local vm proj zone iap
  vm=$(role_vm "$role")
  proj=$(role_project "$role")
  zone=$(role_zone "$role")
  iap=$(role_iap "$role")
  local iap_args=()
  if [ "$iap" = 1 ]; then
    iap_args=(--tunnel-through-iap)
  fi
  run_bounded "$secs" "$GCLOUD_BIN" compute scp \
    --configuration="$GCLOUD_CONFIGURATION" \
    --project="$proj" \
    --zone="$zone" \
    ${iap_args[@]+"${iap_args[@]}"} \
    --quiet \
    "$local_path" "${vm}:${remote_path}" </dev/null
}

scp_from_role() {
  local secs=$1 role=$2 remote_path=$3 local_path=$4
  local vm proj zone iap
  vm=$(role_vm "$role")
  proj=$(role_project "$role")
  zone=$(role_zone "$role")
  iap=$(role_iap "$role")
  local iap_args=()
  if [ "$iap" = 1 ]; then
    iap_args=(--tunnel-through-iap)
  fi
  run_bounded "$secs" "$GCLOUD_BIN" compute scp \
    --configuration="$GCLOUD_CONFIGURATION" \
    --project="$proj" \
    --zone="$zone" \
    ${iap_args[@]+"${iap_args[@]}"} \
    --quiet \
    "${vm}:${remote_path}" "$local_path" </dev/null
}

touch_heartbeat() {
  date -u +%Y-%m-%dT%H:%M:%SZ > "$HEARTBEAT_FILE"
}

start_heartbeat_loop() {
  touch_heartbeat
  (
    while [ ! -f "$ENDED_FILE" ]; do
      date -u +%Y-%m-%dT%H:%M:%SZ > "$HEARTBEAT_FILE"
      sleep "$HEARTBEAT_INTERVAL_S"
    done
  ) &
  HEARTBEAT_PID=$!
}

stop_heartbeat_loop() {
  if [ -n "$HEARTBEAT_PID" ]; then
    kill -TERM "$HEARTBEAT_PID" 2>/dev/null || true
    wait "$HEARTBEAT_PID" 2>/dev/null || true
    HEARTBEAT_PID=""
  fi
}

stop_watchdog_proc() {
  if [ -n "$WATCHDOG_PID" ]; then
    kill -TERM "$WATCHDOG_PID" 2>/dev/null || true
    wait "$WATCHDOG_PID" 2>/dev/null || true
    WATCHDOG_PID=""
  fi
}

kill_pid_tree() {
  local sig=$1 pid=$2 child
  for child in $(pgrep -P "$pid" 2>/dev/null || true); do
    kill_pid_tree "$sig" "$child"
  done
  kill "-$sig" "$pid" 2>/dev/null || true
}

stop_workload_proc() {
  if [ -n "$WORKLOAD_PID" ]; then
    kill_pid_tree TERM "$WORKLOAD_PID"
    sleep 0.2
    kill_pid_tree KILL "$WORKLOAD_PID"
    wait "$WORKLOAD_PID" 2>/dev/null || true
    WORKLOAD_PID=""
  fi
}

describe_vm_status() {
  local role=$1 out rc
  out=$(gc 30 "$(role_project "$role")" compute instances describe "$(role_vm "$role")" \
    --zone="$(role_zone "$role")" \
    --format="value(status)" 2>/dev/null)
  rc=$?
  [ "$rc" = 0 ] || { echo "ERROR"; return 1; }
  printf '%s' "$out" | head -n 1 | tr -d '[:space:]'
}

describe_vm_last_start() {
  local role=$1
  gc 30 "$(role_project "$role")" compute instances describe "$(role_vm "$role")" \
    --zone="$(role_zone "$role")" \
    --format="value(lastStartTimestamp)" 2>/dev/null | head -n 1 | tr -d '[:space:]'
}

describe_vm_internal_ip() {
  local role=$1
  gc 30 "$(role_project "$role")" compute instances describe "$(role_vm "$role")" \
    --zone="$(role_zone "$role")" \
    --format="value(networkInterfaces[0].networkIP)" 2>/dev/null | head -n 1 | tr -d '[:space:]'
}

is_role_armed() {
  local want=$1 r
  for r in ${SAFETY_ARMED_ROLES[@]+"${SAFETY_ARMED_ROLES[@]}"}; do
    [ "$r" = "$want" ] && return 0
  done
  return 1
}

disarm_safety_net_role() {
  local role=$1 q_sid q_script
  if ! is_role_armed "$role"; then
    return 0
  fi
  q_sid=$(shell_quote "$SESSION_ID")
  q_script=$(shell_quote "$REMOTE_BENCH_DIR/runner/remote/odd_safety_net.sh")
  ssh_role 30 "$role" "ODD_SAFETY_TAG=$q_sid bash $q_script disarm $q_sid" \
    >> "$SESSION_DIR/logs/teardown_${role}.log" 2>&1 || true
}

stop_guest_cleanly() {
  local out rc q_script
  q_script=$(shell_quote "$REMOTE_BENCH_DIR/runner/remote/odd_guest_stop.sh")
  out=$(ssh_role 120 guest "bash $q_script" 2>&1)
  rc=$?
  printf '%s\n' "$out" >> "$SESSION_DIR/logs/teardown_guest.log"
  if [ "$rc" = 0 ] && printf '%s\n' "$out" | grep -q 'crosvm_processes_after_stop: 0'; then
    return 0
  fi
  echo "ESCALATE: guest host failed clean cvd stop / crosvm==0 verification (rc=$rc)" >&2
  return 1
}

stop_vm_and_verify() {
  local role=$1
  local vm proj zone i st
  vm=$(role_vm "$role")
  proj=$(role_project "$role")
  zone=$(role_zone "$role")

  disarm_safety_net_role "$role"

  if [ "$role" = "guest" ]; then
    if ! stop_guest_cleanly; then
      LEFT_RUNNING_ROLES+=("$role")
      return 1
    fi
  fi

  gc 90 "$proj" compute instances stop "$vm" --zone="$zone" --quiet \
    >> "$SESSION_DIR/logs/teardown_${role}.log" 2>&1 || true

  for i in $(seq 1 "$STOP_VERIFY_RETRIES"); do
    st=$(describe_vm_status "$role" || echo "UNKNOWN")
    if [ "$st" = "TERMINATED" ] || [ "$st" = "STOPPED" ]; then
      echo "VM_STOP_VERIFIED role=$role vm=$vm status=$st"
      return 0
    fi
    sleep "$STOP_VERIFY_SLEEP_S"
  done

  echo "ESCALATE: VM role=$role vm=$vm did not reach TERMINATED (last status=${st:-UNKNOWN})" >&2
  LEFT_RUNNING_ROLES+=("$role")
  return 1
}

write_watchdog_state() {
  python3 - "$WATCHDOG_STATE" "$SESSION_ID" "$GCLOUD_CONFIGURATION" "$CAP_EUR" \
            "$HEARTBEAT_FILE" "$ENDED_FILE" "$HEARTBEAT_GRACE_S" \
            "${#STARTED_ROLES[@]}" ${STARTED_ROLES[@]+"${STARTED_ROLES[@]}"} \
            ${STARTED_TIMESTAMPS[@]+"${STARTED_TIMESTAMPS[@]}"} <<'PY'
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

out = Path(sys.argv[1])
sid = sys.argv[2]
cfg = sys.argv[3]
cap = float(sys.argv[4])
hb = sys.argv[5]
ended = sys.argv[6]
grace = int(sys.argv[7])
n = int(sys.argv[8])
roles = sys.argv[9 : 9 + n]
starts = sys.argv[9 + n : 9 + 2 * n]

env = os.environ
hosts = []
for role, ts in zip(roles, starts):
    pfx = role.upper()
    hosts.append({
        "role": role,
        "vm": env.get(f"{pfx}_VM", ""),
        "project": env.get(f"{pfx}_PROJECT", ""),
        "zone": env.get(f"{pfx}_ZONE", ""),
        "eur_h": float(env.get(f"{pfx}_EUR_H", "0")),
        "expected_last_start": ts,
        "started_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "protected_guest": role == "guest",
    })

doc = {
    "session_id": sid,
    "gcloud_configuration": cfg,
    "cap_eur": cap,
    "heartbeat_file": hb,
    "ended_file": ended,
    "heartbeat_grace_s": grace,
    "hosts": hosts,
}
tmp = out.with_suffix(".tmp")
tmp.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
tmp.replace(out)
PY
}

write_session_summary() {
  local final_rc=$1
  local ended_utc
  ended_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  python3 - "$SUMMARY_FILE" "$SESSION_ID" "$MODE" "$GO_DECISION_ID" "$CAP_EUR" \
            "$STARTED_UTC" "$ended_utc" "$MAIN_RC" "$final_rc" "$DRY" "$LIVE_CARLA_IP" \
            "${#STARTED_ROLES[@]}" ${STARTED_ROLES[@]+"${STARTED_ROLES[@]}"} \
            ${STARTED_TIMESTAMPS[@]+"${STARTED_TIMESTAMPS[@]}"} \
            "${#LEFT_RUNNING_ROLES[@]}" ${LEFT_RUNNING_ROLES[@]+"${LEFT_RUNNING_ROLES[@]}"} <<'PY'
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

out = Path(sys.argv[1])
sid = sys.argv[2]
mode = sys.argv[3]
go_id = sys.argv[4]
cap_eur = float(sys.argv[5])
started_utc = sys.argv[6]
ended_utc = sys.argv[7]
main_rc = int(sys.argv[8])
final_rc = int(sys.argv[9])
dry = sys.argv[10] == "1"
carla_ip = sys.argv[11]
idx = 12
n_started = int(sys.argv[idx]); idx += 1
s_roles = sys.argv[idx : idx + n_started]; idx += n_started
s_ts_raw = sys.argv[idx : idx + n_started]; idx += n_started
n_left = int(sys.argv[idx]); idx += 1
left_roles = sys.argv[idx : idx + n_left]


def to_utc_z(raw: str) -> str:
    s = raw.strip()
    if not s:
        return ""
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


started = []
for role, raw_ts in zip(s_roles, s_ts_raw):
    started.append({
        "role": role,
        "last_start_raw": raw_ts,
        "last_start_utc": to_utc_z(raw_ts),
    })

doc = {
    "schema": "de4sdv.odd_live_session_summary.v1",
    "session_id": sid,
    "mode": mode,
    "go_decision_id": go_id,
    "dry_run": dry,
    "cap_eur": cap_eur,
    "started_at_utc": started_utc,
    "ended_at_utc": ended_utc,
    "carla_internal_ip": carla_ip,
    "started_vms": started,
    "left_running_roles": left_roles,
    "main_exit_code": main_rc,
    "final_exit_code": final_rc,
}
out.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY
}

teardown_vxlan_roles() {
  local vr q_vxlan vxlan_mode
  q_vxlan=$(shell_quote "$REMOTE_BENCH_DIR/runner/remote/odd_vxlan_bridge.sh")
  for vr in ${VXLAN_ROLES_UP[@]+"${VXLAN_ROLES_UP[@]}"}; do
    if [ "$vr" = "guest" ]; then
      vxlan_mode="guest-host"
    else
      vxlan_mode="host-half"
    fi
    ssh_role 30 "$vr" "sudo bash $q_vxlan $vxlan_mode remove" \
      >> "$SESSION_DIR/logs/teardown_${vr}.log" 2>&1 || true
  done
  VXLAN_ROLES_UP=()
}

cleanup() {
  local rc=$?
  [ "$CLEANUP_RAN" = 1 ] && return 0
  CLEANUP_RAN=1
  trap '' EXIT INT TERM HUP
  MAIN_RC=$rc

  # Terminate any in-flight foreground workload child immediately on signal/exit.
  stop_workload_proc

  # Keep heartbeat alive during stop-path fetch slots and teardown!
  touch_heartbeat

  # Bounded stop-path fetch of partial or final campaign artifacts from score/guest hosts.
  local r idx
  for r in ${STARTED_ROLES[@]+"${STARTED_ROLES[@]}"}; do
    if [ "$r" = "score" ]; then
      touch_heartbeat
      scp_from_role 60 score "$REMOTE_OUT_ROOT/$SESSION_ID/pack.txt" "$SESSION_DIR/fetched/pack.txt" \
        >> "$SESSION_DIR/logs/fetch.log" 2>&1 || true
      scp_from_role 90 score "$REMOTE_OUT_ROOT/$SESSION_ID/odd_campaign_out.tar.gz" "$SESSION_DIR/fetched/odd_campaign_out.tar.gz" \
        >> "$SESSION_DIR/logs/fetch.log" 2>&1 || true
    elif [ "$r" = "guest" ]; then
      touch_heartbeat
      scp_from_role 60 guest "$REMOTE_OUT_ROOT/$SESSION_ID/guest_stage_facts.txt" "$SESSION_DIR/fetched/guest_stage_facts.txt" \
        >> "$SESSION_DIR/logs/fetch.log" 2>&1 || true
      scp_from_role 60 guest "$REMOTE_OUT_ROOT/$SESSION_ID/guest_live_receipts.txt" "$SESSION_DIR/fetched/guest_live_receipts.txt" \
        >> "$SESSION_DIR/logs/fetch.log" 2>&1 || true
    fi
  done

  # Tear down VXLAN vx98 interfaces cleanly before stopping guests / VMs.
  teardown_vxlan_roles

  # Stop started VMs in reverse order (guest first -> score -> sim).
  if [ "${#STARTED_ROLES[@]}" -gt 0 ]; then
    for (( idx=${#STARTED_ROLES[@]}-1; idx>=0; idx-- )); do
      touch_heartbeat
      stop_vm_and_verify "${STARTED_ROLES[$idx]}" || true
    done
  fi

  # Write ended marker and stop heartbeat/watchdog ONLY after teardown finishes.
  date -u +%Y-%m-%dT%H:%M:%SZ > "$ENDED_FILE"
  stop_heartbeat_loop
  stop_watchdog_proc

  local final_rc=$MAIN_RC
  if [ -f "$SESSION_DIR/watchdog_triggered.json" ] && grep -q '"cost_cap_exceeded"' "$SESSION_DIR/watchdog_triggered.json" 2>/dev/null; then
    final_rc=10
  fi
  if [ "${#LEFT_RUNNING_ROLES[@]}" -gt 0 ]; then
    final_rc=11
  fi
  write_session_summary "$final_rc"
  exit "$final_rc"
}

trap cleanup EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
trap 'exit 129' HUP

# ==============================================================================
# Gate 5: Verify EVERY target VM is TERMINATED before starting ANY VM.
# ==============================================================================
for r in ${ROLES[@]+"${ROLES[@]}"}; do
  st=$(describe_vm_status "$r" || echo "ERROR")
  if [ "$st" != "TERMINATED" ] && [ "$st" != "STOPPED" ]; then
    echo "REFUSED: target VM role=$r vm=$(role_vm "$r") is '$st' (must be TERMINATED; never adopts running VMs)" >&2
    exit 2
  fi
done

# ==============================================================================
# Gate 6: Refresh expired terminationTime (SPOT or STANDARD) via `instances set-scheduling` (keeping STOP).
# ==============================================================================
refresh_spot_termination_if_needed() {
  local role=$1
  local vm proj zone sched_json new_term rc
  vm=$(role_vm "$role")
  proj=$(role_project "$role")
  zone=$(role_zone "$role")
  sched_json=$(gc 30 "$proj" compute instances describe "$vm" --zone="$zone" \
    --format="json(scheduling.provisioningModel,scheduling.terminationTime,scheduling.instanceTerminationAction)" 2>/dev/null)
  rc=$?
  if [ "$rc" != 0 ] || [ -z "$sched_json" ]; then
    echo "ERROR: failed describing scheduling metadata for role=$role vm=$vm (rc=$rc)" >&2
    return 1
  fi
  new_term=$(python3 - "$sched_json" "$SPOT_MIN_REMAINING_S" "$SPOT_EXTEND_S" <<'PY'
import json
import sys
from datetime import datetime, timedelta, timezone

doc = json.loads(sys.argv[1])
sched = doc.get("scheduling") or {}
term = str(sched.get("terminationTime") or "").strip()
if not term:
    raise SystemExit(0)
min_rem = int(sys.argv[2])
extend_s = int(sys.argv[3])
now = datetime.now(timezone.utc)
s = term[:-1] + "+00:00" if term.endswith("Z") else term
dt = datetime.fromisoformat(s)
if dt.tzinfo is None:
    dt = dt.replace(tzinfo=timezone.utc)
dt_utc = dt.astimezone(timezone.utc)
if (dt_utc - now).total_seconds() < min_rem:
    fresh = (now + timedelta(seconds=extend_s)).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(fresh)
PY
)
  if [ -n "$new_term" ]; then
    echo "TERMINATION_REFRESH role=$role vm=$vm new_termination_time=$new_term action=STOP"
    gc 45 "$proj" compute instances set-scheduling "$vm" --zone="$zone" \
      --termination-time="$new_term" \
      --instance-termination-action=STOP \
      --quiet >> "$SESSION_DIR/logs/start_${role}.log" 2>&1 || return 1
  fi
  return 0
}

for r in ${ROLES[@]+"${ROLES[@]}"}; do
  refresh_spot_termination_if_needed "$r" || { echo "ERROR: failed refreshing Spot terminationTime for $r" >&2; exit 2; }
done

# Pack deterministic bench kit tarball once locally (preserving scripts/ + implementation/odd-monitoring-bench/).
KIT_TARBALL="$SESSION_DIR/odd_kit.tar.gz"
(
  cd "$REPO_ROOT" || exit 1
  COPYFILE_DISABLE=1 tar -czf "$KIT_TARBALL" \
    --exclude='__pycache__' --exclude='*.pyc' \
    scripts/export_odd_openodd_json.py \
    implementation/odd-monitoring-bench
) || { echo "ERROR: failed packing bench kit tarball" >&2; exit 2; }
KIT_SHA=$(local_sha256 "$KIT_TARBALL")

# Export VM variables so write_watchdog_state reads exact values.
export SIM_VM SIM_PROJECT SIM_ZONE SIM_EUR_H
export SCORE_VM SCORE_PROJECT SCORE_ZONE SCORE_EUR_H
export GUEST_VM GUEST_PROJECT GUEST_ZONE GUEST_EUR_H

start_heartbeat_loop

# ==============================================================================
# Start VMs, wait for SSH readiness, upload verified kit, and arm safety nets.
# ==============================================================================
start_vm_role() {
  local role=$1
  local vm proj zone ts start_rc post_st
  vm=$(role_vm "$role")
  proj=$(role_project "$role")
  zone=$(role_zone "$role")
  echo "STARTING_VM role=$role vm=$vm project=$proj zone=$zone"
  gc 120 "$proj" compute instances start "$vm" --zone="$zone" --quiet \
    >> "$SESSION_DIR/logs/start_${role}.log" 2>&1
  start_rc=$?
  if [ "$start_rc" != 0 ]; then
    # Check whether GCE accepted the start before timeout/error so cleanup() never orphans it.
    post_st=$(describe_vm_status "$role" || echo "UNKNOWN")
    if [ "$post_st" != "TERMINATED" ] && [ "$post_st" != "STOPPED" ]; then
      ts=$(describe_vm_last_start "$role" || true)
      STARTED_ROLES+=("$role")
      STARTED_TIMESTAMPS+=("$ts")
      write_watchdog_state
    fi
    return 1
  fi
  ts=$(describe_vm_last_start "$role")
  STARTED_ROLES+=("$role")
  STARTED_TIMESTAMPS+=("$ts")
  write_watchdog_state
  return 0
}

wait_ssh_ready() {
  local role=$1 i st
  for i in $(seq 1 "$SSH_WAIT_RETRIES"); do
    st=$(describe_vm_status "$role" || echo "UNKNOWN")
    if [ "$st" != "RUNNING" ]; then
      echo "ERROR: role=$role lost while waiting for SSH (status=$st)" >&2
      return 3
    fi
    if ssh_role 20 "$role" "true" >> "$SESSION_DIR/logs/ssh_ready_${role}.log" 2>&1; then
      return 0
    fi
    sleep "$SSH_WAIT_SLEEP_S"
  done
  echo "ERROR: SSH not ready on role=$role after $SSH_WAIT_RETRIES attempts" >&2
  return 4
}

upload_verified_file() {
  local role=$1 local_file=$2 remote_file=$3 expected_sha q_rfile q_rdir q_sha fsize tmp_gz q_rgz
  expected_sha=$(local_sha256 "$local_file")
  q_rfile=$(shell_quote "$remote_file")
  q_rdir=$(shell_quote "$(dirname "$remote_file")")
  q_sha=$(shell_quote "$expected_sha")
  ssh_role 30 "$role" "mkdir -p $q_rdir" >> "$SESSION_DIR/logs/upload_${role}.log" 2>&1 || return 1
  fsize=$(wc -c < "$local_file" | tr -d '[:space:]')
  if [ "${fsize:-0}" -ge 1048576 ] && command -v gzip >/dev/null 2>&1; then
    tmp_gz="$SESSION_DIR/upload_$(basename "$local_file").gz"
    gzip -6 -c "$local_file" > "$tmp_gz" || return 1
    q_rgz=$(shell_quote "${remote_file}.gz")
    scp_to_role 300 "$role" "$tmp_gz" "${remote_file}.gz" >> "$SESSION_DIR/logs/upload_${role}.log" 2>&1 || { rm -f "$tmp_gz"; return 1; }
    rm -f "$tmp_gz"
    ssh_role 60 "$role" "gzip -dc $q_rgz > $q_rfile && rm -f $q_rgz && printf '%s  %s\n' $q_sha $q_rfile | sha256sum -c --quiet -" \
      >> "$SESSION_DIR/logs/upload_${role}.log" 2>&1 || return 1
  else
    scp_to_role 120 "$role" "$local_file" "$remote_file" >> "$SESSION_DIR/logs/upload_${role}.log" 2>&1 || return 1
    ssh_role 30 "$role" "printf '%s  %s\n' $q_sha $q_rfile | sha256sum -c --quiet -" \
      >> "$SESSION_DIR/logs/upload_${role}.log" 2>&1 || return 1
  fi
  return 0
}

upload_kit_to_role() {
  local role=$1 remote_tar q_tar q_kit q_sha
  remote_tar="/tmp/odd_kit_${SESSION_ID}.tar.gz"
  q_tar=$(shell_quote "$remote_tar")
  q_kit=$(shell_quote "$REMOTE_KIT_ROOT")
  q_sha=$(shell_quote "$KIT_SHA")
  scp_to_role 120 "$role" "$KIT_TARBALL" "$remote_tar" >> "$SESSION_DIR/logs/upload_${role}.log" 2>&1 || return 1
  ssh_role 60 "$role" \
    "printf '%s  %s\n' $q_sha $q_tar | sha256sum -c --quiet - && rm -rf $q_kit && mkdir -p $q_kit && tar -xzf $q_tar -C $q_kit && rm -f $q_tar" \
    >> "$SESSION_DIR/logs/upload_${role}.log" 2>&1 || return 1
  return 0
}

arm_safety_net_role() {
  local role=$1 q_sid q_script q_secs q_stop arm_cmd
  q_sid=$(shell_quote "$SESSION_ID")
  q_script=$(shell_quote "$REMOTE_BENCH_DIR/runner/remote/odd_safety_net.sh")
  q_secs=$(shell_quote "$SAFETY_NET_S")
  if [ "$role" = "guest" ]; then
    q_stop=$(shell_quote "bash $(shell_quote "$REMOTE_BENCH_DIR/runner/remote/odd_guest_stop.sh")")
    arm_cmd="ODD_SAFETY_TAG=$q_sid bash $q_script arm $q_secs $q_stop"
  else
    arm_cmd="ODD_SAFETY_TAG=$q_sid bash $q_script arm $q_secs"
  fi
  ssh_role 45 "$role" "$arm_cmd" >> "$SESSION_DIR/logs/safety_${role}.log" 2>&1 || return 1
  SAFETY_ARMED_ROLES+=("$role")
  return 0
}

for r in ${ROLES[@]+"${ROLES[@]}"}; do
  start_vm_role "$r" || { echo "ERROR: failed to start VM role=$r" >&2; exit 4; }
  if [ "$r" = "sim" ]; then
    sleep "$SIM_SETTLE_S"
    st=$(describe_vm_status sim || echo "UNKNOWN")
    if [ "$st" != "RUNNING" ]; then
      echo "ERROR: sim VM did not remain RUNNING after settle (status=$st)" >&2
      exit 3
    fi
    LIVE_CARLA_IP=$(describe_vm_internal_ip sim)
  fi
  wait_ssh_ready "$r" || exit $?
  upload_kit_to_role "$r" || { echo "ERROR: failed uploading verified kit to role=$r" >&2; exit 4; }
  arm_safety_net_role "$r" || { echo "ERROR: failed arming safety net on role=$r" >&2; exit 4; }
done

# Start lead-host cost-cap & heartbeat watchdog with --parent-pid and (when guest in scope) --guest-stop-hook.
if [ "$ENABLE_WATCHDOG" = 1 ]; then
  WD_ARGS=(--state-file "$WATCHDOG_STATE" --poll-s "$WATCHDOG_POLL_S" --gcloud "$GCLOUD_BIN" --parent-pid "$$")
  if [ "$DRY" = 1 ]; then
    WD_ARGS+=(--dry-run)
  fi
  if role_in_scope guest; then
    q_gbin=$(shell_quote "$GCLOUD_BIN")
    q_gvm=$(shell_quote "$GUEST_VM")
    q_gcfg=$(shell_quote "$GCLOUD_CONFIGURATION")
    q_gproj=$(shell_quote "$GUEST_PROJECT")
    q_gzone=$(shell_quote "$GUEST_ZONE")
    q_gstop=$(shell_quote "bash $(shell_quote "$REMOTE_BENCH_DIR/runner/remote/odd_guest_stop.sh")")
    GUEST_IAP_FLAG=""
    [ "$GUEST_SSH_IAP" = 1 ] && GUEST_IAP_FLAG="--tunnel-through-iap"
    GUEST_HOOK="$q_gbin compute ssh $q_gvm --configuration=$q_gcfg --project=$q_gproj --zone=$q_gzone $GUEST_IAP_FLAG --quiet --command=$q_gstop </dev/null"
    WD_ARGS+=(--guest-stop-hook "$GUEST_HOOK")
  fi
  bash "$HERE/odd_watchdog.sh" "${WD_ARGS[@]}" >> "$SESSION_DIR/logs/watchdog.log" 2>&1 &
  WATCHDOG_PID=$!
fi

# ==============================================================================
# Execute mode workload (run in background + wait so SIGTERM/INT/HUP interrupts immediately).
# ==============================================================================
run_workload_interruptible() {
  local secs=$1 role=$2 cmd=$3 log_file=$4
  ssh_role "$secs" "$role" "$cmd" >> "$log_file" 2>&1 &
  WORKLOAD_PID=$!
  wait "$WORKLOAD_PID"
  local wrc=$?
  WORKLOAD_PID=""
  return "$wrc"
}

case "$MODE" in
  build-score)
    REMOTE_BUNDLE="$REMOTE_KIT_ROOT/model-export.json"
    upload_verified_file score "$EXPORT_BUNDLE" "$REMOTE_BUNDLE" || { echo "ERROR: failed uploading export bundle" >&2; exit 4; }
    q_build=$(shell_quote "$REMOTE_BENCH_DIR/score-build/build_odd_score_bench.sh")
    q_bundle=$(shell_quote "$REMOTE_BUNDLE")
    q_root=$(shell_quote "$REMOTE_SCORE_ROOT")
    run_workload_interruptible 1800 score \
      "bash $q_build --export-bundle $q_bundle --out-root $q_root" \
      "$SESSION_DIR/logs/mode_build_score.log" || { echo "ERROR: build-score failed" >&2; exit 4; }
    ;;

  stage-guests)
    REMOTE_TOPO="$REMOTE_KIT_ROOT/odd_bench_topology.json"
    upload_verified_file guest "$TOPOLOGY_JSON" "$REMOTE_TOPO" || { echo "ERROR: failed uploading topology JSON" >&2; exit 4; }
    q_stage=$(shell_quote "$REMOTE_BENCH_DIR/runner/remote/odd_guest_stage_and_build.sh")
    q_topo=$(shell_quote "$REMOTE_TOPO")
    q_out=$(shell_quote "$REMOTE_OUT_ROOT/$SESSION_ID")
    AOSP_ARG=""
    if [ -n "$REMOTE_AOSP_ROOT" ]; then
      AOSP_ARG="--aosp-root $(shell_quote "$REMOTE_AOSP_ROOT")"
    fi
    run_workload_interruptible "${ODD_STAGE_TIMEOUT_S:-4800}" guest \
      "bash $q_stage $AOSP_ARG --topology-json $q_topo --out-dir $q_out" \
      "$SESSION_DIR/logs/mode_stage_guests.log" || { echo "ERROR: stage-guests failed" >&2; exit 4; }
    ;;

  live-campaign)
    # 1. Bring up CARLA 1.0 on sim host and verify Town06_Opt is available before starting campaign.
    q_sim_setup=$(shell_quote "$REMOTE_BENCH_DIR/runner/remote/odd_sim_setup.sh")
    q_sim_out=$(shell_quote "$REMOTE_OUT_ROOT/$SESSION_ID/sim")
    q_port=$(shell_quote "$SIM_CARLA_PORT")
    run_workload_interruptible 480 sim \
      "bash $q_sim_setup --out-dir $q_sim_out --carla-port $q_port" \
      "$SESSION_DIR/logs/sim_setup.log" || { echo "ERROR: sim CARLA setup failed" >&2; exit 4; }

    # 2. Ensure score host has a CARLA 1.0 Python binary (bootstrapping from sim's pinned cp310 wheel if needed).
    if [ "$DRY" != 1 ] && [ "$SCORE_CARLA_PY" = "auto" ]; then
      VENV_PY="$REMOTE_SCORE_ROOT/carla-venv/bin/python"
      if ssh_role 30 score "$(shell_quote "$VENV_PY") -c 'import carla'" >> "$SESSION_DIR/logs/carla_py_setup.log" 2>&1; then
        SCORE_CARLA_PY="$VENV_PY"
      else
        SIM_BASE="${SIM_ROOT:-/opt/sim20g4}"
        q_sim_base=$(shell_quote "$SIM_BASE")
        WHL_REMOTE=$(ssh_role 30 sim "CR=\$(cat $q_sim_base/carla_root 2>/dev/null || echo $q_sim_base/pkg/Carla-1.0-Linux-Shipping); ls \"\$CR\"/PythonAPI/carla/dist/carla-*.whl 2>/dev/null | head -n 1" 2>>"$SESSION_DIR/logs/carla_py_setup.log" | tr -d '[:space:]')
        [ -n "$WHL_REMOTE" ] || { echo "ERROR: could not find CARLA 1.0 wheel on sim host" >&2; exit 4; }
        WHL_LOCAL="$SESSION_DIR/$(basename "$WHL_REMOTE")"
        scp_from_role 120 sim "$WHL_REMOTE" "$WHL_LOCAL" >> "$SESSION_DIR/logs/carla_py_setup.log" 2>&1 || { echo "ERROR: failed fetching CARLA wheel from sim" >&2; exit 4; }
        WHL_SCORE="/tmp/$(basename "$WHL_REMOTE")"
        scp_to_role 120 score "$WHL_LOCAL" "$WHL_SCORE" >> "$SESSION_DIR/logs/carla_py_setup.log" 2>&1 || { echo "ERROR: failed uploading CARLA wheel to score" >&2; exit 4; }
        rm -f "$WHL_LOCAL"
        q_venv=$(shell_quote "$REMOTE_SCORE_ROOT/carla-venv")
        q_whl=$(shell_quote "$WHL_SCORE")
        ssh_role 180 score "python3 -m venv $q_venv && $q_venv/bin/pip install --quiet --upgrade pip && $q_venv/bin/pip install --quiet $q_whl && rm -f $q_whl && $q_venv/bin/python -c 'import carla; print(carla.__file__)'" \
          >> "$SESSION_DIR/logs/carla_py_setup.log" 2>&1 || { echo "ERROR: failed installing CARLA wheel on score host" >&2; exit 4; }
        SCORE_CARLA_PY="$VENV_PY"
      fi
    fi

    # 3. If guest host is in scope, execute explicit guest bring-up, attach vx98 VXLAN bridge, and flush neighbor caches.
    USE_SOMEIP_FLAG="0"
    if role_in_scope guest; then
      run_workload_interruptible "${ODD_GUEST_BRINGUP_TIMEOUT_S:-900}" guest \
        "$GUEST_BRINGUP_CMD" \
        "$SESSION_DIR/logs/guest_bringup.log" || { echo "ERROR: guest bring-up failed" >&2; exit 4; }

      LIVE_SCORE_IP=$(describe_vm_internal_ip score)
      LIVE_GUEST_IP=$(describe_vm_internal_ip guest)
      [ -n "$LIVE_SCORE_IP" ] && [ -n "$LIVE_GUEST_IP" ] || { echo "ERROR: missing internal IPs for VXLAN bridge" >&2; exit 4; }
      q_vxlan=$(shell_quote "$REMOTE_BENCH_DIR/runner/remote/odd_vxlan_bridge.sh")
      q_sip=$(shell_quote "$LIVE_SCORE_IP")
      q_gip=$(shell_quote "$LIVE_GUEST_IP")
      ssh_role 45 guest "sudo bash $q_vxlan guest-host add $q_sip" \
        >> "$SESSION_DIR/logs/vxlan_guest.log" 2>&1 || { echo "ERROR: guest-host vx98 VXLAN setup failed" >&2; exit 4; }
      VXLAN_ROLES_UP+=("guest")
      ssh_role 45 score "sudo bash $q_vxlan host-half add $q_gip" \
        >> "$SESSION_DIR/logs/vxlan_score.log" 2>&1 || { echo "ERROR: score host-half vx98 VXLAN setup failed" >&2; exit 4; }
      VXLAN_ROLES_UP+=("score")
      if [ "$DRY" != 1 ]; then
        q_gb=$(shell_quote "$REMOTE_BENCH_DIR/runner/remote/odd_guest_bringup.sh")
        q_gout=$(shell_quote "$REMOTE_OUT_ROOT/$SESSION_ID")
        ssh_role 60 guest "bash $q_gb neigh-flush --out-dir $q_gout" \
          >> "$SESSION_DIR/logs/vxlan_guest.log" 2>&1 || true
      fi
      USE_SOMEIP_FLAG="1"
    fi

    # 4. Execute live 21-run S-CORE + CARLA campaign on score host.
    [ -n "$LIVE_CARLA_IP" ] || { echo "ERROR: missing internal IP for sim host" >&2; exit 4; }
    q_camp=$(shell_quote "$REMOTE_BENCH_DIR/runner/remote/odd_score_run_campaign.sh")
    q_bdir=$(shell_quote "$REMOTE_SCORE_ROOT/bundle")
    q_out=$(shell_quote "$REMOTE_OUT_ROOT/$SESSION_ID")
    q_ip=$(shell_quote "$LIVE_CARLA_IP")
    q_py=$(shell_quote "$SCORE_CARLA_PY")
    q_sha=$(shell_quote "$BUILD_COMMIT")
    run_workload_interruptible 2400 score \
      "bash $q_camp --bundle-dir $q_bdir --out-dir $q_out --carla-host $q_ip --carla-port $q_port --carla-python $q_py --build-commit $q_sha --use-someip-daemons $USE_SOMEIP_FLAG" \
      "$SESSION_DIR/logs/mode_live_campaign.log" || { echo "ERROR: live-campaign failed" >&2; exit 4; }

    # 5. Capture post-campaign sdv_core_cf SOME/IP 0x4df4 logcat receipts before stopping guests.
    if role_in_scope guest && [ "$DRY" != 1 ]; then
      q_gb=$(shell_quote "$REMOTE_BENCH_DIR/runner/remote/odd_guest_bringup.sh")
      q_gout=$(shell_quote "$REMOTE_OUT_ROOT/$SESSION_ID")
      ssh_role 60 guest "bash $q_gb capture --out-dir $q_gout" \
        >> "$SESSION_DIR/logs/guest_capture.log" 2>&1 || true
    fi
    ;;
esac

echo "ODD_LIVE_SESSION_WORKLOAD_OK session_id=$SESSION_ID mode=$MODE"
exit 0
