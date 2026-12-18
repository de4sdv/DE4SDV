"""Living platform-software cross-artifact, single-owner, and S-CORE V&V guards.

Guards invariants previously enforced across the retired middleware test suites
against the consolidated living assets under ``shared-assets/platform-software``,
``shared-assets/verification``, and ``product-models/``:

- CI workflow ``GATEWAY_SHA`` / ``LIFECYCLE_SHA`` parity with ``ASM-MW-021``.
- C++ IVI frame relay constants (``kPhaseStartMarginNs``, ``kCopyMemoryFrames``)
  and ``de4sdv_ivi_frame_relay.rc`` parity with the model.
- Adapter fault-injection interface and host ROS 2 Humble environment parity.
- Five-root single-owner composition and guest-reference guards (with negative
  and positive synthetic controls) across both ``MiddlewareAutowareAAOSSDVConfiguredMember``
  and ``MiddlewareAutowareSCOREConfiguredProduct``.
- Clean shared execution-domain containers (``LinuxHostExecutionDomain``,
  ``AAOSSDVGuestExecutionDomain``) without duplicate context actors.
- Normative Eclipse S-CORE verification-case procedures (``VC-MW-011..021``),
  method parity (including ``VC-MW-017`` ``collectData``), and honest
  ``Not started`` status boundaries.
"""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

import pytest

import test_member_product_projections as reader
from scripts.validate_sysml import MODEL_PATHS as VALIDATED_MODEL_ROOTS, model_files
from sysml_shapes import braced_body, strip_comments

ROOT = Path(__file__).resolve().parents[1]
PLATFORM_SW = ROOT / "textual-notation-of-model" / "packages" / "shared-assets" / "platform-software"
SYSTEM_FILE = PLATFORM_SW / "platform_software_system.sysml"
CONTEXT_FILE = PLATFORM_SW / "platform_software_operational_context.sysml"
NEEDS_REQS_FILE = PLATFORM_SW / "platform_software_needs_requirements.sysml"
AAOS_REALIZATION = PLATFORM_SW / "platform_aaos_sdv_software_realization.sysml"
SCORE_REALIZATION = PLATFORM_SW / "platform_score_software_realization.sysml"
VERIFICATION_FILE = (
    ROOT / "textual-notation-of-model" / "packages" / "shared-assets" / "verification" / "platform_software_verification.sysml"
)
PLATFORM_STACK = ROOT / "textual-notation-of-model" / "packages" / "architecture" / "sdv_platform_stack.sysml"
AAOS_BOUNDARY_MODEL = ROOT / "textual-notation-of-model" / "packages" / "architecture" / "aaos_sdv_middleware_boundary.sysml"

PLE_ROOT = ROOT / "model-based-product-line-engineering"
PRODUCT_MODELS = PLE_ROOT / "product-models"
AAOS_MEMBER_FILE = PRODUCT_MODELS / "middleware_autoware_aaos_sdv_configured_member.sysml"
SCORE_PRODUCT_FILE = PRODUCT_MODELS / "middleware_autoware_score_configured_product.sysml"
SCORE_PROJECTION_FILE = PRODUCT_MODELS / "middleware_autoware_score_reference.sysml"
SDV_RECEIPT = PLE_ROOT / "feature-models" / "receipts" / "sdv_product_line.receipt.json"
WORKFLOWS = ROOT / ".github" / "workflows"
RELAY_DIR = ROOT / "implementation" / "score-reference-interop-bench" / "ivi-frame-relay"
RELAY_DISCARD_HPP = RELAY_DIR / "include" / "de4sdv_ivi_frame_relay" / "discard_policy.hpp"
RELAY_RC = RELAY_DIR / "de4sdv_ivi_frame_relay.rc"

SDV_CORE_BOUNDARY_DEFINITIONS = frozenset({"SDVCoreBoundary", "SDVPlatformSoftwareBoundary"})
GUEST_REFERENCES = frozenset({"aaosSdvBoundary", "platformSoftware"})
SHARED_LAYER_DEFINITIONS = frozenset({
    "AndroidHLOS",
    "AndroidSDVMiddleware",
    "AutowareToAAOSSDVAdapter",
    "EclipseSCORE",
    "AutowareToSCOREAdapter",
    "SDVCoreBoundary",
    "SDVPlatformSoftwareBoundary",
    "SdvIviCfGuestTarget",
})
CONFIGURED_MEMBERS = frozenset({
    "MiddlewareAutowareAAOSSDVConfiguredMember",
    "MiddlewareAutowareSCOREConfiguredProduct",
})
KNOWN_SECOND_GUEST = frozenset({
    ("AEBSAutowareAAOSSDVVisualizationTestArticle", "visualizationChain.instrument.iviGuest", "SdvIviCfGuestTarget"),
})
KNOWN_GUEST_REFERENCES = {
    ("textual-notation-of-model/packages/architecture/aaos_sdv_middleware_boundary.sysml", "platformSoftware", False),
    ("textual-notation-of-model/packages/shared-assets/platform-software/platform_aaos_sdv_software_realization.sysml",
     "aaosSdvBoundary", False),
}

