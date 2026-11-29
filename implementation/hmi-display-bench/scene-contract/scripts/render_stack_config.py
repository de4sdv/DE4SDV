#!/usr/bin/env python3
"""Render the SDV Core vsomeip stack config with SCORE_SOMEIP_PEER, preserving prior services.

Refuses (exit 1, nothing written) if any kept service (0x4dee, 0x4df0, 0x4df1) or HMI service
(0x4df2, 0x4df3) is missing or not marked secure, or if --current carries a service/acceptance
that would change or disappear.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import pathlib
import sys

PLACEHOLDER = "__SCORE_SOMEIP_PEER__"
IDS = pathlib.Path(__file__).resolve().parent.parent / "service_ids.json"


class RenderError(ValueError):
    pass


def render(template_text: str, peer: str, current: dict | None = None) -> dict:
    ipaddress.IPv4Address(peer)
    icd = json.loads(IDS.read_text(encoding="utf-8"))["icd"]
    required = [
        *(k["service_id"] for k in icd["someip_kept"]),
        icd["someip_display_scene"]["service_id"],
        icd["someip_renderer_vehicle_data"]["service_id"],
    ]
    config = json.loads(template_text.replace(PLACEHOLDER, peer))
    merged: dict[str, dict] = {}
    for acc in config.get("acceptances", []):
        entry = merged.setdefault(acc["address"], {"address": acc["address"], "reliable": []})
        for r in acc.get("reliable", []):
            if r not in entry["reliable"]:
                entry["reliable"].append(r)
    config["acceptances"] = list(merged.values())

    services = {s["service"]: s for s in config.get("services", [])}
    missing = [s for s in required if s not in services]
    if missing:
        raise RenderError(f"rendered stack config missing {', '.join(missing)}")
    secure = {(s["service"], s["instance"]) for s in config.get("secure-services", [])}
    for sid in required:
        if (sid, services[sid]["instance"]) not in secure:
            raise RenderError(f"{sid} is not in secure-services")
    if PLACEHOLDER in json.dumps(config):
        raise RenderError("unreplaced peer placeholder remains")

    if current is not None:
        for svc in current.get("services", []):
            mine = services.get(svc["service"])
            if mine != svc:
                raise RenderError(
                    f"{svc['service']}: existing tree service would change or disappear"
                )
        for entry in current.get("secure-services", []):
            if entry not in config.get("secure-services", []):
                raise RenderError(f"{entry['service']}: existing secure-service would disappear")
        accepted = {a["address"]: a["reliable"] for a in config["acceptances"]}
        for acc in current.get("acceptances", []):
            for rel in acc.get("reliable", []):
                if rel not in accepted.get(acc["address"], []):
                    raise RenderError(
                        f"acceptance {acc['address']} {rel} of existing tree would disappear"
                    )
    return config


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render HMI SDV Core vsomeip stack config")
    parser.add_argument("--template", type=pathlib.Path, required=True)
    parser.add_argument("--peer", required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--current", type=pathlib.Path)
    args = parser.parse_args(argv)
    current = json.loads(args.current.read_text(encoding="utf-8")) if args.current else None
    try:
        rendered = render(args.template.read_text(encoding="utf-8"), args.peer, current)
    except (RenderError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    args.out.write_text(json.dumps(rendered, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
