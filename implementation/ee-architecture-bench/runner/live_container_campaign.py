#!/usr/bin/env python3
"""Live Linux x86_64 4-container execution engine for INC-EE-001 (17-run Phase 5 Run set).

Runs all 17 canonical SC-EE-001..SC-EE-004 runs against compiled C++20 node binaries
inside 4 isolated rootless Podman containers:
- ee-s1-central   (eeCentralComputer: ee_s1_replayer + ee_central_net over Eclipse S-CORE LoLa SHM)
- ee-s1-actzone   (eeActuationZoneController: ee_zone_gw)
- ee-s1-otherzone (eeOtherZoneController: passive UDP + canfd_other isolation monitor with 0x7FF liveness)
- ee-s1-act       (eeActuationECU: ee_actuation_ecu)

System 2 wire-taps & deterministic FIFO fault injectors sit cleanly outside System 1:
- eeEthernetBackbone      -> runner/backbone_switch_helper.py (L2 AF_PACKET 3-port switch)
- eeActuationZoneCANFDBus -> CanFdLinkRelay (vxcan mtu 72)
- eeDirectCANFDLink       -> CanFdLinkRelay (vxcan mtu 72)
"""

from __future__ import annotations

from collections import defaultdict, deque
import hashlib
import json
from pathlib import Path
import select
import shlex
import socket
import struct
import subprocess
import sys
import threading
import time
from typing import Any

try:
    from evaluators.evaluate_ee_cases import evaluate_all_cases
    from runner.fault_schedule import CampaignRunSpec, build_canonical_campaign
    from runner.run_ee_campaign import (
        TOPOLOGY_MODEL_KEY,
        capture_git_identity,
        collect_config_digests,
        load_sysml_projector,
    )
    from runner.wire_faults import (
        CMD_CAN_ID,
        FifoLinkFaultInjector,
        ID_QUERY_CAN_ID,
        ID_RESP_ACT_CAN_ID,
        ID_RESP_ZONE_CAN_ID,
        corrupt_cmd24_payload,
        parse_cmd24,
    )
except ImportError:
    BENCH_DIR = Path(__file__).resolve().parents[1]
    if str(BENCH_DIR) not in sys.path:
        sys.path.insert(0, str(BENCH_DIR))
    from evaluators.evaluate_ee_cases import evaluate_all_cases  # type: ignore[no-redef]
    from runner.fault_schedule import CampaignRunSpec, build_canonical_campaign  # type: ignore[no-redef]
    from runner.run_ee_campaign import (  # type: ignore[no-redef]
        TOPOLOGY_MODEL_KEY,
        capture_git_identity,
        collect_config_digests,
        load_sysml_projector,
    )
    from runner.wire_faults import (  # type: ignore[no-redef]
        CMD_CAN_ID,
        FifoLinkFaultInjector,
        ID_QUERY_CAN_ID,
        ID_RESP_ACT_CAN_ID,
        ID_RESP_ZONE_CAN_ID,
        corrupt_cmd24_payload,
        parse_cmd24,
    )

CAN_RAW = 1
SOL_CAN_RAW = 101
CAN_RAW_FD_FRAMES = 5
CANFD_FMT = "=IBBBB64s"
CANFD_SIZE = 72
LIVENESS_CAN_ID = 0x7FF

CONTAINER_IMAGE = "docker.io/library/ubuntu:24.04"
CONTAINERS = {
    "central": "ee-s1-central",
    "actzone": "ee-s1-actzone",
    "otherzone": "ee-s1-otherzone",
    "act": "ee-s1-act",
}