_KIND = re.compile(r"\b(?:part|item|occurrence)\b")
_PART = re.compile(r"\bpart\b")
_REF = re.compile(r"\bref\b")
_PART_DEF = re.compile(r"\bpart\s+def\b")
_FEATURE_RELATION = re.compile(
    rf"(?::>>|\bredefines\b|::>|\breferences\b|:>(?!>)|\bsubsets\b)\s*(?P<target>{reader._QUALIFIED})"
)
_USAGE_BODY = re.compile(
    rf"\b(?:part|item|occurrence)\s+{reader._SHORT_NAME}(?:(?::>>|\bredefines\b)\s*)?(?P<name>{reader._NAME})"
    r"[^;{}]*\{"
)

_GATEWAY_PIN = re.compile(r"inc_someip_gateway at commit ([0-9a-f]{40})")
_LIFECYCLE_PIN = re.compile(r"lifecycle v0\.6\.1 \(commit ([0-9a-f]{40})\)")
_WORKFLOW_PIN = re.compile(r"^\s*(GATEWAY_SHA|LIFECYCLE_SHA):\s*[\"']?([0-9a-fA-F]+)[\"']?\s*(?:#.*)?$", re.M)


def _flat(text: str) -> str:
    lines = (re.sub(r"^\s*\*\s?", "", line) for line in text.splitlines())
    return " ".join(" ".join(lines).split())


def _simple(names: str | None) -> list[str]:
    return [name.rsplit("::", 1)[-1] for name in reader._names(names)]


def _head(code: str, position: int) -> str:
    return code[max(code.rfind(mark, 0, position) for mark in ";{}") + 1:position]


def _typed_usages(code: str) -> list[tuple[int, str, str, list[str]]]:
    return [
        (match.start(), _head(code, match.start()), reader._bare(match["usage"]), _simple(match["types"]))
        for match in reader._TYPED_USAGE.finditer(code)
    ]


def _is_composite(head: str) -> bool:
    return bool(_KIND.search(head)) and not _REF.search(head)


def _definition_index(code: dict[str, str]) -> dict[str, list[tuple[set[str], str]]]:
    index: dict[str, list[tuple[set[str], str]]] = {}
    for text in code.values():
        for name, generals, start, end in reader._definitions(text):
            index.setdefault(name, []).append(
                ({general.rsplit("::", 1)[-1] for general in generals}, text[start:end + 1] if end > start else "")
            )
    return index


def _with_specializations(roots, index) -> set[str]:
    family = set(roots)
    while True:
        grown = family | {
            name for name, declarations in index.items()
            if any(generals & family for generals, _ in declarations)
        }
        if grown == family:
            return family
        family = grown


def _guest_model_code() -> dict[str, str]:
    return {
        path.relative_to(ROOT).as_posix(): reader._active(path.read_text(encoding="utf-8"))
        for model_path in VALIDATED_MODEL_ROOTS
        for path in model_files(ROOT, model_path)
    }


def _sdv_core_boundary_usages(code: dict[str, str]) -> set[tuple[str, str, bool]]:
    family = _with_specializations(SDV_CORE_BOUNDARY_DEFINITIONS, _definition_index(code))
    found: set[tuple[str, str, bool]] = set()
    for path, text in code.items():
        for _, head, usage, types in _typed_usages(text):
            if family.intersection(types) and _PART.search(head):
                found.add((path, usage, _is_composite(head)))
        for match in _FEATURE_RELATION.finditer(text):
            target = reader._qualified(match["target"]).rsplit("::", 1)[-1]
            head = _head(text, match.start())
            if target in GUEST_REFERENCES and _PART.search(head) and not _PART_DEF.search(head):
                found.add((path, target, _is_composite(head)))
    return found


def _usage_bodies(body: str) -> list[tuple[str, int, int]]:
    spans = []
    for match in _USAGE_BODY.finditer(body):
        opening = match.end() - 1
        depth = 0
        for closing in range(opening, len(body)):
            depth += {"{": 1, "}": -1}.get(body[closing], 0)
            if depth == 0:
                break
        spans.append((reader._bare(match["name"]), opening, closing))
    return spans


def _composed_shared_layers(code: dict[str, str]) -> set[tuple[str, str, str]]:
    index = _definition_index(code)
    family = _with_specializations(SHARED_LAYER_DEFINITIONS, index)
    lineage = _with_specializations(CONFIGURED_MEMBERS, index)
    hits: set[tuple[str, str, str]] = set()

    def bodies(name: str, seen: set[str]):
        for generals, text in index.get(name, []):
            yield text
            for general in sorted(generals - seen):
                seen.add(general)
                yield from bodies(general, seen)

    def walk(owner: str, text: str, path: tuple[str, ...], visited: frozenset, top: bool) -> None:
        spans = _usage_bodies(text)
        excluded = [
            (opening, closing) for name, opening, closing in spans
            if top and name == "platformStack" and text.count("{", 0, opening) - text.count("}", 0, opening) == 1
        ]
        for position, head, usage, types in _typed_usages(text):
            if not _is_composite(head) or any(opening < position < closing for opening, closing in excluded):
                continue
            if top and usage == "platformStack" and text.count("{", 0, position) - text.count("}", 0, position) == 1:
                continue
            nesting = tuple(name for name, opening, closing in spans if opening < position < closing)
            full = path + nesting + (usage,)
            shared = family.intersection(types)
            if shared:
                hits.add((owner, ".".join(full), sorted(shared)[0]))
            for name in types:
                if name not in visited:
                    for inner in bodies(name, {name}):
                        walk(owner, inner, full, visited | {name}, False)

    for member in sorted(lineage):
        for text in bodies(member, {member}):
            walk(member, text, (), frozenset({member}), True)
    return hits


