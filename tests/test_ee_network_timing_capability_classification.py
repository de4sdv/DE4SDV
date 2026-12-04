"""Content pins for the E/E vehicle-network timing capability classification (INC-EE-002 Phase 3).

INC-EE-002 Phase 3 records an empty feature-model delta (increment-workflow
rule 10): Ethernet traffic shaping, competing background load and node clock
synchronization for one four-node zonal topology and one configuration add no
characteristic that distinguishes member products. These tests hold the empty
package shape, global declaration uniqueness, every unrecorded item's
model-fact reason, the named scope comment against
gapEETimingReferenceAdmissionOpen, live governed-scope structure, charter
registration and prefix order, non-claims, abstraction hygiene, and exact
guide parity. They read SysML text; semantic validation belongs to licensed
Syside.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from sysml_shapes import braced_body, strip_comments

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import check_naming  # noqa: E402
from test_ee_network_timing_framing import APPROVAL, DATED, PAST_BEHAVIOR  # noqa: E402
from test_ee_network_timing_operational_context import CLAIM, FORM_OR_PROTOCOL, IDENTITY  # noqa: E402

MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")
EE = ROOT / "textual-notation-of-model/packages/features/ee"
FRAMING = EE / "ee_network_timing_framing.sysml"
EE001_FRAMING = EE / "ee_architecture_framing.sysml"
CONTEXT = EE / "ee_network_timing_operational_context.sysml"
MODEL = EE / "ee_network_timing_capability_classification.sysml"
FEATURES = ROOT / "model-based-product-line-engineering/feature-models/sdv_product_line.sysml"
SCOPE_MODEL = ROOT / "model-based-product-line-engineering/scoping/de4sdv_aebs_product_line_scope.sysml"
GUIDE = ROOT / "docs/guides/ee-network-timing-increment.md"

PACKAGE = "DE4SDV_EENetworkTimingCapabilityClassification"
FRAMING_PACKAGE = "DE4SDV_EENetworkTimingFraming"
CONTEXT_PACKAGE = "DE4SDV_EENetworkTimingOperationalContext"
COMMENT_NAME = "eeTimingNetworkScopeDecisions"
SCOPE_GAP = "gapEETimingReferenceAdmissionOpen"
GUIDE_MODEL_LINK = "../../textual-notation-of-model/packages/features/ee/ee_network_timing_capability_classification.sysml"

CHARACTERISTIC_KINDS = (
    "ProductLineCharacteristic",
    "ProductLineFeatureCandidate",
    "DeferredProductLineScope",
    "CommonProductLineCapability",
)
BODY = f"comment {COMMENT_NAME} about {FRAMING_PACKAGE}::{SCOPE_GAP}"
ADR = re.compile(r"\bADR \d{4}(?: decisions? \d)?\b")
FIELD = re.compile(r"(?i)\bfields?\b")
STALE_SCOPE_WORDING = re.compile(r"(?i)scope pull request|takes? effect")

ADMISSION_OVERCLAIMS = (
    "becomes common",
    "is common content of every member",
    "members differ by their route",
    "route as a feature candidate",
    "distinguishes members by",
    "alternative of Integration Mode",
    "three accepted members",
    "needs no new",
)

HEADER_REASONS = (
    "INC-EE-002, phase 3, adds no characteristic that distinguishes member products, so it records no feature "
    "candidate and no deferred scope.",
    "Core elements are common by default and get no record.",
    "The reused four-node zonal vehicle-network topology gets none: the increment judges one topology for one "
    "configuration, its framing puts multiple E/E topologies and governed product-line variability admission out "
    "of scope ({var_out}), and no member, configuration or product model of the product line holds a vehicle "
    "network.",
    "The two routes of the driving command (the zone-controller route and the direct CAN FD link) get none: they "
    "are a design alternative inside that one topology reused from INC-EE-001, and no member differs by its route.",
    "Ethernet traffic shaping and priority separation on the backbone get none: they are design behavior of that "
    "one timed vehicle-network candidate (mechanism open for phases 6 to 8, {shaping_gap}), not a feature "
    "distinguishing member products.",
    "Competing non-safety background traffic ({item}), {bg_source} and {bg_dest} get none: they are operational "
    "context roles and boundary traffic flows around the one timed vehicle network, not selectable member features.",
    "Node clock synchronization and clock-offset handling across the four compute nodes get none: they are "
    "internal timing behavior of that one candidate network (mechanism open for phases 6 to 8, {sync_gap}), not "
    "a feature distinguishing member products.",
    "The driving command ({cmd}) and {cmd_source} get none: the driving command comes from the driver-assistance "
    "increment (INC-DRIVING-002), whose driving stack is classified there, and this increment changes no feature.",
    "The Eclipse S-CORE path ({score_path}) gets none: Eclipse S-CORE is a feature of the feature model "
    "({score_feature}), and this increment changes no feature.",
    "The subject vehicle ({vehicle}) gets none: this increment varies nothing of it.",
    "End-to-end timing and clock-offset budgets ({budgets_gap}) and command faults, untimely commands, link loss "
    "and the stop response ({fault_scenario}) get none: phase 5 states them as requirements and constraints and "
    "phase 10 judges them.",
    "Measured pass or fail verdicts and the software testbed ({testbed}) get none: they are phase 10 evidence "
    "and System 2 enablers, which the governed scope keeps out of System 1 product variability.",
    "The vehicle-target compute family gets none: this increment selects no concrete OS, RTOS, NIC, PHY or MCU "
    "compute target, and that family is deferred vehicle runtime variability of the governed scope.",
    "Vehicle-Target AEBS, the independence of the protected emergency command path and the HMI display get none: "
    "they stay common to the three governed planned reference members under ADR 0014, ADR 0023 and ADR 0026, and "
    "this increment carries neither the AEBS emergency command nor HMI content.",
    "The items that phase 0 puts out of scope get none: they are out-of-scope items of the framing.",
)

SCOPE_COMMENT = (
    "Phase 3 classifies the timed zonal vehicle network against the governed product-line scope as it stands "
    "(ADR 0014, ADR 0023 and ADR 0026) and names the scope decisions that stay open beyond this increment. This "
    "increment admits nothing; any scope change follows the change control of ADR 0014. "
    "- Reference vehicle-network admission: no member differs by Ethernet traffic shaping or node clock "
    "synchronization in this increment, so neither is a feature candidate. Whether a future scope decision takes "
    "the timed zonal vehicle network as common content of every member after INC-EE-002 and the remaining "
    "closed-loop, sensor feedback, hardware calibration and safety-path increments is open. "
    "- Governed common content: Vehicle-Target AEBS, the independence of the protected emergency command path "
    "and the HMI display stay common to the three governed planned reference members (ADR 0014, ADR 0023 and "
    "ADR 0026). What a common timed vehicle network means for the protected emergency path ({safety_gap}) and "
    "the brake ECU hand-off ({handoff_gap}) stays open for later increments. "
    "- Later E/E and timing variability: multiple E/E topologies, optional traffic-shaping profiles or "
    "per-member timing tiers would be product variability that the governed scope does not hold; Vehicle "
    "Platform Integration Mode is the only product variability that the governed scope admits (standalone, "
    "aaosIntegrated, scoreIntegrated). Whether E/E topology or timing variability enters the scope as deferred "
    "variability is open. "
    "- Feature-model configuration: no feature of the feature model expresses the vehicle network, Ethernet "
    "traffic shaping or node clock synchronization, so a phase 9 configuration selects none for them and leaves "
    "the feature model unchanged."
)

GUIDE_PARTS = (
    "The increment adds no characteristic that distinguishes member products. Its "
    f"[capability classification]({GUIDE_MODEL_LINK}) records no feature candidate and no deferred scope. "
    "Core elements are common by default and get no record.",
    "Reused topology and two routes:** one four-node zonal topology for one configuration. Multiple E/E "
    "topologies and product-line variability admission are out of scope (`eeTimingVariabilityOutOfScope`). No "
    "member differs by its route.",
    "Ethernet traffic shaping, competing background traffic and node clock synchronization:** design behavior, "
    "operational context roles and internal timing mechanisms of that one timed vehicle-network candidate. "
    "They are not selectable member features. Concrete mechanisms stay open for Phases 6 to 8.",
    "Driving command, Eclipse S-CORE path and subject vehicle:** the driving command comes from "
    "`INC-DRIVING-002`. Eclipse S-CORE is a feature of the feature model (`eclipseSCORE`). This increment "
    "changes no feature and varies nothing of the subject vehicle.",
    "Timing budgets, faults, verdicts, software testbed and compute targets:** end-to-end timing and "
    "clock-offset budgets (`gapEETimingBudgetsNotSet`) are Phase 5 requirements and constraints that Phase 10 "
    "judges. Command faults, untimely commands, link loss and the stop response (`SC-EE-012`) are also Phase "
    "5 requirements and constraints that Phase 10 judges. Phase 10 System 2 verdicts and the software testbed "
    "stay outside product variability. This increment selects no concrete OS, RTOS, NIC, PHY or MCU target from "
    "the deferred vehicle-target compute family.",
    "Scope decisions** (`gapEETimingReferenceAdmissionOpen`): several product-line questions stay open beyond "
    "this increment. One is whether a future scope decision under ADR 0014 takes the timed zonal vehicle "
    "network as common content of every member. That includes how it sits beside Vehicle-Target AEBS, the "
    "independence of the protected emergency command path and the HMI display. Those existing scope decisions "
    "come from ADR 0014, ADR 0023 and ADR 0026. What that means for `gapEESafetyPathArchitecture` and "
    "`gapEEBrakeHandoff` also stays open, along with whether later E/E topologies or timing tiers enter as "
    "deferred variability. This increment admits nothing. The one blocking check of Phase 3 evaluates the "
    "characteristics recorded. Because this phase records none, the Method Check reports Phase 3 as having "
    "nothing to evaluate. Review judges the classification.",
)


def _raw() -> str:
    assert MODEL.is_file(), "phase 3 of INC-EE-002 needs a capability classification model"
    return MODEL.read_text(encoding="utf-8")


def _flat(text: str) -> str:
    return " ".join(re.sub(r"(?m)^\s*\*\s?", "", text).split())


def _header() -> str:
    match = re.match(r"\s*/\*(.*?)\*/\s*package\b", _raw(), re.S)
    assert match, "the slice opens with a header comment before its package"
    return _flat(match.group(1))


def _comment(about: str) -> str:
    match = re.search(rf"\bcomment\s+(ee\w+)\s+about\s+{re.escape(about)}\s*/\*(.*?)\*/", _raw(), re.S)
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
    ee001 = strip_comments(EE001_FRAMING.read_text(encoding="utf-8"))
    features = strip_comments(FEATURES.read_text(encoding="utf-8"))

    assert re.search(r"\buse\s+case\s+respondToFaultOrUntimelyCommandUnderLoad\b", context)
    fault_case_raw = braced_body(context_raw, "use case respondToFaultOrUntimelyCommandUnderLoad")
    fault_scenario = re.search(r"\b(SC-EE-012)\b", fault_case_raw)

    found = {
        "var_out": re.search(r"\bitem\s+(eeTimingVariabilityOutOfScope)\s*:\s*OutOfScopeItem\b", framing),
        "shaping_gap": re.search(r"\bitem\s+(gapEETimingShapingMechanismOpen)\s*:\s*IncrementGap\b", framing),
        "sync_gap": re.search(r"\bitem\s+(gapEETimingClockSyncModelOpen)\s*:\s*IncrementGap\b", framing),
        "budgets_gap": re.search(r"\bitem\s+(gapEETimingBudgetsNotSet)\s*:\s*IncrementGap\b", framing),
        "fault_scenario": fault_scenario,
        "item": re.search(r"\bitem\s+def\s+(CompetingBackgroundTraffic)\b", context),
        "bg_source": re.search(r"\bpart\s+def\s+(VehicleDomainBackgroundTrafficSource)\s*\{", context),
        "bg_dest": re.search(r"\bpart\s+def\s+(NonActuationTrafficDestination)\s*\{", context),
        "cmd": re.search(r"::(DrivingCommand);", context),
        "cmd_source": re.search(r"::(DrivingCommandSource);", context),
        "score_path": re.search(r"::(SCORECommandAndWarningPath);", context),
        "vehicle": re.search(r"\bpart\s+vehicle\s*:\s*(SubjectVehicle)\b", context),
        "score_feature": re.search(r"<'F-PLATFORM-MIDDLEWARE-ECLIPSE-SCORE'>\s+(\w+)\[", features),
        "testbed": re.search(
            r"\bpart\s+(eeNetworkTimingVerificationEnvironment)\s*:\s*System2EngineeringAndAssuranceSystem\b",
            framing,
        ),
        "safety_gap": re.search(r"\bitem\s+(gapEESafetyPathArchitecture)\s*:\s*IncrementGap\b", ee001),
        "handoff_gap": re.search(r"\bitem\s+(gapEEBrakeHandoff)\s*:\s*IncrementGap\b", ee001),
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
    prefix = "DE4SDV E/E vehicle-network timing capability classification model slice. "
    assert header.startswith(prefix)
    names = _names()
    sentences = [reason.format(**names) for reason in HEADER_REASONS]
    assert header[len(prefix):] == " ".join(sentences)


def test_scope_decisions_are_grounded_in_live_governed_scope() -> None:
    text = _comment(f"{FRAMING_PACKAGE}::{SCOPE_GAP}")
    assert text == SCOPE_COMMENT.format(**_names())
    for marker in ("Reference vehicle-network admission:", "Later E/E and timing variability:"):
        assert re.search(r"\bis open\.$", _item(text, marker)), marker
    assert _item(text, "Governed common content:").endswith("stays open for later increments.")
    assert _item(text, "Feature-model configuration:").endswith("leaves the feature model unchanged.")

    # Verify framing package name and comment target exist in comment-stripped INC-EE-002 framing.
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
    charter_body = braced_body(framing_code, "item eeNetworkTimingCharter : IncrementCharter")
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter_body, re.S)
    assert artifacts, "charter lists expectedArtifacts"
    listed = re.findall(r'"([^"]+)"', artifacts.group(1))
    assert listed[:3] == [FRAMING_PACKAGE, CONTEXT_PACKAGE, PACKAGE], listed
    raw = _raw()
    for banned in ("PLEML", "#FeatureBinding", "#DerivationRule", "receiptSha256",
                   "SDVProductLineFeatureTree", "DE4SDV_AEBSProductLineScope", "VisionPilot"):
        assert banned not in raw, banned


def test_slice_and_guide_carry_no_claims_dated_words_or_phase_5_or_8_details() -> None:
    guide_sec = _guide_section()
    assert "VisionPilot" not in guide_sec
    split = re.compile(r"(?<=[.;:])\s+")
    for label, text in ((MODEL.name, _flat(_raw())), ("the guide's Phase 3 section", guide_sec)):
        assert not STALE_SCOPE_WORDING.search(text), f"{label} uses stale two-way ADR scope wording"
        for overclaim in ADMISSION_OVERCLAIMS:
            assert overclaim not in text, f"{label} makes admission or feature overclaim: {overclaim}"
        for sentence in split.split(text):
            assert not APPROVAL.search(sentence), f"{label} makes approval claim: {sentence}"
            assert not PAST_BEHAVIOR.search(sentence), f"{label} reports past behavior: {sentence}"
            assert not CLAIM.search(sentence), f"{label} makes timing or safety claim: {sentence}"
            assert not DATED.search(sentence), f"{label} contains dated word: {sentence}"
            for banned in ("complian", "certif", "approv", "owner decided", "owner direction", "CLS-"):
                hay = sentence.lower() if banned.islower() else sentence
                assert banned not in hay, f"{label}: {banned}: {sentence}"
            bare = re.sub(ADR, "", re.sub(IDENTITY, "", sentence))
            assert not FORM_OR_PROTOCOL.search(bare), f"{label} leaks phase 5/8 detail: {sentence}"
            assert not FIELD.search(bare), f"{label} names command field: {sentence}"


def test_guide_states_empty_delta_classification_and_links_file() -> None:
    guide = GUIDE.read_text(encoding="utf-8")
    assert guide.count("## Capability classification (Phase 3)") == 1
    assert guide.index("## Operational context and story (Phase 2)") < guide.index("## Capability classification (Phase 3)") \
        < guide.index("## What the framing already records as open")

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
        "Phase 3, the capability classification, records no feature-model delta, and review judges it. "
        "Its one blocking check has nothing to evaluate, so the Method Check lists Phase 3 as vacuous, "
        "with a prompt for review."
    ) in next_sec

    check_sec = _guide_heading("Check the framing change")
    assert "tests/test_ee_network_timing_capability_classification.py" in check_sec
