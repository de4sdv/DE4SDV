#!/usr/bin/env python3
"""Generate AAOS SDV Core SOME/IP 0x4df4 VSIDL mapping from projected odd_bench_topology.json.

Keeps SysML v2 (via ADR 0011 projection) as the single source of truth for SOME/IP IDs,
service unit, and Data Tunnel topic without committing duplicate static JSON copies.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def render_vsidl(topology: dict, type_def_text: str) -> str:
    gn = topology["guestNotification"]
    topic = gn["dataTunnelTopic"]
    pkg, type_name = topic.rsplit(".", 1)
    svc_hex = gn["someIpServiceIdHex"]
    svc_int = int(svc_hex, 16)
    tcp_port = int(gn["someIpTcpPort"])
    inst_hex = gn["someIpInstanceIdHex"]
    grp_hex = gn["someIpEventGroupIdHex"]
    ev_hex = gn["someIpEventIdHex"]
    unit = gn["dataTunnelServiceUnit"]

    if svc_int == int(gn["collisionWarningServiceIdHex"], 16):
        raise ValueError(f"ODD SOME/IP service {svc_hex} collides with collision warning service")
    if unit == gn["collisionWarningServiceUnit"]:
        raise ValueError(f"ODD Data Tunnel unit {unit} collides with collision warning unit")
    for forb in topology.get("harnessBinding", {}).get("forbiddenMonitorWriteSomeIpHex", []):
        if svc_int == int(forb, 16):
            raise ValueError(f"ODD SOME/IP service {svc_hex} collides with forbidden service {forb}")
    for entry in gn.get("keptDisjointSomeIpServices", []):
        k_hex, k_port = str(entry).split(":", 1)
        if svc_int == int(k_hex, 16) or tcp_port == int(k_port):
            raise ValueError(f"ODD SOME/IP service {svc_hex}:{tcp_port} collides with disjoint service {entry}")

    ev_status = next(
        (e for e in topology.get("events", []) if e.get("bindingPart") == "statusNotificationEventBinding"),
        None,
    )
    if ev_status is None:
        raise ValueError("Missing statusNotificationEventBinding in topology.events")
    ver_major = int(ev_status["versionMajor"])
    ver_minor = int(ev_status["versionMinor"])

    indented_td = "\n".join(
        f"          {line}" if line.strip() else ""
        for line in type_def_text.strip().splitlines()
        if not line.lstrip().startswith("#")
    )
    return (
        "# Generated on demand by gen_odd_someip_vsidl.py from SysML-projected topology.\n"
        'package: "com.android.sdv.someip"\n\n'
        "some_ip_mapping {\n"
        "  someip_service_mapping {\n"
        f"    someip_service_id: {svc_hex}\n"
        f"    version_major: 0x{ver_major:x}\n"
        f"    version_minor: 0x{ver_minor:x}\n"
        "    instance {\n"
        f"      instance_id: {inst_hex}\n"
        f'      sdv_service_unit_parameterization {{key: 0 value: "{unit}"}}\n'
        "    }\n"
        "    instance_impl {\n"
        "      offered_event {\n"
        f"        group_id: {grp_hex}\n"
        f"        event_id: {ev_hex}\n"
        "        simple_event {\n"
        "          sdv_unit_type {\n"
        f'            package_name: "{pkg}"\n'
        '            service_bundle_name: "SomeIpBroker"\n'
        f'            type_name: "{type_name}"\n'
        "          }\n"
        "          service_unit: 0\n"
        "          message_translation_mode: REFLECTION\n"
        f"{indented_td}\n"
        "        }\n"
        "      }\n"
        "    }\n"
        "  }\n"
        "}\n"
    )


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Generate SOME/IP 0x4df4 VSIDL mapping from projected topology.")
    p.add_argument("--topology-json", type=Path, required=True)
    p.add_argument(
        "--type-def",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "interop" / "someip_type_definition.textproto",
    )
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args(argv)

    topo = json.loads(args.topology_json.read_text(encoding="utf-8"))
    rendered = render_vsidl(topo, args.type_def.read_text(encoding="utf-8"))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(rendered, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
