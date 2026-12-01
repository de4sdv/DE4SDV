#!/usr/bin/env python3
"""Generate interop/de4sdv_hmi_display_scene.vsidl from service_ids.json and type definitions.

Usage:
    python3 scripts/gen_scene_someip_vsidl.py          # write generated VSIDL
    python3 scripts/gen_scene_someip_vsidl.py --check  # exit 1 if stale
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import textwrap

ROOT = pathlib.Path(__file__).resolve().parent.parent
IDS = ROOT / "service_ids.json"
SCENE_TYPE = ROOT / "interop" / "someip_type_definition.textproto"
RENDERER_TYPES = ROOT / "interop" / "renderer_vehicle_data_type_definitions.textproto"
PROTO = ROOT / "contract" / "de4sdv_hmi_display_scene.proto"
OUT = ROOT / "interop" / "de4sdv_hmi_display_scene.vsidl"
TYPE_INDENT = " " * 10


def _strip_comments(text: str) -> str:
    return "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#")).strip()


def _extract_scene_type() -> str:
    block = _strip_comments(SCENE_TYPE.read_text(encoding="utf-8"))
    if not block.startswith("type_definition {") or not block.endswith("}"):
        raise SystemExit(f"{SCENE_TYPE} must contain one type_definition block")
    field_names = re.findall(r'field_name:\s*"([^"]+)"', block)
    proto_fields = re.findall(
        r"^\s*(?:repeated\s+)?(?:uint32|float)\s+(\w+)\s*=\s*\d+",
        PROTO.read_text(encoding="utf-8"),
        re.M,
    )
    if field_names != proto_fields:
        raise SystemExit(f"field mismatch: textproto={field_names} proto={proto_fields}")
    return textwrap.indent(block, TYPE_INDENT)


def _extract_renderer_types() -> dict[str, str]:
    raw = RENDERER_TYPES.read_text(encoding="utf-8")
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for ln in raw.splitlines():
        m = re.match(r"^#\s*EVENT:\s*(\w+)\s*$", ln.strip())
        if m:
            current = m.group(1)
            sections[current] = []
            continue
        if current is not None and not ln.lstrip().startswith("#"):
            sections[current].append(ln)
    result: dict[str, str] = {}
    for key, lines in sections.items():
        block = "\n".join(lines).strip()
        if not block.startswith("type_definition {") or not block.endswith("}"):
            raise SystemExit(f"{RENDERER_TYPES}: invalid block for {key}")
        result[key] = textwrap.indent(block, TYPE_INDENT)
    return result


def render() -> str:
    data = json.loads(IDS.read_text(encoding="utf-8"))
    icd = data["icd"]
    broker = data["lane_choices"]["sdv_core_broker"]["bundle"]
    scene_si = icd["someip_display_scene"]
    tunnel = icd["data_tunnel"]
    scene_pkg, scene_type = tunnel["message"].rsplit(".", 1)
    scene_td = _extract_scene_type()

    rend_si = icd["someip_renderer_vehicle_data"]
    rend_bundle = rend_si["publisher_bundle"]
    rend_tds = _extract_renderer_types()

    unit_params = "\n".join(
        f"""      sdv_topic_parameterization {{
        key: {idx}
        value {{
          topic: "{ev['topic']}"
          capacity: {ev['capacity']}
        }}
      }}"""
        for idx, ev in enumerate(rend_si["events"])
    )
    event_blocks: list[str] = []
    for idx, ev in enumerate(rend_si["events"]):
        pkg, typ = ev["message"].rsplit(".", 1)
        td_key = ev["name"] if ev["name"] in rend_tds else "telltale_alert"
        event_blocks.append(
            f"""    instance_impl {{
      offered_event {{
        # {ev['name']}
        group_id: {rend_si['eventgroup_id']}
        event_id: {ev['event_id']}
        simple_event {{
          sdv_unit_type {{
            package_name: "{pkg}"
            type_name: "{typ}"
          }}
          topic: {idx}
          message_translation_mode: REFLECTION
{rend_tds[td_key]}
        }}
      }}
    }}"""
        )

    events_joined = "\n".join(event_blocks)
    return f"""# DE4SDV INC-HMI-001, the HMI display bench: SOME/IP mapping (VSIDL, REFLECTION).
# Draft, bench-only, not yet validated. GENERATED FILE: do not edit; regenerate with
#   python3 scripts/gen_scene_someip_vsidl.py
# from service_ids.json, interop/someip_type_definition.textproto, and
# interop/renderer_vehicle_data_type_definitions.textproto.

package: "com.android.sdv.someip"

some_ip_mapping {{
  someip_service_mapping {{
    someip_service_id: {scene_si['service_id']}
    version_major: 0x1
    version_minor: 0x0
    instance {{
      instance_id: {scene_si['instance_id']}
      sdv_service_unit_parameterization {{key: 0 value: "{tunnel['service_unit']}"}}
    }}
    instance_impl {{
      offered_event {{
        # DisplaySceneMessage (MAP-HMI-SCENE)
        group_id: {scene_si['eventgroup_id']}
        event_id: {scene_si['event_id']}
        simple_event {{
          sdv_unit_type {{
            package_name: "{scene_pkg}"
            service_bundle_name: "{broker}"
            type_name: "{scene_type}"
          }}
          service_unit: 0
          message_translation_mode: REFLECTION
{scene_td}
        }}
      }}
    }}
  }}

}}

some_ip_mapping {{
  someip_service_mapping {{
    someip_service_id: {rend_si['service_id']}
    version_major: 0x1
    version_minor: 0x0
    instance {{
      instance_id: {rend_si['instance_id']}
{unit_params}
    }}
{events_joined}
  }}
}}
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate HMI SOME/IP VSIDL mapping")
    parser.add_argument("--check", action="store_true", help="Exit 1 if output is stale")
    args = parser.parse_args(argv)
    rendered = render()
    if args.check:
        if not OUT.is_file() or OUT.read_text(encoding="utf-8") != rendered:
            print(f"ERROR: {OUT} is stale; run python3 scripts/gen_scene_someip_vsidl.py", file=sys.stderr)
            return 1
        return 0
    OUT.write_text(rendered, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
