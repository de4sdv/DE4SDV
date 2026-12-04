#!/usr/bin/env python3
"""Project INC-EE-001 virtual E/E bench runtime manifests and case catalogue from SysML v2.

Makes the SysML v2 model (``DE4SDV_EEArchitectureVerificationEvidence``,
``DE4SDV_EEArchitecturePhysicalEERealization``,
``DE4SDV_EEArchitectureVariabilityConfiguration``,
``DE4SDV_EEArchitectureNeedsRequirements``, and
``DE4SDV_EEArchitectureFraming``) the single authoritative source of truth for
runtime configuration — with **zero** generated YAML or JSON copies committed
under ``implementation/ee-architecture-bench/``.

Offline evaluators, planners, and tests consume the projected Python structures
directly in memory (``build_topology_dict``, ``build_case_catalogue_dict``,
``render_runtime_artifacts``). Build and live-run scripts materialize ephemeral
files on demand into a session directory via ``--out-dir <dir>``:

- ``<dir>/config/topology.json``
- ``<dir>/config/vxedge/vehicle.yaml``
- ``<dir>/config/vxedge/parts.yaml``
- ``<dir>/config/mw_com_config_replayer.json``
- ``<dir>/config/mw_com_config_central_net.json``
- ``<dir>/evaluators/ee_case_catalogue.json``

The SysML extraction is lexical and fails closed: comments, ``doc`` bodies and
other non-code prose are stripped before structural matching, every referenced
System 1 compute node and link is verified against
``DE4SDV_EEArchitecturePhysicalEERealization::EEVehicleNetworkPhysicalSystem``,
every ``vxedge`` deployment attribute is extracted from SysML (zero hardcoded
role/zone mapping tables in Python), and ``--verify`` fails closed if any stray
``.yaml``/``.yml``/``.json`` file exists under ``implementation/ee-architecture-bench/``.
SysIDE remains the semantic validation authority on the model.

Usage::

    python3 scripts/generate_ee_bench_artifacts.py --verify
    python3 scripts/generate_ee_bench_artifacts.py --out-dir /tmp/ee-session/generated
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
EE_MODEL_DIR = "textual-notation-of-model/packages/features/ee"
BENCH_DIR = "implementation/ee-architecture-bench"

FRAMING_PATH = f"{EE_MODEL_DIR}/ee_architecture_framing.sysml"
NEEDS_PATH = f"{EE_MODEL_DIR}/ee_architecture_needs_requirements.sysml"
PHYSICAL_EE_PATH = f"{EE_MODEL_DIR}/ee_architecture_physical_ee_realization.sysml"
CONFIG_PATH = f"{EE_MODEL_DIR}/ee_architecture_variability_configuration.sysml"
EVIDENCE_PATH = f"{EE_MODEL_DIR}/ee_architecture_verification_evidence.sysml"

VERDICT_KINDS = ("pass", "fail", "inconclusive", "error")

NODE_DEPLOYMENT_ORDER = (
    "centralNodeDeployment",
    "actuationZoneNodeDeployment",
    "otherZoneNodeDeployment",
    "actuationEcuNodeDeployment",
)

LINK_DEPLOYMENT_ORDER = (
    "ethernetBackboneDeployment",
    "actuationZoneCanDeployment",
    "otherZoneCanDeployment",
    "directCanDeployment",
)

ROUTE_SPEC_ORDER = (
    "zoneRouteSpec",
    "directRouteSpec",
)

SCORE_BINDING_ORDER = (
    "scoreReplayerBinding",
    "scoreCentralNetBinding",
)

CONFIG_ROLE_ORDER = (
    "payloadLayoutConfigRole",
    "deploymentModelConfigRole",
    "physicalRealizationConfigRole",
    "variabilityConfigRole",
    "requirementsModelConfigRole",
    "framingModelConfigRole",
    "projectionSerializerConfigRole",
)

RUNTIME_ARTIFACT_KEYS: tuple[str, ...] = (
    "config/topology.json",
    "config/vxedge/vehicle.yaml",
    "config/vxedge/parts.yaml",
    "config/mw_com_config_replayer.json",
    "config/mw_com_config_central_net.json",
    "evaluators/ee_case_catalogue.json",
)


class GenerationError(RuntimeError):
    """Fail-closed error raised on missing, duplicate, or inconsistent SysML data."""


def strip_comments_and_docs(text: str) -> str:
    """Remove SysML /* ... */ and // comments while preserving string literals."""
    out: list[str] = []
    i = 0
    n = len(text)
    in_string = False
    while i < n:
        ch = text[i]
        if in_string:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
            continue
        if ch == '"':
            in_string = True
            out.append(ch)
            i += 1
            continue
        if text.startswith("/*", i):
            end = text.find("*/", i + 2)
            if end == -1:
                raise GenerationError("Unterminated block comment in SysML source")
            out.append(" " * (end + 2 - i))
            i = end + 2
            continue
        if text.startswith("//", i):
            end = text.find("\n", i + 2)
            if end == -1:
                break
            out.append(" " * (end - i))
            i = end
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def braced_body(code: str, header_pattern: str, *, label: str) -> str:
    """Extract the unique balanced `{ ... }` body following ``header_pattern``."""
    matches = list(re.finditer(header_pattern + r"\s*\{", code))
    if len(matches) != 1:
        raise GenerationError(
            f"Expected exactly 1 match for {label} ({header_pattern}), found {len(matches)}"
        )
    start = matches[0].end()
    depth = 1
    i = start
    in_string = False
    n = len(code)
    while i < n:
        ch = code[i]
        if in_string:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
            continue
        if ch == '"':
            in_string = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return code[start:i]
        i += 1
    raise GenerationError(f"Unbalanced braces for {label}")


