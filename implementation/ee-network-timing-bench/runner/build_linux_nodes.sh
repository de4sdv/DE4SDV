#!/usr/bin/env bash
# DE4SDV timed virtual E/E bench (INC-EE-002): reproducible x86_64 Linux build
# and preflight script.
#
# Checks out an exact commit SHA, verifies pure-SysML projection (zero committed
# YAML/JSON copies), validates projected vxedge manifests, extracts the
# SHA-256-verified INC-DRIVING-002 S1 binary command stream, builds all 5 C++20
# node daemons with `-c opt` in the pinned S-CORE Communication v0.6.0 Bazel
# overlay workspace, and runs `//de4sdv_ee_timed_bench:ee_timed_nodes_cpp_test`
# under the identical `-c opt` compilation mode.
set -euo pipefail

EXEC_COMMIT="${1:?usage: build_linux_nodes.sh <commit_sha> <session_dir> <score_ws> <bazel_bin> <s1_jsonl> <s1_sha256>}"
SESSION_DIR="${2:?missing session_dir}"
SCORE_WS="${3:?missing score_ws}"
BAZEL_BIN="${4:?missing bazel_bin}"
S1_JSONL="${5:?missing s1_jsonl}"
S1_SHA256="${6:?missing s1_sha256}"

REPO_DIR="${SESSION_DIR}/de4sdv"
LOG_DIR="${SESSION_DIR}/logs"
BIN_DIR="${SESSION_DIR}/bin"

sudo mkdir -p "${SESSION_DIR}"
sudo chown -R "$(id -u):$(id -g)" "${SESSION_DIR}"
mkdir -p "${LOG_DIR}" "${BIN_DIR}" "${SESSION_DIR}/runs"
date -u > "${LOG_DIR}/build_start_utc.txt"

echo "=== 1. Checkout exact execution head ${EXEC_COMMIT} ==="
if [ -d "${REPO_DIR}/.git" ]; then
  git -C "${REPO_DIR}" fetch origin
  git -C "${REPO_DIR}" checkout --detach "${EXEC_COMMIT}"
else
  git clone --no-checkout https://github.com/de4sdv/DE4SDV.git "${REPO_DIR}"
  git -C "${REPO_DIR}" fetch origin "${EXEC_COMMIT}"
  git -C "${REPO_DIR}" checkout --detach "${EXEC_COMMIT}"
fi

ACTUAL_SHA="$(git -C "${REPO_DIR}" rev-parse HEAD)"
ACTUAL_TREE="$(git -C "${REPO_DIR}" rev-parse HEAD^{tree})"
DIRTY="$(git -C "${REPO_DIR}" status --porcelain)"
echo "ACTUAL_SHA=${ACTUAL_SHA}"
echo "ACTUAL_TREE=${ACTUAL_TREE}"
test "${ACTUAL_SHA}" = "${EXEC_COMMIT}"
test -z "${DIRTY}"

echo "=== 2. Verify pure-SysML projection (zero committed YAML/JSON copies) ==="
python3 "${REPO_DIR}/scripts/generate_ee_timed_bench_artifacts.py" --verify

echo "=== 3. Materialize ephemeral runtime manifests & verify vxedge manifest validate exits 0 ==="
GEN_DIR="${SESSION_DIR}/generated"
python3 "${REPO_DIR}/scripts/generate_ee_timed_bench_artifacts.py" --out-dir "${GEN_DIR}"
vxedge --version
vxedge manifest validate --manifest "${GEN_DIR}/config/vxedge" \
  > "${LOG_DIR}/vxedge_manifest_validate.log" 2>&1
cat "${LOG_DIR}/vxedge_manifest_validate.log"

echo "=== 4. Extract SHA-256-verified INC-DRIVING-002 S1 binary command stream ==="
test -f "${S1_JSONL}"
echo "${S1_SHA256}  ${S1_JSONL}" | sha256sum -c -
PYTHONPATH="${REPO_DIR}/implementation/ee-architecture-bench" python3 - <<PY
from pathlib import Path
from runner.s1_stream import write_binary_stream
meta = write_binary_stream(
    Path("${S1_JSONL}"),
    Path("${SESSION_DIR}/s1_013_30_r1_commands.bin"),
    expected_sha256="${S1_SHA256}",
)
print(f"S1_STREAM count={meta.record_count} first_seq={meta.first_seq} last_seq={meta.last_seq} out_sha256={meta.output_sha256}")
PY

echo "=== 5. Mount INC-EE-001 contracts + INC-EE-002 timed bench in S-CORE Bazel workspace ==="
test -x "${BAZEL_BIN}"
test -d "${SCORE_WS}/.git"
ln -sfn "${REPO_DIR}/implementation/ee-architecture-bench" "${SCORE_WS}/de4sdv_ee_bench"
ln -sfn "${REPO_DIR}/implementation/ee-network-timing-bench" "${SCORE_WS}/de4sdv_ee_timed_bench"

cd "${SCORE_WS}"
START_S=$(date +%s)
"${BAZEL_BIN}" build -c opt \
  //de4sdv_ee_timed_bench:ee_timed_s1_replayer \
  //de4sdv_ee_timed_bench:ee_timed_central_net \
  //de4sdv_ee_timed_bench:ee_timed_actuation_zone \
  //de4sdv_ee_timed_bench:ee_timed_other_zone \
  //de4sdv_ee_timed_bench:ee_timed_actuation_ecu
"${BAZEL_BIN}" test -c opt //de4sdv_ee_timed_bench:ee_timed_nodes_cpp_test --test_output=errors
END_S=$(date +%s)
echo "BAZEL_BUILD_AND_TEST_ELAPSED_S=$((END_S - START_S))"

for tgt in ee_timed_s1_replayer ee_timed_central_net ee_timed_actuation_zone ee_timed_other_zone ee_timed_actuation_ecu; do
  cp -f "${SCORE_WS}/bazel-bin/de4sdv_ee_timed_bench/${tgt}" "${BIN_DIR}/${tgt}"
  chmod 0755 "${BIN_DIR}/${tgt}"
done

echo "=== 6. Record binary and stream digests ==="
sha256sum "${BIN_DIR}"/* "${SESSION_DIR}/s1_013_30_r1_commands.bin" > "${LOG_DIR}/build_sha256sums.txt"
cat "${LOG_DIR}/build_sha256sums.txt"
"${BAZEL_BIN}" mod explain score_communication score_baselibs > "${LOG_DIR}/bazel_mod_explain.txt" 2>&1 || true

date -u > "${LOG_DIR}/build_end_utc.txt"
sync
echo "EE_TIMED_BENCH_BUILD_OK"