def sh(cmd: list[str], *, check: bool = True, capture: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, check=check, capture_output=capture, text=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_s1_commands(stream_bin: Path, count: int) -> list[dict[str, Any]]:
    data = stream_bin.read_bytes()
    out: list[dict[str, Any]] = []
    for i in range(count):
        raw = data[i * 24 : (i + 1) * 24]
        assert len(raw) == 24
        rec = parse_cmd24(raw)
        assert rec["crcOk"], f"Bad CRC in input stream index {i}"
        out.append(rec)
    return out


def setup_containers_and_base_network(
    *, bin_dir: Path, config_dir: Path, session_dir: Path
) -> dict[str, int]:
    """Start 4 isolated rootless Podman containers (NET_ADMIN) and wire Ethernet veths + vxcan links."""
    sh(["sudo", "modprobe", "vcan"], check=True)
    sh(["sudo", "modprobe", "vxcan"], check=True)

    for name in CONTAINERS.values():
        sh(["podman", "rm", "-f", name], check=False, capture=True)
    for iface in ("ee_s1_br", "bb_h_c", "bb_h_z", "bb_h_o", "tap_z_in", "tap_z_out", "tap_d_in", "tap_d_out"):
        sh(["sudo", "ip", "link", "del", iface], check=False, capture=True)

    sh(["podman", "image", "exists", CONTAINER_IMAGE], check=True)

    for cname in CONTAINERS.values():
        sh(
            [
                "podman", "run", "-d",
                "--name", cname,
                "--network=none",
                "--cap-add=NET_ADMIN",
                "--shm-size=64m",
                "-v", f"{bin_dir}:/ee-bin:ro",
                "-v", f"{config_dir}:/ee-cfg:ro",
                "-v", f"{session_dir}:/ee-session:rw",
                CONTAINER_IMAGE,
                "sleep", "infinity",
            ],
            check=True,
            capture=True,
        )

    pids: dict[str, int] = {}
    for role, cname in CONTAINERS.items():
        res = sh(["podman", "inspect", "-f", "{{.State.Pid}}", cname], check=True, capture=True)
        pids[role] = int(res.stdout.strip())
        sh(["sudo", "nsenter", "-n", "-t", str(pids[role]), "--", "ip", "link", "set", "lo", "up"], check=True)

    # Wire 3 Ethernet backbone host veth peers (bb_h_c, bb_h_z, bb_h_o) switched by backbone_switch_helper.py
    for tag, role, ip_cidr in (
        ("c", "central", "10.77.0.10/24"),
        ("z", "actzone", "10.77.0.20/24"),
        ("o", "otherzone", "10.77.0.30/24"),
    ):
        pid = str(pids[role])
        sh(["sudo", "ip", "link", "add", f"bb_h_{tag}", "type", "veth", "peer", "name", f"bb_n_{tag}"], check=True)
        sh(["sudo", "ip", "link", "set", f"bb_h_{tag}", "up"], check=True)
        sh(["sudo", "ip", "link", "set", f"bb_n_{tag}", "netns", pid, "name", "eth_bb"], check=True)
        sh(["sudo", "nsenter", "-n", "-t", pid, "--", "ip", "addr", "add", ip_cidr, "dev", "eth_bb"], check=True)
        sh(["sudo", "nsenter", "-n", "-t", pid, "--", "ip", "link", "set", "eth_bb", "up"], check=True)

    # Isolated otherzone vcan interface (canfd_other mtu 72)
    pid_o = str(pids["otherzone"])
    sh(["sudo", "nsenter", "-n", "-t", pid_o, "--", "ip", "link", "add", "canfd_other", "type", "vcan"], check=True)
    sh(["sudo", "nsenter", "-n", "-t", pid_o, "--", "ip", "link", "set", "canfd_other", "mtu", "72", "up"], check=True)

    # Both CAN FD links wired through host vxcan wire-taps (mtu 72)
    for pair_in, pair_out, tx_role, ifname in (
        ("tap_z_in", "tap_z_out", "actzone", "canfd_zone"),
        ("tap_d_in", "tap_d_out", "central", "canfd_direct"),
    ):
        tx_pid = str(pids[tx_role])
        act_pid = str(pids["act"])
        sh(["sudo", "ip", "link", "add", pair_in, "type", "vxcan", "peer", "name", f"{pair_in}_p"], check=True)
        sh(["sudo", "ip", "link", "set", pair_in, "mtu", "72", "up"], check=True)
        sh(["sudo", "ip", "link", "set", f"{pair_in}_p", "netns", tx_pid, "name", ifname], check=True)
        sh(["sudo", "nsenter", "-n", "-t", tx_pid, "--", "ip", "link", "set", ifname, "mtu", "72", "up"], check=True)

        sh(["sudo", "ip", "link", "add", pair_out, "type", "vxcan", "peer", "name", f"{pair_out}_p"], check=True)
        sh(["sudo", "ip", "link", "set", pair_out, "mtu", "72", "up"], check=True)
        sh(["sudo", "ip", "link", "set", f"{pair_out}_p", "netns", act_pid, "name", ifname], check=True)
        sh(["sudo", "nsenter", "-n", "-t", act_pid, "--", "ip", "link", "set", ifname, "mtu", "72", "up"], check=True)

    return pids


def teardown_containers() -> None:
    for name in CONTAINERS.values():
        sh(["podman", "rm", "-f", name], check=False, capture=True)
    for iface in ("ee_s1_br", "bb_h_c", "bb_h_z", "bb_h_o", "tap_z_in", "tap_z_out", "tap_d_in", "tap_d_out"):
        sh(["sudo", "ip", "link", "del", iface], check=False, capture=True)


def open_canfd(iface: str) -> socket.socket:
    s = socket.socket(socket.AF_CAN, socket.SOCK_RAW, CAN_RAW)
    s.setsockopt(SOL_CAN_RAW, CAN_RAW_FD_FRAMES, 1)
    s.bind((iface,))
    s.setblocking(False)
    return s


def _corrupt_canfd_frame(raw_frame: bytes) -> bytes:
    can_id, length, flags, r0, r1, data = struct.unpack(CANFD_FMT, raw_frame)
    bad = corrupt_cmd24_payload(data[:24])
    return struct.pack(CANFD_FMT, can_id, length, flags, r0, r1, bad.ljust(64, b"\x00"))


class CanFdLinkRelay(threading.Thread):
    """Single-threaded host-side vxcan wire bridge + passive observer + FIFO fault injector."""

    def __init__(
        self,
        *,
        link_name: str,
        in_iface: str,
        out_iface: str,
        fault_kind: str,
        inject_seq: int | None,
    ) -> None:
        super().__init__(daemon=True)
        self.link_name = link_name
        self.in_iface = in_iface
        self.out_iface = out_iface
        self.stop_evt = threading.Event()
        self.in_frames: list[dict[str, Any]] = []
        self.out_frames: list[dict[str, Any]] = []
        self.identity_frames: int = 0
        self._injector = FifoLinkFaultInjector(
            fault_kind=fault_kind,
            inject_seq=inject_seq if fault_kind != "none" else None,
        )
        self._sock_in = open_canfd(in_iface)
        self._sock_out = open_canfd(out_iface)

    def _send_out(self, raw_frame: bytes, meta_note: str) -> None:
        if self._injector.link_down and meta_note != "pre_link_down":
            return
        try:
            self._sock_out.send(raw_frame)
            ts = time.monotonic()
            can_id, length, _, _, _, data = struct.unpack(CANFD_FMT, raw_frame)
            if can_id == CMD_CAN_ID and length == 24:
                rec = parse_cmd24(data[:24])
                rec["mono"] = ts
                rec["note"] = meta_note
                self.out_frames.append(rec)
        except OSError:
            pass

    def _trigger_link_down(self) -> None:
        sh(["sudo", "ip", "link", "set", self.out_iface, "down"], check=False, capture=True)

    def run(self) -> None:
        while not self.stop_evt.is_set():
            now = time.monotonic()
            for pending_frame, note in self._injector.drain_ready(now):
                self._send_out(pending_frame, note)

            deadline = self._injector.next_deadline_s()
            timeout = 0.005 if deadline is None else max(0.0, min(0.002, deadline - time.monotonic()))
            try:
                r, _, _ = select.select([self._sock_in, self._sock_out], [], [], timeout)
            except OSError:
                break

            now = time.monotonic()
            for pending_frame, note in self._injector.drain_ready(now):
                self._send_out(pending_frame, note)

            for s in r:
                if s is self._sock_in:
                    try:
                        frame = self._sock_in.recv(CANFD_SIZE)
                    except OSError:
                        continue
                    ts = time.monotonic()
                    can_id, length, _, _, _, data = struct.unpack(CANFD_FMT, frame)
                    if can_id in (ID_QUERY_CAN_ID, ID_RESP_ZONE_CAN_ID, ID_RESP_ACT_CAN_ID):
                        self.identity_frames += 1
                        try:
                            self._sock_out.send(frame)
                        except OSError:
                            pass
                        continue
                    if can_id != CMD_CAN_ID or length != 24:
                        continue
                    rec = parse_cmd24(data[:24])
                    rec["mono"] = ts
                    self.in_frames.append(rec)
                    sends, down_now = self._injector.on_command_frame(
                        seq=rec["seq"],
                        frame=frame,
                        now_s=ts,
                        corrupt_fn=_corrupt_canfd_frame,
                    )
                    for out_frame, note in sends:
                        self._send_out(out_frame, note)
                    if down_now:
                        self._trigger_link_down()
                elif s is self._sock_out:
                    try:
                        frame = self._sock_out.recv(CANFD_SIZE)
                    except OSError:
                        continue
                    can_id = struct.unpack("=I", frame[:4])[0]
                    if can_id in (ID_QUERY_CAN_ID, ID_RESP_ZONE_CAN_ID, ID_RESP_ACT_CAN_ID):
                        self.identity_frames += 1
                        try:
                            self._sock_in.send(frame)
                        except OSError:
                            pass

    def close(self) -> None:
        self.stop_evt.set()
        self.join(timeout=2.0)
        for s in (self._sock_in, self._sock_out):
            try:
                s.close()
            except OSError:
                pass
        sh(["sudo", "ip", "link", "set", self.out_iface, "mtu", "72", "up"], check=False, capture=True)


class BackboneSwitchController:
    """Host controller for runner/backbone_switch_helper.py (eeEthernetBackbone L2 switch + fault injector)."""

    def __init__(self, *, helper_path: Path, fault_kind: str, inject_seq: int | None) -> None:
        self.helper_path = helper_path
        self.fault_kind = fault_kind
        self.inject_seq = inject_seq
        self.in_packets: list[dict[str, Any]] = []
        self.out_packets: list[dict[str, Any]] = []
        self._proc: subprocess.Popen[str] | None = None
        self._reader: threading.Thread | None = None

    def start(self) -> None:
        cmd = [
            "sudo", "python3", "-u", str(self.helper_path),
            "--central-iface", "bb_h_c",
            "--actzone-iface", "bb_h_z",
            "--otherzone-iface", "bb_h_o",
            "--fault", self.fault_kind,
        ]
        if self.inject_seq is not None and self.fault_kind != "none":
            cmd.extend(["--inject-seq", str(self.inject_seq)])
        self._proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        assert self._proc.stdout is not None
        ready_line = self._proc.stdout.readline()
        assert "bb.ready" in ready_line, f"backbone_switch_helper failed to start: {ready_line!r}"

        def _consume() -> None:
            assert self._proc is not None and self._proc.stdout is not None
            for line in self._proc.stdout:
                line = line.strip()
                if not line:
                    continue
                ev = json.loads(line)
                kind = ev.get("event")
                if kind == "bb.in":
                    self.in_packets.append(ev)
                elif kind == "bb.out":
                    self.out_packets.append(ev)

        self._reader = threading.Thread(target=_consume, daemon=True)
        self._reader.start()

    def close(self) -> str:
        err_text = ""
        if self._proc is not None:
            sh(["sudo", "kill", "-TERM", str(self._proc.pid)], check=False, capture=True)
            try:
                self._proc.wait(timeout=3.0)
            except subprocess.TimeoutExpired:
                sh(["sudo", "kill", "-KILL", str(self._proc.pid)], check=False, capture=True)
                self._proc.wait(timeout=2.0)
            if self._proc.stderr is not None:
                err_text = self._proc.stderr.read()
        if self._reader is not None:
            self._reader.join(timeout=2.0)
        sh(["sudo", "ip", "link", "set", "bb_h_z", "up"], check=False, capture=True)
        return err_text


def start_other_zone_monitor(pid_o: int, max_duration_s: float = 15.0) -> subprocess.Popen[str]:
    """Passive monitor inside eeOtherZoneController netns listening on 10.77.0.30:17220 and canfd_other."""
    code = f"""
import json, select, signal, socket, struct, sys, time
stop = False
def _h(sig, frame):
    global stop
    stop = True
signal.signal(signal.SIGTERM, _h)
signal.signal(signal.SIGINT, _h)
CAN_RAW, SOL_CAN_RAW, CAN_RAW_FD_FRAMES = 1, 101, 5
udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
udp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
udp.bind(("10.77.0.30", 17220))
udp.setblocking(False)
can = socket.socket(socket.AF_CAN, socket.SOCK_RAW, CAN_RAW)
can.setsockopt(SOL_CAN_RAW, CAN_RAW_FD_FRAMES, 1)
can.bind(("canfd_other",))
can.setblocking(False)
sys.stderr.write("OTHER_READY\\n")
sys.stderr.flush()
liveness = 0
act_udp = 0
act_can = 0
t_end = time.monotonic() + {max_duration_s:.2f}
while not stop and time.monotonic() < t_end:
    r, _, _ = select.select([udp, can], [], [], 0.02)
    for s in r:
        if s is udp:
            pkt, _ = udp.recvfrom(256)
            if len(pkt) == 44 and pkt[0] == 0x82 and struct.unpack(">I", pkt[16:20])[0] == 0x123:
                act_udp += 1
        elif s is can:
            frame = can.recv(72)
            cid = struct.unpack("=I", frame[:4])[0]
            if cid == 0x7FF:
                liveness += 1
            elif cid == 0x123:
                act_can += 1
out = {{"livenessSeen": liveness, "actuationUdpFrames": act_udp, "actuationCanFrames": act_can, "actuationFrames": act_udp + act_can}}
sys.stdout.write(json.dumps(out) + "\\n")
sys.stdout.flush()
"""
    proc = subprocess.Popen(
        ["sudo", "nsenter", "-n", "-t", str(pid_o), "--", "python3", "-u", "-c", code],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert proc.stderr is not None
    ready = proc.stderr.readline()
    assert "OTHER_READY" in ready, f"other_zone_monitor failed to start: {ready!r}"
    return proc


def send_other_zone_liveness(pid_o: int) -> None:
    code = (
        "import socket, struct; "
        "s = socket.socket(socket.AF_CAN, socket.SOCK_RAW, 1); "
        "s.setsockopt(101, 5, 1); s.bind(('canfd_other',)); "
        "s.send(struct.pack('=IBBBB64s', 0x7FF, 4, 1, 0, 0, b'LIVE'.ljust(64, b'\\x00')))"
    )
    sh(["sudo", "nsenter", "-n", "-t", str(pid_o), "--", "python3", "-c", code], check=True)


def prespawn_container_exec(container: str, argv: list[str]) -> subprocess.Popen[str]:
    """Pre-spawn podman exec so the shell waits inside the container, eliminating spawn jitter."""
    exec_line = "exec " + " ".join(shlex.quote(a) for a in argv)
    script = f"echo PRESPAWN_READY >&2; read -r _; {exec_line}"
    proc = subprocess.Popen(
        ["podman", "exec", "-i", container, "bash", "-c", script],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert proc.stderr is not None
    line = proc.stderr.readline()
    assert "PRESPAWN_READY" in line, f"prespawn in {container} failed: {line!r}"
    return proc


def run_single_case(
    spec: CampaignRunSpec,
    *,
    run_index: int,
    total_runs: int,
    pids: dict[str, int],
    s1_cmds: list[dict[str, Any]],
    exec_commit: str,
    git_diff_sha256: str,
    config_digests: dict[str, str],
    generated_runtime_digests: dict[str, str],
    binary_digests: dict[str, str],
    runs_dir: Path,
    helper_path: Path,
    stream_rel_in_session: str,
) -> dict[str, Any]:
    run_dir = runs_dir / spec.run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    print(
        f"\n=== [{run_index:02d}/{total_runs}] {spec.run_id} route={spec.route} "
        f"scenario={spec.scenario_id} ({spec.scenario_enum}) fault={spec.fault_kind} "
        f"target={spec.target_link} ===",
        flush=True,
    )

    sh(
        ["podman", "exec", CONTAINERS["central"], "bash", "-c", "rm -rf /tmp/mw_com_lola /dev/shm/lola* && mkdir -p /tmp/mw_com_lola"],
        check=True,
    )
    for iface in ("bb_h_c", "bb_h_z", "bb_h_o"):
        sh(["sudo", "ip", "link", "set", iface, "up"], check=True)
    for iface in ("tap_z_in", "tap_z_out", "tap_d_in", "tap_d_out"):
        sh(["sudo", "ip", "link", "set", iface, "mtu", "72", "up"], check=True)

    bb_fault = spec.fault_kind if spec.target_link == "eeEthernetBackbone" else "none"
    zone_fault = spec.fault_kind if spec.target_link == "eeActuationZoneCANFDBus" else "none"
    direct_fault = spec.fault_kind if spec.target_link == "eeDirectCANFDLink" else "none"

    bb_switch = BackboneSwitchController(
        helper_path=helper_path,
        fault_kind=bb_fault,
        inject_seq=spec.inject_after_seq if bb_fault != "none" else None,
    )
    zone_relay = CanFdLinkRelay(
        link_name="eeActuationZoneCANFDBus",
        in_iface="tap_z_in",
        out_iface="tap_z_out",
        fault_kind=zone_fault,
        inject_seq=spec.inject_after_seq if zone_fault != "none" else None,
    )
    direct_relay = CanFdLinkRelay(
        link_name="eeDirectCANFDLink",
        in_iface="tap_d_in",
        out_iface="tap_d_out",
        fault_kind=direct_fault,
        inject_seq=spec.inject_after_seq if direct_fault != "none" else None,
    )
    bb_switch.start()
    zone_relay.start()
    direct_relay.start()

    other_proc = start_other_zone_monitor(pids["otherzone"], max_duration_s=15.0)

    zone_build_hex = binary_digests["ee_zone_gw"][:16]
    act_build_hex = binary_digests["ee_actuation_ecu"][:16]
    topo_cfg_hex = config_digests[TOPOLOGY_MODEL_KEY][:16]

    T0 = s1_cmds[0]["issueSimS"]
    run_duration_s = (spec.command_count - 1) * 0.100 + 0.100  # 5.000 s (REQ-EE-009)
    run_end_sim_s = T0 + run_duration_s

    replayer_log = run_dir / "replayer.jsonl"
    central_log = run_dir / "central.jsonl"
    zone_log = run_dir / "zone_gw.jsonl"
    act_log = run_dir / "actuation.jsonl"
    for p in (replayer_log, central_log, zone_log, act_log):
        if p.exists():
            p.unlink()

    # 1. Start ee_zone_gw first and wait for zone_gw.ready
    zone_proc = subprocess.Popen(
        [
            "podman", "exec", CONTAINERS["actzone"],
            "/ee-bin/ee_zone_gw",
            "--bind-ip", "10.77.0.20",
            "--bind-port", "17220",
            "--central-ip", "10.77.0.10",
            "--central-port", "17221",
            "--zone-can", "canfd_zone",
            "--build-hex", zone_build_hex,
            "--config-hex", topo_cfg_hex,
            "--duration-ms", "15000",
            "--log", f"/ee-session/runs/{spec.run_id}/zone_gw.jsonl",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    z_deadline = time.monotonic() + 5.0
    while time.monotonic() < z_deadline:
        if zone_log.exists() and "zone_gw.ready" in zone_log.read_text(encoding="utf-8", errors="ignore"):
            break
        time.sleep(0.005)
    assert zone_log.exists() and "zone_gw.ready" in zone_log.read_text(encoding="utf-8", errors="ignore"), f"{spec.run_id}: zone_gw not ready"

    # 2. Start ee_s1_replayer with 2500 ms warmup and record exact t_offered_mono
    warmup_ms = 2500
    replayer_proc = subprocess.Popen(
        [
            "podman", "exec", CONTAINERS["central"],
            "/ee-bin/ee_s1_replayer",
            "--manifest", "/ee-cfg/mw_com_config_replayer.json",
            "--stream", f"/ee-session/{stream_rel_in_session}",
            "--log", f"/ee-session/runs/{spec.run_id}/replayer.jsonl",
            "--count", str(spec.command_count),
            "--period-ms", "100",
            "--warmup-ms", str(warmup_ms),
            "--linger-ms", "100",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    t_offered_mono: float | None = None
    wait_deadline = time.monotonic() + 8.0
    while time.monotonic() < wait_deadline:
        if replayer_log.exists() and "replayer.offered" in replayer_log.read_text(encoding="utf-8", errors="ignore"):
            t_offered_mono = time.monotonic()
            break
        time.sleep(0.001)
    assert t_offered_mono is not None, f"{spec.run_id}: replayer never offered S-CORE service"

    t_first_send_mono = t_offered_mono + (warmup_ms / 1000.0)
    act_pre_lead_s = 0.175
    act_start_sim_s = T0 - 0.164
    act_duration_ms = 5170
    run_nonce = 2000 + run_index

    external_settings = {
        "route": spec.route,
        "commandCount": spec.command_count,
        "periodMs": 100,
        "warmupMs": warmup_ms,
        "runNonce": run_nonce,
        "zoneBuildPrefixArg": zone_build_hex,
        "actuationBuildPrefixArg": act_build_hex,
        "configPrefixArg": topo_cfg_hex,
    }

    # 3. Pre-spawn bash wrappers inside act and central containers (eliminating podman exec jitter)
    act_proc = prespawn_container_exec(
        CONTAINERS["act"],
        [
            "/ee-bin/ee_actuation_ecu",
            "--zone-can", "canfd_zone",
            "--direct-can", "canfd_direct",
            "--build-hex", act_build_hex,
            "--config-hex", topo_cfg_hex,
            "--run-start-sim-s", f"{act_start_sim_s:.6f}",
            "--duration-ms", str(act_duration_ms),
            "--log", f"/ee-session/runs/{spec.run_id}/actuation.jsonl",
        ],
    )
    central_proc = prespawn_container_exec(
        CONTAINERS["central"],
        [
            "/ee-bin/ee_central_net",
            "--manifest", "/ee-cfg/mw_com_config_central_net.json",
            "--route", spec.route,
            "--bind-ip", "10.77.0.10",
            "--bind-port", "17221",
            "--zone-ip", "10.77.0.20",
            "--zone-port", "17220",
            "--direct-can", "canfd_direct",
            "--commit", exec_commit,
            "--nonce", str(run_nonce),
            "--expect", str(spec.command_count),
            "--timeout-ms", "12000",
            "--log", f"/ee-session/runs/{spec.run_id}/central.jsonl",
        ],
    )

    send_other_zone_liveness(pids["otherzone"])

    # 4. Sleep until exact release instant (t_first_send_mono - 0.175s)
    release_mono = t_first_send_mono - act_pre_lead_s
    rem = release_mono - time.monotonic()
    if rem > 0.005:
        time.sleep(rem - 0.002)
    while time.monotonic() < release_mono:
        pass

    assert act_proc.stdin is not None
    act_proc.stdin.write("go\n")
    act_proc.stdin.flush()
    act_proc.stdin.close()
    act_proc.stdin = None

    t_act_ready_mono: float | None = None
    act_ready_deadline = time.monotonic() + 0.5
    while time.monotonic() < act_ready_deadline:
        if act_log.exists() and "actuation_ecu.ready" in act_log.read_text(encoding="utf-8", errors="ignore"):
            t_act_ready_mono = time.monotonic()
            break
        time.sleep(0.0005)
    assert t_act_ready_mono is not None, f"{spec.run_id}: actuation_ecu never printed ready"

    assert central_proc.stdin is not None
    central_proc.stdin.write("go\n")
    central_proc.stdin.flush()
    central_proc.stdin.close()
    central_proc.stdin = None

    identity_ready_mono: float | None = None
    id_deadline = time.monotonic() + 4.0
    while time.monotonic() < id_deadline:
        if central_log.exists() and "central.identity_ready" in central_log.read_text(encoding="utf-8", errors="ignore"):
            identity_ready_mono = time.monotonic()
            break
        time.sleep(0.001)

    _, replayer_err = replayer_proc.communicate(timeout=20)
    _, central_err = central_proc.communicate(timeout=20)
    _, act_err = act_proc.communicate(timeout=20)

    sh(["podman", "exec", CONTAINERS["actzone"], "pkill", "-TERM", "-x", "ee_zone_gw"], check=False, capture=True)
    _, zone_err = zone_proc.communicate(timeout=10)

    sh(["sudo", "kill", "-TERM", str(other_proc.pid)], check=False, capture=True)
    other_out, other_err = other_proc.communicate(timeout=10)

    time.sleep(0.05)
    bb_err = bb_switch.close()
    zone_relay.close()
    direct_relay.close()

    for name, text in (
        ("replayer.stderr", replayer_err),
        ("central.stderr", central_err),
        ("zone_gw.stderr", zone_err),
        ("actuation.stderr", act_err),
        ("other_zone.stderr", other_err),
        ("backbone_switch.stderr", bb_err),
    ):
        (run_dir / name).write_text(text or "", encoding="utf-8")

    other_mon = json.loads(other_out.strip())
    (run_dir / "other_zone_monitor.json").write_text(json.dumps(other_mon, indent=2) + "\n", encoding="utf-8")

    def mono_to_sim_s(t_mono: float) -> float:
        return act_start_sim_s + (t_mono - t_act_ready_mono)

    central_events = [json.loads(ln) for ln in central_log.read_text(encoding="utf-8").splitlines() if ln.strip()]
    act_events = [json.loads(ln) for ln in act_log.read_text(encoding="utf-8").splitlines() if ln.strip()]
    zone_events = [json.loads(ln) for ln in zone_log.read_text(encoding="utf-8").splitlines() if ln.strip()]
    replayer_events = [json.loads(ln) for ln in replayer_log.read_text(encoding="utf-8").splitlines() if ln.strip()]

    id_ready_ev = next((e for e in central_events if e.get("event") == "central.identity_ready"), None)
    central_cmds = [e for e in central_events if e.get("event") == "central.command"]
    act_rx_evs = [e for e in act_events if e.get("event") == "actuation.rx"]
    act_out_evs = [e for e in act_events if e.get("event") == "out.motion_setpoint"]
    zone_done_ev = next((e for e in zone_events if e.get("event") == "zone_gw.done"), {})
    act_done_ev = next((e for e in act_events if e.get("event") == "actuation_ecu.done"), {})

    bb_in_by_seq: dict[int, dict[str, Any]] = {}
    for pkt in bb_switch.in_packets:
        if pkt["seq"] not in bb_in_by_seq:
            bb_in_by_seq[pkt["seq"]] = pkt

    bb_out_queues: dict[int, deque[dict[str, Any]]] = defaultdict(deque)
    for pkt in bb_switch.out_packets:
        bb_out_queues[int(pkt["seq"])].append(pkt)

    zone_in_queues: dict[int, deque[dict[str, Any]]] = defaultdict(deque)
    for fr in zone_relay.in_frames:
        zone_in_queues[int(fr["seq"])].append(fr)

    direct_in_by_seq: dict[int, dict[str, Any]] = {}
    for fr in direct_relay.in_frames:
        if fr["seq"] not in direct_in_by_seq:
            direct_in_by_seq[fr["seq"]] = fr

    s1_by_seq = {c["seq"]: c for c in s1_cmds}
    score_ingress: list[dict[str, Any]] = []
    judged = True
    judged_reasons: list[str] = []

    for ce in central_cmds:
        seq = int(ce["seq"])
        src_cmd = s1_by_seq[seq]
        if spec.route == "zoneControllerRoute" and seq in bb_in_by_seq:
            take_sim_s = mono_to_sim_s(bb_in_by_seq[seq]["mono"])
        elif spec.route == "directLinkRoute" and seq in direct_in_by_seq:
            take_sim_s = mono_to_sim_s(direct_in_by_seq[seq]["mono"])
        else:
            judged = False
            judged_reasons.append(f"seq={seq} missing egress wire capture")
            take_sim_s = src_cmd["issueSimS"]
        score_share_ms = (take_sim_s - src_cmd["issueSimS"]) * 1000.0
        if score_share_ms < -1e-5 or score_share_ms > 50.0:
            judged = False
            judged_reasons.append(f"seq={seq} S-CORE share {score_share_ms:.2f}ms outside [0,50]ms")
        score_ingress.append(
            {
                "seq": seq,
                "source": "eclipseSCORE",
                "issueSimS": src_cmd["issueSimS"],
                "takeSimS": round(take_sim_s, 6),
                "rawHex": src_cmd["rawHex"],
                "checkValue": src_cmd["checkValue"],
                "crcOk": True,
            }
        )

    if len(score_ingress) != spec.command_count:
        judged = False
        judged_reasons.append(f"expected {spec.command_count} S-CORE commands, took {len(score_ingress)}")
    if replayer_proc.returncode != 0 or central_proc.returncode != 0 or act_proc.returncode != 0:
        judged = False
        judged_reasons.append(
            f"nonzero exit rc: replayer={replayer_proc.returncode} central={central_proc.returncode} act={act_proc.returncode}"
        )

    wire_delivered = zone_relay.out_frames if spec.route == "zoneControllerRoute" else direct_relay.out_frames
    wire_queues: dict[int, deque[dict[str, Any]]] = defaultdict(deque)
    for wf in wire_delivered:
        wire_queues[int(wf["seq"])].append(wf)

    actuation_ingress: list[dict[str, Any]] = []
    for rx_ev in act_rx_evs:
        seq = int(rx_ev["seq"])
        wire_fr = wire_queues[seq].popleft() if wire_queues[seq] else None
        if wire_fr is None:
            judged = False
            judged_reasons.append(f"actuation.rx seq={seq} had no matching wire egress frame")
            raw_hex = s1_by_seq[seq]["rawHex"]
        else:
            raw_hex = wire_fr["rawHex"]
        parsed = parse_cmd24(bytes.fromhex(raw_hex))
        actuation_ingress.append(
            {
                "seq": seq,
                "ingress": rx_ev["ingress"],
                "arrivalSimS": float(rx_ev["sim_s"]),
                "valid": bool(rx_ev["accepted"]),
                "reason": rx_ev["reason"],
                "acceleration": parsed["acceleration"],
                "steeringAngle": parsed["steeringAngle"],
                "issueSimS": parsed["issueSimS"],
                "checkValue": parsed["checkValue"],
                "crcOk": parsed["crcOk"],
                "rawHex": raw_hex,
            }
        )

    actuation_outputs: list[dict[str, Any]] = []
    pre_first_valid_outputs = 0
    seen_valid = False
    for out_ev in act_out_evs:
        if out_ev["mode"] == "valid_command":
            seen_valid = True
        elif not seen_valid:
            pre_first_valid_outputs += 1
        actuation_outputs.append(
            {
                "mode": out_ev["mode"],
                "simS": float(out_ev["sim_s"]),
                "seq": int(out_ev["seq"]),
                "acceleration": float(out_ev["acceleration"]),
                "steeringAngle": float(out_ev["steeringAngle"]),
            }
        )

    # Element forward counts (ingress into each active link, plus wireSummary recording both ingress and egress)
    element_forwards = {
        "eeCentralComputer": sum(1 for e in central_cmds if e.get("forwarded")),
        "eeEthernetBackbone": len(bb_switch.in_packets),
        "eeActuationZoneController": int(zone_done_ev.get("forwarded", 0)),
        "eeActuationZoneCANFDBus": len(zone_relay.in_frames),
        "eeDirectCANFDLink": len(direct_relay.in_frames),
        "eeActuationECU": len(act_rx_evs),
        "eeOtherZoneController": int(other_mon.get("actuationUdpFrames", 0)),
        "eeOtherZoneCANFDBus": int(other_mon.get("actuationCanFrames", 0)),
    }

    # Transit detection-parts trace (VC-EE-007):
    # - eeCentralComputer compares S-CORE ingress vs backbone/direct egress.
    # - eeActuationZoneController compares backbone egress (entering zone controller,
    #   including corrupted frames when targetLink == eeEthernetBackbone) vs zone CAN egress!
    transit_traces: list[dict[str, Any]] = []
    for src in score_ingress:
        seq = src["seq"]
        in_det = {
            "issueSimS": src["issueSimS"],
            "seq": seq,
            "checkValue": src["checkValue"],
            "crcOk": True,
        }
        if spec.route == "zoneControllerRoute":
            if seq in bb_in_by_seq:
                pkt = bb_in_by_seq[seq]
                transit_traces.append(
                    {
                        "element": "eeCentralComputer",
                        "seq": seq,
                        "inDetectionParts": in_det,
                        "outDetectionParts": {
                            "issueSimS": pkt["issueSimS"],
                            "seq": pkt["seq"],
                            "checkValue": pkt["checkValue"],
                            "crcOk": bool(pkt["crcOk"]),
                        },
                    }
                )
        else:
            if seq in direct_in_by_seq:
                dfr = direct_in_by_seq[seq]
                transit_traces.append(
                    {
                        "element": "eeCentralComputer",
                        "seq": seq,
                        "inDetectionParts": in_det,
                        "outDetectionParts": {
                            "issueSimS": dfr["issueSimS"],
                            "seq": dfr["seq"],
                            "checkValue": dfr["checkValue"],
                            "crcOk": bool(dfr["crcOk"]),
                        },
                    }
                )

    if spec.route == "zoneControllerRoute":
        for seq in sorted(bb_out_queues):
            while bb_out_queues[seq] and zone_in_queues[seq]:
                b_out = bb_out_queues[seq].popleft()
                z_in = zone_in_queues[seq].popleft()
                transit_traces.append(
                    {
                        "element": "eeActuationZoneController",
                        "seq": seq,
                        "inDetectionParts": {
                            "issueSimS": b_out["issueSimS"],
                            "seq": b_out["seq"],
                            "checkValue": b_out["checkValue"],
                            "crcOk": bool(b_out["crcOk"]),
                        },
                        "outDetectionParts": {
                            "issueSimS": z_in["issueSimS"],
                            "seq": z_in["seq"],
                            "checkValue": z_in["checkValue"],
                            "crcOk": bool(z_in["crcOk"]),
                        },
                    }
                )

    if spec.fault_kind == "none":
        fault_affected: list[int] = []
    elif spec.fault_kind == "link_down":
        assert spec.inject_after_seq is not None
        fault_affected = list(range(spec.inject_after_seq + 1, spec.command_count + 1))
    else:
        assert spec.inject_after_seq is not None
        fault_affected = [spec.inject_after_seq + 1]

    recorded_sim_s = mono_to_sim_s(identity_ready_mono) if identity_ready_mono is not None else float("inf")
    startup_nodes: list[str] = []
    if id_ready_ev is not None:
        if id_ready_ev.get("zone_build") == zone_build_hex and id_ready_ev.get("zone_config") == topo_cfg_hex:
            startup_nodes.append("eeActuationZoneController")
        if id_ready_ev.get("actuation_build") == act_build_hex and id_ready_ev.get("actuation_config") == topo_cfg_hex:
            startup_nodes.append("eeActuationECU")

    wire_summary = {
        "backboneIn": len(bb_switch.in_packets),
        "backboneOut": len(bb_switch.out_packets),
        "zoneCanIn": len(zone_relay.in_frames),
        "zoneCanOut": len(zone_relay.out_frames),
        "directCanIn": len(direct_relay.in_frames),
        "directCanOut": len(direct_relay.out_frames),
        "identityCanFrames": zone_relay.identity_frames + direct_relay.identity_frames,
        "otherZoneMonitor": other_mon,
        "replayerEvents": len(replayer_events),
    }

    run_record: dict[str, Any] = {
        "runIdentity": spec.run_id,
        "route": spec.route,
        "scenarioId": spec.scenario_id,
        "scenario": spec.scenario_enum,
        "faultKind": spec.fault_kind,
        "targetLink": spec.target_link,
        "injectAfterSeq": spec.inject_after_seq,
        "judged": judged,
        "judgedReasons": judged_reasons,
        "processExitCodes": {
            "ee_s1_replayer": replayer_proc.returncode,
            "ee_central_net": central_proc.returncode,
            "ee_zone_gw": zone_proc.returncode,
            "ee_actuation_ecu": act_proc.returncode,
            "other_zone_monitor": other_proc.returncode,
        },
        "timingDiagnostics": {
            "actReadyToFirstSendMs": round((t_first_send_mono - t_act_ready_mono) * 1000.0, 2),
            "identityReadyToFirstSendMs": (
                round((t_first_send_mono - identity_ready_mono) * 1000.0, 2)
                if identity_ready_mono is not None
                else None
            ),
            "firstScoreShareMs": (
                round((score_ingress[0]["takeSimS"] - score_ingress[0]["issueSimS"]) * 1000.0, 2)
                if score_ingress
                else None
            ),
            "lastScoreShareMs": (
                round((score_ingress[-1]["takeSimS"] - score_ingress[-1]["issueSimS"]) * 1000.0, 2)
                if score_ingress
                else None
            ),
        },
        "networkIdentityRecord": {
            "commitSha": exec_commit,
            "gitDiffSha256": git_diff_sha256,
            "route": id_ready_ev.get("route") if id_ready_ev else None,
            "runNonce": id_ready_ev.get("nonce") if id_ready_ev else None,
            "recordedSimS": round(recorded_sim_s, 6),
            "zoneBuildPrefix": id_ready_ev.get("zone_build") if id_ready_ev else None,
            "zoneConfigPrefix": id_ready_ev.get("zone_config") if id_ready_ev else None,
            "actuationBuildPrefix": id_ready_ev.get("actuation_build") if id_ready_ev else None,
            "actuationConfigPrefix": id_ready_ev.get("actuation_config") if id_ready_ev else None,
            "startupReadbackNodes": startup_nodes,
            "configDigests": config_digests,
            "generatedRuntimeDigests": generated_runtime_digests,
            "binaryDigests": binary_digests,
            "externalSettings": external_settings,
            "reproducedByIndependentEngineer": False,
            "reproducedHashesMatch": False,
        },
        "observations": {
            "runStartSimS": round(T0, 6),
            "runEndSimS": round(run_end_sim_s, 6),
            "faultAffectedSeqs": fault_affected,
            "scoreIngress": score_ingress,
            "actuationIngress": actuation_ingress,
            "actuationOutputs": actuation_outputs,
            "preFirstValidOutputCount": pre_first_valid_outputs,
            "elementForwards": element_forwards,
            "wireSummary": wire_summary,
            "otherZoneMonitor": other_mon,
            "transitDetectionParts": transit_traces,
            "actuationSummary": act_done_ev,
            "zoneGatewaySummary": zone_done_ev,
        },
    }

    (run_dir / "run_record.json").write_text(json.dumps(run_record, indent=2) + "\n", encoding="utf-8")
    (run_dir / "wire_summary.json").write_text(json.dumps(wire_summary, indent=2) + "\n", encoding="utf-8")

    td = run_record["timingDiagnostics"]
    print(
        f"  RESULT: judged={judged} score_in={len(score_ingress)} act_rx={len(actuation_ingress)} "
        f"accepted={act_done_ev.get('accepted')} rejected={act_done_ev.get('rejected')} "
        f"stop={act_done_ev.get('stop_latched')} other_live={other_mon.get('livenessSeen')} "
        f"other_act={other_mon.get('actuationFrames')} "
        f"bb={wire_summary['backboneIn']}/{wire_summary['backboneOut']} "
        f"lead={td['actReadyToFirstSendMs']}ms id_lead={td['identityReadyToFirstSendMs']}ms "
        f"share=[{td['firstScoreShareMs']}..{td['lastScoreShareMs']}]ms",
        flush=True,
    )
    if judged_reasons:
        print(f"  JUDGED_ISSUES: {judged_reasons}", flush=True)
    return run_record


def run_live_campaign(
    *,
    session_id: str,
    session_dir: Path,
    repo_root: Path,
    bin_dir: Path,
    stream_bin: Path,
    s1_stream_sha256: str,
    command_count: int = 50,
    inject_after_seq: int = 10,
) -> int:
    """Execute the full 17-run Phase 5 Run set inside isolated rootless Podman containers."""
    bench_dir = repo_root / "implementation" / "ee-architecture-bench"
    generated_dir = session_dir / "generated"
    config_dir = generated_dir / "config"
    runs_dir = session_dir / "runs"
    log_dir = session_dir / "logs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)

    projector = load_sysml_projector(repo_root)
    projector.verify_sysml_projection(repo_root)
    generated_runtime_digests = projector.write_runtime_artifacts(generated_dir, repo_root)

    exec_commit, git_diff_sha256 = capture_git_identity(repo_root)
    exec_tree = subprocess.check_output(
        ["git", "-C", str(repo_root), "rev-parse", "HEAD^{tree}"], text=True
    ).strip()

    start_utc = subprocess.check_output(["date", "-u", "+%Y-%m-%dT%H:%M:%SZ"], text=True).strip()
    host_env = {
        "uname": subprocess.check_output(["uname", "-a"], text=True).strip(),
        "podman": subprocess.check_output(["podman", "--version"], text=True).strip(),
        "vxedge": subprocess.check_output(["vxedge", "--version"], text=True).strip(),
        "python": sys.version,
    }
    (log_dir / "host_env.json").write_text(json.dumps(host_env, indent=2) + "\n", encoding="utf-8")

    s1_cmds = load_s1_commands(stream_bin, command_count)
    config_digests = collect_config_digests(repo_root)
    binary_digests = {
        name: sha256_file(bin_dir / name)
        for name in ("ee_s1_replayer", "ee_central_net", "ee_zone_gw", "ee_actuation_ecu")
    }
    specs = build_canonical_campaign(command_count=command_count, inject_after_seq=inject_after_seq)
    helper_path = bench_dir / "runner" / "backbone_switch_helper.py"
    stream_rel_in_session = str(stream_bin.resolve().relative_to(session_dir.resolve()))

    pids = setup_containers_and_base_network(
        bin_dir=bin_dir, config_dir=config_dir, session_dir=session_dir
    )
    records: list[dict[str, Any]] = []
    try:
        for idx, spec in enumerate(specs, start=1):
            rec = run_single_case(
                spec,
                run_index=idx,
                total_runs=len(specs),
                pids=pids,
                s1_cmds=s1_cmds,
                exec_commit=exec_commit,
                git_diff_sha256=git_diff_sha256,
                config_digests=config_digests,
                generated_runtime_digests=generated_runtime_digests,
                binary_digests=binary_digests,
                runs_dir=runs_dir,
                helper_path=helper_path,
                stream_rel_in_session=stream_rel_in_session,
            )
            records.append(rec)
    finally:
        teardown_containers()

    end_utc = subprocess.check_output(["date", "-u", "+%Y-%m-%dT%H:%M:%SZ"], text=True).strip()
    topology = projector.build_topology_dict(repo_root)

    prelim = evaluate_all_cases(inspection=None, topology=topology, runs=records, require_full_run_set=True)
    prelim_summary = {
        cid: {
            "requirementId": res.requirement_id,
            "outcome": res.outcome.value,
            "verdict": res.verdict,
            "checkedRuns": res.checked_runs,
            "reasons": list(res.reasons),
        }
        for cid, res in prelim.items()
    }

    bundle = {
        "schema": "de4sdv.ee_campaign_records.v2",
        "sessionId": session_id,
        "increment": "INC-EE-001",
        "configurationIdentity": "EE-CONFIG-001",
        "executionCommit": exec_commit,
        "executionTree": exec_tree,
        "gitDiffSha256": git_diff_sha256,
        "startUtc": start_utc,
        "endUtc": end_utc,
        "s1StreamSha256": s1_stream_sha256,
        "configDigests": config_digests,
        "generatedRuntimeDigests": generated_runtime_digests,
        "binaryDigests": binary_digests,
        "runCount": len(records),
        "preliminaryHostVerdicts": prelim_summary,
        "runs": records,
    }
    out_path = session_dir / "campaign_records.json"
    out_path.write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")

    print("\n=== PRELIMINARY HOST VERDICTS (before independent VC-EE-001/007/010 audit) ===", flush=True)
    for cid, info in prelim_summary.items():
        print(f"  {cid} ({info['requirementId']}): {info['verdict']} ({info['outcome']}) -> {info['reasons']}", flush=True)
    print(f"\nWrote {out_path} ({len(records)} runs)", flush=True)
    return 0