def _extract_string_attr(body: str, attr_name: str, *, context: str) -> str:
    pattern = rf'\battribute\s+(?::>>\s+)?{re.escape(attr_name)}\s*=\s*"((?:[^"\\]|\\.)*)"\s*;'
    matches = re.findall(pattern, body)
    if len(matches) != 1:
        raise GenerationError(
            f"Expected exactly 1 string attribute {attr_name!r} in {context}, found {len(matches)}"
        )
    return json.loads(f'"{matches[0]}"')


def _extract_int_attr(body: str, attr_name: str, *, context: str) -> int:
    pattern = rf"\battribute\s+(?::>>\s+)?{re.escape(attr_name)}\s*=\s*(-?\d+)\s*;"
    matches = re.findall(pattern, body)
    if len(matches) != 1:
        raise GenerationError(
            f"Expected exactly 1 integer attribute {attr_name!r} in {context}, found {len(matches)}"
        )
    return int(matches[0])


def _extract_string_list_attr(body: str, attr_name: str, *, context: str) -> list[str]:
    pattern = rf"\battribute\s+(?::>>\s+)?{re.escape(attr_name)}\s*=\s*\(([^;]*)\)\s*;"
    matches = re.findall(pattern, body, re.S)
    if len(matches) != 1:
        raise GenerationError(
            f"Expected exactly 1 string-list attribute {attr_name!r} in {context}, found {len(matches)}"
        )
    raw = matches[0].strip()
    if not raw:
        return []
    items = re.findall(r'"((?:[^"\\]|\\.)*)"', raw)
    remainder = re.sub(r'"(?:[^"\\]|\\.)*"', "", raw)
    remainder = re.sub(r"[\s,]+", "", remainder)
    if remainder:
        raise GenerationError(
            f"Malformed string-list attribute {attr_name!r} in {context}: leftover {remainder!r}"
        )
    return [json.loads(f'"{item}"') for item in items]


def _extract_enum_attr(body: str, attr_name: str, enum_name: str, *, context: str) -> str:
    pattern = (
        rf"\battribute\s+(?::>>\s+)?{re.escape(attr_name)}\s*=\s*"
        rf"{re.escape(enum_name)}::(\w+)\s*;"
    )
    matches = re.findall(pattern, body)
    if len(matches) != 1:
        raise GenerationError(
            f"Expected exactly 1 enum attribute {attr_name!r} ({enum_name}) in {context}, found {len(matches)}"
        )
    return matches[0]


def _extract_ref_part_member(body: str, ref_name: str, owner_usage: str, *, context: str) -> str:
    pattern = (
        rf"\bref\s+part\s+{re.escape(ref_name)}\s+references\s+"
        rf"{re.escape(owner_usage)}\.(\w+)\s*;"
    )
    matches = re.findall(pattern, body)
    if len(matches) != 1:
        raise GenerationError(
            f"Expected exactly 1 ref part {ref_name!r} references {owner_usage}.<member> in {context}, found {len(matches)}"
        )
    return matches[0]


def _extract_enum_literals(code: str, enum_name: str) -> list[str]:
    body = braced_body(code, rf"\benum\s+def\s+{re.escape(enum_name)}\b", label=f"enum def {enum_name}")
    literals = re.findall(r"(?m)^\s*(\w+)\s*;", body)
    if not literals or len(literals) != len(set(literals)):
        raise GenerationError(f"Invalid or duplicate enum literals in {enum_name}: {literals}")
    return literals


def _extract_verdict_map(code: str, outcomes: list[str]) -> dict[str, str]:
    calc = braced_body(
        code,
        r"\bcalc\s+def\s+MapEEVehicleNetworkEvidenceOutcomeToVerdict\b",
        label="MapEEVehicleNetworkEvidenceOutcomeToVerdict",
    )
    explicit: dict[str, str] = {}
    for outcome, verdict in re.findall(
        r"outcome\s*==\s*EEVehicleNetworkEvidenceOutcome::(\w+)\s*\?\s*VerdictKind::(\w+)",
        calc,
    ):
        if outcome not in outcomes:
            raise GenerationError(f"Unknown outcome literal {outcome!r} in verdict calc")
        if verdict not in VERDICT_KINDS:
            raise GenerationError(f"Unknown VerdictKind {verdict!r} in verdict calc")
        if outcome in explicit:
            raise GenerationError(f"Duplicate verdict branch for outcome {outcome!r}")
        explicit[outcome] = verdict
    else_matches = re.findall(r"\belse\s+VerdictKind::(\w+)\s*;", calc)
    if len(else_matches) != 1 or else_matches[0] not in VERDICT_KINDS:
        raise GenerationError(f"Expected single else VerdictKind branch in verdict calc, found {else_matches}")
    default_verdict = else_matches[0]
    verdict_map = {outcome: explicit.get(outcome, default_verdict) for outcome in outcomes}
    if set(verdict_map.values()) != set(VERDICT_KINDS):
        raise GenerationError(f"Verdict map does not cover all VerdictKind literals: {verdict_map}")
    return verdict_map


