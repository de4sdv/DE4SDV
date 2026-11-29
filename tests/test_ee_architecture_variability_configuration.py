"""INC-EE-001 phase 9: the configured product of the vehicle network in the VisionPilot S-CORE configuration.

Lexical pins on the phase 9 package and on what it reuses, not semantic validation:

- reuse: because phase 3 records no feature-model delta, EE-CONFIG-001 types its platform stack by the
  existing generated projection DriverAssistanceVisionPilotSCOREReference of
  driverAssistanceVisionPilotSCOREReference; no feature, constraint, shared asset, configuration, receipt
  or projection changes, and no member-product type is specialized;
- composition and bindings: EE-CONFIG-001 composes eePlatformStack, eePhysicalTopology (phase 8 E/E) and
  eeSoftwareRealization (phase 8 software), binds eeSwCentralOS -> osPlatform and
  eeSwCentralSCORE -> middleware, and leaves MCU EEEmbeddedRuntimeLayer usages unbound;
- receipt and dependencies: EE-CONFIG-001 binds the exact committed sdv_product_line.receipt.json SHA-256
  (same receipt as DRIVING-CONFIG-002 and HMI-CONFIG-001), traces both phase 8 realizations, and inherits the
  four product-side phase 8 gaps while leaving System 2 bench gaps outside System 1;
- rule 5 links (dependency form): eeVehicleNetworkSystem carries no feature link (common-candidate content),
  and only REQ-EE-002 depends on eclipseSCORE in ee_architecture_needs_requirements.sysml;
- two tree views framing ProductLineConfigurationConcern and ProductModelAssemblyConcern, naming-registry
  acceptance of EE-CONFIG-001, unique declared names, lexical hygiene, charter placement and guide Phase 9.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from sysml_shapes import braced_body, strip_comments
from test_ee_architecture_framing import APPROVAL, PAST_BEHAVIOR
from test_ee_architecture_physical_ee_realization import CLAUSE_NUMBER, PRIVATE_SHA256

ROOT = Path(__file__).resolve().parents[1]
EE = ROOT / "textual-notation-of-model" / "packages" / "features" / "ee"
SLICE = EE / "ee_architecture_variability_configuration.sysml"
FRAMING = EE / "ee_architecture_framing.sysml"
NEEDS = EE / "ee_architecture_needs_requirements.sysml"
EE_REALIZATION = EE / "ee_architecture_physical_ee_realization.sysml"
SW_REALIZATION = EE / "ee_architecture_physical_software_realization.sysml"
GUIDE = ROOT / "docs" / "guides" / "ee-architecture-increment.md"
NAMING_DOC = ROOT / "docs" / "naming" / "naming-conventions.md"
PLATFORM_STACK = ROOT / "textual-notation-of-model" / "packages" / "architecture" / "sdv_platform_stack.sysml"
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

PACKAGE = "DE4SDV_EEArchitectureVariabilityConfiguration"
EE_PACKAGE = "DE4SDV_EEArchitecturePhysicalEERealization"
SW_PACKAGE = "DE4SDV_EEArchitecturePhysicalSoftwareRealization"
PRODUCT_DEF = "EEVehicleNetworkVisionPilotSCOREConfiguredProduct"
IDENTITY = "EE-CONFIG-001"
CONFIGURATION_NAME = "driverAssistanceVisionPilotSCOREReference"
PROJECTION = "DriverAssistanceVisionPilotSCOREReference"
DIGEST = "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7"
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
    ("eePlatformStack", PROJECTION),
    ("eePhysicalTopology", "EEVehicleNetworkPhysicalSystem"),
    ("eeSoftwareRealization", "EEVehicleNetworkSoftwareSystem"),
]

BINDINGS = {
    "eeCentralOSBoundToSelectedOperatingSystem": (
        "eeSoftwareRealization.eeCentralSoftware.eeSwCentralOS",
        "eePlatformStack.osPlatform",
    ),
    "eeCentralSCOREBoundToSelectedMiddleware": (
        "eeSoftwareRealization.eeCentralSoftware.eeSwCentralSCORE",
        "eePlatformStack.middleware",
    ),
}

DEPENDENCIES = {
    "eeConfiguredPhysicalTopologyTrace": (
        "configuredProduct::eePhysicalTopology",
        f"{EE_PACKAGE}::eeVehicleNetworkPhysicalSystem",
    ),
    "eeConfiguredSoftwareRealizationTrace": (
        "configuredProduct::eeSoftwareRealization",
        f"{SW_PACKAGE}::eeVehicleNetworkSoftwareSystem",
    ),
    "eeConfiguredProductCentralComputerHandoverGap": (
        "configuredProduct",
        f"{EE_PACKAGE}::gapEECentralComputerHandover",
    ),
    "eeConfiguredProductConfigNamedByRoleGap": (
        "configuredProduct",
        f"{EE_PACKAGE}::gapEEConfigurationNamedByRole",
    ),
    "eeConfiguredProductSwRuntimeGap": (
        "configuredProduct",
        f"{SW_PACKAGE}::gapEESwRuntimeNotSelected",
    ),
    "eeConfiguredProductSwImplementationGap": (
        "configuredProduct",
        f"{SW_PACKAGE}::gapEESwImplementationOpen",
    ),
}

BENCH_GAPS = ("gapEEBenchPlatform", "gapEERecordedCommandStream")

#: Rule 5 links in dependency form: vehicle network stays unlinked (common-candidate content), REQ-EE-002 -> eclipseSCORE.
SUBJECT_LINKS: dict[str, tuple[str, str]] = {}
REQUIREMENT_LINKS: dict[str, tuple[str, str]] = {
    "reqCommandsOnlyFromSCOREPathOnEclipseSCORE": ("reqCommandsOnlyFromSCOREPath", "eclipseSCORE"),
}
LINKS = REQUIREMENT_LINKS

ALIASES = [
    ("eeSelectedVehicleApplication", f"{PROJECTION}::vehicleApplication"),
    ("eeSelectedMiddleware", f"{PROJECTION}::middleware"),
    ("eeSelectedOperatingSystem", f"{PROJECTION}::osPlatform"),
    ("eeSelectedHypervisor", f"{PROJECTION}::hypervisor"),
    ("eeSelectedGuestOperatingSystem", f"{PROJECTION}::guestOSPlatform"),
    ("eeSelectedGuestMiddleware", f"{PROJECTION}::guestMiddleware"),
    ("eeSelectedApplicationMiddlewareAdapter", f"{PROJECTION}::applicationMiddlewareAdapter"),
]

VIEWS = [
    ("eeProductLineConfigurationView", "eeProductLineConfigurationViewpoint",
     "ProductLineConfigurationViewpoint", "eeProductLineConfigurationConcern"),
    ("eeProductModelAssemblyView", "eeProductModelAssemblyViewpoint",
     "ProductModelAssemblyViewpoint", "eeProductModelAssemblyConcern"),
]

GUIDE_HEADING = "## Variability and configuration (Phase 9)"
GUIDE_LINK = "../../textual-notation-of-model/packages/features/ee/ee_architecture_variability_configuration.sysml"
GUIDE_STATUS = (
    "**Status: Phase 0 framing, Phase 1 concerns, Phase 2 operational context, Phase 3 capability "
    "classification, Phase 4 stakeholder needs, Phase 5 requirements, Phase 6 functional architecture, "
    "Phase 7 logical architecture, Phase 8 physical E/E and software realization, Phase 9 variability "
    "and configuration and the first slice of Phase 10 verification and evidence, proposal.**"
)
GUIDE_NEXT = (
    "The next model obligation is **Phase 10**: verification and evidence, its second slice, which "
    "follows the readiness probe and adds the bench, the runs, the retained records and the statuses "
    "(`verificationCaseHasEvidenceRecordOrStatus` stays advisory until runs exist, so the first open "
    "blocking gate of the Method Check is Phase 11's `incrementHasBaselineDecision`)."
)


def _raw(path: Path = SLICE) -> str:
    return path.read_text(encoding="utf-8")


def _code(path: Path = SLICE) -> str:
    return strip_comments(_raw(path))


def _flat(text: str) -> str:
    return " ".join(text.split())


def _docs(path: Path = SLICE) -> str:
    return _flat(re.sub(r"(?m)^\s*\*\s?", " ", _raw(path)))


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
    charter = braced_body(_code(FRAMING), "part eeArchitectureCharter : IncrementCharter")
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter, re.S)
    assert artifacts
    names = re.findall(r'"([^"]+)"', artifacts.group(1))
    assert names.index(PACKAGE) == names.index(SW_PACKAGE) + 1
    assert names[names.index(PACKAGE) + 1:] == ["DE4SDV_EEArchitectureVerificationEvidence"]
    assert names.count(PACKAGE) == 1
    assert re.search(rf"\bpackage\s+{PACKAGE}\s*\{{", _code())


def test_the_configured_product_composes_projection_and_both_phase_8_realizations_with_two_bindings() -> None:
    body = braced_body(_code(), f"part def {PRODUCT_DEF} :> ProductLineConfiguredProduct")
    parts = re.findall(r"(?m)^\s*part\s+(\w+)\s*:\s*(\w+)\s*;", body)
    assert parts == PARTS
    bindings = {
        m.group(1): (m.group(2), m.group(3))
        for m in re.finditer(r"(?s)\bbinding\s+(\w+)\s+bind\s+(\S+)\s*=\s*(\S+)\s*;", body)
    }
    assert bindings == BINDINGS
    # Central stack references the two bound platform layers; MCU runtimes stay owned and unbound.
    sw_code = _code(SW_REALIZATION)
    central = braced_body(sw_code, "part def EECentralSoftwareStack")
    assert "ref part eeSwCentralOS : OSPlatformLayer;" in central
    assert "ref part eeSwCentralSCORE : EclipseSCORE;" in central
    zone = braced_body(sw_code, "part def EEZoneSoftwareStack")
    act = braced_body(sw_code, "part def EEActuationSoftwareStack")
    assert "part eeSwZoneRuntime : EEEmbeddedRuntimeLayer;" in zone
    assert "part eeSwActRuntime : EEEmbeddedRuntimeLayer;" in act


def test_the_configured_product_is_no_member_product_and_restates_no_platform_layer_type() -> None:
    code = _code()
    assert re.findall(r":>(?!>)\s*([\w:]+)", code) == ["ProductLineConfiguredProduct"]
    assert not re.search(r"\bspecializes\b", code)
    assert "ProductLineMemberProduct" not in code and "DE4SDV_AEBSProductLineScope" not in code
    assert re.findall(r"\bpart <'([A-Z-]+-\d+)'> (\w+) : (\w+)\s*\{", code) == [
        (IDENTITY, "configuredProduct", PRODUCT_DEF)
    ]
    for definition in [*(d for _v, _var, d in LAYERS.values()), "SDVPlatformStack",
                       "OSPlatformLayer", "HypervisorLayer", "EEEmbeddedRuntimeLayer"]:
        assert not re.search(rf"\b(?:ref\s+)?part\s+\w+\s*:\s*{definition}\b", code), definition


def test_the_configured_product_traces_both_realizations_and_inherits_four_product_gaps_only() -> None:
    code = _flat(_code())
    found = {
        name: (client, supplier)
        for name, client, supplier in re.findall(r"\bdependency\s+(\w+)\s+from\s+([\w:]+)\s+to\s+([\w:]+)\s*;", code)
    }
    assert found == DEPENDENCIES
    assert len(re.findall(r"\bdependency\b", code)) == len(DEPENDENCIES)
    for gap in BENCH_GAPS:
        assert gap not in code, f"System 2 bench gap {gap} must not be inherited by System 1"


def test_ee_config_001_binds_the_exact_committed_receipt_shared_with_driving_and_hmi() -> None:
    digest = hashlib.sha256(RECEIPT.read_bytes()).hexdigest()
    pattern = r'attribute receiptSha256 : ScalarValues::String = "([0-9a-f]{64})";'
    assert re.findall(pattern, _raw(SLICE)) == [digest] == [DIGEST]
    assert re.findall(pattern, _raw(DRIVING_SLICE)) == [digest]
    assert re.findall(pattern, _raw(HMI_SLICE)) == [digest]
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


def test_rule_5_links_keep_vehicle_network_unlinked_and_link_only_req_ee_002_to_eclipse_score() -> None:
    assert _feature_links(FRAMING) == SUBJECT_LINKS == {}
    assert _feature_links(NEEDS) == REQUIREMENT_LINKS
    # No feature-model document or projection mentions INC-EE-001 or EE-CONFIG-001.
    documents = [
        *sorted((PLE / "feature-models").rglob("*.sysml")),
        *sorted((PLE / "feature-configurations").rglob("*.sysml")),
        *sorted((PLE / "product-models").glob("*.sysml")),
        PLATFORM_STACK,
    ]
    for path in documents:
        text = _raw(path)
        for token in ("DE4SDV_EEArchitecture", "eeVehicleNetworkSystem", IDENTITY, "REQ-EE-"):
            assert token not in text, (path.name, token)
    for path in sorted(EE.glob("ee_architecture_*.sysml")):
        if path != NEEDS:
            assert "DE4SDV_SDVProductLineFeatureModel" not in _code(path), path.name


def test_two_tree_views_frame_configuration_and_assembly_concerns() -> None:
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
    cfg_body = braced_body(code, "view eeProductLineConfigurationView")
    assert re.findall(r"\bexpose\s+([^;]+);", cfg_body) == [PROJECTION, *(name for name, _ in ALIASES)]
    asm_body = braced_body(code, "view eeProductModelAssemblyView")
    assert re.findall(r"\bexpose\s+([^;]+);", asm_body) == [
        PRODUCT_DEF,
        f"{PRODUCT_DEF}::eePlatformStack",
        f"{PRODUCT_DEF}::eePhysicalTopology",
        f"{PRODUCT_DEF}::eeSoftwareRealization",
        f"{PRODUCT_DEF}::eeCentralOSBoundToSelectedOperatingSystem",
        f"{PRODUCT_DEF}::eeCentralSCOREBoundToSelectedMiddleware",
        "configuredProduct",
    ]
    assert "filter not (@ SysML::AllocationUsage);" in asm_body


def test_naming_conventions_and_check_naming_accept_ee_config_001() -> None:
    assert f"`{IDENTITY}`" in _raw(NAMING_DOC)
    import scripts.check_naming as cn
    assert cn._CONFIG_IDENTITY.search(IDENTITY)


def test_no_text_carries_banned_words_clause_numbers_approval_claims_or_private_tokens() -> None:
    guide_p9 = _raw(GUIDE).split(GUIDE_HEADING, 1)[1].split("\n## ", 1)[0]
    for label, text in ((SLICE.name, _raw(SLICE)), ("guide Phase 9 section", guide_p9)):
        assert not PAST_BEHAVIOR.findall(text), (label, PAST_BEHAVIOR.findall(text))
        assert not CLAUSE_NUMBER.findall(text), (label, CLAUSE_NUMBER.findall(text))
        assert not re.search(r"\b[123][ab]\b", text), label
        for sentence in re.split(r"(?<=[.;:])\s+", _flat(re.sub(r"(?m)^\s*\*\s?", " ", text))):
            if any(w in sentence.lower() for w in ("no ", "never", "neither", "not admit")):
                continue
            assert not APPROVAL.search(sentence), (label, sentence)
        words = re.findall(r"[A-Za-z0-9_]+", text.lower())
        for n in range(1, 6):
            for i in range(len(words) - n + 1):
                ng = " ".join(words[i:i + n])
                assert hashlib.sha256(ng.encode()).hexdigest() not in PRIVATE_SHA256, (label, ng)


def test_unique_declared_names_except_canonical_phase_9_usage_and_receipt_attribute() -> None:
    decl = re.compile(
        r"(?m)^\s*(?:part|attribute|binding|dependency|alias|concern|view|viewpoint)"
        r"(?:\s+def)?\s+(?:<'[^']+'>\s+)?(\w+)\b"
    )
    body = braced_body(_code(), f"package {PACKAGE}")
    declared = set(decl.findall(body)) - {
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
        "eeSwCentralOS",
        "eeSwCentralSCORE",
        "eeSwZoneRuntime",
        "eeSwActRuntime",
        "REQ-EE-002",
        "reqCommandsOnlyFromSCOREPathOnEclipseSCORE",
        "eclipseSCORE",
        "gapEECentralComputerHandover",
        "gapEEConfigurationNamedByRole",
        "gapEESwRuntimeNotSelected",
        "gapEESwImplementationOpen",
        "gapEEBenchPlatform",
        "gapEERecordedCommandStream",
        "tests/test_ee_architecture_variability_configuration.py",
    ):
        assert token in section, token
    flat = _flat(guide)
    assert flat.count(GUIDE_STATUS) == 1
    nxt = _flat(guide.split("## Next obligation and execution limits", 1)[1].split("\n## ", 1)[0])
    assert nxt.count(GUIDE_NEXT) == 1
    assert flat.count("The next model obligation is") == 1
    check = _flat(guide.split("## Check the framing change", 1)[1])
    assert "tests/test_ee_architecture_variability_configuration.py" in check