def _declarations(body: str) -> list[tuple[str, str, list[str]]]:
    code = reader._active(body)
    return [
        ("ref" if _REF.search(head) else "", usage, types)
        for position, head, usage, types in _typed_usages(code)
        if _PART.search(head) and code.count("{", 0, position) == code.count("}", 0, position)
    ]


def _named_block_doc(text: str, pattern: str) -> str:
    matches = list(re.finditer(pattern, text, re.DOTALL))
    assert len(matches) == 1, f"expected one match for {pattern!r}, found {len(matches)}"
    return _flat(matches[0][1])


# ---------------------------------------------------------------------------
# 1. Workflow commit pins, C++ relay constants, and adapter fault-injection
# ---------------------------------------------------------------------------


def test_every_workflow_builds_the_commits_that_asm_mw_021_pins() -> None:
    system_text = SYSTEM_FILE.read_text(encoding="utf-8")
    doc = _named_block_doc(
        system_text,
        r"\bitem\s+asmSCOREBaselinePinned\s*:\s*IncrementAssumption\s*\{\s*doc\s*/\*(.*?)\*/",
    )
    assert doc.startswith("ASM-MW-021:"), doc[:40]
    (gateway_sha,) = set(_GATEWAY_PIN.findall(doc))
    (lifecycle_sha,) = set(_LIFECYCLE_PIN.findall(doc))
    assert "communication 0.5.0 with two patches of the gateway and baselibs 0.2.16 with one" in doc

    expected = {"GATEWAY_SHA": gateway_sha, "LIFECYCLE_SHA": lifecycle_sha}
    seen_workflows = 0
    for wf in sorted(WORKFLOWS.glob("*.yml")):
        pins = _WORKFLOW_PIN.findall(wf.read_text(encoding="utf-8"))
        if not pins:
            continue
        seen_workflows += 1
        for key, sha in pins:
            assert sha.lower() == expected[key], f"{wf.name}: {key}={sha} != ASM-MW-021 {expected[key]}"
    assert seen_workflows >= 1, "expected at least one workflow pinning GATEWAY_SHA/LIFECYCLE_SHA"


def test_relay_cpp_constants_and_rc_match_model_margin_and_copy_window() -> None:
    system_text = SYSTEM_FILE.read_text(encoding="utf-8")
    real_text = SCORE_REALIZATION.read_text(encoding="utf-8")

    asm30_doc = _named_block_doc(
        system_text,
        r"\bitem\s+<'ASM-MW-030'>\s+asmHostAndGuestClocksAgree\s*:\s*IncrementAssumption\s*\{\s*doc\s*/\*(.*?)\*/",
    )
    rule_doc = _named_block_doc(
        real_text,
        r"\bcomment\s+relaySubscriptionPhaseDiscardRule\s+about\s+.*?/\*(.*?)\*/",
    )
    assert re.findall(r"less than (\d+) ms", asm30_doc) == ["20"]
    assert "fixed 20 ms margin" in rule_doc
    assert "40 frames served" in rule_doc
    assert "20 adapter frame slots plus 20 gatewayd slots" in rule_doc

    hpp = RELAY_DISCARD_HPP.read_text(encoding="utf-8")
    margin_m = re.search(r"kPhaseStartMarginNs\s*=\s*([0-9']+)\s*;", hpp)
    copy_m = re.search(r"kCopyMemoryFrames\s*=\s*([0-9']+)\s*;", hpp)
    assert margin_m and int(margin_m.group(1).replace("'", "")) == 20_000_000
    assert copy_m and int(copy_m.group(1).replace("'", "")) == 40

    rc = RELAY_RC.read_text(encoding="utf-8")
    assert re.search(r"^\s*service\s+de4sdv_ivi_frame_relay\s+/system/bin/de4sdv_ivi_frame_relay\b", rc, re.M)


