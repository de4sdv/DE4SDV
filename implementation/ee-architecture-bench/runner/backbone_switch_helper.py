#!/usr/bin/env python3
"""Privileged Layer-2 Ethernet switch and single-link fault injector for eeEthernetBackbone.

Bridges the host-side veth peers of the central computer (bb_h_c), actuation zone
controller (bb_h_z), and other zone controller (bb_h_o) using raw AF_PACKET sockets:
- Standard L2 MAC learning + ARP broadcast forwarding (ignoring PACKET_OUTGOING to
  prevent self-echo loops).
- Zeroes IPv4 UDP checksums (RFC 768) when relaying UDP packets so veth TX checksum
  offload or deliberate System 2 corruption bit-flips never cause silent kernel drops
  before reaching ee_zone_gw.
- Passively logs every central->actzone IEEE 1722 ACF_CAN 0x123 command on ingress
  (``bb.in``) and egress (``bb.out``) with host CLOCK_MONOTONIC timestamps.
- Injects deterministic single-link faults on eeEthernetBackbone via FifoLinkFaultInjector
  ONLY when ``--fault`` != ``none`` (SC-EE-003 / SC-EE-004).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import select
import signal
import socket
import subprocess
import sys
import time
from typing import Any

# Allow running directly as a script under sudo python3.
_RUNNER_DIR = Path(__file__).resolve().parent
if str(_RUNNER_DIR.parent) not in sys.path:
    sys.path.insert(0, str(_RUNNER_DIR.parent))

from runner.wire_faults import (  # noqa: E402
    CMD_CAN_ID,
    FifoLinkFaultInjector,
    corrupt_eth_ieee1722_frame,
    parse_ipv4_udp_ieee1722_frame,
    zero_ipv4_udp_checksum,
)

BROADCAST_MAC = b"\xff\xff\xff\xff\xff\xff"
PACKET_OUTGOING = getattr(socket, "PACKET_OUTGOING", 4)


def _open_l2_raw(iface: str) -> socket.socket:
    sock = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.ntohs(0x0003))
    sock.bind((iface, 0))
    sock.setblocking(False)
    return sock


def _emit(event: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(event) + "\n")
    sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--central-iface", default="bb_h_c")
    parser.add_argument("--actzone-iface", default="bb_h_z")
    parser.add_argument("--otherzone-iface", default="bb_h_o")
    parser.add_argument("--fault", default="none")
    parser.add_argument("--inject-seq", type=int, default=None)
    args = parser.parse_args(argv)

    stop = False

    def _on_stop(_sig: int, _frame: Any) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGTERM, _on_stop)
    signal.signal(signal.SIGINT, _on_stop)

    ifaces = {
        "central": args.central_iface,
        "actzone": args.actzone_iface,
        "otherzone": args.otherzone_iface,
    }
    socks = {role: _open_l2_raw(name) for role, name in ifaces.items()}
    sock_to_role = {s: role for role, s in socks.items()}
    mac_table: dict[bytes, str] = {}

    injector = FifoLinkFaultInjector(
        fault_kind=args.fault,
        inject_seq=args.inject_seq if args.fault != "none" else None,
    )

    def _send_eth(dst_role: str, frame: bytes, *, log_out_note: str | None = None) -> None:
        if dst_role == "actzone" and injector.link_down and log_out_note != "pre_link_down":
            return
        wire = zero_ipv4_udp_checksum(frame)
        try:
            socks[dst_role].send(wire)
            ts = time.monotonic()
        except OSError:
            return
        if log_out_note is not None:
            parsed = parse_ipv4_udp_ieee1722_frame(wire)
            if parsed is not None and parsed["canId"] == CMD_CAN_ID:
                cmd = parsed["cmd"]
                _emit(
                    {
                        "event": "bb.out",
                        "mono": ts,
                        "note": log_out_note,
                        "srcIp": parsed["srcIp"],
                        "dstIp": parsed["dstIp"],
                        "dport": parsed["dport"],
                        **cmd,
                    }
                )

    def _trigger_backbone_down() -> None:
        # Physically bring down the actzone side of eeEthernetBackbone while leaving
        # central's veth up so ee_central_net completes cleanly.
        subprocess.run(
            ["ip", "link", "set", ifaces["actzone"], "down"],
            check=False,
            capture_output=True,
        )
        _emit({"event": "bb.link_down", "mono": time.monotonic(), "iface": ifaces["actzone"]})

    _emit({"event": "bb.ready", "ifaces": ifaces, "fault": args.fault, "injectSeq": args.inject_seq})

    all_socks = list(socks.values())
    try:
        while not stop:
            now = time.monotonic()
            for pending_frame, note in injector.drain_ready(now):
                _send_eth("actzone", pending_frame, log_out_note=note)

            deadline = injector.next_deadline_s()
            timeout = 0.005 if deadline is None else max(0.0, min(0.002, deadline - time.monotonic()))
            try:
                readable, _, _ = select.select(all_socks, [], [], timeout)
            except OSError:
                break

            now = time.monotonic()
            for pending_frame, note in injector.drain_ready(now):
                _send_eth("actzone", pending_frame, log_out_note=note)

            for s in readable:
                src_role = sock_to_role[s]
                try:
                    raw, addr = s.recvfrom(2048)
                except OSError:
                    continue
                # Never re-inject frames we transmitted ourselves.
                if len(addr) >= 3 and addr[2] == PACKET_OUTGOING:
                    continue
                if len(raw) < 14:
                    continue
                ts = time.monotonic()
                dst_mac = raw[0:6]
                src_mac = raw[6:12]
                mac_table[src_mac] = src_role

                # Intercept central->actzone IEEE 1722 0x123 driving commands for capture + fault injection.
                parsed = parse_ipv4_udp_ieee1722_frame(raw)
                if (
                    src_role == "central"
                    and parsed is not None
                    and parsed["canId"] == CMD_CAN_ID
                    and parsed["srcIp"] == "10.77.0.10"
                    and parsed["dstIp"] == "10.77.0.20"
                    and parsed["dport"] == 17220
                ):
                    cmd = parsed["cmd"]
                    _emit(
                        {
                            "event": "bb.in",
                            "mono": ts,
                            "srcIp": parsed["srcIp"],
                            "dstIp": parsed["dstIp"],
                            "dport": parsed["dport"],
                            **cmd,
                        }
                    )
                    sends, down_now = injector.on_command_frame(
                        seq=cmd["seq"],
                        frame=raw,
                        now_s=ts,
                        corrupt_fn=corrupt_eth_ieee1722_frame,
                    )
                    for out_frame, note in sends:
                        _send_eth("actzone", out_frame, log_out_note=note)
                    if down_now:
                        _trigger_backbone_down()
                    continue

                # Standard L2 forwarding for ARP, startup identity (0x701/0x702/0x703), etc.
                if dst_mac == BROADCAST_MAC or dst_mac not in mac_table:
                    for dst_role in socks:
                        if dst_role != src_role:
                            _send_eth(dst_role, raw)
                else:
                    dst_role = mac_table[dst_mac]
                    if dst_role != src_role:
                        _send_eth(dst_role, raw)
    finally:
        for s in all_socks:
            try:
                s.close()
            except OSError:
                pass
        # Always restore actzone backbone interface UP cleanly for the next run.
        subprocess.run(
            ["ip", "link", "set", ifaces["actzone"], "up"],
            check=False,
            capture_output=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
