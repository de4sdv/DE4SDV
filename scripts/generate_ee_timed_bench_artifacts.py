#!/usr/bin/env python3
"""Project living E/E vehicle-network virtual bench manifests and case catalogue from SysML v2.

Makes the living E/E SysML v2 model (``DE4SDV_VehicleNetworkVerification``,
``DE4SDV_VehiclePhysicalArchitecture``,
``DE4SDV_PlatformPhysicalSoftwareRealization``,
``DE4SDV_VehicleNetworkPhysicalEERealization``,
``DE4SDV_VehicleNetworkPhysicalSoftwareRealization``,
``DE4SDV_VehicleNetworkNeedsRequirements``, and
``DE4SDV_VehicleNetworkSystem``) the single authoritative source of truth for
runtime configuration — with **zero** generated YAML or JSON copies committed
under ``implementation/ee-network-timing-bench/``.

Offline evaluators, planners, and tests consume the projected Python structures
directly in memory (``build_topology_dict``, ``build_case_catalogue_dict``,
``render_runtime_artifacts``). Build and live-run scripts materialize ephemeral
files on demand into a session directory via ``--out-dir <dir>``:

- ``<dir>/config/topology.json``
- ``<dir>/config/vxedge/vehicle.yaml``
- ``<dir>/config/vxedge/parts.yaml``
- ``<dir>/config/mw_com_config_replayer.json``
- ``<dir>/config/mw_com_config_central_net.json``
- ``<dir>/evaluators/ee_timed_case_catalogue.json``

The SysML extraction is lexical and fails closed: comments and ``doc`` bodies
are stripped while preserving string literals. Deployments reference the
composed network. Its central role must bind to the vehicle computer, and
the other nodes and links must be owned network parts. The platform software
file is a digest input, not a selection of a concrete OS or runtime. In addition,
every ``hopElements`` entry is verified to be a deployed internal node or link,
every ``vxedge``, shaping, load, clock-sync, and campaign-schedule attribute is
extracted from SysML, and ``--verify`` fails closed if any stray ``.yaml``,
``.yml``, or ``.json`` file exists under ``implementation/ee-network-timing-bench/``
outside ``evidence/``. SysIDE remains the semantic validation authority.

Usage::

    python3 scripts/generate_ee_timed_bench_artifacts.py --verify
    python3 scripts/generate_ee_timed_bench_artifacts.py --out-dir /tmp/ee-timed-session/generated
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from collections.abc import Sequence, Set as AbstractSet
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
EE_MODEL_DIR = "textual-notation-of-model/packages/shared-assets/ee-vehicle-network"
VERIF_MODEL_DIR = "textual-notation-of-model/packages/shared-assets/verification"
BENCH_DIR = "implementation/ee-network-timing-bench"

SYSTEM_PATH = f"{EE_MODEL_DIR}/ee_vehicle_network_system.sysml"
NEEDS_PATH = f"{EE_MODEL_DIR}/ee_vehicle_network_needs_requirements.sysml"
PHYSICAL_EE_PATH = f"{EE_MODEL_DIR}/ee_vehicle_network_physical_ee_realization.sysml"
PHYSICAL_SW_PATH = f"{EE_MODEL_DIR}/ee_vehicle_network_physical_software_realization.sysml"
VEHICLE_PATH = "textual-notation-of-model/packages/shared-assets/vehicle/vehicle_physical_architecture.sysml"
PLATFORM_PATH = "textual-notation-of-model/packages/shared-assets/platform-software/platform_physical_software_realization.sysml"
NETWORK_USAGE = "vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization"
EVIDENCE_PATH = f"{VERIF_MODEL_DIR}/ee_verification.sysml"

VERDICT_KINDS = ("pass", "fail", "inconclusive", "error")

# The four replay binaries implement fixed protocol directions. Reject a
# different deployment instead of relabelling a central-led run as zonal.
BENCH_CLOCK_ROLES = {
    "centralNodeDeployment": "gptp_grandmaster_and_direct_cantsyn_master",
    "actuationZoneNodeDeployment": "gptp_follower_and_zone_cantsyn_master",
    "otherZoneNodeDeployment": "gptp_follower",
    "actuationEcuNodeDeployment": "cantsyn_follower",
}
NODE_DEPLOYMENT_ORDER = tuple(BENCH_CLOCK_ROLES)

LINK_DEPLOYMENT_ORDER = (
    "ethernetBackboneDeployment",
    "actuationZoneCanDeployment",
    "otherZoneCanDeployment",
    "directCanDeployment",
)

DEPLOYMENT_TYPES = {
    "EEBenchNodeDeployment": NODE_DEPLOYMENT_ORDER,
    "EEBenchLinkDeployment": LINK_DEPLOYMENT_ORDER,
}

PATH_SPEC_ORDER = (
    "zoneRouteSpec",
    "directRouteSpec",
    "backgroundPathSpec",
)

SCORE_BINDING_ORDER = (
    "scoreReplayerBinding",
    "scoreCentralNetBinding",
)

# The campaign hashes all model inputs, including the software definitions
# that it does not parse. A role cannot substitute another existing file.
MODEL_ROLE_PATHS = {
    "deploymentModelConfigRole": EVIDENCE_PATH,
    "physicalEERealizationConfigRole": PHYSICAL_EE_PATH,
    "vehiclePhysicalArchitectureConfigRole": VEHICLE_PATH,
    "platformSoftwareConfigRole": PLATFORM_PATH,
    "physicalSoftwareRealizationConfigRole": PHYSICAL_SW_PATH,
    "requirementsModelConfigRole": NEEDS_PATH,
    "systemModelConfigRole": SYSTEM_PATH,
}

CONFIG_ROLE_ORDER = (
    "payloadLayoutConfigRole",
    "shapingProfileConfigRole",
    "clockSyncConfigRole",
    "routingConfigRole",
    *MODEL_ROLE_PATHS,
    "projectionSerializerConfigRole",
)

RUNTIME_ARTIFACT_KEYS: tuple[str, ...] = (
    "config/topology.json",
    "config/vxedge/vehicle.yaml",
    "config/vxedge/parts.yaml",
    "config/mw_com_config_replayer.json",
    "config/mw_com_config_central_net.json",
    "evaluators/ee_timed_case_catalogue.json",
)


class GenerationError(RuntimeError):
    """Fail-closed error raised on missing, duplicate, or inconsistent SysML data."""


def strip_comments_and_docs(text: str) -> str:
    """Remove SysML /* ... */ and // comments while preserving string literals."""
    out: list[str] = []
    i = 0
    n = len(text)
    quote: str | None = None
    while i < n:
        ch = text[i]
        if quote is not None:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ('"', "'"):
            quote = ch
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
    quote: str | None = None
    n = len(code)
    while i < n:
        ch = code[i]
        if quote is not None:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ('"', "'"):
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return code[start:i]
        i += 1
    raise GenerationError(f"Unbalanced braces for {label}")


def _extract_string_attr(body: str, attr_name: str, *, context: str) -> str:
    pattern = rf'\battribute\s+(?::>>\s+)?{re.escape(attr_name)}(?:\s*:\s*[\w:]+)?\s*=\s*"((?:[^"\\]|\\.)*)"\s*;'
    matches = re.findall(pattern, body)
    if len(matches) != 1:
        raise GenerationError(
            f"Expected exactly 1 string attribute {attr_name!r} in {context}, found {len(matches)}"
        )
    return json.loads(f'"{matches[0]}"')


def _extract_int_attr(body: str, attr_name: str, *, context: str) -> int:
    pattern = rf"\battribute\s+(?::>>\s+)?{re.escape(attr_name)}(?:\s*:\s*[\w:]+)?\s*=\s*(-?\d+)\s*;"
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


def _extract_optional_enum_attr(
    body: str, attr_name: str, enum_name: str, *, context: str
) -> str | None:
    pattern = (
        rf"\battribute\s+(?::>>\s+)?{re.escape(attr_name)}\s*=\s*"
        rf"{re.escape(enum_name)}::(\w+)\s*;"
    )
    matches = re.findall(pattern, body)
    if not matches:
        return None
    if len(matches) != 1:
        raise GenerationError(
            f"Expected at most 1 enum attribute {attr_name!r} ({enum_name}) in {context}, found {len(matches)}"
        )
    return matches[0]


_BIND_STMT_RE = re.compile(
    r"^(?:(?:public|private|protected)\s+)?"
    r"(?:binding(?:\s*<\s*\w+\s*>)?(?:\s+\w+)?\s+)?"
    r"bind\s+(?P<lhs>.+?)\s*=\s*(?P<rhs>.+?)\s*[{;]$"
)
_ENDPOINT_RE = re.compile(
    r"^(?P<qual>(?:\w+\s*::\s*)*)(?P<chain>\w+(?:\s*\.\s*\w+)*)$"
)


