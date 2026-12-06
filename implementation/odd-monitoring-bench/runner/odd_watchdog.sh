#!/usr/bin/env bash
# Out-of-band lead-host watchdog for INC-ODD-001 live cloud sessions.
#
# Monitors cumulative EUR cost across all RUNNING session VMs and checks the session
# heartbeat file. Enforces strict lastStartTimestamp ownership matching so this watchdog
# NEVER stops a VM restarted by another session. On protected guest VMs, runs the guest
# stop hook and refuses to power off unless crosvm == 0 is explicitly verified.
#
# Usage:
#   odd_watchdog.sh --state-file <json> [--poll-s 30] [--once]
#                   [--gcloud <bin>] [--guest-stop-hook <cmd>] [--parent-pid <pid>] [--dry-run]
set -uo pipefail
export LC_ALL=C

STATE_FILE=""
POLL_S=30
ONCE=0
DRY=0
GCLOUD_BIN="${ODD_GCLOUD:-gcloud}"
GUEST_STOP_HOOK=""
PARENT_PID=""

while [ $# -gt 0 ]; do
  case "$1" in
    --state-file) STATE_FILE=${2:?--state-file requires a path}; shift 2 ;;
    --poll-s) POLL_S=${2:?--poll-s requires seconds}; shift 2 ;;
    --once) ONCE=1; shift ;;
    --dry-run) DRY=1; shift ;;
    --gcloud) GCLOUD_BIN=${2:?--gcloud requires a binary}; shift 2 ;;
    --guest-stop-hook) GUEST_STOP_HOOK=${2:?--guest-stop-hook requires a command}; shift 2 ;;
    --parent-pid) PARENT_PID=${2:?--parent-pid requires a pid}; shift 2 ;;
    -h|--help) sed -n '2,15p' "$0"; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
done

[ -n "$STATE_FILE" ] && [ -f "$STATE_FILE" ] || { echo "ERROR: missing --state-file: $STATE_FILE" >&2; exit 2; }
[[ "$POLL_S" =~ ^[0-9]+$ ]] && [ "$POLL_S" -ge 1 ] || { echo "ERROR: invalid --poll-s '$POLL_S'" >&2; exit 2; }
if [ -n "$PARENT_PID" ]; then
  [[ "$PARENT_PID" =~ ^[0-9]+$ ]] && [ "$PARENT_PID" -gt 1 ] || { echo "ERROR: invalid --parent-pid '$PARENT_PID'" >&2; exit 2; }
fi

STATE_DIR=$(cd -- "$(dirname -- "$STATE_FILE")" && pwd)

check_cycle() {
  python3 - "$STATE_FILE" "$GCLOUD_BIN" "$GUEST_STOP_HOOK" "$DRY" "$STATE_DIR" "$PARENT_PID" "$ONCE" <<'PY'
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

state_path = Path(sys.argv[1])
gcloud_bin = sys.argv[2]
guest_stop_hook = sys.argv[3]
dry = sys.argv[4] == "1"
state_dir = Path(sys.argv[5])
parent_pid = int(sys.argv[6]) if sys.argv[6] else 0
once_mode = sys.argv[7] == "1"
parent_grace_s = int(os.environ.get("ODD_WATCHDOG_PARENT_GRACE_S", "0" if once_mode else "30"))

state = json.loads(state_path.read_text(encoding="utf-8"))
ended_file = Path(state["ended_file"])
if ended_file.exists():
    print("WATCHDOG_IDLE ended_marker_present=true")
    raise SystemExit(0)

cfg = str(state["gcloud_configuration"])
cap_eur = float(state["cap_eur"])
hb_file = Path(state["heartbeat_file"])
hb_grace_s = float(state.get("heartbeat_grace_s", 180))
hosts = list(state.get("hosts", []))

now_utc = datetime.now(timezone.utc)


def run_cmd(cmd: list[str], timeout_s: int) -> subprocess.CompletedProcess[str]:
    timeout_bin = shutil.which("timeout")
    if timeout_bin:
        full_cmd = [timeout_bin, "--foreground", "--kill-after=10", str(timeout_s), *cmd]
        return subprocess.run(full_cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False)
    if dry:
        return subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout_s, check=False)
    raise RuntimeError("timeout binary is required for live watchdog execution")


def parse_rfc3339_utc(raw: str) -> datetime | None:
    s = raw.strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


total_eur = 0.0
running_owned = []
any_running = False

for h in hosts:
    vm = str(h["vm"])
    proj = str(h["project"])
    zone = str(h["zone"])
    eur_h = float(h["eur_h"])
    expected_start = str(h.get("expected_last_start", "")).strip()
    cmd = [
        gcloud_bin,
        "compute",
        "instances",
        "describe",
        vm,
        f"--configuration={cfg}",
        f"--project={proj}",
        f"--zone={zone}",
        "--format=value(status,lastStartTimestamp)",
    ]
    res = run_cmd(cmd, 30)
    parts = res.stdout.strip().split()
    status = parts[0] if len(parts) >= 1 else "UNKNOWN"
    last_start = parts[1] if len(parts) >= 2 else ""

    if status == "RUNNING":
        any_running = True
        if expected_start and last_start == expected_start:
            start_dt = parse_rfc3339_utc(last_start) or parse_rfc3339_utc(str(h.get("started_at_utc", "")))
            elapsed_h = max(0.0, (now_utc - start_dt).total_seconds() / 3600.0) if start_dt else 0.0
            cost = elapsed_h * eur_h
            total_eur += cost
            running_owned.append({**h, "live_status": status, "live_last_start": last_start, "cost_eur": round(cost, 6)})
        else:
            print(
                f"WATCHDOG_SKIP_OWNERSHIP_MISMATCH role={h.get('role')} vm={vm} "
                f"expected_last_start={expected_start} live_last_start={last_start}"
            )

