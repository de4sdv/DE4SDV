"""System 2 wire-level fault injection helpers for INC-EE-002 (SC-EE-012 & SC-EE-011).

All faults act strictly outside System 1 on the link under test (or via the
separated System 2 clock-offset test control in SC-EE-011):
  - ``loss``: drop one driving command frame on the target link
  - ``delay_300ms``: hold one driving command frame and subsequent in-order
    frames on the target link for 300 ms (FIFO in-order delay)
  - ``repetition``: emit one duplicate of the target driving command frame
  - ``corruption``: flip payload bits of one driving command frame (leaving
    transit elements to carry it unchanged per REQ-EE-020 so the actuation ECU
    rejects it on check-value mismatch)
  - ``link_down``: bring the target link down for the remainder of the run
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import socket
import struct
import zlib
from typing import Any, Callable, Iterable

from runner.campaign_schedule import (
    CLOCK_MINUS_150,
    CLOCK_PLUS_150,
    CLOCK_SYNC,
    FAULT_KINDS,
    TimedCampaignRunSpec,
)

IEEE1722_PACKET_SIZE = 44
IEEE1722_CAN_PAYLOAD_OFFSET = 20
CANFD_DRIVING_COMMAND_LEN = 24
CMD_CAN_ID = 0x123


@dataclass(frozen=True)
class WireFaultAction:
    kind: str
    target_link: str
    trigger_seq: int
    delay_ms: int = 0
    corrupt_byte_offset: int = 4  # flips steeringAngle byte while leaving checkValue intact


def fault_action_for_run(spec: TimedCampaignRunSpec) -> WireFaultAction | None:
    """Return the System 2 wire fault action for ``spec`` (or ``None`` if fault-free)."""
    if spec.fault_kind == "none":
        return None
    if spec.fault_kind not in FAULT_KINDS:
        raise ValueError(f"Unsupported fault_kind: {spec.fault_kind!r}")
    return WireFaultAction(
        kind=spec.fault_kind,
        target_link=spec.target_link,
        trigger_seq=spec.inject_after_seq,
        delay_ms=spec.delay_fault_ms,
    )


def parse_cmd24(payload24: bytes) -> dict[str, Any]:
    """Decode a 24-byte driving command payload and check its IEEE 802.3 CRC-32."""
    if len(payload24) != CANFD_DRIVING_COMMAND_LEN:
        raise ValueError(f"Expected 24-byte driving command payload, got {len(payload24)}")
    accel, steer, issue_s, seq, check_val = struct.unpack("<ffdII", payload24)
    expected = zlib.crc32(payload24[:20]) & 0xFFFFFFFF
    return {
        "acceleration": float(accel),
        "steeringAngle": float(steer),
        "issueSimS": float(issue_s),
        "seq": int(seq),
        "checkValue": int(check_val),
        "crcOk": expected == check_val,
    }


def corrupt_can_payload(payload24: bytes, byte_offset: int = 4) -> bytes:
    """Flip bits in one byte of a 24-byte driving command without recomputing check value."""
    if len(payload24) != CANFD_DRIVING_COMMAND_LEN:
        raise ValueError(f"Expected 24-byte driving command payload, got {len(payload24)}")
    if not (0 <= byte_offset < 20):
        raise ValueError(f"byte_offset must target non-CRC payload bytes [0..19], got {byte_offset}")
    buf = bytearray(payload24)
    buf[byte_offset] ^= 0xFF
    return bytes(buf)


def corrupt_ieee1722_packet(packet44: bytes, payload_byte_offset: int = 4) -> bytes:
    """Flip bits in the embedded 24-byte CAN FD driving command inside a 44-byte IEEE 1722 frame."""
    if len(packet44) != IEEE1722_PACKET_SIZE:
        raise ValueError(f"Expected 44-byte IEEE 1722 ACF_CAN packet, got {len(packet44)}")
    payload = packet44[IEEE1722_CAN_PAYLOAD_OFFSET : IEEE1722_CAN_PAYLOAD_OFFSET + CANFD_DRIVING_COMMAND_LEN]
    corrupted = corrupt_can_payload(payload, payload_byte_offset)
    return packet44[:IEEE1722_CAN_PAYLOAD_OFFSET] + corrupted


def _ip_header_offset(eth_frame: bytes) -> tuple[int, int] | None:
    """Return ``(l3_offset, ethertype)`` handling optional single IEEE 802.1Q VLAN tag."""
    if len(eth_frame) < 14:
        return None
    ethertype = struct.unpack("!H", eth_frame[12:14])[0]
    offset = 14
    if ethertype == 0x8100:
        if len(eth_frame) < 18:
            return None
        ethertype = struct.unpack("!H", eth_frame[16:18])[0]
        offset = 18
    return offset, ethertype


def zero_ipv4_udp_checksum(eth_frame: bytes) -> bytes:
    """Zero IPv4 UDP checksum (RFC 768) across plain or 802.1Q-tagged Ethernet frames."""
    parsed = _ip_header_offset(eth_frame)
    if parsed is None:
        return eth_frame
    l3_off, ethertype = parsed
    if ethertype != 0x0800 or len(eth_frame) < l3_off + 20:
        return eth_frame
    ihl = (eth_frame[l3_off] & 0x0F) * 4
    if eth_frame[l3_off + 9] != 17 or len(eth_frame) < l3_off + ihl + 8:
        return eth_frame
    buf = bytearray(eth_frame)
    buf[l3_off + ihl + 6] = 0
    buf[l3_off + ihl + 7] = 0
    return bytes(buf)


def parse_vlan_ipv4_udp_ieee1722(eth_frame: bytes) -> dict[str, Any] | None:
    """Parse an Ethernet (plain or 802.1Q VLAN) IPv4/UDP packet carrying a 44-byte IEEE 1722 ACF_CAN frame."""
    parsed = _ip_header_offset(eth_frame)
    if parsed is None:
        return None
    l3_off, ethertype = parsed
    if ethertype != 0x0800 or len(eth_frame) < l3_off + 20:
        return None
    ihl = (eth_frame[l3_off] & 0x0F) * 4
    if eth_frame[l3_off + 9] != 17 or len(eth_frame) < l3_off + ihl + 8 + IEEE1722_PACKET_SIZE:
        return None
    src_ip = socket.inet_ntoa(eth_frame[l3_off + 12 : l3_off + 16])
    dst_ip = socket.inet_ntoa(eth_frame[l3_off + 16 : l3_off + 20])
    udp_off = l3_off + ihl
    sport, dport, udp_len = struct.unpack("!HHH", eth_frame[udp_off : udp_off + 6])
    payload_off = udp_off + 8
    if udp_len < 8 + IEEE1722_PACKET_SIZE:
        return None
    ieee = eth_frame[payload_off : payload_off + IEEE1722_PACKET_SIZE]
    can_id = struct.unpack("!I", ieee[16:20])[0] & 0x1FFFFFFF
    cmd_bytes = ieee[IEEE1722_CAN_PAYLOAD_OFFSET : IEEE1722_CAN_PAYLOAD_OFFSET + CANFD_DRIVING_COMMAND_LEN]
    return {
        "srcIp": src_ip,
        "dstIp": dst_ip,
        "sport": sport,
        "dport": dport,
        "canId": can_id,
        "payloadOffset": payload_off,
        "cmd": parse_cmd24(cmd_bytes),
    }


def corrupt_eth_ieee1722_frame(eth_frame: bytes, payload_byte_offset: int = 4) -> bytes:
    """Corrupt the 24-byte driving command inside an Ethernet/VLAN IPv4 UDP IEEE 1722 frame."""
    info = parse_vlan_ipv4_udp_ieee1722(eth_frame)
    if info is None:
        return eth_frame
    off = int(info["payloadOffset"])
    bad_ieee = corrupt_ieee1722_packet(eth_frame[off : off + IEEE1722_PACKET_SIZE], payload_byte_offset)
    patched = eth_frame[:off] + bad_ieee + eth_frame[off + IEEE1722_PACKET_SIZE :]
    return zero_ipv4_udp_checksum(patched)


def extract_sequence_from_can_payload(payload24: bytes) -> int:
    """Read little-endian uint32 ``sequenceCount`` at byte offset 16 of a 24-byte command."""
    if len(payload24) != CANFD_DRIVING_COMMAND_LEN:
        raise ValueError(f"Expected 24-byte payload, got {len(payload24)}")
    return int(struct.unpack("<I", payload24[16:20])[0])


class FifoWireFaultInjector:
    """Deterministic System 2 single-link FIFO fault injector triggered on exact wire ``seq``."""

    def __init__(
        self,
        *,
        fault_kind: str,
        trigger_seq: int | None,
        delay_ms: int = 300,
    ) -> None:
        if fault_kind != "none" and fault_kind not in FAULT_KINDS:
            raise ValueError(f"Unsupported fault_kind: {fault_kind!r}")
        self.fault_kind = fault_kind
        self.trigger_seq = trigger_seq
        self.delay_s = delay_ms / 1000.0
        self.triggered = False
        self.link_down = False
        self.affected_seqs: list[int] = []
        self._queue: deque[tuple[float, bytes, str, int]] = deque()
        self._fifo_floor_s: float = 0.0

    def next_deadline_s(self) -> float | None:
        return self._queue[0][0] if self._queue else None

    def drain_ready(self, now_s: float) -> list[tuple[bytes, str, int]]:
        ready: list[tuple[bytes, str, int]] = []
        while self._queue and self._queue[0][0] <= now_s:
            _, frame, note, seq = self._queue.popleft()
            ready.append((frame, note, seq))
        return ready

    def on_command_frame(
        self,
        *,
        seq: int,
        frame: bytes,
        now_s: float,
        corrupt_fn: Callable[[bytes], bytes],
    ) -> tuple[list[tuple[bytes, str, int]], bool]:
        """Process one wire driving-command frame; returns ``(immediate_sends, link_down_now)``."""
        if self.link_down:
            if seq not in self.affected_seqs:
                self.affected_seqs.append(seq)
            return ([], False)

        if self.fault_kind == "none" or self.trigger_seq is None:
            return ([(frame, "normal", seq)], False)

        if not self.triggered and seq == self.trigger_seq:
            self.triggered = True
            self.affected_seqs.append(seq)
            if self.fault_kind == "loss":
                return ([], False)
            if self.fault_kind == "link_down":
                self.link_down = True
                return ([], True)
            if self.fault_kind == "corruption":
                return ([(corrupt_fn(frame), "corrupted", seq)], False)
            if self.fault_kind == "repetition":
                self._queue.append((now_s + 0.002, frame, "repeated_duplicate", seq))
                return ([(frame, "normal", seq)], False)
            if self.fault_kind == "delay_300ms":
                release_s = now_s + self.delay_s
                self._fifo_floor_s = release_s
                self._queue.append((release_s, frame, "delayed", seq))
                return ([], False)

        # In-order FIFO queueing behind a 300 ms delayed command (Phase 5 Fault:
        # waiting commands are unaffected even though their carriage delay increases).
        if self.fault_kind == "delay_300ms" and self._queue:
            release_s = max(now_s, self._fifo_floor_s + 0.001)
            self._fifo_floor_s = release_s
            self._queue.append((release_s, frame, "queued_behind_delay", seq))
            return ([], False)

        return ([(frame, "normal", seq)], False)


def apply_wire_fault_to_sequence(
    frames: Iterable[tuple[int, bytes, float]],
    action: WireFaultAction | None,
) -> list[tuple[int, bytes, float, bool]]:
    """Deterministic offline wire-fault transform over ``(seq, payload24, arrival_s)`` tuples."""
    result: list[tuple[int, bytes, float, bool]] = []
    link_cut = False
    fifo_floor_s = 0.0
    for seq, payload, arrival_s in frames:
        if link_cut:
            continue
        if action is None or seq < action.trigger_seq:
            result.append((seq, payload, arrival_s, False))
            continue

        if action.kind == "link_down":
            link_cut = True
            continue

        if seq == action.trigger_seq:
            if action.kind == "loss":
                continue
            if action.kind == "repetition":
                result.append((seq, payload, arrival_s, False))
                result.append((seq, payload, arrival_s + 0.001, True))
                continue
            if action.kind == "corruption":
                result.append((seq, corrupt_can_payload(payload, action.corrupt_byte_offset), arrival_s, True))
                continue
            if action.kind == "delay_300ms":
                delayed_s = arrival_s + action.delay_ms / 1000.0
                fifo_floor_s = delayed_s
                result.append((seq, payload, delayed_s, True))
                continue

        if action.kind == "delay_300ms" and fifo_floor_s > arrival_s:
            fifo_floor_s += 0.001
            result.append((seq, payload, fifo_floor_s, False))
        else:
            result.append((seq, payload, arrival_s, False))
    return result


def build_link_down_command(netns: str, iface: str) -> list[str]:
    """Return the deterministic ``ip netns exec ... ip link set <iface> down`` command."""
    if not netns or not iface:
        raise ValueError("netns and iface must be non-empty")
    return ["ip", "netns", "exec", netns, "ip", "link", "set", iface, "down"]


def clock_offset_cli_args(spec: TimedCampaignRunSpec) -> list[str]:
    """Return System 2 CLI flags for ``ee_timed_actuation_ecu`` in SC-EE-011."""
    if spec.clock_condition == CLOCK_SYNC:
        return []
    if spec.clock_condition not in (CLOCK_PLUS_150, CLOCK_MINUS_150):
        raise ValueError(f"Unsupported clock_condition: {spec.clock_condition!r}")
    return [
        "--inject-clock-offset-ms",
        f"{spec.clock_offset_ms:.1f}",
        "--inject-after-seq",
        str(spec.inject_after_seq),
    ]
