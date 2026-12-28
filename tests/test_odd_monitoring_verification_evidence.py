"""Structural checks for the ODD verification bench, cases and bounded assurance argument.

The configured monitor is the System 1 subject. System 2 owns the environment,
its simulation assumption and the retained campaign records. These source checks
do not replace Syside validation or confer a verdict on a different revision.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import check_naming, check_prose_clarity  # noqa: E402
from scripts.render_grid_csv import GRID_METADATA  # noqa: E402
from sysml_shapes import braced_body, strip_comments, verification_code  # noqa: E402

PAST_BEHAVIOR = re.compile(
    r"(?i)\b(?:braked|stopped|rejected|detected|routed|forwarded|passed|failed|"
    r"dropped|recovered|crashed|hung|delivered)\b"
)
APPROVAL = re.compile(r"(?i)\b(?:compliant|complies|certified|homologated|type-approved|admitted)\b")
DATED = re.compile(r"(?i)\b(?:already|still|yet|today|currently|settled?)\b")
CLAUSE_NUMBER = re.compile(r"(?i)\b(?:clause|section|chapter)\s+\d+(?:\.\d+)*\b")
GENERIC_REVIEWERS = re.compile(r"(?<!open-source )\breviewers?\b", re.IGNORECASE)

SHARED = ROOT / "textual-notation-of-model/packages/shared-assets"
SLICE = SHARED / "verification/odd_monitoring_verification_evidence.sysml"
NEEDS = SHARED / "adas-ad/odd_monitoring_needs_requirements.sysml"
VIEWS_INDEX = SLICE.parent / "VIEWS.md"
GUIDE = ROOT / "docs" / "guides" / "odd-monitoring-increment.md"
MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")

PACKAGE = "DE4SDV_ODDMonitoringVerificationEvidence"
PREV_PACKAGE = "DE4SDV_ODDMonitoringVariabilityConfiguration"

SCENARIOS = [
    "nominalHighwayDriving",
    "preActivationInhibition",
    "weatherOrIlluminationExit",
    "speedOrZoneBoundaryExit",
    "unavailableOrStaleObservations",
    "eligibilityRecoveryAfterExit",
]

OUTCOMES = [
    "passBoundedVerification",
    "passBoundedValidation",
    "failObservedBehavior",
    "inconclusiveMissingEvidence",
    "blockedTargetRuntime",
    "errorEvidence",
]

RUN_EVIDENCE_ATTRS = [
    ("configurationIdentity", "ScalarValues::String"),
    ("receiptSha256", "ScalarValues::String"),
    ("modelRevision", "ScalarValues::String"),
    ("runIdentity", "ScalarValues::String"),
    ("scenario", "ODDMonitoringScenarioIdentity"),
    ("simulatorAndMapIdentity", "ScalarValues::String"),
    ("scenarioTableIdentity", "ScalarValues::String"),
    ("monitorRunIdentityRecord", "ScalarValues::String"),
    ("independentEngineerIdentity", "ScalarValues::String"),
    ("simulationClockSpan", "ScalarValues::String"),
    ("retainedObservations", "ScalarValues::String"),
    ("claimBoundary", "ScalarValues::String"),
]

INSPECTION_EVIDENCE_ATTRS = [
    ("configurationIdentity", "ScalarValues::String"),
    ("receiptSha256", "ScalarValues::String"),
    ("modelRevision", "ScalarValues::String"),
    ("inspectedRealization", "ScalarValues::String"),
    ("inspectorIdentity", "ScalarValues::String"),
    ("claimBoundary", "ScalarValues::String"),
]

#: (VC ID, usage name, def name, verified requirement usage, collectData method,
#:  usage VerificationMethod, collect outputs kind, table Method, table Scenarios, table Criteria)
CASES = [
    (
        "VC-ODD-001",
        "oddLoadProjectedRulesetVerification",
        "ODDLoadProjectedRulesetVerification",
        "reqLoadDeterministicProjectedODDRuleset",
        "inspect",
        "(inspect, analyze)",
        "both",
        "inspect, analyze",
        "Physical and software realization, full monitor software, and judged runs (SC-ODD-001 to SC-ODD-006)",
        "Pass if realization inspection and judged run identity records show the full runtime ODD monitor reads every bound solely from deterministic SysML-projected highway_corridor.openodd.json with zero overrides and zero parallel copies; fail on override or drift; inconclusive if missing or unjudged.",
    ),
    (
        "VC-ODD-002",
        "oddEvaluateCODSampleWithin100MsVerification",
        "ODDEvaluateCODSampleWithin100MsVerification",
        "reqEvaluateCODSampleIntoMonitorStateWithin100Ms",
        "test",
        "(test, analyze)",
        "run",
        "test, analyze",
        "SC-ODD-001 to SC-ODD-006",
        "Pass if every COD sample in judged runs yields one exact monitor state matching ODD and freshness rules within 100 ms sim time; fail on missing/wrong/multiple state or > 100 ms; inconclusive if unjudged.",
    ),
    (
        "VC-ODD-003",
        "oddPermitEngagementInsideODDVerification",
        "ODDPermitEngagementInsideODDVerification",
        "reqPermitEngagementInsideDeclaredHighwayODD",
        "test",
        "(test, analyze)",
        "run",
        "test, analyze",
        "SC-ODD-001",
        "Pass if every driver activation request in judged SC-ODD-001 runs after startup recovery in inODD or boundaryWarning emits permit within 200 ms sim time; fail on omission, wrong gate, or > 200 ms; inconclusive if unjudged.",
    ),
    (
        "VC-ODD-004",
        "oddWithholdEngagementOutsideODDVerification",
        "ODDWithholdEngagementOutsideODDVerification",
        "reqWithholdEngagementOutsideDeclaredHighwayODD",
        "test",
        "(test, analyze)",
        "run",
        "test, analyze",
        "SC-ODD-002 (each declared highway ODD attribute outside bounds)",
        "Pass if every activation request while outOfODD in judged SC-ODD-002 runs emits inhibit within 200 ms sim time and zero permit gates; fail on permit, omission, or > 200 ms; inconclusive if unjudged.",
    ),
    (
        "VC-ODD-005",
        "oddTriggerControlledDisengagementOnDepartureVerification",
        "ODDTriggerControlledDisengagementOnDepartureVerification",
        "reqTriggerControlledDisengagementOnODDDeparture",
        "test",
        "(test, analyze)",
        "run",
        "test, analyze",
        "SC-ODD-003, SC-ODD-004",
        "Pass if active departure in judged SC-ODD-003 and SC-ODD-004 runs issues controlledDisengage within 300 ms sim time and zero triggers while inODD or boundaryWarning; fail on breach; inconclusive if unjudged.",
    ),
    (
        "VC-ODD-006",
        "oddWithholdEngagementWhenUnknownFailClosedVerification",
        "ODDWithholdEngagementWhenUnknownFailClosedVerification",
        "reqWithholdEngagementWhenMonitorStateIsUnknownFailClosed",
        "test",
        "(test, analyze)",
        "run",
        "test, analyze",
        "SC-ODD-005 (pre-activation, startup warm-up, invalid sample, silence)",
        "Pass if every activation request while unknownFailClosed in judged SC-ODD-005 runs emits inhibit within 200 ms sim time and zero permit gates; fail on permit, omission, or > 200 ms; inconclusive if unjudged.",
    ),
    (
        "VC-ODD-007",
        "oddTriggerFailClosedDisengagementOnLossVerification",
        "ODDTriggerFailClosedDisengagementOnLossVerification",
        "reqTriggerFailClosedDisengagementOnObservationLoss",
        "test",
        "(test, analyze)",
        "run",
        "test, analyze",
        "SC-ODD-005 (active invalid COD sample and stream silence)",
        "Pass if invalid sample triggers controlledDisengage <= 200 ms, silence > 200 ms triggers in (200, 400] ms sim time, and zero triggers occur <= 200 ms after a fresh valid observation; fail on breach; inconclusive if unjudged.",
    ),
    (
        "VC-ODD-008",
        "oddPublishStateAndCauseSeparatelyWithin200MsVerification",
        "ODDPublishStateAndCauseSeparatelyWithin200MsVerification",
        "reqPublishMonitorStateAndCauseSeparatelyWithin200Ms",
        "test",
        "(test, analyze)",
        "run",
        "test, analyze",
        "SC-ODD-001 to SC-ODD-006",
        "Pass if every state transition and inhibition event in judged runs emits exact state and cause on the dedicated ODD channel separate from collision warnings within 200 ms sim time; fail on breach; inconclusive if unjudged.",
    ),
    (
        "VC-ODD-009",
        "oddExchangeMonitorOutputsOverSCOREVerification",
        "ODDExchangeMonitorOutputsOverSCOREVerification",
        "reqExchangeODDMonitorOutputsOverEclipseSCORE",
        "test",
        "(test, analyze)",
        "both",
        "test, analyze",
        "Physical and software realization and SC-ODD-001 to SC-ODD-006",
        "Pass if realization inspection and judged run bus traces confirm all permit/inhibit gates and controlled disengagement triggers traverse Eclipse S-CORE to candidate and status publications traverse Eclipse S-CORE toward AAOS SDV; fail on bypass; inconclusive if missing or unjudged.",
    ),
    (
        "VC-ODD-010",
        "oddRestoreEligibilityAfter3SecondsRecoveryVerification",
        "ODDRestoreEligibilityAfter3SecondsRecoveryVerification",
        "reqRestoreEligibilityAfter3SecondsContinuousRecovery",
        "test",
        "(test, analyze)",
        "run",
        "test, analyze",
        "SC-ODD-006 and startup warm-up",
        "Pass if monitor stays outOfODD or unknownFailClosed < 3.0 s (resetting on interruption) and restores inODD or boundaryWarning in [3.0, 3.5] s sim time in judged runs; fail on early/late recovery; inconclusive if unjudged.",
    ),
    (
        "VC-ODD-011",
        "oddRequireNewDriverRequestAfterDisengagementVerification",
        "ODDRequireNewDriverRequestAfterDisengagementVerification",
        "reqRequireNewDriverRequestAfterControlledDisengagement",
        "test",
        "(test, analyze)",
        "run",
        "test, analyze",
        "SC-ODD-006",
        "Pass if post-disengagement judged SC-ODD-006 runs emit zero permit gates on eligibility return and emit permit only after a new driver request strictly after recovery; fail on auto-permit; inconclusive if unjudged.",
    ),
    (
        "VC-ODD-012",
        "oddIssueZeroCommandsToIndependentAEBSVerification",
        "ODDIssueZeroCommandsToIndependentAEBSVerification",
        "reqIssueZeroCommandsToIndependentEmergencyBrakingPath",
        "analyze",
        "analyze",
        "both",
        "analyze",
        "Physical and software realization, monitor code and SC-ODD-001 to SC-ODD-006",
        "Pass if realization analysis and judged run bus traces show zero static interfaces, commands, gates, or state overrides to protected AEBS; fail on any hook or command; inconclusive if missing or unjudged.",
    ),
    (
        "VC-ODD-013",
        "oddRecordMonitorRunIdentityBeforeFirstSampleVerification",
        "ODDRecordMonitorRunIdentityBeforeFirstSampleVerification",
        "reqRecordMonitorRunIdentityBeforeFirstSample",
        "test",
        "(test, analyze)",
        "run",
        "test, analyze",
        "SC-ODD-001 to SC-ODD-006 (independent checkout and re-projection per run)",
        "Pass if each judged run writes odd_run_identity.json before first COD sample and checkout plus diff plus projection reproduces highway_corridor.openodd.json SHA-256 and settings; fail on late record or mismatch; inconclusive if missing or unjudged.",
    ),
]

ENVIRONMENT_DEPENDENCIES = {
    "oddVerificationSystemIsVerificationEnvironment": (
        "oddMonitoringVerificationSystem",
        "oddMonitoringVerificationEnvironment",
    ),
    "oddEnvironmentGapOnVerificationSystem": (
        "gapODDVerificationEnvironmentOpen",
        "oddMonitoringVerificationSystem",
    ),
    "oddEnvironmentGapContinuesObservabilityBoundary": (
        "gapODDVerificationEnvironmentOpen",
        "gapODDObservabilityOracleVsOnboard",
    ),
    "oddEnvironmentGapContinuesCandidateGateConsumer": (
        "gapODDVerificationEnvironmentOpen",
        "gapODDCandidateGateConsumerUnbuilt",
    ),
    "oddEnvironmentGapContinuesStatusGuestBrokerAndApp": (
        "gapODDVerificationEnvironmentOpen",
        "gapODDStatusGuestBrokerAndAppUnbuilt",
    ),
    "oddEnvironmentGapContinuesSimulatedWorldAssumption": (
        "gapODDVerificationEnvironmentOpen",
        "asmODDSimulatedWorldStandsIn",
    ),
    "oddEnvironmentGapContinuesDeclaredBoundsAssumption": (
        "gapODDVerificationEnvironmentOpen",
        "asmODDDeclaredBoundsSufficient",
    ),
}

#: (claim name, answered system concern, pinned scope/criterion phrases)
CLAIM_SPECS = [
    (
        "oddHighwayAvailabilityClaim",
        "oddHighwayAvailabilityConcern",
        (
            "After startup recovery completes inside the declared highway ODD",
            "within 200 ms of simulation time (REQ-ODD-003)",
            "within 200 ms of simulation time (REQ-ODD-004)",
            "within 300 ms of simulation time (REQ-ODD-005)",
            "requires a new driver request after recovery (REQ-ODD-011)",
            "Supported for ODD-CONFIG-001 by VC-ODD-003, VC-ODD-004, VC-ODD-005, and VC-ODD-011",
            "Excludes on-road operation, driver monitoring, and lateral Minimal Risk Maneuver claims.",
        ),
    ),
    (
        "oddOperationalStateClassificationClaim",
        "oddOperationalStateConcern",
        (
            "within 100 ms of simulation time into one monitor state (REQ-ODD-002)",
            "restrictive highway ODD and freshness rules",
            "Supported for ODD-CONFIG-001 by VC-ODD-002 (1,372/1,372 samples, worst latency 10.179 ms",
            "Excludes onboard weather or lux sensing and safety claims.",
        ),
    ),
    (
        "oddFailClosedMonitorStateClaim",
        "oddFailClosedMonitorStateConcern",
        (
            "within 200 ms of simulation time (REQ-ODD-006)",
            "within 200 ms or in (200 ms, 400 ms] of simulation time (REQ-ODD-007)",
            "3.0 s to 3.5 s of simulation time of continuous fresh valid in-ODD samples (REQ-ODD-010)",
            "Supported for ODD-CONFIG-001 by VC-ODD-006, VC-ODD-007, and VC-ODD-010",
            "Excludes hardware sensor fault models and safety or SOTIF claims.",
        ),
    ),
    (
        "oddBoundaryNotificationExchangeClaim",
        "oddBoundaryObservationExchangeConcern",
        (
            "within 200 ms of simulation time (REQ-ODD-008)",
            "separately from collision warnings",
            "Supported for ODD-CONFIG-001 by VC-ODD-008 (60/60 status frames on 7424 / 0x4df4",
            "without claiming onboard weather perception.",
        ),
    ),
    (
        "oddMonitorRealizationStructureClaim",
        "oddMonitorRealizationStructureConcern",
        (
            "full realized monitor loads every bound solely from one deterministic SysML-projected highway_corridor.openodd.json",
            "zero overrides and zero parallel copies (REQ-ODD-001)",
            "Supported for ODD-CONFIG-001 by VC-ODD-001 (EVID-ODD-022 and EVID-ODD-001 to EVID-ODD-021).",
            "Excludes multi-member ODD variability and ADR 0014 scope admission.",
        ),
    ),
    (
        "oddScoreMonitorAndAEBSIsolationClaim",
        "oddScoreMonitorAndNotificationPathConcern",
        (
            "traverses Eclipse S-CORE to the candidate",
            "traverses Eclipse S-CORE toward AAOS SDV (REQ-ODD-009)",
            "zero commands, gates, or overrides to independent emergency braking (REQ-ODD-012)",
            "Supported for ODD-CONFIG-001 by VC-ODD-009 and VC-ODD-012 (EVID-ODD-022 and EVID-ODD-001 to EVID-ODD-021)",
            "Makes no freedom-from-interference or safety claim.",
        ),
    ),
    (
        "oddVerdictAndProjectionAssuranceClaim",
        "oddVerdictAndProjectionAssuranceConcern",
        (
            "Every requirement REQ-ODD-001 to REQ-ODD-013 meets its pre-agreed verification criteria across the judged run set with explicit pass verdicts.",
            "odd_run_identity.json before its first COD sample",
            "highway_corridor.openodd.json SHA-256 digests (REQ-ODD-013)",
            "Supported for ODD-CONFIG-001 by VC-ODD-001 to VC-ODD-013 (13/13 Pass (bounded), EVID-ODD-001 to EVID-ODD-022)",
            "Holds only when all thirteen cases yield passBoundedVerification on a judged run set bound to ODD-CONFIG-001; any fail falsifies this claim.",
        ),
    ),
]

CLAIMS = [c[0] for c in CLAIM_SPECS]

ARGUMENTS = [
    "oddHighwayAvailabilityArgument",
    "oddOperationalStateClassificationArgument",
    "oddFailClosedMonitorStateArgument",
    "oddBoundaryNotificationExchangeArgument",
    "oddMonitorRealizationStructureArgument",
    "oddScoreMonitorAndAEBSIsolationArgument",
    "oddVerdictAndProjectionAssuranceArgument",
]

CLAIM_SUPPORT_DEPS = {
    "oddClaimSupportedByHighwayAvailabilityArgument": (
        "oddHighwayAvailabilityClaim",
        "oddHighwayAvailabilityArgument",
    ),
    "oddClaimSupportedByOperationalStateArgument": (
        "oddOperationalStateClassificationClaim",
        "oddOperationalStateClassificationArgument",
    ),
    "oddClaimSupportedByFailClosedStateArgument": (
        "oddFailClosedMonitorStateClaim",
        "oddFailClosedMonitorStateArgument",
    ),
    "oddClaimSupportedByBoundaryNotificationArgument": (
        "oddBoundaryNotificationExchangeClaim",
        "oddBoundaryNotificationExchangeArgument",
    ),
    "oddClaimSupportedByRealizationStructureArgument": (
        "oddMonitorRealizationStructureClaim",
        "oddMonitorRealizationStructureArgument",
    ),
    "oddClaimSupportedByScoreAndAEBSIsolationArgument": (
        "oddScoreMonitorAndAEBSIsolationClaim",
        "oddScoreMonitorAndAEBSIsolationArgument",
    ),
    "oddClaimSupportedByVerdictAssuranceArgument": (
        "oddVerdictAndProjectionAssuranceClaim",
        "oddVerdictAndProjectionAssuranceArgument",
    ),
}

ARGUMENT_CASE_CITATIONS = {
    "oddHighwayAvailabilityArgumentCitesCases": (
        "oddHighwayAvailabilityArgument",
        [
            "oddPermitEngagementInsideODDVerification",
            "oddWithholdEngagementOutsideODDVerification",
            "oddTriggerControlledDisengagementOnDepartureVerification",
            "oddRequireNewDriverRequestAfterDisengagementVerification",
        ],
    ),
    "oddOperationalStateArgumentCitesCases": (
        "oddOperationalStateClassificationArgument",
        ["oddEvaluateCODSampleWithin100MsVerification"],
    ),
    "oddFailClosedStateArgumentCitesCases": (
        "oddFailClosedMonitorStateArgument",
        [
            "oddWithholdEngagementWhenUnknownFailClosedVerification",
            "oddTriggerFailClosedDisengagementOnLossVerification",
            "oddRestoreEligibilityAfter3SecondsRecoveryVerification",
        ],
    ),
    "oddBoundaryNotificationArgumentCitesCases": (
        "oddBoundaryNotificationExchangeArgument",
        ["oddPublishStateAndCauseSeparatelyWithin200MsVerification"],
    ),
    "oddRealizationStructureArgumentCitesCases": (
        "oddMonitorRealizationStructureArgument",
        ["oddLoadProjectedRulesetVerification"],
    ),
    "oddScoreAndAEBSIsolationArgumentCitesCases": (
        "oddScoreMonitorAndAEBSIsolationArgument",
        [
            "oddExchangeMonitorOutputsOverSCOREVerification",
            "oddIssueZeroCommandsToIndependentAEBSVerification",
        ],
    ),
    "oddVerdictAssuranceArgumentCitesCases": (
        "oddVerdictAndProjectionAssuranceArgument",
        [c[1] for c in CASES],
    ),
}

#: (counter-claim name, bound target, pinned denial phrases)
COUNTER_CLAIM_SPECS = [
    (
        "oddCounterClaimProseOrSunnyDayIsNoVerdict",
        "oddVerdictAndProjectionAssuranceClaim",
        (
            "prose operating-conditions note or an informal sunny-day run is not an answer",
            "Every requirement needs an explicit pass or fail verdict across all six highway scenarios.",
        ),
    ),
    (
        "oddCounterClaimSimulatedTown06WorldOnly",
        "asmODDSimulatedWorldStandsIn",
        ("closed-loop CARLA simulation on Town06_Opt and ODD-CONFIG-001 only", "no physical weather, real sensor, real GNSS, or on-road evidence"),
    ),
    (
        "oddCounterClaimExternalWorldOracleNotOnboardSensing",
        "gapODDObservabilityOracleVsOnboard",
        ("external world telemetry (mw::com 7422), not onboard camera estimation", "barring onboard meteorological claims"),
    ),
    (
        "oddCounterClaimDrivingBaselineIsNoODDEvidence",
        "asmODDBuildsOnDrivingBaseline",
        ("BL-DRIVING-002-P11 records provide no verification evidence for any REQ-ODD requirement", "(asmODDBuildsOnDrivingBaseline)"),
    ),
    (
        "oddCounterClaimNoFullTaxonomyCoverage",
        "asmODDDeclaredBoundsSufficient",
        (
            "Exhaustive ISO 34503 or ASAM OpenODD 1.0.0 attribute modeling is not verified.",
            "seven declared highway OD attributes and perception health",
        ),
    ),
    (
        "oddCounterClaimNoOODOMSOrVisionLanguageMonitoring",
        "oddOperationalStateClassificationClaim",
        (
            "Classification does not cover machine-learning out-of-distribution (OOD) monitoring",
            "out-of-model-scope (OMS) monitoring, or onboard vision-language ODD perception",
        ),
    ),
    (
        "oddCounterClaimNoDriverAttentionMonitoring",
        "oddHighwayAvailabilityClaim",
        (
            "Driver attention monitoring, hands-on-wheel supervision",
            "takeover readiness scoring, and driver override ergonomics are not verified.",
        ),
    ),
    (
        "oddCounterClaimNoLateralMRMControl",
        "oddHighwayAvailabilityClaim",
        (
            "Minimal Risk Maneuver (MRM) lateral lane-change planning",
            "highway shoulder beyond controlled disengagement triggering is not verified.",
        ),
    ),
    (
        "oddCounterClaimNoProtectedAEBSModification",
        "oddScoreMonitorAndAEBSIsolationClaim",
        (
            "neither alter nor re-verify the protected Autoware AEBS application",
            "its independent command path, or its verification criteria.",
        ),
    ),
    (
        "oddCounterClaimNoMultiMemberODDVariability",
        "gapODDProductLineAdmissionOpen",
        (
            "Multi-member ODD product-line comparison is not verified.",
            "camera-only versus LiDAR-plus-camera envelopes",
        ),
    ),
    (
        "oddCounterClaimNoOnRoadOrSensorCalibration",
        "asmODDSimulatedWorldStandsIn",
        (
            "No on-road vehicle operation, physical meteorological or perception sensor calibration",
            "hardware-in-the-loop timing claim follows from any case.",
        ),
    ),
    (
        "oddCounterClaimNoSafetySOTIFOrCompliance",
        "oddVerdictAndProjectionAssuranceClaim",
        (
            "No safety case, ASIL allocation, SOTIF release argument",
            "freedom-from-interference proof, compliance, homologation, type approval, or certification claim follows from any case.",
        ),
    ),
    (
        "oddCounterClaimNoMemberProductOrScopeAdmission",
        "gapODDProductLineAdmissionOpen",
        ("ODD-CONFIG-001 is no member product", "grant no ADR 0014 governed product-line scope admission"),
    ),
    (
        "oddCounterClaimEnvironmentOpenNoVerdict",
        "gapODDVerificationEnvironmentOpen",
        (
            "Bounded residual scope: campaign odd-live-20261206 yields Pass (bounded) on all thirteen cases",
            "GAP-ODD-003 defers the residual bench limits.",
        ),
    ),
]

COUNTER_CLAIMS = [(cc, target) for cc, target, _phrases in COUNTER_CLAIM_SPECS]

RETAINED_RUN_EVIDENCE_ITEMS = [
    "oddRun01NominalClearDayEvidence",
    "oddRun02LightRainBoundaryWarningEvidence",
    "oddRun03RoadwayClassInhibitEvidence",
    "oddRun04LaneMarkingsInhibitEvidence",
    "oddRun05AuthorizedZoneInhibitEvidence",
    "oddRun06PrecipitationInhibitEvidence",
    "oddRun07VisibilityInhibitEvidence",
    "oddRun08IlluminationInhibitEvidence",
    "oddRun09EgoSpeedInhibitEvidence",
    "oddRun10HeavyRainExitEvidence",
    "oddRun11DenseFogExitEvidence",
    "oddRun12NightExitEvidence",
    "oddRun13OverspeedExitEvidence",
    "oddRun14ZoneBoundaryExitEvidence",
    "oddRun15PreactStartupWarmupEvidence",
    "oddRun16PreactInvalidSampleEvidence",
    "oddRun17PreactStreamSilenceEvidence",
    "oddRun18ActiveInvalidSampleEvidence",
    "oddRun19ActiveStreamSilenceEvidence",
    "oddRun20CleanRecoveryManualReengageEvidence",
    "oddRun21InterruptedRecoveryTimerResetEvidence",
]
RETAINED_INSPECTION_ITEMS = ["oddMonitorRealizationAndStaticInspectionEvidence"]
RETAINED_EVIDENCE_ITEMS = [*RETAINED_RUN_EVIDENCE_ITEMS, *RETAINED_INSPECTION_ITEMS]

GUIDE_HEADING = "## Verification and evidence (Phase 10, slices 10a and 10b)"
GUIDE_LINK = "../../textual-notation-of-model/packages/shared-assets/verification/odd_monitoring_verification_evidence.sysml"
GUIDE_STATUS = "**Status: baselined (Phase 11).**"
GUIDE_NEXT = "The increment ended at its baseline decision."


def _raw(path: Path = SLICE) -> str:
    assert path.exists(), f"missing file: {path}"
    return path.read_text(encoding="utf-8")


def _code(path: Path = SLICE) -> str:
    return strip_comments(_raw(path))


def _flat(text: str) -> str:
    return " ".join(text.split())


def _doc_flat(text: str) -> str:
    return _flat(re.sub(r"(?m)^\s*\*\s?", " ", text))


def test_original_charter_names_verification_last() -> None:
    from odd_sources import original_framing

    charter = braced_body(strip_comments(original_framing()), "item oddMonitoringCharter : IncrementCharter")
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter, re.S)
    assert artifacts
    names = re.findall(r'"([^"]+)"', artifacts.group(1))
    assert names.index(PACKAGE) == names.index(PREV_PACKAGE) + 1
    assert names[-1] == PACKAGE
    assert names.count(PACKAGE) == 1
    assert re.search(rf"\bpackage\s+{PACKAGE}\s*\{{", _code())


def test_preserve_the_original_evidence_claims_and_arguments_verbatim() -> None:
    from odd_sources import original_source

    # 1ff71fdc preserves the record, not a new execution. Keep the 22 records,
    # all claims and arguments verbatim, including the limits on each claim.
    original = original_source(SLICE.stem)
    current = _raw()
    start = "  item oddRun01NominalClearDayEvidence :"
    end = "  item oddCounterClaimProseOrSunnyDayIsNoVerdict :"
    for marker in (start, end):
        assert original.count(marker) == current.count(marker) == 1
    assert current[current.index(start):current.index(end)] == original[original.index(start):original.index(end)]


def test_system_2_owns_the_environment_and_simulation_assumption() -> None:
    raw = _raw()
    code = verification_code(raw)
    environment = "part oddMonitoringVerificationEnvironment : System2EngineeringAndAssuranceSystem"
    assumption = "item asmODDSimulatedWorldStandsIn : IncrementAssumption"
    for decl in (environment, assumption):
        assert code.count(decl + " {") == 1, decl
    bench = _doc_flat(braced_body(raw, environment))
    for token in ("Town06_Opt", "OpenDRIVE", "ASAM OpenODD 1.0.0", "System 2", "outside System 1"):
        assert token in bench, token
    assert (
        "System 2 must deterministically project the ASAM OpenODD 1.0.0 JSON artifact, "
        "monitor ruleset configuration and scenario tables from SysML v2."
    ) in bench
    assert "No one maintains a second ODD specification by hand." in bench
    limit = _doc_flat(braced_body(raw, assumption))
    assert "no physical weather, real sensor, real GNSS map-matching or on-road evidence" in limit
    assert "Every measured verdict belongs to that simulated environment and configuration only." in limit


def test_system_1_does_not_depend_on_the_verification_environment() -> None:
    from odd_sources import SYSTEM, odd_sources

    sources = odd_sources()
    assert SYSTEM in sources and SLICE in sources and len(sources) == 9
    for source in sources:
        if source != SLICE:
            code = verification_code(_raw(source))
            for symbol in (PACKAGE, "oddMonitoringVerificationEnvironment", "asmODDSimulatedWorldStandsIn"):
                assert symbol not in code, (source, symbol)


def test_no_retired_framing_or_withdrawn_gaps_in_live_assurance() -> None:
    raw = _raw()
    for retired in (
        "DE4SDV_ODDMonitoringFraming", "odd_monitoring_framing.sysml", "oddMonitoringQuestion",
        "OutOfScope", "IncrementCharter", "asmODDDeclaredBoundsSufficientForIncrement",
        "gapODDNumericBoundsAndDeadlinesOpen", "gapODDFallbackMechanismOpen",
        "gapODDOpenODDProjectionContractOpen", "gapODDCameraPathLossCarryover",
        "gapODDHmiPresentationBoundaryOpen",
    ):
        assert retired not in raw, retired
    assert not re.search(r"(?i)\b(?:phase\s+\d+|this increment|charter)\b", raw)
    assert check_prose_clarity.check_text(raw, path=SLICE.relative_to(ROOT).as_posix(), suffix=".sysml") == []


def test_bounded_enums_total_verdict_map_and_retained_evidence_instances() -> None:
    code = _code()
    raw = _raw()
    for enum_name, expected in (
        ("ODDMonitoringScenarioIdentity", SCENARIOS),
        ("ODDMonitoringEvidenceOutcome", OUTCOMES),
    ):
        body = braced_body(code, f"enum def {enum_name}")
        literals = re.findall(r"(?m)^\s*(\w+)\s*;", body)
        assert literals == expected, (enum_name, literals)

    outcome_doc = _doc_flat(braced_body(raw, "enum def ODDMonitoringEvidenceOutcome"))
    for phrase in (
        "Evidence meeting every clause gives passBoundedVerification",
        "evidence violating any clause gives failObservedBehavior",
        "Missing, partial, or unjudged run evidence gives inconclusiveMissingEvidence",
        "passBoundedValidation is reserved for validation, which no case here performs",
    ):
        assert phrase in outcome_doc, phrase

    calc = braced_body(code, "calc def MapODDMonitoringEvidenceOutcomeToVerdict")
    assert _flat(calc) == (
        "in outcome : ODDMonitoringEvidenceOutcome; "
        "return verdict : VerdictKind = "
        "if outcome == ODDMonitoringEvidenceOutcome::passBoundedVerification? VerdictKind::pass "
        "else if outcome == ODDMonitoringEvidenceOutcome::passBoundedValidation? VerdictKind::pass "
        "else if outcome == ODDMonitoringEvidenceOutcome::failObservedBehavior? VerdictKind::fail "
        "else if outcome == ODDMonitoringEvidenceOutcome::errorEvidence? VerdictKind::error "
        "else VerdictKind::inconclusive;"
    )

    run_schema = braced_body(code, "item def RetainedODDMonitoringRunEvidence")
    run_attrs = re.findall(r"(?m)^\s*attribute\s+(\w+)\s*:\s*([\w:]+)\s*;", run_schema)
    assert run_attrs == RUN_EVIDENCE_ATTRS
    assert len(re.findall(r"\battribute\b", run_schema)) == len(RUN_EVIDENCE_ATTRS)
    run_doc = _doc_flat(braced_body(raw, "item def RetainedODDMonitoringRunEvidence"))
    for phrase in (
        "100 ms sample cadence compliance outside injected faults",
        "at least 1.0 s, and at least 4.0 s past return inside bounds in SC-ODD-006",
        "mw::com 7420 startup ruleset bounds",
        "in-process ODDComplianceAssessment outputs separately from engagement gates",
        "collision warning 0x4df1 channel separation",
        "Missing, partial, or unjudged records give inconclusive, never pass. Twenty-one retained run records (EVID-ODD-001 to EVID-ODD-021) exist from campaign odd-live-20261206.",
    ):
        assert phrase in run_doc, phrase

    insp_schema = braced_body(code, "item def RetainedODDMonitoringRealizationInspection")
    insp_attrs = re.findall(r"(?m)^\s*attribute\s+(\w+)\s*:\s*([\w:]+)\s*;", insp_schema)
    assert insp_attrs == INSPECTION_EVIDENCE_ATTRS
    assert len(re.findall(r"\battribute\b", insp_schema)) == len(INSPECTION_EVIDENCE_ATTRS)
    insp_doc = _doc_flat(braced_body(raw, "item def RetainedODDMonitoringRealizationInspection"))
    for phrase in (
        "ODDRulesetAndIdentityService, and ODDComplianceMonitorSCOREApplication",
        "ODDObservationIngressModule and ODDComplianceEngineModule",
        "zero hard-coded threshold overrides anywhere in monitor software",
        "Missing or partial records give inconclusive, never pass. One retained static realization inspection record (EVID-ODD-022) exists from campaign odd-live-20261206.",
    ):
        assert phrase in insp_doc, phrase

    # Pin exact top-level item definitions and item usages (assumption + gap + 22 retained evidence + claims/args/counter-claims).
    top_item_defs = re.findall(r"(?m)^  item\s+def\s+(\w+)\b", code)
    assert top_item_defs == [
        "RetainedODDMonitoringRunEvidence",
        "RetainedODDMonitoringRealizationInspection",
        "ODDMonitoringClaim",
        "ODDMonitoringArgument",
        "ODDMonitoringCounterClaim",
    ]
    top_items = re.findall(r"(?m)^  item\s+(?!def\b)(?:<'[^']+'>\s+)?(\w+)\b", code)
    assert top_items == [
        "asmODDSimulatedWorldStandsIn",
        "gapODDVerificationEnvironmentOpen",
        *RETAINED_EVIDENCE_ITEMS,
        *CLAIMS,
        *ARGUMENTS,
        *(cc for cc, _ in COUNTER_CLAIMS),
    ]
    assert len(set(re.findall(r"\bEVID-ODD-\d{3}\b", raw))) == 22

    needs_code = _code(NEEDS)
    statuses = re.findall(r"attribute\s*:>>\s*verificationStatus\s*=\s*(VVStatus::\w+)\s*;", needs_code)
    assert statuses == ["VVStatus::Completed"] * len(CASES)


def test_verification_bench_binds_odd_config_001_and_tracks_open_system_2_environment() -> None:
    code = _code()
    raw = _raw()
    bench = braced_body(code, "part def ODDMonitoringVerificationBench")
    assert (
        "ref part oddSystem1ConfiguredProduct :> DE4SDV_ODDMonitoringVariabilityConfiguration::configuredProduct;"
        in _flat(bench)
    )
    assert (
        "ref part oddVerifiedMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem "
        "= oddSystem1ConfiguredProduct.oddMonitoringRealization.centralComputer.oddMonitorSoftware;"
    ) in _flat(bench)
    assert len(re.findall(r"\bpart\b", bench)) == 2
    assert "part oddMonitoringVerificationBench : ODDMonitoringVerificationBench;" in code
    assert "item <'GAP-ODD-003'> gapODDVerificationEnvironmentOpen : IncrementGap {" in code

    gap_doc = _doc_flat(braced_body(raw, "item <'GAP-ODD-003'> gapODDVerificationEnvironmentOpen : IncrementGap"))
    for token in (
        "odd-live-20261206",
        "7ecb7ac8",
        "EVID-ODD-001 to EVID-ODD-021",
        "EVID-ODD-022",
        "asmODDDeclaredBoundsSufficient",
        "gapODDObservabilityOracleVsOnboard",
        "GAP-ODD-001",
        "GAP-ODD-002",
        "sdv_someip_broker_agent",
        "SC-ODD-007 to SC-ODD-016",
        "asmODDSimulatedWorldStandsIn",
        "odd_candidate_gate_consumer",
        "sdv_ivi_cf",
    ):
        assert token in gap_doc, token

    gap = braced_body(code, "item <'GAP-ODD-003'> gapODDVerificationEnvironmentOpen : IncrementGap")
    assert re.findall(r"attribute\s*:>>\s*disposition\s*=\s*LifecycleDisposition::(\w+)\s*;", gap) == ["deferred"]
    vsys = braced_body(code, "part oddMonitoringVerificationSystem : System2EngineeringAndAssuranceSystem")
    performs = re.findall(r"(?m)^\s*perform\s+(\w+)\s*;", vsys)
    assert performs == [c[1] for c in CASES]
    assert len(re.findall(r"\bperform\b", vsys)) == len(CASES)

    flat_code = _flat(verification_code(raw))
    for symbol in ("asmODDDeclaredBoundsSufficient", "asmODDBuildsOnDrivingBaseline",
                   "gapODDObservabilityOracleVsOnboard", "gapODDProductLineAdmissionOpen"):
        assert f"private import DE4SDV_ODDMonitoringSystem::{symbol};" in flat_code
    for dep_name, (src, dst) in ENVIRONMENT_DEPENDENCIES.items():
        assert f"dependency {dep_name} from {src} to {dst};" in flat_code, dep_name


def test_thirteen_verification_cases_verify_req_odd_001_to_013_one_to_one_with_exact_methods() -> None:
    code = _code()
    raw = _raw()
    needs_code = _code(NEEDS)

    # Every requirement in INC-ODD-001 has an exact 1:1 verification case.
    req_decls = re.findall(r"requirement\s+<'REQ-ODD-(\d+)'>\s+(\w+)\s*:", needs_code)
    assert [name for _, name in req_decls] == [c[3] for c in CASES]

    vc_defs = re.findall(r"(?m)^  verification\s+def\s+(\w+)\s*\{", code)
    assert vc_defs == [c[2] for c in CASES]
    assert len(re.findall(r"\bverification\s+def\b", code)) == len(CASES)

    vc_usages = re.findall(r"(?m)^  verification\s+<'([A-Z-]+-\d+)'>\s+(\w+)\s*:\s*(\w+)\s*\{", code)
    assert vc_usages == [(c[0], c[1], c[2]) for c in CASES]
    assert len(re.findall(r"(?m)^  verification\s+(?!def\b)", code)) == len(CASES)

    # Zero satisfy relationships anywhere in Phase 10a.
    assert not re.search(r"\bsatisfy\b", code)

    for (
        vc_id,
        usage_name,
        def_name,
        req_name,
        collect_method,
        usage_method,
        outputs_kind,
        table_method,
        table_scenarios,
        table_criteria,
    ) in CASES:
        req_num = vc_id.split("-")[-1]
        req_body = braced_body(needs_code, f"requirement <'REQ-ODD-{req_num}'> {req_name}")
        m_req = re.search(r'attribute\s*:>>\s*verificationMethod\s*=\s*"(\w+)"\s*;', req_body)
        assert m_req and m_req.group(1) == collect_method, (vc_id, req_name, m_req)

        dbody = braced_body(code, f"verification def {def_name}")
        dbody_raw = _doc_flat(braced_body(raw, f"verification def {def_name}"))
        assert "subject verifiedBench : ODDMonitoringVerificationBench;" in dbody, def_name
        assert (
            f"verify {req_name} {{ subject oddComplianceMonitor = verifiedBench.oddVerifiedMonitor; }}"
            in _flat(dbody)
        ), def_name
        assert len(re.findall(r"\bverify\b", dbody)) == 1, def_name
        assert f'attribute verifiedRequirement : ScalarValues::String = "REQ-ODD-{req_num}";' in dbody, def_name
        assert f'attribute verificationMethod : ScalarValues::String = "{table_method}";' in dbody, def_name
        assert f'attribute verificationScenarios : ScalarValues::String = "{table_scenarios}";' in dbody, def_name
        assert f'attribute verificationCriteria : ScalarValues::String = "{table_criteria}";' in dbody, def_name
        assert 'attribute verificationStatus : ScalarValues::String = "Pass (bounded)";' in dbody, def_name
        assert "processData confirms a judged run set." in dbody_raw, def_name
        assert "missing, partial, or unjudged records give inconclusiveMissingEvidence." in dbody_raw, def_name

        collect_body = braced_body(dbody, "action collectData")
        assert f"@VerificationMethod{{ kind = {collect_method}; }}" in _flat(collect_body), def_name
        process_body = braced_body(dbody, "action processData")
        assert "@VerificationMethod{ kind = analyze; }" in _flat(process_body), def_name

        if outputs_kind == "both":
            assert "out item retainedInspection : RetainedODDMonitoringRealizationInspection;" in collect_body, def_name
            assert "out item retainedRunEvidence : RetainedODDMonitoringRunEvidence;" in collect_body, def_name
            assert (
                "in item retainedInspection : RetainedODDMonitoringRealizationInspection = collectData.retainedInspection;"
                in _flat(process_body)
            ), def_name
            assert (
                "in item retainedRunEvidence : RetainedODDMonitoringRunEvidence = collectData.retainedRunEvidence;"
                in _flat(process_body)
            ), def_name
        else:
            assert "out item retainedEvidence : RetainedODDMonitoringRunEvidence;" in collect_body, def_name
            assert (
                "in item retainedEvidence : RetainedODDMonitoringRunEvidence = collectData.retainedEvidence;"
                in _flat(process_body)
            ), def_name

        assert "out evaluatedOutcome : ODDMonitoringEvidenceOutcome;" in process_body, def_name
        eval_body = braced_body(dbody, "action evaluateData")
        assert "@VerificationMethod{ kind = analyze; }" in _flat(eval_body), def_name
        assert (
            "in evaluatedOutcome : ODDMonitoringEvidenceOutcome = processData.evaluatedOutcome;"
            in _flat(eval_body)
        ), def_name
        assert (
            "out verdict : VerdictKind = MapODDMonitoringEvidenceOutcomeToVerdict(evaluatedOutcome);"
            in eval_body
        ), def_name
        assert "return verdict : VerdictKind = evaluateData.verdict;" in dbody, def_name

        ubody = braced_body(code, f"verification <'{vc_id}'> {usage_name} : {def_name}")
        assert f"@VerificationMethod{{ kind = {usage_method}; }}" in _flat(ubody), vc_id
        assert "subject verifiedBench :> oddMonitoringVerificationBench;" in ubody, vc_id


def test_counter_claims_bind_only_to_their_specific_claims_assumptions_and_gaps() -> None:
    code = verification_code(_raw())
    links = re.findall(r"\bdependency\s+(\w+)\s+from\s+(oddCounterClaim\w+)\s+to\s+([^;]+);", code)
    assert sorted(links) == sorted((name + "BoundTo", name, target) for name, target in COUNTER_CLAIMS)
    view = braced_body(code, "view oddMonitoringAssuranceView")
    exposed = re.findall(r"\bexpose\s+(\w+)\s*;", view)
    for link, counter_claim, target in links:
        for name in (link, counter_claim, target):
            assert exposed.count(name) == 1, name


def test_all_system_concerns_have_a_claim() -> None:
    from odd_sources import SYSTEM

    system = verification_code(_raw(SYSTEM))
    assert sorted(re.findall(r"\bconcern\s+(\w+)\s*:", system)) == sorted(spec[1] for spec in CLAIM_SPECS)


def test_assurance_claims_arguments_counter_claims_and_both_views() -> None:
    code = _code()
    raw = _raw()
    flat_code = _flat(verification_code(raw))

    assert "item def ODDMonitoringClaim :> AssuranceClaim;" in code
    assert "item def ODDMonitoringArgument :> AssuranceArgument;" in code
    assert "item def ODDMonitoringCounterClaim :> AssuranceCounterClaim;" in code

    claims = re.findall(r"(?m)^  item\s+(\w+)\s*:\s*ODDMonitoringClaim\s*\{", code)
    assert claims == CLAIMS
    arguments = re.findall(r"(?m)^  item\s+(\w+)\s*:\s*ODDMonitoringArgument\s*\{", code)
    assert arguments == ARGUMENTS
    counter_claims = re.findall(r"(?m)^  item\s+(\w+)\s*:\s*ODDMonitoringCounterClaim\s*\{", code)
    assert counter_claims == [cc for cc, _target in COUNTER_CLAIMS]

    for item_name, item_type in (
        *((c, "ODDMonitoringClaim") for c in CLAIMS),
        *((a, "ODDMonitoringArgument") for a in ARGUMENTS),
        *((cc, "ODDMonitoringCounterClaim") for cc, _ in COUNTER_CLAIMS),
    ):
        body = braced_body(code, f"item {item_name} : {item_type}")
        assert "ref part :>> claimSubject : ODDMonitoringVerificationBench;" in body, item_name

    for claim_name, concern_name, phrases in CLAIM_SPECS:
        assert f"private import DE4SDV_ODDMonitoringSystem::{concern_name};" in flat_code
        assert f"dependency {claim_name}AnswersConcern from {claim_name} to {concern_name};" in flat_code
        c_raw = _doc_flat(braced_body(raw, f"item {claim_name} : ODDMonitoringClaim"))
        assert f"Answers {concern_name} for ODD-CONFIG-001" in c_raw, claim_name
        for phrase in phrases:
            assert phrase in c_raw, (claim_name, phrase)

    # Every argument enforces strict pass/fail/open semantics.
    for arg_name in ARGUMENTS:
        a_raw = _doc_flat(braced_body(raw, f"item {arg_name} : ODDMonitoringArgument"))
        assert "yields pass, fails on fail, and stays open on inconclusive or error." in a_raw or (
            "yield pass, fails on any fail, and stays open on inconclusive or error." in a_raw
        ), arg_name

    for cc_name, _target, phrases in COUNTER_CLAIM_SPECS:
        cc_raw = _doc_flat(braced_body(raw, f"item {cc_name} : ODDMonitoringCounterClaim"))
        for phrase in phrases:
            assert phrase in cc_raw, (cc_name, phrase)

    for dep_name, (claim, arg) in CLAIM_SUPPORT_DEPS.items():
        assert f"dependency {dep_name} from {arg} to {claim};" in flat_code, dep_name

    for dep_name, (arg, expected_cases) in ARGUMENT_CASE_CITATIONS.items():
        m = re.search(rf"\bdependency\s+{dep_name}\s+from\s+{arg}\s+to\s+([^;]+);", code, re.S)
        assert m, dep_name
        cited = [s.strip() for s in m.group(1).split(",")]
        assert cited == expected_cases, (dep_name, cited)

    expected_total_deps = (
        len(ENVIRONMENT_DEPENDENCIES)
        + 4  # System 2 bench topology realization, configured-product, highway ODD, and ruleset bounds bindings
        + len(CLAIM_SPECS)  # claim to system concern
        + len(CLAIM_SUPPORT_DEPS)
        + len(ARGUMENT_CASE_CITATIONS)
        + len(COUNTER_CLAIMS)
    )
    assert len(re.findall(r"\bdependency\b", code)) == expected_total_deps

    views = re.findall(r"(?m)^  view\s+(\w+)(?:\s*:\s*[\w:]+)?\s*\{", code)
    assert views == ["oddMonitoringAssuranceView", "oddMonitoringVerificationCasesView"]
    vbody = braced_body(code, "view oddMonitoringAssuranceView")
    assert re.search(
        r"viewpoint\s+oddMonitoringAssuranceViewpoint\s*:\s*ArgumentationAssuranceViewpoint\s*\{\s*"
        r"frame\s+oddVerdictAndProjectionAssuranceConcern\s*;\s*\}",
        vbody,
    )
    assert "attribute maxCompartmentEntries = 0;" in vbody
    assert "attribute showAnnotationRows = false;" in vbody
    assert "render asTreeDiagram;" in vbody
    assert "::**" not in vbody and "::*;" not in vbody

    required_exposed = [
        *CLAIMS,
        *ARGUMENTS,
        *(cc for cc, _ in COUNTER_CLAIMS),
        *(c[1] for c in CASES),
        "RetainedODDMonitoringRunEvidence",
        "RetainedODDMonitoringRealizationInspection",
        *RETAINED_EVIDENCE_ITEMS,
        "ODDMonitoringVerificationBench",
        "gapODDVerificationEnvironmentOpen",
        "asmODDSimulatedWorldStandsIn",
        "gapODDObservabilityOracleVsOnboard",
        "asmODDBuildsOnDrivingBaseline",
        "asmODDDeclaredBoundsSufficient",
        "gapODDProductLineAdmissionOpen",
        *(concern for _, concern, _ in CLAIM_SPECS),
        *(f"{claim}AnswersConcern" for claim in CLAIMS),
        *CLAIM_SUPPORT_DEPS,
        *ARGUMENT_CASE_CITATIONS,
        *(f"{cc}BoundTo" for cc, _ in COUNTER_CLAIMS),
    ]
    actual_exposed = re.findall(r"\bexpose\s+([^;]+);", vbody)
    assert actual_exposed == required_exposed
    assert {target for _, target in COUNTER_CLAIMS} <= set(actual_exposed)

    # Verification-case definition table view, concern, grid metadata, and VIEWS.md parity.
    concerns = re.findall(r"(?m)^  concern\s+(\w+)\s*:\s*(\w+)\s*\{", code)
    assert concerns == [
        ("oddMonitoringVerificationCasesConcern", "VerificationCaseDefinitionConcern")
    ]
    cbody = braced_body(code, "concern oddMonitoringVerificationCasesConcern : VerificationCaseDefinitionConcern")
    assert "subject;" in cbody
    assert set(re.findall(r"\bstakeholder\s+\w+\s*:\s*(\w+)\s*;", cbody)) == {
        "VerificationEngineer",
        "SystemsEngineer",
        "OpenSourceReviewer",
    }
    tbody = braced_body(code, "view oddMonitoringVerificationCasesView : TVD::TableView")
    assert re.search(
        r"viewpoint\s+oddMonitoringVerificationCasesViewpoint\s*:\s*VerificationCaseDefinitionViewpoint\s*\{\s*"
        r"frame\s+oddMonitoringVerificationCasesConcern\s*;\s*\}",
        tbody,
    )
    assert re.findall(r"\bexpose\s+([^;]+);", tbody) == [c[1] for c in CASES]
    assert "table-oddMonitoringVerificationCasesView" in GRID_METADATA

    index = _raw(VIEWS_INDEX)
    section = index.split("## `odd_monitoring_verification_evidence.sysml`", 1)[1].split("\n## ", 1)[0]
    assert re.findall(r"^### `(\w+)`", section, re.M) == views


def test_system_2_odd_bench_runtime_topology_binds_ruleset_score_guest_geometry_and_schedule() -> None:
    code = _code()
    flat_code = _flat(code)

    # System 2 references the configured product rather than owning any System 1 part.
    top_part_defs = re.findall(r"(?m)^  part\s+def\s+(\w+)\b", code)
    assert top_part_defs == [
        "ODDMonitoringVerificationBench",
        "ODDMonitoringProjectedRulesetSpec",
        "ODDMonitoringBenchProcessDeployment",
        "ODDMonitoringBenchScoreEventBinding",
        "ODDMonitoringBenchGuestNotificationBinding",
        "ODDMonitoringBenchHarnessBinding",
        "ODDMonitoringBenchCorridorGeometryProfile",
        "ODDMonitoringBenchWeatherPreset",
        "ODDMonitoringBenchCampaignSchedule",
        "ODDMonitoringBenchConfigurationRoleBinding",
        "ODDMonitoringBenchRuntimeTopology",
    ]
    top_parts = re.findall(r"(?m)^  part\s+(?!def\b)(\w+)\b", code)
    assert top_parts == [
        "oddMonitoringVerificationEnvironment",
        "oddMonitoringVerificationBench",
        "oddMonitoringVerificationSystem",
        "oddMonitoringBenchRuntimeTopology",
    ]

    for dep_name, src, dst in (
        (
            "oddBenchTopologyRealizesVerificationSystem",
            "oddMonitoringBenchRuntimeTopology",
            "oddMonitoringVerificationSystem",
        ),
        (
            "oddBenchTopologyBindsConfiguredProduct",
            "oddMonitoringBenchRuntimeTopology",
            "DE4SDV_ODDMonitoringVariabilityConfiguration::configuredProduct",
        ),
        (
            "oddBenchTopologyProjectsHighwayODD",
            "oddMonitoringBenchRuntimeTopology",
            "highwayCorridorODD",
        ),
        (
            "oddBenchTopologyBindsRulesetBoundsType",
            "oddMonitoringBenchRuntimeTopology",
            "ODDProjectedRulesetBounds",
        ),
    ):
        assert f"dependency {dep_name} from {src} to {dst};" in flat_code, dep_name

    topo = braced_body(code, "part oddMonitoringBenchRuntimeTopology : ODDMonitoringBenchRuntimeTopology")
    assert 'attribute :>> incrementId = "INC-ODD-001";' in topo
    assert 'attribute :>> configurationId = "ODD-CONFIG-001";' in topo
    assert 'attribute :>> benchId = "de4sdv-odd-inc-001";' in topo
    assert 'attribute :>> simulatorMap = "Town06_Opt";' in topo
    assert 'attribute :>> simulatorVersionPin = "carla-1.0-14ac3b1a50";' in topo
    assert 'attribute :>> vehicleBlueprint = "vehicle.lincoln.mkz";' in topo
    assert "attribute :>> fixedDeltaSeconds = 0.05;" in topo
    assert "attribute :>> codStrideTicks = 2;" in topo
    assert "attribute :>> minPostEventTailSeconds = 1.0;" in topo
    assert "attribute :>> minRecoveryTailSeconds = 4.0;" in topo
    assert 'attribute :>> candidateBaselineRef = "BL-DRIVING-002-P11";' in topo
    assert 'attribute :>> candidateCommitPin = "014e0e7a";' in topo

    # Machine-readable highway ODD ruleset bounds and deadlines for ADR 0011 JSON projection.
    ruleset = braced_body(topo, "part :>> projectedRulesetSpec")
    for expected in (
        'attribute :>> openOddVersion = "1.0.0";',
        'attribute :>> oddSpecificationMode = "restrictive";',
        'attribute :>> artifactFilename = "highway_corridor.openodd.json";',
        'attribute :>> moduleName = "european_divided_highway_corridor_odd";',
        'attribute :>> taxonomyName = "de4sdv_operational_domain_highway_v1";',
        'attribute :>> runIdentityFilename = "odd_run_identity.json";',
        "attribute :>> allowedRoadwayClasses = (RoadwayClass::motorway, RoadwayClass::dividedHighway);",
        "attribute :>> allowedLaneMarkingStates = LaneMarkingState::clear;",
        "attribute :>> allowedZoneStatuses = (OperationalZoneStatus::insideAuthorizedZone, OperationalZoneStatus::approachingZoneBoundary);",
        "attribute :>> boundaryWarningZoneStatus = OperationalZoneStatus::approachingZoneBoundary;",
        "attribute :>> allowedPrecipitations = (PrecipitationClass::none, PrecipitationClass::lightRain);",
        "attribute :>> allowedIlluminations = IlluminationClass::daylight;",
        "attribute :>> requiredPerceptionHealth = PerceptionInputHealth::valid;",
        "attribute :>> startupComplianceState = ODDComplianceState::unknownFailClosed;",
        "attribute :>> minVisibilityRangeMeters = 150.0;",
        "attribute :>> maxEgoSpeedKmh = 113.0;",
        "attribute :>> freshnessCeilingMs = 200;",
        "attribute :>> recoveryWindowMinimumMs = 3000;",
        "attribute :>> recoveryWindowMaximumMs = 3500;",
        "attribute :>> codCadenceMs = 100;",
        "attribute :>> evaluationDeadlineMs = 100;",
        "attribute :>> activationGateDeadlineMs = 200;",
        "attribute :>> departureDisengageDeadlineMs = 300;",
        "attribute :>> invalidSampleDisengageDeadlineMs = 200;",
        "attribute :>> silenceDisengageDeadlineMs = 400;",
        "attribute :>> statusPublishDeadlineMs = 200;",
    ):
        assert expected in _flat(ruleset), expected

    allowed_precips = {"none", "lightRain"}
    allowed_illums = {"daylight"}
    min_vis_m = 150.0
    max_speed_kmh = 113.0

    # Forbidden write targets (AEBS signal frame, driving command, warning, candidate record).
    harness = braced_body(topo, "part :>> benchHarnessBinding")
    forbidden_svcs = (7310, 7404, 7411, 7412, 7413)
    assert f"attribute :>> forbiddenMonitorWriteServiceIds = {forbidden_svcs};" in _flat(harness)
    assert 'attribute :>> forbiddenMonitorWriteSomeIpHex = ("0x4dee", "0x4df0", "0x4df1", "0x4df2", "0x4df3");' in _flat(
        harness
    )

    # Four System 1 S-CORE processes bound via ReferenceSubsetting with unique IDs and valid launch order.
    seen_app_ids: set[int] = set()
    launch_orders: dict[str, int] = {}
    for (
        part_name,
        phys_ref,
        proc_name,
        cfg_file,
        expected_app_id,
        expected_order,
        pub_expr,
        sub_expr,
        repub_hz,
    ) in (
        (
            "rulesetIdentityServiceDeployment",
            "oddMonitoringPhysicalSystem.centralComputer.oddMonitorSoftware.oddRulesetAndIdentityService",
            "odd_ruleset_and_identity_service",
            "mw_com_config_odd_ruleset_identity.json",
            3620,
            1,
            "7420",
            None,
            1,
        ),
        (
            "someipdDeployment",
            "oddMonitoringPhysicalSystem.centralComputer.scoreServices.someipd",
            "odd_someipd",
            "mw_com_config_odd_someipd.json",
            3623,
            2,
            "6400",
            None,
            0,
        ),
        (
            "gatewaydDeployment",
            "oddMonitoringPhysicalSystem.centralComputer.scoreServices.gatewayd",
            "odd_gatewayd",
            "mw_com_config_odd_gatewayd.json",
            3622,
            3,
            None,
            "(7424, 6400)",
            0,
        ),
        (
            "complianceMonitorAppDeployment",
            "oddMonitoringPhysicalSystem.centralComputer.oddMonitorSoftware.oddComplianceMonitorApplication",
            "odd_compliance_monitor",
            "mw_com_config_odd_monitor.json",
            3621,
            4,
            "(7423, 7424)",
            "(7420, 7421, 7422, 7425)",
            0,
        ),
    ):
        pbody = braced_body(topo, f"part :>> {part_name}")
        pflat = _flat(pbody)
        assert f"ref part realizedElement references {phys_ref};" in pflat, part_name
        assert f'attribute :>> processName = "{proc_name}";' in pbody, part_name
        assert f'attribute :>> mwComConfigFilename = "{cfg_file}";' in pbody, part_name
        assert f"attribute :>> applicationId = {expected_app_id};" in pbody, part_name
        assert f"attribute :>> launchOrder = {expected_order};" in pbody, part_name
        assert f"attribute :>> republishRateHz = {repub_hz};" in pbody, part_name
        if pub_expr is not None:
            assert f"attribute :>> publishedServiceIds = {pub_expr};" in pflat, part_name
            pub_ids = {int(x) for x in re.findall(r"\d+", pub_expr)}
            assert pub_ids.isdisjoint(forbidden_svcs), (part_name, pub_ids)
        else:
            assert "publishedServiceIds" not in pbody, part_name
        if sub_expr is not None:
            assert f"attribute :>> subscribedServiceIds = {sub_expr};" in pflat, part_name
        else:
            assert "subscribedServiceIds" not in pbody, part_name
        assert expected_app_id not in seen_app_ids
        seen_app_ids.add(expected_app_id)
        launch_orders[part_name] = expected_order
    assert launch_orders["rulesetIdentityServiceDeployment"] < launch_orders["complianceMonitorAppDeployment"]
    assert launch_orders["someipdDeployment"] < launch_orders["gatewaydDeployment"]
    assert launch_orders["gatewaydDeployment"] < launch_orders["complianceMonitorAppDeployment"]

    # Six Eclipse S-CORE mw::com event contracts (7420..7425) matching Phase 8 mappings and LoLa slot rules.
    seen_service_ids: set[int] = set()
    for (
        part_name,
        mapping_id,
        svc_type,
        svc_id,
        ev_name,
        spec,
        slots,
        max_sub,
        payload_bytes,
        vss_field,
    ) in (
        (
            "rulesetBoundsEventBinding",
            "MAP-ODD-RULESET-BOUNDS",
            "/de4sdv/odd_monitor/RulesetBounds",
            7420,
            "ruleset_bounds",
            "de4sdv/odd_monitor/ruleset_bounds",
            20,
            2,
            256,
            "",
        ),
        (
            "onboardObservationEventBinding",
            "MAP-ODD-ONBOARD-OBSERVATION",
            "/de4sdv/odd_monitor/OnboardObservation",
            7421,
            "onboard_observation",
            "de4sdv/odd_monitor/onboard_observation",
            25,
            2,
            32,
            "egoSpeed:Vehicle_Speed",
        ),
        (
            "externalWorldObservationEventBinding",
            "MAP-ODD-EXTERNAL-WORLD-OBSERVATION",
            "/de4sdv/odd_monitor/ExternalWorldObservation",
            7422,
            "external_world_observation",
            "de4sdv/odd_monitor/external_world_observation",
            25,
            2,
            40,
            "",
        ),
        (
            "engagementGateEventBinding",
            "MAP-ODD-ENGAGEMENT-GATE",
            "/de4sdv/odd_monitor/EngagementGate",
            7423,
            "engagement_gate",
            "de4sdv/odd_monitor/engagement_gate",
            25,
            2,
            24,
            "",
        ),
        (
            "statusNotificationEventBinding",
            "MAP-ODD-STATUS-NOTIFICATION",
            "/de4sdv/odd_monitor/StatusNotification",
            7424,
            "status_notification",
            "de4sdv/odd_monitor/status_notification",
            25,
            2,
            2048,
            "",
        ),
        (
            "activationRequestEventBinding",
            "MAP-ODD-ACTIVATION-REQUEST",
            "/de4sdv/odd_monitor/ActivationRequest",
            7425,
            "activation_request",
            "de4sdv/odd_monitor/activation_request",
            20,
            2,
            16,
            "",
        ),
    ):
        ebody = braced_body(topo, f"part :>> {part_name}")
        assert f'attribute :>> mappingId = "{mapping_id}";' in ebody, part_name
        assert f'attribute :>> serviceTypeName = "{svc_type}";' in ebody, part_name
        assert 'attribute :>> transportBinding = "SHM";' in ebody, part_name
        assert f"attribute :>> serviceId = {svc_id};" in ebody, part_name
        assert f'attribute :>> eventName = "{ev_name}";' in ebody, part_name
        assert "attribute :>> eventId = 1;" in ebody, part_name
        assert f'attribute :>> instanceSpecifier = "{spec}";' in ebody, part_name
        assert 'attribute :>> libraryAsilLiteral = "QM";' in ebody, part_name
        assert f"attribute :>> numberOfSampleSlots = {slots};" in ebody, part_name
        assert f"attribute :>> maxSubscribers = {max_sub};" in ebody, part_name
        assert f"attribute :>> samplePayloadBytes = {payload_bytes};" in ebody, part_name
        assert f'attribute :>> vssTypedField = "{vss_field}";' in ebody, part_name
        # LoLa enforceMaxSamples capacity check: >= max_sub * 8 + 1 (and >= 21 for gatewayd kMaxSampleCount=10).
        min_slots = 21 if svc_id == 7424 else (max_sub * 8 + 1)
        assert slots >= min_slots, (part_name, slots, min_slots)
        assert svc_id not in seen_service_ids
        assert svc_id not in forbidden_svcs
        seen_service_ids.add(svc_id)

    # SOME/IP 0x4df4 and AAOS SDV guest notification path references Phase 8 guests and stays disjoint from 0x4df1.
    guest = braced_body(topo, "part :>> someIpAndGuestNotificationBinding")
    gflat = _flat(guest)
    assert "ref part realizedSDVCoreGuest references oddMonitoringPhysicalSystem.oddSDVCoreGuest;" in gflat
    assert (
        "ref part realizedIVIPresentation references oddMonitoringPhysicalSystem.oddIVIGuest.oddStatusPresentation;"
        in gflat
    )
    assert 'attribute :>> someIpServiceIdHex = "0x4df4";' in guest
    assert f"attribute :>> someIpServiceIdDecimal = {int('0x4df4', 16)};" in guest
    assert 'attribute :>> someIpInstanceIdHex = "0x0001";' in guest
    assert 'attribute :>> someIpEventIdHex = "0x8001";' in guest
    assert f"attribute :>> someIpEventIdDecimal = {int('0x8001', 16)};" in guest
    assert 'attribute :>> someIpEventGroupIdHex = "0x0001";' in guest
    assert 'attribute :>> someIpTransport = "TCP";' in guest
    assert "attribute :>> someIpTcpPort = 30514;" in guest
    assert "attribute :>> someIpPayloadBytes = 16;" in guest
    assert 'attribute :>> someIpByteOrder = "big-endian";' in guest
    assert 'attribute :>> someIpUnicastAddress = "192.168.98.1";' in guest
    assert 'attribute :>> someIpNetworkName = "de4sdvodd";' in guest
    assert 'attribute :>> dataTunnelTopic = "de4sdv.odd.v1.MonitorStatusNotification";' in guest
    assert 'attribute :>> dataTunnelServiceUnit = "de4sdv-odd-monitor-status";' in guest
    assert 'attribute :>> iviPackageName = "org.de4sdv.oddstatus";' in guest
    assert 'attribute :>> iviBundleName = "ODDStatusPresentation";' in guest
    assert 'attribute :>> collisionWarningServiceIdHex = "0x4df1";' in guest
    assert 'attribute :>> collisionWarningServiceUnit = "de4sdv-driving-warning-request";' in guest
    assert (
        'attribute :>> keptDisjointSomeIpServices = '
        '("0x4dee:30509", "0x4df0:30510", "0x4df1:30511", "0x4df2:30512", "0x4df3:30513");'
    ) in gflat

    # Harness application IDs stay disjoint from monitor apps.
    for app_attr, app_id in (
        ("candidateGateConsumerAppId", 3624),
        ("reusedCandidateAppId", 3412),
        ("worldPublisherAppId", 3625),
        ("busObserverAppId", 3626),
    ):
        assert f"attribute :>> {app_attr} = {app_id};" in harness
        assert app_id not in seen_app_ids
        seen_app_ids.add(app_id)

    # Town06_Opt corridor geometry grounded in readiness probe P1 with monotone s and speed sanity.
    geom = braced_body(topo, "part :>> corridorGeometryProfile")
    assert "attribute :>> corridorRoadId = 40;" in geom
    assert "attribute :>> corridorLaneId = -5;" in geom
    assert "attribute :>> exitRoadId = 71;" in geom
    assert "attribute :>> missingMarkingRoadId = 29;" in geom
    assert "attribute :>> missingMarkingLaneId = -6;" in geom

    def _real_attr(body: str, name: str) -> float:
        m = re.search(rf"attribute\s*:>>\s*{name}\s*=\s*(-?\d+(?:\.\d+)?)\s*;", body)
        assert m, f"missing real attr {name}"
        return float(m.group(1))

    s_spawn = _real_attr(geom, "nominalSpawnSMeters")
    s_clear = _real_attr(geom, "clearMarkingSMeters")
    s_exit_spawn = _real_attr(geom, "zoneExitSpawnSMeters")
    s_approach = _real_attr(geom, "approachingZoneStartSMeters")
    s_len = _real_attr(geom, "corridorLengthMeters")
    assert 0.0 < s_spawn < s_clear < s_exit_spawn < s_approach < s_len
    assert _real_attr(geom, "nominalCruiseSpeedKmh") <= max_speed_kmh
    assert _real_attr(geom, "zoneExitCruiseSpeedKmh") <= max_speed_kmh
    assert _real_attr(geom, "overspeedTargetKmh") > max_speed_kmh

    # All five weather presets match projectedRulesetSpec bounds mathematically.
    for preset_part, preset_name, exp_precip, exp_vis, exp_illum, exp_in_odd in (
        ("clearDayPreset", "clear_day", "none", 1000.0, "daylight", True),
        ("lightRainPreset", "light_rain", "lightRain", 300.0, "daylight", True),
        ("heavyRainPreset", "heavy_rain", "heavyRain", 200.0, "daylight", False),
        ("denseFogPreset", "dense_fog", "none", 30.0, "daylight", False),
        ("nightDarkPreset", "night_dark", "none", 1000.0, "night", False),
    ):
        pbody = braced_body(topo, f"part :>> {preset_part}")
        assert f'attribute :>> presetName = "{preset_name}";' in pbody, preset_part
        assert f"attribute :>> mappedPrecipitation = PrecipitationClass::{exp_precip};" in pbody, preset_part
        assert f"attribute :>> mappedVisibilityMeters = {exp_vis};" in pbody, preset_part
        assert f"attribute :>> mappedIllumination = IlluminationClass::{exp_illum};" in pbody, preset_part
        computed_in_odd = (
            exp_precip in allowed_precips and exp_vis >= min_vis_m and exp_illum in allowed_illums
        )
        assert computed_in_odd is exp_in_odd, preset_part
        assert f"attribute :>> expectedInOdd = {'true' if exp_in_odd else 'false'};" in pbody, preset_part

    # Complete 21-run judged schedule across SC-ODD-001..SC-ODD-006.
    sched = braced_body(topo, "part :>> campaignSchedule")
    counts = {
        "nominalHighwayRuns": 2,
        "preActivationInhibitionRuns": 7,
        "weatherOrIlluminationExitRuns": 3,
        "speedOrZoneBoundaryExitRuns": 2,
        "unavailableOrStaleObservationRuns": 5,
        "eligibilityRecoveryRuns": 2,
    }
    assert f"attribute :>> totalJudgedRuns = {sum(counts.values())};" in sched
    for attr, count in counts.items():
        assert f"attribute :>> {attr} = {count};" in sched
    m_keys = re.search(r"attribute\s*:>>\s*judgedRunKeys\s*=\s*\((.*?)\)\s*;", sched, re.S)
    assert m_keys
    run_keys = re.findall(r'"([^"]+)"', m_keys.group(1))
    assert len(run_keys) == 21
    assert len(set(run_keys)) == 21
    for prefix, count in (
        ("sc_odd_001_", 2),
        ("sc_odd_002_", 7),
        ("sc_odd_003_", 3),
        ("sc_odd_004_", 2),
        ("sc_odd_005_", 5),
        ("sc_odd_006_", 2),
    ):
        assert sum(k.startswith(prefix) for k in run_keys) == count, prefix

    # Eleven REQ-ODD-013 configuration roles: unique names/paths, and all 9 SysML files exist on disk.
    config_roles = re.findall(r"part\s*:>>\s*(\w+ConfigRole)\s*\{", topo)
    assert len(config_roles) == 11, config_roles
    seen_role_names: set[str] = set()
    seen_role_paths: set[str] = set()
    sysml_role_count = 0
    for role_part in config_roles:
        rbody = braced_body(topo, f"part :>> {role_part}")
        m_rn = re.search(r'attribute\s*:>>\s*roleName\s*=\s*"([^"]+)"\s*;', rbody)
        m_rp = re.search(r'attribute\s*:>>\s*repoPath\s*=\s*"([^"]+)"\s*;', rbody)
        assert m_rn and m_rp, role_part
        role_name, repo_path = m_rn.group(1), m_rp.group(1)
        assert role_name not in seen_role_names, role_name
        assert repo_path not in seen_role_paths, repo_path
        seen_role_names.add(role_name)
        seen_role_paths.add(repo_path)
        if repo_path.endswith(".sysml"):
            sysml_role_count += 1
            assert (ROOT / repo_path).is_file(), f"missing authoritative SysML config role: {repo_path}"
    assert sysml_role_count == 9
    assert "scripts/export_odd_openodd_json.py" in seen_role_paths
    assert "implementation/odd-monitoring-bench/contracts/include/de4sdv/odd_bench/payloads.hpp" in seen_role_paths


def test_naming_lexical_hygiene_prose_clarity_single_openodd_json_and_unique_declarations() -> None:
    raw = _raw(SLICE)
    code = _code(SLICE)
    prose = _flat(" ".join(re.sub(r"(?m)^\s*\*\s?", " ", m) for m in re.findall(r"/\*(.*?)\*/", raw, re.S)))
    guide_p10 = _raw(GUIDE).split(GUIDE_HEADING + "\n", 1)[1].split("\n## ", 1)[0]

    assert check_naming.check_identifier_tokens_in_text(raw, display_path=SLICE.name, suffix=".sysml") == []
    assert check_naming.check_identifier_tokens_in_text(_raw(GUIDE), display_path=GUIDE.name, suffix=".md") == []
    assert check_prose_clarity.check_text(guide_p10, path=GUIDE.relative_to(ROOT).as_posix(), suffix=".md") == []

    for label, text in ((SLICE.name, raw), ("guide Phase 10a section", guide_p10)):
        assert not PAST_BEHAVIOR.findall(text), (label, PAST_BEHAVIOR.findall(text))
        assert not APPROVAL.findall(text), (label, APPROVAL.findall(text))
        assert not DATED.findall(text), (label, DATED.findall(text))
        assert not CLAUSE_NUMBER.findall(text), (label, CLAUSE_NUMBER.findall(text))
        assert not re.search(r"\bODD-P\d+\b", text), label
        assert not re.search(r"(?i)\b(?:the owner said|owner's words|in his words|he said)\b", _flat(text)), label
        assert not re.search(r"(?i)\b(?:issue|pull request|PR)\s*#?\d+|#\d{2,}", _flat(text)), label
        for forbidden in ("highway_corridor.openodd.yaml", "odd_monitor_ruleset.json"):
            assert forbidden not in text, (label, forbidden)

    for label, text in ((f"{SLICE.name} prose", prose), ("guide Phase 10a section", guide_p10)):
        assert not GENERIC_REVIEWERS.findall(text), (label, GENERIC_REVIEWERS.findall(text))

    code_no_strings = re.sub(r'"(?:[^"\\]|\\.)*"', '""', code)
    assert not re.search(r"\b(?:realizedBy|validatedBy|constrainedBy|satisfy)\b", code_no_strings)
    assert all(ord(ch) < 128 for ch in code_no_strings), "non-ASCII character in SysML code"

    # Wrap all doc comments at <= 80 characters.
    long_doc_lines = [
        (lineno, len(line), line)
        for lineno, line in enumerate(raw.splitlines(), 1)
        if line.lstrip().startswith("*") and len(line) > 80
    ]
    assert not long_doc_lines, f"SysML doc comment lines > 80 chars: {long_doc_lines[:5]}"

    decl = re.compile(
        r"(?m)^  (?:enum|calc|item|part|verification|requirement|dependency|concern|view)"
        r"(?:\s+def)?\s+(?:<'[^']+'>\s+)?(\w+)\b"
    )
    body = braced_body(code, f"package {PACKAGE}")
    declared = set(decl.findall(body))
    assert len(declared) >= 95
    taken: dict[str, list[str]] = {}
    for root in MODEL_ROOTS:
        for path in sorted(root.rglob("*.sysml")):
            if path == SLICE:
                continue
            other = set(decl.findall(_code(path)))
            for name in sorted(declared & other):
                taken.setdefault(name, []).append(path.name)
    assert not taken, f"declared in another package too: {taken}"


def test_guide_distinguishes_verification_from_validation_and_records_baseline() -> None:
    guide = _raw(GUIDE)
    overview = _flat(guide.split("## Authoritative frame", 1)[1].split("\n## ", 1)[0])
    for token in (
        f"[SysML verification and evidence]({GUIDE_LINK})", f"`{PACKAGE}`", "VC-ODD-001", "VC-ODD-013",
        "EVID-ODD-001", "EVID-ODD-022", "System 2", "GAP-ODD-003",
    ):
        assert token in overview, token
    assert guide.count(GUIDE_HEADING + "\n") == 1
    assert (
        guide.index("## Variability and configuration (Phase 9)")
        < guide.index(GUIDE_HEADING)
        < guide.index("## Baseline (Phase 11)")
    )
    raw_section = guide.split(GUIDE_HEADING + "\n", 1)[1].split("\n## ", 1)[0]
    assert f"]({GUIDE_LINK})" in raw_section
    assert all(len(line) <= 79 or "](" in line for line in raw_section.splitlines()), "wrap guide Phase 10 at 79 chars"
    section = _flat(raw_section)
    for token in (
        PACKAGE,
        "VC-ODD-001",
        "VC-ODD-013",
        "EVID-ODD-001",
        "EVID-ODD-022",
        "odd-live-20261206",
        "7ecb7ac8",
        "Pass (bounded)",
        "VVStatus::Completed",
        "REQ-ODD-001",
        "REQ-ODD-009",
        "REQ-ODD-012",
        "REQ-ODD-013",
        "ODD-CONFIG-001",
        "SC-ODD-001",
        "SC-ODD-006",
        "SC-ODD-007",
        "SC-ODD-016",
        "Phase 10 adds no validation case",
        "highway_corridor.openodd.json",
        "odd_run_identity.json",
        "RetainedODDMonitoringRunEvidence",
        "RetainedODDMonitoringRealizationInspection",
        "GAP-ODD-003",
        "gapODDVerificationEnvironmentOpen",
        "Fourteen counter-claims",
        "oddMonitoringAssuranceView",
        "oddMonitoringVerificationCasesView",
        "oddMonitoringVerificationCasesConcern",
        "oddVerdictAndProjectionAssuranceConcern",
        "oddMonitoringBenchRuntimeTopology",
        "projectedRulesetSpec",
        "twenty-one-run judged schedule",
        "tests/test_odd_monitoring_verification_evidence.py",
        "tests/test_odd_monitoring_live_evidence.py",
    ):
        assert token in section, token

    flat = _flat(guide)
    assert flat.count(GUIDE_STATUS) == 1
    nxt = _flat(guide.split("## Next obligation and execution limits", 1)[1].split("\n## ", 1)[0])
    assert nxt.count(GUIDE_NEXT) == 1
    assert "The next model obligation is" not in flat
    check = _flat(guide.split("## Check ", 1)[1])
    assert "tests/test_odd_monitoring_verification_evidence.py" in check
    assert "tests/test_odd_monitoring_live_evidence.py" in check
    assert "tests/test_odd_monitoring_baseline.py" in check
    assert "tests/test_verification_case_tables.py" in check