def _structural_code(code: str) -> str:
    """Mask string literals; unquote simple unrestricted names and normalize complex ones."""
    def _replace(match: re.Match[str]) -> str:
        if match.group(1) is not None:
            inner = match.group(1)
            return inner if re.fullmatch(r"[A-Za-z_]\w*", inner) else "__quoted_name__"
        return '""'

    code = re.sub(r""""(?:[^"\\]|\\.)*"|'((?:[^'\\]|\\.)*)'""", _replace, code)
    return re.sub(r"\bdoc\b", " ", code)


def _parse_endpoint(raw: str) -> tuple[tuple[str, ...], tuple[str, ...]] | None:
    match = _ENDPOINT_RE.fullmatch(raw.strip())
    if not match:
        return None
    qual = tuple(part.strip() for part in match.group("qual").split("::") if part.strip())
    chain = tuple(part.strip() for part in match.group("chain").split("."))
    return qual, chain


def _parse_binding_ends(
    header: str,
) -> tuple[tuple[tuple[str, ...], tuple[str, ...]], tuple[tuple[str, ...], tuple[str, ...]]] | None:
    match = _BIND_STMT_RE.fullmatch(header)
    if not match:
        return None
    lhs = _parse_endpoint(match.group("lhs"))
    rhs = _parse_endpoint(match.group("rhs"))
    if lhs is None or rhs is None:
        return None
    return lhs, rhs


def _iter_scoped_statements(
    statements: list[tuple[str, str | None]], *, recurse_into_defs: bool = False
) -> list[tuple[str, str | None]]:
    """Collect statements in this scope plus nested blocks that can reference it."""
    out: list[tuple[str, str | None]] = []
    for header, body in statements:
        out.append((header, body))
        if body is None:
            continue
        if re.search(r"\bdef\b", header) and not recurse_into_defs:
            continue
        out.extend(_iter_scoped_statements(_direct_statements(body), recurse_into_defs=recurse_into_defs))
    return out


def _endpoint_hits(
    qual: tuple[str, ...],
    chain: tuple[str, ...],
    protected_paths: AbstractSet[tuple[str, ...]],
    allowed_quals: AbstractSet[tuple[str, ...]],
    *,
    subtree_roots: AbstractSet[str] = frozenset(),
) -> bool:
    """Match both dot-chained and ``::``-separated/mixed usage paths under allowed qualifiers."""
    full = qual + chain
    for q in allowed_quals:
        if full[: len(q)] != q:
            continue
        path = full[len(q) :]
        if path in protected_paths or (path and path[0] in subtree_roots):
            return True
    return False


def _matching_protected_ends(
    header: str,
    protected_paths: AbstractSet[tuple[str, ...]],
    allowed_quals: AbstractSet[tuple[str, ...]],
    *,
    subtree_roots: AbstractSet[str] = frozenset(),
) -> tuple[tuple[tuple[str, ...], tuple[str, ...]], tuple[tuple[str, ...], tuple[str, ...]]] | None:
    """Return ``((l_qual, l_chain), (r_qual, r_chain))`` when a bind touches a protected path."""
    if not re.search(r"\bbind\b", header):
        return None
    parsed = _parse_binding_ends(header)
    if parsed is None:
        # Fail closed if an unsupported bind expression names any protected leaf.
        tails = {path[-1] for path in protected_paths} | subtree_roots
        bind_clause = re.search(r"\bbind\b(.*)", header)
        if bind_clause and any(re.search(rf"\b{re.escape(t)}\b", bind_clause[1]) for t in tails):
            raise GenerationError(f"Unsupported binding form touching protected assembly role: {header}")
        return None
    (l_qual, l_chain), (r_qual, r_chain) = parsed
    l_hit = _endpoint_hits(l_qual, l_chain, protected_paths, allowed_quals, subtree_roots=subtree_roots)
    r_hit = _endpoint_hits(r_qual, r_chain, protected_paths, allowed_quals, subtree_roots=subtree_roots)
    if l_hit or r_hit:
        return (l_qual, l_chain), (r_qual, r_chain)
    return None


def _direct_statements(body: str) -> list[tuple[str, str | None]]:
    """Return direct (header, block_body_or_None) pairs at nesting depth 0."""
    statements: list[tuple[str, str | None]] = []
    start = depth = 0
    open_header: str | None = None
    block_start = 0
    for token in re.finditer(r"[{};]", body):
        ch = token[0]
        if depth == 0:
            header = " ".join(body[start:token.end()].split())
            if ch == "{":
                open_header = header
                block_start = token.end()
                depth = 1
            elif ch == ";":
                statements.append((header, None))
                start = token.end()
            else:
                raise GenerationError("Unexpected closing brace in structural body")
        else:
            depth += (ch == "{") - (ch == "}")
            if depth == 0:
                assert open_header is not None
                statements.append((open_header, body[block_start:token.start()]))
                open_header = None
                start = token.end()
    if depth != 0:
        raise GenerationError("Unbalanced braces in structural body")
    return statements


def _direct_headers(body: str) -> list[str]:
    """Only direct declarations/statements; never accept a binding in a nested body."""
    return [header for header, _ in _direct_statements(body)]


def _scan_direct_statements(body: str) -> list[tuple[str, str, str | None]]:
    """Return direct (structural_header, raw_header, raw_block_body_or_None) at depth 0."""
    statements: list[tuple[str, str, str | None]] = []
    start = depth = 0
    open_header: tuple[str, str] | None = None
    block_start = 0
    in_quote: str | None = None
    escaped = False
    for idx, ch in enumerate(body):
        if in_quote is not None:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == in_quote:
                in_quote = None
            continue
        if ch in ('"', "'"):
            in_quote = ch
            continue
        if ch not in "{};":
            continue
        if depth == 0:
            raw_header = body[start:idx + 1]
            header = " ".join(_structural_code(raw_header).split())
            if ch == "{":
                open_header = (header, raw_header)
                block_start = idx + 1
                depth = 1
            elif ch == ";":
                statements.append((header, raw_header, None))
                start = idx + 1
            else:
                raise GenerationError("Unexpected closing brace in structural body")
        else:
            depth += (ch == "{") - (ch == "}")
            if depth == 0:
                assert open_header is not None
                statements.append((open_header[0], open_header[1], body[block_start:idx]))
                open_header = None
                start = idx + 1
    if in_quote is not None or depth != 0:
        raise GenerationError("Unbalanced quotes or braces in structural body")
    return statements


def _direct_raw_statements(body: str) -> list[tuple[str, str | None]]:
    """Return direct (normalized_structural_header, raw_block_body_or_None) at depth 0."""
    return [(header, block) for header, _raw, block in _scan_direct_statements(body)]


def _extract_direct_string_attr(body: str, attr_name: str, *, context: str) -> str:
    """Extract one direct depth-0 redefined string attribute with no nested/extra copies."""
    records = _scan_direct_statements(body)
    direct_hits = [rec for rec in records if re.search(rf"\b{re.escape(attr_name)}\b", rec[0])]
    total_refs = len(re.findall(rf"\b{re.escape(attr_name)}\b", _structural_code(body)))
    if len(direct_hits) != 1 or total_refs != 1 or direct_hits[0][2] is not None:
        raise GenerationError(
            f"{context}.{attr_name} must have one direct declaration with no nested copies"
        )
    struct_hdr, raw_hdr, _ = direct_hits[0]
    if not re.fullmatch(
        rf'(?:(?:public|private|protected)\s+)?attribute\s+(?::>>|redefines)\s+{re.escape(attr_name)}'
        rf'(?:\s*:\s*(?:ScalarValues\s*::\s*)?String)?\s*=\s*""\s*;',
        struct_hdr,
    ):
        raise GenerationError(f"{context}.{attr_name} must directly redefine {attr_name} to a string literal")
    raw_match = re.fullmatch(
        rf'\s*(?:(?:public|private|protected)\s+)?attribute\s+(?::>>|redefines)\s+'
        rf"(?:{re.escape(attr_name)}|'{re.escape(attr_name)}')"
        rf'(?:\s*:\s*(?:ScalarValues\s*::\s*)?String)?\s*=\s*"((?:[^"\\]|\\.)*)"\s*;\s*',
        raw_hdr,
    )
    if not raw_match:
        raise GenerationError(f"{context}.{attr_name} must directly specify a string literal")
    return json.loads(f'"{raw_match.group(1)}"')


