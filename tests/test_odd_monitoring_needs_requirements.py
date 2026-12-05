"""Content pins for the ODD monitoring stakeholder needs (INC-ODD-001, Phase 4).

Each need follows the strict NRM / GtWR v4 stakeholder-need pattern, states one
singular expectation without purpose clauses or bare acronyms, is held by the
parties the runtime ODD compliance monitor serves, leads its source with the
Phase 1 concern it derives from, and has one planned stakeholder review on the
Phase 2 use cases it covers. The five reviewer-question concerns stay on the
reviews and in their parent needs' sources and rationales. These tests read
SysML and Markdown text; semantic validation belongs to licensed Syside.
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

MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")
ODD_DIR = ROOT / "textual-notation-of-model/packages/features/odd"
FRAMING = ODD_DIR / "odd_monitoring_framing.sysml"
CONTEXT = ODD_DIR / "odd_monitoring_operational_context.sysml"
MODEL = ODD_DIR / "odd_monitoring_needs_requirements.sysml"
GUIDE = ROOT / "docs/guides/odd-monitoring-increment.md"

PACKAGE = "DE4SDV_ODDMonitoringNeedsRequirements"
FRAMING_PACKAGE = "DE4SDV_ODDMonitoringFraming"
CONTEXT_PACKAGE = "DE4SDV_ODDMonitoringOperationalContext"
CLASSIFICATION_PACKAGE = "DE4SDV_ODDMonitoringCapabilityClassification"
SYSTEM_OF_INTEREST = f"{FRAMING_PACKAGE}::oddComplianceMonitorSystem"
INCREMENT = "INC-ODD-001"
GUIDE_MODEL_LINK = "../../textual-notation-of-model/packages/features/odd/odd_monitoring_needs_requirements.sysml"

ALL_SIX_USE_CASES = (
    "driveWithinDeclaredHighwayEnvelope",
    "inhibitEngagementOutsideHighwayEnvelope",
    "exitEnvelopeOnWeatherOrIlluminationChange",
    "exitEnvelopeOnSpeedOrZoneBoundary",
    "failClosedOnUnavailableOrStaleObservations",
    "recoverEligibilityAfterReturnInsideEnvelope",
)

#: need -> (short name, declared stakeholder roles, Phase 1 concern leading source)
NEEDS = {
    "needEngagementPermittedInsideDeclaredEnvelope": (
        "NEED-ODD-001",
        {"VehicleOccupant", "RoadUser"},
        "oddHighwayAvailabilityConcern",
    ),
    "needEngagementWithheldOutsideDeclaredEnvelope": (
        "NEED-ODD-002",
        {"VehicleOccupant", "RoadUser"},
        "oddHighwayAvailabilityConcern",
    ),
    "needBoundedExitOnOperatingEnvelopeDeparture": (
        "NEED-ODD-003",
        {"VehicleOccupant", "RoadUser"},
        "oddHighwayAvailabilityConcern",
    ),
    "needEngagementWithheldOnUnobservedConditions": (
        "NEED-ODD-004",
        {"VehicleOccupant", "RoadUser"},
        "oddHighwayAvailabilityConcern",
    ),
    "needBoundedFailClosedExitOnUnobservedConditions": (
        "NEED-ODD-005",
        {"VehicleOccupant", "RoadUser"},
        "oddHighwayAvailabilityConcern",
    ),
    "needOccupantNotificationOfEnvelopeStateAndCause": (
        "NEED-ODD-006",
        {"VehicleOccupant"},
        "oddHighwayAvailabilityConcern",
    ),
    "needStableEligibilityRecoveryAfterEnvelopeReturn": (
        "NEED-ODD-007",
        {"VehicleOccupant", "RoadUser"},
        "oddHighwayAvailabilityConcern",
    ),
    "needExplicitDriverRequestForReEngagementAfterExit": (
        "NEED-ODD-008",
        {"VehicleOccupant", "RoadUser"},
        "oddHighwayAvailabilityConcern",
    ),
    "needIndependentEmergencyBrakingUnaltered": (
        "NEED-ODD-009",
        {"VehicleOccupant", "RoadUser"},
        "oddHighwayAvailabilityConcern",
    ),
    "needMonitorIdentifiesProjectedODDAndConfigurationPerRun": (
        "NEED-ODD-010",
        {"ProductLineEngineer", "VerificationEngineer"},
        "oddVerdictAndProjectionAssuranceConcern",
    ),
}

#: need -> (short name of planned review, plan usage name, Phase 2 use cases)
VALIDATION = {
    "needEngagementPermittedInsideDeclaredEnvelope": (
        "SC-ODD-007",
        "engagementPermissionValidationPlan",
        ("driveWithinDeclaredHighwayEnvelope",),
    ),
    "needEngagementWithheldOutsideDeclaredEnvelope": (
        "SC-ODD-008",
        "engagementWithholdingValidationPlan",
        ("inhibitEngagementOutsideHighwayEnvelope",),
    ),
    "needBoundedExitOnOperatingEnvelopeDeparture": (
        "SC-ODD-009",
        "envelopeExitValidationPlan",
        ("exitEnvelopeOnWeatherOrIlluminationChange", "exitEnvelopeOnSpeedOrZoneBoundary"),
    ),
    "needEngagementWithheldOnUnobservedConditions": (
        "SC-ODD-010",
        "failClosedWithholdingValidationPlan",
        ("failClosedOnUnavailableOrStaleObservations",),
    ),
    "needBoundedFailClosedExitOnUnobservedConditions": (
        "SC-ODD-011",
        "failClosedExitValidationPlan",
        ("failClosedOnUnavailableOrStaleObservations",),
    ),
    "needOccupantNotificationOfEnvelopeStateAndCause": (
        "SC-ODD-012",
        "occupantNotificationValidationPlan",
        ALL_SIX_USE_CASES,
    ),
    "needStableEligibilityRecoveryAfterEnvelopeReturn": (
        "SC-ODD-013",
        "eligibilityRecoveryValidationPlan",
        ("recoverEligibilityAfterReturnInsideEnvelope",),
    ),
    "needExplicitDriverRequestForReEngagementAfterExit": (
        "SC-ODD-014",
        "manualReEngagementValidationPlan",
        ("recoverEligibilityAfterReturnInsideEnvelope",),
    ),
    "needIndependentEmergencyBrakingUnaltered": (
        "SC-ODD-015",
        "emergencyBrakingIndependenceValidationPlan",
        ALL_SIX_USE_CASES,
    ),
    "needMonitorIdentifiesProjectedODDAndConfigurationPerRun": (
        "SC-ODD-016",
        "oddRunIdentityValidationPlan",
        ALL_SIX_USE_CASES,
    ),
}

#: Phase 2 use case -> scenario identity
SCENARIOS = {
    "driveWithinDeclaredHighwayEnvelope": "SC-ODD-001",
    "inhibitEngagementOutsideHighwayEnvelope": "SC-ODD-002",
    "exitEnvelopeOnWeatherOrIlluminationChange": "SC-ODD-003",
    "exitEnvelopeOnSpeedOrZoneBoundary": "SC-ODD-004",
    "failClosedOnUnavailableOrStaleObservations": "SC-ODD-005",
    "recoverEligibilityAfterReturnInsideEnvelope": "SC-ODD-006",
}

#: Every non-boundary Phase 1 concern of INC-ODD-001
PHASE1_CONCERNS = {
    "oddHighwayAvailabilityConcern",
    "oddOperationalStateConcern",
    "oddFailClosedMonitorStateConcern",
    "oddBoundaryObservationExchangeConcern",
    "oddMonitorRealizationStructureConcern",
    "oddScoreMonitorAndNotificationPathConcern",
    "oddVerdictAndProjectionAssuranceConcern",
}

#: Five reviewer-question concerns -> list of (parent need, role lead-in, expected question phrase)
REVIEWED_CONCERNS = {
    "oddOperationalStateConcern": [
        (
            "needEngagementPermittedInsideDeclaredEnvelope",
            "Can systems engineers and safety experts confirm",
            "which operational states govern highway operation across roadway, lane markings, zone, weather, "
            "visibility, illumination and speed?",
        ),
    ],
    "oddMonitorRealizationStructureConcern": [
        (
            "needEngagementPermittedInsideDeclaredEnvelope",
            "Can system architects and product-line engineers identify",
            "which physical and software elements realize the monitor on the reused INC-DRIVING-002 configuration?",
        ),
    ],
    "oddScoreMonitorAndNotificationPathConcern": [
        (
            "needBoundedExitOnOperatingEnvelopeDeparture",
            "Can system architects and systems engineers identify",
            "which physical roles exchange COD observations, engagement gates and fallback triggers over Eclipse S-CORE?",
        ),
        (
            "needIndependentEmergencyBrakingUnaltered",
            "Can system architects and systems engineers confirm",
            "that the Eclipse S-CORE monitoring and notification path leaves the protected AEBS path unaltered "
            "(oddAEBSModificationOutOfScope, gapODDFallbackMechanismOpen)?",
        ),
    ],
    "oddFailClosedMonitorStateConcern": [
        (
            "needEngagementWithheldOnUnobservedConditions",
            "Can safety experts and systems engineers confirm",
            "how pre-activation gating depends on the platform-independent unknown fail-closed monitor state "
            "(gapODDCameraPathLossCarryover)?",
        ),
        (
            "needBoundedFailClosedExitOnUnobservedConditions",
            "Can safety experts and systems engineers inspect",
            "the platform-independent fail-closed monitor states across freshness supervision and exit triggering "
            "(gapODDCameraPathLossCarryover, gapODDFallbackMechanismOpen)?",
        ),
        (
            "needStableEligibilityRecoveryAfterEnvelopeReturn",
            "Can safety experts and systems engineers confirm",
            "how recovery hysteresis fits into the platform-independent fail-closed monitor state machine "
            "(gapODDNumericBoundsAndDeadlinesOpen)?",
        ),
    ],
    "oddBoundaryObservationExchangeConcern": [
        (
            "needOccupantNotificationOfEnvelopeStateAndCause",
            "Can systems engineers and safety experts identify",
            "which external entities exchange observations, health metadata, activation requests, fallback triggers "
            "and driver notifications?",
        ),
    ],
}

ROLE_WORDS = {
    "SafetyExpert": "safety experts",
    "ProductLineEngineer": "product-line engineers",
    "SystemsEngineer": "systems engineers",
    "SystemArchitect": "system architects",
    "VerificationEngineer": "verification engineers",
    "VehicleOccupant": "vehicle occupants",
    "RoadUser": "road users",
}
ALL_ROLE_WORDS = (
    *ROLE_WORDS.values(),
    "compliance engineers",
    "software developers",
    "maintainers",
    "open-source reviewers",
)
ROLE_WORDS_RE = re.compile(r"(?i)\b(?:" + "|".join(re.escape(w) for w in ALL_ROLE_WORDS) + r")\b")

REVIEWERS = {
    "SC-ODD-007": {
        "verification engineers",
        "systems engineers",
        "safety experts",
        "system architects",
        "product-line engineers",
    },
    "SC-ODD-008": {"verification engineers", "systems engineers"},
    "SC-ODD-009": {"verification engineers", "safety experts", "system architects", "systems engineers"},
    "SC-ODD-010": {"verification engineers", "safety experts", "systems engineers"},
    "SC-ODD-011": {"verification engineers", "safety experts", "systems engineers"},
    "SC-ODD-012": {"verification engineers", "systems engineers", "safety experts"},
    "SC-ODD-013": {"verification engineers", "safety experts", "systems engineers"},
    "SC-ODD-014": {"verification engineers", "safety experts"},
    "SC-ODD-015": {"verification engineers", "safety experts", "system architects", "systems engineers"},
    "SC-ODD-016": {"product-line engineers", "verification engineers"},
}
NOT_CHECKERS = {"vehicle occupants", "road users"}

#: Strict NRM / GtWR v4 guards for stakeholder need statements (R1, R7-R10, R16-R21, R24, R32, R37)
NEED_PATTERN = re.compile(r"^The .+ need the runtime Operational Design Domain monitor to [a-z]+ ")
VAGUE_STATEMENT_WORDS = re.compile(
    r"(?i)\b(?:imminent\w*|defined (?:\w+ )?conditions?|appropriate\w*|adequate\w*|sufficient\w*|timely|"
    r"promptly|quickly|as soon as possible|if necessary|where possible|reasonabl\w+|relevant|"
    r"significant\w*|uncontrolled|minimi[sz]e\w*|maximi[sz]e\w*|robust\w*|reliabl\w+|safe(?:ly)?|"
    r"normal\w*|acceptabl\w+|in time|risk)\b"
)
GTWR_PRONOUNS = re.compile(
    r"(?i)\b(?:it|its|itself|they|them|their|theirs|themselves|he|him|his|she|her|hers|we|us|our|you|your)\b"
)
GTWR_UNIVERSAL = re.compile(r"(?i)\b(?:both|all|any)\b")
GTWR_SUPERFLUOUS_INF = re.compile(r"(?i)\b(?:be able to|be capable of|enable\w*|allow\w*)\b")
GTWR_OBLIQUE = re.compile(r"(?i)(?<![a-z0-9²°])/(?![a-z0-9²°])|\b(?!m/s\b|km/h\b)[a-z]+/[a-z]+\b")
GTWR_PURPOSE = re.compile(r"(?i)\b(?:so that|in order to|for driver presentation)\b")
GTWR_ACRONYM = re.compile(r"\b[A-Z]{2,}\b")
ANTI_CHEATING = re.compile(r"(?i)\b(?:autopilot|replay\w*|overlay\w*|recording|recorded|acts? instead|stands? in)\b")
NUMBER_WITH_UNIT = re.compile(
    r"\b\d+(?:[.,]\d+)?\s*(?:ms|us|ns|s|m|km/h|mph|m/s|m/s2|m/s²|g|Hz|Mbps|Gbps|%|px|mm|°|bytes?)(?![\w/])"
)
CLAUSE_NUMBER = re.compile(r"(?i)\b(?:annex|paragraph|clause|appendix|section)\s+\d|§\s*\d|\b\d+(?:\.\d+){2,}\b")
PLATFORM_IN_STATEMENT = re.compile(
    r"(?i)\b(?:Eclipse S-CORE|S-CORE|AAOS|VisionPilot|Autoware|CARLA|Town06_Opt|OpenDRIVE|"
    r"OpenODD|YAML|JSON|Python|Linux|ROS|DDS|AEBS|COVESA_VSS)\b"
)


def _raw() -> str:
    assert MODEL.is_file(), "phase 4 of INC-ODD-001 needs a stakeholder needs model"
    return MODEL.read_text(encoding="utf-8")


def _code() -> str:
    return strip_comments(_raw())


def _flat(text: str) -> str:
    return " ".join(re.sub(r"(?m)^\s*\*\s?", "", text).split())


def _need_body(raw: str, short_id: str, name: str) -> str:
    return braced_body(raw, f"requirement <'{short_id}'> {name} : StakeholderNeedCandidate")


def _statement(body: str) -> str:
    match = re.search(r'require\s+constraint\s+statement\s*\{\s*language\s+"English"\s*/\*(.*?)\*/', body, re.S)
    assert match, "need has an English require constraint statement"
    return _flat(match.group(1))


def _attr(body: str, attr_name: str) -> str:
    match = re.search(rf'attribute\s*:>>\s*{attr_name}\s*=\s*"([^"]+)";', body)
    assert match, f"need declares attribute :>> {attr_name}"
    return match.group(1)


def _plan_doc(raw: str, plan_id: str, plan_name: str) -> str:
    body = braced_body(raw, f"occurrence <'{plan_id}'> {plan_name} : ValidationPlanningScenario")
    match = re.search(r"\bdoc\s*/\*(.*?)\*/", body, re.S)
    assert match, f"{plan_id} has a doc"
    return _flat(match.group(1))


def _scenarios_in_text(text: str) -> set[str]:
    found = set(re.findall(r"\bSC-ODD-\d{3}\b", text))
    for start, end in re.findall(r"\bSC-ODD-(\d{3})\s+to\s+SC-ODD-(\d{3})\b", text):
        for idx in range(int(start), int(end) + 1):
            found.add(f"SC-ODD-{idx:03d}")
    return found


def _concern_holders(concern_name: str) -> set[str]:
    framing_code = strip_comments(FRAMING.read_text(encoding="utf-8"))
    match = re.search(rf"\bconcern\s+{concern_name}\s*:\s*\w+\s*\{{", framing_code)
    assert match, f"{concern_name} exists in framing"
    body = braced_body(framing_code, match.group(0).rstrip(" {"))
    return set(re.findall(r"\bstakeholder\s+\w+\s*:\s*(\w+)\s*;", body))


def test_phase_four_needs_structure_holders_and_strict_nrm_gtwr_rules() -> None:
    raw = _raw()
    code = _code()
    assert len(re.findall(rf"^package {PACKAGE} \{{", raw, re.M)) == 1
    declared = re.findall(r"\brequirement\s+<'([^']+)'>\s+(\w+)\s*:\s*StakeholderNeedCandidate\b", code)
    assert [(name, short_id) for short_id, name in declared] == [
        (name, spec[0]) for name, spec in NEEDS.items()
    ]
    assert not re.search(r"\b(?:FunctionalRequirementCandidate|RequirementCandidate|DerivesFromNeed)\b", code), \
        "phase 4 slice declares stakeholder needs only, not phase 5 requirements"

    covered_concerns: set[str] = set()
    for name, (short_id, expected_holders, lead_concern) in NEEDS.items():
        body = _need_body(raw, short_id, name)
        stripped = strip_comments(body)
        assert f"subject oddComplianceMonitor :> {SYSTEM_OF_INTEREST};" in stripped
        holders = set(re.findall(r"\bstakeholder\s+\w+\s*:\s*(\w+)\s*;", stripped))
        assert holders == expected_holders, (short_id, holders)
        assert holders <= _concern_holders(lead_concern), (
            f"{short_id}: need holders {holders} must hold lead concern {lead_concern}"
        )

        stmt = _statement(body)
        assert NEED_PATTERN.match(stmt), f"{short_id}: must match R1 need pattern: {stmt}"
        assert len(stmt.split()) <= 60, (short_id, len(stmt.split()))
        assert " shall " not in f" {stmt.lower()} ", f"{short_id}: needs must not use 'shall'"
        assert not re.search(r"\b(?:not|n't)\b", stmt.lower()), f"{short_id}: negative wording in need statement"
        assert not GTWR_PRONOUNS.findall(stmt), f"{short_id}: pronoun in statement: {GTWR_PRONOUNS.findall(stmt)}"
        assert not GTWR_UNIVERSAL.findall(stmt), f"{short_id}: universal word: {GTWR_UNIVERSAL.findall(stmt)}"
        assert not GTWR_SUPERFLUOUS_INF.findall(stmt), f"{short_id}: superfluous infinitive"
        assert not GTWR_OBLIQUE.findall(stmt), f"{short_id}: oblique slash in statement"
        assert not GTWR_PURPOSE.findall(stmt), f"{short_id}: R20 purpose clause in statement"
        assert not GTWR_ACRONYM.findall(stmt), f"{short_id}: R37 bare acronym in statement: {GTWR_ACRONYM.findall(stmt)}"
        assert not VAGUE_STATEMENT_WORDS.findall(stmt), f"{short_id}: vague wording: {VAGUE_STATEMENT_WORDS.findall(stmt)}"
        assert not ANTI_CHEATING.findall(stmt), f"{short_id}: anti-cheating wording in statement"
        assert not PLATFORM_IN_STATEMENT.findall(stmt), f"{short_id}: platform/product token in statement"
        assert not re.search(r"[()\[\]\d]", stmt), f"{short_id}: parentheses or digits in statement"
        # Statement must open with its declared holders (H1 check).
        for role in expected_holders:
            assert ROLE_WORDS[role] in stmt.lower(), f"{short_id}: statement omits declared holder {role}"
        for role_word in ROLE_WORDS_RE.findall(stmt):
            assert role_word.lower() in {ROLE_WORDS[r] for r in expected_holders}, (
                f"{short_id}: statement names undeclared role {role_word!r}"
            )

        src = _attr(body, "source")
        assert src.startswith(f"{INCREMENT} {lead_concern}"), (short_id, src)
        assert not re.search(r"\bconcern\s+\w+Concern\b", src), f"{short_id}: avoid 'concern <name>' in source"
        concerns_in_src = set(re.findall(r"\bodd\w+Concern\b", src))
        assert concerns_in_src <= PHASE1_CONCERNS, (short_id, concerns_in_src - PHASE1_CONCERNS)
        covered_concerns.update(concerns_in_src)

        rat = _attr(body, "rationale")
        assert "Phase 5 derives its requirements" in rat, f"{short_id}: missing Phase 5 handover in rationale"
        assert "Operational Design Domain (ODD)" in rat, f"{short_id}: expand ODD acronym in rationale (GtWR R37)"
        assert not NUMBER_WITH_UNIT.findall(rat), f"{short_id}: numeric threshold leaked into rationale"
        assert not CLAUSE_NUMBER.findall(rat), f"{short_id}: clause number in rationale"

    assert covered_concerns == PHASE1_CONCERNS, f"uncovered Phase 1 concerns: {sorted(PHASE1_CONCERNS - covered_concerns)}"


def test_planned_stakeholder_reviews_cover_scenarios_and_reviewer_concerns() -> None:
    raw = _raw()
    code = _code()
    context_code = strip_comments(CONTEXT.read_text(encoding="utf-8"))
    context_cases = set(re.findall(r"\buse\s+case\s+(?!def\b)(\w+)\b", context_code))
    assert set(SCENARIOS) <= context_cases

    for need_name, (plan_id, plan_name, expected_cases) in VALIDATION.items():
        need_id = NEEDS[need_name][0]
        plan_doc = _plan_doc(raw, plan_id, plan_name)
        assert plan_doc.startswith(f"For {need_id}, a planned stakeholder review."), plan_id

        # Association links need to plan.
        assoc_re = rf"\bconnection\s+\w+\s*:\s*ValidationPlanningAssociation\s+connect\s+{need_name}\s+to\s+{plan_name}\s*;"
        assert re.search(assoc_re, code), f"{plan_id}: missing ValidationPlanningAssociation to {need_name}"

        # Dependencies match expected Phase 2 use cases exactly.
        deps = re.findall(
            rf"\bdependency\s+\w+\s+from\s+{plan_name}\s+to\s+{CONTEXT_PACKAGE}::(\w+)\s*;",
            code,
        )
        assert tuple(deps) == expected_cases, (plan_id, deps, expected_cases)

        # Scenario IDs named in plan doc and need source match dependency set bidirectionally.
        expected_sc_ids = {SCENARIOS[uc] for uc in expected_cases}
        assert _scenarios_in_text(plan_doc) == expected_sc_ids, (plan_id, _scenarios_in_text(plan_doc), expected_sc_ids)
        need_src = _attr(_need_body(raw, need_id, need_name), "source")
        assert _scenarios_in_text(need_src) == expected_sc_ids, (need_id, _scenarios_in_text(need_src), expected_sc_ids)

        # Exact checker roles; occupants and road users never check.
        found_roles = {r.lower() for r in ROLE_WORDS_RE.findall(plan_doc)}
        assert found_roles == REVIEWERS[plan_id], (plan_id, found_roles, REVIEWERS[plan_id])
        assert not (found_roles & NOT_CHECKERS), (plan_id, found_roles & NOT_CHECKERS)

    # Every reviewer-question concern appears in its parent need's source, rationale and planned review.
    for concern, entries in REVIEWED_CONCERNS.items():
        for need_name, lead_in, question in entries:
            need_id = NEEDS[need_name][0]
            plan_id, plan_name, _cases = VALIDATION[need_name]
            need_body = _need_body(raw, need_id, need_name)
            assert concern in _attr(need_body, "source"), (concern, need_id)
            assert concern in _attr(need_body, "rationale"), (concern, need_id)
            assert plan_id in _attr(need_body, "rationale"), (concern, plan_id)
            plan_doc = _plan_doc(raw, plan_id, plan_name)
            assert f"{lead_in} {question}" in plan_doc, (concern, plan_id)


def test_phase_four_views_charter_prose_hygiene_and_unique_declarations() -> None:
    raw = _raw()
    code = _code()

    # Charter registration
    framing_code = strip_comments(FRAMING.read_text(encoding="utf-8"))
    charter_body = braced_body(framing_code, "item oddMonitoringCharter : IncrementCharter")
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter_body, re.S)
    assert artifacts
    listed = re.findall(r'"([^"]+)"', artifacts.group(1))
    assert listed[:4] == [FRAMING_PACKAGE, CONTEXT_PACKAGE, CLASSIFICATION_PACKAGE, PACKAGE], listed

    # Two Phase 4 table views framing oddMonitoringNeedsConcern
    concern_body = braced_body(code, "concern oddMonitoringNeedsConcern : StakeholderNeedsConcern")
    assert "subject;" in concern_body
    assert re.findall(r"\bstakeholder\s+\w+\s*:\s*(\w+)\s*;", concern_body) == [
        "SystemsEngineer",
        "ProductLineEngineer",
    ]

    needs_view = braced_body(code, "view oddMonitoringNeedsView : TVD::TableView")
    assert "StakeholderRequirementDefinitionViewpoint" in needs_view
    assert "frame oddMonitoringNeedsConcern;" in needs_view
    assert "filter @ SysML::RequirementUsage;" in needs_view
    assert re.findall(r"\bexpose\s+(\w+)\s*;", needs_view) == list(NEEDS)

    val_view = braced_body(code, "view oddMonitoringNeedValidationView : TVD::TableView")
    assert "StakeholderRequirementDefinitionViewpoint" in val_view
    assert "frame oddMonitoringNeedsConcern;" in val_view
    assert "filter @ SysML::OccurrenceUsage;" in val_view
    assert re.findall(r"\bexpose\s+(\w+)\s*;", val_view) == [spec[1] for spec in VALIDATION.values()]

    # Prose clarity, naming, and hygiene
    assert check_naming.check_identifier_tokens_in_text(raw, display_path=MODEL.name, suffix=".sysml") == []
    assert check_prose_clarity.check_text(raw, path=MODEL.relative_to(ROOT).as_posix(), suffix=".sysml") == []
    assert check_prose_clarity.check_text(
        GUIDE.read_text(encoding="utf-8"), path=GUIDE.relative_to(ROOT).as_posix(), suffix=".md"
    ) == []
    assert not PAST_BEHAVIOR.findall(raw), f"past behavior: {PAST_BEHAVIOR.findall(raw)}"
    assert not APPROVAL.findall(raw), f"approval claim: {APPROVAL.findall(raw)}"
    assert not DATED.findall(raw), f"dated word: {DATED.findall(raw)}"
    assert not CLAUSE_NUMBER.findall(raw), f"clause number: {CLAUSE_NUMBER.findall(raw)}"
    assert not NUMBER_WITH_UNIT.findall(raw), f"number with unit: {NUMBER_WITH_UNIT.findall(raw)}"

    # Global uniqueness of package-level declarations
    kinds = r"(?:requirement|part|occurrence|item|connection|dependency|concern|view)"
    declared = set(re.findall(rf"(?m)^  {kinds}\s+(?:<'[^']*'>\s*)?(\w+)", code))
    assert len(declared) >= 55
    anywhere = re.compile(rf"(?m)^\s*{kinds}\s+(?:<'[^']*'>\s*)?(\w+)")
    taken: dict[str, list[str]] = {}
    for root in MODEL_ROOTS:
        for path in sorted(root.rglob("*.sysml")):
            if path == MODEL:
                continue
            for name in anywhere.findall(strip_comments(path.read_text(encoding="utf-8"))):
                if name in declared:
                    taken.setdefault(name, []).append(path.name)
    assert not taken, f"declaration collision with another package: {taken}"


def test_guide_documents_phase_four_needs_and_reviews() -> None:
    guide = GUIDE.read_text(encoding="utf-8")
    assert f"]({GUIDE_MODEL_LINK})" in guide
    assert guide.count("## Stakeholder needs (Phase 4)") == 1
    sec = " ".join(guide.split("## Stakeholder needs (Phase 4)", 1)[1].split("\n## ", 1)[0].split())
    for short_id, name in [(spec[0], need_name) for need_name, spec in NEEDS.items()]:
        assert f"`{short_id}` (`{name}`)" in sec, (short_id, name)
    for plan_id, _plan_name, _cases in VALIDATION.values():
        assert f"`{plan_id}`" in sec, plan_id
    for concern in REVIEWED_CONCERNS:
        assert f"`{concern}`" in sec, concern
    for phrase in (
        "`oddMonitoringNeedsView`",
        "`oddMonitoringNeedValidationView`",
        "`oddMonitoringNeedsConcern`",
        "No hardware sensor, on-road, safety, SOTIF, compliance or product-line admission claim is made.",
    ):
        assert phrase in sec, phrase
    assert "tests/test_odd_monitoring_needs_requirements.py" in guide
