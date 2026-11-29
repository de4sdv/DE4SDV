#!/usr/bin/env python3
"""Pure-Python SOME/IP-SD and SOME/IP Notification wire primitives for INC-HMI-001.

Wire framing matches vsomeip 3.x and `score-broker-path-bench/src/de4sdv_broker_path_bench/sd.py`:
  - SOME/IP header (16 bytes, big-endian):
      service_id (u16), method_or_event_id (u16), length (u32 = 8 + len(payload)),
      client_id (u16), session_id (u16), protocol_version (u8 = 0x01),
      interface_version (u8 = 0x01), message_type (u8 = 0x02 NOTIFICATION),
      return_code (u8 = 0x00 OK).
  - SOME/IP-SD (`service=0xFFFF, method=0x8100`):
      flags (u8, 0xC0 = reboot + unicast), reserved (3 bytes),
      entries_length (u32), N * 16-byte entries,
      options_length (u32), options (IPv4 endpoint option type 0x04, len 0x0009, proto 0x06 TCP).
"""

from __future__ import annotations

import socket
import struct
from dataclasses import dataclass, field

SD_PORT = 30490
SD_MULTICAST = "224.0.0.0"
SD_SERVICE_ID = 0xFFFF
SD_METHOD_ID = 0x8100

PROTOCOL_VERSION = 0x01
INTERFACE_VERSION = 0x01
MSG_TYPE_NOTIFICATION = 0x02
RETURN_CODE_OK = 0x00

SD_ENTRY_FIND_SERVICE = 0x00
SD_ENTRY_OFFER_SERVICE = 0x01
SD_ENTRY_SUBSCRIBE_EVENTGROUP = 0x06
SD_ENTRY_SUBSCRIBE_EVENTGROUP_ACK = 0x07

SD_OPTION_IPV4_ENDPOINT = 0x04
IPPROTO_TCP = 0x06
IPPROTO_UDP = 0x11

SD_FLAG_REBOOT = 0x80
SD_FLAG_UNICAST = 0x40


class SomeipWireError(ValueError):
    """Raised on malformed SOME/IP or SOME/IP-SD packets."""


@dataclass(frozen=True)
class ServiceOffer:
    service_id: int
    instance_id: int
    port: int
    major_version: int = 1
    minor_version: int = 0
    ttl: int = 3
    protocol: int = IPPROTO_TCP


@dataclass(frozen=True)
class SomeipPacket:
    service_id: int
    method_id: int
    client_id: int
    session_id: int
    protocol_version: int
    interface_version: int
    message_type: int
    return_code: int
    payload: bytes


@dataclass(frozen=True)
class SdEntry:
    entry_type: int
    service_id: int
    instance_id: int
    major_version: int
    ttl: int
    eventgroup_id: int | None = None
    counter: int = 0
    minor_version: int = 0
    endpoints: tuple[tuple[str, int, int], ...] = field(default_factory=tuple)


def next_session_id(current: int) -> int:
    """SOME/IP session IDs run 1..65535 and wrap back to 1 (never 0 when active)."""
    nxt = (current + 1) & 0xFFFF
    return 1 if nxt == 0 else nxt


def build_someip_notification(
    service_id: int,
    event_id: int,
    payload: bytes,
    session_id: int,
    *,
    client_id: int = 0x0000,
    interface_version: int = INTERFACE_VERSION,
) -> bytes:
    if not (0 <= service_id <= 0xFFFF and 0 <= event_id <= 0xFFFF):
        raise SomeipWireError(f"service/event out of u16 range: {service_id:#x}/{event_id:#x}")
    if not (0 <= session_id <= 0xFFFF and 0 <= client_id <= 0xFFFF):
        raise SomeipWireError(f"client/session out of u16 range: {client_id:#x}/{session_id:#x}")
    length = 8 + len(payload)
    header = struct.pack(
        ">HHIHHBBBB",
        service_id,
        event_id,
        length,
        client_id,
        session_id,
        PROTOCOL_VERSION,
        interface_version,
        MSG_TYPE_NOTIFICATION,
        RETURN_CODE_OK,
    )
    return header + payload


