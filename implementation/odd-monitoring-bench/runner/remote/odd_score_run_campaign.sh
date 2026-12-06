#!/usr/bin/env bash
# Remote Eclipse S-CORE host live 21-run INC-ODD-001 campaign executor.
#
# Launches System 1 (odd_ruleset_and_identity_service -> someipd -> gatewayd -> odd_compliance_monitor),
# GAP-ODD-001 (odd_candidate_gate_consumer), and System 2 (odd_bus_observer + odd_world_publisher +
# carla_town06_driver.py talking to CARLA 1.0 on CARLA_HOST:2000) across all 21 scheduled runs,
# writing campaign_manifest.json and packing odd_campaign_out.tar.gz + pack.txt even on abort/SIGTERM.
#
# Usage:
#   odd_score_run_campaign.sh --bundle-dir <dir> --out-dir <dir> --carla-host <ip>
#                             [--carla-port 2000] [--carla-python python3] [--run-key <single>]
#                             [--build-commit <sha>] [--use-someip-daemons 1|0] [--dry-run]
set -uo pipefail
export PYTHONDONTWRITEBYTECODE=1

HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
BENCH=$(cd -- "$HERE/../.." && pwd)

BUNDLE_DIR=""
OUT_DIR=""
CARLA_HOST="bench-sim-host"
CARLA_PORT="2000"
CARLA_PY="python3"
SINGLE_RUN_KEY=""
BUILD_COMMIT="unknown"
USE_SOMEIP_DAEMONS=1
RUN_TIMEOUT_S="${RUN_TIMEOUT_S:-120}"
READY_TIMEOUT_S="${READY_TIMEOUT_S:-30}"
PUB_START_DELAY_S="${PUB_START_DELAY_S:-1.0}"
DRY_RUN=0

while [ $# -gt 0 ]; do
  case "$1" in
    --bundle-dir) BUNDLE_DIR=${2:?--bundle-dir requires a dir}; shift 2 ;;
    --out-dir) OUT_DIR=${2:?--out-dir requires a dir}; shift 2 ;;
    --carla-host) CARLA_HOST=${2:?--carla-host requires an ip}; shift 2 ;;
    --carla-port) CARLA_PORT=${2:?--carla-port requires a port}; shift 2 ;;
    --carla-python) CARLA_PY=${2:?--carla-python requires a binary}; shift 2 ;;
    --run-key) SINGLE_RUN_KEY=${2:?--run-key requires a key}; shift 2 ;;
    --build-commit) BUILD_COMMIT=${2:?--build-commit requires a sha}; shift 2 ;;
    --use-someip-daemons) USE_SOMEIP_DAEMONS=${2:?0 or 1}; shift 2 ;;
    --dry-run) DRY_RUN=1; shift ;;
    -h|--help) sed -n '2,15p' "$0"; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
done

[ -n "$BUNDLE_DIR" ] && [ -d "$BUNDLE_DIR" ] || { echo "ERROR: missing --bundle-dir: $BUNDLE_DIR" >&2; exit 2; }
[ -n "$OUT_DIR" ] || { echo "ERROR: --out-dir is required" >&2; exit 2; }
[ ! -e "$OUT_DIR/campaign_manifest.json" ] || { echo "ERROR: refusing to overwrite existing $OUT_DIR" >&2; exit 2; }

mkdir -p "$OUT_DIR/runs" "$OUT_DIR/logs"

PIDS=()

stop_run_daemons() {
  local p i alive
  for p in ${PIDS[@]+"${PIDS[@]}"}; do
    [ -n "$p" ] && kill -TERM "$p" 2>/dev/null || true
  done
  # Allow up to 5 s graceful shutdown so someipd/LoLa skeletons release /dev/shm locks cleanly.
  for i in $(seq 1 50); do
    alive=0
    for p in ${PIDS[@]+"${PIDS[@]}"}; do
      if [ -n "$p" ] && kill -0 "$p" 2>/dev/null; then
        alive=1
        break
      fi
    done
    [ "$alive" = 0 ] && break
    sleep 0.1
  done
  for p in ${PIDS[@]+"${PIDS[@]}"}; do
    [ -n "$p" ] && kill -KILL "$p" 2>/dev/null || true
    [ -n "$p" ] && wait "$p" 2>/dev/null || true
  done
  PIDS=()
}

