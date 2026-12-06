#!/usr/bin/env bash
# Host-side power-off safety net for INC-ODD-001 live GCP hosts.
#
# Uses systemd-run --on-active=<secs>s --timer-property=AccuracySec=1s /bin/systemctl poweroff
# (never shutdown -h +N, which creates /run/nologin during the last 5 minutes and blocks teardown).
# On the AAOS SDV guest host, fires guest_stop first and powers off ONLY on a verified crosvm count of 0
# (pgrep rc <= 1 and numeric); on unknown or > 0, keeps the host running and logs escalation.
#
# Usage:
#   odd_safety_net.sh arm <seconds> [guest_stop_cmd]
#   odd_safety_net.sh fire <guest_stop_cmd>
#   odd_safety_net.sh disarm <run_tag>
set -uo pipefail

HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
ACTION=${1:?arm|fire|disarm}; shift
RUN_TAG=${ODD_SAFETY_TAG:-default}
LOG_FILE=${ODD_SAFETY_LOG:-/tmp/odd_safety_net_${RUN_TAG}.log}
SYSTEMCTL_BIN=${ODD_SYSTEMCTL_BIN:-/bin/systemctl}
UNIT="odd-safety-net-${RUN_TAG}"

# Count crosvm processes safely: only rc <= 1 with digits is a real count; pgrep errors yield "unknown".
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

case "$ACTION" in
  arm)
    SECS=${1:?seconds required}
    STOP_CMD=${2:-}
    [[ "$SECS" =~ ^[0-9]+$ ]] && [ "$SECS" -ge 30 ] || { echo "ERROR: invalid seconds '$SECS' (need integer >= 30)" >&2; exit 2; }
    sudo systemctl stop "${UNIT}.timer" "${UNIT}.service" >/dev/null 2>&1 || true
    sudo systemctl reset-failed "${UNIT}.timer" "${UNIT}.service" >/dev/null 2>&1 || true
    if [ -z "$STOP_CMD" ]; then
      sudo systemd-run --quiet --unit="$UNIT" --on-active="${SECS}s" \
        --timer-property=AccuracySec=1s /bin/systemctl poweroff >/dev/null 2>&1 || exit 1
    else
      sudo systemd-run --quiet --unit="$UNIT" --on-active="${SECS}s" \
        --timer-property=AccuracySec=1s \
        --uid="$(id -u)" --gid="$(id -g)" \
        --setenv=HOME="$HOME" --setenv=PATH="$PATH" \
        --setenv=ODD_SAFETY_TAG="$RUN_TAG" --setenv=ODD_SAFETY_LOG="$LOG_FILE" \
        /bin/bash "$HERE/odd_safety_net.sh" fire "$STOP_CMD" >/dev/null 2>&1 || exit 1
    fi
    TIMER=$(systemctl list-timers --all --no-legend "${UNIT}.timer" 2>/dev/null | grep -F "${UNIT}.timer" || true)
    [ -n "$TIMER" ] || { echo "ERROR: timer ${UNIT}.timer not listed after arm" >&2; exit 1; }
    echo "timer: $TIMER"
    echo "safety-net-armed:${SECS}s:${UNIT}"
    ;;
  fire)
    STOP_CMD=${1:?guest_stop_cmd required}
    exec >> "$LOG_FILE" 2>&1
    echo "$(date -u +%FT%TZ) safety net fired: running guest stop command"
    bash -c "$STOP_CMD"
    stop_rc=$?
    echo "$(date -u +%FT%TZ) guest stop rc=$stop_rc"
    N=$(crosvm_count)
    if [ "$N" = "unknown" ]; then
      echo "$(date -u +%FT%TZ) ESCALATE: crosvm count unknown (pgrep failed); NOT powering off guest host"
      exit 1
    fi
    if [ "$N" != "0" ]; then
      echo "$(date -u +%FT%TZ) ESCALATE: $N crosvm process(es) still running; NOT powering off guest host"
      exit 1
    fi
    echo "$(date -u +%FT%TZ) verified crosvm=0: powering off guest host cleanly"
    sudo "$SYSTEMCTL_BIN" poweroff
    ;;
  disarm)
    if [ -n "${1:-}" ]; then
      RUN_TAG=$1
      UNIT="odd-safety-net-${RUN_TAG}"
    fi
    sudo systemctl stop "${UNIT}.timer" "${UNIT}.service" >/dev/null 2>&1 || true
    sudo systemctl reset-failed "${UNIT}.timer" "${UNIT}.service" >/dev/null 2>&1 || true
    echo "safety-net-disarmed:${UNIT}"
    ;;
  *)
    echo "Usage: odd_safety_net.sh arm <seconds> [guest_stop_cmd] | fire <guest_stop_cmd> | disarm [run_tag]" >&2
    exit 2
    ;;
esac