def _extract_increment_and_config(framing_code: str, config_code: str) -> tuple[str, str]:
    inc_matches = re.findall(r"\boccurrence\s+<'([^']+)'>\s+eeArchitectureIncrement\b", framing_code)
    if len(inc_matches) != 1:
        raise GenerationError(f"Expected 1 INC-EE short name in framing, found {inc_matches}")
    cfg_matches = re.findall(r"\bpart\s+<'([^']+)'>\s+configuredProduct\b", config_code)
    if len(cfg_matches) != 1:
        raise GenerationError(f"Expected 1 EE-CONFIG short name in variability config, found {cfg_matches}")
    return inc_matches[0], cfg_matches[0]


def _extract_physical_system_parts(physical_code: str) -> set[str]:
    sys_body = braced_body(
        physical_code,
        r"\bpart\s+def\s+EEVehicleNetworkPhysicalSystem\b",
        label="EEVehicleNetworkPhysicalSystem",
    )
    parts = set(re.findall(r"(?m)^\s*part\s+(\w+)\s*:", sys_body))
    if not parts:
        raise GenerationError("No parts found inside EEVehicleNetworkPhysicalSystem")
    return parts


def _extract_verification_cases(evidence_code: str, needs_code: str) -> list[dict[str, Any]]:
    req_by_usage: dict[str, tuple[str, str]] = {}
    for m in re.finditer(r"\brequirement\s+<'(REQ-EE-\d+)'>\s+(\w+)\s*:\s*\w+\s*\{", needs_code):
        req_id, req_usage = m.group(1), m.group(2)
        if req_usage in req_by_usage:
            raise GenerationError(f"Duplicate requirement usage {req_usage!r}")
        req_body = braced_body(
            needs_code,
            rf"\brequirement\s+<'{re.escape(req_id)}'>\s+{re.escape(req_usage)}\s*:\s*\w+",
            label=f"requirement {req_id}",
        )
        method = _extract_string_attr(req_body, "verificationMethod", context=req_id)
        req_by_usage[req_usage] = (req_id, method)

    cases: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for m in re.finditer(r"(?m)^\s*verification\s+<'([^']+)'>\s+(\w+)\s*:\s*(\w+)\s*\{", evidence_code):
        vc_id, usage_name, def_name = m.group(1), m.group(2), m.group(3)
        if vc_id in seen_ids:
            raise GenerationError(f"Duplicate verification case {vc_id!r}")
        seen_ids.add(vc_id)
        def_body = braced_body(
            evidence_code,
            rf"\bverification\s+def\s+{re.escape(def_name)}\b",
            label=f"verification def {def_name}",
        )
        verify_matches = re.findall(r"\bverify\s+(\w+)\s*\{", def_body)
        if len(verify_matches) != 1:
            raise GenerationError(f"Expected 1 verify target in {def_name}, found {verify_matches}")
        req_usage = verify_matches[0]
        if req_usage not in req_by_usage:
            raise GenerationError(f"Verification {vc_id} references unknown requirement usage {req_usage!r}")
        req_id, req_method = req_by_usage[req_usage]

        collect_body = braced_body(def_body, r"\baction\s+collectData\b", label=f"{def_name}.collectData")
        method_matches = re.findall(r"@VerificationMethod\s*\{\s*kind\s*=\s*(\w+)\s*;\s*\}", collect_body)
        if len(method_matches) != 1 or method_matches[0] != req_method:
            raise GenerationError(
                f"Method mismatch for {vc_id}: collectData={method_matches}, requirement={req_method}"
            )
        cases.append(
            {
                "caseId": vc_id,
                "usageName": usage_name,
                "definitionName": def_name,
                "requirementId": req_id,
                "requirementUsageName": req_usage,
                "verificationMethod": req_method,
            }
        )
    if not cases:
        raise GenerationError("No verification cases extracted from SysML")
    return cases