def parse_someip_packet(buf: bytes) -> tuple[SomeipPacket, bytes]:
    """Parse one leading SOME/IP packet from `buf`, returning (packet, remainder)."""
    if len(buf) < 16:
        raise SomeipWireError(f"truncated SOME/IP header ({len(buf)} bytes)")
    (
        service_id,
        method_id,
        length,
        client_id,
        session_id,
        proto_ver,
        iface_ver,
        msg_type,
        ret_code,
    ) = struct.unpack(">HHIHHBBBB", buf[:16])
    if length < 8:
        raise SomeipWireError(f"invalid SOME/IP length {length} (< 8)")
    total = 8 + length
    if len(buf) < total:
        raise SomeipWireError(f"truncated SOME/IP body: need {total}, have {len(buf)}")
    pkt = SomeipPacket(
        service_id=service_id,
        method_id=method_id,
        client_id=client_id,
        session_id=session_id,
        protocol_version=proto_ver,
        interface_version=iface_ver,
        message_type=msg_type,
        return_code=ret_code,
        payload=buf[16:total],
    )
    return pkt, buf[total:]


def _ipv4_endpoint_option(ip_addr: str, protocol: int, port: int) -> bytes:
    try:
        ip_bytes = socket.inet_aton(ip_addr)
    except OSError as exc:
        raise SomeipWireError(f"invalid IPv4 address {ip_addr!r}") from exc
    if not 0 < port <= 0xFFFF:
        raise SomeipWireError(f"invalid port {port}")
    # Length = 9 (type + reserved + 4-byte IP + reserved + proto + 2-byte port minus 3-byte hdr)
    return struct.pack(">HBB4sBBH", 0x0009, SD_OPTION_IPV4_ENDPOINT, 0x00, ip_bytes, 0x00, protocol, port)


def build_offer_service_sd(
    offers: tuple[ServiceOffer, ...] | list[ServiceOffer],
    provider_ip: str,
    session_id: int,
    *,
    reboot: bool = True,
) -> bytes:
    """Build a SOME/IP-SD OfferService datagram advertising one or more services."""
    if not offers:
        raise SomeipWireError("at least one ServiceOffer is required")
    entries_parts: list[bytes] = []
    options_parts: list[bytes] = []
    for idx, offer in enumerate(offers):
        if not (0 <= offer.ttl <= 0xFFFFFF):
            raise SomeipWireError(f"TTL out of u24 range: {offer.ttl}")
        # Entry type 0x01: index1=idx, index2=0, num_opt_1=1 (0x10), num_opt_2=0
        ttl_bytes = offer.ttl.to_bytes(3, "big")
        entry = (
            struct.pack(">BBBBHHB", SD_ENTRY_OFFER_SERVICE, idx, 0, 0x10, offer.service_id, offer.instance_id, offer.major_version)
            + ttl_bytes
            + struct.pack(">I", offer.minor_version)
        )
        entries_parts.append(entry)
        options_parts.append(_ipv4_endpoint_option(provider_ip, offer.protocol, offer.port))

    entries_raw = b"".join(entries_parts)
    options_raw = b"".join(options_parts)
    flags = SD_FLAG_UNICAST | (SD_FLAG_REBOOT if reboot else 0)
    sd_payload = (
        struct.pack(">B3sI", flags, b"\x00\x00\x00", len(entries_raw))
        + entries_raw
        + struct.pack(">I", len(options_raw))
        + options_raw
    )
    return build_someip_notification(SD_SERVICE_ID, SD_METHOD_ID, sd_payload, session_id)


def build_subscribe_eventgroup_sd(
    service_id: int,
    instance_id: int,
    eventgroup_id: int,
    subscriber_ip: str,
    subscriber_port: int,
    session_id: int,
    *,
    major_version: int = 1,
    ttl: int = 3,
    counter: int = 0,
    protocol: int = IPPROTO_TCP,
    reboot: bool = True,
) -> bytes:
    """Build a SOME/IP-SD SubscribeEventgroup datagram (used by subscribers & tests)."""
    ttl_bytes = ttl.to_bytes(3, "big")
    entry = (
        struct.pack(">BBBBHHB", SD_ENTRY_SUBSCRIBE_EVENTGROUP, 0, 0, 0x10, service_id, instance_id, major_version)
        + ttl_bytes
        + struct.pack(">BBH", 0x00, counter & 0x0F, eventgroup_id)
    )
    opt = _ipv4_endpoint_option(subscriber_ip, protocol, subscriber_port)
    flags = SD_FLAG_UNICAST | (SD_FLAG_REBOOT if reboot else 0)
    sd_payload = (
        struct.pack(">B3sI", flags, b"\x00\x00\x00", len(entry))
        + entry
        + struct.pack(">I", len(opt))
        + opt
    )
    return build_someip_notification(SD_SERVICE_ID, SD_METHOD_ID, sd_payload, session_id)