def _member_hits(
    stmts: list[tuple[str, str | None]],
    names: Sequence[str],
) -> list[tuple[str, str | None]]:
    """Find every direct statement declaring or redefining any member in ``names``."""
    alts = "|".join(re.escape(n) for n in names)
    decl_re = re.compile(rf"\bpart\s+(?:<\s*\w+\s*>\s*)?(?:{alts})\b|\bpart\s*<\s*(?:{alts})\s*>")
    redef_re = re.compile(rf"(?::>>|\bredefines\b)(?:(?![;{{=]|\breferences\b).)*\b(?:{alts})\b")
    return [(h, b) for h, b in stmts if decl_re.search(h) or redef_re.search(h)]


def _extract_ref_part_member(body: str, ref_name: str, *, context: str) -> str:
    refs = [h for h, _ in _member_hits(_direct_statements(_structural_code(body)), (ref_name,))]
    pattern = rf"ref part {ref_name} references {re.escape(NETWORK_USAGE)}\.(\w+)\s*;"
    match = re.fullmatch(pattern, refs[0]) if len(refs) == 1 else None
    if not match:
        raise GenerationError(f"Expected one {ref_name} referencing {NETWORK_USAGE}.<member> in {context}")
    return match[1]


def _extract_enum_literals(code: str, enum_name: str) -> list[str]:
    body = braced_body(
        code, rf"\benum\s+def\s+{re.escape(enum_name)}\b", label=f"enum def {enum_name}"
    )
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
        raise GenerationError(
            f"Expected single else VerdictKind branch in verdict calc, found {else_matches}"
        )
    default_verdict = else_matches[0]
    verdict_map = {outcome: explicit.get(outcome, default_verdict) for outcome in outcomes}
    if set(verdict_map.values()) != set(VERDICT_KINDS):
        raise GenerationError(f"Verdict map does not cover all VerdictKind literals: {verdict_map}")
    return verdict_map


# Authoritative mapping from each bench deployment slot to its expected
# VehicleNetworkEERealization member, emitted bench key (short name where
# existing manifests/routes/evidence preserve legacy keys), and exact type.
_DEPLOYMENT_NETWORK_MEMBERS: dict[str, tuple[str, str | None, str, bool]] = {
    # slot -> (member_name, short_name_or_None, expected_type, is_ref)
    "centralNodeDeployment": ("eeCentralComputer", None, "CentralComputerNetworkEERealization", True),
    "actuationZoneNodeDeployment": ("eeActuationZoneController", None, "EEActuationZoneController", False),
    "otherZoneNodeDeployment": ("eeNonActuationZoneController", "eeOtherZoneController", "EENonActuationZoneController", False),
    "actuationEcuNodeDeployment": ("eeActuationECU", None, "EEActuationECU", False),
    "ethernetBackboneDeployment": ("eeEthernetBackbone", None, "EEEthernetBackbone", False),
    "actuationZoneCanDeployment": ("eeActuationZoneCANFDBus", None, "EEActuationZoneCANFDBus", False),
    "otherZoneCanDeployment": ("eeNonActuationZoneCANFDBus", "eeOtherZoneCANFDBus", "EENonActuationZoneCANFDBus", False),
    "directCanDeployment": ("eeDirectCANFDLink", None, "EEDirectCANFDLink", False),
}


def _network_key(deployment: str, member: str) -> str:
    if deployment not in _DEPLOYMENT_NETWORK_MEMBERS:
        raise GenerationError(f"Unknown deployment slot {deployment!r}")
    expected_member, short, _, _ = _DEPLOYMENT_NETWORK_MEMBERS[deployment]
    if member != expected_member:
        raise GenerationError(
            f"{deployment} must reference {expected_member} exclusively; got {deployment} -> {member}"
        )
    return short or expected_member