def extract_model_snapshot(repo_root: Path = ROOT) -> dict[str, Any]:
    """Read and cross-check all INC-EE-001 SysML model facts needed for bench projection."""
    framing_code = strip_comments_and_docs((repo_root / FRAMING_PATH).read_text(encoding="utf-8"))
    needs_code = strip_comments_and_docs((repo_root / NEEDS_PATH).read_text(encoding="utf-8"))
    physical_code = strip_comments_and_docs((repo_root / PHYSICAL_EE_PATH).read_text(encoding="utf-8"))
    config_code = strip_comments_and_docs((repo_root / CONFIG_PATH).read_text(encoding="utf-8"))
    evidence_code = strip_comments_and_docs((repo_root / EVIDENCE_PATH).read_text(encoding="utf-8"))

    increment_id, configuration_id = _extract_increment_and_config(framing_code, config_code)
    sys1_parts = _extract_physical_system_parts(physical_code)

    scenarios = _extract_enum_literals(evidence_code, "EEVehicleNetworkScenarioIdentity")
    routes = _extract_enum_literals(evidence_code, "EEVehicleNetworkRouteIdentity")
    outcomes = _extract_enum_literals(evidence_code, "EEVehicleNetworkEvidenceOutcome")
    verdict_map = _extract_verdict_map(evidence_code, outcomes)
    cases = _extract_verification_cases(evidence_code, needs_code)

    topo_body = braced_body(
        evidence_code,
        r"\bpart\s+eeBenchRuntimeTopology\s*:\s*EEBenchRuntimeTopology\b",
        label="eeBenchRuntimeTopology",
    )

    vxedge = {
        "apiVersion": _extract_string_attr(topo_body, "vxedgeApiVersion", context="eeBenchRuntimeTopology"),
        "version": _extract_string_attr(topo_body, "vxedgeVersion", context="eeBenchRuntimeTopology"),
        "vehicleName": _extract_string_attr(topo_body, "vehicleName", context="eeBenchRuntimeTopology"),
        "vehicleClass": _extract_string_attr(topo_body, "vehicleClass", context="eeBenchRuntimeTopology"),
        "vehicleSubtype": _extract_string_attr(topo_body, "vehicleSubtype", context="eeBenchRuntimeTopology"),
        "baselineId": _extract_string_attr(topo_body, "baselineId", context="eeBenchRuntimeTopology"),
        "vehicleDescription": _extract_string_attr(topo_body, "vehicleDescription", context="eeBenchRuntimeTopology"),
        "ethernetBridge": _extract_string_attr(topo_body, "ethernetBridge", context="eeBenchRuntimeTopology"),
        "ethernetSubnet": _extract_string_attr(topo_body, "ethernetSubnet", context="eeBenchRuntimeTopology"),
        "ethernetSliceId": _extract_string_attr(topo_body, "ethernetSliceId", context="eeBenchRuntimeTopology"),
        "ethernetSliceDescription": _extract_string_attr(
            topo_body, "ethernetSliceDescription", context="eeBenchRuntimeTopology"
        ),
    }

    nodes: list[dict[str, Any]] = []
    node_ids: set[str] = set()
    for part_name in NODE_DEPLOYMENT_ORDER:
        body = braced_body(topo_body, rf"\bpart\s+:>>\s+{re.escape(part_name)}\b", label=part_name)
        sys1_node = _extract_ref_part_member(body, "realizedNode", "eeVehicleNetworkPhysicalSystem", context=part_name)
        if sys1_node not in sys1_parts:
            raise GenerationError(
                f"{part_name} references unknown System 1 node {sys1_node!r} (known: {sorted(sys1_parts)})"
            )
        if sys1_node in node_ids:
            raise GenerationError(f"Duplicate System 1 node deployment {sys1_node!r}")
        node_ids.add(sys1_node)
        ip_cidr = _extract_string_attr(body, "backboneIpCidr", context=part_name)
        eth_port = _extract_string_attr(body, "ethernetPort", context=part_name)
        port = _extract_int_attr(body, "backbonePort", context=part_name)
        if ip_cidr and not eth_port:
            raise GenerationError(f"{part_name} declares backboneIpCidr without ethernetPort")
        nodes.append(
            {
                "id": sys1_node,
                "deviceId": _extract_string_attr(body, "deviceId", context=part_name),
                "role": _extract_string_attr(body, "nodeRole", context=part_name),
                "vxedgeRole": _extract_string_attr(body, "vxedgeRole", context=part_name),
                "vxedgeZone": _extract_string_attr(body, "vxedgeZone", context=part_name),
                "vxedgeFunctionId": _extract_string_attr(body, "vxedgeFunctionId", context=part_name),
                "backend": _extract_string_attr(body, "backend", context=part_name),
                "networkSlice": _extract_string_attr(body, "networkSlice", context=part_name),
                "ethernetPort": eth_port if eth_port else None,
                "backboneIp": ip_cidr if ip_cidr else None,
                "backbonePort": port if port > 0 else None,
                "canInterfaces": _extract_string_list_attr(body, "canInterfaces", context=part_name),
                "containerPartId": _extract_string_attr(body, "containerPartId", context=part_name),
                "containerImageRef": _extract_string_attr(body, "containerImageRef", context=part_name),
                "containerCapabilities": _extract_string_list_attr(
                    body, "containerCapabilities", context=part_name
                ),
            }
        )

    links: list[dict[str, Any]] = []
    link_ids: set[str] = set()
    for part_name in LINK_DEPLOYMENT_ORDER:
        body = braced_body(topo_body, rf"\bpart\s+:>>\s+{re.escape(part_name)}\b", label=part_name)
        sys1_link = _extract_ref_part_member(body, "realizedLink", "eeVehicleNetworkPhysicalSystem", context=part_name)
        if sys1_link not in sys1_parts:
            raise GenerationError(
                f"{part_name} references unknown System 1 link {sys1_link!r} (known: {sorted(sys1_parts)})"
            )
        if sys1_link in link_ids:
            raise GenerationError(f"Duplicate System 1 link deployment {sys1_link!r}")
        link_ids.add(sys1_link)
        endpoints = _extract_string_list_attr(body, "endpoints", context=part_name)
        unknown_eps = [ep for ep in endpoints if ep not in node_ids]
        if unknown_eps:
            raise GenerationError(f"{part_name} references unknown endpoint node(s): {unknown_eps}")
        links.append(
            {
                "id": sys1_link,
                "kind": _extract_string_attr(body, "linkKind", context=part_name),
                "protocol": _extract_string_attr(body, "protocol", context=part_name),
                "mtu": _extract_int_attr(body, "mtu", context=part_name),
                "payloadBytes": _extract_int_attr(body, "payloadBytes", context=part_name),
                "endpoints": endpoints,
            }
        )

    route_paths: dict[str, list[str]] = {}
    valid_hop_ids = node_ids | link_ids
    for part_name in ROUTE_SPEC_ORDER:
        body = braced_body(topo_body, rf"\bpart\s+:>>\s+{re.escape(part_name)}\b", label=part_name)
        route_lit = _extract_enum_attr(body, "route", "EEVehicleNetworkRouteIdentity", context=part_name)
        if route_lit not in routes:
            raise GenerationError(f"{part_name} uses unknown route literal {route_lit!r}")
        if route_lit in route_paths:
            raise GenerationError(f"Duplicate route spec for {route_lit!r}")
        hops = _extract_string_list_attr(body, "hopElements", context=part_name)
        unknown_hops = [hop for hop in hops if hop not in valid_hop_ids]
        if unknown_hops:
            raise GenerationError(f"{part_name} references unknown hop element(s): {unknown_hops}")
        route_paths[route_lit] = hops
    if set(route_paths) != set(routes):
        raise GenerationError(
            f"Route specs {sorted(route_paths)} do not match EEVehicleNetworkRouteIdentity {routes}"
        )

    score_bindings: list[dict[str, Any]] = []
    seen_app_ids: set[int] = set()
    for part_name in SCORE_BINDING_ORDER:
        body = braced_body(topo_body, rf"\bpart\s+:>>\s+{re.escape(part_name)}\b", label=part_name)
        app_id = _extract_int_attr(body, "applicationId", context=part_name)
        if app_id in seen_app_ids:
            raise GenerationError(f"Duplicate Eclipse S-CORE applicationId {app_id}")
        seen_app_ids.add(app_id)
        score_bindings.append(
            {
                "configRole": _extract_string_attr(body, "configRole", context=part_name),
                "outputFilename": _extract_string_attr(body, "outputFilename", context=part_name),
                "applicationId": app_id,
                "serviceTypeName": _extract_string_attr(body, "serviceTypeName", context=part_name),
                "versionMajor": _extract_int_attr(body, "versionMajor", context=part_name),
                "versionMinor": _extract_int_attr(body, "versionMinor", context=part_name),
                "transportBinding": _extract_string_attr(body, "transportBinding", context=part_name),
                "serviceId": _extract_int_attr(body, "serviceId", context=part_name),
                "eventName": _extract_string_attr(body, "eventName", context=part_name),
                "eventId": _extract_int_attr(body, "eventId", context=part_name),
                "instanceSpecifier": _extract_string_attr(body, "instanceSpecifier", context=part_name),
                "instanceId": _extract_int_attr(body, "instanceId", context=part_name),
                "libraryAsilLiteral": _extract_string_attr(body, "libraryAsilLiteral", context=part_name),
                "numberOfSampleSlots": _extract_int_attr(body, "numberOfSampleSlots", context=part_name),
                "maxSubscribers": _extract_int_attr(body, "maxSubscribers", context=part_name),
                "scoreCommunicationVersion": _extract_string_attr(
                    body, "scoreCommunicationVersion", context=part_name
                ),
                "scoreBaselibsVersion": _extract_string_attr(
                    body, "scoreBaselibsVersion", context=part_name
                ),
            }
        )

    stream_body = braced_body(
        topo_body,
        r"\bpart\s+:>>\s+recordedCommandStreamBinding\b",
        label="recordedCommandStreamBinding",
    )
    recorded_stream = {
        "sourceIncrement": _extract_string_attr(stream_body, "sourceIncrement", context="recordedCommandStreamBinding"),
        "sourceRunIdentity": _extract_string_attr(
            stream_body, "sourceRunIdentity", context="recordedCommandStreamBinding"
        ),
        "sourceArtifactPath": _extract_string_attr(
            stream_body, "sourceArtifactPath", context="recordedCommandStreamBinding"
        ),
        "streamSha256": _extract_string_attr(stream_body, "streamSha256", context="recordedCommandStreamBinding"),
        "acceptedCommandCount": _extract_int_attr(
            stream_body, "acceptedCommandCount", context="recordedCommandStreamBinding"
        ),
        "commandPayloadBytes": _extract_int_attr(
            stream_body, "commandPayloadBytes", context="recordedCommandStreamBinding"
        ),
        "checkAlgorithm": _extract_string_attr(stream_body, "checkAlgorithm", context="recordedCommandStreamBinding"),
    }

    config_roles: list[dict[str, str]] = []
    for part_name in CONFIG_ROLE_ORDER:
        body = braced_body(topo_body, rf"\bpart\s+:>>\s+{re.escape(part_name)}\b", label=part_name)
        config_roles.append(
            {
                "roleName": _extract_string_attr(body, "roleName", context=part_name),
                "repoPath": _extract_string_attr(body, "repoPath", context=part_name),
            }
        )

    return {
        "increment": increment_id,
        "configurationIdentity": configuration_id,
        "vxedge": vxedge,
        "nodes": nodes,
        "links": links,
        "routes": route_paths,
        "routeLiterals": routes,
        "scenarioLiterals": scenarios,
        "outcomeLiterals": outcomes,
        "verdictMap": verdict_map,
        "verificationCases": cases,
        "scoreBindings": score_bindings,
        "recordedStream": recorded_stream,
        "configurationRoles": config_roles,
    }