def build_subscribe_eventgroup_ack_sd(
    service_id: int,
    instance_id: int,
    eventgroup_id: int,
    session_id: int,
    *,
    major_version: int = 1,
    ttl: int = 3,
    counter: int = 0,
    reboot: bool = True,
) -> bytes:
    """Build a SOME/IP-SD SubscribeEventgroupAck datagram (type 0x07)."""
    ttl_bytes = ttl.to_bytes(3, "big")
    entry = (
        struct.pack(">BBBBHHB", SD_ENTRY_SUBSCRIBE_EVENTGROUP_ACK, 0, 0, 0x00, service_id, instance_id, major_version)
        + ttl_bytes
        + struct.pack(">BBH", 0x00, counter & 0x0F, eventgroup_id)
    )
    flags = SD_FLAG_UNICAST | (SD_FLAG_REBOOT if reboot else 0)
    sd_payload = struct.pack(">B3sI", flags, b"\x00\x00\x00", len(entry)) + entry + struct.pack(">I", 0)
    return build_someip_notification(SD_SERVICE_ID, SD_METHOD_ID, sd_payload, session_id)


def parse_sd_message(raw: bytes) -> list[SdEntry]:
    """Decode all SD entries from one SOME/IP-SD UDP datagram."""
    pkt, rem = parse_someip_packet(raw)
    if rem:
        raise SomeipWireError(f"trailing {len(rem)} bytes in SOME/IP-SD datagram")
    if (pkt.service_id, pkt.method_id) != (SD_SERVICE_ID, SD_METHOD_ID):
        raise SomeipWireError(f"not a SOME/IP-SD packet: {pkt.service_id:#x}/{pkt.method_id:#x}")
    body = pkt.payload
    if len(body) < 12:
        raise SomeipWireError(f"truncated SOME/IP-SD payload ({len(body)} bytes)")
    entries_len = struct.unpack(">I", body[4:8])[0]
    if entries_len % 16 != 0 or 8 + entries_len + 4 > len(body):
        raise SomeipWireError(f"invalid SD entries_length {entries_len}")
    entries_raw = body[8:8 + entries_len]
    options_len = struct.unpack(">I", body[8 + entries_len:12 + entries_len])[0]
    options_raw = body[12 + entries_len:12 + entries_len + options_len]
    if len(options_raw) != options_len:
        raise SomeipWireError("truncated SD options block")

    parsed_opts: list[tuple[str, int, int] | None] = []
    pos = 0
    while pos + 3 <= len(options_raw):
        opt_len, opt_type = struct.unpack(">HB", options_raw[pos:pos + 3])
        opt_body = options_raw[pos + 3:pos + 3 + opt_len]
        if len(opt_body) != opt_len:
            raise SomeipWireError("truncated SD option")
        if opt_type == SD_OPTION_IPV4_ENDPOINT and opt_len == 9:
            addr = socket.inet_ntoa(opt_body[1:5])
            proto = opt_body[6]
            port = struct.unpack(">H", opt_body[7:9])[0]
            parsed_opts.append((addr, proto, port))
        else:
            parsed_opts.append(None)
        pos += 3 + opt_len

    out: list[SdEntry] = []
    for off in range(0, entries_len, 16):
        chunk = entries_raw[off:off + 16]
        etype, first_idx, second_idx, counts, svc, inst, major = struct.unpack(">BBBBHHB", chunk[:9])
        ttl = int.from_bytes(chunk[9:12], "big")
        eps: list[tuple[str, int, int]] = []
        for start, cnt in ((first_idx, counts >> 4), (second_idx, counts & 0x0F)):
            for i in range(start, start + cnt):
                if 0 <= i < len(parsed_opts) and parsed_opts[i] is not None:
                    eps.append(parsed_opts[i])  # type: ignore[arg-type]
        if etype in (SD_ENTRY_SUBSCRIBE_EVENTGROUP, SD_ENTRY_SUBSCRIBE_EVENTGROUP_ACK):
            counter = chunk[13] & 0x0F
            eg = struct.unpack(">H", chunk[14:16])[0]
            out.append(SdEntry(etype, svc, inst, major, ttl, eventgroup_id=eg, counter=counter, endpoints=tuple(eps)))
        else:
            minor = struct.unpack(">I", chunk[12:16])[0]
            out.append(SdEntry(etype, svc, inst, major, ttl, minor_version=minor, endpoints=tuple(eps)))
    return out