def _extract_physical_system_parts(
    physical_code: str, vehicle_code: str, evidence_code: str = ""
) -> set[str]:
    """Follow the supported vehicle assembly form, retaining the network's endpoint names."""
    vehicle = braced_body(_structural_code(vehicle_code), r"\bpackage\s+DE4SDV_VehiclePhysicalArchitecture",
                          label="vehicle physical architecture")
    network = braced_body(_structural_code(physical_code), r"\bpackage\s+DE4SDV_VehicleNetworkPhysicalEERealization",
                          label="network E/E realization")
    package = _direct_statements(vehicle)
    usage_stmts = _member_hits(package, ("vehiclePhysicalSystem",))
    if len(usage_stmts) != 1 or not re.fullmatch(
        r"(?:(?:public|private|protected)\s+)?part\s+vehiclePhysicalSystem\s*:\s*"
        r"(?:DE4SDV_VehiclePhysicalArchitecture\s*::\s*)?VehiclePhysicalSystem\s*[{;]",
        usage_stmts[0][0],
    ):
        raise GenerationError("Expected exactly one vehiclePhysicalSystem : VehiclePhysicalSystem usage")
    central_defs = [(h, b) for h, b in package if re.search(r"\bpart\s+def\s+VehicleCentralComputer\b", h)]
    if len(central_defs) != 1:
        raise GenerationError("VehicleCentralComputer must supply the central network role as a ComputeNode")
    m_spec = re.fullmatch(
        r"(?:(?:public|private|protected)\s+)?(?:#\w+\s+)*part\s+def\s+VehicleCentralComputer\s*:>\s*([^{;]+)[{;]",
        central_defs[0][0],
    )
    supers = {s.strip().split("::")[-1] for s in m_spec.group(1).split(",")} if m_spec else set()
    if not {"ComputeNode", "CentralComputerNetworkEERealization"}.issubset(supers):
        raise GenerationError("VehicleCentralComputer must supply the central network role as a ComputeNode")
    if central_defs[0][1] is not None and _direct_headers(central_defs[0][1]):
        raise GenerationError("VehicleCentralComputer must not contain nested redefinitions or bindings")
    root = braced_body(vehicle, r"\bpart\s+def\s+VehiclePhysicalSystem\s*:>\s*VehicleSystem", label="VehiclePhysicalSystem")
    assembly = braced_body(vehicle, r"#PhysicalEERealization\s+part\s+def\s+VehicleEERealization", label="VehicleEERealization")
    system = braced_body(network, r"#PhysicalEERealization\s+part\s+def\s+VehicleNetworkEERealization\s*:>\s*VehicleNetworkSystem",
                         label="VehicleNetworkEERealization")
    ee = _direct_statements(assembly)
    members = _direct_statements(system)
    root_members = _direct_statements(root)
    owned_network_parts: set[str] = set()
    deployed_network_members: set[str] = {"eeCentralComputer"}
    for name, short, kind, is_ref in _DEPLOYMENT_NETWORK_MEMBERS.values():
        if is_ref:
            continue
        # _structural_code unquotes simple identifiers. Guard both long and
        # short spellings in bindings, and require the exact typed declaration
        # with an empty or doc-only body.
        pkg_qual = r"(?:DE4SDV_VehicleNetworkPhysicalEERealization\s*::\s*)?"
        if short:
            hits = _member_hits(members, (name, short))
            declaration = (
                rf"(?:(?:public|private|protected)\s+)?part\s*<\s*{re.escape(short)}\s*>\s*"
                rf"{re.escape(name)}\s*:\s*{pkg_qual}{re.escape(kind)}\s*[{{;]"
            )
            desc = f"part <{short}> {name} : {kind}"
        else:
            hits = _member_hits(members, (name,))
            declaration = (
                rf"(?:(?:public|private|protected)\s+)?part\s+"
                rf"{re.escape(name)}\s*:\s*{pkg_qual}{re.escape(kind)}\s*[{{;]"
            )
            desc = f"part {name} : {kind}"
        if len(hits) != 1 or not re.fullmatch(declaration, hits[0][0]):
            raise GenerationError(f"Expected one direct {desc}")
        if hits[0][1] is not None and _direct_headers(hits[0][1]):
            raise GenerationError(f"Expected {name} not to redefine or bind members inside its body")
        owned_network_parts.add(name)
        deployed_network_members.add(name)
        if short:
            deployed_network_members.add(short)

    pkg_quals = {(), ("DE4SDV_VehiclePhysicalArchitecture",)}
    pkg_protected = {
        ("vehiclePhysicalSystem",),
        ("vehiclePhysicalSystem", "vehicleEERealization"),
        ("vehiclePhysicalSystem", "vehicleEERealization", "centralComputer"),
        ("vehiclePhysicalSystem", "vehicleEERealization", "vehicleNetworkEERealization"),
        *(
            ("vehiclePhysicalSystem", "vehicleEERealization", "vehicleNetworkEERealization", member)
            for member in deployed_network_members
        ),
    }
    root_quals = {
        (),
        ("VehiclePhysicalSystem",),
        ("DE4SDV_VehiclePhysicalArchitecture", "VehiclePhysicalSystem"),
    }
    root_protected = {
        ("vehicleEERealization",),
        ("vehicleEERealization", "centralComputer"),
        ("vehicleEERealization", "vehicleNetworkEERealization"),
        *(("vehicleEERealization", "vehicleNetworkEERealization", member) for member in deployed_network_members),
    }
    ee_quals = {
        (),
        ("VehicleEERealization",),
        ("DE4SDV_VehiclePhysicalArchitecture", "VehicleEERealization"),
    }
    ee_protected = {
        ("centralComputer",),
        ("vehicleNetworkEERealization",),
        *(("vehicleNetworkEERealization", member) for member in deployed_network_members),
    }
    net_quals = {
        (),
        ("VehicleNetworkEERealization",),
        ("DE4SDV_VehicleNetworkPhysicalEERealization", "VehicleNetworkEERealization"),
    }
    net_protected = {(member,) for member in deployed_network_members}

    if usage_stmts[0][1] is not None:
        usage_direct = _direct_statements(usage_stmts[0][1])
        if any(
            re.search(r"\b(?:part|bind|binding|redefines)\b|:>>|\bvehicleEERealization\b|\bcentralComputer\b", h)
            for h, _ in usage_direct
        ):
            raise GenerationError("vehiclePhysicalSystem must not redefine vehicleEERealization or centralComputer")
        for header, _ in _iter_scoped_statements(usage_direct, recurse_into_defs=False):
            if (
                _matching_protected_ends(header, root_protected, root_quals)
                or _matching_protected_ends(header, pkg_protected, pkg_quals)
            ):
                raise GenerationError(
                    f"vehiclePhysicalSystem must not redefine or rebind vehicleEERealization or centralComputer: {header}"
                )

    # Outside a definition its members need the definition qualifier. Only
    # VehicleEERealization itself may supply the direct binding checked below.
    assembly_paths: set[tuple[str, ...]] = {q + path for q in pkg_quals for path in pkg_protected}
    assembly_paths.update(q + path for q in root_quals if q for path in root_protected)
    assembly_paths.update(q + path for q in net_quals if q for path in net_protected)
    external_paths = assembly_paths | {q + path for q in ee_quals if q for path in ee_protected}
    for entry in package:
        in_assembly = re.search(r"\bpart def VehicleEERealization\b", entry[0])
        paths = assembly_paths if in_assembly else external_paths
        for header, _ in _iter_scoped_statements([entry], recurse_into_defs=True):
            if _matching_protected_ends(header, paths, {()}):
                raise GenerationError(f"Unexpected assembly binding in DE4SDV_VehiclePhysicalArchitecture: {header}")

    for scope, statements, protected, quals, recurse_defs in (
        ("DE4SDV_VehicleNetworkPhysicalEERealization", _direct_statements(network), net_protected, net_quals - {()}, True),
        ("VehiclePhysicalSystem", root_members, root_protected, root_quals, False),
        ("VehicleNetworkEERealization", members, net_protected, net_quals, False),
    ):
        for header, _ in _iter_scoped_statements(statements, recurse_into_defs=recurse_defs):
            if _matching_protected_ends(header, protected, quals):
                raise GenerationError(f"Unexpected assembly binding in {scope}: {header}")

    if evidence_code:
        evidence_stmts = _direct_statements(_structural_code(evidence_code))
        # Every part of the projected topology is authoritative, including the
        # intermediate deployments, not just their realizedNode/realizedLink ends.
        topology_roots = {"eeBenchRuntimeTopology", "EEBenchRuntimeTopology", *DEPLOYMENT_TYPES}
        evidence_quals = {(), ("DE4SDV_VehicleNetworkVerification",)}
        for header, _ in _iter_scoped_statements(evidence_stmts, recurse_into_defs=True):
            if _matching_protected_ends(header, external_paths, evidence_quals, subtree_roots=topology_roots):
                raise GenerationError(
                    f"Unexpected assembly binding in DE4SDV_VehicleNetworkVerification: {header}"
                )

    for stmts, name, is_ref, owner_pkg, expected_type in (
        (root_members, "vehicleEERealization", False, "DE4SDV_VehiclePhysicalArchitecture", "VehicleEERealization"),
        (ee, "centralComputer", False, "DE4SDV_VehiclePhysicalArchitecture", "VehicleCentralComputer"),
        (ee, "vehicleNetworkEERealization", False, "DE4SDV_VehicleNetworkPhysicalEERealization", "VehicleNetworkEERealization"),
        (members, "eeCentralComputer", True, "DE4SDV_VehicleNetworkPhysicalEERealization", "CentralComputerNetworkEERealization"),
    ):
        hits = _member_hits(stmts, (name,))
        prefix = r"ref\s+part" if is_ref else r"part"
        pat = (
            rf"(?:(?:public|private|protected)\s+)?{prefix}\s+{re.escape(name)}\s*:\s*"
            rf"(?:{re.escape(owner_pkg)}\s*::\s*)?{re.escape(expected_type)}\s*[{{;]"
        )
        if len(hits) != 1 or not re.fullmatch(pat, hits[0][0]):
            kind = "ref part" if is_ref else "part"
            raise GenerationError(f"Expected exactly one direct {kind} {name} : {expected_type}")
        if hits[0][1] is not None and _direct_headers(hits[0][1]):
            raise GenerationError(f"Expected {name} not to redefine or bind members inside its body")
    direct_ee_bindings: list[
        tuple[str, str | None, tuple[tuple[str, ...], tuple[str, ...]], tuple[tuple[str, ...], tuple[str, ...]]]
    ] = []
    for header, body in ee:
        matched = _matching_protected_ends(header, ee_protected, ee_quals)
        if matched is not None:
            direct_ee_bindings.append((header, body, matched[0], matched[1]))
        if body is not None and not re.search(r"\bdef\b", header):
            for nested_header, _ in _iter_scoped_statements(_direct_statements(body), recurse_into_defs=False):
                if _matching_protected_ends(nested_header, ee_protected, ee_quals):
                    raise GenerationError(
                        f"Unexpected nested assembly binding in VehicleEERealization (expected only eeCentralComputer = centralComputer): {nested_header}"
                    )
    if len(direct_ee_bindings) != 1:
        raise GenerationError(
            "Expected one binding of eeCentralComputer to the vehicle's centralComputer in VehicleEERealization"
        )
    bind_header, bind_body, (l_qual, lhs_chain), (r_qual, rhs_chain) = direct_ee_bindings[0]
    if l_qual not in ee_quals or r_qual not in ee_quals or {lhs_chain, rhs_chain} != {
        ("vehicleNetworkEERealization", "eeCentralComputer"),
        ("centralComputer",),
    }:
        raise GenerationError("Expected one binding of eeCentralComputer to the vehicle's centralComputer")
    if bind_body is not None and _direct_headers(bind_body):
        raise GenerationError("Expected eeCentralComputer binding not to contain nested statements")
    return owned_network_parts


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

    def_info: dict[str, dict[str, str]] = {}
    for m in re.finditer(r"(?m)^\s*verification\s+def\s+(\w+)\s*\{", evidence_code):
        def_name = m.group(1)
        def_body = braced_body(
            evidence_code,
            rf"(?m)^\s*verification\s+def\s+{re.escape(def_name)}",
            label=f"verification def {def_name}",
        )
        verifies = re.findall(r"\bverify\s+(\w+)\s*\{", def_body)
        if len(verifies) != 1 or verifies[0] not in req_by_usage:
            raise GenerationError(
                f"verification def {def_name} must verify exactly 1 known REQ-EE requirement, found {verifies}"
            )
        collect_body = braced_body(def_body, r"\baction\s+collectData\b", label=f"{def_name}.collectData")
        methods = re.findall(r"@VerificationMethod\s*\{\s*kind\s*=\s*(\w+)\s*;\s*\}", collect_body)
        if len(methods) != 1:
            raise GenerationError(
                f"Expected 1 collectData @VerificationMethod in {def_name}, found {methods}"
            )
        req_id, req_method = req_by_usage[verifies[0]]
        if methods[0] != req_method:
            raise GenerationError(
                f"{def_name} collectData method {methods[0]!r} != {req_id} verificationMethod {req_method!r}"
            )
        declared_req = _extract_string_attr(def_body, "verifiedRequirement", context=def_name)
        if declared_req != req_id:
            raise GenerationError(
                f"{def_name} verifiedRequirement {declared_req!r} != objective verify target {req_id!r}"
            )
        def_info[def_name] = {
            "requirementId": req_id,
            "requirementUsage": verifies[0],
            "collectMethod": methods[0],
            "tableMethod": _extract_string_attr(def_body, "verificationMethod", context=def_name),
            "scenarios": _extract_string_attr(def_body, "verificationScenarios", context=def_name),
            "criteria": _extract_string_attr(def_body, "verificationCriteria", context=def_name),
            "status": _extract_string_attr(def_body, "verificationStatus", context=def_name),
        }

    cases: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for m in re.finditer(
        r"(?m)^\s*verification\s+<'(VC-EE-\d+)'>\s+(\w+)\s*:\s*(\w+)\s*\{", evidence_code
    ):
        case_id, usage_name, def_name = m.group(1), m.group(2), m.group(3)
        if case_id in seen_ids:
            raise GenerationError(f"Duplicate verification case ID {case_id!r}")
        if def_name not in def_info:
            raise GenerationError(f"{case_id} references unknown verification def {def_name!r}")
        seen_ids.add(case_id)
        info = def_info[def_name]
        cases.append(
            {
                "caseId": case_id,
                "caseUsage": usage_name,
                "caseDefinition": def_name,
                "requirementId": info["requirementId"],
                "requirementUsage": info["requirementUsage"],
                "method": info["collectMethod"],
                "tableMethod": info["tableMethod"],
                "scenarios": info["scenarios"],
                "criteria": info["criteria"],
                "status": info["status"],
            }
        )
    if len(cases) != 13:
        raise GenerationError(f"Expected 13 ee-vehicle-network verification cases, found {len(cases)}")
    return cases