def test_adapter_fault_injection_and_ros2_environment_documented_in_model() -> None:
    system_text = SYSTEM_FILE.read_text(encoding="utf-8")
    real_text = SCORE_REALIZATION.read_text(encoding="utf-8")

    asm31_doc = _named_block_doc(
        system_text,
        r"\bitem\s+<'ASM-MW-031'>\s+asmOneROS2EnvironmentOnHost\s*:\s*IncrementAssumption\s*\{\s*doc\s*/\*(.*?)\*/",
    )
    for token in ("Humble", "rmw_cyclonedds_cpp", "ROS_DOMAIN_ID", "CYCLONEDDS_URI", "24 bytes", "16 bytes"):
        assert token in asm31_doc, token

    adapter_doc = _named_block_doc(
        real_text,
        r"\bref\s+#PhysicalSoftwareRealization\s+part\s+adapter\s*:\s*AutowareToSCOREAdapter\s*\{\s*doc\s*/\*(.*?)\*/",
    )
    for token in ("RCL_SYSTEM_TIME", "SIGRTMIN+1", "librclcpp.so", "get_parameter", "SIGRTMIN+2", "SIGRTMIN+3", "std::vector::at"):
        assert token in adapter_doc, token

    abort_doc = _named_block_doc(
        real_text,
        r"\bcomment\s+adapterAbortConditions\s+about\s+.*?/\*(.*?)\*/",
    )
    for token in ("Humble", "rmw_cyclonedds_cpp", "MaxAutoParticipantIndex", "120", "ROS_LOCALHOST_ONLY", "start_parameter_services"):
        assert token in abort_doc, token


# ---------------------------------------------------------------------------
# 2. Shared execution-domain containers and zero duplicate context actors
# ---------------------------------------------------------------------------


def test_shared_execution_domain_defs_stay_empty_and_context_has_no_duplicate_actors() -> None:
    code = strip_comments(CONTEXT_FILE.read_text(encoding="utf-8"))
    for def_name in ("LinuxHostExecutionDomain", "AAOSSDVGuestExecutionDomain"):
        body = braced_body(code, f"part def {def_name}")
        assert not re.search(r"\bpart\b", body), f"{def_name} must stay an empty container def, got: {body}"

    ctx_body = braced_body(code, "part platformSoftwareOperationalContext : SystemContext")
    top_parts = [name for _, name, _ in _declarations(ctx_body)]
    assert top_parts == [
        "platformSoftware",
        "linuxHost",
        "hypervisor",
        "aaosSDVGuest",
        "diagnosticTechnician",
        "otaCoordinator",
        "driver",
    ]
    linux_body = braced_body(ctx_body, "part linuxHost : LinuxHostExecutionDomain")
    guest_body = braced_body(ctx_body, "part aaosSDVGuest : AAOSSDVGuestExecutionDomain")
    assert [name for _, name, _ in _declarations(linux_body)] == [
        "autowareAEBSStack",
        "vehicleSpeedProvider",
        "aebNode",
        "vehicleCommandGate",
    ]
    assert [name for _, name, _ in _declarations(guest_body)] == ["hmiApplication"]


# ---------------------------------------------------------------------------
# 3. Single-owner composition & guest-reference guards (5 roots + controls)
# ---------------------------------------------------------------------------


def test_only_references_are_typed_by_the_aaos_sdv_boundary_definitions() -> None:
    found = _sdv_core_boundary_usages(_guest_model_code())
    assert KNOWN_GUEST_REFERENCES <= found, f"missing known guest references: {KNOWN_GUEST_REFERENCES - found}"
    assert sorted(usage for usage in found if usage[2]) == []


def test_members_and_specializations_compose_no_shared_layer_outside_platform_stack() -> None:
    assert _composed_shared_layers(_guest_model_code()) == KNOWN_SECOND_GUEST


def test_configured_members_keep_exact_single_owner_bindings_and_receipt_pin() -> None:
    aaos_code = strip_comments(AAOS_MEMBER_FILE.read_text(encoding="utf-8"))
    aaos_body = braced_body(aaos_code, "part def MiddlewareAutowareAAOSSDVConfiguredMember")
    assert _declarations(aaos_body) == [
        ("", "platformStack", ["MiddlewareAutowareAAOSSDVReference"]),
        ("", "middlewareBoundary", ["AAOSSDVIntegrationSoftwareRealization"]),
    ]
    aaos_flat = " ".join(aaos_body.split())
    assert re.findall(r"\bbinding\s+(\w+)\s+bind\b", aaos_flat) == [
        "adapterBoundToDerivedAdapter",
        "aaosSdvBoundaryBoundToGuestMiddleware",
        "platformSoftwareBoundToGuestOperatingSystem",
    ]
    assert ":>>" not in aaos_body

    score_raw = SCORE_PRODUCT_FILE.read_text(encoding="utf-8")
    score_code = strip_comments(score_raw)
    score_body = braced_body(score_code, "part def MiddlewareAutowareSCOREConfiguredProduct")
    assert _declarations(score_body) == [
        ("", "platformStack", ["MiddlewareAutowareSCOREReference"]),
        ("", "integrationLayer", ["SCOREIntegrationSoftwareRealization"]),
    ]
    score_flat = " ".join(score_body.split())
    assert sorted(re.findall(r"\bbinding\s+(\w+)\s+bind\s+([\w.]+)\s*=\s*([\w.]+);", score_flat)) == [
        ("adapterBoundToDerivedAdapter", "integrationLayer.adapter", "platformStack.applicationMiddlewareAdapter"),
        ("platformSoftwareBoundToGuestOperatingSystem", "integrationLayer.sdvCore.platformSoftware",
         "platformStack.guestOSPlatform"),
        ("scoreServicesBoundToSelectedMiddleware", "integrationLayer.scoreServices", "platformStack.middleware"),
        ("sdvCoreBoundToGuestMiddleware", "integrationLayer.sdvCore", "platformStack.guestMiddleware"),
    ]
    assert len(re.findall(r"\bbind\b", score_flat)) == 4
    assert "integrationLayer.sdvGateway" not in score_flat
    assert ":>>" not in score_body

    (bound_sha,) = re.findall(r'\battribute\s+receiptSha256\s*:\s*ScalarValues::String\s*=\s*"([0-9a-f]{64})";', score_raw)
    committed_sha = hashlib.sha256(SDV_RECEIPT.read_bytes()).hexdigest()
    proj_text = SCORE_PROJECTION_FILE.read_text(encoding="utf-8")
    assert bound_sha == committed_sha
    assert committed_sha in proj_text
    assert re.search(r"\bref\s+#PhysicalSoftwareRealization\s+part\s+adapter\s*:\s*AutowareToSCOREAdapter\s*\{",
                     SCORE_REALIZATION.read_text(encoding="utf-8"))