def _build_topology_doc(snapshot: dict[str, Any]) -> dict[str, Any]:
    central_score = next(
        b for b in snapshot["scoreBindings"] if b["configRole"] == "central_network_subscriber"
    )
    topo_nodes = []
    for node in snapshot["nodes"]:
        entry: dict[str, Any] = {
            "id": node["id"],
            "role": node["role"],
            "deviceId": node["deviceId"],
            "vxedgeRole": node["vxedgeRole"],
            "vxedgeZone": node["vxedgeZone"],
            "vxedgeFunctionId": node["vxedgeFunctionId"],
            "ethernetPort": node["ethernetPort"],
            "backboneIp": node["backboneIp"],
            "backbonePort": node["backbonePort"],
            "canInterfaces": node["canInterfaces"],
        }
        if node["role"] == "central_computer":
            entry["scoreIngressServiceId"] = central_score["serviceId"]
            entry["scoreInstanceSpecifier"] = central_score["instanceSpecifier"]
        topo_nodes.append(entry)

    topo_links = [
        {
            "id": link["id"],
            "kind": link["kind"],
            "protocol": link["protocol"],
            "mtu": link["mtu"],
            "payloadBytes": link["payloadBytes"],
            "endpoints": link["endpoints"],
        }
        for link in snapshot["links"]
    ]

    return {
        "schema": "de4sdv.ee_architecture_topology.v1",
        "generatedFrom": EVIDENCE_PATH,
        "materializeCommand": "python3 scripts/generate_ee_bench_artifacts.py --out-dir <dir>",
        "increment": snapshot["increment"],
        "configurationIdentity": snapshot["configurationIdentity"],
        "scoreRuntime": {
            "scoreCommunicationVersion": central_score["scoreCommunicationVersion"],
            "scoreBaselibsVersion": central_score["scoreBaselibsVersion"],
            "serviceId": central_score["serviceId"],
            "instanceSpecifier": central_score["instanceSpecifier"],
        },
        "recordedCommandStream": snapshot["recordedStream"],
        "configurationRoles": snapshot["configurationRoles"],
        "nodes": topo_nodes,
        "links": topo_links,
        "routes": snapshot["routes"],
    }


