"""Tests for the 17-run Phase 5 schedule, FIFO wire fault injector, Ethernet corruption, and runner."""

from __future__ import annotations

import json
from pathlib import Path
import socket
import struct
import zlib

import pytest

from runner.fault_schedule import CampaignRunSpec, ROUTE_FAULT_LINKS, build_canonical_campaign
from runner.run_ee_campaign import REQUIRED_CONFIG_FILES, build_campaign_plan, main
from runner.wire_faults import (
    CMD_CAN_ID,
    FifoLinkFaultInjector,
    corrupt_cmd24_payload,
    corrupt_eth_ieee1722_frame,
    parse_cmd24,
    parse_ipv4_udp_ieee1722_frame,
)


def _make_cmd24(seq: int, acc: float = -1.25, steer: float = 2.5, issue_s: float = 10.0) -> bytes:
    body = struct.pack("<ffdI", acc, steer, issue_s, seq)
    crc = zlib.crc32(body) & 0xFFFFFFFF
    return body + struct.pack("<I", crc)


def _make_eth_ipv4_udp_ieee1722(cmd24: bytes) -> bytes:
    eth = b"\x02\x00\x00\x00\x00\x02" + b"\x02\x00\x00\x00\x00\x01" + b"\x08\x00"
    ieee1722 = bytearray(44)
    ieee1722[0] = 0x82
    struct.pack_into(">I", ieee1722, 16, CMD_CAN_ID)
    ieee1722[20:44] = cmd24
    udp_len = 8 + len(ieee1722)
    udp = struct.pack(">HHHH", 17221, 17220, udp_len, 0xABCD)
    ip = bytearray(20)
    ip[0] = 0x45
    struct.pack_into(">H", ip, 2, 20 + udp_len)
    ip[9] = 17
    ip[12:16] = socket.inet_aton("10.77.0.10")
    ip[16:20] = socket.inet_aton("10.77.0.20")
    return eth + bytes(ip) + udp + bytes(ieee1722)


def test_canonical_campaign_covers_complete_17_run_phase5_run_set() -> None:
    runs = build_canonical_campaign(command_count=50, inject_after_seq=10)
    assert len(runs) == 17
    assert {r.route for r in runs} == {"zoneControllerRoute", "directLinkRoute"}
    assert {r.scenario_id for r in runs} == {"SC-EE-001", "SC-EE-002", "SC-EE-003", "SC-EE-004"}

    # Every active link on both routes gets all 4 SC-EE-003 faults + 1 SC-EE-004 link_down.
    for route, links in ROUTE_FAULT_LINKS.items():
        for link in links:
            sc003 = {r.fault_kind for r in runs if r.route == route and r.scenario_id == "SC-EE-003" and r.target_link == link}
            sc004 = {r.fault_kind for r in runs if r.route == route and r.scenario_id == "SC-EE-004" and r.target_link == link}
            assert sc003 == {"loss", "delay_300ms", "repetition", "corruption"}, (route, link)
            assert sc004 == {"link_down"}, (route, link)

    for r in runs:
        if r.fault_kind in ("none", "repetition"):
            assert not r.expects_stop_response
        else:
            assert r.expects_stop_response


def test_fault_schedule_rejects_invalid_injection_windows_and_cross_route_links() -> None:
    with pytest.raises(ValueError, match="first valid command"):
        CampaignRunSpec(
            run_id="bad_seq0",
            route="zoneControllerRoute",
            scenario_id="SC-EE-003",
            scenario_enum="commandFaultOnRoute",
            fault_kind="loss",
            target_link="eeActuationZoneCANFDBus",
            inject_after_seq=0,
            command_count=20,
        ).validate()

    with pytest.raises(ValueError, match="margin"):
        CampaignRunSpec(
            run_id="bad_margin",
            route="directLinkRoute",
            scenario_id="SC-EE-003",
            scenario_enum="commandFaultOnRoute",
            fault_kind="delay_300ms",
            target_link="eeDirectCANFDLink",
            inject_after_seq=16,
            command_count=20,
        ).validate()

    with pytest.raises(ValueError, match="does not belong"):
        CampaignRunSpec(
            run_id="bad_link",
            route="directLinkRoute",
            scenario_id="SC-EE-004",
            scenario_enum="linkDownOnRoute",
            fault_kind="link_down",
            target_link="eeActuationZoneCANFDBus",
            inject_after_seq=5,
            command_count=20,
        ).validate()