pack_campaign() {
  (
    cd "$OUT_DIR" || exit 1
    COPYFILE_DISABLE=1 tar -czf odd_campaign_out.tar.gz runs logs campaign_manifest.json 2>/dev/null \
      || COPYFILE_DISABLE=1 tar -czf odd_campaign_out.tar.gz runs logs 2>/dev/null || exit 1
    local sz sha
    sz=$(wc -c < odd_campaign_out.tar.gz | tr -d ' ')
    sha=$(sha256sum odd_campaign_out.tar.gz 2>/dev/null | awk '{print $1}' || shasum -a 256 odd_campaign_out.tar.gz | awk '{print $1}')
    printf '%s %s odd_campaign_out.tar.gz\n' "$sz" "$sha" > pack.txt
  ) || echo "WARNING: failed packing odd_campaign_out.tar.gz" >&2
}

cleanup() {
  local rc=$?
  trap '' EXIT INT TERM HUP
  stop_run_daemons
  if [ ! -f "$OUT_DIR/pack.txt" ]; then
    pack_campaign
  fi
  exit "$rc"
}
trap cleanup EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
trap 'exit 129' HUP

wait_for_file() {
  local f=$1 limit_s=$2 end
  end=$(( $(date +%s) + limit_s ))
  while [ "$(date +%s)" -le "$end" ]; do
    [ -f "$f" ] && return 0
    sleep 0.2
  done
  return 1
}

assert_pid_alive() {
  local pid=$1 label=$2
  if ! kill -0 "$pid" 2>/dev/null; then
    echo "ERROR: required daemon '$label' (pid=$pid) exited prematurely" >&2
    return 1
  fi
  return 0
}

OPENODD_JSON="$BUNDLE_DIR/config/highway_corridor.openodd.json"
TOPO_JSON="$BUNDLE_DIR/config/odd_bench_topology.json"
[ -f "$OPENODD_JSON" ] || { echo "ERROR: missing $OPENODD_JSON" >&2; exit 1; }
[ -f "$TOPO_JSON" ] || { echo "ERROR: missing $TOPO_JSON" >&2; exit 1; }

if [ -n "$SINGLE_RUN_KEY" ]; then
  RUN_KEYS=("$SINGLE_RUN_KEY")
else
  RUN_KEYS=()
  while IFS= read -r k; do
    [ -n "$k" ] && RUN_KEYS+=("$k")
  done < <(python3 -c 'import json, sys; d=json.load(open(sys.argv[1])); print("\n".join(d["campaignSchedule"]["judgedRunKeys"]))' "$TOPO_JSON")
fi

echo "Campaign runs scheduled: ${#RUN_KEYS[@]} (dry_run=$DRY_RUN)"

if [ "$DRY_RUN" = 1 ]; then
  echo "DRY_RUN: validated bundle layout and ${#RUN_KEYS[@]} scheduled run keys."
  printf '{"schema":"de4sdv.odd_campaign_manifest.v1","evidence_tier":"dry_run_not_phase10_evidence","runs":[]}\n' > "$OUT_DIR/campaign_manifest.json"
  pack_campaign
  echo "ODD_SCORE_CAMPAIGN_DRY_RUN_OK runs=${#RUN_KEYS[@]}"
  exit 0
fi

case "$CARLA_HOST" in
  bench-*|"") echo "ERROR: refusing placeholder/empty --carla-host '$CARLA_HOST' in live mode" >&2; exit 2 ;;
esac

verify_sha256sums() {
  if command -v sha256sum >/dev/null 2>&1; then
    (cd "$BUNDLE_DIR" && sha256sum -c --strict SHA256SUMS)
  else
    (cd "$BUNDLE_DIR" && shasum -a 256 -c SHA256SUMS)
  fi
}

# Verify bundle integrity before launching any live run.
verify_sha256sums || { echo "ERROR: bundle SHA256SUMS mismatch" >&2; exit 1; }

BIN="$BUNDLE_DIR/bin"
CFG="$BUNDLE_DIR/config"

