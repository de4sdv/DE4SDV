"""Timeline and asyncio loopback integration tests for SOME/IP 0x4df2/0x4df3 feeder."""

from __future__ import annotations

import asyncio
import json
import socket
import subprocess
import sys
from pathlib import Path

SESSION_ROOT = Path(__file__).resolve().parent.parent
BENCH_ROOT = SESSION_ROOT.parent
SCENE_CODEC = BENCH_ROOT / "scene-contract" / "codec"
SCENE_FORM = BENCH_ROOT / "scene-form"

for _p in (str(SESSION_ROOT), str(SCENE_CODEC), str(SCENE_FORM)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import scene_someip  # noqa: E402
import someip_feeder as feeder_mod  # noqa: E402
import someip_sd as sd  # noqa: E402
import timeline as tl  # noqa: E402

MINIMAL_SCENE_FIXTURE = BENCH_ROOT / "scene-form" / "tests" / "fixtures" / "minimal.json"
REPLAY_SCENE_FIXTURE = BENCH_ROOT / "scene-replay" / "scenes" / "replay-20261119-score-calib-steer.json"


def _write_sample_interface(path: Path) -> None:
    rows = [
        {"event": "in.vehicle_speed", "sim_s": 0.05, "speed_mps": 10.0},
        {"event": "out.warning_request", "issueTime_sim_s": 0.05, "requested": False},
        {"event": "out.warning_request", "issueTime_sim_s": 0.10, "requested": False},  # duplicate suppressed
        {"event": "in.vehicle_speed", "sim_s": 0.15, "speed_mps": 20.0},
        {"event": "out.warning_request", "issueTime_sim_s": 0.15, "requested": True},
        {"event": "out.warning_request", "issueTime_sim_s": 0.25, "requested": False},
    ]
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")


def test_timeline_joins_scene_replay_speed_warning_and_fault_schedule(tmp_path: Path) -> None:
    iface = tmp_path / "score_interface.jsonl"
    _write_sample_interface(iface)
    sched = tmp_path / "faults.json"
    sched.write_text(
        json.dumps([
            {"sim_time_s": 0.20, "kind": "warning_unavailable", "alert": True},
            {"sim_time_s": 0.30, "kind": "warning_unavailable", "alert": False},
        ]),
        encoding="utf-8",
    )

    scene_file = REPLAY_SCENE_FIXTURE if REPLAY_SCENE_FIXTURE.is_file() else MINIMAL_SCENE_FIXTURE
    events = tl.merge_timeline([
        tl.load_scene_events(scene_file),
        tl.load_score_interface_events(iface),
        tl.load_fault_schedule(sched),
    ])
    kinds = [e.kind for e in events]
    assert kinds.count("scene") >= 1
    assert kinds.count("vehicle_speed") == 2
    assert kinds.count("collision_warning") == 3  # False -> True -> False (duplicate suppressed)
    assert kinds.count("warning_unavailable") == 2

    speeds = [e.payload["speed_kmh"] for e in events if e.kind == "vehicle_speed"]
    assert speeds == [36.0, 72.0]
    assert [e.sim_time_s for e in events] == sorted(e.sim_time_s for e in events)


def test_feeder_dry_run_cli_validates_and_prints_summary(tmp_path: Path) -> None:
    iface = tmp_path / "score_interface.jsonl"
    _write_sample_interface(iface)
    res = subprocess.run(
        [
            sys.executable,
            str(SESSION_ROOT / "someip_feeder.py"),
            "--scene-file", str(MINIMAL_SCENE_FIXTURE),
            "--score-interface", str(iface),
            "--dry-run",
        ],
        capture_output=True, text=True,
    )
    assert res.returncode == 0, res.stdout + res.stderr
    data = json.loads(res.stdout)
    assert data["dry_run"] is True
    assert data["by_kind"]["scene"] >= 1
    assert data["by_kind"]["vehicle_speed"] == 2
    assert data["by_kind"]["collision_warning"] == 3
    assert data["total_payload_bytes"] > 0


def test_feeder_loopback_sd_ack_and_tcp_notifications_decode_losslessly(tmp_path: Path) -> None:
    iface = tmp_path / "score_interface.jsonl"
    _write_sample_interface(iface)
    tx_log = tmp_path / "feeder_tx.jsonl"
    scene_events = tl.load_scene_events(MINIMAL_SCENE_FIXTURE)
    # Re-timestamp to compact 0.0..0.05s window for fast deterministic test execution.
    compact_scenes = [
        tl.FeedEvent(sim_time_s=0.01 * (i + 1), kind="scene", payload=ev.payload)
        for i, ev in enumerate(scene_events)
    ]
    events = tl.merge_timeline([
        compact_scenes,
        [
            tl.FeedEvent(0.01, "vehicle_speed", {"speed_kmh": 54.0}),
            tl.FeedEvent(0.02, "collision_warning", {"alert": True}),
            tl.FeedEvent(0.03, "warning_unavailable", {"alert": True}),
            tl.FeedEvent(0.04, "collision_warning", {"alert": False}),
        ],
    ])

    async def _exercise() -> tuple[list[sd.SomeipPacket], list[sd.SomeipPacket], list[sd.SdEntry], int]:
        cfg = feeder_mod.FeederConfig(
            bind_host="127.0.0.1",
            provider_ip="127.0.0.1",
            core_ip="",
            scene_port=0,
            renderer_port=0,
            sd_port=0,
            sd_multicast="",
            enable_sd=True,
            offer_interval_s=60.0,
            rate=50.0,
            linger_s=0.05,
            tx_log_path=tx_log,
        )
        feeder = feeder_mod.SomeipFeeder(cfg)
        await feeder.start()
        try:
            # Verify UDP SOME/IP-SD SubscribeEventgroup -> SubscribeEventgroupAck.
            sd_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sd_sock.settimeout(2.0)
            sd_sock.bind(("127.0.0.1", 0))
            sub_bytes = sd.build_subscribe_eventgroup_sd(
                tl.SERVICE_DISPLAY_SCENE, 0x0001, 0x0001, "127.0.0.1", 55000, session_id=1
            )
            sd_sock.sendto(sub_bytes, ("127.0.0.1", feeder.bound_sd_port))
            await asyncio.sleep(0.05)
            ack_raw, _ = sd_sock.recvfrom(4096)
            sd_sock.close()
            ack_entries = sd.parse_sd_message(ack_raw)

            r_scene, w_scene = await asyncio.open_connection("127.0.0.1", feeder.bound_ports[tl.SERVICE_DISPLAY_SCENE])
            r_rend, w_rend = await asyncio.open_connection("127.0.0.1", feeder.bound_ports[tl.SERVICE_RENDERER_DATA])
            await asyncio.sleep(0.02)

            await feeder.run_timeline(events)

            w_scene.close()
            w_rend.close()
            raw_scene = await asyncio.wait_for(r_scene.read(), timeout=2.0)
            raw_rend = await asyncio.wait_for(r_rend.read(), timeout=2.0)

            scene_pkts = _drain_packets(raw_scene)
            rend_pkts = _drain_packets(raw_rend)
            return scene_pkts, rend_pkts, ack_entries, feeder.sd_acks_sent
        finally:
            await feeder.stop()

    scene_pkts, rend_pkts, ack_entries, ack_count = asyncio.run(_exercise())

    assert ack_count == 1
    assert ack_entries[0].entry_type == sd.SD_ENTRY_SUBSCRIBE_EVENTGROUP_ACK
    assert ack_entries[0].service_id == tl.SERVICE_DISPLAY_SCENE

    assert len(scene_pkts) == len(compact_scenes)
    for pkt, expected in zip(scene_pkts, compact_scenes):
        assert pkt.service_id == tl.SERVICE_DISPLAY_SCENE
        assert pkt.method_id == tl.EVENT_DISPLAY_SCENE
        decoded = scene_someip.decode_scene(pkt.payload)
        assert decoded["sequence"] == expected.payload["sequence"]
        assert decoded["capture_time_sim_ms"] == expected.payload["capture_time_sim_ms"]

    assert len(rend_pkts) == 4
    whole, precise = scene_someip.decode_vehicle_speed_ext(rend_pkts[0].payload)
    assert whole == 54 and abs(precise - 54.0) < 1e-4
    assert scene_someip.decode_telltale_alert(rend_pkts[1].payload) is True
    assert rend_pkts[1].method_id == tl.EVENT_COLLISION_WARNING_EXT
    assert scene_someip.decode_telltale_alert(rend_pkts[2].payload) is True
    assert rend_pkts[2].method_id == tl.EVENT_WARNING_UNAVAILABLE_EXT
    assert scene_someip.decode_telltale_alert(rend_pkts[3].payload) is False

    logged = [json.loads(line) for line in tx_log.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(logged) == len(events)
    assert all(row["clients"] == 1 for row in logged)


def _drain_packets(buf: bytes) -> list[sd.SomeipPacket]:
    out: list[sd.SomeipPacket] = []
    cur = buf
    while cur:
        pkt, cur = sd.parse_someip_packet(cur)
        out.append(pkt)
    return out


def test_stdin_stream_does_not_block_sd_or_tcp(tmp_path: Path) -> None:
    import os

    tx_log = tmp_path / "stream_tx.jsonl"
    cfg = feeder_mod.FeederConfig(
        bind_host="127.0.0.1",
        provider_ip="127.0.0.1",
        core_ip="",
        scene_port=0,
        renderer_port=0,
        sd_port=0,
        sd_multicast="",
        enable_sd=True,
        offer_interval_s=60.0,
        linger_s=0.0,
        tx_log_path=tx_log,
    )

    r_fd, w_fd = os.pipe()
    r_file = os.fdopen(r_fd, "rb", buffering=0)
    w_file = os.fdopen(w_fd, "w", encoding="utf-8")

    async def _exercise():
        feeder = feeder_mod.SomeipFeeder(cfg)
        await feeder.start()
        stream_task = asyncio.create_task(feeder_mod._run_stdin_stream(feeder, stream=r_file))
        try:
            # While _run_stdin_stream is waiting for input on the pipe, SD and TCP must stay responsive.
            await asyncio.sleep(0.05)
            sd_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sd_sock.settimeout(2.0)
            sd_sock.bind(("127.0.0.1", 0))
            sub = sd.build_subscribe_eventgroup_sd(
                tl.SERVICE_RENDERER_DATA, 0x0001, 0x0001, "127.0.0.1", 55001, session_id=7
            )
            sd_sock.sendto(sub, ("127.0.0.1", feeder.bound_sd_port))
            await asyncio.sleep(0.05)
            ack_raw, _ = sd_sock.recvfrom(4096)
            sd_sock.close()

            r_rend, w_rend = await asyncio.open_connection(
                "127.0.0.1", feeder.bound_ports[tl.SERVICE_RENDERER_DATA]
            )
            await asyncio.sleep(0.03)

            w_file.write(json.dumps({"kind": "current_gear", "sim_time_s": 0.1, "gear": 3}) + "\n")
            w_file.write(json.dumps({"kind": "vehicle_speed", "sim_time_s": 0.2, "speed_kmh": 65.0}) + "\n")
            w_file.flush()
            w_file.close()

            count = await asyncio.wait_for(stream_task, timeout=2.0)
            await asyncio.sleep(0.05)
            w_rend.close()
            raw_rend = await asyncio.wait_for(r_rend.read(), timeout=2.0)
            return count, sd.parse_sd_message(ack_raw), _drain_packets(raw_rend)
        finally:
            if not w_file.closed:
                w_file.close()
            if not stream_task.done():
                stream_task.cancel()
            await feeder.stop()
            if not r_file.closed:
                r_file.close()

    count, ack_entries, rend_pkts = asyncio.run(_exercise())
    assert count == 2
    assert ack_entries[0].entry_type == sd.SD_ENTRY_SUBSCRIBE_EVENTGROUP_ACK
    assert len(rend_pkts) == 2
    assert rend_pkts[0].method_id == tl.EVENT_CURRENT_GEAR_EXT
    assert scene_someip.decode_current_gear_ext(rend_pkts[0].payload) == 3
    assert rend_pkts[1].method_id == tl.EVENT_VEHICLE_SPEED_EXT
    logged = [json.loads(l) for l in tx_log.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(logged) == 2
    assert all(row["clients"] == 1 for row in logged)