def _extract_runtime_topology(
    evidence_code: str,
    physical_parts: set[str],
    valid_routes: list[str],
) -> dict[str, Any]:
    topo_body = braced_body(
        evidence_code,
        r"\bpart\s+eeBenchRuntimeTopology\s*:\s*EEBenchRuntimeTopology",
        label="eeBenchRuntimeTopology",
    )
    bodies = {"eeBenchRuntimeTopology": topo_body}
    for label in ("EEBenchRuntimeTopology", *DEPLOYMENT_TYPES):
        bodies[label] = braced_body(evidence_code, rf"\bpart\s+def\s+{label}\b", label=label)
    for label, body in bodies.items():
        statements = _direct_statements(_structural_code(body))
        for header, _ in _iter_scoped_statements(statements, recurse_into_defs=True):
            if re.search(r"\b(?:bind|binding)\b", header):
                raise GenerationError(f"Unexpected binding inside {label}: {header}")

    # Only the definitions inspected above may supply the deployment slots.
    slot_stmts = _direct_statements(_structural_code(bodies["EEBenchRuntimeTopology"]))
    for kind, names in DEPLOYMENT_TYPES.items():
        for name in names:
            hits = _member_hits(slot_stmts, (name,))
            pattern = (
                rf"(?:public |private |protected )?part {name}\s*:\s*"
                rf"(?:DE4SDV_VehicleNetworkVerification\s*::\s*)?{kind}\s*[;{{]"
            )
            if len(hits) != 1 or not re.fullmatch(pattern, hits[0][0]):
                raise GenerationError(f"Expected one direct part {name} : {kind} in EEBenchRuntimeTopology")
            if hits[0][1] is not None and _direct_headers(hits[0][1]):
                raise GenerationError(f"Expected {name} not to redefine or bind members inside its body")

    topo_direct_stmts = _direct_raw_statements(topo_body)

    def _direct_topology_block(part_name: str) -> str:
        hits = _member_hits(topo_direct_stmts, (part_name,))
        pat = (
            rf"(?:(?:public|private|protected)\s+)?part\s+(?::>>|redefines)\s+"
            rf"(?:(?:DE4SDV_VehicleNetworkVerification\s*::\s*)?EEBenchRuntimeTopology\s*::\s*)?"
            rf"{re.escape(part_name)}\s*\{{"
        )
        if len(hits) != 1 or not re.fullmatch(pat, hits[0][0]) or hits[0][1] is None:
            raise GenerationError(
                f"Expected one direct part :>> {part_name} block in eeBenchRuntimeTopology"
            )
        return hits[0][1]

    domain_identity = _extract_string_attr(topo_body, "domainIdentity", context="topology")
    configuration_identity = _extract_string_attr(topo_body, "configurationIdentity", context="topology")

    vehicle_meta = {
        "vxedgeApiVersion": _extract_string_attr(topo_body, "vxedgeApiVersion", context="topology"),
        "vxedgeVersion": _extract_string_attr(topo_body, "vxedgeVersion", context="topology"),
        "vehicleName": _extract_string_attr(topo_body, "vehicleName", context="topology"),
        "vehicleClass": _extract_string_attr(topo_body, "vehicleClass", context="topology"),
        "vehicleSubtype": _extract_string_attr(topo_body, "vehicleSubtype", context="topology"),
        "baselineId": _extract_string_attr(topo_body, "baselineId", context="topology"),
        "vehicleDescription": _extract_string_attr(topo_body, "vehicleDescription", context="topology"),
        "ethernetBridge": _extract_string_attr(topo_body, "ethernetBridge", context="topology"),
        "ethernetSubnet": _extract_string_attr(topo_body, "ethernetSubnet", context="topology"),
        "ethernetSliceId": _extract_string_attr(topo_body, "ethernetSliceId", context="topology"),
        "ethernetSliceDescription": _extract_string_attr(
            topo_body, "ethernetSliceDescription", context="topology"
        ),
    }

    nodes: list[dict[str, Any]] = []
    node_sysml_names: set[str] = set()
    for part_name in NODE_DEPLOYMENT_ORDER:
        pbody = _direct_topology_block(part_name)
        realized = _extract_ref_part_member(pbody, "realizedNode", context=part_name)
        if part_name == "centralNodeDeployment":
            if realized != "eeCentralComputer":
                raise GenerationError(f"{part_name} must reference the bound eeCentralComputer role")
        elif realized not in physical_parts:
            raise GenerationError(
                f"{part_name} references {realized!r}, not found in VehicleNetworkEERealization"
            )
        realized = _network_key(part_name, realized)
        clock_role = _extract_direct_string_attr(pbody, "clockRole", context=part_name)
        expected = BENCH_CLOCK_ROLES[part_name]
        if clock_role != expected:
            raise GenerationError(f"{part_name}.clockRole must directly specify {expected!r}")
        node_sysml_names.add(realized)
        nodes.append(
            {
                "deploymentPart": part_name,
                "sysmlElement": realized,
                "deviceId": _extract_string_attr(pbody, "deviceId", context=part_name),
                "nodeRole": _extract_string_attr(pbody, "nodeRole", context=part_name),
                "vxedgeRole": _extract_string_attr(pbody, "vxedgeRole", context=part_name),
                "vxedgeZone": _extract_string_attr(pbody, "vxedgeZone", context=part_name),
                "vxedgeFunctionId": _extract_string_attr(pbody, "vxedgeFunctionId", context=part_name),
                "backend": _extract_string_attr(pbody, "backend", context=part_name),
                "networkSlice": _extract_string_attr(pbody, "networkSlice", context=part_name),
                "ethernetPort": _extract_string_attr(pbody, "ethernetPort", context=part_name),
                "backboneIpCidr": _extract_string_attr(pbody, "backboneIpCidr", context=part_name),
                "backbonePort": _extract_int_attr(pbody, "backbonePort", context=part_name),
                "identityPort": _extract_int_attr(pbody, "identityPort", context=part_name),
                "clockSyncPort": _extract_int_attr(pbody, "clockSyncPort", context=part_name),
                "backgroundPort": _extract_int_attr(pbody, "backgroundPort", context=part_name),
                "canInterfaces": _extract_string_list_attr(pbody, "canInterfaces", context=part_name),
                "clockRole": clock_role,
                "containerPartId": _extract_string_attr(pbody, "containerPartId", context=part_name),
                "containerImageRef": _extract_string_attr(pbody, "containerImageRef", context=part_name),
                "containerCapabilities": _extract_string_list_attr(
                    pbody, "containerCapabilities", context=part_name
                ),
            }
        )

    links: list[dict[str, Any]] = []
    link_sysml_names: set[str] = set()
    for part_name in LINK_DEPLOYMENT_ORDER:
        pbody = _direct_topology_block(part_name)
        realized = _extract_ref_part_member(pbody, "realizedLink", context=part_name)
        if realized not in physical_parts:
            raise GenerationError(
                f"{part_name} references {realized!r}, not found in VehicleNetworkEERealization"
            )
        endpoints = _extract_string_list_attr(pbody, "endpoints", context=part_name)
        bad_ep = [ep for ep in endpoints if ep not in node_sysml_names]
        if bad_ep:
            raise GenerationError(f"{part_name} references unknown endpoint node(s): {bad_ep}")
        realized = _network_key(part_name, realized)
        link_sysml_names.add(realized)
        links.append(
            {
                "deploymentPart": part_name,
                "sysmlElement": realized,
                "linkKind": _extract_string_attr(pbody, "linkKind", context=part_name),
                "protocol": _extract_string_attr(pbody, "protocol", context=part_name),
                "mtu": _extract_int_attr(pbody, "mtu", context=part_name),
                "payloadBytes": _extract_int_attr(pbody, "payloadBytes", context=part_name),
                "rateLimitMbps": _extract_int_attr(pbody, "rateLimitMbps", context=part_name),
                "endpoints": endpoints,
            }
        )

    deployed_elements = node_sysml_names | link_sysml_names
    routes: dict[str, list[str]] = {}
    background_path: list[str] = []
    for part_name in PATH_SPEC_ORDER:
        pbody = braced_body(topo_body, rf"\bpart\s+:>>\s+{re.escape(part_name)}", label=part_name)
        path_kind = _extract_string_attr(pbody, "pathKind", context=part_name)
        hops = _extract_string_list_attr(pbody, "hopElements", context=part_name)
        bad_hops = [h for h in hops if h not in deployed_elements]
        if bad_hops:
            raise GenerationError(f"{part_name} references undeployed hop element(s): {bad_hops}")
        route_lit = _extract_optional_enum_attr(
            pbody, "route", "EEVehicleNetworkRouteIdentity", context=part_name
        )
        if path_kind == "command_route":
            if route_lit not in valid_routes:
                raise GenerationError(f"{part_name} invalid route enum {route_lit!r}")
            routes[route_lit] = hops
        elif path_kind == "background_path":
            if route_lit is not None:
                raise GenerationError(f"{part_name} background_path must not bind a command route")
            background_path = hops
        else:
            raise GenerationError(f"{part_name} unknown pathKind {path_kind!r}")
    if set(routes) != set(valid_routes) or not background_path:
        raise GenerationError("Topology missing required command routes or background_path")

    shaping_body = braced_body(topo_body, r"\bpart\s+:>>\s+shapingProfile", label="shapingProfile")
    shaping_profile = {
        "shapingDiscipline": _extract_string_attr(shaping_body, "shapingDiscipline", context="shapingProfile"),
        "linuxQdisc": _extract_string_attr(shaping_body, "linuxQdisc", context="shapingProfile"),
        "unshapedControlQdisc": _extract_string_attr(shaping_body, "unshapedControlQdisc", context="shapingProfile"),
        "sharedBackboneRateMbps": _extract_int_attr(shaping_body, "sharedBackboneRateMbps", context="shapingProfile"),
        "vlanId": _extract_int_attr(shaping_body, "vlanId", context="shapingProfile"),
        "highPriorityPcp": _extract_int_attr(shaping_body, "highPriorityPcp", context="shapingProfile"),
        "highPriorityClass": _extract_string_attr(shaping_body, "highPriorityClass", context="shapingProfile"),
        "backgroundPcp": _extract_int_attr(shaping_body, "backgroundPcp", context="shapingProfile"),
        "backgroundClass": _extract_string_attr(shaping_body, "backgroundClass", context="shapingProfile"),
        "timestampingMode": _extract_string_attr(shaping_body, "timestampingMode", context="shapingProfile"),
        "pairedControlSoleDifference": _extract_string_attr(
            shaping_body, "pairedControlSoleDifference", context="shapingProfile"
        ),
    }

    load_body = braced_body(topo_body, r"\bpart\s+:>>\s+competingLoadProfile", label="competingLoadProfile")
    competing_load = {
        "commandCountPerRun": _extract_int_attr(load_body, "commandCountPerRun", context="competingLoadProfile"),
        "commandCadenceMs": _extract_int_attr(load_body, "commandCadenceMs", context="competingLoadProfile"),
        "backgroundPacketBytes": _extract_int_attr(load_body, "backgroundPacketBytes", context="competingLoadProfile"),
        "steadyIntervalUs": _extract_int_attr(load_body, "steadyIntervalUs", context="competingLoadProfile"),
        "burstPeriodMs": _extract_int_attr(load_body, "burstPeriodMs", context="competingLoadProfile"),
        "burstPacketCount": _extract_int_attr(load_body, "burstPacketCount", context="competingLoadProfile"),
        "minimumBackgroundCarriagePercent": _extract_int_attr(
            load_body, "minimumBackgroundCarriagePercent", context="competingLoadProfile"
        ),
        "sourceEndpoint": _extract_string_attr(load_body, "sourceEndpoint", context="competingLoadProfile"),
        "destinationEndpoint": _extract_string_attr(load_body, "destinationEndpoint", context="competingLoadProfile"),
    }
    for ep_key in ("sourceEndpoint", "destinationEndpoint"):
        if competing_load[ep_key] not in node_sysml_names:
            raise GenerationError(f"competingLoadProfile.{ep_key} unknown node {competing_load[ep_key]!r}")

    sync_body = braced_body(topo_body, r"\bpart\s+:>>\s+clockSyncProfile", label="clockSyncProfile")
    clock_sync = {
        "ethernetSyncProtocol": _extract_string_attr(sync_body, "ethernetSyncProtocol", context="clockSyncProfile"),
        "canSyncProtocol": _extract_string_attr(sync_body, "canSyncProtocol", context="clockSyncProfile"),
        "syncRateHz": _extract_int_attr(sync_body, "syncRateHz", context="clockSyncProfile"),
        "canSyncFrameId": _extract_int_attr(sync_body, "canSyncFrameId", context="clockSyncProfile"),
        "canFollowUpFrameId": _extract_int_attr(sync_body, "canFollowUpFrameId", context="clockSyncProfile"),
        "commandCanFrameId": _extract_int_attr(sync_body, "commandCanFrameId", context="clockSyncProfile"),
        "clockOffsetToleranceMs": _extract_int_attr(sync_body, "clockOffsetToleranceMs", context="clockSyncProfile"),
        "injectedOffsetMagnitudeMs": _extract_int_attr(
            sync_body, "injectedOffsetMagnitudeMs", context="clockSyncProfile"
        ),
        "nominalServoDriftPpm": _extract_int_attr(sync_body, "nominalServoDriftPpm", context="clockSyncProfile"),
        "commandAgeMinMs": _extract_int_attr(sync_body, "commandAgeMinMs", context="clockSyncProfile"),
        "commandAgeMaxMs": _extract_int_attr(sync_body, "commandAgeMaxMs", context="clockSyncProfile"),
        "stopAbsenceThresholdMs": _extract_int_attr(sync_body, "stopAbsenceThresholdMs", context="clockSyncProfile"),
        "stopOnsetCeilingMs": _extract_int_attr(sync_body, "stopOnsetCeilingMs", context="clockSyncProfile"),
    }

    sched_body = braced_body(topo_body, r"\bpart\s+:>>\s+campaignSchedule", label="campaignSchedule")
    campaign_schedule = {
        "totalJudgedRuns": _extract_int_attr(sched_body, "totalJudgedRuns", context="campaignSchedule"),
        "shapedZoneRuns": _extract_int_attr(sched_body, "shapedZoneRuns", context="campaignSchedule"),
        "unshapedControlRuns": _extract_int_attr(sched_body, "unshapedControlRuns", context="campaignSchedule"),
        "directRouteRuns": _extract_int_attr(sched_body, "directRouteRuns", context="campaignSchedule"),
        "clockSyncAndOffsetRuns": _extract_int_attr(
            sched_body, "clockSyncAndOffsetRuns", context="campaignSchedule"
        ),
        "faultRuns": _extract_int_attr(sched_body, "faultRuns", context="campaignSchedule"),
        "delayFaultMs": _extract_int_attr(sched_body, "delayFaultMs", context="campaignSchedule"),
        "orchestrationMode": _extract_string_attr(sched_body, "orchestrationMode", context="campaignSchedule"),
    }
    expected_sum = (
        campaign_schedule["shapedZoneRuns"]
        + campaign_schedule["unshapedControlRuns"]
        + campaign_schedule["directRouteRuns"]
        + campaign_schedule["clockSyncAndOffsetRuns"]
        + campaign_schedule["faultRuns"]
    )
    if expected_sum != campaign_schedule["totalJudgedRuns"]:
        raise GenerationError(
            f"campaignSchedule run sum {expected_sum} != totalJudgedRuns {campaign_schedule['totalJudgedRuns']}"
        )

    score_bindings: list[dict[str, Any]] = []
    for part_name in SCORE_BINDING_ORDER:
        pbody = braced_body(topo_body, rf"\bpart\s+:>>\s+{re.escape(part_name)}", label=part_name)
        score_bindings.append(
            {
                "configRole": _extract_string_attr(pbody, "configRole", context=part_name),
                "outputFilename": _extract_string_attr(pbody, "outputFilename", context=part_name),
                "applicationId": _extract_int_attr(pbody, "applicationId", context=part_name),
                "serviceTypeName": _extract_string_attr(pbody, "serviceTypeName", context=part_name),
                "versionMajor": _extract_int_attr(pbody, "versionMajor", context=part_name),
                "versionMinor": _extract_int_attr(pbody, "versionMinor", context=part_name),
                "transportBinding": _extract_string_attr(pbody, "transportBinding", context=part_name),
                "serviceId": _extract_int_attr(pbody, "serviceId", context=part_name),
                "eventName": _extract_string_attr(pbody, "eventName", context=part_name),
                "eventId": _extract_int_attr(pbody, "eventId", context=part_name),
                "instanceSpecifier": _extract_string_attr(pbody, "instanceSpecifier", context=part_name),
                "instanceId": _extract_int_attr(pbody, "instanceId", context=part_name),
                "libraryAsilLiteral": _extract_string_attr(pbody, "libraryAsilLiteral", context=part_name),
                "numberOfSampleSlots": _extract_int_attr(pbody, "numberOfSampleSlots", context=part_name),
                "maxSubscribers": _extract_int_attr(pbody, "maxSubscribers", context=part_name),
                "scoreCommunicationVersion": _extract_string_attr(
                    pbody, "scoreCommunicationVersion", context=part_name
                ),
                "scoreBaselibsVersion": _extract_string_attr(
                    pbody, "scoreBaselibsVersion", context=part_name
                ),
            }
        )

    stream_body = braced_body(
        topo_body, r"\bpart\s+:>>\s+recordedCommandStreamBinding", label="recordedCommandStreamBinding"
    )
    recorded_stream = {
        "sourceIncrement": _extract_string_attr(stream_body, "sourceIncrement", context="stream"),
        "sourceRunIdentity": _extract_string_attr(stream_body, "sourceRunIdentity", context="stream"),
        "sourceArtifactPath": _extract_string_attr(stream_body, "sourceArtifactPath", context="stream"),
        "streamSha256": _extract_string_attr(stream_body, "streamSha256", context="stream"),
        "acceptedCommandCount": _extract_int_attr(stream_body, "acceptedCommandCount", context="stream"),
        "replayedCommandCountPerRun": _extract_int_attr(
            stream_body, "replayedCommandCountPerRun", context="stream"
        ),
        "commandPayloadBytes": _extract_int_attr(stream_body, "commandPayloadBytes", context="stream"),
        "checkAlgorithm": _extract_string_attr(stream_body, "checkAlgorithm", context="stream"),
    }

    # Enforce role identity here so the campaign runner and --verify agree.
    config_roles: list[dict[str, str]] = []
    for part_name in CONFIG_ROLE_ORDER:
        pbody = braced_body(topo_body, rf"\bpart\s+:>>\s+{re.escape(part_name)}", label=part_name)
        repo_path = _extract_string_attr(pbody, "repoPath", context=part_name)
        if part_name in MODEL_ROLE_PATHS and repo_path != MODEL_ROLE_PATHS[part_name]:
            raise GenerationError(f"{part_name} must name {MODEL_ROLE_PATHS[part_name]}, got {repo_path}")
        config_roles.append(
            {
                "partName": part_name,
                "roleName": _extract_string_attr(pbody, "roleName", context=part_name),
                "repoPath": repo_path,
            }
        )

    for key in ("roleName", "repoPath"):
        if len({role[key] for role in config_roles}) != len(config_roles):
            raise GenerationError(f"Duplicate configurationRole {key}")

    return {
        "domainIdentity": domain_identity,
        "configurationIdentity": configuration_identity,
        "vehicle": vehicle_meta,
        "nodes": nodes,
        "links": links,
        "routes": routes,
        "backgroundPath": background_path,
        "shapingProfile": shaping_profile,
        "competingLoadProfile": competing_load,
        "clockSyncProfile": clock_sync,
        "campaignSchedule": campaign_schedule,
        "scoreBindings": score_bindings,
        "recordedCommandStream": recorded_stream,
        "configurationRoles": config_roles,
    }


