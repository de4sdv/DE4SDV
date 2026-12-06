"""INC-EE-002 phase 9: configured product of the timed zonal vehicle network in the VisionPilot S-CORE configuration.

Lexical pins on the phase 9 package and on what it reuses, not semantic validation:

- reuse: because phase 3 records no feature-model delta, EE-CONFIG-002 types its platform stack by the
  existing generated projection DriverAssistanceVisionPilotSCOREReference of
  driverAssistanceVisionPilotSCOREReference; no feature, constraint, shared asset, configuration, receipt
  or projection changes, and no member-product type is specialized;
- composition and bindings: EE-CONFIG-002 composes eeTimedPlatformStack, eeTimedPhysicalTopology (phase 8 E/E)
  and eeTimedSoftwareRealization (phase 8 software), binds eeTimedSwCentralOS -> osPlatform and
  eeTimedSwCentralSCORE -> middleware, and leaves all three MCU EETimedEmbeddedRuntimeLayer usages
  (eeTimedSwActZoneRuntime, eeTimedSwOtherZoneRuntime, eeTimedSwActRuntime) unbound;
- receipt and dependencies: EE-CONFIG-002 binds the exact committed sdv_product_line.receipt.json SHA-256
  (same receipt as DRIVING-CONFIG-002, HMI-CONFIG-001 and EE-CONFIG-001), traces both phase 8 realizations,
  and inherits the three product-side phase 8 gaps while leaving System 2 testbed gaps outside System 1;
- rule 5 links (dependency form): eeTimedVehicleNetworkSystem carries no feature link (common-candidate
  content), and only REQ-EE-012 depends on eclipseSCORE in ee_network_timing_needs_requirements.sysml;
- two tree views framing ProductLineConfigurationConcern and ProductModelAssemblyConcern, naming-registry
  acceptance of EE-CONFIG-002, unique declared names, lexical hygiene, charter placement and guide Phase 9.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

from sysml_shapes import braced_body, strip_comments

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import check_naming  # noqa: E402
from test_ee_network_timing_framing import APPROVAL, DATED, PAST_BEHAVIOR  # noqa: E402
from test_ee_network_timing_functional_architecture import CLAUSE_NUMBER  # noqa: E402

EE = ROOT / "textual-notation-of-model" / "packages" / "features" / "ee"
SLICE = EE / "ee_network_timing_variability_configuration.sysml"
FRAMING = EE / "ee_network_timing_framing.sysml"
NEEDS = EE / "ee_network_timing_needs_requirements.sysml"
EE_REALIZATION = EE / "ee_network_timing_physical_ee_realization.sysml"
SW_REALIZATION = EE / "ee_network_timing_physical_software_realization.sysml"
GUIDE = ROOT / "docs" / "guides" / "ee-network-timing-increment.md"
NAMING_DOC = ROOT / "docs" / "naming" / "naming-conventions.md"
PLATFORM_STACK = ROOT / "textual-notation-of-model" / "packages" / "architecture" / "sdv_platform_stack.sysml"
EE001_SLICE = EE / "ee_architecture_variability_configuration.sysml"
DRIVING_SLICE = ROOT / "textual-notation-of-model" / "packages" / "features" / "driving" / (
    "driver_assistance_variability_configuration.sysml"
)
HMI_SLICE = ROOT / "textual-notation-of-model" / "packages" / "features" / "hmi" / (
    "hmi_display_variability_configuration.sysml"
)
PLE = ROOT / "model-based-product-line-engineering"
CONFIGURATION = PLE / "feature-configurations" / "driver_assistance_visionpilot_score_reference.sysml"
PRODUCT_MODEL = PLE / "product-models" / "driver_assistance_visionpilot_score_reference.sysml"
RECEIPT = PLE / "feature-models" / "receipts" / "sdv_product_line.receipt.json"
MODEL_ROOTS = (ROOT / "textual-notation-of-model", PLE)

PACKAGE = "DE4SDV_EENetworkTimingVariabilityConfiguration"
EE_PACKAGE = "DE4SDV_EENetworkTimingPhysicalEERealization"
SW_PACKAGE = "DE4SDV_EENetworkTimingPhysicalSoftwareRealization"
PRODUCT_DEF = "EETimedVehicleNetworkVisionPilotSCOREConfiguredProduct"
IDENTITY = "EE-CONFIG-002"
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
    ("eeTimedPlatformStack", PROJECTION),
    ("eeTimedPhysicalTopology", "EETimedVehicleNetworkPhysicalSystem"),
    ("eeTimedSoftwareRealization", "EETimedVehicleNetworkSoftwareSystem"),
]

BINDINGS = {
    "eeTimedCentralOSBoundToSelectedOperatingSystem": (
        "eeTimedSoftwareRealization.eeTimedCentralSoftware.eeTimedSwCentralOS",
        "eeTimedPlatformStack.osPlatform",
    ),
    "eeTimedCentralSCOREBoundToSelectedMiddleware": (
        "eeTimedSoftwareRealization.eeTimedCentralSoftware.eeTimedSwCentralSCORE",
        "eeTimedPlatformStack.middleware",
    ),
}

DEPENDENCIES = {
    "eeTimedConfiguredPhysicalTopologyTrace": (
        "configuredProduct::eeTimedPhysicalTopology",
        f"{EE_PACKAGE}::eeTimedVehicleNetworkPhysicalSystem",
    ),
    "eeTimedConfiguredSoftwareRealizationTrace": (
        "configuredProduct::eeTimedSoftwareRealization",
        f"{SW_PACKAGE}::eeTimedVehicleNetworkSoftwareSystem",
    ),
    "eeTimedConfiguredProductConfigNamedByRoleGap": (
        "configuredProduct",
        f"{EE_PACKAGE}::gapEETimedConfigurationNamedByRole",
    ),
    "eeTimedConfiguredProductSwRuntimeGap": (
        "configuredProduct",
        f"{SW_PACKAGE}::gapEETimedSwRuntimeNotSelected",
    ),
    "eeTimedConfiguredProductSwImplementationGap": (
        "configuredProduct",
        f"{SW_PACKAGE}::gapEETimedSwImplementationOpen",
    ),
}

BENCH_GAPS = ("gapEETimingTestbedOrchestrationOpen", "gapEETimingHostJitterAndPreemptRt")

#: Rule 5 links in dependency form: timed vehicle network stays unlinked (common-candidate content),
#: only REQ-EE-012 -> eclipseSCORE.
SUBJECT_LINKS: dict[str, tuple[str, str]] = {}
REQUIREMENT_LINKS: dict[str, tuple[str, str]] = {
    "reqTakeCommandsOnlyFromSCOREPathOnEclipseSCORE": ("reqTakeCommandsOnlyFromSCOREPath", "eclipseSCORE"),
}

ALIASES = [
    ("eeTimedSelectedVehicleApplication", f"{PROJECTION}::vehicleApplication"),
    ("eeTimedSelectedMiddleware", f"{PROJECTION}::middleware"),
    ("eeTimedSelectedOperatingSystem", f"{PROJECTION}::osPlatform"),
    ("eeTimedSelectedHypervisor", f"{PROJECTION}::hypervisor"),
    ("eeTimedSelectedGuestOperatingSystem", f"{PROJECTION}::guestOSPlatform"),
    ("eeTimedSelectedGuestMiddleware", f"{PROJECTION}::guestMiddleware"),
    ("eeTimedSelectedApplicationMiddlewareAdapter", f"{PROJECTION}::applicationMiddlewareAdapter"),
]

CONCERNS = {
    "eeTimedProductLineConfigurationConcern": (
        "ProductLineConfigurationConcern",
        ["ProductLineEngineer", "SystemArchitect", "OpenSourceReviewer"],
    ),
    "eeTimedProductModelAssemblyConcern": (
        "ProductModelAssemblyConcern",
        ["SystemArchitect", "VerificationEngineer", "OpenSourceReviewer"],
    ),
}

VIEWS = [
    ("eeTimedProductLineConfigurationView", "eeTimedProductLineConfigurationViewpoint",
     "ProductLineConfigurationViewpoint", "eeTimedProductLineConfigurationConcern"),
    ("eeTimedProductModelAssemblyView", "eeTimedProductModelAssemblyViewpoint",
     "ProductModelAssemblyViewpoint", "eeTimedProductModelAssemblyConcern"),
]

GUIDE_HEADING = "## Variability and configuration (Phase 9)"
GUIDE_LINK = "../../textual-notation-of-model/packages/features/ee/ee_network_timing_variability_configuration.sysml"
GUIDE_STATUS = '**Status: Phases 0 to 10 (framing through variability configuration and Phase 10 verification and evidence, slices 10a and 10b), proposal.**'
GUIDE_NEXT = 'The next model obligation is **Phase 11**: the baseline decision, gap dispositions and lifecycle admission judgment (`incrementHasBaselineDecision`, `baselineDecisionStatesDisposition` and `openGapStatesDisposition`).'


def _raw(path: Path = SLICE) -> str:
    assert path.exists(), f"missing file: {path}"
    return path.read_text(encoding="utf-8")


def _code(path: Path = SLICE) -> str:
    return strip_comments(_raw(path))


def _flat(text: str) -> str:
    return " ".join(text.split())


def _feature_links(path: Path) -> dict[str, tuple[str, str]]:
    found = {}
    for m in re.finditer(
        rf"\bdependency\s+(\w+)\s+from\s+(\w+)\s+to\s+{re.escape(FEATURE)}(\w+)\s*;",
        _code(path),
    ):
        found[m.group(1)] = (m.group(2), m.group(3))
    return found


def _receipt_record() -> dict:
    receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
    (model,) = [m for m in receipt["evaluation"]["feature_models"]
                if m["feature_model"] == "SDVProductLineFeatureModel"]
    (record,) = [c for c in model["configurations"] if c["configuration"] == CONFIGURATION_NAME]
    return record


def test_the_charter_names_phase_9_after_the_software_realization() -> None:
    charter = braced_body(_code(FRAMING), "item eeNetworkTimingCharter : IncrementCharter")
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter, re.S)
    assert artifacts
    names = re.findall(r'"([^"]+)"', artifacts.group(1))
    assert names.index(PACKAGE) == names.index(SW_PACKAGE) + 1
    assert names[names.index(PACKAGE) + 1:] == ["DE4SDV_EENetworkTimingVerificationEvidence"]
    assert names.count(PACKAGE) == 1
    assert re.search(rf"\bpackage\s+{PACKAGE}\s*\{{", _code())


def test_the_configured_product_composes_projection_and_both_phase_8_realizations_with_two_bindings() -> None:
    body = braced_body(_code(), f"part def {PRODUCT_DEF} :> ProductLineConfiguredProduct")
    parts = re.findall(r"(?m)^\s*part\s+(\w+)\s*:\s*(\w+)\s*;", body)
    assert parts == PARTS
    assert len(re.findall(r"\bpart\b", body)) == len(PARTS)
    assert not re.search(r"\bref\b", body)
    bindings = {
        m.group(1): (m.group(2), m.group(3))
        for m in re.finditer(r"(?s)\bbinding\s+(\w+)\s+bind\s+(\S+)\s+=\s+(\S+)\s*;", body)
    }
    assert bindings == BINDINGS
    assert len(re.findall(r"\bbinding\b", body)) == len(BINDINGS)
    # Central stack references the two bound platform layers; all three MCU runtimes stay owned and unbound.
    sw_code = _code(SW_REALIZATION)
    central = braced_body(sw_code, "part def EETimedCentralSoftwareStack")
    assert "ref part eeTimedSwCentralOS : OSPlatformLayer;" in central
    assert "ref part eeTimedSwCentralSCORE : EclipseSCORE;" in central
    act_zone = braced_body(sw_code, "part def EETimedActuationZoneSoftwareStack")
    other_zone = braced_body(sw_code, "part def EETimedOtherZoneSoftwareStack")
    act = braced_body(sw_code, "part def EETimedActuationSoftwareStack")
    assert "part eeTimedSwActZoneRuntime : EETimedEmbeddedRuntimeLayer;" in act_zone
    assert "part eeTimedSwOtherZoneRuntime : EETimedEmbeddedRuntimeLayer;" in other_zone
    assert "part eeTimedSwActRuntime : EETimedEmbeddedRuntimeLayer;" in act


def test_the_configured_product_is_no_member_product_and_restates_no_platform_layer_type() -> None:
    code = _code()
    assert re.findall(r":>(?!>)\s*([\w:]+)", code) == ["ProductLineConfiguredProduct"]
    assert not re.search(r"\bspecializes\b", code)
    assert "ProductLineMemberProduct" not in code and "DE4SDV_AEBSProductLineScope" not in code
    assert re.findall(r"\bpart <'([A-Z-]+-\d+)'> (\w+) : (\w+)\s*\{", code) == [
        (IDENTITY, "configuredProduct", PRODUCT_DEF)
    ]
    for definition in [*(d for _v, _var, d in LAYERS.values()), "SDVPlatformStack",
                       "OSPlatformLayer", "HypervisorLayer", "EETimedEmbeddedRuntimeLayer", "ComputeNode"]:
        assert not re.search(rf"\b(?:ref\s+)?part\s+\w+\s*:\s*{definition}\b", code), definition


def test_the_configured_product_traces_both_realizations_and_inherits_three_product_gaps_only() -> None:
    code = _flat(_code())
    found = {
        name: (client, supplier)
        for name, client, supplier in re.findall(r"\bdependency\s+(\w+)\s+from\s+([\w:]+)\s+to\s+([\w:]+)\s*;", code)
    }
    assert found == DEPENDENCIES
    assert len(re.findall(r"\bdependency\b", code)) == len(DEPENDENCIES)
    for gap in BENCH_GAPS:
        assert gap not in code, f"System 2 bench gap {gap} must not be inherited by System 1"
    # Closed Phase 8 E/E gap is not inherited; verify every trace and gap target exists in its Phase 8 package.
    assert "gapEETimedNodeSoftwareOpen" not in code
    ee_code = _code(EE_REALIZATION)
    sw_code = _code(SW_REALIZATION)
    assert "part eeTimedVehicleNetworkPhysicalSystem : EETimedVehicleNetworkPhysicalSystem {" in ee_code
    assert "part eeTimedVehicleNetworkSoftwareSystem : EETimedVehicleNetworkSoftwareSystem {" in sw_code
    assert "item gapEETimedConfigurationNamedByRole : IncrementGap" in ee_code
    assert "item gapEETimedSwRuntimeNotSelected : IncrementGap" in sw_code
    assert "item gapEETimedSwImplementationOpen : IncrementGap" in sw_code


def test_ee_config_002_binds_the_exact_committed_receipt_shared_with_driving_hmi_and_ee001() -> None:
    digest = hashlib.sha256(RECEIPT.read_bytes()).hexdigest()
    pattern = r'attribute receiptSha256 : ScalarValues::String = "([0-9a-f]{64})";'
    assert re.findall(pattern, _raw(SLICE)) == [digest] == [DIGEST]
    assert re.findall(pattern, _raw(DRIVING_SLICE)) == [digest]
    assert re.findall(pattern, _raw(HMI_SLICE)) == [digest]
    assert re.findall(pattern, _raw(EE001_SLICE)) == [digest]
    (header,) = re.findall(r"\* Receipt SHA-256: ([0-9a-f]{64})", _raw(PRODUCT_MODEL))
    assert header == digest


def test_reuse_changes_no_document_the_receipt_reads_and_matches_receipt_record() -> None:
    receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
    sources = [s for s in receipt["sources"] if not s["path"].startswith(".sysand/")]
    assert len(sources) >= 30
    for source in sources:
        path = ROOT / source["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == source["sha256"], source["path"]
    record = _receipt_record()
    assert record["projection_name"] == PROJECTION
    assert record["valid"] is True and record["admission"]["admitted"] is False
    assert {d["variation"]: d["variant"] for d in record["derived_variants"]} == {
        sel: var for sel, (_v, var, _d) in LAYERS.items()
    }


def test_rule_5_links_keep_timed_vehicle_network_unlinked_and_link_only_req_ee_012_to_eclipse_score() -> None:
    assert _feature_links(FRAMING) == SUBJECT_LINKS == {}
    assert _feature_links(NEEDS) == REQUIREMENT_LINKS
    # No feature-model document, configuration or projection mentions INC-EE-002 or EE-CONFIG-002.
    documents = [
        *sorted((PLE / "feature-models").rglob("*.sysml")),
        *sorted((PLE / "feature-configurations").rglob("*.sysml")),
        *sorted((PLE / "product-models").glob("*.sysml")),
        PLATFORM_STACK,
    ]
    for path in documents:
        text = _raw(path)
        for token in ("INC-EE-002", "DE4SDV_EENetworkTiming", "eeTimedVehicleNetworkSystem", IDENTITY, "REQ-EE-01", "REQ-EE-02"):
            assert token not in text, (path.name, token)
    for path in sorted(EE.glob("ee_network_timing_*.sysml")):
        if path != NEEDS:
            assert "DE4SDV_SDVProductLineFeatureModel" not in _code(path), path.name


def test_two_tree_views_frame_configuration_and_assembly_concerns() -> None:
    code = _code()
    concerns = re.findall(r"(?m)^\s*concern\s+(\w+)\s*:\s*(\w+)\s*\{", code)
    assert [name for name, _ in concerns] == list(CONCERNS)
    for name, ctype in concerns:
        expected_type, expected_stakeholders = CONCERNS[name]
        assert ctype == expected_type, name
        cbody = braced_body(code, f"concern {name} : {ctype}")
        assert re.search(r"(?m)^\s*subject\s*;", cbody), name
        stakeholders = re.findall(r"(?m)^\s*stakeholder\s+\w+\s*:\s*(\w+)\s*;", cbody)
        assert stakeholders == expected_stakeholders, name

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
        assert "::**" not in vbody and "::*;" not in vbody

    cfg_body = braced_body(code, "view eeTimedProductLineConfigurationView")
    assert re.findall(r"\bexpose\s+([^;]+);", cfg_body) == [PROJECTION, *(name for name, _ in ALIASES)]
    assert "filter " not in cfg_body
    asm_body = braced_body(code, "view eeTimedProductModelAssemblyView")
    assert re.findall(r"\bexpose\s+([^;]+);", asm_body) == [
        PRODUCT_DEF,
        f"{PRODUCT_DEF}::eeTimedPlatformStack",
        f"{PRODUCT_DEF}::eeTimedPhysicalTopology",
        f"{PRODUCT_DEF}::eeTimedSoftwareRealization",
        f"{PRODUCT_DEF}::eeTimedCentralOSBoundToSelectedOperatingSystem",
        f"{PRODUCT_DEF}::eeTimedCentralSCOREBoundToSelectedMiddleware",
        "configuredProduct",
    ]
    assert re.findall(r"\bfilter\s+([^;]+);", asm_body) == ["not (@ SysML::AllocationUsage)"]

    import test_views_per_phase as vpp
    assert not any(inc == "INC-EE-002" for inc, _v in vpp.KNOWN_DEVIATIONS)


def test_naming_conventions_and_check_naming_accept_ee_config_002() -> None:
    assert f"`{IDENTITY}`" in _raw(NAMING_DOC)
    assert check_naming._CONFIG_IDENTITY.search(IDENTITY)
    assert check_naming.check_identifier_tokens_in_text(_raw(SLICE), display_path=SLICE.name, suffix=".sysml") == []
    assert check_naming.check_identifier_tokens_in_text(_raw(GUIDE), display_path=GUIDE.name, suffix=".md") == []


def test_no_text_carries_banned_words_clause_numbers_or_unregistered_ids() -> None:
    raw = _raw(SLICE)
    code = _code(SLICE)
    guide_p9 = _raw(GUIDE).split(GUIDE_HEADING, 1)[1].split("\n## ", 1)[0]
    for label, text in ((SLICE.name, raw), ("guide Phase 9 section", guide_p9)):
        assert not PAST_BEHAVIOR.findall(text), (label, PAST_BEHAVIOR.findall(text))
        assert not APPROVAL.findall(text), (label, APPROVAL.findall(text))
        assert not DATED.findall(text), (label, DATED.findall(text))
        assert not CLAUSE_NUMBER.findall(text), (label, CLAUSE_NUMBER.findall(text))
        assert not re.search(r"\b[123][ab]\b", text), label
        assert not re.search(r"\bEE-P\d+\b", text), label
        assert not re.search(r"(?i)\b(?:the owner said|owner's words|in his words|he said)\b", text), label
        assert not re.search(r"(?i)\b(?:issue|pull request|PR)\s*#?\d+|#\d{2,}", text), label
    code_no_strings = re.sub(r'"(?:[^"\\]|\\.)*"', '""', code)
    assert not re.search(r"\b(?:realizedBy|validatedBy|constrainedBy|satisfy|verify)\b", code_no_strings)
    assert all(ord(ch) < 128 for ch in code_no_strings), "non-ASCII character in SysML code"


def test_unique_declared_names_except_canonical_phase_9_usage_and_receipt_attribute() -> None:
    decl = re.compile(
        r"(?m)^\s*(?:#\w+\s+)?(?:part|attribute|binding|dependency|alias|concern|view|viewpoint)"
        r"(?:\s+def)?\s+(?:<'[^']+'>\s+)?(\w+)\b"
    )
    body = braced_body(_code(), f"package {PACKAGE}")
    declared = set(decl.findall(body))
    assert PRODUCT_DEF in declared
    declared -= {
        "configuredProduct", "receiptSha256",
        "productLineEngineer", "systemArchitect", "verificationEngineer", "reviewer",
        "showAnnotationRows", "maxCompartmentEntries",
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


def test_the_guide_has_a_phase_9_section_and_names_phase_10_next() -> None:
    guide = _raw(GUIDE)
    frame_sec = _flat(guide.split("## Authoritative frame", 1)[1].split("\n## ", 1)[0])
    assert (
        f"[SysML variability and configuration]({GUIDE_LINK}): "
        "Phase 9 configured product (`EE-CONFIG-002`), reusing "
        "`DriverAssistanceVisionPilotSCOREReference`, central-layer bindings, "
        "Phase 8 traces, inherited product gaps and two review views."
    ) in frame_sec
    assert guide.count(GUIDE_HEADING + "\n") == 1
    assert guide.index("## Software realization (Phase 8)") < guide.index(GUIDE_HEADING) \
        < guide.index("## What the framing already records as open")
    raw_section = guide.split(GUIDE_HEADING, 1)[1].split("\n## ", 1)[0]
    assert f"]({GUIDE_LINK})" in raw_section
    assert all(len(line) <= 78 or "](" in line for line in raw_section.splitlines()), "the guide wraps at 78"
    section = _flat(raw_section)
    for token in (
        IDENTITY,
        PACKAGE,
        PRODUCT_DEF,
        PROJECTION,
        CONFIGURATION_NAME,
        "eeTimedSwCentralOS",
        "eeTimedSwCentralSCORE",
        "eeTimedSwActZoneRuntime",
        "eeTimedSwOtherZoneRuntime",
        "eeTimedSwActRuntime",
        "REQ-EE-012",
        "reqTakeCommandsOnlyFromSCOREPathOnEclipseSCORE",
        "eclipseSCORE",
        "DE4SDV_EENetworkTimingNeedsRequirements",
        "gapEETimedConfigurationNamedByRole",
        "gapEETimedSwRuntimeNotSelected",
        "gapEETimedSwImplementationOpen",
        "gapEETimingTestbedOrchestrationOpen",
        "gapEETimingHostJitterAndPreemptRt",
        "tests/test_ee_network_timing_variability_configuration.py",
    ):
        assert token in section, token
    flat = _flat(guide)
    assert flat.count(GUIDE_STATUS) == 1
    nxt = _flat(guide.split("## Next obligation and execution limits", 1)[1].split("\n## ", 1)[0])
    assert nxt.count(GUIDE_NEXT) == 1
    assert flat.count("The next model obligation is") == 1
    check = _flat(guide.split("## Check the framing change", 1)[1])
    assert "tests/test_ee_network_timing_variability_configuration.py" in check
