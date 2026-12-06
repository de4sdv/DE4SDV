#!/usr/bin/env bash
# DE4SDV INC-ODD-001 (GAP-ODD-003): native x86_64 Eclipse S-CORE 0.6.0 build script for the
# five runtime ODD binaries and the ephemeral SOME/IP gateway binary configuration.
#
# Reuses the pinned S-CORE workspace (/opt/da-b2/ws, FEO 313b3d84) and SOME/IP gateway workspace
# (/opt/da-b2/src/gateway, inc_someip_gateway d9eac670) on the S-CORE host without modifying
# //visionpilot or //de4sdv_da_bench. Projects highway_corridor.openodd.json and all runtime JSON
# configs on demand via ADR 0011 scripts/export_odd_openodd_json.py (zero committed JSON/YAML).
#
# Usage:
#   build_odd_score_bench.sh --export-bundle <model-export.json> [--score-root /opt/da-b2]
#                            [--out-root /opt/odd-b2] [--jobs N] [--dry-run]
set -Eeuo pipefail

HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
BENCH=$(cd -- "$HERE/.." && pwd)
REPO=$(cd -- "$BENCH/../.." && pwd)

GATEWAY_PRE_SERIALIZED_DATA_SHA256="1ec7b4c961044559195e50a2c364b47792c444ea6e497fe6c2a9aac7d6a1b2f8"
BAZEL_FEO_VERSION="8.3.0"
BAZEL_GATEWAY_VERSION="8.6.0"

EXPORT_BUNDLE=""
SCORE_ROOT="${SCORE_ROOT:-/opt/da-b2}"
OUT_ROOT="${OUT_ROOT:-/opt/odd-b2}"
JOBS="${JOBS:-$(nproc 2>/dev/null || echo 4)}"
DRY_RUN=0

while [ $# -gt 0 ]; do
  case "$1" in
    --export-bundle) EXPORT_BUNDLE=${2:?--export-bundle requires a path}; shift 2 ;;
    --score-root) SCORE_ROOT=${2:?--score-root requires a directory}; shift 2 ;;
    --out-root) OUT_ROOT=${2:?--out-root requires a directory}; shift 2 ;;
    --jobs) JOBS=${2:?--jobs requires an integer}; shift 2 ;;
    --dry-run) DRY_RUN=1; shift ;;
    -h|--help) sed -n '2,16p' "$0"; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
done

[ -n "$EXPORT_BUNDLE" ] || { echo "ERROR: --export-bundle is required" >&2; exit 2; }
[ -f "$EXPORT_BUNDLE" ] || { echo "ERROR: export bundle not found: $EXPORT_BUNDLE" >&2; exit 2; }
[[ "$JOBS" =~ ^[0-9]+$ ]] && [ "$JOBS" -ge 1 ] || { echo "ERROR: invalid --jobs '$JOBS'" >&2; exit 2; }

SCORE_ROOT=${SCORE_ROOT%/}
OUT_ROOT=${OUT_ROOT%/}
WS="$SCORE_ROOT/ws"
GW="$SCORE_ROOT/src/gateway"
BAZEL_FEO="$SCORE_ROOT/tools/bazel-$BAZEL_FEO_VERSION"
BAZEL_GW="$SCORE_ROOT/tools/bazel-$BAZEL_GATEWAY_VERSION"

PROJ_DIR="$OUT_ROOT/projected"
BUNDLE_DIR="$OUT_ROOT/bundle"
LOGS_DIR="$OUT_ROOT/logs"
FACTS_DIR="$OUT_ROOT/facts"

mkdir -p "$PROJ_DIR" "$BUNDLE_DIR/bin" "$BUNDLE_DIR/config" "$LOGS_DIR" "$FACTS_DIR"

echo "=== [1/4] Projecting OpenODD 1.0.0 JSON and ephemeral S-CORE configs via ADR 0011 ==="
PY="${PYTHON_BIN:-python3}"
"$PY" "$REPO/scripts/export_odd_openodd_json.py" \
  --export-bundle "$EXPORT_BUNDLE" \
  --out-dir "$PROJ_DIR" \
  --emit-runtime-configs > "$FACTS_DIR/projection_summary.json"

