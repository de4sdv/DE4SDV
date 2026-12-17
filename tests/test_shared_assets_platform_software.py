"""Guardrails for the consolidated living platform-software domain and System 2 verification (ADR 0029, ADR 0030)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from de4sdv.semantic import method_evaluator as me
from de4sdv.semantic import relation_checks as rc
from de4sdv.semantic.increment_scope import ModelView
from de4sdv.semantic.living_evaluation import check_system2_isolation, evaluate_domain
from de4sdv.semantic.living_scope import (
    EXECUTION_ENVIRONMENTS_SOURCE,
    SHARED_ASSETS_PREFIX,
    SYSTEM1_LAYER,
    SYSTEM2_LAYER,
    discover_domains,
)
from de4sdv.semantic.relation_checks import SAF_CATALOGUE, SAF_DOMAINS
from increment_model_fixtures import cut_method_builder
from sysml_shapes import braced_body, strip_comments
from test_revision_index import _traversal

ROOT = Path(__file__).resolve().parents[1]
PLATFORM_DIR = ROOT / "textual-notation-of-model/packages/shared-assets/platform-software"
VERIFICATION_FILE = ROOT / "textual-notation-of-model/packages/shared-assets/verification/platform_software_verification.sysml"
LEGACY_MIDDLEWARE_DIR = ROOT / "textual-notation-of-model/packages/features/middleware"
PRODUCT_MODELS = ROOT / "model-based-product-line-engineering/product-models"
REVISION = me.RevisionIdentity("b" * 40, "project-platform-software", "commit-platform-software", "full-model")

#: Marker strings that no driving or unrelated bench file may borrow from the IVI frame relay.
RELAY_SERVICE = "de4sdv_ivi_frame_relay"
RELAY_MARKERS = (RELAY_SERVICE, "kPhaseStartMarginNs")

EXPECTED_PLATFORM_FILES = (
    "platform_software_system.sysml",
    "platform_software_operational_context.sysml",
    "platform_software_needs_requirements.sysml",
    "platform_software_functional_architecture.sysml",
    "platform_software_logical_architecture.sysml",
    "platform_physical_software_realization.sysml",
    "platform_aaos_sdv_software_realization.sysml",
    "platform_score_software_realization.sysml",
)

EXPECTED_NEED_IDS = tuple(f"NEED-MW-{idx:03d}" for idx in range(1, 10))
EXPECTED_REQ_IDS = (
    *(f"REQ-MW-{idx:03d}" for idx in range(1, 9)),
    *(f"REQ-MW-{idx:03d}" for idx in range(10, 21)),
)
EXPECTED_VC_IDS = (
    *(f"VC-MW-{idx:03d}" for idx in range(1, 9)),
    *(f"VC-MW-{idx:03d}" for idx in range(11, 22)),
)


def test_legacy_middleware_feature_folder_is_retired() -> None:
    """packages/features/middleware/ is consolidated into shared-assets/platform-software/ and verification/."""
    assert not LEGACY_MIDDLEWARE_DIR.exists(), "legacy packages/features/middleware/ must stay retired"
    for filename in EXPECTED_PLATFORM_FILES:
        assert (PLATFORM_DIR / filename).is_file(), f"missing {filename}"
    assert VERIFICATION_FILE.is_file(), "missing platform_software_verification.sysml"
    assert (PRODUCT_MODELS / "middleware_autoware_aaos_sdv_configured_member.sysml").is_file()
    assert (PRODUCT_MODELS / "middleware_autoware_score_configured_product.sysml").is_file()


def test_platform_software_system1_isolation_and_no_invalidated_gaps() -> None:
    """System 1 platform-software keeps zero feature-model, System 2, ComputeNode, or invalidated-gap leaks."""
    for filename in EXPECTED_PLATFORM_FILES:
        raw = (PLATFORM_DIR / filename).read_text(encoding="utf-8")
        code = strip_comments(raw)
        assert "DE4SDV_SDVProductLineFeatureModel" not in code, filename
        assert "DE4SDV_PlatformSoftwareVerification" not in raw, filename
        assert "EngineeringExecutionEnvironment" not in code, filename
        assert "AOSPAAOSBuildRuntimeEnvironment" not in code, filename
        assert "LifecycleDisposition::invalidated" not in code, filename
        assert "150%" not in raw, filename
        assert not re.search(r"\b(?:ComputeNode|VehicleTargetExecutionEnvironment)\b", code), filename


def test_living_needs_requirements_and_verification_cases_align_one_to_one() -> None:
    """All 9 needs, 19 requirements, and 19 verification cases stay intact with exact IDs and container wiring."""
    nr_code = strip_comments((PLATFORM_DIR / "platform_software_needs_requirements.sysml").read_text(encoding="utf-8"))
    found_needs = tuple(re.findall(r"requirement\s+<'((?:NEED)-MW-\d+)'>", nr_code))
    found_reqs = tuple(re.findall(r"requirement\s+<'((?:REQ)-MW-\d+)'>", nr_code))
    assert found_needs == EXPECTED_NEED_IDS
    assert sorted(found_reqs) == sorted(EXPECTED_REQ_IDS)
    assert len(re.findall(r":\s*DerivesFromNeed\b", nr_code)) == len(EXPECTED_REQ_IDS)
    assert len(re.findall(r":\s*ValidationPlanningAssociation\b", nr_code)) == len(EXPECTED_NEED_IDS)

    container = braced_body(nr_code, "requirement def PlatformSoftwareRequirements")
    assert "subject platformSoftware : VehicleBaseServicesSystem;" in container
    req_names = re.findall(r"requirement\s+<'REQ-MW-\d+'>\s+(\w+)\s*:", nr_code)
    assert len(req_names) == 19
    for req_name in req_names:
        assert re.search(rf"\brequire\s+{req_name}(?:\[0\.\.1\])?\s*;", container), req_name

    ver_code = strip_comments(VERIFICATION_FILE.read_text(encoding="utf-8"))
    found_vcs = tuple(re.findall(r"verification\s+<'((?:VC)-MW-\d+)'>", ver_code))
    assert found_vcs == EXPECTED_VC_IDS
    for req_name in req_names:
        assert re.search(rf"\bverify\s+{req_name}\b", ver_code), f"missing verify for {req_name}"


def test_functional_and_logical_layers_stay_vss_and_implementation_free() -> None:
    """Phases 6 and 7 keep zero VSS typing and zero concrete OS, hypervisor, or middleware stack types."""
    func_code = strip_comments((PLATFORM_DIR / "platform_software_functional_architecture.sysml").read_text(encoding="utf-8"))
    log_code = strip_comments((PLATFORM_DIR / "platform_software_logical_architecture.sysml").read_text(encoding="utf-8"))
    for label, code in (("functional", func_code), ("logical", log_code)):
        assert "COVESA_VSS" not in code, label
        assert not re.search(r"\b(?:EclipseSCORE|AndroidSDVMiddleware|LinuxPlatform|KVMHypervisor|AndroidHLOS)\b", code), label

    logical_def = braced_body(
        log_code,
        "#LogicalArchitecture part def VehicleBaseServicesLogicalSystem :> VehicleBaseServicesSystem",
    )
    for part_name in (
        "signalTranslator",
        "diagnosticProxy",
        "lifecycleBridge",
        "healthProxy",
        "updateCoordinator",
        "serviceBindingManager",
        "hmiFrameRelay",
    ):
        assert f"part {part_name} :" in logical_def, part_name


def test_synthetic_platform_software_domain_evaluates_ready_and_isolated() -> None:
    """Synthetic living-domain check exercises platform-software logical/physical anchors, verification, and System 2 isolation."""
    b = cut_method_builder("platform-software")
    saf_pkg = b.package("SAF_Viewpoints", source=SAF_CATALOGUE)
    saf_roots: dict[tuple[str, str], dict[str, Any]] = {}
    for domain in SAF_DOMAINS:
        for keyword, kind in (("concern", "ConcernDefinition"), ("viewpoint", "ViewpointDefinition")):
            saf_roots[(domain, keyword)] = b.definition(kind, f"{domain}Domain{keyword.capitalize()}", saf_pkg)
    conc_concern_def = b.definition(
        "ConcernDefinition", "ConceptualStructureConcern", saf_pkg, [saf_roots[("Conceptual", "concern")]]
    )
    conc_vp_def = b.definition(
        "ViewpointDefinition", "SystemStructureDefinitionViewpoint", saf_pkg, [saf_roots[("Conceptual", "viewpoint")]]
    )

    stk_pkg = b.package(
        "DE4SDV_Stakeholders",
        source="textual-notation-of-model/packages/methods/de4sdv/de4sdv_stakeholders.sysml",
    )
    se_def = b.definition("PartDefinition", "SystemsEngineer", stk_pkg, [b.kernel_definition("Stakeholder")])

    exec_pkg = b.package("DE4SDV_ExecutionEnvironments", source=EXECUTION_ENVIRONMENTS_SOURCE)
    b.definition("PartDefinition", "EngineeringExecutionEnvironment", exec_pkg)
    compute = b.definition("PartDefinition", "ComputeNode", exec_pkg)
    runtime = b.definition("PartDefinition", "ExecutionRuntime", exec_pkg)
    os_def = b.definition("PartDefinition", "OperatingSystem", exec_pkg)
    env_def = b.definition("PartDefinition", "ExecutionEnvironment", exec_pkg)

    sys_src = SHARED_ASSETS_PREFIX + "platform-software/platform_software_system.sysml"
    log_src = SHARED_ASSETS_PREFIX + "platform-software/platform_software_logical_architecture.sysml"
    phy_src = SHARED_ASSETS_PREFIX + "platform-software/platform_score_software_realization.sysml"
    ver_src = SHARED_ASSETS_PREFIX + "verification/platform_software_verification.sysml"

    sys_pkg = b.package("DE4SDV_VehicleBaseServicesSystem", source=sys_src)
    soi_def = b.definition("PartDefinition", "VehicleBaseServicesSystem", sys_pkg)
    b.usage("PartUsage", "vehicleBaseServicesSystem", sys_pkg, [soi_def])

    log_pkg = b.package("DE4SDV_PlatformSoftwareLogicalArchitecture", source=log_src)
    log_def = b.definition("PartDefinition", "VehicleBaseServicesLogicalSystem", log_pkg, [soi_def])
    b.annotate(log_def, b.kernel_definition("LogicalArchitecture"))
    sig_def = b.definition("PartDefinition", "SignalTranslator", log_pkg)
    sig_part = b.usage("PartUsage", "signalTranslator", log_def, [sig_def], membership="FeatureMembership", isComposite=True)
    log_usage = b.usage("PartUsage", "vehicleBaseServicesLogicalSystem", log_pkg, [log_def])
    concern = b.usage("ConcernUsage", "platformSoftwareLogicalStructureConcern", log_pkg, [conc_concern_def])
    b.subject(concern, log_def)
    b.stakeholder(concern, "systemsEngineer", se_def)
    view_u = b.usage("ViewUsage", "platformSoftwareLogicalStructureView", log_pkg)
    vp_u = b.usage("ViewpointUsage", "selectedLogicalStructureViewpoint", view_u, [conc_vp_def], membership="FeatureMembership")
    b.frame(vp_u, concern)
    b.relationship("MembershipExpose", view_u, importedMembership=dict(log_usage["owningRelationship"]))

    phy_pkg = b.package("DE4SDV_PlatformSCOREPhysicalSoftwareRealization", source=phy_src)
    phy_def = b.definition("PartDefinition", "SCOREIntegrationSoftwareRealization", phy_pkg, [soi_def])
    b.annotate(phy_def, b.kernel_definition("PhysicalSoftwareRealization"))
    adapter_def = b.definition("PartDefinition", "AutowareToSCOREAdapter", phy_pkg)
    adapter_part = b.usage("PartUsage", "adapter", phy_def, [adapter_def], membership="FeatureMembership", isComposite=True)
    b.allocation("signalTranslatorToAdapter", phy_pkg, sig_part, adapter_part)

    ver_pkg = b.package("DE4SDV_PlatformSoftwareVerification", source=ver_src)
    b.definition("PartDefinition", "SCOREMiddlewareVerificationBench", ver_pkg)

    view = ModelView(
        b.elements,
        _traversal(b),
        sources=b.sources,
        library_bindings={
            rc.COMPUTE_NODE: compute["@id"],
            rc.EXECUTION_RUNTIME: runtime["@id"],
            rc.OPERATING_SYSTEM: os_def["@id"],
            rc.EXECUTION_ENVIRONMENT: env_def["@id"],
        },
    )

    domains = {d.domain_id: d for d in discover_domains(view)}
    assert domains["platform-software"].system_layer == SYSTEM1_LAYER
    assert domains["verification"].system_layer == SYSTEM2_LAYER

    iso = check_system2_isolation(view)
    assert iso.status == "satisfied", iso

    status = evaluate_domain(view, "platform-software", revision=REVISION).status()
    assert status["readiness"] == "READY", status
    assert status["conformance_verdict"] == "PASS", status
    assert status["counts"]["blocking"] == 0, status
    assert status["counts"]["method_side_blockers"] == 0, status


def test_platform_software_pins_clock_bound_gateway_commit_and_honest_score_statuses() -> None:
    system_text = (PLATFORM_DIR / "platform_software_system.sysml").read_text(encoding="utf-8")
    reqs_text = (PLATFORM_DIR / "platform_software_needs_requirements.sysml").read_text(encoding="utf-8")
    score_text = (PLATFORM_DIR / "platform_score_software_realization.sysml").read_text(encoding="utf-8")
    ver_text = (ROOT / "textual-notation-of-model/packages/shared-assets/verification/platform_software_verification.sysml").read_text(encoding="utf-8")

    # Quantitative ASM-MW-030 20 ms clock bound and ASM-MW-021 gateway commit pin stay intact.
    assert "less than 20 ms" in system_text
    assert "neither clock is stepped" in system_text
    assert "d9eac670b7534352749da3d30f52aebf5129f168" in system_text
    assert "communication 0.5.0" in system_text
    assert "baselibs 0.2.16" in system_text
    assert "lifecycle v0.6.1" in system_text
    assert "vsomeip 3.6.1" in system_text

    # REQ-MW-016 and REQ-MW-019 preserve inconclusive rules; dangling retired framing token scrubbed.
    assert "outcome is inconclusive" in reqs_text
    assert "20 ms" in reqs_text
    assert "hmiPathInScope" not in reqs_text

    # S-CORE speed and health signal mappings make no fresh runtime evidence claim.
    assert score_text.count('evidenceOrGap = "no runtime evidence of record yet;') == 2

    # Only VC-MW-015 and VC-MW-016 carry bounded BL-MW-011-P12 HMI retention; all other S-CORE cases stay Not started.
    for vc in ("VC-MW-011", "VC-MW-012", "VC-MW-013", "VC-MW-014", "VC-MW-017", "VC-MW-018", "VC-MW-019", "VC-MW-020", "VC-MW-021"):
        idx = ver_text.index(f"<'{vc}'>")
        snippet = ver_text[idx : idx + 280]
        assert "Not started" in snippet, f"{vc} must remain Not started: {snippet}"
    for vc in ("VC-MW-015", "VC-MW-016"):
        idx = ver_text.index(f"<'{vc}'>")
        snippet = ver_text[idx : idx + 280]
        assert "BL-MW-011-P12" in snippet and "GAP-MW-038" in snippet, snippet

    # Campaign deployment keeps all five connections and five typed flows.
    for name in (
        "guestToHostForwarder",
        "hostForwarderToPrivateTcp",
        "privateTcpToRos2Ingress",
        "ros2IngressToObserver",
        "ros2IngressToAutowareConsumer",
        "guestToHostForwarderPayload",
        "hostForwarderToPrivateTcpPayload",
        "privateTcpToRos2IngressPayload",
        "ros2IngressToObserverPayload",
        "ros2IngressToAutowareConsumerPayload",
    ):
        assert name in ver_text, f"missing {name} in platform_software_verification.sysml"


def test_sdv_core_boundary_usages_stay_references_across_model_roots() -> None:
    """Repository-wide single-owner guest-layer guard: SDVCoreBoundary part usages stay ref."""
    import re

    roots = (
        ROOT / "textual-notation-of-model",
        ROOT / "model-based-product-line-engineering/product-models",
        ROOT / "model-based-product-line-engineering/scoping",
        ROOT / "model-based-product-line-engineering/feature-models",
        ROOT / "model-based-product-line-engineering/feature-configurations",
    )
    block_comment = re.compile(r"/\*.*?\*/", re.S)
    line_comment = re.compile(r"//[^\n]*")
    pattern = re.compile(r"^\s*(?!ref\b)(?:#[A-Za-z0-9_]+\s+)*part\s+\w+\s*:\s*(?:[\w:]+::)?SDVCoreBoundary\b", re.M)
    offenders: list[str] = []
    for base in roots:
        for path in sorted(base.rglob("*.sysml")):
            if "fixtures" in path.parts:
                continue
            raw = path.read_text(encoding="utf-8")
            text = line_comment.sub("", block_comment.sub("", raw))
            for m in pattern.finditer(text):
                offenders.append(f"{path.relative_to(ROOT)}: {m.group(0).strip()}")
    assert offenders == [], f"Non-ref SDVCoreBoundary usages found: {offenders}"
