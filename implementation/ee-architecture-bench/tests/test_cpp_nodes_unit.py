"""Compile and execute the C++20 EE node core tests and payload parity check."""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess

import pytest

BENCH_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BENCH_ROOT.parents[1]
CONTRACTS_INC = BENCH_ROOT / "contracts" / "include"
NODES_INC = BENCH_ROOT / "nodes" / "include"
NODES_SRC = BENCH_ROOT / "nodes" / "src"
CPP_TEST = BENCH_ROOT / "nodes" / "tests" / "test_ee_nodes_cpp.cpp"
DA_INTERFACES_INC = REPO_ROOT / "implementation" / "driver-assistance-bench" / "interfaces" / "include"


def _compiler() -> str:
    for candidate in ("c++", "g++", "clang++"):
        found = shutil.which(candidate)
        if found:
            return found
    pytest.fail("No C++ compiler (c++, g++, clang++) found on PATH")


def test_ee_nodes_cpp20_unit_suite_compiles_and_passes(tmp_path: Path) -> None:
    binary = tmp_path / "test_ee_nodes_cpp"
    cmd = [
        _compiler(),
        "-std=c++20",
        "-Wall",
        "-Wextra",
        "-Werror",
        f"-I{CONTRACTS_INC}",
        f"-I{NODES_INC}",
        str(NODES_SRC / "central_network_core.cpp"),
        str(NODES_SRC / "zone_gateway_core.cpp"),
        str(NODES_SRC / "actuation_control_core.cpp"),
        str(CPP_TEST),
        "-o",
        str(binary),
    ]
    build = subprocess.run(cmd, capture_output=True, text=True)
    assert build.returncode == 0, f"C++20 compile failed:\n{build.stderr}"

    run = subprocess.run([str(binary)], capture_output=True, text=True)
    assert run.returncode == 0, f"C++20 unit test failed:\n{run.stdout}\n{run.stderr}"
    assert "ALL EE C++20 NODE TESTS PASSED" in run.stdout


def test_driving_command_payload_byte_parity_with_driver_assistance_header(tmp_path: Path) -> None:
    """Prove ee_bench::DrivingCommandEventPayload matches INC-DRIVING-002 bit-for-bit."""
    parity_cpp = tmp_path / "parity.cpp"
    parity_cpp.write_text(
        """
#include <cstddef>
#include <cstdint>
#include <cstring>
#include "de4sdv/driver_assistance/payloads.h"
#include "de4sdv/ee_bench/driving_command.h"

namespace da = de4sdv::driver_assistance;
namespace ee = de4sdv::ee_bench;

static_assert(sizeof(da::DrivingCommandEventPayload) == sizeof(ee::DrivingCommandEventPayload));
static_assert(offsetof(da::DrivingCommandEventPayload, acceleration) ==
              offsetof(ee::DrivingCommandEventPayload, acceleration));
static_assert(offsetof(da::DrivingCommandEventPayload, steeringAngle) ==
              offsetof(ee::DrivingCommandEventPayload, steeringAngle));
static_assert(offsetof(da::DrivingCommandEventPayload, issueTime) ==
              offsetof(ee::DrivingCommandEventPayload, issueTime));
static_assert(offsetof(da::DrivingCommandEventPayload, sequenceCount) ==
              offsetof(ee::DrivingCommandEventPayload, sequenceCount));
static_assert(offsetof(da::DrivingCommandEventPayload, checkValue) ==
              offsetof(ee::DrivingCommandEventPayload, checkValue));

int main() {
  da::DrivingCommandEventPayload a{1.4972531795501709f, -0.0f, 1515.9394812742321, 1u, 0u};
  ee::DrivingCommandEventPayload b{1.4972531795501709f, -0.0f, 1515.9394812742321, 1u, 0u};
  if (da::DrivingCommandCheckValue(a) != ee::DrivingCommandCheckValue(b)) return 1;
  if (ee::DrivingCommandCheckValue(b) != 3240432682u) return 2;
  return 0;
}
""",
        encoding="utf-8",
    )
    binary = tmp_path / "parity"
    cmd = [
        _compiler(),
        "-std=c++20",
        "-Wall",
        "-Wextra",
        "-Werror",
        f"-I{CONTRACTS_INC}",
        f"-I{DA_INTERFACES_INC}",
        str(parity_cpp),
        "-o",
        str(binary),
    ]
    build = subprocess.run(cmd, capture_output=True, text=True)
    assert build.returncode == 0, f"Parity compile failed:\n{build.stderr}"
    run = subprocess.run([str(binary)], capture_output=True, text=True)
    assert run.returncode == 0, f"Parity check failed rc={run.returncode}"
