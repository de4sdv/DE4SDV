#!/usr/bin/env python3
"""Inline System 2 Layer-2 Ethernet fault injector & wire-tap for eeTimedEthernetBackbone.

Placed strictly on the actuation-zone switch leg inside the dedicated switch
namespace during ``SC-EE-012`` Ethernet backbone fault runs so the shared
10 Mbps ``tc htb`` egress shaper stays kernel-native.

Enables ``PACKET_AUXDATA`` on raw ``AF_PACKET`` sockets so Linux ``veth``
hardware-offloaded IEEE 802.1Q VLAN 100 / PCP 6 tags are reconstructed from
``tpacket_auxdata`` and preserved verbatim in both directions, and zeroes IPv4
UDP checksums in both directions so ``CHECKSUM_PARTIAL`` frames and deliberate
corruption bit-flips never trigger silent kernel drops (R15).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import select
import signal
import socket
import struct
import subprocess
import sys
import time
from typing import Any

_RUNNER_DIR = Path(__file__).resolve().parent
if str(_RUNNER_DIR.parent) not in sys.path:
    sys.path.insert(0, str(_RUNNER_DIR.parent))

from runner.wire_faults import (  # noqa: E402
    CMD_CAN_ID,
    FifoWireFaultInjector,
    corrupt_eth_ieee1722_frame,
    parse_vlan_ipv4_udp_ieee1722,
    zero_ipv4_udp_checksum,
)

PACKET_OUTGOING = getattr(socket, "PACKET_OUTGOING", 4)
SOL_PACKET = 263
PACKET_AUXDATA = 8
TP_STATUS_VLAN_VALID = 1 << 4       # 0x10
TP_STATUS_VLAN_TPID_VALID = 1 << 6  # 0x40
# Linux struct tpacket_auxdata: uint32 tp_status, uint32 tp_len, uint32 tp_snaplen,
# uint16 tp_mac, uint16 tp_net, uint16 tp_vlan_tci, uint16 tp_vlan_tpid (20 bytes)
TPACKET_AUXDATA_FMT = "=IIIHHHH"
TPACKET_AUXDATA_SIZE = struct.calcsize(TPACKET_AUXDATA_FMT)


def reinsert_vlan_from_auxdata(raw_frame: bytes, ancdata: list[tuple[int, int, bytes]]) -> bytes:
    """Re-insert an HW-offloaded IEEE 802.1Q tag from ``PACKET_AUXDATA`` into ``raw_frame``."""
    if len(raw_frame) < 14:
        return raw_frame
    for cmsg_level, cmsg_type, cmsg_data in ancdata:
        if cmsg_level == SOL_PACKET and cmsg_type == PACKET_AUXDATA and len(cmsg_data) >= TPACKET_AUXDATA_SIZE:
            tp_status, _tp_len, _tp_snap, _tp_mac, _tp_net, vlan_tci, vlan_tpid = struct.unpack(
                TPACKET_AUXDATA_FMT, cmsg_data[:TPACKET_AUXDATA_SIZE]
            )
            if (tp_status & TP_STATUS_VLAN_VALID) or vlan_tci != 0:
                tpid = vlan_tpid if (tp_status & TP_STATUS_VLAN_TPID_VALID and vlan_tpid != 0) else 0x8100
                # Avoid double-tagging if already inline.
                existing_et = struct.unpack("!H", raw_frame[12:14])[0]
                if existing_et != tpid:
                    tag = struct.pack("!HH", tpid, vlan_tci)
                    return raw_frame[:12] + tag + raw_frame[12:]
    return raw_frame


def prepare_egress_frame(raw_frame: bytes) -> bytes:
    """Prepare a relayed L2 Ethernet frame (preserving VLAN tag, zeroing IPv4 UDP checksum)."""
    return zero_ipv4_udp_checksum(raw_frame)


def _open_l2_raw(iface: str) -> socket.socket:
    sock = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.ntohs(0x0003))
    sock.setsockopt(SOL_PACKET, PACKET_AUXDATA, 1)
    sock.bind((iface, 0))
    sock.setblocking(False)
    return sock


def _recv_l2_with_vlan(sock: socket.socket) -> tuple[bytes, Any] | None:
    try:
        raw, ancdata, _flags, addr = sock.recvmsg(2048, 256)
    except OSError:
        return None
    if len(addr) >= 3 and addr[2] == PACKET_OUTGOING:
        return None
    if len(raw) < 14:
        return None
    return reinsert_vlan_from_auxdata(raw, ancdata), addr


def _emit(event: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(event) + "\n")
    sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--side-a", required=True, help="Bridge-side veth interface")
    parser.add_argument("--side-b", required=True, help="Actuation-zone-side veth interface")
    parser.add_argument("--fault", default="none")
    parser.add_argument("--trigger-seq", type=int, default=None)
    parser.add_argument("--delay-ms", type=int, default=300)
    parser.add_argument("--link-down-iface", default=None, help="Backbone interface to cut on link_down")
    args = parser.parse_args(argv)

    stop = False

    def _on_stop(_sig: int, _frame: Any) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGTERM, _on_stop)
    signal.signal(signal.SIGINT, _on_stop)

    sock_a = _open_l2_raw(args.side_a)
    sock_b = _open_l2_raw(args.side_b)
    injector = FifoWireFaultInjector(
        fault_kind=args.fault,
        trigger_seq=args.trigger_seq if args.fault != "none" else None,
        delay_ms=args.delay_ms,
    )

    def _send_frame(dst_sock: socket.socket, raw_frame: bytes, note: str | None = None) -> None:
        wire = prepare_egress_frame(raw_frame)
        try:
            dst_sock.send(wire)
            ts = time.monotonic()
        except OSError:
            return
        if note is not None:
            parsed = parse_vlan_ipv4_udp_ieee1722(wire)
            if parsed is not None and parsed["canId"] == CMD_CAN_ID:
                _emit({"event": "bb.out", "mono": ts, "note": note, **parsed["cmd"]})

    _emit({"event": "bb.ready", "sideA": args.side_a, "sideB": args.side_b, "fault": args.fault, "triggerSeq": args.trigger_seq})

    try:
        while not stop:
            now = time.monotonic()
            for pending_frame, note, _seq in injector.drain_ready(now):
                _send_frame(sock_b, pending_frame, note=note)

            deadline = injector.next_deadline_s()
            timeout = 0.005 if deadline is None else max(0.0, min(0.002, deadline - time.monotonic()))
            try:
                readable, _, _ = select.select([sock_a, sock_b], [], [], timeout)
            except OSError:
                break

            now = time.monotonic()
            for pending_frame, note, _seq in injector.drain_ready(now):
                _send_frame(sock_b, pending_frame, note=note)

            for s in readable:
                got = _recv_l2_with_vlan(s)
                if got is None:
                    continue
                raw, _addr = got
                ts = time.monotonic()

                if s is sock_a:
                    parsed = parse_vlan_ipv4_udp_ieee1722(raw)
                    if (
                        parsed is not None
                        and parsed["canId"] == CMD_CAN_ID
                        and parsed["srcIp"] == "10.78.0.10"
                        and parsed["dstIp"] == "10.78.0.20"
                        and parsed["dport"] == 17220
                    ):
                        cmd = parsed["cmd"]
                        _emit({"event": "bb.in", "mono": ts, **cmd})
                        was_triggered = injector.triggered
                        sends, down_now = injector.on_command_frame(
                            seq=cmd["seq"],
                            frame=raw,
                            now_s=ts,
                            corrupt_fn=corrupt_eth_ieee1722_frame,
                        )
                        if injector.triggered and not was_triggered:
                            _emit({"event": "bb.fault_triggered", "mono": ts, "fault": args.fault, "seq": cmd["seq"]})
                        for out_frame, note, _seq in sends:
                            _send_frame(sock_b, out_frame, note=note)
                        if down_now and args.link_down_iface:
                            subprocess.run(
                                ["ip", "link", "set", args.link_down_iface, "down"],
                                check=False,
                                capture_output=True,
                            )
                            _emit({"event": "bb.link_down", "mono": time.monotonic(), "iface": args.link_down_iface})
                        continue
                    _send_frame(sock_b, raw)
                else:
                    # Reverse leg (actuation zone -> central): preserve VLAN tag AND zero UDP checksum (R15).
                    _send_frame(sock_a, raw)
    finally:
        sock_a.close()
        sock_b.close()
        _emit({"event": "bb.done", "affectedSeqs": list(injector.affected_seqs)})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