def _score_reference_usage(code: str) -> str:
    flat = " ".join(code.split())
    header = "part <'MW-CONFIG-002'> configuredProduct : MiddlewareAutowareSCOREConfiguredProduct"
    assert flat.count(header + " {") == 1
    prefix = flat[:flat.index(header + " {")]
    assert prefix.count("{") - prefix.count("}") == 1, "expected a package-level reference usage"
    usage = braced_body(flat, header)
    assert "{" not in usage and not _declarations(usage)
    return usage


def test_only_the_score_reference_usage_binds_the_vehicle_host() -> None:
    code = reader._active(SCORE_PRODUCT_FILE.read_text(encoding="utf-8"))
    usage = _score_reference_usage(code)
    assert re.findall(r"\bbinding\s+(\w+)\s+bind\s+([\w.]+)\s*=\s*([\w.]+);", usage) == [
        ("hardwareBoundToCentralComputer", "platformStack.hardware",
         "vehiclePhysicalSystem.vehicleEERealization.centralComputer"),
    ]
    assert "private import DE4SDV_VehiclePhysicalArchitecture::vehiclePhysicalSystem;" in code
    assert len(re.findall(r"\bbind\b", code)) == 5
    for path in (AAOS_MEMBER_FILE, PRODUCT_MODELS / "aebs_autoware_reference_product.sysml"):
        product = reader._active(path.read_text(encoding="utf-8"))
        assert not re.search(r"\b(?:DE4SDV_VehiclePhysicalArchitecture|vehiclePhysicalSystem|VehicleEERealization|"
                             r"VehiclePhysicalSystem|EclipseSCORE|eeSwCentralSCORE|centralOS|centralMiddleware|"
                             r"CentralOSMapping|CentralMiddlewareMapping)\b|\bplatformStack\s*\.\s*hardware\b",
                             product)


def test_score_reference_maps_only_the_selected_main_layers_to_vehicle_roles() -> None:
    """The two owners remain distinct. Neither a guest nor a standalone platform is the target."""
    code = reader._active(SCORE_PRODUCT_FILE.read_text(encoding="utf-8"))
    usage = _score_reference_usage(code)
    rows = re.findall(r"\bconnection\s+(\w+)\s*:\s*(\w+)\s+connect\s+([\w.]+)\s+to\s+([\w.]+)\s*;", usage)
    assert sorted(rows) == [
        ("mapMainMiddleware", "CentralMiddlewareMapping", "platformStack.middleware",
         "vehiclePhysicalSystem.platformSoftware.centralMiddleware"),
        ("mapMainOS", "CentralOSMapping", "platformStack.osPlatform",
         "vehiclePhysicalSystem.platformSoftware.centralOS"),
    ]
    assert len(re.findall(r"\bconnect\b", code)) == len(rows)
    assert len(re.findall(r"\bconnection\b(?!\s+def\b)", code)) == len(rows)
    assert not re.search(r"\b(?:allocate|allocation|redefines)\b|:>>", code)
    for mapping, layer in (("CentralOSMapping", "OSPlatformLayer"), ("CentralMiddlewareMapping", "MiddlewareLayer")):
        assert f"private import DE4SDV_SDVPlatformStack::{layer};" in code
        ends = braced_body(code, f"connection def {mapping}")
        assert re.findall(r"\bend\s+(\w+)\s*:\s*(\w+)\s*;", ends) == [("selectedLayer", layer), ("executionRole", layer)]
        assert len(re.findall(r"\bend\b", ends)) == 2

    projection = reader._active(SCORE_PROJECTION_FILE.read_text(encoding="utf-8"))
    stack = braced_body(projection, "part def MiddlewareAutowareSCOREReference")
    for slot, variant in (("osPlatform", "linux"), ("middleware", "eclipseSCORE")):
        assert re.findall(rf"\bpart\s+:>>\s*{slot}\s*=\s*([^;]+);", stack) == [f"{slot}::{variant}"]