OPENODD_JSON="$PROJ_DIR/highway_corridor.openodd.json"
RUNTIME_DIR="$PROJ_DIR/runtime"
[ -f "$OPENODD_JSON" ] || { echo "ERROR: missing projected $OPENODD_JSON" >&2; exit 1; }
[ -f "$RUNTIME_DIR/odd_bench_topology.json" ] || { echo "ERROR: missing projected odd_bench_topology.json" >&2; exit 1; }
[ -f "$RUNTIME_DIR/someip_gateway_config_odd.json" ] || { echo "ERROR: missing projected someip_gateway_config_odd.json" >&2; exit 1; }
[ -f "$RUNTIME_DIR/vsomeip_someipd_odd.json" ] || { echo "ERROR: missing projected vsomeip_someipd_odd.json" >&2; exit 1; }

if [ "$DRY_RUN" = 1 ]; then
  echo "DRY_RUN: verified ADR 0011 projection and overlay inputs (skipping Bazel build)."
  echo "DRY_RUN_OK openodd=$OPENODD_JSON runtime=$RUNTIME_DIR"
  exit 0
fi

[ "$(uname -m)" = "x86_64" ] || { echo "ERROR: S-CORE Bazel build requires x86_64 (found $(uname -m))" >&2; exit 1; }
[ -x "$BAZEL_FEO" ] || { echo "ERROR: missing $BAZEL_FEO under $SCORE_ROOT" >&2; exit 1; }
[ -x "$BAZEL_GW" ] || { echo "ERROR: missing $BAZEL_GW under $SCORE_ROOT" >&2; exit 1; }
[ -d "$WS" ] || { echo "ERROR: missing S-CORE FEO workspace $WS" >&2; exit 1; }
[ -d "$GW" ] || { echo "ERROR: missing SOME/IP gateway workspace $GW" >&2; exit 1; }

PRE_SER_HDR="$GW/score/serializer/pre_serialized_data.h"
[ -f "$PRE_SER_HDR" ] || { echo "ERROR: missing $PRE_SER_HDR" >&2; exit 1; }
echo "$GATEWAY_PRE_SERIALIZED_DATA_SHA256  $PRE_SER_HDR" | sha256sum -c --quiet - \
  || { echo "ERROR: pre_serialized_data.h SHA-256 mismatch" >&2; exit 1; }

echo "=== [2/4] Building someip_gateway_config_odd.bin (and verifying gatewayd/someipd) ==="
GW_OVERLAY="$GW/de4sdv_odd_monitor"
rm -rf "$GW_OVERLAY"
mkdir -p "$GW_OVERLAY"
cp "$RUNTIME_DIR/someip_gateway_config_odd.json" "$GW_OVERLAY/"
cp "$RUNTIME_DIR/mw_com_config_odd_gatewayd.json" "$GW_OVERLAY/"
cp "$RUNTIME_DIR/mw_com_config_odd_someipd.json" "$GW_OVERLAY/"
cp "$RUNTIME_DIR/vsomeip_someipd_odd.json" "$GW_OVERLAY/"
cp "$HERE/gateway_overlay.BUILD.bazel" "$GW_OVERLAY/BUILD.bazel"

(
  cd "$GW"
  "$BAZEL_GW" build -c opt --jobs="$JOBS" \
    //score/gatewayd //score/someipd //score/serializer:null_serializer \
    //de4sdv_odd_monitor:someip_gateway_config_odd
) > "$LOGS_DIR/gateway-bazel.log" 2>&1 || {
  grep -E "^ERROR|error:" "$LOGS_DIR/gateway-bazel.log" | head -n 30 >&2 || true
  echo "ERROR: gateway Bazel build failed (see $LOGS_DIR/gateway-bazel.log)" >&2
  exit 1
}
GW_BIN=$(cd "$GW" && "$BAZEL_GW" info -c opt bazel-bin)

echo "=== [3/4] Staging //de4sdv_odd_bench overlay and building five S-CORE ODD binaries ==="
ODD_OVERLAY="$WS/de4sdv_odd_bench"
rm -rf "$ODD_OVERLAY"
mkdir -p "$ODD_OVERLAY/gateway_include/score/serializer"
cp "$PRE_SER_HDR" "$ODD_OVERLAY/gateway_include/score/serializer/"
cp -a "$BENCH/contracts" "$ODD_OVERLAY/"
cp -a "$BENCH/monitor" "$ODD_OVERLAY/"
cp -a "$BENCH/candidate-gate" "$ODD_OVERLAY/"
mkdir -p "$ODD_OVERLAY/world-side"
cp -a "$BENCH/world-side/score_bridge" "$ODD_OVERLAY/world-side/"
cp "$HERE/score_workspace.BUILD.bazel" "$ODD_OVERLAY/BUILD.bazel"