def test_fifo_delay_holds_subsequent_commands_in_strict_order() -> None:
    inj = FifoLinkFaultInjector(fault_kind="delay_300ms", inject_seq=10, delay_s=0.300)
    emitted: list[int] = []

    # seq 10 passes immediately.
    sends, down = inj.on_command_frame(seq=10, frame=_make_cmd24(10), now_s=1.000, corrupt_fn=corrupt_cmd24_payload)
    assert not down
    emitted.extend(parse_cmd24(f)["seq"] for f, _ in sends)
    assert emitted == [10]

    # seq 11 held at t=1.100 until t=1.400; seq 12 and 13 arrive while held and MUST wait behind seq 11!
    for seq, t in ((11, 1.100), (12, 1.200), (13, 1.300)):
        sends, down = inj.on_command_frame(seq=seq, frame=_make_cmd24(seq), now_s=t, corrupt_fn=corrupt_cmd24_payload)
        assert not down and sends == []

    # Before t=1.400 nothing releases; at t=1.400 FIFO drain releases 11, 12, 13 in strict order!
    assert inj.drain_ready(1.399) == []
    flushed = inj.drain_ready(1.400)
    emitted.extend(parse_cmd24(f)["seq"] for f, _ in flushed)
    assert emitted == [10, 11, 12, 13]

    # seq 14 at t=1.450 passes immediately in order.
    sends, _ = inj.on_command_frame(seq=14, frame=_make_cmd24(14), now_s=1.450, corrupt_fn=corrupt_cmd24_payload)
    emitted.extend(parse_cmd24(f)["seq"] for f, _ in sends)
    assert emitted == [10, 11, 12, 13, 14]


def test_eth_ieee1722_corruption_breaks_cmd_crc_preserves_seq_and_zeroes_udp_checksum() -> None:
    cmd = _make_cmd24(11)
    eth = _make_eth_ipv4_udp_ieee1722(cmd)
    parsed_ok = parse_ipv4_udp_ieee1722_frame(eth)
    assert parsed_ok is not None and parsed_ok["cmd"]["seq"] == 11 and parsed_ok["cmd"]["crcOk"]

    corrupted = corrupt_eth_ieee1722_frame(eth)
    # IPv4 UDP checksum at bytes 14+20+6..8 must be zeroed (RFC 768) so Linux delivers to ee_zone_gw.
    assert corrupted[14 + 20 + 6 : 14 + 20 + 8] == b"\x00\x00"
    parsed_bad = parse_ipv4_udp_ieee1722_frame(corrupted)
    assert parsed_bad is not None
    assert parsed_bad["cmd"]["seq"] == 11
    assert parsed_bad["cmd"]["checkValue"] == parsed_ok["cmd"]["checkValue"]
    assert not parsed_bad["cmd"]["crcOk"]


def test_fifo_injector_loss_repetition_and_link_down_semantics() -> None:
    # Link down delivers seq <= 10 (with pre_link_down) and cuts off seq >= 11.
    ld = FifoLinkFaultInjector(fault_kind="link_down", inject_seq=10)
    sends10, down10 = ld.on_command_frame(seq=10, frame=_make_cmd24(10), now_s=1.0, corrupt_fn=corrupt_cmd24_payload)
    assert down10 and len(sends10) == 1 and sends10[0][1] == "pre_link_down"
    sends11, down11 = ld.on_command_frame(seq=11, frame=_make_cmd24(11), now_s=1.1, corrupt_fn=corrupt_cmd24_payload)
    assert not down11 and sends11 == []

    # Repetition emits immediate original + 5 ms duplicate.
    rep = FifoLinkFaultInjector(fault_kind="repetition", inject_seq=10, dup_delay_s=0.005)
    sends, _ = rep.on_command_frame(seq=11, frame=_make_cmd24(11), now_s=1.1, corrupt_fn=corrupt_cmd24_payload)
    assert len(sends) == 1 and sends[0][1] == "repetition_orig"
    assert rep.drain_ready(1.104) == []
    dup = rep.drain_ready(1.105)
    assert len(dup) == 1 and dup[0][1] == "repetition_dup"


def test_campaign_runner_dry_run_emits_17_run_plan_with_authoritative_and_projected_digests(
    tmp_path: Path,
) -> None:
    out_plan = tmp_path / "plan.json"
    rc = main(["--dry-run", "--s1-sha256", "a" * 64, "--out-plan", str(out_plan)])
    assert rc == 0
    plan = json.loads(out_plan.read_text(encoding="utf-8"))
    assert plan["increment"] == "INC-EE-001"
    assert plan["configurationIdentity"] == "EE-CONFIG-001"
    assert plan["runCount"] == 17
    assert len(REQUIRED_CONFIG_FILES) == 7
    assert "implementation/ee-architecture-bench/contracts/include/de4sdv/ee_bench/driving_command.h" in REQUIRED_CONFIG_FILES
    assert "textual-notation-of-model/packages/features/ee/ee_architecture_verification_evidence.sysml" in REQUIRED_CONFIG_FILES
    assert "scripts/generate_ee_bench_artifacts.py" in REQUIRED_CONFIG_FILES
    assert set(plan["configDigests"]) == set(REQUIRED_CONFIG_FILES)
    assert len(plan["generatedRuntimeDigests"]) == 6
    assert "config/vxedge/vehicle.yaml" in plan["generatedRuntimeDigests"]
    assert plan["scoreOverlay"]["scoreCommunicationVersion"] == "0.6.0"

    # Without --dry-run or complete --live arguments, exits 2 (fail closed).
    assert main(["--s1-sha256", "a" * 64, "--out-plan", str(out_plan)]) == 2
    assert main(["--live", "--s1-sha256", "a" * 64]) == 2
    assert build_campaign_plan(s1_stream_sha256="a" * 64)["runCount"] == 17
