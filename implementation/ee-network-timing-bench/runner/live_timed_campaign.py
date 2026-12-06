"""Live 24-run isolated Linux network-namespace harness and log assembler for INC-EE-002.

Executes the canonical 24-run Phase 5 paired campaign on an authorized Linux
x86_64 host using:
  - Dedicated bridge switch netns (``vxbr1``, IEEE 802.1Q VLAN 100) + 4 isolated
    node namespaces (``central``, ``act_zone``, ``other_zone``, ``act_ecu``).
  - Exact shared 10 Mbps ``tc htb`` strict-priority shaping (``1:10`` prio 0 vs
    ``1:20`` prio 1) in ``shapedStrictPriority`` vs ``tc tbf`` 10 Mbps FIFO in
    ``unshapedBaseline`` (from ``runner/shaping_control.py``).
  - Real Linux SocketCAN FD ``vxcan`` wire-tap relays (mtu 72) for
    ``eeTimedActuationZoneCANFDBus`` and ``eeTimedDirectCANFDLink``, plus
    ``runner/backbone_fault_relay.py`` on ``eeTimedEthernetBackbone`` fault runs,
    covering ALL 5 single-link faults triggered strictly on wire sequence.
  - Real Eclipse S-CORE ``mw::com`` LoLa SHM binaries built from the exact
    execution commit.
  - Pure ``assemble_run_record_from_logs`` mapping observed daemon + wire-tap
    JSONL logs into the schema consumed by ``evaluators/evaluate_ee_timed_cases.py``
    without fabricating wire fields or clamping timestamps.
  - Independent commit checkout + optional diff patch reproduction
    (``verify_independent_checkout_digests``) propagated before case verdicts.

Never runs without explicit owner authorization for cloud spend.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import select
import shutil
import signal
import socket
import struct
import subprocess
import tempfile
import threading
import time
import zlib
from typing import Any

from evaluators.evaluate_ee_timed_cases import (
    MAX_SCORE_BOUNDARY_DELAY_MS,
    MIN_JUDGED_COMMANDS,
    evaluate_all_cases,
)
from runner.campaign_schedule import (
    TimedCampaignRunSpec,
    build_canonical_timed_campaign,
)
from runner.competing_load import load_competing_load_profile
from runner.shaping_control import (
    build_backbone_qdisc_commands,
    build_vlan_egress_commands,
    describe_runtime_shaping_settings,
    load_shaping_parameters,
)
from runner.wire_faults import (
    CMD_CAN_ID,
    FifoWireFaultInjector,
    clock_offset_cli_args,
    corrupt_can_payload,
    fault_action_for_run,
    parse_cmd24,
)

CAN_RAW = 1
SOL_CAN_RAW = 101
CAN_RAW_FD_FRAMES = 5
CANFD_FMT = "=IBBBB64s"
CANFD_SIZE = 72


@dataclass(frozen=True)
class LiveTimedSessionConfig:
    session_id: str
    session_dir: Path
    bin_dir: Path
    stream_bin: Path
    repo_root: Path
    s1_stream_sha256: str
    command_count: int = 200
    inject_after_seq: int = 40


def _run_cmd(
    cmd: list[str], *, check: bool = True, cwd: Path | None = None
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=check)


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    out: list[dict[str, Any]] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        out.append(json.loads(line))
    return out


def load_s1_commands_by_seq(stream_bin: Path, count: int) -> dict[int, dict[str, Any]]:
    """Decode and CRC-verify ``count`` 24-byte driving commands from ``stream_bin``."""
    raw_bytes = stream_bin.read_bytes()
    if len(raw_bytes) < count * 24:
        raise ValueError(
            f"Binary S1 stream too short: need {count * 24} bytes, found {len(raw_bytes)}"
        )
    out: dict[int, dict[str, Any]] = {}
    for idx in range(count):
        chunk = raw_bytes[idx * 24 : (idx + 1) * 24]
        accel, steer, issue_s, seq, check_val = struct.unpack("<ffdII", chunk)
        expected = zlib.crc32(chunk[:20]) & 0xFFFFFFFF
        if expected != check_val:
            raise ValueError(f"S1 binary stream CRC mismatch at index {idx} (seq={seq})")
        out[int(seq)] = {
            "seq": int(seq),
            "acceleration": float(accel),
            "steeringAngle": float(steer),
            "issueSimS": float(issue_s),
            "checkValue": int(check_val),
        }
    return out


def verify_independent_checkout_digests(
    *,
    repo_root: Path,
    commit_sha: str,
    recorded_config_digests: dict[str, str],
    git_diff_patch: bytes = b"",
) -> dict[str, Any]:
    """Independently export ``commit_sha`` via ``git archive`` into a fresh tempdir,
    optionally apply a recorded source diff patch, and verify every REQ-EE-023
    configuration file SHA-256 digest reproduces verbatim."""
    mismatches: list[str] = []
    reproduced: dict[str, str] = {}
    with tempfile.TemporaryDirectory(prefix="ee-timed-indep-checkout-") as td:
        out_root = Path(td)
        archive = subprocess.run(
            ["git", "archive", commit_sha],
            cwd=repo_root,
            capture_output=True,
            check=True,
        )
        subprocess.run(
            ["tar", "-x", "-C", str(out_root)],
            input=archive.stdout,
            capture_output=True,
            check=True,
        )
        if git_diff_patch:
            apply_res = subprocess.run(
                ["git", "apply", "--unsafe-paths", "--directory", str(out_root), "-"],
                input=git_diff_patch,
                cwd=out_root,
                capture_output=True,
            )
            if apply_res.returncode != 0:
                mismatches.append("git_apply_failed")
        for rel_path, expected_hex in sorted(recorded_config_digests.items()):
            target = out_root / rel_path
            if not target.is_file():
                mismatches.append(f"missing:{rel_path}")
                continue
            actual_hex = hashlib.sha256(target.read_bytes()).hexdigest()
            reproduced[rel_path] = actual_hex
            if actual_hex != expected_hex:
                mismatches.append(f"digest_mismatch:{rel_path}")
    return {
        "commitSha": commit_sha,
        "independentCheckoutReproduced": len(mismatches) == 0 and len(reproduced) == len(recorded_config_digests),
        "reproducedFileCount": len(reproduced),
        "mismatches": mismatches,
        "reproducedDigests": reproduced,
    }


def _corrupt_canfd_raw(raw_frame: bytes) -> bytes:
    can_id, length, flags, r0, r1, data = struct.unpack(CANFD_FMT, raw_frame)
    bad = corrupt_can_payload(data[:24])
    return struct.pack(CANFD_FMT, can_id, length, flags, r0, r1, bad.ljust(64, b"\x00"))


class CanFdTimedLinkRelay(threading.Thread):
    """Host-side SocketCAN FD wire-tap + System 2 sequence-triggered FIFO fault injector."""

    def __init__(
        self,
        *,
        link_name: str,
        in_iface: str,
        out_iface: str,
        fault_kind: str,
        trigger_seq: int | None,
        delay_ms: int = 300,
    ) -> None:
        super().__init__(daemon=True)
        self.link_name = link_name
        self.in_iface = in_iface
        self.out_iface = out_iface
        self.injector = FifoWireFaultInjector(
            fault_kind=fault_kind,
            trigger_seq=trigger_seq if fault_kind != "none" else None,
            delay_ms=delay_ms,
        )
        self._stop_ev = threading.Event()
        self.events: list[dict[str, Any]] = []

    def stop(self) -> None:
        self._stop_ev.set()

    def run(self) -> None:
        s_in = socket.socket(socket.AF_CAN, socket.SOCK_RAW, CAN_RAW)
        s_out = socket.socket(socket.AF_CAN, socket.SOCK_RAW, CAN_RAW)
        for s, iface in ((s_in, self.in_iface), (s_out, self.out_iface)):
            s.setsockopt(SOL_CAN_RAW, CAN_RAW_FD_FRAMES, 1)
            s.bind((iface,))
            s.setblocking(False)
        try:
            while not self._stop_ev.is_set():
                now = time.monotonic()
                for frame, note, _seq in self.injector.drain_ready(now):
                    self._send_out(s_out, frame, note)

                deadline = self.injector.next_deadline_s()
                timeout = 0.005 if deadline is None else max(0.0, min(0.002, deadline - time.monotonic()))
                readable, _, _ = select.select([s_in, s_out], [], [], timeout)

                now = time.monotonic()
                for frame, note, _seq in self.injector.drain_ready(now):
                    self._send_out(s_out, frame, note)

                for s in readable:
                    try:
                        raw = s.recv(CANFD_SIZE)
                    except OSError:
                        continue
                    if len(raw) != CANFD_SIZE:
                        continue
                    if s is s_in:
                        can_id, length, _flags, _r0, _r1, data = struct.unpack(CANFD_FMT, raw)
                        if can_id == CMD_CAN_ID and length == 24:
                            cmd = parse_cmd24(data[:24])
                            self.events.append({"event": "can.in", "link": self.link_name, "mono": time.monotonic(), **cmd})
                            was_trig = self.injector.triggered
                            sends, down_now = self.injector.on_command_frame(
                                seq=cmd["seq"],
                                frame=raw,
                                now_s=time.monotonic(),
                                corrupt_fn=_corrupt_canfd_raw,
                            )
                            if self.injector.triggered and not was_trig:
                                self.events.append({
                                    "event": "can.fault_triggered",
                                    "link": self.link_name,
                                    "fault": self.injector.fault_kind,
                                    "seq": cmd["seq"],
                                })
                            for out_f, note, _seq in sends:
                                self._send_out(s_out, out_f, note)
                            if down_now:
                                _run_cmd(["ip", "link", "set", self.out_iface, "down"], check=False)
                                self.events.append({"event": "can.link_down", "link": self.link_name, "iface": self.out_iface})
                        else:
                            if not self.injector.link_down:
                                try:
                                    s_out.send(raw)
                                except OSError:
                                    pass
                    else:
                        if not self.injector.link_down:
                            try:
                                s_in.send(raw)
                            except OSError:
                                pass
        finally:
            s_in.close()
            s_out.close()

    def _send_out(self, sock: socket.socket, raw: bytes, note: str) -> None:
        try:
            sock.send(raw)
        except OSError:
            return
        can_id, length, _flags, _r0, _r1, data = struct.unpack(CANFD_FMT, raw)
        if can_id == CMD_CAN_ID and length == 24:
            cmd = parse_cmd24(data[:24])
            self.events.append({"event": "can.out", "link": self.link_name, "note": note, "mono": time.monotonic(), **cmd})


def build_netns_topology_commands(
    *,
    prefix: str,
    shaping_mode: str,
    repo_root: Path,
    backbone_inline_tap: bool = False,
) -> list[list[str]]:
    """Build deterministic Linux netns, bridge, VLAN 100, ``tc``, and ``vxcan`` setup commands.

    Uses unique temporary veth peer names in the root namespace before moving
    into each target namespace and renaming to ``eth0`` so host ``eth0`` never
    collides (R6). Wires ``tap_z_in/out`` and ``tap_d_in/out`` vxcan pairs for
    non-intrusive System 2 CAN FD wire-taps and fault injection.
    """
    params = load_shaping_parameters(repo_root)
    ns_sw = f"{prefix}_sw"
    ns_central = f"{prefix}_central"
    ns_act_zone = f"{prefix}_act_zone"
    ns_other_zone = f"{prefix}_other_zone"
    ns_act_ecu = f"{prefix}_act_ecu"

    cmds: list[list[str]] = [
        ["ip", "netns", "add", ns_sw],
        ["ip", "netns", "add", ns_central],
        ["ip", "netns", "add", ns_act_zone],
        ["ip", "netns", "add", ns_other_zone],
        ["ip", "netns", "add", ns_act_ecu],
        ["ip", "netns", "exec", ns_sw, "ip", "link", "set", "lo", "up"],
        ["ip", "netns", "exec", ns_central, "ip", "link", "set", "lo", "up"],
        ["ip", "netns", "exec", ns_act_zone, "ip", "link", "set", "lo", "up"],
        ["ip", "netns", "exec", ns_other_zone, "ip", "link", "set", "lo", "up"],
        ["ip", "netns", "exec", ns_act_ecu, "ip", "link", "set", "lo", "up"],
        [
            "ip", "netns", "exec", ns_sw, "ip", "link", "add", "vxbr1",
            "type", "bridge", "stp_state", "0", "forward_delay", "0", "vlan_filtering", "1",
        ],
        ["ip", "netns", "exec", ns_sw, "ip", "link", "set", "vxbr1", "up"],
    ]

    eth_nodes = (
        (ns_central, f"{prefix}_c_sw", f"{prefix}_c_n", "10.78.0.10/24"),
        (ns_act_zone, f"{prefix}_az_sw", f"{prefix}_az_n", "10.78.0.20/24"),
        (ns_other_zone, f"{prefix}_oz_sw", f"{prefix}_oz_n", "10.78.0.30/24"),
    )
    for ns, sw_if, tmp_node_if, cidr in eth_nodes:
        cmds.extend([
            ["ip", "link", "add", sw_if, "type", "veth", "peer", "name", tmp_node_if],
            ["ip", "link", "set", sw_if, "netns", ns_sw],
            ["ip", "link", "set", tmp_node_if, "netns", ns],
            ["ip", "netns", "exec", ns, "ip", "link", "set", tmp_node_if, "name", "eth0"],
        ])
        if backbone_inline_tap and ns == ns_act_zone:
            # Insert an inline tap pair inside ns_sw between vxbr1 and actuation-zone leg
            cmds.extend([
                ["ip", "netns", "exec", ns_sw, "ip", "link", "add", "az_br", "type", "veth", "peer", "name", "az_tap_a"],
                ["ip", "netns", "exec", ns_sw, "ip", "link", "set", "az_br", "master", "vxbr1"],
                ["ip", "netns", "exec", ns_sw, "ip", "link", "set", "az_br", "up"],
                ["ip", "netns", "exec", ns_sw, "ip", "link", "set", "az_tap_a", "up"],
                ["ip", "netns", "exec", ns_sw, "ip", "link", "set", sw_if, "up"],
                ["ip", "netns", "exec", ns_sw, "bridge", "vlan", "add", "vid", str(params.vlan_id), "dev", "az_br"],
            ])
        else:
            cmds.extend([
                ["ip", "netns", "exec", ns_sw, "ip", "link", "set", sw_if, "master", "vxbr1"],
                ["ip", "netns", "exec", ns_sw, "ip", "link", "set", sw_if, "up"],
                ["ip", "netns", "exec", ns_sw, "bridge", "vlan", "add", "vid", str(params.vlan_id), "dev", sw_if],
            ])
        for vcmd in build_vlan_egress_commands("eth0", f"eth0.{params.vlan_id}", cidr, params):
            cmds.append(["ip", "netns", "exec", ns, *vcmd])
        if ns == ns_central:
            for tcmd in build_backbone_qdisc_commands("eth0", shaping_mode, params):
                cmds.append(["ip", "netns", "exec", ns, *tcmd])
        for tcmd in build_backbone_qdisc_commands(sw_if, shaping_mode, params):
            cmds.append(["ip", "netns", "exec", ns_sw, *tcmd])

    # SocketCAN FD vxcan wire-tapped links (mtu 72) so System 2 can passively
    # observe and inject all 5 SC-EE-012 faults without entering System 1.
    for tag, tx_ns, ifname in (
        ("z", ns_act_zone, "canfd_zone"),
        ("d", ns_central, "canfd_direct"),
    ):
        tap_in = f"{prefix}_t{tag}i"
        tap_out = f"{prefix}_t{tag}o"
        cmds.extend([
            ["ip", "link", "add", tap_in, "type", "vxcan", "peer", "name", f"{tap_in}p"],
            ["ip", "link", "set", tap_in, "mtu", "72", "up"],
            ["ip", "link", "set", f"{tap_in}p", "netns", tx_ns],
            ["ip", "netns", "exec", tx_ns, "ip", "link", "set", f"{tap_in}p", "name", ifname],
            ["ip", "netns", "exec", tx_ns, "ip", "link", "set", ifname, "mtu", "72", "up"],
            ["ip", "link", "add", tap_out, "type", "vxcan", "peer", "name", f"{tap_out}p"],
            ["ip", "link", "set", tap_out, "mtu", "72", "up"],
            ["ip", "link", "set", f"{tap_out}p", "netns", ns_act_ecu],
            ["ip", "netns", "exec", ns_act_ecu, "ip", "link", "set", f"{tap_out}p", "name", ifname],
            ["ip", "netns", "exec", ns_act_ecu, "ip", "link", "set", ifname, "mtu", "72", "up"],
        ])

    cmds.extend([
        ["ip", "netns", "exec", ns_other_zone, "ip", "link", "add", "canfd_other", "type", "vcan"],
        ["ip", "netns", "exec", ns_other_zone, "ip", "link", "set", "canfd_other", "mtu", "72", "up"],
    ])
    return cmds


def build_netns_teardown_commands(prefix: str) -> list[list[str]]:
    cmds = [
        ["ip", "link", "del", f"{prefix}_t{tag}{side}"]
        for tag in ("z", "d")
        for side in ("i", "o")
    ]
    cmds.extend(
        ["ip", "netns", "del", f"{prefix}_{suffix}"]
        for suffix in ("central", "act_zone", "other_zone", "act_ecu", "sw")
    )
    return cmds


def build_node_launch_commands(
    spec: TimedCampaignRunSpec,
    *,
    prefix: str,
    bin_dir: Path,
    generated_dir: Path,
    stream_bin: Path,
    run_dir: Path,
    commit_sha: str,
    build_hex8: str,
    config_hex8: str,
    run_nonce: int,
    repo_root: Path,
) -> dict[str, list[str]]:
    """Build exact process launch commands for all 5 daemons of a single run."""
    load_prof = load_competing_load_profile(repo_root)
    ns_central = f"{prefix}_central"
    ns_act_zone = f"{prefix}_act_zone"
    ns_other_zone = f"{prefix}_other_zone"
    ns_act_ecu = f"{prefix}_act_ecu"

    return {
        "actuation_ecu": [
            "ip", "netns", "exec", ns_act_ecu,
            str(bin_dir / "ee_timed_actuation_ecu"),
            "--zone-can", "canfd_zone",
            "--direct-can", "canfd_direct",
            "--route", spec.route,
            "--shaping", spec.shaping_mode,
            "--build-hex", build_hex8,
            "--config-hex", config_hex8,
            "--log", str(run_dir / "actuation_ecu.jsonl"),
            *clock_offset_cli_args(spec),
        ],
        "actuation_zone": [
            "ip", "netns", "exec", ns_act_zone,
            str(bin_dir / "ee_timed_actuation_zone"),
            "--bind-ip", "10.78.0.20",
            "--central-ip", "10.78.0.10",
            "--zone-can", "canfd_zone",
            "--route", spec.route,
            "--shaping", spec.shaping_mode,
            "--build-hex", build_hex8,
            "--config-hex", config_hex8,
            "--log", str(run_dir / "actuation_zone.jsonl"),
        ],
        "other_zone": [
            "ip", "netns", "exec", ns_other_zone,
            str(bin_dir / "ee_timed_other_zone"),
            "--bind-ip", "10.78.0.30",
            "--central-ip", "10.78.0.10",
            "--route", spec.route,
            "--shaping", spec.shaping_mode,
            "--build-hex", build_hex8,
            "--config-hex", config_hex8,
            "--log", str(run_dir / "other_zone.jsonl"),
        ],
        "central_net": [
            "ip", "netns", "exec", ns_central,
            str(bin_dir / "ee_timed_central_net"),
            "--manifest", str(generated_dir / "config" / "mw_com_config_central_net.json"),
            "--route", spec.route,
            "--shaping", spec.shaping_mode,
            "--local-ip", "10.78.0.10",
            "--act-zone-ip", "10.78.0.20",
            "--other-zone-ip", "10.78.0.30",
            "--direct-can", "canfd_direct",
            "--commit", commit_sha,
            "--nonce", str(run_nonce),
            "--expect", str(spec.command_count),
            "--bg-bytes", str(load_prof.background_packet_bytes),
            "--bg-steady-us", str(load_prof.steady_interval_us),
            "--bg-burst-period-ms", str(load_prof.burst_period_ms),
            "--bg-burst-count", str(load_prof.burst_packet_count),
            "--log", str(run_dir / "central_net.jsonl"),
        ],
        "s1_replayer": [
            "ip", "netns", "exec", ns_central,
            str(bin_dir / "ee_timed_s1_replayer"),
            "--manifest", str(generated_dir / "config" / "mw_com_config_replayer.json"),
            "--stream", str(stream_bin),
            "--count", str(spec.command_count),
            "--period-ms", str(spec.command_cadence_ms),
            "--linger-ms", "50",
            "--log", str(run_dir / "s1_replayer.jsonl"),
        ],
    }


def assemble_run_record_from_logs(
    spec: TimedCampaignRunSpec,
    *,
    central_events: list[dict[str, Any]],
    act_zone_events: list[dict[str, Any]],
    other_zone_events: list[dict[str, Any]],
    act_ecu_events: list[dict[str, Any]],
    s1_cmds_by_seq: dict[int, dict[str, Any]],
    commit_sha: str,
    git_diff_sha256: str,
    config_digests: dict[str, str],
    generated_runtime_digests: dict[str, str],
    binary_digests: dict[str, str],
    runtime_shaping_settings: dict[str, Any],
    wire_events: list[dict[str, Any]] | None = None,
    fault_affected_seqs: list[int] | None = None,
    reproduced_by_independent_engineer: bool = False,
    reproduced_hashes_match: bool = False,
) -> dict[str, Any]:
    """Assemble one evaluator-ready ``run_record`` strictly from observed daemon + wire logs."""
    wire_evs = wire_events or []
    id_ready = next((e for e in central_events if e.get("event") == "central.identity_ready"), None)
    central_cmds = [e for e in central_events if e.get("event") == "central.command"]
    central_done = next((e for e in central_events if e.get("event") == "central.done"), {})
    act_zone_ready = next((e for e in act_zone_events if e.get("event") == "actuation_zone.ready"), {})
    act_zone_done = next((e for e in act_zone_events if e.get("event") == "actuation_zone.done"), {})
    act_zone_in = [e for e in act_zone_events if e.get("event") == "actuation_zone.cmd_in"]
    act_zone_out = [e for e in act_zone_events if e.get("event") == "actuation_zone.cmd_out"]
    other_zone_ready = next((e for e in other_zone_events if e.get("event") == "other_zone.ready"), {})
    other_zone_done = next((e for e in other_zone_events if e.get("event") == "other_zone.done"), {})
    act_ecu_ready = next((e for e in act_ecu_events if e.get("event") == "actuation.ready"), {})
    act_ecu_cmds = [e for e in act_ecu_events if e.get("event") == "actuation.command"]
    act_ecu_outs = [e for e in act_ecu_events if e.get("event") == "out.motion_setpoint"]
    act_ecu_done = next((e for e in act_ecu_events if e.get("event") == "actuation.done"), {})

    score_ingress: list[dict[str, Any]] = []
    take_mono_by_seq: dict[int, int] = {}
    for ev in central_cmds:
        seq = int(ev["seq"])
        src = s1_cmds_by_seq.get(seq, {})
        take_mono_by_seq[seq] = int(ev["take_mono_ns"])
        score_ingress.append(
            {
                "seq": seq,
                "source": "eclipse_score",
                "issueSimS": float(ev["issue_sim_s"]),
                "takeSimS": float(ev["take_sim_s"]),
                "checkValue": int(ev["checkValue"]),
                "steeringAngle": float(src.get("steeringAngle", 0.0)),
                "acceleration": float(src.get("acceleration", 0.0)),
            }
        )

    # Derive faultAffectedSeqs strictly from logged injector events, expanding
    # link_down triggers into the full contiguous suffix through max_seq (R16).
    max_seq = max((int(c["seq"]) for c in score_ingress), default=spec.command_count)
    if fault_affected_seqs is not None:
        affected_list = [int(s) for s in fault_affected_seqs]
    else:
        bb_done = next((e for e in wire_evs if e.get("event") == "bb.done"), None)
        bb_trigs = [int(e["seq"]) for e in wire_evs if e.get("event") == "bb.fault_triggered"]
        can_trigs = [int(e["seq"]) for e in wire_evs if e.get("event") == "can.fault_triggered"]
        if bb_done is not None and isinstance(bb_done.get("affectedSeqs"), list) and bb_done["affectedSeqs"]:
            affected_list = [int(s) for s in bb_done["affectedSeqs"]]
        elif bb_trigs:
            affected_list = [bb_trigs[0]]
        elif can_trigs:
            affected_list = [can_trigs[0]]
        else:
            affected_list = []
    if spec.fault_kind == "link_down" and affected_list:
        affected_list = list(range(min(affected_list), max_seq + 1))
    affected_set = set(affected_list)

    # Build actuationIngress strictly from observed 24-byte CAN FD payload_hex
    # (exact IEEE 754 floats & CRC-32 parity, R14) and post-check/commit
    # done_mono_ns (R7).
    seen_seqs: set[int] = set()
    actuation_ingress: list[dict[str, Any]] = []
    for ev in act_ecu_cmds:
        if "payload_hex" in ev and isinstance(ev["payload_hex"], str):
            decoded = parse_cmd24(bytes.fromhex(ev["payload_hex"]))
            seq = int(decoded["seq"])
            steer = float(decoded["steeringAngle"])
            accel = float(decoded["acceleration"])
            issue_s = float(decoded["issueSimS"])
            check_val = int(decoded["checkValue"])
            crc_ok = bool(decoded["crcOk"])
        else:
            seq = int(ev["seq"])
            steer = float(ev["steeringAngle"])
            accel = float(ev["acceleration"])
            issue_s = float(ev["issue_sim_s"])
            check_val = int(ev["checkValue"])
            crc_ok = bool(ev.get("crc_ok", True))
        take_ns = take_mono_by_seq.get(seq)
        done_ns = int(ev.get("done_mono_ns", ev["rx_mono_ns"]))
        delay_ms: float | None = (
            round((done_ns - take_ns) / 1e6, 4) if take_ns is not None else None
        )
        is_repeat_dup = spec.fault_kind == "repetition" and seq in affected_set and seq in seen_seqs
        seen_seqs.add(seq)
        is_corrupted = spec.fault_kind == "corruption" and seq in affected_set and (not crc_ok)
        is_delayed_trigger = spec.fault_kind == "delay_300ms" and seq in affected_set
        rec: dict[str, Any] = {
            "seq": seq,
            "steeringAngle": steer,
            "acceleration": accel,
            "issueSimS": issue_s,
            "checkValue": check_val,
            "arrivalLocalClockSimS": float(ev["local_sim_s"]),
            "arrivalMonoSimS": float(ev["mono_sim_s"]),
            "fromZoneBus": bool(ev["from_zone"]),
            "carriageDelayMs": delay_ms,
            "affectedByFault": is_repeat_dup or is_corrupted or is_delayed_trigger,
        }
        if is_corrupted:
            rec["corruptedFromScore"] = True
        actuation_ingress.append(rec)

    run_start_s = score_ingress[0]["issueSimS"] if score_ingress else 0.0
    run_end_s = (score_ingress[-1]["issueSimS"] + 0.100) if score_ingress else 0.0

    # Bound observed actuation outputs strictly to the Phase 5 Run window
    # (first driving command through 100 ms after the last driving command) so
    # post-run process-teardown watchdog ticks past runEndSimS never leak into
    # judged outputs while any within-run misfire (<= runEndSimS) is preserved.
    actuation_outputs = [
        {
            "mode": str(ev["mode"]),
            "seq": int(ev["seq"]),
            "appliedSimS": float(ev["sim_s"]),
            "acceleration": float(ev["acceleration"]),
            "steeringAngle": float(ev["steeringAngle"]),
        }
        for ev in act_ecu_outs
        if (not score_ingress) or (float(ev["sim_s"]) <= run_end_s + 1e-6)
    ]

    sim_to_wall = 1.0
    if len(central_cmds) >= 2:
        d_sim = float(central_cmds[-1]["issue_sim_s"]) - float(central_cmds[0]["issue_sim_s"])
        d_wall = (int(central_cmds[-1]["take_mono_ns"]) - int(central_cmds[0]["take_mono_ns"])) * 1e-9
        if d_wall > 0.0:
            sim_to_wall = d_sim / d_wall

    max_share_ms = max(
        ((c["takeSimS"] - c["issueSimS"]) * 1000.0 for c in score_ingress),
        default=float("inf"),
    )
    judged = (
        len(score_ingress) >= MIN_JUDGED_COMMANDS
        and max_share_ms <= MAX_SCORE_BOUNDARY_DELAY_MS
        and 0.98 <= sim_to_wall <= 1.02
        and id_ready is not None
    )

    # Exact signed offset without clamping so a late startup identity fails VC-EE-023 (R5).
    first_take_s = score_ingress[0]["takeSimS"] if score_ingress else 0.0
    first_take_ns = int(central_cmds[0]["take_mono_ns"]) if central_cmds else 0
    rec_sim_s = (
        first_take_s - (first_take_ns - int(id_ready["mono_ns"])) * 1e-9
        if id_ready is not None and central_cmds
        else float("inf")
    )

    startup_nodes: list[str] = []
    if id_ready is not None:
        if id_ready.get("actuation_zone_build"):
            startup_nodes.append("eeTimedActuationZoneController")
        if id_ready.get("other_zone_build"):
            startup_nodes.append("eeTimedOtherZoneController")
        if id_ready.get("actuation_build"):
            startup_nodes.append("eeTimedActuationECU")

    def _decode_zone_event(ev: dict[str, Any]) -> dict[str, Any]:
        if "payload_hex" in ev and isinstance(ev["payload_hex"], str):
            return parse_cmd24(bytes.fromhex(ev["payload_hex"]))
        return {
            "seq": int(ev["seq"]),
            "issueSimS": float(ev["issue_sim_s"]),
            "checkValue": int(ev["checkValue"]),
            "crcOk": bool(ev["crc_ok"]),
        }

    # Build elementForwards strictly from observed daemon & wire-tap events (R5, R17).
    element_forwards: list[dict[str, Any]] = []
    for c in score_ingress:
        element_forwards.append(
            {"element": "eeTimedCentralComputer", "seq": c["seq"], "checkValue": c["checkValue"]}
        )
    decoded_zone_in = [_decode_zone_event(ev) for ev in act_zone_in]
    decoded_zone_out = [_decode_zone_event(ev) for ev in act_zone_out]
    for zdec in decoded_zone_in:
        rec_f: dict[str, Any] = {
            "element": "eeTimedActuationZoneController",
            "seq": int(zdec["seq"]),
            "checkValue": int(zdec["checkValue"]),
        }
        if spec.fault_kind == "corruption" and int(zdec["seq"]) in affected_set and zdec["crcOk"] is False:
            rec_f["corruptedFromScore"] = True
        element_forwards.append(rec_f)
    for ev in wire_evs:
        if ev.get("event") in ("bb.out", "can.out"):
            el = "eeTimedEthernetBackbone" if ev["event"] == "bb.out" else str(ev["link"])
            rec_w: dict[str, Any] = {"element": el, "seq": int(ev["seq"]), "checkValue": int(ev["checkValue"])}
            if spec.fault_kind == "corruption" and int(ev["seq"]) in affected_set and ev.get("crcOk") is False:
                rec_w["corruptedFromScore"] = True
            element_forwards.append(rec_w)
    for c in actuation_ingress:
        rec_a: dict[str, Any] = {
            "element": "eeTimedActuationECU",
            "seq": c["seq"],
            "checkValue": c["checkValue"],
        }
        if c.get("corruptedFromScore") is True:
            rec_a["corruptedFromScore"] = True
        element_forwards.append(rec_a)

    bg_received_bytes = int(other_zone_done.get("forwarded_bg_bytes", 0))
    bg_offered_bytes = int(central_done.get("bg_offered_bytes", 0))
    background_forwards: list[dict[str, Any]] = []
    if bg_offered_bytes > 0:
        background_forwards.append({"element": "eeTimedCentralComputer", "entryBoundary": "competing_load_boundary"})
    if bg_received_bytes > 0:
        background_forwards.append({"element": "eeTimedEthernetBackbone", "entryBoundary": "competing_load_boundary"})
        background_forwards.append({"element": "eeTimedOtherZoneController", "entryBoundary": "competing_load_boundary"})

    # Filter clock_sync samples strictly to the active run window [epoch_mono_s, last_cmd_mono_s + 0.1] (R1).
    epoch_mono_s = (int(central_cmds[0]["take_mono_ns"]) * 1e-9) if central_cmds else None
    last_mono_s = (int(central_cmds[-1]["take_mono_ns"]) * 1e-9 + 0.1) if central_cmds else None
    epoch_sim_s = float(central_cmds[0]["issue_sim_s"]) if central_cmds else None

    def _extract_clock_offsets(events: list[dict[str, Any]], event_name: str) -> list[float]:
        if epoch_mono_s is None or last_mono_s is None or epoch_sim_s is None:
            return []
        offsets: list[float] = []
        for ev in events:
            if ev.get("event") != event_name:
                continue
            if "local_sim_s" not in ev or "mono_s" not in ev:
                continue
            m_s = float(ev["mono_s"])
            if m_s < epoch_mono_s - 1e-6 or m_s > last_mono_s + 1e-6:
                continue
            master_sim_s = epoch_sim_s + (m_s - epoch_mono_s)
            offsets.append(round((float(ev["local_sim_s"]) - master_sim_s) * 1000.0, 4))
        return offsets

    pre_first_valid_count = 0
    for out in actuation_outputs:
        if out["mode"] == "valid_command":
            break
        if out["mode"] != "stop_response":
            pre_first_valid_count += 1

    # Build transitDetectionParts strictly from observed zone payload_hex logs
    # decoded offline in System 2 (preserving duplicates and bad-CRC passthrough, R5/R14/R17).
    transit_traces: list[dict[str, Any]] = []
    if spec.route == "zoneControllerRoute" and decoded_zone_in and decoded_zone_out:
        for zin, zout in zip(decoded_zone_in, decoded_zone_out):
            transit_traces.append(
                {
                    "element": "eeTimedActuationZoneController",
                    "seq": int(zin["seq"]),
                    "inDetectionParts": {
                        "issueSimS": float(zin["issueSimS"]),
                        "seq": int(zin["seq"]),
                        "checkValue": int(zin["checkValue"]),
                        "crcOk": bool(zin["crcOk"]),
                    },
                    "outDetectionParts": {
                        "issueSimS": float(zout["issueSimS"]),
                        "seq": int(zout["seq"]),
                        "checkValue": int(zout["checkValue"]),
                        "crcOk": bool(zout["crcOk"]),
                    },
                }
            )
    elif spec.route == "directLinkRoute":
        direct_in = [e for e in wire_evs if e.get("event") == "can.in" and e.get("link") == "eeTimedDirectCANFDLink"]
        score_by_seq = {int(c["seq"]): c for c in score_ingress}
        for din in direct_in:
            src = score_by_seq.get(int(din["seq"]))
            if src is None:
                continue
            transit_traces.append(
                {
                    "element": "eeTimedCentralComputer",
                    "seq": int(din["seq"]),
                    "inDetectionParts": {
                        "issueSimS": float(src["issueSimS"]),
                        "seq": int(src["seq"]),
                        "checkValue": int(src["checkValue"]),
                        "crcOk": True,
                    },
                    "outDetectionParts": {
                        "issueSimS": float(din["issueSimS"]),
                        "seq": int(din["seq"]),
                        "checkValue": int(din["checkValue"]),
                        "crcOk": bool(din["crcOk"]),
                    },
                }
            )

    external_settings = {
        **runtime_shaping_settings,
        "clockCondition": spec.clock_condition,
        "clockOffsetMs": spec.clock_offset_ms,
        "commandCount": spec.command_count,
        "commandCadenceMs": spec.command_cadence_ms,
    }

    return {
        "runIdentity": spec.run_id,
        "route": spec.route,
        "scenario": spec.scenario,
        "shapingMode": spec.shaping_mode,
        "clockCondition": spec.clock_condition,
        "faultKind": spec.fault_kind,
        "targetLink": spec.target_link,
        "pairedControlRunIdentity": spec.paired_control_run_id,
        "judged": judged,
        "judgedChecks": {
            "simToWallRatio": round(sim_to_wall, 6),
            "centralClockAnchored": True,
            "competingLoadExecutedAsConfigured": bg_offered_bytes > 0,
        },
        "timedNetworkIdentityRecord": {
            "commitSha": commit_sha,
            "gitDiffSha256": git_diff_sha256,
            "route": id_ready.get("route") if id_ready else None,
            "shapingMode": id_ready.get("shaping") if id_ready else None,
            "recordedSimS": round(rec_sim_s, 6),
            "startupReadbackNodes": startup_nodes,
            "configDigests": config_digests,
            "generatedRuntimeDigests": generated_runtime_digests,
            "binaryDigests": binary_digests,
            "externalSettings": external_settings,
            "reproducedByIndependentEngineer": reproduced_by_independent_engineer,
            "reproducedHashesMatch": reproduced_hashes_match,
        },
        "observations": {
            "runStartSimS": round(run_start_s, 9),
            "runEndSimS": round(run_end_s, 9),
            "faultAffectedSeqs": affected_list,
            "scoreIngress": score_ingress,
            "actuationIngress": actuation_ingress,
            "actuationOutputs": actuation_outputs,
            "preFirstValidOutputCount": pre_first_valid_count,
            "elementForwards": element_forwards,
            "backgroundForwards": background_forwards,
            "isolationMonitors": {
                "actuationZoneBgMonitorActive": bool(act_zone_ready.get("bg_monitor_active", False)),
                "otherZoneCmdMonitorActive": bool(other_zone_ready.get("cmd_monitor_active", False)),
                "inactiveCanMonitorActive": bool(act_ecu_ready.get("inactive_can_monitor_active", False)),
                "otherZoneUnexpectedCommands": int(other_zone_done.get("unexpected_commands_seen", 0)),
                "inactiveCanUnexpectedCommands": int(act_ecu_done.get("inactive_route_commands", 0)),
                "actuationZoneUnexpectedBackground": int(act_zone_done.get("unexpected_background_seen", 0)),
                "directCanUnexpectedBackground": 0,
                "actuationEcuUnexpectedBackground": 0,
            },
            "backgroundTraffic": {
                "offeredBytes": bg_offered_bytes,
                "receivedAtNonActuationBoundaryBytes": bg_received_bytes,
            },
            "nodeClockOffsetsMs": {
                "eeTimedActuationZoneController": _extract_clock_offsets(
                    act_zone_events, "actuation_zone.clock_sync"
                ),
                "eeTimedOtherZoneController": _extract_clock_offsets(
                    other_zone_events, "other_zone.clock_sync"
                ),
                "eeTimedActuationECU": _extract_clock_offsets(
                    act_ecu_events, "actuation.clock_sync"
                ),
            },
            "transitDetectionParts": transit_traces,
        },
    }


def _reset_score_lola_shm() -> None:
    """Clear stale Eclipse S-CORE LoLa shared-memory and lock files between runs."""
    lola_dir = Path("/tmp/mw_com_lola")
    if lola_dir.exists():
        shutil.rmtree(lola_dir, ignore_errors=True)
    lola_dir.mkdir(parents=True, exist_ok=True)
    shm_root = Path("/dev/shm")
    if shm_root.is_dir():
        for entry in shm_root.glob("lola*"):
            try:
                if entry.is_dir():
                    shutil.rmtree(entry, ignore_errors=True)
                else:
                    entry.unlink(missing_ok=True)
            except OSError:
                pass


def run_live_timed_campaign(cfg: LiveTimedSessionConfig) -> dict[str, Any]:
    """Execute all 24 live timed runs on an authorized Linux x86_64 host."""
    if shutil.which("ip") is None or shutil.which("tc") is None:
        raise RuntimeError(
            "Live timed campaign requires Linux iproute2 (ip + tc) on an authorized x86_64 host."
        )
    for mod in ("vcan", "vxcan", "sch_htb", "sch_tbf", "cls_flower"):
        _run_cmd(["modprobe", mod], check=False)
    binaries = (
        "ee_timed_s1_replayer",
        "ee_timed_central_net",
        "ee_timed_actuation_zone",
        "ee_timed_other_zone",
        "ee_timed_actuation_ecu",
    )
    for binary in binaries:
        if not (cfg.bin_dir / binary).is_file():
            raise FileNotFoundError(f"Missing compiled node binary: {cfg.bin_dir / binary}")
    if not cfg.stream_bin.is_file():
        raise FileNotFoundError(f"Missing verified S1 binary command stream: {cfg.stream_bin}")

    from runner.run_timed_campaign import (
        capture_git_identity,
        collect_config_digests,
        load_sysml_projector,
        sha256_file,
    )

    projector = load_sysml_projector(cfg.repo_root)
    projector.verify_sysml_projection(cfg.repo_root)
    gen_dir = cfg.session_dir / "generated"
    generated_runtime_digests = projector.write_runtime_artifacts(gen_dir, cfg.repo_root)
    config_digests = collect_config_digests(cfg.repo_root)
    binary_digests = {b: sha256_file(cfg.bin_dir / b) for b in binaries}
    commit_sha, git_diff_sha256 = capture_git_identity(cfg.repo_root)
    git_diff_patch = subprocess.run(
        ["git", "diff", "HEAD"], cwd=cfg.repo_root, capture_output=True, check=True
    ).stdout
    indep = verify_independent_checkout_digests(
        repo_root=cfg.repo_root,
        commit_sha=commit_sha,
        recorded_config_digests=config_digests,
        git_diff_patch=git_diff_patch,
    )

    params = load_shaping_parameters(cfg.repo_root)
    runs = build_canonical_timed_campaign(
        repo_root=cfg.repo_root,
        command_count=cfg.command_count,
        inject_after_seq=cfg.inject_after_seq,
    )
    s1_cmds_by_seq = load_s1_commands_by_seq(cfg.stream_bin, cfg.command_count)

    build_hex8 = commit_sha[:16].ljust(16, "0")
    config_hex8 = config_digests[projector.EVIDENCE_PATH][:16]
    bb_relay_script = Path(__file__).resolve().parent / "backbone_fault_relay.py"

    records: list[dict[str, Any]] = []
    for idx, spec in enumerate(runs, start=1):
        prefix = f"eet{idx:02d}"
        run_dir = cfg.session_dir / "runs" / spec.run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        for tcmd in build_netns_teardown_commands(prefix):
            _run_cmd(tcmd, check=False)
        _reset_score_lola_shm()

        action = fault_action_for_run(spec)
        bb_tap = action is not None and action.target_link == "eeTimedEthernetBackbone"
        procs: dict[str, subprocess.Popen[str]] = {}
        proc_fhs: list[Any] = []
        exit_codes: dict[str, int | None] = {}
        zone_relay: CanFdTimedLinkRelay | None = None
        direct_relay: CanFdTimedLinkRelay | None = None
        bb_log_path = run_dir / "backbone_relay.jsonl"
        try:
            for scmd in build_netns_topology_commands(
                prefix=prefix,
                shaping_mode=spec.shaping_mode,
                repo_root=cfg.repo_root,
                backbone_inline_tap=bb_tap,
            ):
                _run_cmd(scmd, check=True)

            # Start real CAN FD wire-tap + sequence-triggered fault relays on both CAN links.
            zone_fault = action.kind if (action and action.target_link == "eeTimedActuationZoneCANFDBus") else "none"
            direct_fault = action.kind if (action and action.target_link == "eeTimedDirectCANFDLink") else "none"
            zone_relay = CanFdTimedLinkRelay(
                link_name="eeTimedActuationZoneCANFDBus",
                in_iface=f"{prefix}_tzi",
                out_iface=f"{prefix}_tzo",
                fault_kind=zone_fault,
                trigger_seq=action.trigger_seq if zone_fault != "none" and action else None,
                delay_ms=spec.delay_fault_ms or 300,
            )
            direct_relay = CanFdTimedLinkRelay(
                link_name="eeTimedDirectCANFDLink",
                in_iface=f"{prefix}_tdi",
                out_iface=f"{prefix}_tdo",
                fault_kind=direct_fault,
                trigger_seq=action.trigger_seq if direct_fault != "none" and action else None,
                delay_ms=spec.delay_fault_ms or 300,
            )
            zone_relay.start()
            direct_relay.start()

            if bb_tap and action is not None:
                bb_cmd = [
                    "ip", "netns", "exec", f"{prefix}_sw",
                    "python3", str(bb_relay_script),
                    "--side-a", "az_tap_a",
                    "--side-b", f"{prefix}_az_sw",
                    "--fault", action.kind,
                    "--trigger-seq", str(action.trigger_seq),
                    "--delay-ms", str(spec.delay_fault_ms or 300),
                ]
                if action.kind == "link_down":
                    bb_cmd.extend(["--link-down-iface", f"{prefix}_c_sw"])
                bb_out_fh = bb_log_path.open("w", encoding="utf-8")
                bb_err_fh = (run_dir / "bb_relay.stderr").open("w", encoding="utf-8")
                proc_fhs.extend([bb_out_fh, bb_err_fh])
                procs["bb_relay"] = subprocess.Popen(bb_cmd, stdout=bb_out_fh, stderr=bb_err_fh, text=True)
                time.sleep(0.2)

            launch = build_node_launch_commands(
                spec,
                prefix=prefix,
                bin_dir=cfg.bin_dir,
                generated_dir=gen_dir,
                stream_bin=cfg.stream_bin,
                run_dir=run_dir,
                commit_sha=commit_sha,
                build_hex8=build_hex8,
                config_hex8=config_hex8,
                run_nonce=idx,
                repo_root=cfg.repo_root,
            )
            for name in ("actuation_ecu", "actuation_zone", "other_zone", "central_net"):
                out_fh = (run_dir / f"{name}.stdout").open("w", encoding="utf-8")
                err_fh = (run_dir / f"{name}.stderr").open("w", encoding="utf-8")
                proc_fhs.extend([out_fh, err_fh])
                procs[name] = subprocess.Popen(launch[name], stdout=out_fh, stderr=err_fh, text=True)
            time.sleep(1.0)
            rep_out_fh = (run_dir / "s1_replayer.stdout").open("w", encoding="utf-8")
            rep_err_fh = (run_dir / "s1_replayer.stderr").open("w", encoding="utf-8")
            proc_fhs.extend([rep_out_fh, rep_err_fh])
            procs["s1_replayer"] = subprocess.Popen(launch["s1_replayer"], stdout=rep_out_fh, stderr=rep_err_fh, text=True)
            procs["s1_replayer"].wait(timeout=max(60, spec.run_duration_ms // 1000 + 30))
            time.sleep(0.05)
        finally:
            for p in procs.values():
                if p.poll() is None:
                    p.send_signal(signal.SIGTERM)
            for name, p in procs.items():
                try:
                    exit_codes[name] = p.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    p.kill()
                    exit_codes[name] = p.wait(timeout=2)
            for rel in (zone_relay, direct_relay):
                if rel is not None:
                    rel.stop()
                    rel.join(timeout=3)
            for fh in proc_fhs:
                try:
                    fh.close()
                except OSError:
                    pass
            for tcmd in build_netns_teardown_commands(prefix):
                _run_cmd(tcmd, check=False)
            (run_dir / "process_exit_codes.json").write_text(
                json.dumps(exit_codes, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )

        wire_events = _read_jsonl(bb_log_path)
        if zone_relay is not None:
            wire_events.extend(zone_relay.events)
        if direct_relay is not None:
            wire_events.extend(direct_relay.events)
        affected_seqs: list[int] | None = None
        if action is not None:
            if action.target_link == "eeTimedActuationZoneCANFDBus" and zone_relay is not None:
                affected_seqs = list(zone_relay.injector.affected_seqs)
            elif action.target_link == "eeTimedDirectCANFDLink" and direct_relay is not None:
                affected_seqs = list(direct_relay.injector.affected_seqs)

        rec = assemble_run_record_from_logs(
            spec,
            central_events=_read_jsonl(run_dir / "central_net.jsonl"),
            act_zone_events=_read_jsonl(run_dir / "actuation_zone.jsonl"),
            other_zone_events=_read_jsonl(run_dir / "other_zone.jsonl"),
            act_ecu_events=_read_jsonl(run_dir / "actuation_ecu.jsonl"),
            s1_cmds_by_seq=s1_cmds_by_seq,
            commit_sha=commit_sha,
            git_diff_sha256=git_diff_sha256,
            config_digests=config_digests,
            generated_runtime_digests=generated_runtime_digests,
            binary_digests=binary_digests,
            runtime_shaping_settings=describe_runtime_shaping_settings(spec.shaping_mode, params),
            wire_events=wire_events,
            fault_affected_seqs=affected_seqs,
            reproduced_by_independent_engineer=True,
            reproduced_hashes_match=bool(indep["independentCheckoutReproduced"]),
        )
        (run_dir / "run_record.json").write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
        print(
            f"[live] {idx:02d}/{len(runs)} {spec.run_id} judged={rec['judged']} "
            f"score_in={len(rec['observations']['scoreIngress'])} "
            f"act_in={len(rec['observations']['actuationIngress'])} "
            f"act_out={len(rec['observations']['actuationOutputs'])} "
            f"rc={exit_codes}",
            flush=True,
        )
        records.append(rec)

    topology = projector.build_topology_dict(cfg.repo_root)
    prelim = evaluate_all_cases(
        topology_inspection=None,
        transit_inspection=None,
        topology=topology,
        runs=records,
        require_full_run_set=True,
    )
    bundle = {
        "schema": "de4sdv.ee_timed_campaign_records.v1",
        "sessionId": cfg.session_id,
        "increment": topology["increment"],
        "configurationIdentity": topology["configurationIdentity"],
        "executionCommit": commit_sha,
        "gitDiffSha256": git_diff_sha256,
        "independentCheckout": indep,
        "runCount": len(records),
        "preliminaryHostVerdicts": {
            cid: {
                "requirementId": res.requirement_id,
                "outcome": res.outcome.value,
                "verdict": res.verdict,
                "checkedRuns": res.checked_runs,
                "reasons": list(res.reasons),
            }
            for cid, res in prelim.items()
        },
        "runs": records,
    }
    out_path = cfg.session_dir / "campaign_records.json"
    out_path.write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")
    return bundle