def test_no_feature_model_or_configuration_names_a_platform_requirement() -> None:
    req_ids = set(re.findall(r"<'((?:NEED|REQ)-MW-\d+)'>", NEEDS_REQS_FILE.read_text(encoding="utf-8")))
    assert len(req_ids) == 28
    for subdir in ("feature-models", "feature-configurations"):
        for path in sorted((PLE_ROOT / subdir).glob("*.sysml")):
            text = path.read_text(encoding="utf-8")
            leaked = sorted(rid for rid in req_ids if rid in text)
            assert not leaked, f"{path.name} names platform-software requirement/need IDs: {leaked}"


_PROBE = "textual-notation-of-model/packages/probe/probe.sysml"


def _with_probe(monkeypatch, text: str, path: str = _PROBE) -> None:
    original = _guest_model_code
    monkeypatch.setattr(
        sys.modules[__name__],
        "_guest_model_code",
        lambda: {**original(), path: reader._active(text)},
    )


_COMPOSED_GUESTS = {
    "colon": "part def Probe { part extraGuest : SDVCoreBoundary; }",
    "defined-by": "part def Probe { part extraGuest defined by SDVCoreBoundary; }",
    "typed-by": "part def Probe { part extraGuest typed by Pkg::SDVPlatformSoftwareBoundary; }",
    "short-name": "part def Probe { part <'G-1'> extraGuest : SDVCoreBoundary; }",
    "typing-list": "part def Probe { part extraGuest : PhysicalAllocationElement, SDVCoreBoundary; }",
    "typed-redefinition": "part def Probe :> AAOSSDVIntegrationSoftwareRealization { part :>> aaosSdvBoundary : SDVCoreBoundary; }",
    "redefinition": "part def Probe :> AAOSSDVIntegrationSoftwareRealization { part :>> aaosSdvBoundary; }",
    "named-redefinition": "part def Probe :> SDVCoreBoundary { part os redefines platformSoftware; }",
    "subsetting": "part def Probe :> AAOSSDVIntegrationSoftwareRealization { part guestCopy :> aaosSdvBoundary; }",
    "subsets": "part def Probe :> AAOSSDVIntegrationSoftwareRealization { part guestCopy subsets aaosSdvBoundary; }",
    "reference-subsetting": "part def Probe :> SDVCoreBoundary { part os ::> platformSoftware; }",
    "references": "part def Probe :> SDVCoreBoundary { part os references platformSoftware; }",
    "specialization": "part def ExtraSDVCore :> DE4SDV_AAOSSDVMiddlewareBoundary::SDVCoreBoundary;"
                      " part extraCoreOwner { part extraCore : ExtraSDVCore; }",
    "package-level": "part extraCore : SDVCoreBoundary;",
}


@pytest.mark.parametrize("text", list(_COMPOSED_GUESTS.values()), ids=list(_COMPOSED_GUESTS))
def test_guest_reference_guard_refuses_composite_guest_in_every_form(monkeypatch, text: str) -> None:
    _with_probe(monkeypatch, text)
    with pytest.raises(AssertionError):
        test_only_references_are_typed_by_the_aaos_sdv_boundary_definitions()


@pytest.mark.parametrize("root", [model_path.as_posix() for model_path in VALIDATED_MODEL_ROOTS])
def test_guest_reference_guard_refuses_composite_guest_in_every_validated_root(monkeypatch, root: str) -> None:
    _with_probe(monkeypatch, "part def Probe { part extraGuest : SDVCoreBoundary; }", f"{root}/probe.sysml")
    with pytest.raises(AssertionError):
        test_only_references_are_typed_by_the_aaos_sdv_boundary_definitions()


@pytest.mark.parametrize("text", [
    "part def Probe { ref part extraGuest : SDVCoreBoundary; }",
    "part def Probe { extraGuest : SDVCoreBoundary; }",
    "part def Probe :> AAOSSDVIntegrationSoftwareRealization { ref part :>> aaosSdvBoundary; }",
    "part def Probe :> AAOSSDVIntegrationSoftwareRealization { ref part guestCopy :> aaosSdvBoundary; }",
    "part def Probe { /* part extraGuest : SDVCoreBoundary; */ }",
    'part def Probe { attribute note = "part extraGuest : SDVCoreBoundary;"; }',
], ids=["ref-part", "reference-usage", "ref-redefinition", "ref-subsetting", "comment", "string"])
def test_guest_reference_guard_accepts_references_and_comments(monkeypatch, text: str) -> None:
    _with_probe(monkeypatch, text)
    test_only_references_are_typed_by_the_aaos_sdv_boundary_definitions()