def _build_case_catalogue_doc(snapshot: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema": "de4sdv.ee.case-catalogue.v1",
        "generatedFrom": [FRAMING_PATH, NEEDS_PATH, CONFIG_PATH, EVIDENCE_PATH],
        "materializeCommand": "python3 scripts/generate_ee_bench_artifacts.py --out-dir <dir>",
        "increment": snapshot["increment"],
        "configurationIdentity": snapshot["configurationIdentity"],
        "scenarios": snapshot["scenarioLiterals"],
        "routes": snapshot["routeLiterals"],
        "outcomes": snapshot["outcomeLiterals"],
        "verdictMap": snapshot["verdictMap"],
        "cases": snapshot["verificationCases"],
    }


def build_topology_dict(repo_root: Path = ROOT) -> dict[str, Any]:
    """Project the dual-route topology dictionary directly in memory from SysML v2."""
    return _build_topology_doc(extract_model_snapshot(repo_root))


def build_case_catalogue_dict(repo_root: Path = ROOT) -> dict[str, Any]:
    """Project the VC-EE-001..VC-EE-010 case catalogue dictionary directly in memory from SysML v2."""
    return _build_case_catalogue_doc(extract_model_snapshot(repo_root))


def _render_topology_json(snapshot: dict[str, Any]) -> str:
    return json.dumps(_build_topology_doc(snapshot), indent=2) + "\n"