REQUIRED_PHASE8_SW_ELEMENTS: tuple[str, ...] = (
    "EENetworkIdentityRecorderService",
    "EENetworkGatewayService",
    "EEBackgroundTrafficService",
    "EECentralClockSyncService",
    "ZoneCommandGateway",
    "EthernetToCanTimeSynchronizationGateway",
    "NonActuationTrafficForwarder",
    "EthernetTimeSynchronizationClient",
    "ActuationCommandSupervisor",
    "CanTimeSynchronizationClient",
)


def _verify_physical_software_elements(physical_sw_code: str) -> None:
    structural = _structural_code(physical_sw_code)
    missing = [
        name
        for name in REQUIRED_PHASE8_SW_ELEMENTS
        if not re.search(rf"\bpart\s+def\s+{re.escape(name)}\b", structural)
    ]
    if missing:
        raise GenerationError(
            f"Missing expected Phase 8 software realization element(s) in {PHYSICAL_SW_PATH}: {missing}"
        )


def extract_model_snapshot(repo_root: Path = ROOT) -> dict[str, Any]:
    """Read and parse all authoritative E/E vehicle-network SysML v2 packages into one snapshot."""
    paths = {
        "system": repo_root / SYSTEM_PATH,
        "needs": repo_root / NEEDS_PATH,
        "physical_ee": repo_root / PHYSICAL_EE_PATH,
        "vehicle": repo_root / VEHICLE_PATH,
        "platform_sw": repo_root / PLATFORM_PATH,
        "physical_sw": repo_root / PHYSICAL_SW_PATH,
        "evidence": repo_root / EVIDENCE_PATH,
    }
    for key, path in paths.items():
        if not path.is_file():
            raise GenerationError(f"Missing authoritative SysML model file ({key}): {path}")

    needs_code = strip_comments_and_docs(paths["needs"].read_text(encoding="utf-8"))
    physical_ee_code = strip_comments_and_docs(paths["physical_ee"].read_text(encoding="utf-8"))
    physical_sw_code = strip_comments_and_docs(paths["physical_sw"].read_text(encoding="utf-8"))
    evidence_code = strip_comments_and_docs(paths["evidence"].read_text(encoding="utf-8"))

    _verify_physical_software_elements(physical_sw_code)
    vehicle_code = strip_comments_and_docs(paths["vehicle"].read_text(encoding="utf-8"))
    physical_parts = _extract_physical_system_parts(physical_ee_code, vehicle_code, evidence_code)

    scenarios = _extract_enum_literals(evidence_code, "EEVehicleNetworkScenarioIdentity")
    routes = _extract_enum_literals(evidence_code, "EEVehicleNetworkRouteIdentity")
    shaping_modes = _extract_enum_literals(evidence_code, "EETrafficShapingMode")
    clock_conditions = _extract_enum_literals(evidence_code, "EEClockTestCondition")
    outcomes = _extract_enum_literals(evidence_code, "EEVehicleNetworkEvidenceOutcome")
    verdict_map = _extract_verdict_map(evidence_code, outcomes)
    cases = _extract_verification_cases(evidence_code, needs_code)
    topology = _extract_runtime_topology(evidence_code, physical_parts, routes)

    return {
        "increment": topology["domainIdentity"],
        "configurationIdentity": topology["configurationIdentity"],
        "scenarios": scenarios,
        "routeLiterals": routes,
        "shapingModes": shaping_modes,
        "clockConditions": clock_conditions,
        "outcomes": outcomes,
        "verdictMap": verdict_map,
        "cases": cases,
        **topology,
    }


