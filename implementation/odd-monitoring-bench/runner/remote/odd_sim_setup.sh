#!/usr/bin/env bash
# Simulator host CARLA 1.0 startup and Town06_Opt readiness probe for INC-ODD-001.
# Starts CarlaUnreal.sh offscreen under systemd-run and fails closed unless the RPC port
# answers and Town06_Opt is present in get_available_maps().
#
# Usage:
#   odd_sim_setup.sh --out-dir <dir> [--carla-port 2000] [--required-map Town06_Opt]
set -uo pipefail

OUT_DIR=""
CARLA_PORT="${CARLA_PORT:-2000}"
REQUIRED_MAP="${REQUIRED_MAP:-Town06_Opt}"
SIM_ROOT="${SIM_ROOT:-/opt/sim20g4}"
SIM_PY="${SIM_PY:-$SIM_ROOT/venv/bin/python}"
SIM_UNIT="${SIM_UNIT:-odd-carla}"
MIN_FREE_GB="${MIN_FREE_GB:-8}"
SIM_WAIT_S="${SIM_WAIT_S:-120}"

while [ $# -gt 0 ]; do
  case "$1" in
    --out-dir) OUT_DIR=${2:?--out-dir requires a dir}; shift 2 ;;
    --carla-port) CARLA_PORT=${2:?--carla-port requires an integer}; shift 2 ;;
    --required-map) REQUIRED_MAP=${2:?--required-map requires a map name}; shift 2 ;;
    -h|--help) sed -n '2,9p' "$0"; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
done

[ -n "$OUT_DIR" ] || { echo "ERROR: --out-dir is required" >&2; exit 2; }
[[ "$CARLA_PORT" =~ ^[0-9]+$ ]] || { echo "ERROR: invalid --carla-port '$CARLA_PORT'" >&2; exit 2; }
mkdir -p "$OUT_DIR"

CR=$(cat "$SIM_ROOT/carla_root" 2>/dev/null || true)
[ -n "$CR" ] && [ -x "$CR/CarlaUnreal.sh" ] || { echo "ERROR: CarlaUnreal.sh missing under $SIM_ROOT (carla_root='$CR')" >&2; exit 1; }

FREE_GB=$(df -Pk / | awk 'NR==2 {print int($4 / 1048576)}')
echo "sim_free_disk_gb=${FREE_GB:-0} min_gb=${MIN_FREE_GB}"
[ "${FREE_GB:-0}" -ge "$MIN_FREE_GB" ] || { echo "ERROR: simulator disk space below floor" >&2; exit 1; }

sudo systemctl stop "$SIM_UNIT" >/dev/null 2>&1 || true
sudo systemctl reset-failed "$SIM_UNIT" >/dev/null 2>&1 || true
pkill -9 -f "[C]arlaUnreal" 2>/dev/null || true
sleep 1

sudo systemd-run --uid="$(id -u)" --gid="$(id -g)" --unit="$SIM_UNIT" \
  --setenv=HOME="$HOME" --working-directory="$CR" \
  /bin/bash -c "exec \"$CR/CarlaUnreal.sh\" -RenderOffScreen -nosound -carla-rpc-port=\"$CARLA_PORT\" > \"$OUT_DIR/carla_server.log\" 2>&1" || exit 1

for _ in $(seq 1 120); do
  ss -ltn 2>/dev/null | grep -q ":${CARLA_PORT} " && break
  sleep 2
done
ss -ltn 2>/dev/null | grep -q ":${CARLA_PORT} " || { echo "ERROR: CARLA port $CARLA_PORT did not open" >&2; exit 1; }

timeout --foreground --kill-after=10 "$((SIM_WAIT_S + 60))" "$SIM_PY" -u - "$CARLA_PORT" "$SIM_WAIT_S" "$REQUIRED_MAP" > "$OUT_DIR/server_probe.txt" 2>&1 <<'PY'
import sys, time
import carla

port = int(sys.argv[1])
wait_s = float(sys.argv[2])
req_map = sys.argv[3]
t0 = time.monotonic()
while True:
    try:
        c = carla.Client("127.0.0.1", port)
        c.set_timeout(10.0)
        w = c.get_world()
        break
    except RuntimeError:
        if time.monotonic() - t0 > wait_s:
            raise
        time.sleep(2.0)

have = sorted(str(m).rstrip("/").split("/")[-1] for m in c.get_available_maps())
print(f"answered_after_s={time.monotonic() - t0:.1f}")
print(f"server_version={c.get_server_version()}")
print(f"map={w.get_map().name}")
print("available_maps=" + " ".join(have))
if req_map not in have:
    print(f"ERROR: required map '{req_map}' missing from CARLA server", file=sys.stderr)
    raise SystemExit(3)
PY
rc=$?
cat "$OUT_DIR/server_probe.txt"
systemctl is-active --quiet "$SIM_UNIT" || { echo "ERROR: CARLA systemd unit $SIM_UNIT not active" >&2; exit 1; }
exit "$rc"