def _render_vxedge_vehicle_yaml(snapshot: dict[str, Any]) -> str:
    vx = snapshot["vxedge"]
    zones: dict[str, dict[str, Any]] = {}
    devices: dict[str, dict[str, str]] = {}
    functions: dict[str, dict[str, str]] = {}
    links: list[dict[str, Any]] = []

    for node in snapshot["nodes"]:
        dev_id = node["deviceId"]
        vx_role = node["vxedgeRole"]
        vx_zone = node["vxedgeZone"]
        fn_id = node["vxedgeFunctionId"]
        zones.setdefault(vx_zone, {})
        devices[dev_id] = {
            "role": vx_role,
            "zone": vx_zone,
            "backend": node["backend"],
        }
        functions[fn_id] = {"deployed_on": dev_id}
        if node["backboneIp"]:
            if not node["ethernetPort"]:
                raise GenerationError(f"Node {dev_id!r} declares backboneIp without ethernetPort")
            links.append(
                {
                    "id": f"link-{dev_id}",
                    "endpoints": [
                        {
                            "node": dev_id,
                            "port": node["ethernetPort"],
                            "ip": node["backboneIp"],
                        }
                    ],
                    "slice": node["networkSlice"],
                }
            )

    payload = {
        "kind": "vehicle",
        "id": vx["vehicleName"],
        "class": vx["vehicleClass"],
        "subtype": vx["vehicleSubtype"],
        "zones": zones,
        "devices": devices,
        "functions": functions,
        "links": links,
    }
    header = (
        "# EPHEMERAL RUNTIME PROJECTION - DO NOT COMMIT TO REPOSITORY.\n"
        f"# Source: {EVIDENCE_PATH} (eeBenchRuntimeTopology)\n"
        "# Materialize: python3 scripts/generate_ee_bench_artifacts.py --out-dir <dir>\n"
    )
    return header + yaml.safe_dump(payload, sort_keys=False, width=100)


def _render_vxedge_parts_yaml(snapshot: dict[str, Any]) -> str:
    vx = snapshot["vxedge"]
    parts_by_id: dict[str, dict[str, Any]] = {}
    part_order: list[str] = []
    for node in snapshot["nodes"]:
        pid = node["containerPartId"]
        fn_id = node["vxedgeFunctionId"]
        if pid not in parts_by_id:
            part_order.append(pid)
            parts_by_id[pid] = {
                "ref": node["containerImageRef"],
                "target_ids": [fn_id],
                "run": {"cap_add": list(node["containerCapabilities"])},
            }
        else:
            existing = parts_by_id[pid]
            if existing["ref"] != node["containerImageRef"]:
                raise GenerationError(f"Conflicting containerImageRef for part {pid!r}")
            if existing["run"]["cap_add"] != list(node["containerCapabilities"]):
                raise GenerationError(f"Conflicting containerCapabilities for part {pid!r}")
            existing["target_ids"].append(fn_id)

    payload = {
        "kind": "baseline",
        "id": vx["baselineId"],
        "parts": [parts_by_id[pid] for pid in part_order],
    }
    header = (
        "# EPHEMERAL RUNTIME PROJECTION - DO NOT COMMIT TO REPOSITORY.\n"
        f"# Source: {EVIDENCE_PATH} (eeBenchRuntimeTopology)\n"
        "# Materialize: python3 scripts/generate_ee_bench_artifacts.py --out-dir <dir>\n"
    )
    return header + yaml.safe_dump(payload, sort_keys=False, width=100)


def _render_mw_com_config_json(binding: dict[str, Any]) -> str:
    doc = {
        "serviceTypes": [
            {
                "serviceTypeName": binding["serviceTypeName"],
                "version": {
                    "major": binding["versionMajor"],
                    "minor": binding["versionMinor"],
                },
                "bindings": [
                    {
                        "binding": binding["transportBinding"],
                        "serviceId": binding["serviceId"],
                        "events": [
                            {
                                "eventName": binding["eventName"],
                                "eventId": binding["eventId"],
                            }
                        ],
                    }
                ],
            }
        ],
        "serviceInstances": [
            {
                "instanceSpecifier": binding["instanceSpecifier"],
                "serviceTypeName": binding["serviceTypeName"],
                "version": {
                    "major": binding["versionMajor"],
                    "minor": binding["versionMinor"],
                },
                "instances": [
                    {
                        "instanceId": binding["instanceId"],
                        "asil-level": binding["libraryAsilLiteral"],
                        "binding": binding["transportBinding"],
                        "events": [
                            {
                                "eventName": binding["eventName"],
                                "numberOfSampleSlots": binding["numberOfSampleSlots"],
                                "maxSubscribers": binding["maxSubscribers"],
                            }
                        ],
                    }
                ],
            }
        ],
        "global": {
            "asil-level": binding["libraryAsilLiteral"],
            "applicationID": binding["applicationId"],
        },
    }
    return json.dumps(doc, indent=4) + "\n"


def _render_case_catalogue_json(snapshot: dict[str, Any]) -> str:
    return json.dumps(_build_case_catalogue_doc(snapshot), indent=2) + "\n"


def render_runtime_artifacts(repo_root: Path = ROOT) -> dict[str, str]:
    """Project all 6 ephemeral runtime files as ``{out_rel_path: content}``."""
    snapshot = extract_model_snapshot(repo_root)
    outputs: dict[str, str] = {
        "config/topology.json": _render_topology_json(snapshot),
        "config/vxedge/vehicle.yaml": _render_vxedge_vehicle_yaml(snapshot),
        "config/vxedge/parts.yaml": _render_vxedge_parts_yaml(snapshot),
        "evaluators/ee_case_catalogue.json": _render_case_catalogue_json(snapshot),
    }
    for binding in snapshot["scoreBindings"]:
        outputs[f"config/{binding['outputFilename']}"] = _render_mw_com_config_json(binding)
    if set(outputs) != set(RUNTIME_ARTIFACT_KEYS):
        raise GenerationError(
            f"Projected runtime keys {sorted(outputs)} != expected {sorted(RUNTIME_ARTIFACT_KEYS)}"
        )
    return outputs