def build_topology_dict(repo_root: Path = ROOT) -> dict[str, Any]:
    """Build the authoritative in-memory topology, shaping, clock-sync, and schedule dict."""
    snap = extract_model_snapshot(repo_root)
    return {
        "schema": "de4sdv.ee_timed_bench_topology.v1",
        "increment": snap["increment"],
        "configurationIdentity": snap["configurationIdentity"],
        "sourceModel": EVIDENCE_PATH,
        "vehicle": snap["vehicle"],
        "nodes": snap["nodes"],
        "links": snap["links"],
        "routes": snap["routes"],
        "backgroundPath": snap["backgroundPath"],
        "shapingProfile": snap["shapingProfile"],
        "competingLoadProfile": snap["competingLoadProfile"],
        "clockSyncProfile": snap["clockSyncProfile"],
        "campaignSchedule": snap["campaignSchedule"],
        "scoreRuntime": {
            "scoreCommunicationVersion": snap["scoreBindings"][0]["scoreCommunicationVersion"],
            "scoreBaselibsVersion": snap["scoreBindings"][0]["scoreBaselibsVersion"],
            "bindings": snap["scoreBindings"],
        },
        "recordedCommandStream": snap["recordedCommandStream"],
        "configurationRoles": snap["configurationRoles"],
    }


