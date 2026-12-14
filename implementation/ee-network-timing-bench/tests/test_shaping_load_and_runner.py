"""Offline tests for shaping control, competing load, 24-run schedule, wire faults, and runner."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys

import pytest

from evaluators.evaluate_ee_timed_cases import compute_command_crc32
from evaluators.verdict_schema import REPO_ROOT
from runner.campaign_schedule import (
    CLOCK_MINUS_150,
    CLOCK_PLUS_150,
    CLOCK_SYNC,
    SHAPED,
    UNSHAPED,
    build_canonical_timed_campaign,
)
from runner.competing_load import (
    BACKGROUND_KIND_BURST,
    BACKGROUND_KIND_STEADY,
    compute_carriage_ratio,
    decode_background_header,
    encode_background_header,
    load_competing_load_profile,
)
from runner.live_timed_campaign import (
    assemble_run_record_from_logs,
    build_netns_topology_commands,
    build_node_launch_commands,
    load_s1_commands_by_seq,
    verify_independent_checkout_digests,
)
from runner.run_timed_campaign import build_timed_campaign_plan, collect_config_digests
from runner.shaping_control import (
    SHAPED_STRICT_PRIORITY,
    UNSHAPED_BASELINE,
    build_backbone_qdisc_commands,
    build_vlan_egress_commands,
    describe_runtime_shaping_settings,
    load_shaping_parameters,
)
from runner.wire_faults import (
    apply_wire_fault_to_sequence,
    clock_offset_cli_args,
    corrupt_can_payload,
    corrupt_ieee1722_packet,
    extract_sequence_from_can_payload,
    fault_action_for_run,
)

BENCH_ROOT = Path(__file__).resolve().parents[1]


def test_shaping_commands_enforce_shared_10mbps_and_strict_priority() -> None:
    params = load_shaping_parameters(REPO_ROOT)
    assert params.shared_backbone_rate_mbps == 10
    assert params.vlan_id == 100
    assert params.high_priority_pcp == 6
    assert params.background_pcp == 0

    vlan_cmds = build_vlan_egress_commands("eth0", "eth0.100", "10.78.0.10/24", params)
    assert any("egress-qos-map" in c and "6:6" in c and "0:0" in c for c in vlan_cmds)

    shaped_cmds = build_backbone_qdisc_commands("eth0", SHAPED_STRICT_PRIORITY, params)
    unshaped_cmds = build_backbone_qdisc_commands("eth0", UNSHAPED_BASELINE, params)
    assert any("htb" in c and "1:10" in c and "prio" in c and "0" in c for c in shaped_cmds)
    assert any("htb" in c and "1:20" in c and "prio" in c and "1" in c for c in shaped_cmds)
    assert any("flower" in c and "vlan_prio" in c and "6" in c for c in shaped_cmds)
    assert len(unshaped_cmds) == 1 and "tbf" in unshaped_cmds[0] and "10mbit" in unshaped_cmds[0]

    s_desc = describe_runtime_shaping_settings(SHAPED_STRICT_PRIORITY, params)
    u_desc = describe_runtime_shaping_settings(UNSHAPED_BASELINE, params)
    assert s_desc["ethernetShapingActive"] is True
    assert u_desc["ethernetShapingActive"] is False
    for shared_k in ("sharedBackboneRateMbps", "vlanId", "highPriorityPcp", "backgroundPcp", "timestampingMode"):
        assert s_desc[shared_k] == u_desc[shared_k]


def test_competing_load_profile_and_header_codec() -> None:
    prof = load_competing_load_profile(REPO_ROOT)
    assert prof.command_count_per_run == 200
    assert prof.background_packet_bytes == 1400
    steady, burst = prof.expected_offered_packets()
    assert steady == 8000
    assert burst == 3680
    assert prof.expected_offered_bytes() == (8000 + 3680) * 1400
    assert 5.0 < prof.average_offered_mbps() < 9.5

    hdr = encode_background_header(
        kind=BACKGROUND_KIND_BURST,
        vlan_pcp=0,
        payload_bytes=1400,
        sequence_id=123,
        tx_monotonic_ns=999999,
    )
    assert len(hdr) == 24
    dec = decode_background_header(hdr)
    assert dec is not None and dec["sequenceId"] == 123 and dec["kind"] == BACKGROUND_KIND_BURST
    bad = bytearray(hdr)
    bad[5] ^= 0x01
    assert decode_background_header(bytes(bad)) is None
    assert compute_carriage_ratio(1000, 850) == pytest.approx(0.85)


def test_canonical_24_run_schedule_and_paired_control() -> None:
    runs = build_canonical_timed_campaign(repo_root=REPO_ROOT)
    assert len(runs) == 24
    by_id = {r.run_id: r for r in runs}
    assert len(by_id) == 24
    r8 = by_id["sc008_zone_shaped"]
    r10 = by_id["sc010_zone_unshaped_control"]
    assert r8.paired_control_run_id == r10.run_id
    assert r10.paired_control_run_id == r8.run_id
    assert r8.shaping_mode == SHAPED and r10.shaping_mode == UNSHAPED
    assert r8.route == r10.route == "zoneControllerRoute"

    sc11 = [r for r in runs if r.scenario_code == "SC-EE-011"]
    assert len(sc11) == 6
    assert {r.clock_condition for r in sc11} == {CLOCK_SYNC, CLOCK_PLUS_150, CLOCK_MINUS_150}
    for r in sc11:
        cli = clock_offset_cli_args(r)
        if r.clock_condition == CLOCK_SYNC:
            assert cli == []
        else:
            assert "--inject-clock-offset-ms" in cli

    sc12 = [r for r in runs if r.scenario_code == "SC-EE-012"]
    assert len(sc12) == 15
    for r in sc12:
        if r.fault_kind in ("loss", "corruption", "delay_300ms", "link_down"):
            assert r.expects_stop_response is True
        else:
            assert r.expects_stop_response is False

    with pytest.raises(ValueError):
        build_canonical_timed_campaign(repo_root=REPO_ROOT, command_count=199)


def test_wire_fault_transforms_preserve_phase5_semantics() -> None:
    runs = {r.run_id: r for r in build_canonical_timed_campaign(repo_root=REPO_ROOT)}
    frames = []
    for seq in range(1, 51):
        issue = seq * 0.1
        crc = compute_command_crc32(acceleration=-1.0, steering_angle=2.0, issue_sim_s=issue, seq=seq)
        payload = struct.pack("<ffdII", -1.0, 2.0, issue, seq, crc)
        assert extract_sequence_from_can_payload(payload) == seq
        frames.append((seq, payload, issue + 0.002))

    # Delay 300 ms: trigger seq marked affected; waiting commands unaffected with FIFO order
    delay_out = apply_wire_fault_to_sequence(frames, fault_action_for_run(runs["sc012_zone_backbone_delay_300ms"]))
    assert len(delay_out) == 50
    t_40 = next(x for x in delay_out if x[0] == 40)
    t_41 = next(x for x in delay_out if x[0] == 41)
    assert t_40[3] is True and t_41[3] is False
    assert t_41[2] > t_40[2]

    # Corruption flips payload bytes without fixing CRC
    corr_out = apply_wire_fault_to_sequence(frames, fault_action_for_run(runs["sc012_zone_zone_can_corruption"]))
    c_40 = next(x for x in corr_out if x[0] == 40)
    assert c_40[3] is True
    assert c_40[1] != frames[39][1]
    assert len(corrupt_can_payload(frames[0][1])) == 24
    assert len(corrupt_ieee1722_packet(b"\x00" * 44)) == 44

    # Repetition duplicates only trigger seq
    rep_out = apply_wire_fault_to_sequence(frames, fault_action_for_run(runs["sc012_direct_direct_can_repetition"]))
    assert len(rep_out) == 51
    assert sum(1 for x in rep_out if x[0] == 40) == 2

    # Link down stops all frames from trigger onward
    down_out = apply_wire_fault_to_sequence(frames, fault_action_for_run(runs["sc012_zone_backbone_link_down"]))
    assert len(down_out) == 39


def test_fifo_wire_fault_injector_and_vlan_ieee1722_parser() -> None:
    from runner.wire_faults import (
        FifoWireFaultInjector,
        corrupt_eth_ieee1722_frame,
        parse_vlan_ipv4_udp_ieee1722,
    )
    import socket

    # Build a real 802.1Q VLAN 100 IPv4 UDP IEEE 1722 ACF_CAN 0x123 frame
    issue = 1515.939481
    crc = compute_command_crc32(acceleration=-1.0, steering_angle=2.5, issue_sim_s=issue, seq=40)
    cmd24 = struct.pack("<ffdII", -1.0, 2.5, issue, 40, crc)
    ieee44 = b"\x00" * 16 + struct.pack("!I", 0x123) + cmd24
    udp_hdr = struct.pack("!HHHH", 17221, 17220, 8 + len(ieee44), 0xABCD)
    ip_hdr = (
        struct.pack("!BBHHHBBH", 0x45, 0, 20 + len(udp_hdr) + len(ieee44), 0, 0, 64, 17, 0)
        + socket.inet_aton("10.78.0.10")
        + socket.inet_aton("10.78.0.20")
    )
    eth_vlan = b"\x11" * 6 + b"\x22" * 6 + struct.pack("!HHH", 0x8100, (6 << 13) | 100, 0x0800)
    frame = eth_vlan + ip_hdr + udp_hdr + ieee44

    parsed = parse_vlan_ipv4_udp_ieee1722(frame)
    assert parsed is not None
    assert parsed["srcIp"] == "10.78.0.10" and parsed["dstIp"] == "10.78.0.20"
    assert parsed["dport"] == 17220 and parsed["canId"] == 0x123
    assert parsed["cmd"]["seq"] == 40 and parsed["cmd"]["crcOk"] is True

    corrupted = corrupt_eth_ieee1722_frame(frame)
    parsed_bad = parse_vlan_ipv4_udp_ieee1722(corrupted)
    assert parsed_bad is not None and parsed_bad["cmd"]["seq"] == 40 and parsed_bad["cmd"]["crcOk"] is False

    # Exercise FifoWireFaultInjector across all 5 SC-EE-012 fault modes
    inj_loss = FifoWireFaultInjector(fault_kind="loss", trigger_seq=40)
    sends, down = inj_loss.on_command_frame(seq=40, frame=frame, now_s=1.0, corrupt_fn=corrupt_eth_ieee1722_frame)
    assert sends == [] and down is False and inj_loss.affected_seqs == [40]

    inj_corr = FifoWireFaultInjector(fault_kind="corruption", trigger_seq=40)
    sends, down = inj_corr.on_command_frame(seq=40, frame=frame, now_s=1.0, corrupt_fn=corrupt_eth_ieee1722_frame)
    assert len(sends) == 1 and sends[0][1] == "corrupted" and down is False

    inj_rep = FifoWireFaultInjector(fault_kind="repetition", trigger_seq=40)
    sends, _ = inj_rep.on_command_frame(seq=40, frame=frame, now_s=1.0, corrupt_fn=corrupt_eth_ieee1722_frame)
    assert len(sends) == 1 and inj_rep.next_deadline_s() is not None
    assert len(inj_rep.drain_ready(1.010)) == 1

    inj_delay = FifoWireFaultInjector(fault_kind="delay_300ms", trigger_seq=40, delay_ms=300)
    sends40, _ = inj_delay.on_command_frame(seq=40, frame=frame, now_s=1.0, corrupt_fn=corrupt_eth_ieee1722_frame)
    sends41, _ = inj_delay.on_command_frame(seq=41, frame=frame, now_s=1.1, corrupt_fn=corrupt_eth_ieee1722_frame)
    assert sends40 == [] and sends41 == []
    assert inj_delay.drain_ready(1.25) == []
    drained = inj_delay.drain_ready(1.35)
    assert [d[2] for d in drained] == [40, 41] and drained[0][1] == "delayed" and drained[1][1] == "queued_behind_delay"

    inj_down = FifoWireFaultInjector(fault_kind="link_down", trigger_seq=40)
    sends, down = inj_down.on_command_frame(seq=40, frame=frame, now_s=1.0, corrupt_fn=corrupt_eth_ieee1722_frame)
    assert sends == [] and down is True and inj_down.link_down is True
    sends_after, _ = inj_down.on_command_frame(seq=41, frame=frame, now_s=1.1, corrupt_fn=corrupt_eth_ieee1722_frame)
    assert sends_after == [] and inj_down.affected_seqs == [40, 41]


def test_r14_r15_r16_r17_vlan_auxdata_payload_hex_link_down_and_transit_purity() -> None:
    import socket
    from evaluators.evaluate_ee_timed_cases import (
        evaluate_vc_ee_014,
        evaluate_vc_ee_016,
        evaluate_vc_ee_019,
    )
    from runner.backbone_fault_relay import (
        PACKET_AUXDATA,
        SOL_PACKET,
        TPACKET_AUXDATA_FMT,
        TP_STATUS_VLAN_TPID_VALID,
        TP_STATUS_VLAN_VALID,
        prepare_egress_frame,
        reinsert_vlan_from_auxdata,
    )
    from runner.wire_faults import parse_vlan_ipv4_udp_ieee1722

    # R15: Re-insert HW-offloaded VLAN 100 / PCP 6 tag from PACKET_AUXDATA & zero reverse UDP csum
    untagged_eth = b"\x11" * 6 + b"\x22" * 6 + struct.pack("!H", 0x0800)
    issue = 1515.9394812742321
    accel = 1.4972531795501709
    steer = -0.0
    crc = compute_command_crc32(acceleration=accel, steering_angle=steer, issue_sim_s=issue, seq=1)
    assert crc == 3240432682
    cmd24 = struct.pack("<ffdII", accel, steer, issue, 1, crc)
    ieee44 = b"\x00" * 16 + struct.pack("!I", 0x123) + cmd24
    udp_hdr = struct.pack("!HHHH", 17222, 17222, 8 + len(ieee44), 0x1234)
    ip_hdr = (
        struct.pack("!BBHHHBBH", 0x45, 0, 20 + len(udp_hdr) + len(ieee44), 0, 0, 64, 17, 0)
        + socket.inet_aton("10.78.0.20")
        + socket.inet_aton("10.78.0.10")
    )
    raw_untagged = untagged_eth + ip_hdr + udp_hdr + ieee44
    tci = (6 << 13) | 100
    aux = struct.pack(
        TPACKET_AUXDATA_FMT,
        TP_STATUS_VLAN_VALID | TP_STATUS_VLAN_TPID_VALID,
        len(raw_untagged),
        len(raw_untagged),
        0,
        14,
        tci,
        0x8100,
    )
    tagged = reinsert_vlan_from_auxdata(raw_untagged, [(SOL_PACKET, PACKET_AUXDATA, aux)])
    assert struct.unpack("!HH", tagged[12:16]) == (0x8100, tci)
    egress = prepare_egress_frame(tagged)
    # UDP checksum at 18 (eth+vlan) + 20 (ip) + 6 = 44..46 must be zeroed in reverse leg too
    assert struct.unpack("!H", egress[44:46])[0] == 0
    assert parse_vlan_ipv4_udp_ieee1722(egress) is not None

    # R14 + R16: Exact real S1 payload_hex round-trip AND link_down bb.done=[40] expansion
    runs_by_id = {r.run_id: r for r in build_canonical_timed_campaign(repo_root=REPO_ROOT)}
    ld_spec = runs_by_id["sc012_zone_backbone_link_down"]
    s1_map = {}
    central_ev = [
        {
            "event": "central.identity_ready",
            "mono_ns": 900_000_000,
            "route": "zoneControllerRoute",
            "shaping": "shapedStrictPriority",
            "actuation_zone_build": "aa",
            "other_zone_build": "bb",
            "actuation_build": "cc",
        }
    ]
    act_zone_ev = [{"event": "actuation_zone.ready", "bg_monitor_active": True}]
    act_ecu_ev = [{"event": "actuation.ready", "inactive_can_monitor_active": True}]
    for seq in range(1, 201):
        i_s = issue + (seq - 1) * 0.1
        c_val = compute_command_crc32(acceleration=accel, steering_angle=steer, issue_sim_s=i_s, seq=seq)
        p24 = struct.pack("<ffdII", accel, steer, i_s, seq, c_val)
        p_hex = p24.hex()
        s1_map[seq] = {"seq": seq, "acceleration": accel, "steeringAngle": steer, "issueSimS": i_s, "checkValue": c_val}
        t_ns = 1_000_000_000 + (seq - 1) * 100_000_000
        central_ev.append(
            {"event": "central.command", "seq": seq, "issue_sim_s": i_s, "take_sim_s": i_s + 0.002, "take_mono_ns": t_ns, "checkValue": c_val}
        )
        if seq < 40:
            mono_s_precise = float(f"{i_s + 0.004000499:.9f}")
            act_zone_ev.append({"event": "actuation_zone.cmd_in", "payload_hex": p_hex, "mono_s": t_ns * 1e-9})
            act_zone_ev.append({"event": "actuation_zone.cmd_out", "payload_hex": p_hex, "mono_s": t_ns * 1e-9})
            act_ecu_ev.append(
                {
                    "event": "actuation.command",
                    "seq": seq,
                    "from_zone": True,
                    "payload_hex": p_hex,
                    "local_sim_s": mono_s_precise,
                    "mono_sim_s": mono_s_precise,
                    "rx_mono_ns": t_ns + 2_000_000,
                    "done_mono_ns": t_ns + 2_200_000,
                }
            )
            act_ecu_ev.append(
                {
                    "event": "out.motion_setpoint",
                    "mode": "valid_command",
                    "seq": seq,
                    "sim_s": mono_s_precise,
                    "acceleration": accel,
                    "steeringAngle": steer,
                }
            )
    central_ev.append({"event": "central.done", "bg_offered_bytes": 16_000_000})
    act_zone_ev.append({"event": "actuation_zone.done", "unexpected_background_seen": 0})
    act_ecu_ev.append({"event": "actuation.done", "inactive_route_commands": 0})
    plan = build_timed_campaign_plan(repo_root=REPO_ROOT)
    rec = assemble_run_record_from_logs(
        ld_spec,
        central_events=central_ev,
        act_zone_events=act_zone_ev,
        other_zone_events=[
            {"event": "other_zone.ready", "cmd_monitor_active": True},
            {"event": "other_zone.done", "unexpected_commands_seen": 0, "forwarded_bg_bytes": 0},
        ],
        act_ecu_events=act_ecu_ev,
        s1_cmds_by_seq=s1_map,
        commit_sha="a" * 40,
        git_diff_sha256="b" * 64,
        config_digests=plan["configDigests"],
        generated_runtime_digests=plan["generatedRuntimeDigests"],
        binary_digests={"ee_timed_central_net": "c" * 64},
        runtime_shaping_settings=describe_runtime_shaping_settings(SHAPED, load_shaping_parameters(REPO_ROOT)),
        wire_events=[{"event": "bb.done", "affectedSeqs": [40]}],
    )
    # Bit-exact CRC parity preserved for seq=1!
    c0 = rec["observations"]["actuationIngress"][0]
    assert compute_command_crc32(
        acceleration=c0["acceleration"],
        steering_angle=c0["steeringAngle"],
        issue_sim_s=c0["issueSimS"],
        seq=c0["seq"],
    ) == c0["checkValue"]
    # link_down expanded from [40] to [40..200] and passes VC-EE-014, VC-EE-016, and VC-EE-019 (R18 sub-us sim_s)!
    assert rec["observations"]["faultAffectedSeqs"] == list(range(40, 201))
    assert evaluate_vc_ee_014([rec], require_full_run_set=False).verdict == "pass"
    assert evaluate_vc_ee_016([rec], require_full_run_set=False).verdict == "pass"
    assert evaluate_vc_ee_019([rec], require_full_run_set=False).verdict == "pass"
    assert '%.9f' in (BENCH_ROOT / "nodes/src/linux_timed_hals.h").read_text(encoding="utf-8")

    # R17: Zero DrivingCommandCheckValue references in any System 1 transit source file!
    transit_files = (
        BENCH_ROOT / "nodes/include/de4sdv/ee_timed_bench/timed_central_network_core.h",
        BENCH_ROOT / "nodes/src/timed_central_network_core.cpp",
        BENCH_ROOT / "nodes/include/de4sdv/ee_timed_bench/timed_zone_gateway_core.h",
        BENCH_ROOT / "nodes/src/timed_zone_gateway_core.cpp",
        BENCH_ROOT / "nodes/src/ee_timed_central_net_main.cpp",
        BENCH_ROOT / "nodes/src/ee_timed_actuation_zone_main.cpp",
        BENCH_ROOT / "nodes/src/ee_timed_other_zone_main.cpp",
    )
    for tf in transit_files:
        assert "DrivingCommandCheckValue" not in tf.read_text(encoding="utf-8"), (
            f"REQ-EE-020 violation: DrivingCommandCheckValue found in transit file {tf}"
        )


def test_dry_run_cli_and_live_helpers_and_jsonl_assembler(tmp_path: Path) -> None:
    plan_out = tmp_path / "plan.json"
    res = subprocess.run(
        [
            sys.executable,
            str(BENCH_ROOT / "runner" / "run_timed_campaign.py"),
            "--dry-run",
            "--out-plan",
            str(plan_out),
        ],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, res.stderr
    plan = json.loads(plan_out.read_text(encoding="utf-8"))
    assert plan["runCount"] == 24
    assert len(plan["configDigests"]) == 12
    platform = "textual-notation-of-model/packages/shared-assets/platform-software/platform_physical_software_realization.sysml"
    assert plan["configDigests"][platform] == hashlib.sha256((REPO_ROOT / platform).read_bytes()).hexdigest()
    assert (
        "textual-notation-of-model/packages/shared-assets/vehicle/vehicle_physical_architecture.sysml"
        in plan["configDigests"]
    )
    assert len(plan["generatedRuntimeDigests"]) == 6
    assert plan["s1StreamMatchesPinnedModel"] is True

    # Netns topology & daemon launch command builders (R6: no root-netns eth0 collision)
    net_cmds = build_netns_topology_commands(
        prefix="t1", shaping_mode=SHAPED, repo_root=REPO_ROOT, backbone_inline_tap=True
    )
    assert any("vxbr1" in c for c in net_cmds)
    assert any("vxcan" in c for c in net_cmds)
    assert any("az_tap_a" in c for c in net_cmds)
    assert not any(c[:4] == ["ip", "link", "add", "t1_c_sw"] and "eth0" in c for c in net_cmds)
    runs = build_canonical_timed_campaign(repo_root=REPO_ROOT)
    launch = build_node_launch_commands(
        runs[0],
        prefix="t1",
        bin_dir=tmp_path / "bin",
        generated_dir=tmp_path / "gen",
        stream_bin=tmp_path / "s1.bin",
        run_dir=tmp_path / "run",
        commit_sha="a" * 40,
        build_hex8="1" * 16,
        config_hex8="2" * 16,
        run_nonce=1,
        repo_root=REPO_ROOT,
    )
    assert set(launch) == {"actuation_ecu", "actuation_zone", "other_zone", "central_net", "s1_replayer"}
    assert "--replay-clock" in launch["actuation_ecu"]

    # Verify binary S1 loader + JSONL run record assembler (R1, R5, R7)
    stream_bin = tmp_path / "s1.bin"
    buf = bytearray()
    for seq in range(1, 201):
        issue = seq * 0.1
        crc = compute_command_crc32(acceleration=-0.5, steering_angle=1.5, issue_sim_s=issue, seq=seq)
        buf.extend(struct.pack("<ffdII", -0.5, 1.5, issue, seq, crc))
    stream_bin.write_bytes(bytes(buf))
    s1_map = load_s1_commands_by_seq(stream_bin, 200)
    assert len(s1_map) == 200

    central_ev = [
        {
            "event": "central.identity_ready",
            "mono_ns": 900_000_000,
            "route": "zoneControllerRoute",
            "shaping": "shapedStrictPriority",
            "actuation_zone_build": "aa",
            "other_zone_build": "bb",
            "actuation_build": "cc",
        },
        *[
            {
                "event": "central.command",
                "seq": seq,
                "issue_sim_s": seq * 0.1,
                "take_sim_s": seq * 0.1 + 0.002,
                "take_mono_ns": 1_000_000_000 + (seq - 1) * 100_000_000,
                "checkValue": s1_map[seq]["checkValue"],
            }
            for seq in range(1, 201)
        ],
        {"event": "central.done", "bg_offered_bytes": 16_000_000},
    ]
    act_zone_ev = [
        {"event": "actuation_zone.ready", "bg_monitor_active": True},
        # Pre-epoch warmup sync sample must be filtered out (R1)
        {"event": "actuation_zone.clock_sync", "local_sim_s": 0.0001, "mono_s": 0.5},
        {"event": "actuation_zone.clock_sync", "local_sim_s": 0.1001, "mono_s": 1.0},
        *[
            {
                "event": "actuation_zone.cmd_in",
                "seq": seq,
                "issue_sim_s": seq * 0.1,
                "checkValue": s1_map[seq]["checkValue"],
                "crc_ok": True,
            }
            for seq in range(1, 201)
        ],
        *[
            {
                "event": "actuation_zone.cmd_out",
                "seq": seq,
                "issue_sim_s": seq * 0.1,
                "checkValue": s1_map[seq]["checkValue"],
                "crc_ok": True,
            }
            for seq in range(1, 201)
        ],
        {"event": "actuation_zone.done", "unexpected_background_seen": 0},
    ]
    other_zone_ev = [
        {"event": "other_zone.ready", "cmd_monitor_active": True},
        {"event": "other_zone.clock_sync", "local_sim_s": 0.0999, "mono_s": 1.0},
        {"event": "other_zone.done", "unexpected_commands_seen": 0, "forwarded_bg_bytes": 15_500_000},
    ]
    act_ecu_ev = [
        {"event": "actuation.ready", "inactive_can_monitor_active": True},
        {"event": "actuation.clock_sync", "local_sim_s": 0.1002, "mono_s": 1.0},
        *[
            {
                "event": "actuation.command",
                "seq": seq,
                "from_zone": True,
                "steeringAngle": 1.5,
                "acceleration": -0.5,
                "issue_sim_s": seq * 0.1,
                "checkValue": s1_map[seq]["checkValue"],
                "crc_ok": True,
                "local_sim_s": seq * 0.1 + 0.004,
                "mono_sim_s": seq * 0.1 + 0.004,
                "rx_mono_ns": 1_000_000_000 + (seq - 1) * 100_000_000 + 2_000_000,
                "done_mono_ns": 1_000_000_000 + (seq - 1) * 100_000_000 + 2_200_000,
            }
            for seq in range(1, 201)
        ],
        *[
            {
                "event": "out.motion_setpoint",
                "mode": "valid_command",
                "seq": seq,
                "sim_s": seq * 0.1 + 0.004,
                "acceleration": -0.5,
                "steeringAngle": 1.5,
            }
            for seq in range(1, 201)
        ],
        {"event": "actuation.done", "inactive_route_commands": 0},
    ]
    rec = assemble_run_record_from_logs(
        runs[0],
        central_events=central_ev,
        act_zone_events=act_zone_ev,
        other_zone_events=other_zone_ev,
        act_ecu_events=act_ecu_ev,
        s1_cmds_by_seq=s1_map,
        commit_sha="a" * 40,
        git_diff_sha256="b" * 64,
        config_digests=plan["configDigests"],
        generated_runtime_digests=plan["generatedRuntimeDigests"],
        binary_digests={"ee_timed_central_net": "c" * 64},
        runtime_shaping_settings=describe_runtime_shaping_settings(SHAPED, load_shaping_parameters(REPO_ROOT)),
    )
    assert rec["judged"] is True
    assert len(rec["observations"]["scoreIngress"]) == 200
    assert len(rec["observations"]["nodeClockOffsetsMs"]["eeActuationZoneController"]) == 1
    assert abs(rec["observations"]["nodeClockOffsetsMs"]["eeActuationECU"][0]) < 1.0
    assert rec["observations"]["actuationIngress"][0]["carriageDelayMs"] == pytest.approx(2.2)
    assert rec["observations"]["isolationMonitors"]["inactiveCanMonitorActive"] is True
    assert len(rec["observations"]["transitDetectionParts"]) == 200

    # R5: late identity record must NOT be clamped below first_take_s
    central_late = [dict(central_ev[0], mono_ns=1_200_000_000), *central_ev[1:]]
    rec_late = assemble_run_record_from_logs(
        runs[0],
        central_events=central_late,
        act_zone_events=act_zone_ev,
        other_zone_events=other_zone_ev,
        act_ecu_events=act_ecu_ev,
        s1_cmds_by_seq=s1_map,
        commit_sha="a" * 40,
        git_diff_sha256="b" * 64,
        config_digests=plan["configDigests"],
        generated_runtime_digests=plan["generatedRuntimeDigests"],
        binary_digests={"ee_timed_central_net": "c" * 64},
        runtime_shaping_settings=describe_runtime_shaping_settings(SHAPED, load_shaping_parameters(REPO_ROOT)),
    )
    assert rec_late["timedNetworkIdentityRecord"]["recordedSimS"] > rec_late["observations"]["scoreIngress"][0]["takeSimS"]

    # Verify independent checkout reproduction helper against HEAD for committed SysML files
    head_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    sysml_only = {
        k: v for k, v in collect_config_digests(REPO_ROOT).items() if k.endswith(".sysml")
    }
    indep = verify_independent_checkout_digests(
        repo_root=REPO_ROOT, commit_sha=head_sha, recorded_config_digests=sysml_only
    )
    assert indep["independentCheckoutReproduced"] is True
    assert indep["reproducedFileCount"] == len(sysml_only)


def test_live_runner_hardening_post_run_window_netns_and_linger(tmp_path: Path) -> None:
    from evaluators.evaluate_ee_timed_cases import evaluate_vc_ee_022

    # Netns topology brings loopback up in all 5 namespaces and sets stp_state 0 forward_delay 0.
    net_cmds = build_netns_topology_commands(
        prefix="t2", shaping_mode=SHAPED, repo_root=REPO_ROOT, backbone_inline_tap=False
    )
    for ns in ("t2_sw", "t2_central", "t2_act_zone", "t2_other_zone", "t2_act_ecu"):
        assert ["ip", "netns", "exec", ns, "ip", "link", "set", "lo", "up"] in net_cmds
    assert any(
        "vxbr1" in c and "stp_state" in c and "forward_delay" in c and "vlan_filtering" in c
        for c in net_cmds
    )

    runs = build_canonical_timed_campaign(repo_root=REPO_ROOT)
    launch = build_node_launch_commands(
        runs[0],
        prefix="t2",
        bin_dir=tmp_path / "bin",
        generated_dir=tmp_path / "gen",
        stream_bin=tmp_path / "s1.bin",
        run_dir=tmp_path / "run",
        commit_sha="a" * 40,
        build_hex8="1" * 16,
        config_hex8="2" * 16,
        run_nonce=1,
        repo_root=REPO_ROOT,
    )
    rep_cmd = launch["s1_replayer"]
    assert "--linger-ms" in rep_cmd and rep_cmd[rep_cmd.index("--linger-ms") + 1] == "50"

    # Assemble a fault-free SC-EE-009 run where actuation_ecu emits a post-run
    # teardown watchdog stop_response past runEndSimS (20.100 s): must be
    # excluded so VC-EE-022 passes, whereas a genuine within-run misfire
    # (<= runEndSimS) must still fail VC-EE-022.
    sc009 = next(r for r in runs if r.run_id == "sc009_direct_backbone_load")
    plan = build_timed_campaign_plan(repo_root=REPO_ROOT)
    s1_map = {}
    central_ev = [
        {
            "event": "central.identity_ready",
            "mono_ns": 900_000_000,
            "route": "directLinkRoute",
            "shaping": "shapedStrictPriority",
            "actuation_zone_build": "aa",
            "other_zone_build": "bb",
            "actuation_build": "cc",
        }
    ]
    act_ecu_ev = [{"event": "actuation.ready", "inactive_can_monitor_active": True}]
    for seq in range(1, 201):
        issue = seq * 0.1
        crc = compute_command_crc32(acceleration=-0.5, steering_angle=1.5, issue_sim_s=issue, seq=seq)
        s1_map[seq] = {"seq": seq, "acceleration": -0.5, "steeringAngle": 1.5, "issueSimS": issue, "checkValue": crc}
        t_ns = 1_000_000_000 + (seq - 1) * 100_000_000
        central_ev.append(
            {"event": "central.command", "seq": seq, "issue_sim_s": issue, "take_sim_s": issue + 0.002, "take_mono_ns": t_ns, "checkValue": crc}
        )
        act_ecu_ev.append(
            {
                "event": "actuation.command",
                "seq": seq,
                "from_zone": False,
                "steeringAngle": 1.5,
                "acceleration": -0.5,
                "issue_sim_s": issue,
                "checkValue": crc,
                "crc_ok": True,
                "local_sim_s": issue + 0.004,
                "mono_sim_s": issue + 0.004,
                "rx_mono_ns": t_ns + 2_000_000,
                "done_mono_ns": t_ns + 2_200_000,
            }
        )
        act_ecu_ev.append(
            {
                "event": "out.motion_setpoint",
                "mode": "valid_command",
                "seq": seq,
                "sim_s": issue + 0.004,
                "acceleration": -0.5,
                "steeringAngle": 1.5,
            }
        )
    central_ev.append({"event": "central.done", "bg_offered_bytes": 16_000_000})

    # Post-run teardown watchdog tick at last_cmd + 205 ms (> runEndSimS = 20.100 s)
    act_ecu_post_run = [
        *act_ecu_ev,
        {"event": "out.motion_setpoint", "mode": "stop_response", "seq": 200, "sim_s": 20.205, "acceleration": -4.0, "steeringAngle": 1.5},
        {"event": "actuation.done", "inactive_route_commands": 0},
    ]
    rec_post = assemble_run_record_from_logs(
        sc009,
        central_events=central_ev,
        act_zone_events=[{"event": "actuation_zone.ready", "bg_monitor_active": True}, {"event": "actuation_zone.done", "unexpected_background_seen": 0}],
        other_zone_events=[{"event": "other_zone.ready", "cmd_monitor_active": True}, {"event": "other_zone.done", "unexpected_commands_seen": 0, "forwarded_bg_bytes": 15_500_000}],
        act_ecu_events=act_ecu_post_run,
        s1_cmds_by_seq=s1_map,
        commit_sha="a" * 40,
        git_diff_sha256="b" * 64,
        config_digests=plan["configDigests"],
        generated_runtime_digests=plan["generatedRuntimeDigests"],
        binary_digests={"ee_timed_central_net": "c" * 64},
        runtime_shaping_settings=describe_runtime_shaping_settings(SHAPED, load_shaping_parameters(REPO_ROOT)),
    )
    assert len(rec_post["observations"]["actuationOutputs"]) == 200
    assert evaluate_vc_ee_022([rec_post], require_full_run_set=False).verdict == "pass"

    # Genuine within-run misfire at 20.050 s (<= runEndSimS = 20.100 s) MUST still fail VC-EE-022!
    act_ecu_misfire = [
        *act_ecu_ev,
        {"event": "out.motion_setpoint", "mode": "stop_response", "seq": 200, "sim_s": 20.050, "acceleration": -4.0, "steeringAngle": 1.5},
        {"event": "actuation.done", "inactive_route_commands": 0},
    ]
    rec_misfire = assemble_run_record_from_logs(
        sc009,
        central_events=central_ev,
        act_zone_events=[{"event": "actuation_zone.ready", "bg_monitor_active": True}, {"event": "actuation_zone.done", "unexpected_background_seen": 0}],
        other_zone_events=[{"event": "other_zone.ready", "cmd_monitor_active": True}, {"event": "other_zone.done", "unexpected_commands_seen": 0, "forwarded_bg_bytes": 15_500_000}],
        act_ecu_events=act_ecu_misfire,
        s1_cmds_by_seq=s1_map,
        commit_sha="a" * 40,
        git_diff_sha256="b" * 64,
        config_digests=plan["configDigests"],
        generated_runtime_digests=plan["generatedRuntimeDigests"],
        binary_digests={"ee_timed_central_net": "c" * 64},
        runtime_shaping_settings=describe_runtime_shaping_settings(SHAPED, load_shaping_parameters(REPO_ROOT)),
    )
    assert len(rec_misfire["observations"]["actuationOutputs"]) == 201
    assert evaluate_vc_ee_022([rec_misfire], require_full_run_set=False).verdict == "fail"


def test_telemetry_logging_buffered_outside_forwarding_hot_path() -> None:
    daemon_mains = (
        BENCH_ROOT / "nodes/src/ee_timed_actuation_zone_main.cpp",
        BENCH_ROOT / "nodes/src/ee_timed_actuation_ecu_main.cpp",
        BENCH_ROOT / "nodes/src/ee_timed_other_zone_main.cpp",
        BENCH_ROOT / "nodes/src/ee_timed_central_net_main.cpp",
        BENCH_ROOT / "nodes/src/ee_timed_s1_replayer_main.cpp",
    )
    for src_path in daemon_mains:
        txt = src_path.read_text(encoding="utf-8")
        assert "_IOFBF, 262144" in txt, f"{src_path.name} must enable 256 KiB buffered telemetry"
        assert "std::fflush(log);\n  if (log != stdout) std::fclose(log);" in txt, (
            f"{src_path.name} must flush buffered telemetry cleanly on exit"
        )
    # ObservingTimedActuationZoneHAL and JsonlTimedActuationOutputHAL must not call fflush on each packet.
    az_txt = (BENCH_ROOT / "nodes/src/ee_timed_actuation_zone_main.cpp").read_text(encoding="utf-8")
    assert "std::fflush(log_);" not in az_txt
    hal_txt = (BENCH_ROOT / "nodes/src/linux_timed_hals.h").read_text(encoding="utf-8")
    assert "std::fflush(out_);" not in hal_txt
    build_txt = (BENCH_ROOT / "runner/build_linux_nodes.sh").read_text(encoding="utf-8")
    assert "\nsync\n" in build_txt
