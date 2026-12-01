#!/usr/bin/env python3
"""Live SOME/IP-SD + TCP Notification feeder for INC-HMI-001 (services 0x4df2 & 0x4df3).

Advertises and serves:
  - Service 0x4df2 (default TCP 30512): event 0x8001 `DisplaySceneMessage`
  - Service 0x4df3 (default TCP 30513):
      * 0x8001 `vehicle-speed-ext` (km/h)
      * 0x8002 `collision-warning-ext` (bool)
      * 0x8003 `warning-unavailable-ext` (bool)

Runs with Python 3.11 standard library only (`asyncio`), responds to SOME/IP-SD
`FindService` and `SubscribeEventgroup` datagrams with `OfferService` and
`SubscribeEventgroupAck`, paces events by `sim_time_s / rate`, and writes a deterministic
`feeder_tx.jsonl` wire log for verification traceability.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import socket
import struct
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import someip_sd as sd  # noqa: E402
import timeline as tl  # noqa: E402

INSTANCE_ID = 0x0001
EVENTGROUP_ID = 0x0001


@dataclass
class FeederConfig:
    bind_host: str = "0.0.0.0"
    provider_ip: str = "192.168.98.1"
    core_ip: str = "192.168.98.3"
    scene_port: int = 30512
    renderer_port: int = 30513
    sd_port: int = sd.SD_PORT
    sd_multicast: str = sd.SD_MULTICAST
    enable_sd: bool = True
    offer_interval_s: float = 1.0
    rate: float = 1.0
    wait_subscribers_s: float = 0.0
    linger_s: float = 0.5
    tx_log_path: Path | None = None


class _SdProtocol(asyncio.DatagramProtocol):
    def __init__(self, feeder: "SomeipFeeder") -> None:
        self.feeder = feeder
        self.transport: asyncio.DatagramTransport | None = None

    def connection_made(self, transport: asyncio.BaseTransport) -> None:
        self.transport = transport  # type: ignore[assignment]

    def datagram_received(self, data: bytes, addr: tuple[str, int]) -> None:
        self.feeder.handle_sd_datagram(data, addr)


class SomeipFeeder:
    """Async SOME/IP-SD + TCP Notification provider for 0x4df2 and 0x4df3."""

    def __init__(self, config: FeederConfig) -> None:
        self.cfg = config
        self._servers: dict[int, asyncio.base_events.Server] = {}
        self._clients: dict[int, set[asyncio.StreamWriter]] = {
            tl.SERVICE_DISPLAY_SCENE: set(),
            tl.SERVICE_RENDERER_DATA: set(),
        }
        self._sd_proto: _SdProtocol | None = None
        self._sd_task: asyncio.Task[None] | None = None
        self._sd_session = 0
        self._svc_sessions: dict[int, int] = {
            tl.SERVICE_DISPLAY_SCENE: 0,
            tl.SERVICE_RENDERER_DATA: 0,
        }
        self._tx_count = 0
        self._tx_log: TextIO | None = None
        self.bound_ports: dict[int, int] = {}
        self.bound_sd_port: int | None = None
        self.sd_acks_sent = 0
        self.sd_offers_sent = 0

    async def start(self) -> None:
        if self.cfg.tx_log_path is not None:
            self.cfg.tx_log_path.parent.mkdir(parents=True, exist_ok=True)
            self._tx_log = self.cfg.tx_log_path.open("a", encoding="utf-8")

        for svc_id, port in (
            (tl.SERVICE_DISPLAY_SCENE, self.cfg.scene_port),
            (tl.SERVICE_RENDERER_DATA, self.cfg.renderer_port),
        ):
            srv = await asyncio.start_server(
                lambda r, w, sid=svc_id: self._on_tcp_client(sid, r, w),
                host=self.cfg.bind_host,
                port=port,
            )
            sock = srv.sockets[0]
            self.bound_ports[svc_id] = int(sock.getsockname()[1])
            self._servers[svc_id] = srv

        if self.cfg.enable_sd:
            loop = asyncio.get_running_loop()
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
            except (AttributeError, OSError):
                pass
            sock.bind((self.cfg.bind_host, self.cfg.sd_port))
            self.bound_sd_port = int(sock.getsockname()[1])
            # Join multicast group when using a multicast address (best-effort in isolated sandboxes).
            if self.cfg.sd_multicast and _is_multicast(self.cfg.sd_multicast):
                try:
                    iface = self.cfg.provider_ip if self.cfg.provider_ip and self.cfg.provider_ip != "127.0.0.1" else "0.0.0.0"
                    try:
                        mreq = struct.pack("4s4s", socket.inet_aton(self.cfg.sd_multicast), socket.inet_aton(iface))
                        sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
                        if iface != "0.0.0.0":
                            sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(iface))
                    except OSError:
                        mreq = struct.pack("4s4s", socket.inet_aton(self.cfg.sd_multicast), socket.inet_aton("0.0.0.0"))
                        sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
                    sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 1)
                except OSError:
                    pass
            _, proto = await loop.create_datagram_endpoint(lambda: _SdProtocol(self), sock=sock)
            self._sd_proto = proto
            self._sd_task = asyncio.create_task(self._offer_loop())
        print(f"[someip-feeder] ready ports={self.bound_ports} sd={self.bound_sd_port} provider={self.cfg.provider_ip} core={self.cfg.core_ip}", file=sys.stderr, flush=True)

    async def stop(self) -> None:
        if self._sd_task is not None:
            self._sd_task.cancel()
            try:
                await self._sd_task
            except asyncio.CancelledError:
                pass
            self._sd_task = None
        if self._sd_proto is not None and self._sd_proto.transport is not None:
            self._sd_proto.transport.close()
            self._sd_proto = None
        for writers in self._clients.values():
            for w in list(writers):
                w.close()
            writers.clear()
        for srv in self._servers.values():
            srv.close()
            await srv.wait_closed()
        self._servers.clear()
        if self._tx_log is not None:
            self._tx_log.flush()
            self._tx_log.close()
            self._tx_log = None

    async def _on_tcp_client(
        self, service_id: int, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        peer = writer.get_extra_info("peername")
        print(f"[someip-feeder] TCP client connected svc={service_id:#06x} peer={peer}", file=sys.stderr, flush=True)
        self._clients[service_id].add(writer)
        try:
            while True:
                chunk = await reader.read(4096)
                if not chunk:
                    break
        except (ConnectionError, asyncio.CancelledError):
            pass
        finally:
            self._clients[service_id].discard(writer)
            try:
                writer.close()
            except Exception:
                pass

    def _offers(self) -> tuple[sd.ServiceOffer, ...]:
        return (
            sd.ServiceOffer(
                service_id=tl.SERVICE_DISPLAY_SCENE,
                instance_id=INSTANCE_ID,
                port=self.bound_ports[tl.SERVICE_DISPLAY_SCENE],
            ),
            sd.ServiceOffer(
                service_id=tl.SERVICE_RENDERER_DATA,
                instance_id=INSTANCE_ID,
                port=self.bound_ports[tl.SERVICE_RENDERER_DATA],
            ),
        )

    def _send_offer(self, target: tuple[str, int]) -> None:
        if self._sd_proto is None or self._sd_proto.transport is None:
            return
        self._sd_session = sd.next_session_id(self._sd_session)
        dgram = sd.build_offer_service_sd(self._offers(), self.cfg.provider_ip, self._sd_session)
        try:
            self._sd_proto.transport.sendto(dgram, target)
            self.sd_offers_sent += 1
        except OSError:
            pass

    async def _offer_loop(self) -> None:
        while True:
            targets: list[tuple[str, int]] = []
            if self.cfg.sd_multicast:
                targets.append((self.cfg.sd_multicast, self.bound_sd_port or self.cfg.sd_port))
            if self.cfg.core_ip:
                targets.append((self.cfg.core_ip, self.bound_sd_port or self.cfg.sd_port))
            for tgt in targets:
                self._send_offer(tgt)
            await asyncio.sleep(self.cfg.offer_interval_s)

    def handle_sd_datagram(self, data: bytes, addr: tuple[str, int]) -> None:
        if self._sd_proto is None or self._sd_proto.transport is None:
            return
        try:
            entries = sd.parse_sd_message(data)
        except sd.SomeipWireError:
            return
        known = {tl.SERVICE_DISPLAY_SCENE, tl.SERVICE_RENDERER_DATA}
        need_offer = False
        for entry in entries:
            print(
                f"[someip-feeder] SD rx from={addr} type={entry.entry_type:#04x} "
                f"svc={entry.service_id:#06x} inst={entry.instance_id:#06x} eg={entry.eventgroup_id} ttl={entry.ttl}",
                file=sys.stderr,
                flush=True,
            )
            if entry.entry_type == sd.SD_ENTRY_FIND_SERVICE and (
                entry.service_id in known or entry.service_id == 0xFFFF
            ):
                need_offer = True
            elif entry.entry_type == sd.SD_ENTRY_SUBSCRIBE_EVENTGROUP and entry.service_id in known:
                self._sd_session = sd.next_session_id(self._sd_session)
                ack = sd.build_subscribe_eventgroup_ack_sd(
                    service_id=entry.service_id,
                    instance_id=entry.instance_id,
                    eventgroup_id=entry.eventgroup_id if entry.eventgroup_id is not None else EVENTGROUP_ID,
                    session_id=self._sd_session,
                    major_version=entry.major_version,
                    ttl=entry.ttl,
                    counter=entry.counter,
                )
                self._sd_proto.transport.sendto(ack, addr)
                self.sd_acks_sent += 1
        if need_offer:
            self._send_offer(addr)

    async def wait_for_subscribers(self, timeout_s: float) -> bool:
        if timeout_s <= 0.0:
            return bool(self._clients[tl.SERVICE_DISPLAY_SCENE] or self._clients[tl.SERVICE_RENDERER_DATA])
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            if self._clients[tl.SERVICE_DISPLAY_SCENE] or self._clients[tl.SERVICE_RENDERER_DATA]:
                return True
            await asyncio.sleep(0.05)
        return False

    async def publish_event(self, event: tl.FeedEvent) -> dict[str, object]:
        svc_id, ev_id, payload = tl.encode_feed_event(event)
        self._svc_sessions[svc_id] = sd.next_session_id(self._svc_sessions[svc_id])
        session_id = self._svc_sessions[svc_id]
        packet = sd.build_someip_notification(svc_id, ev_id, payload, session_id)

        dead: list[asyncio.StreamWriter] = []
        sent_to = 0
        for writer in list(self._clients[svc_id]):
            try:
                writer.write(packet)
                await writer.drain()
                sent_to += 1
            except (ConnectionError, OSError):
                dead.append(writer)
        for writer in dead:
            self._clients[svc_id].discard(writer)

        self._tx_count += 1
        record: dict[str, object] = {
            "tx_index": self._tx_count,
            "kind": event.kind,
            "service_id": f"0x{svc_id:04x}",
            "event_id": f"0x{ev_id:04x}",
            "session_id": session_id,
            "sim_time_s": event.sim_time_s,
            "t_mono_ns": time.monotonic_ns(),
            "t_real_ns": time.time_ns(),
            "payload_bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
            "clients": sent_to,
        }
        if event.kind == "scene":
            record["sequence"] = event.payload["sequence"]
            record["capture_time_sim_ms"] = event.payload["capture_time_sim_ms"]
        elif event.kind == "vehicle_speed":
            record["speed_kmh"] = event.payload["speed_kmh"]
        elif event.kind == "current_gear":
            record["gear"] = event.payload["gear"]
        else:
            record["alert"] = event.payload["alert"]
        if self._tx_log is not None:
            self._tx_log.write(json.dumps(record, sort_keys=True) + "\n")
            self._tx_log.flush()
        return record

    async def run_timeline(self, events: list[tl.FeedEvent]) -> list[dict[str, object]]:
        if not events:
            return []
        if self.cfg.wait_subscribers_s > 0.0:
            await self.wait_for_subscribers(self.cfg.wait_subscribers_s)
        rate = self.cfg.rate
        if rate <= 0.0:
            raise ValueError(f"rate must be > 0, got {rate}")
        t0_sim = events[0].sim_time_s
        t0_wall = time.monotonic()
        records: list[dict[str, object]] = []
        for ev in events:
            target_wall = t0_wall + (ev.sim_time_s - t0_sim) / rate
            delay = target_wall - time.monotonic()
            if delay > 0.0:
                await asyncio.sleep(delay)
            records.append(await self.publish_event(ev))
        if self.cfg.linger_s > 0.0:
            await asyncio.sleep(self.cfg.linger_s)
        return records


def _is_multicast(addr: str) -> bool:
    try:
        first_octet = socket.inet_aton(addr)[0]
    except OSError:
        return False
    return 224 <= first_octet <= 239


def _build_events_from_args(args: argparse.Namespace) -> list[tl.FeedEvent]:
    sources: list[list[tl.FeedEvent]] = []
    min_sim: float | None = None
    max_sim: float | None = None
    if args.scene_file:
        scenes = tl.load_scene_events(Path(args.scene_file))
        sources.append(scenes)
        if scenes and args.clip_to_scenes:
            min_sim = scenes[0].sim_time_s
            max_sim = scenes[-1].sim_time_s
    if args.score_interface:
        sources.append(
            tl.load_score_interface_events(
                Path(args.score_interface), min_sim_s=min_sim, max_sim_s=max_sim
            )
        )
    if args.fault_schedule:
        sources.append(tl.load_fault_schedule(Path(args.fault_schedule)))
    return tl.merge_timeline(sources)


async def _run_stdin_stream(feeder: SomeipFeeder, stream=None) -> int:
    import os
    import stat

    src = sys.stdin if stream is None else stream
    seq = 1
    count = 0
    use_pipe = False
    try:
        fd = src.fileno()
        mode = os.fstat(fd).st_mode
        use_pipe = stat.S_ISFIFO(mode) or stat.S_ISSOCK(mode) or stat.S_ISCHR(mode)
    except Exception:
        use_pipe = False

    if use_pipe:
        loop = asyncio.get_running_loop()
        reader = asyncio.StreamReader()
        protocol = asyncio.StreamReaderProtocol(reader)
        transport, _ = await loop.connect_read_pipe(lambda: protocol, src)
        try:
            while True:
                raw_bytes = await reader.readline()
                if not raw_bytes:
                    break
                line = raw_bytes.decode("utf-8", errors="replace").strip()
                if not line:
                    continue
                ev, seq = tl.parse_stream_record(line, seq)
                await feeder.publish_event(ev)
                count += 1
        finally:
            transport.close()
        return count

    for raw in src:
        line = raw.strip()
        if not line:
            continue
        ev, seq = tl.parse_stream_record(line, seq)
        await feeder.publish_event(ev)
        count += 1
    return count


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="INC-HMI-001 SOME/IP-SD + TCP feeder (0x4df2, 0x4df3)")
    p.add_argument("--scene-file", help="Validated scene-form JSON file (0x4df2)")
    p.add_argument("--score-interface", help="Real score_interface.jsonl for speed + collision warning (0x4df3)")
    p.add_argument("--fault-schedule", help="Optional JSON schedule for warning_unavailable/speed/warning toggles")
    p.add_argument("--clip-to-scenes", action="store_true", help="Clip score_interface events to scene sim_time span")
    p.add_argument("--stream-stdin", action="store_true", help="Read live NDJSON events from stdin")
    p.add_argument("--bind-host", default="0.0.0.0")
    p.add_argument("--provider-ip", default="192.168.98.1")
    p.add_argument("--core-ip", default="192.168.98.3")
    p.add_argument("--scene-port", type=int, default=30512)
    p.add_argument("--renderer-port", type=int, default=30513)
    p.add_argument("--sd-port", type=int, default=sd.SD_PORT)
    p.add_argument("--sd-multicast", default=sd.SD_MULTICAST)
    p.add_argument("--no-sd", action="store_true", help="Disable UDP SOME/IP-SD offers/acks")
    p.add_argument("--offer-interval-s", type=float, default=1.0)
    p.add_argument("--rate", type=float, default=1.0, help="Playback speed multiplier (1.0 = real time)")
    p.add_argument("--wait-subscribers-s", type=float, default=0.0)
    p.add_argument("--linger-s", type=float, default=0.5)
    p.add_argument("--tx-log", help="Append-only JSONL wire log path")
    p.add_argument("--dry-run", action="store_true", help="Validate timeline and wire encoding without opening sockets")
    args = p.parse_args(argv)

    if args.dry_run:
        events = _build_events_from_args(args)
        counts: dict[str, int] = {}
        total_bytes = 0
        for ev in events:
            _, _, payload = tl.encode_feed_event(ev)
            counts[ev.kind] = counts.get(ev.kind, 0) + 1
            total_bytes += len(payload)
        summary = {
            "dry_run": True,
            "event_count": len(events),
            "by_kind": counts,
            "total_payload_bytes": total_bytes,
            "sim_start_s": events[0].sim_time_s if events else None,
            "sim_end_s": events[-1].sim_time_s if events else None,
            "services": {"scene": f"0x{tl.SERVICE_DISPLAY_SCENE:04x}:{args.scene_port}",
                         "renderer": f"0x{tl.SERVICE_RENDERER_DATA:04x}:{args.renderer_port}"},
        }
        print(json.dumps(summary, indent=2, sort_keys=True))
        return 0

    cfg = FeederConfig(
        bind_host=args.bind_host,
        provider_ip=args.provider_ip,
        core_ip=args.core_ip,
        scene_port=args.scene_port,
        renderer_port=args.renderer_port,
        sd_port=args.sd_port,
        sd_multicast=args.sd_multicast,
        enable_sd=not args.no_sd,
        offer_interval_s=args.offer_interval_s,
        rate=args.rate,
        wait_subscribers_s=args.wait_subscribers_s,
        linger_s=args.linger_s,
        tx_log_path=Path(args.tx_log) if args.tx_log else None,
    )

    async def _run() -> int:
        feeder = SomeipFeeder(cfg)
        await feeder.start()
        try:
            if args.stream_stdin:
                await _run_stdin_stream(feeder)
            else:
                events = _build_events_from_args(args)
                await feeder.run_timeline(events)
        finally:
            await feeder.stop()
        return 0

    return asyncio.run(_run())


if __name__ == "__main__":
    raise SystemExit(main())