hb_stale = False
hb_age_s = None
if hb_file.exists():
    hb_age_s = max(0.0, time.time() - hb_file.stat().st_mtime)
    if hb_age_s > hb_grace_s:
        hb_stale = True
else:
    hb_stale = True

reason = None
exit_code = 0
if total_eur >= cap_eur:
    reason = "cost_cap_exceeded"
    exit_code = 10
elif hb_stale and not ended_file.exists():
    reason = "heartbeat_stale"
    exit_code = 12

if reason is None:
    if not any_running and len(hosts) > 0:
        print(f"WATCHDOG_ALL_STOPPED total_eur={total_eur:.4f}")
        raise SystemExit(0)
    print(f"WATCHDOG_OK total_eur={total_eur:.4f} cap_eur={cap_eur:.4f} hb_age_s={hb_age_s}")
    raise SystemExit(20)

def write_triggered_atomic(payload: dict) -> None:
    target = state_dir / "watchdog_triggered.json"
    tmp = state_dir / "watchdog_triggered.json.tmp"
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(target)


# Atomically record watchdog_triggered.json BEFORE signaling parent_pid so parent cleanup()
# always sees the exact cost_cap_exceeded / heartbeat_stale reason (no race with exit code 10).
record = {
    "reason": reason,
    "triggered_at_utc": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "total_eur": round(total_eur, 6),
    "cap_eur": cap_eur,
    "heartbeat_age_s": hb_age_s,
    "parent_signaled": False,
    "parent_cleanup_completed": False,
    "actions": [],
}
write_triggered_atomic(record)

# Notify parent session so any in-flight SSH workload aborts cleanly.
parent_signaled = False
if parent_pid > 1:
    try:
        os.kill(parent_pid, signal.SIGTERM)
        parent_signaled = True
    except OSError:
        parent_signaled = False
record["parent_signaled"] = parent_signaled
write_triggered_atomic(record)

# On cost_cap_exceeded with a live parent, give parent cleanup() a bounded grace window to fetch
# artifacts and stop VMs cleanly without colliding guest-stop/SCP calls; if parent hangs, watchdog stops VMs.
if parent_signaled and reason == "cost_cap_exceeded" and parent_grace_s > 0:
    deadline = time.monotonic() + parent_grace_s
    while time.monotonic() < deadline:
        if ended_file.exists():
            record["parent_cleanup_completed"] = True
            write_triggered_atomic(record)
            print(f"WATCHDOG_TRIGGERED reason={reason} total_eur={total_eur:.4f} parent_cleanup_completed=true")
            raise SystemExit(exit_code)
        time.sleep(1.0)

# Triggered: stop ONLY owned RUNNING VMs (never mismatched lastStartTimestamp, never unsafe guest stop).
actions = []
for h in running_owned:
    vm = str(h["vm"])
    proj = str(h["project"])
    zone = str(h["zone"])
    role = str(h.get("role", ""))
    protected_guest = bool(h.get("protected_guest", False))

    verify_res = run_cmd(
        [
            gcloud_bin,
            "compute",
            "instances",
            "describe",
            vm,
            f"--configuration={cfg}",
            f"--project={proj}",
            f"--zone={zone}",
            "--format=value(status,lastStartTimestamp)",
        ],
        30,
    )
    vparts = verify_res.stdout.strip().split()
    vstatus = vparts[0] if len(vparts) >= 1 else "UNKNOWN"
    vstart = vparts[1] if len(vparts) >= 2 else ""
    if vstatus != "RUNNING" or vstart != str(h.get("expected_last_start", "")):
        actions.append({"role": role, "vm": vm, "action": "skipped_ownership_changed", "live_last_start": vstart})
        continue

    if protected_guest:
        crosvm_zero = False
        if guest_stop_hook:
            hook_res = run_cmd(["bash", "-c", guest_stop_hook], 120)
            crosvm_zero = hook_res.returncode == 0 and "crosvm_processes_after_stop: 0" in hook_res.stdout
        if not crosvm_zero:
            print(f"ESCALATE: watchdog refusing to stop protected guest VM {vm} without verified crosvm=0")
            actions.append({"role": role, "vm": vm, "action": "escalated_refused_unsafe_guest_stop"})
            continue

    stop_res = run_cmd(
        [
            gcloud_bin,
            "compute",
            "instances",
            "stop",
            vm,
            f"--configuration={cfg}",
            f"--project={proj}",
            f"--zone={zone}",
            "--quiet",
        ],
        90,
    )
    actions.append({"role": role, "vm": vm, "action": "stopped", "stop_rc": stop_res.returncode})

record["actions"] = actions
write_triggered_atomic(record)
print(f"WATCHDOG_TRIGGERED reason={reason} total_eur={total_eur:.4f} actions={len(actions)} parent_signaled={parent_signaled}")
raise SystemExit(exit_code)
PY
}

while true; do
  check_cycle
  rc=$?
  if [ "$rc" = 0 ]; then
    exit 0
  elif [ "$rc" = 10 ] || [ "$rc" = 12 ]; then
    exit "$rc"
  elif [ "$rc" = 20 ]; then
    if [ "$ONCE" = 1 ]; then
      exit 0
    fi
    sleep "$POLL_S"
  else
    exit "$rc"
  fi
done
