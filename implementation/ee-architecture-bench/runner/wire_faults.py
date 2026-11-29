"""Pure wire-frame inspection, deterministic fault injection, and FIFO link-hold logic.

Used by the live container campaign harness on both the Layer-2 Ethernet backbone
switch (eeEthernetBackbone) and the SocketCAN FD wire-tap relays
(eeActuationZoneCANFDBus, eeDirectCANFDLink). Keeping this module OS-independent
allows deterministic offline unit testing of every fault mode (including FIFO
queueing on delay_300ms and IPv4/UDP checksum handling on backbone corruption).
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import socket
import struct
from typing import Any
import zlib

CMD_CAN_ID = 0x123
ID_QUERY_CAN_ID = 0x701
ID_RESP_ZONE_CAN_ID = 0x702
ID_RESP_ACT_CAN_ID = 0x703
IEEE1722_NTSCF_SUBTYPE = 0x82
IEEE1722_ACF_CAN_PACKET_SIZE = 44


def parse_cmd24(raw: bytes) -> dict[str, Any]:
    """Decode the 24-byte little-endian DrivingCommandEventPayload wire frame."""
    if len(raw) != 24:
        raise ValueError(f"Expected 24-byte command payload, got {len(raw)}")
    acc, steer, issue_s, seq, chk = struct.unpack("<ffdII", raw)
    calc = zlib.crc32(raw[:20]) & 0xFFFFFFFF
    return {
        "acceleration": float(acc),
        "steeringAngle": float(steer),
        "issueSimS": float(issue_s),
        "seq": int(seq),
        "checkValue": int(chk),
        "crcOk": bool(calc == chk),
        "rawHex": raw.hex(),
    }


def corrupt_cmd24_payload(payload: bytes) -> bytes:
    """Flip LSB of byte 0 (acceleration) -> invalidates IEEE 802.3 CRC32 while preserving seq."""
    if len(payload) != 24:
        raise ValueError(f"Expected 24-byte command payload, got {len(payload)}")
    bad = bytearray(payload)
    bad[0] ^= 0x01
    return bytes(bad)


def zero_ipv4_udp_checksum(eth_frame: bytes) -> bytes:
    """Set IPv4 UDP checksum field to 0x0000 (RFC 768 optional checksum) on UDP frames.

    Avoids kernel drops from veth TX checksum offloading or deliberate System 2
    payload bit-flips inside IEEE 1722 ACF_CAN UDP datagrams while leaving the
    end-to-end driving-command CRC32 intact (or deliberately broken on corruption).
    """
    if len(eth_frame) < 14 + 20 + 8 or eth_frame[12:14] != b"\x08\x00":
        return eth_frame
    ihl = (eth_frame[14] & 0x0F) * 4
    if ihl < 20 or len(eth_frame) < 14 + ihl + 8:
        return eth_frame
    if eth_frame[14 + 9] != 17:  # IPPROTO_UDP
        return eth_frame
    out = bytearray(eth_frame)
    udp_off = 14 + ihl
    out[udp_off + 6] = 0x00
    out[udp_off + 7] = 0x00
    return bytes(out)


def parse_ipv4_udp_ieee1722_frame(eth_frame: bytes) -> dict[str, Any] | None:
    """Parse an Ethernet/IPv4/UDP/IEEE 1722 ACF_CAN frame carrying a 24-byte CAN FD payload."""
    if len(eth_frame) < 14 + 20 + 8 + IEEE1722_ACF_CAN_PACKET_SIZE:
        return None
    if eth_frame[12:14] != b"\x08\x00":
        return None
    ip_hdr = eth_frame[14:]
    ihl = (ip_hdr[0] & 0x0F) * 4
    if ihl < 20 or len(ip_hdr) < ihl + 8 + IEEE1722_ACF_CAN_PACKET_SIZE:
        return None
    if ip_hdr[9] != 17:
        return None
    src_ip = socket.inet_ntoa(ip_hdr[12:16])
    dst_ip = socket.inet_ntoa(ip_hdr[16:20])
    sport, dport, ulen, _ = struct.unpack(">HHHH", ip_hdr[ihl : ihl + 8])
    if ulen != 8 + IEEE1722_ACF_CAN_PACKET_SIZE:
        return None
    udp_payload_off = 14 + ihl + 8
    payload = eth_frame[udp_payload_off : udp_payload_off + IEEE1722_ACF_CAN_PACKET_SIZE]
    if len(payload) != IEEE1722_ACF_CAN_PACKET_SIZE or payload[0] != IEEE1722_NTSCF_SUBTYPE:
        return None
    can_id = struct.unpack(">I", payload[16:20])[0]
    cmd_off = udp_payload_off + 20
    cmd_bytes = eth_frame[cmd_off : cmd_off + 24]
    out: dict[str, Any] = {
        "srcIp": src_ip,
        "dstIp": dst_ip,
        "sport": int(sport),
        "dport": int(dport),
        "canId": int(can_id),
        "cmdOffset": cmd_off,
        "cmdBytes": cmd_bytes,
    }
    if can_id == CMD_CAN_ID:
        out["cmd"] = parse_cmd24(cmd_bytes)
    return out


def corrupt_eth_ieee1722_frame(eth_frame: bytes) -> bytes:
    """Flip 1 bit in the 24-byte driving-command payload inside an Ethernet/UDP/IEEE 1722 frame."""
    parsed = parse_ipv4_udp_ieee1722_frame(eth_frame)
    if parsed is None or parsed["canId"] != CMD_CAN_ID:
        raise ValueError("Frame is not an Ethernet/IPv4/UDP IEEE 1722 driving-command packet")
    off = int(parsed["cmdOffset"])
    out = bytearray(eth_frame)
    out[off : off + 24] = corrupt_cmd24_payload(bytes(out[off : off + 24]))
    return zero_ipv4_udp_checksum(bytes(out))


@dataclass
class PendingFrame:
    release_s: float
    frame: bytes
    note: str


class FifoLinkFaultInjector:
    """Deterministic single-link fault state machine with strict FIFO queueing on delay_300ms.

    Phase 5 ``Fault`` rule: when a link delays one driving command by 300 ms,
    subsequent commands wait behind the held command in FIFO order rather than
    overtaking it out of order.
    """

    def __init__(
        self,
        *,
        fault_kind: str,
        inject_seq: int | None,
        delay_s: float = 0.300,
        dup_delay_s: float = 0.005,
    ) -> None:
        self.fault_kind = fault_kind
        self.inject_seq = inject_seq
        self.delay_s = delay_s
        self.dup_delay_s = dup_delay_s
        self.link_down = False
        self.link_down_time_s: float | None = None
        self._fifo_hold_until_s: float | None = None
        self._queue: deque[PendingFrame] = deque()

    def on_command_frame(
        self,
        *,
        seq: int,
        frame: bytes,
        now_s: float,
        corrupt_fn: Any,
    ) -> tuple[list[tuple[bytes, str]], bool]:
        """Process one incoming driving-command frame.

        Returns ``(immediate_sends, trigger_link_down_now)``.
        Any delayed or duplicate frames are queued and returned by ``drain_ready(now_s)``.
        """
        immediate: list[tuple[bytes, str]] = []
        trigger_down = False

        if self.link_down:
            return immediate, False

        # Flush any already-due queued frames before handling the new arrival.
        immediate.extend(self.drain_ready(now_s))

        if self.fault_kind == "none" or self.inject_seq is None:
            immediate.append((frame, "nominal"))
            return immediate, False

        if self.fault_kind == "link_down":
            if seq <= self.inject_seq:
                immediate.append((frame, "pre_link_down"))
                if seq == self.inject_seq:
                    self.link_down = True
                    self.link_down_time_s = now_s
                    trigger_down = True
            return immediate, trigger_down

        # If a FIFO hold is active (delay_300ms), subsequent commands wait behind
        # the held command in strict FIFO arrival order (Phase 5 Fault term).
        if self._fifo_hold_until_s is not None and now_s < self._fifo_hold_until_s:
            self._queue.append(PendingFrame(self._fifo_hold_until_s, frame, "fifo_queued_behind_delay"))
            return immediate, False

        target_seq = self.inject_seq + 1
        if seq != target_seq:
            immediate.append((frame, "unaffected"))
            return immediate, False

        if self.fault_kind == "loss":
            return immediate, False

        if self.fault_kind == "delay_300ms":
            self._fifo_hold_until_s = now_s + self.delay_s
            self._queue.append(PendingFrame(self._fifo_hold_until_s, frame, "delayed_300ms"))
            return immediate, False

        if self.fault_kind == "repetition":
            immediate.append((frame, "repetition_orig"))
            self._queue.append(PendingFrame(now_s + self.dup_delay_s, frame, "repetition_dup"))
            return immediate, False

        if self.fault_kind == "corruption":
            immediate.append((corrupt_fn(frame), "corrupted_1bit"))
            return immediate, False

        raise ValueError(f"Unsupported fault_kind: {self.fault_kind!r}")

    def drain_ready(self, now_s: float) -> list[tuple[bytes, str]]:
        """Release all queued frames whose release timestamp has arrived, in strict FIFO order."""
        if self.link_down:
            self._queue.clear()
            return []
        ready: list[tuple[bytes, str]] = []
        while self._queue and self._queue[0].release_s <= now_s + 1e-9:
            item = self._queue.popleft()
            ready.append((item.frame, item.note))
        if self._fifo_hold_until_s is not None and now_s + 1e-9 >= self._fifo_hold_until_s and not self._queue:
            self._fifo_hold_until_s = None
        return ready

    def next_deadline_s(self) -> float | None:
        if not self._queue or self.link_down:
            return None
        return self._queue[0].release_s
