"""INC-ODD-001 phase 9: configured product of the runtime ODD monitor in the VisionPilot S-CORE configuration.

Lexical and structural pins on the phase 9 package and on what it reuses, not semantic validation:

- reuse: because phase 3 records no feature-model delta, ODD-CONFIG-001 types its platform stack by the
  existing generated projection DriverAssistanceVisionPilotSCOREReference of
  driverAssistanceVisionPilotSCOREReference; no feature, constraint, shared asset, configuration, receipt
  or projection changes, and no member-product type is specialized;
- composition and bindings: ODD-CONFIG-001 composes oddPlatformStack and oddMonitoringRealization
  (ODDMonitoringPhysicalSystem), binds centralComputer.os -> oddPlatformStack.osPlatform (Linux) and
  centralComputer.hypervisor -> oddPlatformStack.hypervisor (KVM), and keeps owned main-side scoreServices
  (EclipseSCORE) and guest VM layers (AndroidHLOS, AndroidSDVMiddleware) typed by the selected variants;
- receipt and dependencies: ODD-CONFIG-001 binds the exact committed sdv_product_line.receipt.json SHA-256
  (shared with DRIVING-CONFIG-002, HMI-CONFIG-001, EE-CONFIG-001 and EE-CONFIG-002), traces
  oddMonitoringPhysicalSystem, and inherits the two phase 8 realization gaps (GAP-ODD-001, GAP-ODD-002)
  plus gapODDProductLineAdmissionOpen;
- rule 5 links (dependency form, owner decision of 2026-12-06): oddComplianceMonitorSystem depends on
  visionPilot in odd_monitoring_framing.sysml, and only REQ-ODD-009 depends on eclipseSCORE and
  guestAndroidSDV in odd_monitoring_needs_requirements.sysml; the remaining twelve requirements carry zero
  feature links, and no PLEML document names INC-ODD-001;
- two tree views framing ProductLineConfigurationConcern and ProductModelAssemblyConcern (including exposing
  the configuredProduct usage for phase 11), naming-conventions registration of ODD-CONFIG-001, unique
  declared names, lexical hygiene, prose clarity, charter placement and guide Phase 9 parity.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import check_naming, check_prose_clarity  # noqa: E402
from sysml_shapes import braced_body, strip_comments  # noqa: E402
from test_odd_monitoring_framing import APPROVAL, DATED, PAST_BEHAVIOR  # noqa: E402
from test_odd_monitoring_physical_software_realization import (  # noqa: E402
    CLAUSE_NUMBER,
    GENERIC_REVIEWERS,
)

ODD = ROOT / "textual-notation-of-model" / "packages" / "features" / "odd"
SLICE = ODD / "odd_monitoring_variability_configuration.sysml"
FRAMING = ODD / "odd_monitoring_framing.sysml"
NEEDS = ODD / "odd_monitoring_needs_requirements.sysml"
PHYSICAL = ODD / "odd_monitoring_physical_software_realization.sysml"
VIEWS_INDEX = ODD / "VIEWS.md"
GUIDE = ROOT / "docs" / "guides" / "odd-monitoring-increment.md"
NAMING_DOC = ROOT / "docs" / "naming" / "naming-conventions.md"
PLATFORM_STACK = ROOT / "textual-notation-of-model" / "packages" / "architecture" / "sdv_platform_stack.sysml"
DRIVING_SLICE = ROOT / "textual-notation-of-model" / "packages" / "features" / "driving" / (
    "driver_assistance_variability_configuration.sysml"
)
HMI_SLICE = ROOT / "textual-notation-of-model" / "packages" / "features" / "hmi" / (
    "hmi_display_variability_configuration.sysml"
)
EE_SLICE = ROOT / "textual-notation-of-model" / "packages" / "features" / "ee" / (
    "ee_architecture_variability_configuration.sysml"
)
EE002_SLICE = ROOT / "textual-notation-of-model" / "packages" / "features" / "ee" / (
    "ee_network_timing_variability_configuration.sysml"
)
PLE = ROOT / "model-based-product-line-engineering"
CONFIGURATION = PLE / "feature-configurations" / "driver_assistance_visionpilot_score_reference.sysml"
PRODUCT_MODEL = PLE / "product-models" / "driver_assistance_visionpilot_score_reference.sysml"
RECEIPT = PLE / "feature-models" / "receipts" / "sdv_product_line.receipt.json"
MODEL_ROOTS = (ROOT / "textual-notation-of-model", PLE)

PACKAGE = "DE4SDV_ODDMonitoringVariabilityConfiguration"
FRAMING_PACKAGE = "DE4SDV_ODDMonitoringFraming"
PHYSICAL_PACKAGE = "DE4SDV_ODDMonitoringPhysicalSoftwareRealization"
PRODUCT_DEF = "ODDMonitoringVisionPilotSCOREConfiguredProduct"
IDENTITY = "ODD-CONFIG-001"
CONFIGURATION_NAME = "driverAssistanceVisionPilotSCOREReference"
PROJECTION = "DriverAssistanceVisionPilotSCOREReference"
DIGEST = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a"
FEATURE = "DE4SDV_SDVProductLineFeatureModel::SDVProductLineFeatureTree::platformStack::"

LAYERS = {
    "vehicleApplication": ("vehicleApplication", "visionPilot", "VisionPilotStack"),
    "middleware": ("middleware", "eclipseSCORE", "EclipseSCORE"),
    "osPlatform": ("osPlatform", "linux", "LinuxPlatform"),
    "hypervisor": ("hypervisor", "kvm", "KVMHypervisor"),
    "guestOSPlatform": ("guestOSPlatform", "android", "AndroidHLOS"),
    "guestMiddleware": ("guestMiddleware", "androidSDV", "AndroidSDVMiddleware"),
    "applicationMiddlewareAdapter": ("applicationMiddlewareAdapter", "visionPilotToSCORE", "VisionPilotToSCOREAdapter"),
}

PARTS = [
    ("oddPlatformStack", PROJECTION),
    ("oddMonitoringRealization", "ODDMonitoringPhysicalSystem"),
]

BINDINGS = {
    "oddCentralComputerOSBoundToSelectedOperatingSystem": (
        "oddMonitoringRealization.centralComputer.os",
        "oddPlatformStack.osPlatform",
    ),
    "oddCentralComputerHypervisorBoundToSelectedHypervisor": (
        "oddMonitoringRealization.centralComputer.hypervisor",
        "oddPlatformStack.hypervisor",
    ),
}

REFERENCED_LAYERS = {
    "ODDMonitoringCentralComputer": {"os": "OSPlatformLayer", "hypervisor": "HypervisorLayer"},
}

OWNED_PLATFORM_LAYERS = {
    "ODDMonitoringCentralComputer": {"scoreServices": "middleware"},
    "ODDMonitoringSDVCoreGuest": {"os": "guestOSPlatform", "sdvMiddleware": "guestMiddleware"},
    "ODDMonitoringIVIGuest": {"os": "guestOSPlatform"},
}

DEPENDENCIES = {
    "oddConfiguredRealizationTrace": (
        "configuredProduct::oddMonitoringRealization",
        f"{PHYSICAL_PACKAGE}::oddMonitoringPhysicalSystem",
    ),
    "oddConfiguredProductCandidateGateConsumerGap": (
        "configuredProduct",
        f"{PHYSICAL_PACKAGE}::gapODDCandidateGateConsumerUnbuilt",
    ),
    "oddConfiguredProductStatusGuestBrokerAndAppGap": (
        "configuredProduct",
        f"{PHYSICAL_PACKAGE}::gapODDStatusGuestBrokerAndAppUnbuilt",
    ),
    "oddConfiguredProductAdmissionGap": (
        "configuredProduct",
        f"{FRAMING_PACKAGE}::gapODDProductLineAdmissionOpen",
    ),
}

#: Rule 5 links in dependency form (owner decision of 2026-12-06).
SUBJECT_LINKS: dict[str, tuple[str, str]] = {
    "oddComplianceMonitorSystemOnVisionPilotFeature": ("oddComplianceMonitorSystem", "visionPilot"),
}
REQUIREMENT_LINKS: dict[str, tuple[str, str]] = {
    "reqExchangeODDMonitorOutputsOverEclipseSCOREOnEclipseSCORE": (
        "reqExchangeODDMonitorOutputsOverEclipseSCORE",
        "eclipseSCORE",
    ),
    "reqExchangeODDMonitorOutputsOverEclipseSCOREOnGuestAndroidSDV": (
        "reqExchangeODDMonitorOutputsOverEclipseSCORE",
        "guestAndroidSDV",
    ),
}

ALIASES = [
    ("oddSelectedVehicleApplication", f"{PROJECTION}::vehicleApplication"),
    ("oddSelectedMiddleware", f"{PROJECTION}::middleware"),
    ("oddSelectedOperatingSystem", f"{PROJECTION}::osPlatform"),
    ("oddSelectedHypervisor", f"{PROJECTION}::hypervisor"),
    ("oddSelectedGuestOperatingSystem", f"{PROJECTION}::guestOSPlatform"),
    ("oddSelectedGuestMiddleware", f"{PROJECTION}::guestMiddleware"),
    ("oddSelectedApplicationMiddlewareAdapter", f"{PROJECTION}::applicationMiddlewareAdapter"),
]

VIEWS = [
    (
        "oddProductLineConfigurationView",
        "oddProductLineConfigurationViewpoint",
        "ProductLineConfigurationViewpoint",
        "oddProductLineConfigurationConcern",
    ),
    (
        "oddProductModelAssemblyView",
        "oddProductModelAssemblyViewpoint",
        "ProductModelAssemblyViewpoint",
        "oddProductModelAssemblyConcern",
    ),
]

GUIDE_HEADING = "## Variability and configuration (Phase 9)"
GUIDE_LINK = "../../textual-notation-of-model/packages/features/odd/odd_monitoring_variability_configuration.sysml"


def _raw(path: Path = SLICE) -> str:
    return path.read_text(encoding="utf-8")


def _code(path: Path = SLICE) -> str:
    return strip_comments(_raw(path))


def _flat(text: str) -> str:
    return " ".join(text.split())


def _docs(path: Path = SLICE) -> str:
    return _flat(re.sub(r"(?m)^\s*\*\s?", " ", _raw(path)))


def _feature_links(path: Path) -> dict[str, tuple[str, str]]:
    code = _code(path)
    found = {
        m.group(1): (m.group(2), m.group(3))
        for m in re.finditer(
            rf"\bdependency\s+(\w+)\s+from\s+(\w+)\s+to\s+{re.escape(FEATURE)}(\w+)\s*;",
            code,
        )
    }
    assert len(found) == code.count("DE4SDV_SDVProductLineFeatureModel"), (
        f"unexpected feature reference form in {path.name}"
    )
    return found


def _receipt_record() -> dict:
    receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
    (model,) = [
        m for m in receipt["evaluation"]["feature_models"]
        if m["feature_model"] == "SDVProductLineFeatureModel"
    ]
    (record,) = [c for c in model["configurations"] if c["configuration"] == CONFIGURATION_NAME]
    return record


def test_the_charter_names_phase_9_after_phase_8() -> None:
    charter = braced_body(_code(FRAMING), "item oddMonitoringCharter : IncrementCharter")
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter, re.S)
    assert artifacts
    names = re.findall(r'"([^"]+)"', artifacts.group(1))
    assert names.index(PACKAGE) == names.index(PHYSICAL_PACKAGE) + 1
    assert names.count(PACKAGE) == 1
    assert re.search(rf"\bpackage\s+{PACKAGE}\s*\{{", _code())


def test_configured_product_composes_projection_and_phase_8_realization_with_two_bindings() -> None:
    code = _code()
    body = braced_body(code, f"part def {PRODUCT_DEF} :> ProductLineConfiguredProduct")
    parts = re.findall(r"(?m)^\s*(?:ref\s+)?part\s+(\w+)\s*:\s*(\w+)\s*;", body)
    assert parts == PARTS
    assert len(re.findall(r"\bpart\b", body)) == len(PARTS), "no braced or nested extra part in PRODUCT_DEF"
    assert "ref part" not in body
    assert ":>>" not in body
    assert "DriverAssistanceVisionPilotSCOREConfiguredProduct" not in code

    bindings = {
        m.group(1): (m.group(2), m.group(3))
        for m in re.finditer(r"(?s)\bbinding\s+(\w+)\s+bind\s+(\S+)\s*=\s*(\S+)\s*;", body)
    }
    assert bindings == BINDINGS
    assert len(re.findall(r"\bbinding\b", body)) == len(BINDINGS)
    assert len(bindings) == len(re.findall(r"\bbind\b", code))

    # Central computer references generic OS and hypervisor; owned S-CORE and guest layers match selected variants.
    physical = _code(PHYSICAL)
    stack = _code(PLATFORM_STACK)
    for part_def, layers in REFERENCED_LAYERS.items():
        part_body = braced_body(physical, f"part def {part_def}")
        for layer, generic in layers.items():
            assert f"ref part {layer} : {generic};" in part_body, (part_def, layer)

    for _selection, (variation, variant, definition) in LAYERS.items():
        variants = braced_body(stack, f"variation part {variation} :")
        assert re.search(rf"\bvariant\s+(?:ref\s+)?part\s+{variant}\s*:\s*{definition}\b", variants), variant

    for part_def, layers in OWNED_PLATFORM_LAYERS.items():
        part_body = braced_body(physical, f"part def {part_def}")
        for layer, selection in layers.items():
            typed = LAYERS[selection][2]
            assert re.search(rf"(?<!ref )\bpart\s+{layer}\s*:\s*{typed}\b", part_body), (part_def, layer, typed)


def test_configured_product_is_no_member_product_and_restates_no_platform_layer_type() -> None:
    code = _code()
    assert re.findall(r":>(?!>)\s*([\w:]+)", code) == ["ProductLineConfiguredProduct"]
    assert not re.search(r"\bspecializes\b", code)
    assert not re.search(r"\b(?:satisfy|verify)\b", code)
    assert "ProductLineMemberProduct" not in code and "DE4SDV_AEBSProductLineScope" not in code
    assert re.findall(r"\bpart <'([A-Z-]+-\d+)'> (\w+) : (\w+)\s*\{", code) == [
        (IDENTITY, "configuredProduct", PRODUCT_DEF),
    ]
    for definition in (
        *(d for _v, _var, d in LAYERS.values()),
        "SDVPlatformStack",
        "OSPlatformLayer",
        "HypervisorLayer",
    ):
        assert not re.search(rf"\b(?:ref\s+)?part\s+\w+\s*:\s*{definition}\b", code), definition


def test_configured_product_traces_realization_and_inherits_product_gaps_only() -> None:
    code = _flat(_code())
    found = {
        name: (client, supplier)
        for name, client, supplier in re.findall(r"\bdependency\s+(\w+)\s+from\s+([\w:]+)\s+to\s+([\w:]+)\s*;", code)
    }
    assert found == DEPENDENCIES
    assert len(re.findall(r"\bdependency\b", code)) == len(DEPENDENCIES)

    # Confirm the referenced usage exists and ALL Phase 8 IncrementGap items are inherited.
    physical = _raw(PHYSICAL)
    assert re.search(r"(?m)^  part oddMonitoringPhysicalSystem : ODDMonitoringPhysicalSystem\s*\{", physical)
    phase8_gaps = dict(re.findall(r"\bitem\s+<'([^']+)'>\s+(\w+)\s*:\s*IncrementGap\s*\{", _code(PHYSICAL)))
    assert phase8_gaps == {
        "GAP-ODD-001": "gapODDCandidateGateConsumerUnbuilt",
        "GAP-ODD-002": "gapODDStatusGuestBrokerAndAppUnbuilt",
    }
    assert re.search(r"\bitem gapODDProductLineAdmissionOpen : IncrementGap\s*\{", _raw(FRAMING))


def test_odd_config_001_binds_exact_committed_receipt_and_reuses_without_ple_changes() -> None:
    digest = hashlib.sha256(RECEIPT.read_bytes()).hexdigest()
    pattern = r'attribute receiptSha256 : ScalarValues::String = "([0-9a-f]{64})";'
    assert re.findall(pattern, _raw(SLICE)) == [digest] == [DIGEST]
    assert re.findall(pattern, _raw(DRIVING_SLICE)) == [digest]
    assert re.findall(pattern, _raw(HMI_SLICE)) == [digest]
    assert re.findall(pattern, _raw(EE_SLICE)) == [digest]
    assert re.findall(pattern, _raw(EE002_SLICE)) == [digest]
    (header,) = re.findall(r"\* Receipt SHA-256: ([0-9a-f]{64})", _raw(PRODUCT_MODEL))
    assert header == digest

    receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
    sources = [s for s in receipt["sources"] if not s["path"].startswith(".sysand/")]
    assert len(sources) >= 30
    for source in sources:
        path = ROOT / source["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == source["sha256"], source["path"]
    assert str(CONFIGURATION.relative_to(ROOT)) in {s["path"] for s in sources}

    record = _receipt_record()
    assert record["projection_name"] == PROJECTION
    assert record["valid"] is True and record["admission"]["admitted"] is False
    assert {d["variation"]: d["variant"] for d in record["derived_variants"]} == {
        sel: var for sel, (_v, var, _d) in LAYERS.items()
    }
    assert {
        "capabilities.hmiDisplay",
        "capabilities.adaptiveCruiseControl",
        "capabilities.laneKeepAssist",
        "sensingBoundary.camera",
        "platformStack.visionPilot",
        "platformStack.eclipseSCORE",
        "platformStack.linux",
        "platformStack.kvm",
        "platformStack.guestAndroid",
        "platformStack.guestAndroidSDV",
    } <= set(record["selected"])

    # Guard that the slice docs match the committed receipt's selected layers, capabilities, and verdict.
    docs = _docs()
    for phrase in (
        "The receipt records the configuration as valid, and the governed scope does not admit it.",
        "selected operating system, Linux (osPlatform)",
        "selected hypervisor, KVM (hypervisor)",
        "Main-side middleware services and guest VM layers depart from one instance and one owner per layer.",
        "Therefore, the platform stack is not their sole owner.",
        "The reused configuration also selects camera sensing, the HMI display, adaptive cruise control, and lane-keep assist.",
        "This increment claims nothing of adaptive cruise control or lane-keep assist.",
        "The main side selects VisionPilot, Eclipse S-CORE, Linux, and KVM.",
        "The guest side selects Android with the AAOS SDV middleware.",
        "The derived adapter is the VisionPilot-to-S-CORE adapter.",
        "Configuration evidence only.",
    ):
        assert phrase in docs, phrase


def test_rule_5_links_bind_subject_to_visionpilot_and_only_req_odd_009_to_score_and_aaos() -> None:
    assert _feature_links(FRAMING) == SUBJECT_LINKS
    assert _feature_links(NEEDS) == REQUIREMENT_LINKS
    assert not {f for _c, f in REQUIREMENT_LINKS.values()} & {f for _c, f in SUBJECT_LINKS.values()}

    # Only REQ-ODD-009 carries requirement-level feature dependencies; the other 12 carry none.
    reqs = re.findall(r"\brequirement <'(REQ-ODD-\d{3})'> (\w+) :", _raw(NEEDS))
    assert len(reqs) == 13
    non_platform_req_names = {name for short, name in reqs if short != "REQ-ODD-009"}
    non_platform_req_shorts = {short for short, _name in reqs if short != "REQ-ODD-009"}
    needs_code = _code(NEEDS)
    for m in re.finditer(r"\bdependency\b[^;{]*\bfrom\b(.*?)\bto\b([^;]+);", needs_code, re.S):
        clients = [c.strip().split("::")[-1].strip("'\"<>") for c in m.group(1).split(",") if c.strip()]
        for client in clients:
            assert client not in non_platform_req_names and client not in non_platform_req_shorts, (
                f"unexpected dependency on platform-neutral requirement {client}"
            )
    assert "DE4SDV_SDVPlatformStack" not in needs_code
    assert "DE4SDV_SDVPlatformStack" not in _code(FRAMING)

    # No PLEML feature-model, configuration, projection, or shared-asset file names INC-ODD-001.
    documents = [
        *sorted((PLE / "feature-models").rglob("*.sysml")),
        *sorted((PLE / "feature-configurations").rglob("*.sysml")),
        *sorted((PLE / "product-models").glob("*.sysml")),
        PLATFORM_STACK,
    ]
    assert len(documents) >= 30
    for path in documents:
        text = _raw(path)
        for token in (
            "DE4SDV_ODDMonitoring",
            "oddComplianceMonitorSystem",
            "ODDMonitoringPhysicalSystem",
            IDENTITY,
            "REQ-ODD-",
        ):
            assert token not in text, (path.name, token)

    for path in sorted(ODD.glob("odd_monitoring_*.sysml")):
        if path not in (FRAMING, NEEDS):
            assert "DE4SDV_SDVProductLineFeatureModel" not in _code(path), path.name


def test_two_tree_views_frame_configuration_and_assembly_concerns_and_expose_usage() -> None:
    code = _code()
    aliases = re.findall(r"(?s)\balias\s+(\w+)\s+for\s+([\w:]+)\s*;", code)
    assert aliases == ALIASES

    views = re.findall(r"(?m)^\s*view\s+(\w+)\s*\{", code)
    assert views == [v[0] for v in VIEWS]
    for vname, vp_usage, vp_type, concern in VIEWS:
        vbody = braced_body(code, f"view {vname}")
        assert re.search(rf"\bviewpoint\s+{vp_usage}\s*:\s*{vp_type}\s*\{{\s*frame\s+{concern}\s*;\s*\}}", vbody)
        assert "attribute showAnnotationRows = false;" in vbody
        assert "attribute maxCompartmentEntries = 0;" in vbody
        assert "render asTreeDiagram;" in vbody

    cfg_body = braced_body(code, "view oddProductLineConfigurationView")
    assert re.findall(r"\bexpose\s+([^;]+);", cfg_body) == [PROJECTION, *(name for name, _ in ALIASES)]

    asm_body = braced_body(code, "view oddProductModelAssemblyView")
    assert re.findall(r"\bexpose\s+([^;]+);", asm_body) == [
        PRODUCT_DEF,
        f"{PRODUCT_DEF}::oddPlatformStack",
        f"{PRODUCT_DEF}::oddMonitoringRealization",
        f"{PRODUCT_DEF}::oddCentralComputerOSBoundToSelectedOperatingSystem",
        f"{PRODUCT_DEF}::oddCentralComputerHypervisorBoundToSelectedHypervisor",
        "configuredProduct",
    ]
    assert "filter not (@ SysML::AllocationUsage);" in asm_body

    # No view exposes an inherited feature by qualified name.
    product_own = braced_body(code, f"part def {PRODUCT_DEF} :> ProductLineConfiguredProduct")
    members = set(re.findall(r"\b(?:part|binding)\s+(\w+)\b", product_own))
    for exposed in re.findall(r"\bexpose\s+([\w:]+)\s*;", code):
        parts = exposed.split("::")
        assert len(parts) <= 2, exposed
        if len(parts) == 2:
            assert parts[0] == PRODUCT_DEF and parts[1] in members, exposed

    # Concern stakeholders match Phase 9 method conventions.
    cfg_concern = braced_body(code, "concern oddProductLineConfigurationConcern : ProductLineConfigurationConcern")
    assert "subject;" in cfg_concern
    assert re.findall(r"\bstakeholder\s+\w+\s*:\s*(\w+)\s*;", cfg_concern) == [
        "ProductLineEngineer",
        "SystemArchitect",
        "OpenSourceReviewer",
    ]
    asm_concern = braced_body(code, "concern oddProductModelAssemblyConcern : ProductModelAssemblyConcern")
    assert "subject;" in asm_concern
    assert re.findall(r"\bstakeholder\s+\w+\s*:\s*(\w+)\s*;", asm_concern) == [
        "SystemArchitect",
        "VerificationEngineer",
        "OpenSourceReviewer",
    ]

    # VIEWS.md lists both Phase 9 views under odd_monitoring_variability_configuration.sysml, with zero view deviations.
    index = _raw(VIEWS_INDEX)
    section = index.split("## `odd_monitoring_variability_configuration.sysml`", 1)[1].split("\n## ", 1)[0]
    assert re.findall(r"^### `(\w+)`", section, re.M) == [v[0] for v in VIEWS]
    import test_views_per_phase as vpp
    assert not any(inc == "INC-ODD-001" for inc, _view in vpp.KNOWN_DEVIATIONS)


def test_naming_conventions_lexical_hygiene_prose_clarity_and_unique_declarations() -> None:
    assert f"`{IDENTITY}`" in _raw(NAMING_DOC)
    assert check_naming._CONFIG_IDENTITY.search(IDENTITY)

    raw = _raw()
    prose = _flat(" ".join(re.sub(r"(?m)^\s*\*\s?", " ", m) for m in re.findall(r"/\*(.*?)\*/", raw, re.S)))
    guide_p9 = _raw(GUIDE).split(GUIDE_HEADING + "\n", 1)[1].split("\n## ", 1)[0]
    for label, text in ((SLICE.name, raw), ("guide Phase 9 section", guide_p9)):
        for ban in (PAST_BEHAVIOR, APPROVAL, DATED, CLAUSE_NUMBER):
            matches = ban.findall(text)
            assert not matches, (label, ban.pattern, matches)
        assert not re.search(r"(?i)\b(?:the owner said|owner's words|in his words|he said)\b", _flat(text)), label
        assert not re.search(r"(?i)\b(?:issue|pull request|PR)\s*#?\d+|#\d{2,}", _flat(text)), label
    for label, text in ((f"{SLICE.name} prose", prose), ("guide Phase 9 section", guide_p9)):
        matches = GENERIC_REVIEWERS.findall(text)
        assert not matches, (label, GENERIC_REVIEWERS.pattern, matches)

    assert check_naming.check_identifier_tokens_in_text(raw, display_path=SLICE.name, suffix=".sysml") == []
    assert check_prose_clarity.check_text(raw, path=SLICE.relative_to(ROOT).as_posix(), suffix=".sysml") == []

    # System 1 configured product def must not name bench/simulator hosts.
    product_raw = braced_body(raw, f"part def {PRODUCT_DEF} :> ProductLineConfiguredProduct")
    assert not re.search(r"(?i)\b(?:bench|simulator|CARLA|Town06_Opt|guest host)\b", product_raw)

    # Top-level and package declarations stay globally unique except canonical Phase 9 usage/attribute/roles.
    decl = re.compile(
        r"(?m)^\s*(?:part|attribute|binding|dependency|alias|concern|view|viewpoint)"
        r"(?:\s+def)?\s+(?:<'[^']+'>\s+)?(\w+)\b"
    )
    body = braced_body(_code(), f"package {PACKAGE}")
    declared = set(decl.findall(body)) - {
        "configuredProduct",
        "receiptSha256",
        "productLineEngineer",
        "systemArchitect",
        "verificationEngineer",
        "reviewer",
        "showAnnotationRows",
        "maxCompartmentEntries",
    }
    taken: dict[str, list[str]] = {}
    for root in MODEL_ROOTS:
        for path in sorted(root.rglob("*.sysml")):
            if path == SLICE:
                continue
            other = set(decl.findall(_code(path)))
            for name in sorted(declared & other):
                taken.setdefault(name, []).append(path.name)
    assert not taken, f"declared in another package too: {taken}"


def test_guide_documents_phase_9_and_advances_next_obligation_to_phase_10() -> None:
    guide = _raw(GUIDE)
    flat = _flat(guide)
    assert guide.count(GUIDE_HEADING + "\n") == 1
    assert (
        guide.index("## Physical and software realization (Phase 8)")
        < guide.index(GUIDE_HEADING)
        < guide.index("## Verification and evidence (Phase 10, slices 10a and 10b)")
        < guide.index("## What the framing already records as open")
    )
    assert (
        "**Status: Phases 0 to 10 (slices 10a and 10b), proposal.** Coverage includes "
        "framing, concerns, operational context, capability classification, needs, "
        "requirements, architecture, physical realization, variability configuration and "
        "Phase 10 verification and evidence."
    ) in flat
    assert "The next model obligation is **Phase 11 (baseline)**" in flat
    assert "The next model obligation is **Phase 10" not in flat
    assert "The next model obligation is **Phase 9**" not in flat
    assert flat.count("The next model obligation is") == 1
    assert "Phase 11 onward waits for a further decision of the owner." in flat

    raw_sec = guide.split(GUIDE_HEADING + "\n", 1)[1].split("\n## ", 1)[0]
    assert all(len(line) <= 79 or "](" in line for line in raw_sec.splitlines()), "wrap guide Phase 9 at 79 chars"
    sec = _flat(raw_sec)
    for token in (
        IDENTITY,
        PACKAGE,
        PRODUCT_DEF,
        PROJECTION,
        CONFIGURATION_NAME,
        "valid, and the governed scope does not admit it",
        "oddCentralComputerOSBoundToSelectedOperatingSystem",
        "oddCentralComputerHypervisorBoundToSelectedHypervisor",
        "scoreServices",
        "oddComplianceMonitorSystemOnVisionPilotFeature",
        "reqExchangeODDMonitorOutputsOverEclipseSCOREOnEclipseSCORE",
        "reqExchangeODDMonitorOutputsOverEclipseSCOREOnGuestAndroidSDV",
        "GAP-ODD-001",
        "GAP-ODD-002",
        "gapODDProductLineAdmissionOpen",
        "oddProductLineConfigurationView",
        "oddProductModelAssemblyView",
        "tests/test_odd_monitoring_variability_configuration.py",
    ):
        assert token in sec, token
    assert f"]({GUIDE_LINK})" in guide
    check_sec = _flat(guide.split("## Check the framing change", 1)[1])
    assert "tests/test_odd_monitoring_variability_configuration.py" in check_sec
