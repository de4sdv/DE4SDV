"""Unit tests for pure-Python SOME/IP Notification and SOME/IP-SD wire primitives."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

SESSION_ROOT = Path(__file__).resolve().parent.parent
if str(SESSION_ROOT) not in sys.path:
    sys.path.insert(0, str(SESSION_ROOT))

import someip_sd as sd  # noqa: E402


def test_someip_notification_roundtrip_and_session_wrap() -> None:
    assert sd.next_session_id(0) == 1
    assert sd.next_session_id(65534) == 65535
    assert sd.next_session_id(65535) == 1

    raw = sd.build_someip_notification(0x4DF2, 0x8001, b"\x01\x02\x03\x04", session_id=7)
    pkt, rem = sd.parse_someip_packet(raw + b"tail")
    assert rem == b"tail"
    assert pkt.service_id == 0x4DF2
    assert pkt.method_id == 0x8001
    assert pkt.session_id == 7
    assert pkt.protocol_version == 0x01
    assert pkt.interface_version == 0x01
    assert pkt.message_type == sd.MSG_TYPE_NOTIFICATION
    assert pkt.return_code == 0x00
    assert pkt.payload == b"\x01\x02\x03\x04"


def test_offer_service_sd_encodes_both_hmi_services_with_tcp_endpoints() -> None:
    dgram = sd.build_offer_service_sd(
        [
            sd.ServiceOffer(0x4DF2, 0x0001, 30512, ttl=3),
            sd.ServiceOffer(0x4DF3, 0x0001, 30513, ttl=3),
        ],
        provider_ip="192.168.98.1",
        session_id=1,
    )
    entries = sd.parse_sd_message(dgram)
    assert len(entries) == 2
    assert entries[0].entry_type == sd.SD_ENTRY_OFFER_SERVICE
    assert entries[0].service_id == 0x4DF2
    assert entries[0].endpoints == (("192.168.98.1", sd.IPPROTO_TCP, 30512),)
    assert entries[1].service_id == 0x4DF3
    assert entries[1].endpoints == (("192.168.98.1", sd.IPPROTO_TCP, 30513),)


def test_subscribe_and_ack_roundtrip() -> None:
    sub = sd.build_subscribe_eventgroup_sd(
        0x4DF3, 0x0001, 0x0001, "192.168.98.3", 41000, session_id=2, counter=3
    )
    sub_entries = sd.parse_sd_message(sub)
    assert len(sub_entries) == 1
    assert sub_entries[0].entry_type == sd.SD_ENTRY_SUBSCRIBE_EVENTGROUP
    assert sub_entries[0].eventgroup_id == 0x0001
    assert sub_entries[0].counter == 3
    assert sub_entries[0].endpoints == (("192.168.98.3", sd.IPPROTO_TCP, 41000),)

    ack = sd.build_subscribe_eventgroup_ack_sd(0x4DF3, 0x0001, 0x0001, session_id=3, counter=3)
    ack_entries = sd.parse_sd_message(ack)
    assert len(ack_entries) == 1
    assert ack_entries[0].entry_type == sd.SD_ENTRY_SUBSCRIBE_EVENTGROUP_ACK
    assert ack_entries[0].service_id == 0x4DF3
    assert ack_entries[0].eventgroup_id == 0x0001
    assert ack_entries[0].counter == 3


def test_parse_rejects_truncated_and_non_sd_packets() -> None:
    with pytest.raises(sd.SomeipWireError):
        sd.parse_someip_packet(b"\x00" * 10)
    non_sd = sd.build_someip_notification(0x4DF2, 0x8001, b"\x00" * 16, session_id=1)
    with pytest.raises(sd.SomeipWireError):
        sd.parse_sd_message(non_sd)
