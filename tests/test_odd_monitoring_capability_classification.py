"""Content pins for the ODD monitoring capability classification (INC-ODD-001 Phase 3).

INC-ODD-001 Phase 3 records an empty feature-model delta (increment-workflow
rule 10): the restrictive highway corridor ODD specification and onboard
runtime ODD monitor for one configuration add no characteristic that
distinguishes member products. These tests hold the empty package shape, global
declaration uniqueness, every unrecorded element's model-fact reason, the named
scope comment against gapODDProductLineAdmissionOpen, live governed-scope
structure, charter registration and prefix order, non-claims, abstraction and
prose-clarity hygiene, and exact guide parity. They read SysML text; semantic
validation belongs to licensed Syside.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from sysml_shapes import braced_body, strip_comments

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import check_naming, check_prose_clarity  # noqa: E402
from test_odd_monitoring_framing import APPROVAL, DATED, PAST_BEHAVIOR  # noqa: E402
from test_odd_monitoring_operational_context import IDENTITY  # noqa: E402

MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")
ODD_DIR = ROOT / "textual-notation-of-model/packages/features/odd"
FRAMING = ODD_DIR / "odd_monitoring_framing.sysml"
ADAS = ROOT / "textual-notation-of-model/packages/shared-assets/adas-ad"
CONTEXT = ADAS / "odd_monitoring_operational_context.sysml"
MODEL = ADAS / "odd_monitoring_capability_classification.sysml"
FEATURE_MODEL_FILES = (
    ROOT / "model-based-product-line-engineering/feature-models/sdv_product_line.sysml",
    ROOT / "model-based-product-line-engineering/feature-models/platform_stack.sysml",
    ROOT / "model-based-product-line-engineering/feature-models/vehicle_sensing.sysml",
    ROOT / "model-based-product-line-engineering/feature-models/vehicle_capabilities.sysml",
)
SCOPE_MODEL = ROOT / "model-based-product-line-engineering/scoping/de4sdv_aebs_product_line_scope.sysml"
GUIDE = ROOT / "docs/guides/odd-monitoring-increment.md"

PACKAGE = "DE4SDV_ODDMonitoringCapabilityClassification"
FRAMING_PACKAGE = "DE4SDV_ODDMonitoringFraming"
CONTEXT_PACKAGE = "DE4SDV_ODDMonitoringOperationalContext"
COMMENT_NAME = "oddMonitoringScopeDecisions"
SCOPE_GAP = "gapODDProductLineAdmissionOpen"
GUIDE_MODEL_LINK = "../../textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_capability_classification.sysml"
PROVENANCE = (
    "Refactor equivalence: baseline/pre-mbple-consolidation-2026-12, packages/features/odd/. "
    "Baseline record: configuration-management/baselines/bl-odd-001-p11.md. "
    "The package body is unchanged. No new run or verdict."
)

CHARACTERISTIC_KINDS = (
    "ProductLineCharacteristic",
    "ProductLineFeatureCandidate",
    "DeferredProductLineScope",
    "CommonProductLineCapability",
)
BODY = f"comment {COMMENT_NAME} about {FRAMING_PACKAGE}::{SCOPE_GAP}"
ADR = re.compile(r"\bADR \d{4}(?: decisions? \d)?\b")
STALE_SCOPE_WORDING = re.compile(r"(?i)scope pull request|takes? effect")

#: Concrete Phase 5/8 protocols, tools, formats and numeric criteria kept out of Phase 3.
PHASE3_FORBIDDEN_DETAILS = re.compile(
    r"(?i)\b(?:COVESA_VSS|mw::com|SOME/IP|ROS 2|DDS|YAML|JSON|OpenODD|Pkl|Python|Linux|"
    r"CARLA|Town06_Opt|OpenDRIVE|ISO 26262|ISO 21448|ISO/PAS 8800|UNECE|R152|"
    r"Autoware|hz|mph|km/h|m/s)\b|\d"
)

ADMISSION_OVERCLAIMS = (
    "becomes common",
    "is common content of every member for ODD",
    "members differ by their ODD",
    "ODD as a feature candidate",
    "distinguishes members by",
    "alternative of Integration Mode",
    "three accepted members",
    "needs no new",
)

HEADER_REASONS = (
    "INC-ODD-001, phase 3, adds no characteristic that distinguishes member products.",
    "It records no feature candidate and no deferred scope.",
    "Core elements are common by default and get no record.",
    "The highway corridor ODD specification ({odd_def}, {odd_spec_in}) and runtime COD anchor ({cod_part}) get none.",
    "The increment evaluates one restrictive ODD specification for one configuration.",
    "Its framing puts multi-member ODD variability and governed product-line scope admission out of scope ({var_out}).",
    "No member product differs by its ODD specification or bounds.",
    "The runtime ODD monitor ({monitor_def}, {monitor_in}) gets none.",
    "Engagement gating, fail-closed compliance tracking, bounded exit triggering and recovery hysteresis are "
    "internal behavior of one candidate monitor, not selectable member features.",
    "Concrete numeric bounds and fallback selection stay open for phases 5 to 8 ({bounds_gap}, {fallback_gap}).",
    "ODD status presentation ({hmi_role}, {notify_in}) gets none.",
    "Under ADR 0026, the HMI display is common content of every governed member (driverHMIDisplay, feature "
    "{hmi_feature}), and this increment changes no feature.",
    "How ODD notifications stay distinct from the independent AEBS collision warning stays open ({hmi_gap}).",
    "The operational context roles ({corridor_def}, {env_source}, {vehicle}, {driver}) and untyped phase 2 boundary "
    "items get none.",
    "They are operational context roles and exchanges around one monitor ({obs_gap}), not selectable member features.",
    "This increment varies nothing of {vehicle} or {driver}.",
    "The reused driver-assistance candidate ({da_def}), Eclipse S-CORE path ({score_path}) and AAOS SDV guest "
    "({guest_def}) get none.",
    "Their driving stack is classified in INC-DRIVING-002.",
    "{vp_feature}, {score_feature} and {guest_feature} are features of the feature model, and this increment changes "
    "no feature.",
    "The protected AEBS path ({aebs_def}) gets none.",
    "Vehicle-Target AEBS, the independence of the protected emergency command path and the HMI display stay common "
    "to the three governed planned reference members under ADR 0014, ADR 0023 and ADR 0026.",
    "This increment leaves the protected AEBS path unaltered ({aebs_out}).",
    "Highway operational states ({states_def}), scenarios ({sc_first} to {sc_last}) and startup perception-loss "
    "handling ({carryover_gap}) get none.",
    "Phase 5 states them as requirements and phase 10 judges them.",
    "Deterministic projection ({proj_in}, {proj_gap}), measured verdicts ({verdict_in}) and the verification "
    "environment ({bench}) get none.",
    "They are phase 10 evidence and System 2 enablers, which the governed scope keeps out of System 1 product "
    "variability.",
    "The items that phase 0 puts out of scope get none: they are out-of-scope items of the framing.",
)

SCOPE_COMMENT = (
    "Phase 3 classifies highway ODD specification and runtime ODD monitoring against the governed product-line scope "
    "(ADR 0014, ADR 0023 and ADR 0026). It names the scope decisions that stay open beyond this increment. This "
    "increment admits nothing; any scope change follows the change control of ADR 0014. "
    "- Runtime ODD monitoring admission: no member differs by highway ODD specification or runtime ODD monitoring "
    "in this increment, so neither is a feature candidate. Whether a future scope decision takes runtime ODD "
    "monitoring as common content of every member or as an optional feature after INC-ODD-001 is open. "
    "- Governed common content: Vehicle-Target AEBS, protected emergency command path independence and the HMI "
    "display stay common to the three governed planned reference members (ADR 0014, ADR 0023 and ADR 0026). How "
    "driver ODD notifications coexist with the AEBS collision warning ({hmi_gap}) and which bounded fallback governs "
    "exit ({fallback_gap}) stay open without altering the protected emergency path. "
    "- Later ODD and sensing variability: multi-member ODD comparison (such as camera-only versus LiDAR-plus-camera "
    "envelopes) or selectable ODD profiles would be product variability outside the governed scope. Vehicle Platform "
    "Integration Mode is the only product variability that the governed scope admits (standalone, aaosIntegrated, "
    "scoreIntegrated). Whether ODD envelope variability enters the scope as deferred variability is open. "
    "- Feature-model configuration: no feature of the feature model expresses an ODD specification or runtime ODD "
    "monitor. A phase 9 configuration selects none for them and leaves the feature model unchanged."
)

GUIDE_PARTS = (
    "The increment adds no characteristic that distinguishes member products. Its "
    f"[capability classification]({GUIDE_MODEL_LINK}) records no feature candidate and no deferred scope. "
    "Core elements are common by default and get no record.",
    "Highway ODD specification and runtime monitor:** `HighwayCorridorODD` and `ODDComplianceMonitorSystem` serve "
    "one configuration. Multi-member ODD variability and scope admission are out of scope "
    "(`oddProductLineVariabilityOutOfScope`). No member differs by ODD bounds or monitor behavior "
    "(`gapODDNumericBoundsAndDeadlinesOpen`, `gapODDFallbackMechanismOpen`).",
    "Operational context roles and flows:** `HighwayCorridorEnvironment`, `EnvironmentalConditionSource`, "
    "`SubjectVehicle`, `Driver` and the untyped Phase 2 boundary items frame one monitor "
    "(`gapODDObservabilityOracleVsOnboard`). They are operational context roles, not selectable member features.",
    "Reused application, platform and HMI features:** `DriverAssistanceSystem` (`visionPilot`), "
    "`SCORECommandAndWarningPath` (`eclipseSCORE`) and `AAOSSDVGuestExecutionDomain` (`guestAndroidSDV`) are "
    "features of the feature model. `ODDStatusPresentation` uses the common HMI display (`hmiDisplay`, "
    "`driverHMIDisplay` under ADR 0026). This increment changes no feature.",
    "Protected AEBS path:** Vehicle-Target AEBS, protected emergency command path independence and the HMI display "
    "stay common (ADR 0014, ADR 0023, ADR 0026). This increment leaves `ProtectedAEBSPath` unaltered "
    "(`oddAEBSModificationOutOfScope`).",
    "States, scenarios, projection and verification environment:** `HighwayOperationalStates` and `SC-ODD-001` to "
    "`SC-ODD-006` frame behavior that Phase 5 specifies and Phase 10 judges. Projection scripts "
    "(`oddProjectionInScope`), verdicts (`oddVerdictEvidenceInScope`) and the simulation bench "
    "(`oddMonitoringVerificationEnvironment`) stay System 2 enablers outside product variability.",
    "Scope decisions** (`gapODDProductLineAdmissionOpen`): a future ADR 0014 scope decision may treat runtime ODD "
    "monitoring as common content or as an optional feature. Multi-member ODD envelope variability and HMI or "
    "fallback interactions stay open beyond this increment. This increment admits nothing. The one blocking check of "
    "Phase 3 evaluates the characteristics recorded. This phase records none, so the Method Check reports Phase 3 as "
    "vacuous. Review judges the classification.",
)


def _raw() -> str:
    assert MODEL.is_file(), "phase 3 of INC-ODD-001 needs a capability classification model"
    return MODEL.read_text(encoding="utf-8")


def _flat(text: str) -> str:
    return " ".join(re.sub(r"(?m)^\s*\*\s?", "", text).split())


def _header() -> str:
    match = re.match(r"\s*/\*(.*?)\*/\s*package\b", _raw(), re.S)
    assert match, "the slice opens with a header comment before its package"
    return _flat(match.group(1))


def _comment(about: str) -> str:
    match = re.search(rf"\bcomment\s+(odd\w+)\s+about\s+{re.escape(about)}\s*/\*(.*?)\*/", _raw(), re.S)
    assert match, f"a named comment about {about} records what phase 3 classified"
    return _flat(match.group(2))


def _item(text: str, marker: str) -> str:
    items = [item for item in text.split(" - ") if item.startswith(marker)]
    assert len(items) == 1, f"one item of the comment names {marker}"
    return items[0].strip()


def _guide_heading(heading: str) -> str:
    guide = GUIDE.read_text(encoding="utf-8")
    pattern = rf"(?ms)^## {re.escape(heading)}\n(.*?)(?=^## |\Z)"
    matches = re.findall(pattern, guide)
    assert len(matches) == 1, f"the guide has exactly one '## {heading}' section"
    return " ".join(matches[0].split())


def _guide_section() -> str:
    return _guide_heading("Capability classification (Phase 3)")


def _names() -> dict[str, str]:
    context_raw = CONTEXT.read_text(encoding="utf-8")
    context = strip_comments(context_raw)
    framing = strip_comments(FRAMING.read_text(encoding="utf-8"))
    features = "\n".join(strip_comments(path.read_text(encoding="utf-8")) for path in FEATURE_MODEL_FILES)

    first_sc_body = braced_body(context_raw, "use case driveWithinDeclaredHighwayEnvelope")
    last_sc_body = braced_body(context_raw, "use case recoverEligibilityAfterReturnInsideEnvelope")

    found = {
        "odd_def": re.search(r"\bitem\s+def\s+(HighwayCorridorODD)\s*:>\s*OperationalDesignDomain\b", context),
        "odd_spec_in": re.search(r"\bitem\s+(oddSpecificationInScope)\s*:\s*InScopeItem\b", framing),
        "cod_part": re.search(r"\bitem\s+(highwayCurrentOperationalDomain)\s*:\s*CurrentOperationalDomain\b", context),
        "var_out": re.search(r"\bitem\s+(oddProductLineVariabilityOutOfScope)\s*:\s*OutOfScopeItem\b", framing),
        "monitor_def": re.search(r"\bpart\s+def\s+(ODDComplianceMonitorSystem)\b", framing),
        "monitor_in": re.search(r"\bitem\s+(oddRuntimeMonitorInScope)\s*:\s*InScopeItem\b", framing),
        "bounds_gap": re.search(r"\bitem\s+(gapODDNumericBoundsAndDeadlinesOpen)\s*:\s*IncrementGap\b", framing),
        "fallback_gap": re.search(r"\bitem\s+(gapODDFallbackMechanismOpen)\s*:\s*IncrementGap\b", framing),
        "hmi_role": re.search(r"\bpart\s+def\s+(ODDStatusPresentation)\s*\{", context),
        "notify_in": re.search(r"\bitem\s+(oddDriverNotificationInScope)\s*:\s*InScopeItem\b", framing),
        "hmi_feature": re.search(r"<'F-CAPABILITY-HMI-DISPLAY'>\s+(\w+)\[", features),
        "hmi_gap": re.search(r"\bitem\s+(gapODDHmiPresentationBoundaryOpen)\s*:\s*IncrementGap\b", framing),
        "corridor_def": re.search(r"\bpart\s+def\s+(HighwayCorridorEnvironment)\s*:>\s*RoadEnvironment\b", context),
        "env_source": re.search(r"\bpart\s+def\s+(EnvironmentalConditionSource)\s*\{", context),
        "vehicle": re.search(r"\bpart\s+subjectVehicle\s*:\s*(SubjectVehicle)\b", context),
        "driver": re.search(r"\bpart\s+driver\s*:\s*(Driver)\b", context),
        "obs_gap": re.search(r"\bitem\s+(gapODDObservabilityOracleVsOnboard)\s*:\s*IncrementGap\b", framing),
        "da_def": re.search(r"::(DriverAssistanceSystem);", context),
        "score_path": re.search(r"::(SCORECommandAndWarningPath);", context),
        "guest_def": re.search(r"::(AAOSSDVGuestExecutionDomain);", context),
        "vp_feature": re.search(r"<'F-PLATFORM-VEHICLE-APPLICATION-VISIONPILOT'>\s+(\w+)\[", features),
        "score_feature": re.search(r"<'F-PLATFORM-MIDDLEWARE-ECLIPSE-SCORE'>\s+(\w+)\[", features),
        "guest_feature": re.search(r"<'F-PLATFORM-GUEST-MIDDLEWARE-ANDROID-SDV'>\s+(\w+)\[", features),
        "aebs_def": re.search(r"\bpart\s+def\s+(ProtectedAEBSPath)\s*\{", context),
        "aebs_out": re.search(r"\bitem\s+(oddAEBSModificationOutOfScope)\s*:\s*OutOfScopeItem\b", framing),
        "states_def": re.search(r"\bstate\s+def\s+(HighwayOperationalStates)\b", context),
        "sc_first": re.search(r"\b(SC-ODD-001)\b", first_sc_body),
        "sc_last": re.search(r"\b(SC-ODD-006)\b", last_sc_body),
        "carryover_gap": re.search(r"\bitem\s+(gapODDCameraPathLossCarryover)\s*:\s*IncrementGap\b", framing),
        "proj_in": re.search(r"\bitem\s+(oddProjectionInScope)\s*:\s*InScopeItem\b", framing),
        "proj_gap": re.search(r"\bitem\s+(gapODDOpenODDProjectionContractOpen)\s*:\s*IncrementGap\b", framing),
        "verdict_in": re.search(r"\bitem\s+(oddVerdictEvidenceInScope)\s*:\s*InScopeItem\b", framing),
        "bench": re.search(
            r"\bpart\s+(oddMonitoringVerificationEnvironment)\s*:\s*System2EngineeringAndAssuranceSystem\b",
            framing,
        ),
    }
    missing = [k for k, v in found.items() if v is None]
    assert not missing, f"cited elements missing from source models: {missing}"
    return {k: v.group(1) for k, v in found.items()}


def test_classification_records_no_characteristic_and_no_view() -> None:
    raw = _raw()
    assert len(re.findall(rf"^package {PACKAGE} \{{", raw, re.M)) == 1
    code = strip_comments(raw)
    kinds = "|".join(CHARACTERISTIC_KINDS)
    assert not re.search(rf"\b(?:{kinds})\b", code), "empty delta declares no product-line characteristic"
    assert not re.search(r"\b(?:concern|viewpoint|view)\b", code), "vacuous phase 3 declares no concern or view"
    body = re.search(rf"^package {PACKAGE} \{{(.*)\}}\s*$", code, re.M | re.S)
    assert body and " ".join(body.group(1).split()) == BODY
    assert re.findall(r"\bcomment\s+(\w+)\s+about\s+(\S+)", code) == [
        (COMMENT_NAME, f"{FRAMING_PACKAGE}::{SCOPE_GAP}"),
    ]
    assert "CLS-" not in raw
    assert check_naming.check_identifier_tokens_in_text(raw, display_path=MODEL.name, suffix=".sysml") == []


def test_package_and_named_comment_are_globally_unique() -> None:
    package_hits: list[Path] = []
    comment_hits: list[Path] = []
    pkg_re = re.compile(rf"\bpackage\s+{re.escape(PACKAGE)}\b")
    cmt_re = re.compile(rf"\bcomment\s+{re.escape(COMMENT_NAME)}\b")
    for root in MODEL_ROOTS:
        for path in sorted(root.rglob("*.sysml")):
            code = strip_comments(path.read_text(encoding="utf-8"))
            package_hits.extend([path] * len(pkg_re.findall(code)))
            comment_hits.extend([path] * len(cmt_re.findall(code)))
    assert package_hits == [MODEL], f"duplicate package declarations for {PACKAGE}: {package_hits}"
    assert comment_hits == [MODEL], f"duplicate comment declarations for {COMMENT_NAME}: {comment_hits}"


def test_header_gives_each_unrecorded_item_its_model_fact_reason() -> None:
    header = _header()
    prefix = PROVENANCE + " DE4SDV Operational Design Domain (ODD) monitoring capability classification model slice. "
    assert header.startswith(prefix)
    names = _names()
    sentences = [reason.format(**names) for reason in HEADER_REASONS]
    assert header[len(prefix):] == " ".join(sentences)


def test_scope_decisions_are_grounded_in_live_governed_scope() -> None:
    text = _comment(f"{FRAMING_PACKAGE}::{SCOPE_GAP}")
    assert text == SCOPE_COMMENT.format(**_names())
    for marker in ("Runtime ODD monitoring admission:", "Later ODD and sensing variability:"):
        assert re.search(r"\bis open\.$", _item(text, marker)), marker
    assert _item(text, "Governed common content:").endswith("stay open without altering the protected emergency path.")
    assert _item(text, "Feature-model configuration:").endswith("leaves the feature model unchanged.")

    # Verify framing package name and comment target exist in comment-stripped INC-ODD-001 framing.
    framing_code = strip_comments(FRAMING.read_text(encoding="utf-8"))
    assert re.search(rf"(?m)^package\s+{re.escape(FRAMING_PACKAGE)}\s*\{{", framing_code)
    gaps = set(re.findall(r"\bitem\s+(\w+)\s*:\s*IncrementGap\b", framing_code))
    assert SCOPE_GAP in gaps

    # Structurally verify the live governed scope: 3 planned members, 1 variation part with 3 alternatives,
    # and 6 CommonCurrentScopeEngineeringContent usages (including the 3 cited in Phase 3).
    scope_code = strip_comments(SCOPE_MODEL.read_text(encoding="utf-8"))
    portfolio = braced_body(scope_code, "part def InitialPlannedReferenceMemberPortfolio")
    members = re.findall(r"\bpart\s+(\w+)\s*:\s*(\w+)\s*;", portfolio)
    assert len(members) == 3, f"expected 3 governed planned members, got {members}"
    member_defs = set(re.findall(r"\bpart\s+def\s+(\w+)\s*:>\s*ProductLineMemberProduct\b", scope_code))
    assert all(member_type in member_defs for _name, member_type in members), members

    variation_parts = re.findall(r"\bvariation\s+part\s+(\w+)\b", scope_code)
    assert variation_parts == ["vehiclePlatformIntegrationMode"], variation_parts
    mode_body = braced_body(scope_code, "variation part vehiclePlatformIntegrationMode")
    variants = re.findall(r"\bvariant\s+part\s+(\w+)\s*:\s*\w+\s*;", mode_body)
    assert variants == ["standalone", "aaosIntegrated", "scoreIntegrated"], variants

    common_body = braced_body(scope_code, "part def InitialCommonCoreEngineeringContent")
    common_items = re.findall(r"\bpart\s+(\w+)\s*:\s*CommonCurrentScopeEngineeringContent\s*;", common_body)
    assert len(common_items) == 6, f"expected 6 governed common-core items, got {common_items}"
    for cited in ("vehicleTargetAEBS", "protectedEmergencyCommandPathIndependence", "driverHMIDisplay"):
        assert cited in common_items, cited


def test_charter_names_classification_package_and_touches_no_phase_9_vocabulary() -> None:
    framing_code = strip_comments(FRAMING.read_text(encoding="utf-8"))
    charter_body = braced_body(framing_code, "item oddMonitoringCharter : IncrementCharter")
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter_body, re.S)
    assert artifacts, "charter lists expectedArtifacts"
    listed = re.findall(r'"([^"]+)"', artifacts.group(1))
    assert listed[:3] == [FRAMING_PACKAGE, CONTEXT_PACKAGE, PACKAGE], listed
    raw = _raw()
    for banned in (
        "PLEML",
        "#FeatureBinding",
        "#DerivationRule",
        "receiptSha256",
        "SDVProductLineFeatureTree",
        "DE4SDV_AEBSProductLineScope",
    ):
        assert banned not in raw, banned


def test_slice_and_guide_carry_no_claims_dated_words_or_phase_5_or_8_details() -> None:
    guide_sec = _guide_section()
    assert check_prose_clarity.check_text(
        GUIDE.read_text(encoding="utf-8"), path=GUIDE.relative_to(ROOT).as_posix(), suffix=".md"
    ) == []
    split = re.compile(r"(?<=[.;:])\s+")
    # Only the exact provenance prefix can carry the tag and baseline numbers.
    model = _flat(_raw()).removeprefix("/* " + PROVENANCE + " ")
    for label, text in ((MODEL.name, model), ("the guide's Phase 3 section", guide_sec)):
        assert not STALE_SCOPE_WORDING.search(text), f"{label} uses stale two-way ADR scope wording"
        for overclaim in ADMISSION_OVERCLAIMS:
            assert overclaim not in text, f"{label} makes admission or feature overclaim: {overclaim}"
        for sentence in split.split(text):
            assert not APPROVAL.search(sentence), f"{label} makes approval claim: {sentence}"
            assert not PAST_BEHAVIOR.search(sentence), f"{label} reports past behavior: {sentence}"
            assert not DATED.search(sentence), f"{label} contains dated word: {sentence}"
            for banned in ("certif", "approv", "owner decided", "owner direction", "CLS-"):
                hay = sentence.lower() if banned.islower() else sentence
                assert banned not in hay, f"{label}: {banned}: {sentence}"
            bare = re.sub(ADR, "", re.sub(IDENTITY, "", sentence))
            assert not PHASE3_FORBIDDEN_DETAILS.search(bare), f"{label} leaks phase 5/8 detail: {sentence}"


def test_guide_states_empty_delta_classification_and_links_file() -> None:
    guide = GUIDE.read_text(encoding="utf-8")
    assert guide.count("## Capability classification (Phase 3)") == 1
    assert guide.index("## Operational context, story and states (Phase 2)") < guide.index(
        "## Capability classification (Phase 3)"
    ) < guide.index("## What the framing already records as open")

    frame_sec = _guide_heading("Authoritative frame")
    assert f"]({GUIDE_MODEL_LINK})" in frame_sec, "Authoritative frame links the Phase 3 SysML file"

    sec = _guide_section()
    assert f"]({GUIDE_MODEL_LINK})" in sec, "Phase 3 section links the Phase 3 SysML file"
    assert sec.endswith("Review judges the classification.")
    parts = tuple(sec.split(" - **"))
    assert len(parts) == len(GUIDE_PARTS), f"expected intro + {len(GUIDE_PARTS) - 1} bullets, got {len(parts)}"
    for part, expected in zip(parts, GUIDE_PARTS):
        assert part == expected, "each part of the guide's Phase 3 section is pinned whole"

    next_sec = _guide_heading("Next obligation and execution limits")
    assert (
        "Phase 3 records no feature-model delta, and review judges it. "
        "Its one blocking check has nothing to evaluate, so the Method Check lists Phase 3 as vacuous, "
        "with a prompt for review."
    ) in next_sec

    check_sec = _guide_heading("Check the framing change")
    assert "tests/test_odd_monitoring_capability_classification.py" in check_sec
