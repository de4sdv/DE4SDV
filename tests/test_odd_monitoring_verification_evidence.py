"""INC-ODD-001 phase 10 (slices 10a and 10b-1): planned verification cases,
System 2 bench runtime topology, and assurance structure.

Lexical and structural pins on DE4SDV_ODDMonitoringVerificationEvidence, not semantic validation:

- charter placement right after DE4SDV_ODDMonitoringVariabilityConfiguration;
- bounded scenario (SC-ODD-001..SC-ODD-006) and evidence-outcome enums plus a total verdict map
  onto VerdictKind;
- two retained evidence record schemas (RetainedODDMonitoringRunEvidence and
  RetainedODDMonitoringRealizationInspection) with exact (name, type) attributes, binding
  ODD-CONFIG-001, receipt SHA-256 and the single generated-on-the-fly
  highway_corridor.openodd.json / odd_run_identity.json contract, with zero retained instances in
  slice 10a and every requirement REQ-ODD-001..REQ-ODD-013 kept at VVStatus::NotStarted;
- verification bench ODDMonitoringVerificationBench binding ODD-CONFIG-001 and oddMonitorSoftware
  (no member-product claim), System 2 performer oddMonitoringVerificationSystem, and open gap
  GAP-ODD-003 (gapODDVerificationEnvironmentOpen) continuing open framing and Phase 8 gaps and
  assumptions while bounding readiness probe P1 (odd-p1-20261205T224415Z) as feasibility data only;
- thirteen 1:1 verification case definitions and usages (VC-ODD-001..VC-ODD-013) matching
  REQ-ODD-001..REQ-ODD-013 methods (inspect for REQ-ODD-001, analyze for REQ-ODD-012, test for the
  other eleven), exact verificationMethod/Scenarios/Criteria/Status attributes, judged-run and
  inconclusive rules, and zero satisfy statements;
- seven assurance claims covering all seven non-boundary Phase 1 concerns parsed from framing,
  seven supporting arguments citing all thirteen verification cases, fourteen counter-claims
  binding all eight framing OutOfScopeItems plus assumptions, engineering question and open gaps,
  and both canonical Phase 10 views (oddMonitoringAssuranceView framing
  oddVerdictAndProjectionAssuranceConcern and oddMonitoringVerificationCasesView framing
  oddMonitoringVerificationCasesConcern) plus GRID_METADATA and VIEWS.md parity;
- unique top-level declared names, naming acceptance, lexical hygiene, prose clarity (slice and
  guide Phase 10a), single OpenODD JSON discipline (zero YAML or second-JSON drift) and guide
  Phase 10a parity.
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
from sysml_shapes import braced_body, strip_comments  # noqa: E402
from test_odd_monitoring_framing import APPROVAL, DATED, PAST_BEHAVIOR  # noqa: E402
from test_odd_monitoring_physical_software_realization import (  # noqa: E402
    CLAUSE_NUMBER,
    GENERIC_REVIEWERS,
)

ODD = ROOT / "textual-notation-of-model" / "packages" / "features" / "odd"
SLICE = ODD / "odd_monitoring_verification_evidence.sysml"
FRAMING = ODD / "odd_monitoring_framing.sysml"
NEEDS = ODD / "odd_monitoring_needs_requirements.sysml"
VIEWS_INDEX = ODD / "VIEWS.md"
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
        "Phase 8 realization, full monitor software, and judged runs (SC-ODD-001 to SC-ODD-006)",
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
        "Phase 8 realization and SC-ODD-001 to SC-ODD-006",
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
        "Phase 8 realization, monitor code and SC-ODD-001 to SC-ODD-006",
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
    "oddEnvironmentGapContinuesOpenODDProjection": (
        "gapODDVerificationEnvironmentOpen",
        "gapODDOpenODDProjectionContractOpen",
    ),
    "oddEnvironmentGapContinuesObservabilityBoundary": (
        "gapODDVerificationEnvironmentOpen",
        "gapODDObservabilityOracleVsOnboard",
    ),
    "oddEnvironmentGapContinuesCameraCarryover": (
        "gapODDVerificationEnvironmentOpen",
        "gapODDCameraPathLossCarryover",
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
        "asmODDDeclaredBoundsSufficientForIncrement",
    ),
}

#: (claim name, answered Phase 1 concern, pinned scope/criterion phrases)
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
        "oddMonitoringQuestion",
        ("prose operating-conditions note or an informal sunny-day run is not an answer", "(oddMonitoringQuestion)"),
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
        ("BL-DRIVING-002-P11) records provide no verification evidence for any REQ-ODD requirement", "(asmODDBuildsOnDrivingBaseline)"),
    ),
    (
        "oddCounterClaimNoFullTaxonomyCoverage",
        "oddFullTaxonomyOutOfScope",
        ("Exhaustive ISO 34503 or ASAM OpenODD 1.0.0 attribute modeling", "stays outside this increment (oddFullTaxonomyOutOfScope)"),
    ),
    (
        "oddCounterClaimNoOODOMSOrVisionLanguageMonitoring",
        "oddOodOmsMonitoringOutOfScope",
        ("out-of-distribution (OOD) monitoring", "stay outside this increment (oddOodOmsMonitoringOutOfScope)"),
    ),
    (
        "oddCounterClaimNoDriverAttentionMonitoring",
        "oddDriverMonitoringOutOfScope",
        ("Driver attention monitoring", "stay outside this increment (oddDriverMonitoringOutOfScope)"),
    ),
    (
        "oddCounterClaimNoLateralMRMControl",
        "oddMrmVehicleControlOutOfScope",
        ("Minimal Risk Maneuver (MRM) lateral lane-change planning", "stays outside this increment (oddMrmVehicleControlOutOfScope)"),
    ),
    (
        "oddCounterClaimNoProtectedAEBSModification",
        "oddAEBSModificationOutOfScope",
        ("neither alter nor re-verify the protected Autoware AEBS application", "(oddAEBSModificationOutOfScope)"),
    ),
    (
        "oddCounterClaimNoMultiMemberODDVariability",
        "oddProductLineVariabilityOutOfScope",
        ("Multi-member ODD product-line comparison", "stays outside this single-configuration increment (oddProductLineVariabilityOutOfScope)"),
    ),
    (
        "oddCounterClaimNoOnRoadOrSensorCalibration",
        "oddOnRoadAndSensorsOutOfScope",
        ("No on-road vehicle operation, physical meteorological or perception sensor calibration", "(oddOnRoadAndSensorsOutOfScope)"),
    ),
    (
        "oddCounterClaimNoSafetySOTIFOrCompliance",
        "oddSafetyComplianceOutOfScope",
        ("No safety case, ASIL allocation, SOTIF release argument", "certification claim follows from any case (oddSafetyComplianceOutOfScope)"),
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
            "Explicit residual bounds remain open in GAP-ODD-003 for phase 11 disposition.",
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
GUIDE_LINK = "../../textual-notation-of-model/packages/features/odd/odd_monitoring_verification_evidence.sysml"
GUIDE_STATUS = (
    "**Status: Phases 0 to 10 (slices 10a and 10b), proposal.** Coverage includes "
    "framing, concerns, operational context, capability classification, needs, "
    "requirements, architecture, physical realization, variability configuration and "
    "Phase 10 verification and evidence."
)
GUIDE_NEXT = (
    "The next model obligation is **Phase 11 (baseline)**: baseline decision, "
    "gap dispositions and lifecycle admission judgment "
    "(`incrementHasBaselineDecision`, `baselineDecisionStatesDisposition` and "
    "`openGapStatesDisposition`)."
)


def _raw(path: Path = SLICE) -> str:
    assert path.exists(), f"missing file: {path}"
    return path.read_text(encoding="utf-8")


def _code(path: Path = SLICE) -> str:
    return strip_comments(_raw(path))


def _flat(text: str) -> str:
    return " ".join(text.split())


def _doc_flat(text: str) -> str:
    return _flat(re.sub(r"(?m)^\s*\*\s?", " ", text))


def test_the_charter_names_phase_10_after_phase_9() -> None:
    charter = braced_body(_code(FRAMING), "item oddMonitoringCharter : IncrementCharter")
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter, re.S)
    assert artifacts
    names = re.findall(r'"([^"]+)"', artifacts.group(1))
    assert names.index(PACKAGE) == names.index(PREV_PACKAGE) + 1
    assert names[-1] == PACKAGE
    assert names.count(PACKAGE) == 1
    assert re.search(rf"\bpackage\s+{PACKAGE}\s*\{{", _code())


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

    # Pin exact top-level item definitions and item usages (gap + 22 retained evidence + claims/args/counter-claims).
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
        "ref part oddVerifiedMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem "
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
        "asmODDDeclaredBoundsSufficientForIncrement",
        "gapODDObservabilityOracleVsOnboard",
        "GAP-ODD-001",
        "GAP-ODD-002",
        "sdv_someip_broker_agent",
        "phase 11 disposition",
    ):
        assert token in gap_doc, token

    vsys = braced_body(code, "part oddMonitoringVerificationSystem : System2EngineeringAndAssuranceSystem")
    performs = re.findall(r"(?m)^\s*perform\s+(\w+)\s*;", vsys)
    assert performs == [c[1] for c in CASES]
    assert len(re.findall(r"\bperform\b", vsys)) == len(CASES)

    flat_code = _flat(code)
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


def test_assurance_claims_arguments_counter_claims_and_both_phase_10_views() -> None:
    code = _code()
    raw = _raw()
    flat_code = _flat(code)
    framing_code = _code(FRAMING)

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

    # Cross-check all 7 non-boundary Phase 1 concerns parsed from framing are answered by the 7 claims.
    framing_concerns = [
        name
        for name, kind in re.findall(r"(?m)^  concern\s+(\w+)\s*:\s*(\w+)\s*\{", framing_code)
        if kind != "IncrementBoundaryConcern"
    ]
    assert [concern for _claim, concern, _phrases in CLAIM_SPECS] == framing_concerns
    for claim_name, concern_name, phrases in CLAIM_SPECS:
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

    # Cross-check all 8 framing OutOfScopeItems are formally bound by counter-claims.
    framing_oos = set(re.findall(r"(?m)^  item\s+(\w+)\s*:\s*OutOfScopeItem\s*\{", framing_code))
    bound_targets = {target for _cc, target in COUNTER_CLAIMS}
    assert framing_oos <= bound_targets, f"unbound OutOfScopeItem(s): {sorted(framing_oos - bound_targets)}"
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

    for cc_name, target in COUNTER_CLAIMS:
        assert f"dependency {cc_name}BoundTo from {cc_name} to {target};" in flat_code, cc_name

    expected_total_deps = (
        len(ENVIRONMENT_DEPENDENCIES)
        + 4  # System 2 bench topology realization, configured-product, highway ODD, and ruleset bounds bindings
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
        *(target for _, target in COUNTER_CLAIMS if target != "gapODDVerificationEnvironmentOpen"),
        *CLAIM_SUPPORT_DEPS,
        *ARGUMENT_CASE_CITATIONS,
        *(f"{cc}BoundTo" for cc, _ in COUNTER_CLAIMS),
    ]
    actual_exposed = re.findall(r"\bexpose\s+([^;]+);", vbody)
    assert actual_exposed == required_exposed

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

    import test_views_per_phase as vpp
    assert not any(inc == "INC-ODD-001" for inc, _v in vpp.KNOWN_DEVIATIONS)


def test_system_2_odd_bench_runtime_topology_binds_ruleset_score_guest_geometry_and_schedule() -> None:
    code = _code()
    flat_code = _flat(code)

    # Pin exact top-level part definitions and usages so zero System 1 parts sneak into Phase 10.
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
    assert check_prose_clarity.check_text(raw, path=SLICE.relative_to(ROOT).as_posix(), suffix=".sysml") == []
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


def test_the_guide_has_a_phase_10_section_and_names_phase_11_next() -> None:
    guide = _raw(GUIDE)
    frame_sec = _flat(guide.split("## Authoritative frame", 1)[1].split("\n## ", 1)[0])
    assert (
        f"[SysML verification and evidence]({GUIDE_LINK}): "
        "`DE4SDV_ODDMonitoringVerificationEvidence`, holding thirteen verification "
        "cases (`VC-ODD-001` to `VC-ODD-013`) and twenty-two retained evidence records "
        "(`EVID-ODD-001` to `EVID-ODD-022`). It also holds the assurance structure, "
        "two Phase 10 review views, the System 2 bench runtime model and "
        "`GAP-ODD-003`."
    ) in frame_sec

    assert guide.count(GUIDE_HEADING + "\n") == 1
    assert (
        guide.index("## Variability and configuration (Phase 9)")
        < guide.index(GUIDE_HEADING)
        < guide.index("## What the framing already records as open")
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
    assert flat.count("The next model obligation is") == 1
    assert "Phase 11 onward waits for a further decision of the owner." in nxt
    check = _flat(guide.split("## Check the framing change", 1)[1])
    assert "tests/test_odd_monitoring_verification_evidence.py" in check
    assert "tests/test_odd_monitoring_live_evidence.py" in check
    assert "tests/test_verification_case_tables.py" in check