_SECOND_LAYERS = {
    "guest-middleware": "part def Probe :> MiddlewareAutowareAAOSSDVConfiguredMember { part secondGuest : AndroidSDVMiddleware; }",
    "guest-os": "part def Probe :> MiddlewareAutowareAAOSSDVConfiguredMember { part secondOS : DE4SDV_SDVPlatformStack::AndroidHLOS; }",
    "aaos-adapter": "part def Probe :> MiddlewareAutowareAAOSSDVConfiguredMember { part secondAdapter : AutowareToAAOSSDVAdapterPhysical; }",
    "score-mw": "part def Probe :> MiddlewareAutowareSCOREConfiguredProduct { part secondScore : EclipseSCORE; }",
    "score-adapter": "part def Probe :> MiddlewareAutowareSCOREConfiguredProduct { part secondAdapter : AutowareToSCOREAdapter; }",
    "display-guest": "part def Probe :> MiddlewareAutowareAAOSSDVConfiguredMember { part secondDisplay : SdvIviCfGuestTarget; }",
    "nested-in-a-part": "part def Holder { part inner { part guest : AndroidHLOS; } }"
                        " part def Probe :> AEBSAutowareAAOSSDVVisualizationTestArticle { part holder : Holder; }",
    "through-a-supertype": "part def Base { part guest : SDVCoreBoundary; } part def Holder :> Base;"
                           " part def Probe :> MiddlewareAutowareAAOSSDVConfiguredMember { part holder : Holder; }",
    "specialized-guest": "part def ExtraGuest :> AndroidSDVMiddleware;"
                         " part def Probe :> MiddlewareAutowareAAOSSDVConfiguredMember { part guest defined by ExtraGuest; }",
    "inside-excepted-guest-def": "part def SdvIviCfGuestTarget { part guestMiddleware : AndroidSDVMiddleware; }",
}


@pytest.mark.parametrize("text", list(_SECOND_LAYERS.values()), ids=list(_SECOND_LAYERS))
def test_member_guard_refuses_second_composite_layer(monkeypatch, text: str) -> None:
    _with_probe(monkeypatch, text)
    with pytest.raises(AssertionError):
        test_members_and_specializations_compose_no_shared_layer_outside_platform_stack()


@pytest.mark.parametrize("text", [
    "part def Probe :> MiddlewareAutowareAAOSSDVConfiguredMember { ref part guest : AndroidSDVMiddleware; }",
    "part def Probe :> MiddlewareAutowareSCOREConfiguredProduct { ref part mw : EclipseSCORE; }",
    "part def Probe :> MiddlewareAutowareAAOSSDVConfiguredMember { part :>> platformStack : MiddlewareAutowareAAOSSDVReference; }",
    "part def Bench { part guest : AndroidHLOS; }",
], ids=["aaos-ref", "score-ref", "platform-stack", "outside-member-lineage"])
def test_member_guard_accepts_non_owning_patterns(monkeypatch, text: str) -> None:
    _with_probe(monkeypatch, text)
    test_members_and_specializations_compose_no_shared_layer_outside_platform_stack()


# ---------------------------------------------------------------------------
# 4. Eclipse S-CORE verification-case procedures & method parity (VC-MW-011..021)
# ---------------------------------------------------------------------------


SCORE_VC_CASES = {
    "VC-MW-011": ("ReferenceVehicleSpeedDeliveryVerification", "reqDeliverReferenceVehicleSpeed", ("test",), ("test", "analyze")),
    "VC-MW-012": ("NonFiniteSpeedSampleWithholdingVerification", "reqWithholdNonFiniteSpeedSample", ("test",), ("test", "analyze")),
    "VC-MW-013": ("StaleReferenceVehicleSpeedIndicationVerification", "reqIndicateStaleReferenceVehicleSpeed", ("test",), ("test", "analyze")),
    "VC-MW-014": ("AtMostOnceSpeedSampleDeliveryVerification", "reqDeliverSpeedSampleAtMostOnce", ("test",), ("test", "analyze")),
    "VC-MW-015": ("AEBSSignalSourceOrderVerification", "reqDeliverAEBSSignalsInSourceOrder", ("test",), ("test", "analyze")),
    "VC-MW-016": ("AEBSSignalProvenanceVerification", "reqPreserveAEBSSignalProvenance", ("test",), ("test", "analyze")),
    "VC-MW-017": ("NoApplicationDataFromHMIGuestVerification", "reqNoApplicationDataFromHMIGuest", ("inspect", "test"), ("inspect", "test", "analyze")),
    "VC-MW-018": ("NoEmergencyCommandOnMiddlewareVerification", "reqNoEmergencyCommandOnMiddleware", ("inspect",), ("inspect", "analyze")),
    "VC-MW-019": ("AdapterAbortOnExceptionVerification", "reqTerminateAdapterOnException", ("test",), ("test", "analyze")),
    "VC-MW-020": ("UnsubscribedFrameDiscardVerification", "reqDiscardFramesWhileHMIUnsubscribed", ("test",), ("test", "analyze")),
    "VC-MW-021": ("NoSpeedSampleToAEBVelocityInputVerification", "reqNoSpeedSampleToAEBVelocityInput", ("inspect",), ("inspect", "analyze")),
}