for key in "${RUN_KEYS[@]}"; do
  RDIR="$OUT_DIR/runs/$key"
  mkdir -p "$RDIR"
  echo "=== [RUN] $key $(date -u +%FT%TZ) ==="

  # 1. Start ODDRulesetAndIdentityService FIRST; await ready marker proving odd_run_identity.json exists before COD.
  "$BIN/odd_ruleset_and_identity_service" \
    --openodd-json "$OPENODD_JSON" \
    --identity-out "$RDIR/odd_run_identity.json" \
    --mw-com-config "$CFG/mw_com_config_odd_ruleset_identity.json" \
    --run-identity "live-$key" \
    --scenario-id "$(echo "$key" | sed -E 's/^sc_odd_([0-9]+).*/SC-ODD-\1/')" \
    --build-commit "$BUILD_COMMIT" \
    --log-7420 "$RDIR/mw_com_7420_ruleset.jsonl" \
    --ready-file "$RDIR/.ready_7420" \
    > "$OUT_DIR/logs/${key}_ruleset.log" 2>&1 &
  RS_PID=$!
  PIDS+=("$RS_PID")
  wait_for_file "$RDIR/.ready_7420" "$READY_TIMEOUT_S" || { echo "ERROR: ruleset service not ready on $key" >&2; exit 1; }
  assert_pid_alive "$RS_PID" "odd_ruleset_and_identity_service" || exit 1

  # 2. Start someipd then gatewayd with exact inc_someip_gateway flags and LD_LIBRARY_PATH.
  SOMEIPD_PID=""
  GATEWAYD_PID=""
  if [ "$USE_SOMEIP_DAEMONS" = 1 ]; then
    # vsomeip_someipd_odd.json binds 192.168.98.1 (vx98 VXLAN host-half); fail closed if absent.
    if ! ip -4 addr show 2>/dev/null | grep -q '192\.168\.98\.1/'; then
      echo "ERROR: 192.168.98.1/24 (vx98 VXLAN bridge) not configured on this host; cannot bind someipd" >&2
      exit 1
    fi
    LD_LIBRARY_PATH="$BUNDLE_DIR/lib:${LD_LIBRARY_PATH:-}" \
    VSOMEIP_CONFIGURATION="$CFG/vsomeip_someipd_odd.json" \
      "$BIN/someipd" -s "$CFG/mw_com_config_odd_someipd.json" \
      > "$OUT_DIR/logs/${key}_someipd.log" 2>&1 &
    SOMEIPD_PID=$!
    PIDS+=("$SOMEIPD_PID")
    sleep 1
    assert_pid_alive "$SOMEIPD_PID" "someipd" || exit 1

    LD_LIBRARY_PATH="$BUNDLE_DIR/lib:${LD_LIBRARY_PATH:-}" \
      "$BIN/gatewayd" \
        -c "$CFG/someip_gateway_config_odd.bin" \
        -s "$CFG/mw_com_config_odd_gatewayd.json" \
      > "$OUT_DIR/logs/${key}_gatewayd.log" 2>&1 &
    GATEWAYD_PID=$!
    PIDS+=("$GATEWAYD_PID")
    sleep 1
    assert_pid_alive "$GATEWAYD_PID" "gatewayd" || exit 1
  fi

  # 3. Start ODDComplianceMonitorSCOREApplication with explicit end-marker file (prevents post-run synthetic silence).
  "$BIN/odd_compliance_monitor" \
    --mw-com-config "$CFG/mw_com_config_odd_monitor.json" \
    --out-dir "$RDIR" \
    --ready-file "$RDIR/.ready_monitor" \
    --end-marker-file "$RDIR/.stream_done" \
    > "$OUT_DIR/logs/${key}_monitor.log" 2>&1 &
  MON_PID=$!
  PIDS+=("$MON_PID")
  wait_for_file "$RDIR/.ready_monitor" "$READY_TIMEOUT_S" || { echo "ERROR: monitor not ready on $key" >&2; exit 1; }
  assert_pid_alive "$MON_PID" "odd_compliance_monitor" || exit 1

  # 4. Start GAP-ODD-001 candidate gate consumer and passive bus observer; verify both stay alive.
  "$BIN/odd_candidate_gate_consumer" \
    --mw-com-config "$CFG/mw_com_config_odd_candidate_gate.json" \
    --log-out "$RDIR/candidate_gate_consumer.jsonl" \
    > "$OUT_DIR/logs/${key}_candidate_gate.log" 2>&1 &
  GATE_PID=$!
  PIDS+=("$GATE_PID")

  "$BIN/odd_bus_observer" \
    --mw-com-config "$CFG/mw_com_config_odd_bus_observer.json" \
    --out-dir "$RDIR" \
    > "$OUT_DIR/logs/${key}_bus_observer.log" 2>&1 &
  OBS_PID=$!
  PIDS+=("$OBS_PID")
  sleep 0.5
  assert_pid_alive "$GATE_PID" "odd_candidate_gate_consumer" || exit 1
  assert_pid_alive "$OBS_PID" "odd_bus_observer" || exit 1
  if [ "$USE_SOMEIP_DAEMONS" = 1 ]; then
    assert_pid_alive "$SOMEIPD_PID" "someipd" || exit 1
    assert_pid_alive "$GATEWAYD_PID" "gatewayd" || exit 1
  fi

  # 5. Drive live CARLA 1.0 Town06_Opt scenario and pipe COD events into odd_world_publisher.
  # --start-delay-s lets monitor subscriptions attach on 7421/7422/7425 before t=0.0 is published.
  env -u PYTHONPATH timeout --foreground --kill-after=10 "$RUN_TIMEOUT_S" \
    "$CARLA_PY" -B "$BENCH/world-side/carla_town06_driver.py" \
      --carla-host "$CARLA_HOST" \
      --carla-port "$CARLA_PORT" \
      --topology-json "$TOPO_JSON" \
      --openodd-json "$OPENODD_JSON" \
      --run-key "$key" \
      --out-dir "$OUT_DIR/runs" \
      --emit-stdout \
      2> "$OUT_DIR/logs/${key}_carla_driver.log" \
    | timeout --foreground --kill-after=10 "$RUN_TIMEOUT_S" \
        "$BIN/odd_world_publisher" \
          --mw-com-config "$CFG/mw_com_config_odd_world_publisher.json" \
          --stimulus-jsonl - \
          --out-dir "$RDIR" \
          --start-delay-s "$PUB_START_DELAY_S" \
          --pace-realtime \
      2> "$OUT_DIR/logs/${key}_world_publisher.log"
  pipe_rc=$?
  if [ "$pipe_rc" != 0 ]; then
    echo "ERROR: live world-driver/publisher pipeline failed on $key (rc=$pipe_rc)" >&2
    exit 1
  fi

  # Signal monitor to drain remaining queued samples and exit cleanly WITHOUT synthetic post-run silence.
  touch "$RDIR/.stream_done"
  wait "$MON_PID"
  mon_rc=$?
  if [ "$mon_rc" != 0 ]; then
    echo "ERROR: odd_compliance_monitor exited non-zero on $key (rc=$mon_rc)" >&2
    exit 1
  fi

  # Brief propagation window for 7423/7424 observers after monitor has already stopped emitting.
  sleep 0.3
  stop_run_daemons
done

# Assemble campaign_manifest.json from per-run observed run_meta.json files.
python3 - "$TOPO_JSON" "$OPENODD_JSON" "$OUT_DIR" <<'PY'
import hashlib, json, sys
from pathlib import Path

topo = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
openodd_bytes = Path(sys.argv[2]).read_bytes()
out_dir = Path(sys.argv[3])
runs = []
for key in topo["campaignSchedule"]["judgedRunKeys"]:
    mpath = out_dir / "runs" / key / "run_meta.json"
    if mpath.is_file():
        meta = json.loads(mpath.read_text(encoding="utf-8"))
        meta["run_dir"] = f"runs/{key}"
        runs.append(meta)
manifest = {
    "schema": "de4sdv.odd_campaign_manifest.v1",
    "evidence_tier": "live_town06_score_aaos_campaign",
    "configurationIdentity": topo["configurationId"],
    "receiptSha256": topo["receiptSha256"],
    "openoddSha256": hashlib.sha256(openodd_bytes).hexdigest(),
    "runs": runs,
}
(out_dir / "campaign_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY

pack_campaign
echo "ODD_SCORE_CAMPAIGN_OK runs=${#RUN_KEYS[@]}"
