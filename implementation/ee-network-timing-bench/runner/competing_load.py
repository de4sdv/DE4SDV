"""Deterministic competing background load profile and accounting (REQ-EE-015).

Reads the steady and bulk-burst load parameters directly from SysML v2
(``eeTimedBenchRuntimeTopology.competingLoadProfile``):
  - ``backgroundPacketBytes = 1400``
  - ``steadyIntervalUs = 2500`` (400 packets/s steady background flow)
  - ``burstPeriodMs = 250``
  - ``burstPacketCount = 46`` (64.4 KB bursts every 250 ms)
  - ``minimumBackgroundCarriagePercent = 80``

Used offline by unit tests and dry-run planners to compute deterministic offered
byte budgets, and online by the campaign harness to validate that competing
background traffic actually executed as configured on every judged run.
"""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
from pathlib import Path
import struct
import sys
import zlib
from typing import Any

BENCH_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BENCH_ROOT.parents[1]

BACKGROUND_MAGIC = 0x42474C44  # "BGLD"
BACKGROUND_HEADER_BYTES = 24
BACKGROUND_KIND_STEADY = 1
BACKGROUND_KIND_BURST = 2


def _load_projector(repo_root: Path = REPO_ROOT) -> Any:
    mod_name = "_de4sdv_generate_ee_timed_bench_artifacts"
    script_path = (repo_root / "scripts" / "generate_ee_timed_bench_artifacts.py").resolve()
    cached = sys.modules.get(mod_name)
    if cached is not None and Path(getattr(cached, "__file__", "")).resolve() == script_path:
        return cached
    spec = importlib.util.spec_from_file_location(mod_name, script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load INC-EE-002 SysML projector at {script_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = module
    spec.loader.exec_module(module)
    return module


@dataclass(frozen=True)
class CompetingLoadProfile:
    command_count_per_run: int
    command_cadence_ms: int
    background_packet_bytes: int
    steady_interval_us: int
    burst_period_ms: int
    burst_packet_count: int
    minimum_background_carriage_percent: int
    source_endpoint: str
    destination_endpoint: str

    @property
    def nominal_run_duration_ms(self) -> int:
        return self.command_count_per_run * self.command_cadence_ms

    def expected_offered_packets(self, duration_ms: int | None = None) -> tuple[int, int]:
        """Return ``(steady_packets, burst_packets)`` for a run of ``duration_ms``."""
        dur_ms = self.nominal_run_duration_ms if duration_ms is None else int(duration_ms)
        if dur_ms <= 0:
            raise ValueError(f"duration_ms must be positive, got {dur_ms}")
        steady_pkts = (dur_ms * 1000) // self.steady_interval_us
        burst_events = dur_ms // self.burst_period_ms
        burst_pkts = burst_events * self.burst_packet_count
        return steady_pkts, burst_pkts

    def expected_offered_bytes(self, duration_ms: int | None = None) -> int:
        steady_pkts, burst_pkts = self.expected_offered_packets(duration_ms)
        return (steady_pkts + burst_pkts) * self.background_packet_bytes

    def average_offered_mbps(self, duration_ms: int | None = None) -> float:
        dur_ms = self.nominal_run_duration_ms if duration_ms is None else int(duration_ms)
        total_bytes = self.expected_offered_bytes(dur_ms)
        return (total_bytes * 8.0) / (dur_ms * 1000.0)


def load_competing_load_profile(repo_root: Path = REPO_ROOT) -> CompetingLoadProfile:
    """Load the authoritative competing-load profile directly from SysML v2."""
    topo = _load_projector(repo_root).build_topology_dict(repo_root)
    lp = topo["competingLoadProfile"]
    return CompetingLoadProfile(
        command_count_per_run=int(lp["commandCountPerRun"]),
        command_cadence_ms=int(lp["commandCadenceMs"]),
        background_packet_bytes=int(lp["backgroundPacketBytes"]),
        steady_interval_us=int(lp["steadyIntervalUs"]),
        burst_period_ms=int(lp["burstPeriodMs"]),
        burst_packet_count=int(lp["burstPacketCount"]),
        minimum_background_carriage_percent=int(lp["minimumBackgroundCarriagePercent"]),
        source_endpoint=str(lp["sourceEndpoint"]),
        destination_endpoint=str(lp["destinationEndpoint"]),
    )


def encode_background_header(
    *,
    kind: int,
    vlan_pcp: int,
    payload_bytes: int,
    sequence_id: int,
    tx_monotonic_ns: int,
) -> bytes:
    """Encode the 24-byte ``TimedBackgroundHeader`` matching ``clock_sync_protocol.h``."""
    prefix = struct.pack(
        "<IBBHIq",
        BACKGROUND_MAGIC,
        kind & 0xFF,
        vlan_pcp & 0xFF,
        payload_bytes & 0xFFFF,
        sequence_id & 0xFFFFFFFF,
        tx_monotonic_ns,
    )
    crc = zlib.crc32(prefix) & 0xFFFFFFFF
    return prefix + struct.pack("<I", crc)


def decode_background_header(raw: bytes) -> dict[str, int] | None:
    """Decode and CRC-check a 24-byte ``TimedBackgroundHeader``."""
    if len(raw) < BACKGROUND_HEADER_BYTES:
        return None
    magic, kind, pcp, payload_bytes, seq_id, tx_ns, crc = struct.unpack(
        "<IBBHIqI", raw[:BACKGROUND_HEADER_BYTES]
    )
    if magic != BACKGROUND_MAGIC:
        return None
    expected_crc = zlib.crc32(raw[:20]) & 0xFFFFFFFF
    if expected_crc != crc:
        return None
    return {
        "kind": kind,
        "vlanPcp": pcp,
        "payloadBytes": payload_bytes,
        "sequenceId": seq_id,
        "txMonotonicNs": tx_ns,
    }


def compute_carriage_ratio(offered_bytes: int, received_bytes: int) -> float:
    """Return ``received_bytes / offered_bytes`` with fail-closed validation."""
    if offered_bytes <= 0:
        raise ValueError(f"offered_bytes must be positive, got {offered_bytes}")
    if received_bytes < 0:
        raise ValueError(f"received_bytes cannot be negative, got {received_bytes}")
    return received_bytes / offered_bytes