def _parse_vm_kinds(block: str) -> tuple[str, ...]:
    m = re.search(r"@VerificationMethod\s*\{\s*kind\s*=\s*\(?([^;)}]+)\)?\s*;\s*\}", block)
    assert m, f"missing @VerificationMethod in block: {block[:120]}"
    return tuple(tok.strip() for tok in m.group(1).split(",") if tok.strip())


def test_score_verification_cases_preserve_methods_identity_and_honest_status() -> None:
    raw = VERIFICATION_FILE.read_text(encoding="utf-8")
    code = strip_comments(raw)

    # ReceiptBoundMiddlewareEvidence retains all four run-identity attributes
    # plus ADR 0025 guest-build, UNLOCKED cleartext, and fail-closed rules.
    ev_body = braced_body(code, "item def ReceiptBoundMiddlewareEvidence :> RetainedMiddlewareEvidence")
    assert re.findall(r"\battribute\s+(\w+)\s*:", ev_body) == [
        "receiptSha256",
        "modelRevision",
        "scoreReferenceIntegrationCommit",
        "scoreSOMEIPGatewayCommit",
    ]
    ev_raw = _flat(braced_body(raw, "item def ReceiptBoundMiddlewareEvidence :> RetainedMiddlewareEvidence"))
    for tok in ("android17-release", "ADR 0025 decision 8", "UNLOCKED", "cleartext HTTP/2", "GAP-MW-038", "missing or partial record"):
        assert tok in ev_raw, tok
    assert "dependency environmentGapOnVerificationSystem" in code

    for vid, (vdef, req_name, collect_kinds, usage_kinds) in SCORE_VC_CASES.items():
        def_body = braced_body(raw, f"verification def {vdef}")
        assert f"verify {req_name}" in def_body, (vid, req_name)
        collect_body = braced_body(def_body, "action collectData")
        assert _parse_vm_kinds(collect_body) == collect_kinds, (vid, collect_kinds)

        m_use = re.search(rf"verification\s+<'{vid}'>\s+\w+\s*:\s*{vdef}\s*\{{", raw)
        assert m_use, f"missing usage {vid} : {vdef}"
        usage_body = braced_body(raw, m_use.group(0).rstrip("{").strip())
        assert _parse_vm_kinds(usage_body) == usage_kinds, (vid, usage_kinds)
        assert "Not started" in def_body and "Not started" in usage_body, (
            f"{vid} must remain explicitly Not started for formal ReceiptBoundMiddlewareEvidence"
        )


def test_score_verification_procedures_preserve_critical_fail_and_inconclusive_rules() -> None:
    raw = VERIFICATION_FILE.read_text(encoding="utf-8")

    vc14 = _flat(braced_body(raw, "verification def AtMostOnceSpeedSampleDeliveryVerification"))
    for tok in ("restarts the adapter", "GAP-MW-039", "in-flight bound"):
        assert tok in vc14, tok

    vc15 = _flat(braced_body(raw, "verification def AEBSSignalSourceOrderVerification"))
    for tok in ("MONITORING, WARNING, INTERVENTION, or RELEASED", "port 4721", "127.0.0.1:4731",
                "DATA_LOSS", "failObservedBehavior", "inconclusiveMissingEvidence", "ASM-MW-030"):
        assert tok in vc15, tok
    assert vc15.index("failObservedBehavior") < vc15.index("Otherwise an ingress disconnect")

    vc16 = _flat(braced_body(raw, "verification def AEBSSignalProvenanceVerification"))
    for tok in ("192.168.98.1", "rogue SD offer", "IVI VM", "failObservedBehavior", "GAP-MW-012", "GAP-MW-046"):
        assert tok in vc16, tok

    vc17 = _flat(braced_body(raw, "verification def NoApplicationDataFromHMIGuestVerification"))
    for tok in ("30150-30151", "30160-30401", "TCP 4721", "SDV Core VM and IVI VM",
                "positive control", "ASM-MW-031", "failObservedBehavior", "inconclusiveMissingEvidence",
                "If the positive control fails, an unreachable result shows nothing",
                "If ASM-MW-031 does not hold, the case shows nothing about non-layer processes"):
        assert tok in vc17, tok

    vc19 = _flat(braced_body(raw, "verification def AdapterAbortOnExceptionVerification"))
    for tok in ("fault-injection", "librclcpp.so", "get_parameter", "libstdc++"):
        assert tok in vc19, tok

    vc20 = _flat(braced_body(raw, "verification def UnsubscribedFrameDiscardVerification"))
    for tok in ("HMI down", "IVI VM reboot", "GAP-MW-048", "gatewayd/someipd pair restart",
                "clock-independent violation", "failObservedBehavior", "inconclusiveMissingEvidence",
                "later of relay phase_start and loopback ingress accept", "VLAN 2 Data Tunnel",
                "second check fails while the first check passes",
                "first post-reboot phase as data"):
        assert tok in vc20, tok
    assert vc20.index("clock-independent violation") < vc20.index("Otherwise, if ASM-MW-030 does not hold")
    assert not re.search(r"\bearlier of\b", vc20), "earlier start loosens the discard check"
    assert "where disagreement yields" not in vc20, "Data Tunnel cross-check must stay asymmetric"