TARGETS=(
  //de4sdv_odd_bench:odd_ruleset_and_identity_service
  //de4sdv_odd_bench:odd_compliance_monitor
  //de4sdv_odd_bench:odd_candidate_gate_consumer
  //de4sdv_odd_bench:odd_world_publisher
  //de4sdv_odd_bench:odd_bus_observer
)

(
  cd "$WS"
  "$BAZEL_FEO" build --config=x86_64-linux -c opt --jobs="$JOBS" --features=-treat_warnings_as_errors "${TARGETS[@]}"
) > "$LOGS_DIR/score-bazel.log" 2>&1 || {
  grep -E "^ERROR|error:|undefined reference" "$LOGS_DIR/score-bazel.log" | head -n 40 >&2 || true
  echo "ERROR: S-CORE ODD Bazel build failed (see $LOGS_DIR/score-bazel.log)" >&2
  exit 1
}

FIRST_OUT=$(cd "$WS" && "$BAZEL_FEO" cquery --config=x86_64-linux -c opt --output=files \
  //de4sdv_odd_bench:odd_compliance_monitor 2>/dev/null | tail -n 1)
[ "${FIRST_OUT%/de4sdv_odd_bench/odd_compliance_monitor}" != "$FIRST_OUT" ] \
  || { echo "ERROR: cquery did not resolve odd_compliance_monitor ($FIRST_OUT)" >&2; exit 1; }
EXEC_ROOT=$(cd "$WS" && "$BAZEL_FEO" info execution_root)
SCORE_BIN="$EXEC_ROOT/${FIRST_OUT%/de4sdv_odd_bench/odd_compliance_monitor}"

echo "=== [4/4] Packing $BUNDLE_DIR with SHA256SUMS ==="
for b in odd_ruleset_and_identity_service odd_compliance_monitor odd_candidate_gate_consumer \
         odd_world_publisher odd_bus_observer; do
  cp -Lf "$SCORE_BIN/de4sdv_odd_bench/$b" "$BUNDLE_DIR/bin/$b"
  chmod 0755 "$BUNDLE_DIR/bin/$b"
done
cp -Lf "$GW_BIN/score/gatewayd/gatewayd" "$BUNDLE_DIR/bin/gatewayd"
cp -Lf "$GW_BIN/score/someipd/someipd" "$BUNDLE_DIR/bin/someipd"
chmod 0755 "$BUNDLE_DIR/bin/gatewayd" "$BUNDLE_DIR/bin/someipd"

mkdir -p "$BUNDLE_DIR/lib"
SER_SO=$(find -L "$GW_BIN/score/serializer" -maxdepth 1 -name 'score_com_serializer.so' -print -quit)
[ -n "$SER_SO" ] || { echo "ERROR: score_com_serializer.so not found under $GW_BIN/score/serializer" >&2; exit 1; }
cp -Lf "$SER_SO" "$BUNDLE_DIR/lib/"
chmod 0755 "$BUNDLE_DIR/lib/score_com_serializer.so"

VSOMEIP_SO=$(find -L "$GW_BIN" -name 'libvsomeip3.so.3' -not -path '*.runfiles*' -print -quit)
[ -n "$VSOMEIP_SO" ] || { echo "ERROR: libvsomeip3.so.3 not found under $GW_BIN" >&2; exit 1; }
VSOMEIP_DIR=$(dirname "$VSOMEIP_SO")
cp -Lf "$VSOMEIP_DIR"/libvsomeip3*.so.3 "$BUNDLE_DIR/lib/"
chmod 0755 "$BUNDLE_DIR/lib"/libvsomeip3*.so.3
cp -Lf "$GW_BIN/de4sdv_odd_monitor/someip_gateway_config_odd.bin" "$BUNDLE_DIR/config/"
chmod 0644 "$BUNDLE_DIR/config/someip_gateway_config_odd.bin"
cp -f "$OPENODD_JSON" "$BUNDLE_DIR/config/highway_corridor.openodd.json"
cp -f "$RUNTIME_DIR"/*.json "$BUNDLE_DIR/config/"

(
  cd "$BUNDLE_DIR"
  find bin config lib -type f 2>/dev/null | LC_ALL=C sort | xargs sha256sum > SHA256SUMS
)
echo "ODD_SCORE_BUILD_OK bundle=$BUNDLE_DIR"
