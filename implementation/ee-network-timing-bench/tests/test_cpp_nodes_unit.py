"""Compile and execute C++20 timed node core tests and cross-increment byte parity."""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from evaluators.evaluate_ee_timed_cases import compute_command_crc32

BENCH_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BENCH_ROOT.parents[1]
EE001_CONTRACTS_INC = REPO_ROOT / "implementation" / "ee-architecture-bench" / "contracts" / "include"
DA_INTERFACES_INC = REPO_ROOT / "implementation" / "driver-assistance-bench" / "interfaces" / "include"
TIMED_CONTRACTS_INC = BENCH_ROOT / "contracts" / "include"
TIMED_NODES_INC = BENCH_ROOT / "nodes" / "include"
TIMED_NODES_SRC = BENCH_ROOT / "nodes" / "src"
CPP_TEST = BENCH_ROOT / "nodes" / "tests" / "test_ee_timed_nodes_cpp.cpp"


def _compiler() -> str:
    for candidate in ("c++", "g++", "clang++"):
        found = shutil.which(candidate)
        if found:
            return found
    pytest.fail("No C++ compiler (c++, g++, clang++) found on PATH")


def test_ee_timed_nodes_cpp20_unit_suite_compiles_and_passes(tmp_path: Path) -> None:
    binary = tmp_path / "test_ee_timed_nodes_cpp"
    cmd = [
        _compiler(),
        "-std=c++20",
        "-Wall",
        "-Wextra",
        "-Werror",
        f"-I{EE001_CONTRACTS_INC}",
        f"-I{TIMED_CONTRACTS_INC}",
        f"-I{TIMED_NODES_INC}",
        str(TIMED_NODES_SRC / "timed_central_network_core.cpp"),
        str(TIMED_NODES_SRC / "timed_zone_gateway_core.cpp"),
        str(TIMED_NODES_SRC / "timed_actuation_control_core.cpp"),
        str(CPP_TEST),
        "-o",
        str(binary),
    ]
    build = subprocess.run(cmd, capture_output=True, text=True)
    assert build.returncode == 0, f"C++20 compile failed:\n{build.stderr}"

    run = subprocess.run([str(binary)], capture_output=True, text=True)
    assert run.returncode == 0, f"C++20 unit test failed:\n{run.stdout}\n{run.stderr}"
    assert "ALL_EE_TIMED_CPP_NODE_TESTS_PASSED" in run.stdout


@pytest.mark.skipif(sys.platform != "linux", reason="The daemon uses Linux SocketCAN")
def test_actuation_daemon_refuses_implicit_replay_before_opening_can(tmp_path: Path) -> None:
    binary = tmp_path / "actuation"
    subprocess.run([
        _compiler(), "-std=c++20", "-Wall", "-Wextra", "-Werror",
        f"-I{EE001_CONTRACTS_INC}", f"-I{TIMED_CONTRACTS_INC}", f"-I{TIMED_NODES_INC}",
        str(TIMED_NODES_SRC / "ee_timed_actuation_ecu_main.cpp"),
        str(TIMED_NODES_SRC / "timed_actuation_control_core.cpp"), "-o", str(binary),
    ], check=True)
    result = subprocess.run([str(binary)], capture_output=True, text=True, timeout=5)
    assert result.returncode == 2 and "--replay-clock" in result.stderr


def test_reused_driving_command_can_id_and_crc_parity_with_python_and_da(tmp_path: Path) -> None:
    """Prove INC-EE-002 reuses INC-EE-001/INC-DRIVING-002 24-byte layout and 0x123 CAN ID."""
    py_crc = compute_command_crc32(
        acceleration=1.4972531795501709,
        steering_angle=-0.0,
        issue_sim_s=1515.9394812742321,
        seq=1,
    )
    assert py_crc == 3240432682

    parity_cpp = tmp_path / "timed_parity.cpp"
    parity_cpp.write_text(
        """
#include <cstddef>
#include <cstdint>
#include "de4sdv/driver_assistance/payloads.h"
#include "de4sdv/ee_bench/driving_command.h"
#include "de4sdv/ee_timed_bench/clock_sync_protocol.h"

static_assert(de4sdv::ee_timed_bench::kDrivingCommandCanId == 291u);
static_assert(de4sdv::ee_timed_bench::kCanTSynSyncCanId == 128u);
static_assert(de4sdv::ee_timed_bench::kCanTSynFollowUpCanId == 129u);
static_assert(sizeof(de4sdv::driver_assistance::DrivingCommandEventPayload) ==
              sizeof(de4sdv::ee_bench::DrivingCommandEventPayload));

int main() {
  de4sdv::ee_bench::DrivingCommandEventPayload b{1.4972531795501709f, -0.0f, 1515.9394812742321, 1u, 0u};
  if (de4sdv::ee_bench::DrivingCommandCheckValue(b) != 3240432682u) return 1;
  return 0;
}
""",
        encoding="utf-8",
    )
    binary = tmp_path / "timed_parity"
    cmd = [
        _compiler(),
        "-std=c++20",
        "-Wall",
        "-Wextra",
        "-Werror",
        f"-I{EE001_CONTRACTS_INC}",
        f"-I{TIMED_CONTRACTS_INC}",
        f"-I{DA_INTERFACES_INC}",
        str(parity_cpp),
        "-o",
        str(binary),
    ]
    build = subprocess.run(cmd, capture_output=True, text=True)
    assert build.returncode == 0, f"Parity compile failed:\n{build.stderr}"
    run = subprocess.run([str(binary)], capture_output=True, text=True)
    assert run.returncode == 0