def write_runtime_artifacts(out_dir: Path, repo_root: Path = ROOT) -> dict[str, str]:
    """Materialize all 6 runtime files into ``out_dir`` and return ``{rel_path: sha256}``."""
    resolved_out = out_dir.resolve()
    bench_abs = (repo_root / BENCH_DIR).resolve()
    if resolved_out == bench_abs or bench_abs in resolved_out.parents:
        raise GenerationError(
            f"Refusing to materialize ephemeral runtime files inside {BENCH_DIR}: {resolved_out}"
        )
    outputs = render_runtime_artifacts(repo_root)
    digests: dict[str, str] = {}
    for rel, content in sorted(outputs.items()):
        path = resolved_out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = content.encode("utf-8")
        path.write_bytes(raw)
        digests[rel] = hashlib.sha256(raw).hexdigest()
    return digests


def find_forbidden_committed_artifacts(repo_root: Path = ROOT) -> list[str]:
    """Return any stray YAML/JSON files present under ``implementation/ee-architecture-bench``.

    Retained Phase 10b verification evidence under ``evidence/`` is permitted;
    generated configuration manifests (``config/``) and case catalogues
    (``evaluators/``) must never be committed.
    """
    bench_root = repo_root / BENCH_DIR
    if not bench_root.is_dir():
        return []
    evidence_root = bench_root / "evidence"
    found: list[str] = []
    for path in sorted(bench_root.rglob("*")):
        if not path.is_file():
            continue
        if evidence_root in path.parents:
            continue
        if path.suffix.lower() in {".yaml", ".yml", ".json"}:
            found.append(str(path.relative_to(repo_root)))
    return found


def verify_sysml_projection(repo_root: Path = ROOT) -> dict[str, str]:
    """Fail-closed check: SysML extracts cleanly, projects valid YAML/JSON, and zero copies sit in repo."""
    snapshot = extract_model_snapshot(repo_root)
    missing_roles = [
        role["repoPath"]
        for role in snapshot["configurationRoles"]
        if not (repo_root / role["repoPath"]).is_file()
    ]
    if missing_roles:
        raise GenerationError(f"Missing authoritative configurationRole file(s): {missing_roles}")

    outputs = render_runtime_artifacts(repo_root)
    # Parse every projected document and verify structural cross-references.
    vehicle = yaml.safe_load(outputs["config/vxedge/vehicle.yaml"])
    parts = yaml.safe_load(outputs["config/vxedge/parts.yaml"])
    topo = json.loads(outputs["config/topology.json"])
    catalogue = json.loads(outputs["evaluators/ee_case_catalogue.json"])
    rep = json.loads(outputs["config/mw_com_config_replayer.json"])
    sub = json.loads(outputs["config/mw_com_config_central_net.json"])

    if vehicle["kind"] != "vehicle" or parts["kind"] != "baseline":
        raise GenerationError("Projected vxedge manifests failed kind check")
    for fn_id, fn_spec in vehicle["functions"].items():
        if fn_spec["deployed_on"] not in vehicle["devices"]:
            raise GenerationError(f"Function {fn_id!r} references unknown device {fn_spec['deployed_on']!r}")
    for part in parts["parts"]:
        for tid in part["target_ids"]:
            if tid not in vehicle["functions"]:
                raise GenerationError(f"Baseline part target_id {tid!r} missing from vehicle.yaml functions")
    if rep["global"]["applicationID"] == sub["global"]["applicationID"]:
        raise GenerationError("S-CORE replayer and central subscriber must have distinct applicationIDs")
    if len(catalogue["cases"]) != 10 or len(topo["nodes"]) != 4 or len(topo["links"]) != 4:
        raise GenerationError("Projected topology/catalogue cardinality mismatch")

    stray = find_forbidden_committed_artifacts(repo_root)
    if stray:
        raise GenerationError(
            f"Forbidden generated YAML/JSON file(s) found under {BENCH_DIR}: {stray}. "
            "SysML v2 is the sole committed source of truth; materialize ephemerally via --out-dir."
        )

    return {
        rel: hashlib.sha256(content.encode("utf-8")).hexdigest()
        for rel, content in sorted(outputs.items())
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--verify",
        action="store_true",
        help="Verify SysML extraction, in-memory projection, and absence of committed YAML/JSON copies",
    )
    mode.add_argument(
        "--out-dir",
        type=Path,
        help="Materialize all 6 ephemeral runtime manifests and case catalogue into this directory",
    )
    parser.add_argument("--repo-root", type=Path, default=ROOT, help="Repository root override")
    args = parser.parse_args(argv)

    try:
        if args.verify:
            digests = verify_sysml_projection(args.repo_root)
            print(
                f"Verified SysML projection for {len(digests)} ephemeral runtime artifact(s) "
                f"(0 committed YAML/JSON copies under {BENCH_DIR})."
            )
            return 0
        digests = write_runtime_artifacts(args.out_dir, args.repo_root)
        for rel, sha in sorted(digests.items()):
            print(f"[materialize] {rel} sha256={sha}")
        return 0
    except GenerationError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