def build_case_catalogue_dict(repo_root: Path = ROOT) -> dict[str, Any]:
    """Build the authoritative in-memory Phase 10 case catalogue and verdict map dict."""
    snap = extract_model_snapshot(repo_root)
    return {
        "schema": "de4sdv.ee_timed_case_catalogue.v1",
        "increment": snap["increment"],
        "configurationIdentity": snap["configurationIdentity"],
        "sourceModel": EVIDENCE_PATH,
        "routes": snap["routeLiterals"],
        "scenarios": snap["scenarios"],
        "shapingModes": snap["shapingModes"],
        "clockConditions": snap["clockConditions"],
        "outcomes": snap["outcomes"],
        "verdictMap": snap["verdictMap"],
        "cases": snap["cases"],
    }


def _render_vxedge_vehicle_yaml(snap: dict[str, Any]) -> str:
    """Render ``vehicle.yaml`` matching the proven ``vxedge 0.35.1`` manifest schema."""
    v = snap["vehicle"]
    zones: dict[str, dict[str, Any]] = {}
    devices: dict[str, dict[str, str]] = {}
    functions: dict[str, dict[str, str]] = {}
    links: list[dict[str, Any]] = []

    for node in snap["nodes"]:
        dev_id = node["deviceId"]
        vx_zone = node["vxedgeZone"]
        fn_id = node["vxedgeFunctionId"]
        zones.setdefault(vx_zone, {})
        devices[dev_id] = {
            "role": node["vxedgeRole"],
            "zone": vx_zone,
            "backend": node["backend"],
        }
        functions[fn_id] = {"deployed_on": dev_id}
        if node["backboneIpCidr"]:
            if not node["ethernetPort"]:
                raise GenerationError(f"Node {dev_id!r} declares backboneIpCidr without ethernetPort")
            links.append(
                {
                    "id": f"link-{dev_id}",
                    "endpoints": [
                        {
                            "node": dev_id,
                            "port": node["ethernetPort"],
                            "ip": node["backboneIpCidr"],
                        }
                    ],
                    "slice": node["networkSlice"],
                }
            )

    payload = {
        "kind": "vehicle",
        "id": v["vehicleName"],
        "class": v["vehicleClass"],
        "subtype": v["vehicleSubtype"],
        "zones": zones,
        "devices": devices,
        "functions": functions,
        "links": links,
    }
    header = (
        "# EPHEMERAL RUNTIME PROJECTION - DO NOT COMMIT TO REPOSITORY.\n"
        f"# Source: {EVIDENCE_PATH} (eeBenchRuntimeTopology)\n"
        "# Materialize: python3 scripts/generate_ee_timed_bench_artifacts.py --out-dir <dir>\n"
    )
    return header + yaml.safe_dump(payload, sort_keys=False, width=100)


def _render_vxedge_parts_yaml(snap: dict[str, Any]) -> str:
    """Render ``parts.yaml`` matching the proven ``vxedge 0.35.1`` baseline schema."""
    v = snap["vehicle"]
    parts_by_id: dict[str, dict[str, Any]] = {}
    part_order: list[str] = []
    for node in snap["nodes"]:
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
        "id": v["baselineId"],
        "parts": [parts_by_id[pid] for pid in part_order],
    }
    header = (
        "# EPHEMERAL RUNTIME PROJECTION - DO NOT COMMIT TO REPOSITORY.\n"
        f"# Source: {EVIDENCE_PATH} (eeBenchRuntimeTopology)\n"
        "# Materialize: python3 scripts/generate_ee_timed_bench_artifacts.py --out-dir <dir>\n"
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


def render_runtime_artifacts(repo_root: Path = ROOT) -> dict[str, str]:
    """Project all 6 ephemeral runtime files as ``{out_rel_path: content}``."""
    snap = extract_model_snapshot(repo_root)
    topo_doc = build_topology_dict(repo_root)
    cat_doc = build_case_catalogue_dict(repo_root)
    outputs: dict[str, str] = {
        "config/topology.json": json.dumps(topo_doc, indent=2) + "\n",
        "config/vxedge/vehicle.yaml": _render_vxedge_vehicle_yaml(snap),
        "config/vxedge/parts.yaml": _render_vxedge_parts_yaml(snap),
        "evaluators/ee_timed_case_catalogue.json": json.dumps(cat_doc, indent=2) + "\n",
    }
    for binding in snap["scoreBindings"]:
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
    """Return any stray YAML/JSON files present under ``implementation/ee-network-timing-bench``."""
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
    snap = extract_model_snapshot(repo_root)
    missing_roles = [
        role["repoPath"]
        for role in snap["configurationRoles"]
        if not (repo_root / role["repoPath"]).is_file()
    ]
    if missing_roles:
        raise GenerationError(f"Missing authoritative configurationRole file(s): {missing_roles}")
    role_paths = {role["repoPath"] for role in snap["configurationRoles"]}
    missing_sysml_roles = sorted(set(MODEL_ROLE_PATHS.values()) - role_paths)
    if missing_sysml_roles:
        raise GenerationError(f"configurationRoles omits authoritative SysML input(s): {missing_sysml_roles}")

    outputs = render_runtime_artifacts(repo_root)
    vehicle = yaml.safe_load(outputs["config/vxedge/vehicle.yaml"])
    parts = yaml.safe_load(outputs["config/vxedge/parts.yaml"])
    topo = json.loads(outputs["config/topology.json"])
    catalogue = json.loads(outputs["evaluators/ee_timed_case_catalogue.json"])
    rep = json.loads(outputs["config/mw_com_config_replayer.json"])
    sub = json.loads(outputs["config/mw_com_config_central_net.json"])

    if vehicle["kind"] != "vehicle" or parts["kind"] != "baseline":
        raise GenerationError("Projected vxedge manifests failed kind check")
    for req_k in ("id", "class", "subtype", "zones", "devices", "functions", "links"):
        if req_k not in vehicle:
            raise GenerationError(f"Projected vehicle.yaml missing vxedge 0.35.1 key {req_k!r}")
    for fn_id, fn_spec in vehicle["functions"].items():
        if fn_spec["deployed_on"] not in vehicle["devices"]:
            raise GenerationError(f"Function {fn_id!r} references unknown device {fn_spec['deployed_on']!r}")
    for part in parts["parts"]:
        if "ref" not in part or "run" not in part:
            raise GenerationError(f"Projected parts.yaml entry missing vxedge 0.35.1 ref/run: {part}")
        for tid in part["target_ids"]:
            if tid not in vehicle["functions"]:
                raise GenerationError(f"Baseline part target_id {tid!r} missing from vehicle.yaml functions")
    if rep["global"]["applicationID"] == sub["global"]["applicationID"]:
        raise GenerationError("S-CORE replayer and central subscriber must have distinct applicationIDs")
    if (
        len(catalogue["cases"]) != 13
        or len(topo["nodes"]) != 4
        or len(topo["links"]) != 4
        or topo["campaignSchedule"]["totalJudgedRuns"] != 24
    ):
        raise GenerationError("Projected topology/catalogue/schedule cardinality mismatch")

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
            print("ee-vehicle-network SysML projection verified (zero committed YAML/JSON copies):")
            for rel, digest in digests.items():
                print(f"  {rel}: {digest}")
            return 0
        digests = write_runtime_artifacts(args.out_dir, args.repo_root)
        print(f"Materialized {len(digests)} ephemeral ee-vehicle-network runtime artifacts into {args.out_dir}:")
        for rel, digest in digests.items():
            print(f"  {rel}: {digest}")
        return 0
    except GenerationError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
