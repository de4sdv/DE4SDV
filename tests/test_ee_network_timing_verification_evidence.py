"""INC-EE-002 phase 10 (slices 10a and 10b): verification cases, retained evidence and assurance structure.

Lexical and structural pins on DE4SDV_EENetworkTimingVerificationEvidence, not semantic validation:

- charter placement right after DE4SDV_EENetworkTimingVariabilityConfiguration;
- bounded scenario (SC-EE-008..SC-EE-012), route, traffic-shaping mode, clock-test condition and
  evidence-outcome enums plus a total verdict map onto VerdictKind;
- two retained evidence record schemas (RetainedEETimedVehicleNetworkRunEvidence and
  RetainedEETimedVehicleNetworkRealizationInspection) with twenty-six retained instances
  (EVID-EE-020..EVID-EE-045) from campaign ee-timed-c2-20261206 and every requirement
  REQ-EE-011..REQ-EE-023 at VVStatus::Completed;
- verification bench EETimedVehicleNetworkVerificationBench binding EE-CONFIG-002 and
  eeTimedSoftwareRealization (no member-product claim), System 2 performer
  eeTimedVehicleNetworkVerificationSystem, and open gap gapEETimingVerificationEnvironmentOpen
  continuing the framing and Phase 8 gaps;
- thirteen 1:1 verification case definitions and usages (VC-EE-011..VC-EE-023) matching
  REQ-EE-011..REQ-EE-023 methods (inspect for REQ-EE-011, analyze for REQ-EE-020, test for the other
  eleven), with zero satisfy statements;
- five assurance claims, five supporting arguments, nine counter-claims bound to framing non-claims
  and open gaps, and eeNetworkTimingAssuranceView framing eeTimingVerdictConcern;
- unique top-level declared names, naming acceptance, lexical hygiene and guide Phase 10a parity.
"""

from __future__ import annotations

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
SLICE = EE / "ee_network_timing_verification_evidence.sysml"
FRAMING = EE / "ee_network_timing_framing.sysml"
NEEDS = EE / "ee_network_timing_needs_requirements.sysml"
GUIDE = ROOT / "docs" / "guides" / "ee-network-timing-increment.md"
MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")

PACKAGE = "DE4SDV_EENetworkTimingVerificationEvidence"
PREV_PACKAGE = "DE4SDV_EENetworkTimingVariabilityConfiguration"

SCENARIOS = [
    "zoneRouteShapedLoad",
    "directRouteBackboneLoad",
    "zoneRouteUnshapedControl",
    "clockSyncAndOffsetUnderLoad",
    "faultOrUntimelyUnderLoad",
]

ROUTES = ["zoneControllerRoute", "directLinkRoute"]

SHAPING_MODES = ["shapedStrictPriority", "unshapedBaseline"]

CLOCK_CONDITIONS = [
    "synchronizedBoundedDrift",
    "offsetInjectedPlus150Ms",
    "offsetInjectedMinus150Ms",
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
    "configurationIdentity",
    "receiptSha256",
    "modelRevision",
    "runIdentity",
    "route",
    "scenario",
    "shapingMode",
    "clockCondition",
    "pairedControlRunIdentity",
    "competingLoadProfile",
    "faultSpecification",
    "timedNetworkIdentityRecord",
    "independentEngineerIdentity",
    "recordedCommandStreamIdentity",
    "clockAndTimestampSpan",
    "retainedObservations",
    "claimBoundary",
]

INSPECTION_EVIDENCE_ATTRS = [
    "configurationIdentity",
    "receiptSha256",
    "modelRevision",
    "inspectedRealization",
    "inspectorIdentity",
    "claimBoundary",
]

#: (VC ID, usage name, def name, verified requirement usage, collectData method, usage VerificationMethod)
CASES = [
    ("VC-EE-011", "eeTimedTopologyExtendsZonalRoutesVerification",
     "EETimedTopologyExtendsZonalRoutesVerification",
     "reqTimedTopologyExtendsZonalRoutes", "inspect", "(inspect, analyze)"),
    ("VC-EE-012", "eeTimedTakeCommandsOnlyFromSCOREPathVerification",
     "EETimedTakeCommandsOnlyFromSCOREPathVerification",
     "reqTakeCommandsOnlyFromSCOREPath", "test", "(test, analyze)"),
    ("VC-EE-013", "eeTimedIsolateActiveRouteAndBackgroundPathVerification",
     "EETimedIsolateActiveRouteAndBackgroundPathVerification",
     "reqIsolateActiveRouteAndBackgroundPath", "test", "(test, analyze)"),
    ("VC-EE-014", "eeTimedCarryUnaffectedCommandsUnchangedVerification",
     "EETimedCarryUnaffectedCommandsUnchangedVerification",
     "reqCarryUnaffectedCommandsUnchanged", "test", "(test, analyze)"),
    ("VC-EE-015", "eeTimedCarryCompetingBackgroundTrafficVerification",
     "EETimedCarryCompetingBackgroundTrafficVerification",
     "reqCarryCompetingBackgroundTrafficAcrossBackbone", "test", "(test, analyze)"),
    ("VC-EE-016", "eeTimedCarryCommandWithin20MsUnderShapedLoadVerification",
     "EETimedCarryCommandWithin20MsUnderShapedLoadVerification",
     "reqCarryCommandWithin20MsUnderShapedLoad", "test", "(test, analyze)"),
    ("VC-EE-017", "eeTimedBoundDelaySpreadWithin5MsVerification",
     "EETimedBoundDelaySpreadWithin5MsVerification",
     "reqBoundDelaySpreadWithin5Ms", "test", "(test, analyze)"),
    ("VC-EE-018", "eeTimedKeepNodeClockOffsetWithin5MsVerification",
     "EETimedKeepNodeClockOffsetWithin5MsVerification",
     "reqKeepNodeClockOffsetWithin5Ms", "test", "(test, analyze)"),
    ("VC-EE-019", "eeTimedApplyValidCommandsUnderClockOffsetAndLoadVerification",
     "EETimedApplyValidCommandsUnderClockOffsetAndLoadVerification",
     "reqApplyValidCommandsUnderClockOffsetAndLoad", "test", "(test, analyze)"),
    ("VC-EE-020", "eeTimedPassDetectionPartsUnchangedUnderLoadVerification",
     "EETimedPassDetectionPartsUnchangedUnderLoadVerification",
     "reqPassDetectionPartsUnchangedUnderLoad", "analyze", "analyze"),
    ("VC-EE-021", "eeTimedGiveOnlyLastValidCommandUnderLoadVerification",
     "EETimedGiveOnlyLastValidCommandUnderLoadVerification",
     "reqGiveOnlyLastValidCommandUnderLoad", "test", "(test, analyze)"),
    ("VC-EE-022", "eeTimedStartStopResponseAfter200MsUnderLoadVerification",
     "EETimedStartStopResponseAfter200MsUnderLoadVerification",
     "reqStartStopResponseAfter200MsUnderLoad", "test", "(test, analyze)"),
    ("VC-EE-023", "eeTimedRecordTimedNetworkIdentityVerification",
     "EETimedRecordTimedNetworkIdentityVerification",
     "reqRecordTimedNetworkIdentity", "test", "(test, analyze)"),
]

ENVIRONMENT_DEPENDENCIES = {
    "eeTimedVerificationSystemIsVerificationEnvironment": (
        "eeTimedVehicleNetworkVerificationSystem",
        "eeNetworkTimingVerificationEnvironment",
    ),
    "eeTimedEnvironmentGapOnVerificationSystem": (
        "gapEETimingVerificationEnvironmentOpen",
        "eeTimedVehicleNetworkVerificationSystem",
    ),
    "eeTimedEnvironmentGapContinuesTestbedOrchestration": (
        "gapEETimingVerificationEnvironmentOpen",
        "gapEETimingTestbedOrchestrationOpen",
    ),
    "eeTimedEnvironmentGapContinuesHostJitter": (
        "gapEETimingVerificationEnvironmentOpen",
        "gapEETimingHostJitterAndPreemptRt",
    ),
    "eeTimedEnvironmentGapContinuesTestbedBounds": (
        "gapEETimingVerificationEnvironmentOpen",
        "asmEETimingSoftwareTestbedBounds",
    ),
    "eeTimedEnvironmentGapContinuesControlledLoad": (
        "gapEETimingVerificationEnvironmentOpen",
        "asmEETimingControlledLoadComparison",
    ),
    "eeTimedEnvironmentGapContinuesConfigByRole": (
        "gapEETimingVerificationEnvironmentOpen",
        "gapEETimedConfigurationNamedByRole",
    ),
    "eeTimedEnvironmentGapContinuesSwRuntime": (
        "gapEETimingVerificationEnvironmentOpen",
        "gapEETimedSwRuntimeNotSelected",
    ),
    "eeTimedEnvironmentGapContinuesSwImplementation": (
        "gapEETimingVerificationEnvironmentOpen",
        "gapEETimedSwImplementationOpen",
    ),
}

CLAIMS = [
    "eeTimedTopologyStructureClaim",
    "eeTrafficShapingAndIsolationClaim",
    "eeNodeClockSyncClaim",
    "eeTimedCommandProtectionAndStopClaim",
    "eeTimingVerdictClaim",
]

ARGUMENTS = [
    "eeTimedTopologyStructureArgument",
    "eeTrafficShapingAndIsolationArgument",
    "eeNodeClockSyncArgument",
    "eeTimedCommandProtectionAndStopArgument",
    "eeTimingVerdictArgument",
]

CLAIM_SUPPORT_DEPS = {
    "eeTimedClaimSupportedByTopologyArgument": (
        "eeTimedTopologyStructureClaim",
        "eeTimedTopologyStructureArgument",
    ),
    "eeTimedClaimSupportedByShapingIsolationArgument": (
        "eeTrafficShapingAndIsolationClaim",
        "eeTrafficShapingAndIsolationArgument",
    ),
    "eeTimedClaimSupportedByClockSyncArgument": (
        "eeNodeClockSyncClaim",
        "eeNodeClockSyncArgument",
    ),
    "eeTimedClaimSupportedByCommandProtectionArgument": (
        "eeTimedCommandProtectionAndStopClaim",
        "eeTimedCommandProtectionAndStopArgument",
    ),
    "eeTimedClaimSupportedByTimingVerdictArgument": (
        "eeTimingVerdictClaim",
        "eeTimingVerdictArgument",
    ),
}

ARGUMENT_CASE_CITATIONS = {
    "eeTimedTopologyArgumentCitesCases": (
        "eeTimedTopologyStructureArgument",
        ["eeTimedTopologyExtendsZonalRoutesVerification"],
    ),
    "eeTrafficShapingAndIsolationArgumentCitesCases": (
        "eeTrafficShapingAndIsolationArgument",
        [
            "eeTimedTakeCommandsOnlyFromSCOREPathVerification",
            "eeTimedIsolateActiveRouteAndBackgroundPathVerification",
            "eeTimedCarryUnaffectedCommandsUnchangedVerification",
            "eeTimedCarryCompetingBackgroundTrafficVerification",
            "eeTimedCarryCommandWithin20MsUnderShapedLoadVerification",
            "eeTimedBoundDelaySpreadWithin5MsVerification",
        ],
    ),
    "eeNodeClockSyncArgumentCitesCases": (
        "eeNodeClockSyncArgument",
        ["eeTimedKeepNodeClockOffsetWithin5MsVerification"],
    ),
    "eeTimedCommandProtectionAndStopArgumentCitesCases": (
        "eeTimedCommandProtectionAndStopArgument",
        [
            "eeTimedApplyValidCommandsUnderClockOffsetAndLoadVerification",
            "eeTimedPassDetectionPartsUnchangedUnderLoadVerification",
            "eeTimedGiveOnlyLastValidCommandUnderLoadVerification",
            "eeTimedStartStopResponseAfter200MsUnderLoadVerification",
        ],
    ),
    "eeTimingVerdictArgumentCitesCases": (
        "eeTimingVerdictArgument",
        [c[1] for c in CASES],
    ),
}

COUNTER_CLAIMS = [
    ("eeTimedCounterClaimUnpairedOrArrivingRunIsNoVerdict", "eeNetworkTimingQuestion"),
    ("eeTimedCounterClaimSoftwareTestbedOnly", "asmEETimingSoftwareTestbedBounds"),
    ("eeTimedCounterClaimHostJitterWithoutPreemptRt", "gapEETimingHostJitterAndPreemptRt"),
    ("eeTimedCounterClaimNoHardwareCalibration", "eeTimingHardwareCalibrationOutOfScope"),
    ("eeTimedCounterClaimNoSafetyFFIOrCompliance", "eeTimingSafetyFFIOutOfScope"),
    ("eeTimedCounterClaimNoClosedLoopDriving", "eeTimingClosedLoopOutOfScope"),
    ("eeTimedCounterClaimNoSensorFeedback", "eeTimingSensorFeedbackOutOfScope"),
    ("eeTimedCounterClaimNoMemberProductOrAdmission", "gapEETimingReferenceAdmissionOpen"),
    ("eeTimedCounterClaimEnvironmentOpenNoVerdict", "gapEETimingVerificationEnvironmentOpen"),
]

RETAINED_EVIDENCE_ITEMS = [
    "eeTimedZoneShapedRunEvidence",
    "eeTimedZoneUnshapedControlRunEvidence",
    "eeTimedDirectBackboneLoadRunEvidence",
    "eeTimedZoneSyncRunEvidence",
    "eeTimedZonePositiveOffsetRunEvidence",
    "eeTimedZoneNegativeOffsetRunEvidence",
    "eeTimedDirectSyncRunEvidence",
    "eeTimedDirectPositiveOffsetRunEvidence",
    "eeTimedDirectNegativeOffsetRunEvidence",
    "eeTimedZoneBackboneLossRunEvidence",
    "eeTimedZoneBackboneDelayRunEvidence",
    "eeTimedZoneBackboneRepetitionRunEvidence",
    "eeTimedZoneBackboneCorruptionRunEvidence",
    "eeTimedZoneBackboneLinkDownRunEvidence",
    "eeTimedZoneCanLossRunEvidence",
    "eeTimedZoneCanDelayRunEvidence",
    "eeTimedZoneCanRepetitionRunEvidence",
    "eeTimedZoneCanCorruptionRunEvidence",
    "eeTimedZoneCanLinkDownRunEvidence",
    "eeTimedDirectCanLossRunEvidence",
    "eeTimedDirectCanDelayRunEvidence",
    "eeTimedDirectCanRepetitionRunEvidence",
    "eeTimedDirectCanCorruptionRunEvidence",
    "eeTimedDirectCanLinkDownRunEvidence",
    "eeTimedTopologyAndConfigInspectionEvidence",
    "eeTimedTransitDetectionPartsAnalysisEvidence",
]

GUIDE_HEADING = "## Verification and evidence (Phase 10, slices 10a and 10b)"
GUIDE_LINK = "../../textual-notation-of-model/packages/features/ee/ee_network_timing_verification_evidence.sysml"
GUIDE_STATUS = (
    "**Status: Phases 0 to 10 (framing through variability configuration and "
    "Phase 10 verification and evidence, slices 10a and 10b), proposal.**"
)
GUIDE_NEXT = (
    "The next model obligation is **Phase 11**: the baseline decision, gap dispositions and "
    "lifecycle admission judgment (`incrementHasBaselineDecision`, "
    "`baselineDecisionStatesDisposition` and `openGapStatesDisposition`)."
)


def _raw(path: Path = SLICE) -> str:
    assert path.exists(), f"missing file: {path}"
    return path.read_text(encoding="utf-8")


def _code(path: Path = SLICE) -> str:
    return strip_comments(_raw(path))


def _flat(text: str) -> str:
    return " ".join(text.split())


def test_the_charter_names_phase_10_after_phase_9() -> None:
    charter = braced_body(_code(FRAMING), "item eeNetworkTimingCharter : IncrementCharter")
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter, re.S)
    assert artifacts
    names = re.findall(r'"([^"]+)"', artifacts.group(1))
    assert names.index(PACKAGE) == names.index(PREV_PACKAGE) + 1
    assert names[-1] == PACKAGE
    assert names.count(PACKAGE) == 1
    assert re.search(rf"\bpackage\s+{PACKAGE}\s*\{{", _code())


def test_bounded_enums_total_verdict_map_and_evidence_schemas_and_retained_instances() -> None:
    code = _code()
    for enum_name, expected in (
        ("EETimedVehicleNetworkScenarioIdentity", SCENARIOS),
        ("EETimedVehicleNetworkRouteIdentity", ROUTES),
        ("EETimedTrafficShapingMode", SHAPING_MODES),
        ("EETimedClockTestCondition", CLOCK_CONDITIONS),
        ("EETimedVehicleNetworkEvidenceOutcome", OUTCOMES),
    ):
        body = braced_body(code, f"enum def {enum_name}")
        literals = re.findall(r"(?m)^\s*(\w+)\s*;", body)
        assert literals == expected, (enum_name, literals)

    calc = braced_body(code, "calc def MapEETimedVehicleNetworkEvidenceOutcomeToVerdict")
    assert _flat(calc) == (
        "in outcome : EETimedVehicleNetworkEvidenceOutcome; "
        "return verdict : VerdictKind = "
        "if outcome == EETimedVehicleNetworkEvidenceOutcome::passBoundedVerification? VerdictKind::pass "
        "else if outcome == EETimedVehicleNetworkEvidenceOutcome::passBoundedValidation? VerdictKind::pass "
        "else if outcome == EETimedVehicleNetworkEvidenceOutcome::failObservedBehavior? VerdictKind::fail "
        "else if outcome == EETimedVehicleNetworkEvidenceOutcome::errorEvidence? VerdictKind::error "
        "else VerdictKind::inconclusive;"
    )

    run_schema = braced_body(code, "item def RetainedEETimedVehicleNetworkRunEvidence")
    run_attrs = re.findall(r"(?m)^\s*attribute\s+(\w+)\s*:", run_schema)
    assert run_attrs == RUN_EVIDENCE_ATTRS
    assert len(re.findall(r"\battribute\b", run_schema)) == len(RUN_EVIDENCE_ATTRS)

    insp_schema = braced_body(code, "item def RetainedEETimedVehicleNetworkRealizationInspection")
    insp_attrs = re.findall(r"(?m)^\s*attribute\s+(\w+)\s*:", insp_schema)
    assert insp_attrs == INSPECTION_EVIDENCE_ATTRS
    assert len(re.findall(r"\battribute\b", insp_schema)) == len(INSPECTION_EVIDENCE_ATTRS)

    # Pin exact top-level item definitions and item usages so no rogue evidence instance can sneak in.
    top_item_defs = re.findall(r"(?m)^  item\s+def\s+(\w+)\b", code)
    assert top_item_defs == [
        "RetainedEETimedVehicleNetworkRunEvidence",
        "RetainedEETimedVehicleNetworkRealizationInspection",
        "EENetworkTimingClaim",
        "EENetworkTimingArgument",
        "EENetworkTimingCounterClaim",
    ]
    top_items = re.findall(r"(?m)^  item\s+(?!def\b)(?:<'[^']+'>\s+)?(\w+)\b", code)
    assert top_items == [
        "gapEETimingVerificationEnvironmentOpen",
        *RETAINED_EVIDENCE_ITEMS,
        *CLAIMS,
        *ARGUMENTS,
        *(cc for cc, _ in COUNTER_CLAIMS),
    ]
    for n in range(20, 46):
        assert f"EVID-EE-{n:03d}." in _raw(SLICE), f"missing EVID-EE-{n:03d}"

    needs_code = _code(NEEDS)
    statuses = re.findall(r"attribute\s*:>>\s*verificationStatus\s*=\s*(VVStatus::\w+)\s*;", needs_code)
    assert statuses == ["VVStatus::Completed"] * len(CASES)


def test_verification_bench_binds_ee_config_002_and_tracks_open_system_2_environment() -> None:
    code = _code()
    bench = braced_body(code, "part def EETimedVehicleNetworkVerificationBench")
    assert "ref part eeTimedSystem1ConfiguredProduct :> DE4SDV_EENetworkTimingVariabilityConfiguration::configuredProduct;" in _flat(bench)
    assert (
        "ref part eeTimedVerifiedNetwork :> DE4SDV_EENetworkTimingFraming::eeTimedVehicleNetworkSystem "
        "= eeTimedSystem1ConfiguredProduct.eeTimedSoftwareRealization;"
    ) in _flat(bench)
    assert len(re.findall(r"\bpart\b", bench)) == 2
    assert "part eeTimedVehicleNetworkVerificationBench : EETimedVehicleNetworkVerificationBench;" in code
    assert "item gapEETimingVerificationEnvironmentOpen : IncrementGap {" in code

    vsys = braced_body(code, "part eeTimedVehicleNetworkVerificationSystem")
    performs = re.findall(r"(?m)^\s*perform\s+(\w+)\s*;", vsys)
    assert performs == [c[1] for c in CASES]
    assert len(re.findall(r"\bperform\b", vsys)) == len(CASES)

    flat_code = _flat(code)
    for dep_name, (src, dst) in ENVIRONMENT_DEPENDENCIES.items():
        assert f"dependency {dep_name} from {src} to {dst};" in flat_code, dep_name


def test_thirteen_verification_cases_verify_req_ee_011_to_023_one_to_one_with_exact_methods() -> None:
    code = _code()
    needs_code = _code(NEEDS)

    # Every requirement in INC-EE-002 has an exact 1:1 verification case.
    req_decls = re.findall(r"requirement\s+<'REQ-EE-(\d+)'>\s+(\w+)\s*:", needs_code)
    assert [name for _, name in req_decls] == [c[3] for c in CASES]

    vc_defs = re.findall(r"(?m)^  verification\s+def\s+(\w+)\s*\{", code)
    assert vc_defs == [c[2] for c in CASES]
    assert len(re.findall(r"\bverification\s+def\b", code)) == len(CASES)

    vc_usages = re.findall(r"(?m)^  verification\s+<'([A-Z-]+-\d+)'>\s+(\w+)\s*:\s*(\w+)\s*\{", code)
    assert vc_usages == [(c[0], c[1], c[2]) for c in CASES]
    assert len(re.findall(r"(?m)^  verification\s+(?!def\b)", code)) == len(CASES)

    # Zero satisfy relationships anywhere in Phase 10a.
    assert not re.search(r"\bsatisfy\b", code)

    for vc_id, usage_name, def_name, req_name, collect_method, usage_method in CASES:
        # Match Phase 5 requirement verificationMethod exactly.
        req_body = braced_body(needs_code, f"requirement <'REQ-EE-{vc_id.split('-')[-1]}'> {req_name}")
        m_req = re.search(r'attribute\s*:>>\s*verificationMethod\s*=\s*"(\w+)"\s*;', req_body)
        assert m_req and m_req.group(1) == collect_method, (vc_id, req_name, m_req)

        # Check verification definition structure.
        dbody = braced_body(code, f"verification def {def_name}")
        assert "subject verifiedBench : EETimedVehicleNetworkVerificationBench;" in dbody, def_name
        assert (
            f"verify {req_name} {{ subject timedVehicleNetwork = verifiedBench.eeTimedVerifiedNetwork; }}"
            in _flat(dbody)
        ), def_name
        assert len(re.findall(r"\bverify\b", dbody)) == 1, def_name
        collect_body = braced_body(dbody, "action collectData")
        assert f"@VerificationMethod{{ kind = {collect_method}; }}" in _flat(collect_body), def_name
        if collect_method == "inspect":
            assert "out item retainedEvidence : RetainedEETimedVehicleNetworkRealizationInspection;" in collect_body
        elif collect_method == "analyze":
            assert "out item retainedInspection : RetainedEETimedVehicleNetworkRealizationInspection;" in collect_body
            assert "out item retainedRunEvidence : RetainedEETimedVehicleNetworkRunEvidence;" in collect_body
        else:
            assert "out item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence;" in collect_body
        process_body = braced_body(dbody, "action processData")
        assert "@VerificationMethod{ kind = analyze; }" in _flat(process_body), def_name
        if collect_method == "inspect":
            assert (
                "in item retainedEvidence : RetainedEETimedVehicleNetworkRealizationInspection = collectData.retainedEvidence;"
                in _flat(process_body)
            ), def_name
        elif collect_method == "analyze":
            assert (
                "in item retainedInspection : RetainedEETimedVehicleNetworkRealizationInspection = collectData.retainedInspection;"
                in _flat(process_body)
            ), def_name
            assert (
                "in item retainedRunEvidence : RetainedEETimedVehicleNetworkRunEvidence = collectData.retainedRunEvidence;"
                in _flat(process_body)
            ), def_name
        else:
            assert (
                "in item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence = collectData.retainedEvidence;"
                in _flat(process_body)
            ), def_name
        assert "out evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome;" in process_body
        eval_body = braced_body(dbody, "action evaluateData")
        assert "@VerificationMethod{ kind = analyze; }" in _flat(eval_body), def_name
        assert (
            "in evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;"
            in _flat(eval_body)
        ), def_name
        assert "out verdict : VerdictKind = MapEETimedVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);" in eval_body
        assert "return verdict : VerdictKind = evaluateData.verdict;" in dbody

        # Check verification usage structure.
        ubody = braced_body(code, f"verification <'{vc_id}'> {usage_name} : {def_name}")
        assert f"@VerificationMethod{{ kind = {usage_method}; }}" in _flat(ubody), vc_id
        assert "subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;" in ubody, vc_id


def test_assurance_claims_arguments_counter_claims_and_view_frame_ee_timing_verdict_concern() -> None:
    code = _code()
    flat_code = _flat(code)

    assert "item def EENetworkTimingClaim :> AssuranceClaim;" in code
    assert "item def EENetworkTimingArgument :> AssuranceArgument;" in code
    assert "item def EENetworkTimingCounterClaim :> AssuranceCounterClaim;" in code

    claims = re.findall(r"(?m)^  item\s+(\w+)\s*:\s*EENetworkTimingClaim\s*\{", code)
    assert claims == CLAIMS
    arguments = re.findall(r"(?m)^  item\s+(\w+)\s*:\s*EENetworkTimingArgument\s*\{", code)
    assert arguments == ARGUMENTS
    counter_claims = re.findall(r"(?m)^  item\s+(\w+)\s*:\s*EENetworkTimingCounterClaim\s*\{", code)
    assert counter_claims == [cc for cc, _target in COUNTER_CLAIMS]

    for item_name, item_type in (
        *((c, "EENetworkTimingClaim") for c in CLAIMS),
        *((a, "EENetworkTimingArgument") for a in ARGUMENTS),
        *((cc, "EENetworkTimingCounterClaim") for cc, _ in COUNTER_CLAIMS),
    ):
        body = braced_body(code, f"item {item_name} : {item_type}")
        assert "ref part :>> claimSubject : EETimedVehicleNetworkVerificationBench;" in body, item_name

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
        + 3  # System 2 bench topology realization, configured-product, and stream bindings
        + len(CLAIM_SUPPORT_DEPS)
        + len(ARGUMENT_CASE_CITATIONS)
        + len(COUNTER_CLAIMS)
    )
    assert len(re.findall(r"\bdependency\b", code)) == expected_total_deps

    views = re.findall(r"(?m)^  view\s+(\w+)(?:\s*:\s*[\w:]+)?\s*\{", code)
    assert views == ["eeNetworkTimingAssuranceView", "eeNetworkTimingVerificationCasesView"]
    vbody = braced_body(code, "view eeNetworkTimingAssuranceView")
    assert re.search(
        r"viewpoint\s+eeNetworkTimingAssuranceViewpoint\s*:\s*ArgumentationAssuranceViewpoint\s*\{\s*"
        r"frame\s+eeTimingVerdictConcern\s*;\s*\}",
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
        "RetainedEETimedVehicleNetworkRunEvidence",
        "RetainedEETimedVehicleNetworkRealizationInspection",
        *RETAINED_EVIDENCE_ITEMS,
        "EETimedVehicleNetworkVerificationBench",
        "gapEETimingVerificationEnvironmentOpen",
        *(target for _, target in COUNTER_CLAIMS if target != "gapEETimingVerificationEnvironmentOpen"),
        *CLAIM_SUPPORT_DEPS,
        *ARGUMENT_CASE_CITATIONS,
        *(f"{cc}BoundTo" for cc, _ in COUNTER_CLAIMS),
    ]
    actual_exposed = re.findall(r"\bexpose\s+([^;]+);", vbody)
    assert actual_exposed == required_exposed

    # Verification-case definition table view and concern.
    concerns = re.findall(r"(?m)^  concern\s+(\w+)\s*:\s*(\w+)\s*\{", code)
    assert concerns == [
        ("eeNetworkTimingVerificationCasesConcern", "VerificationCaseDefinitionConcern")
    ]
    cbody = braced_body(code, "concern eeNetworkTimingVerificationCasesConcern : VerificationCaseDefinitionConcern")
    assert set(re.findall(r"\bstakeholder\s+\w+\s*:\s*(\w+)\s*;", cbody)) == {
        "VerificationEngineer",
        "SystemsEngineer",
        "OpenSourceReviewer",
    }
    tbody = braced_body(code, "view eeNetworkTimingVerificationCasesView : TVD::TableView")
    assert re.search(
        r"viewpoint\s+eeNetworkTimingVerificationCasesViewpoint\s*:\s*VerificationCaseDefinitionViewpoint\s*\{\s*"
        r"frame\s+eeNetworkTimingVerificationCasesConcern\s*;\s*\}",
        tbody,
    )
    assert re.findall(r"\bexpose\s+([^;]+);", tbody) == [c[1] for c in CASES]

    import test_views_per_phase as vpp
    assert not any(inc == "INC-EE-002" for inc, _v in vpp.KNOWN_DEVIATIONS)


def test_system_2_timed_bench_runtime_topology_binds_phase_8_nodes_links_and_profiles() -> None:
    code = _code()
    flat_code = _flat(code)

    for dep_name, src, dst in (
        (
            "eeTimedBenchTopologyRealizesVerificationSystem",
            "eeTimedBenchRuntimeTopology",
            "eeTimedVehicleNetworkVerificationSystem",
        ),
        (
            "eeTimedBenchTopologyBindsConfiguredProduct",
            "eeTimedBenchRuntimeTopology",
            "DE4SDV_EENetworkTimingVariabilityConfiguration::configuredProduct",
        ),
        (
            "eeTimedBenchStreamFromDrivingEvidence",
            "eeTimedBenchRuntimeTopology",
            "slowerAt30FirstRunEvidence",
        ),
    ):
        assert f"dependency {dep_name} from {src} to {dst};" in flat_code, dep_name

    topo = braced_body(code, "part eeTimedBenchRuntimeTopology : EETimedBenchRuntimeTopology")
    assert 'attribute :>> vxedgeVersion = "0.35.1";' in topo
    assert 'attribute :>> vehicleName = "de4sdv-ee-inc-002";' in topo
    assert 'attribute :>> ethernetBridge = "vxbr1";' in topo
    assert 'attribute :>> ethernetSubnet = "10.78.0.0/24";' in topo

    # All four System 1 compute nodes bound via ReferenceSubsetting (never redeclared).
    for part_name, phys_node in (
        ("centralNodeDeployment", "eeTimedCentralComputer"),
        ("actuationZoneNodeDeployment", "eeTimedActuationZoneController"),
        ("otherZoneNodeDeployment", "eeTimedOtherZoneController"),
        ("actuationEcuNodeDeployment", "eeTimedActuationECU"),
    ):
        pbody = braced_body(topo, f"part :>> {part_name}")
        assert (
            f"ref part realizedNode references eeTimedVehicleNetworkPhysicalSystem.{phys_node};"
            in _flat(pbody)
        ), part_name

    # All four System 1 network links bound via ReferenceSubsetting.
    for part_name, phys_link in (
        ("ethernetBackboneDeployment", "eeTimedEthernetBackbone"),
        ("actuationZoneCanDeployment", "eeTimedActuationZoneCANFDBus"),
        ("otherZoneCanDeployment", "eeTimedOtherZoneCANFDBus"),
        ("directCanDeployment", "eeTimedDirectCANFDLink"),
    ):
        pbody = braced_body(topo, f"part :>> {part_name}")
        assert (
            f"ref part realizedLink references eeTimedVehicleNetworkPhysicalSystem.{phys_link};"
            in _flat(pbody)
        ), part_name

    # Shaping, competing load, clock-sync, and 24-run campaign schedule profiles.
    shaping = braced_body(topo, "part :>> shapingProfile")
    assert 'attribute :>> shapingDiscipline = "ieee_8021q_strict_priority_vlan_pcp";' in shaping
    assert 'attribute :>> linuxQdisc = "tc_htb_shared_10mbps_strict_priority";' in shaping
    assert "attribute :>> sharedBackboneRateMbps = 10;" in shaping
    assert 'attribute :>> timestampingMode = "SO_TIMESTAMPING_SOFTWARE";' in shaping

    load = braced_body(topo, "part :>> competingLoadProfile")
    assert "attribute :>> commandCountPerRun = 200;" in load
    assert "attribute :>> commandCadenceMs = 100;" in load
    assert "attribute :>> backgroundPacketBytes = 1400;" in load
    assert "attribute :>> minimumBackgroundCarriagePercent = 80;" in load

    sync = braced_body(topo, "part :>> clockSyncProfile")
    assert 'attribute :>> ethernetSyncProtocol = "ieee_8021as_gptp_software_servo";' in sync
    assert 'attribute :>> canSyncProtocol = "autosar_cantsyn_sync_followup_software_servo";' in sync
    assert "attribute :>> commandCanFrameId = 291;" in sync
    assert "attribute :>> clockOffsetToleranceMs = 5;" in sync
    assert "attribute :>> injectedOffsetMagnitudeMs = 150;" in sync
    assert "attribute :>> stopAbsenceThresholdMs = 200;" in sync
    assert "attribute :>> stopOnsetCeilingMs = 300;" in sync

    # Route and background path specs list only deployed internal System 1 nodes and links.
    zone_route = braced_body(topo, "part :>> zoneRouteSpec")
    assert (
        '("eeTimedCentralComputer", "eeTimedEthernetBackbone", "eeTimedActuationZoneController", '
        '"eeTimedActuationZoneCANFDBus", "eeTimedActuationECU")'
    ) in _flat(zone_route)
    direct_route = braced_body(topo, "part :>> directRouteSpec")
    assert '("eeTimedCentralComputer", "eeTimedDirectCANFDLink", "eeTimedActuationECU")' in _flat(direct_route)
    bg_path = braced_body(topo, "part :>> backgroundPathSpec")
    assert '("eeTimedCentralComputer", "eeTimedEthernetBackbone", "eeTimedOtherZoneController")' in _flat(bg_path)
    assert "eeTimedNonActuationDestination" not in bg_path

    sched = braced_body(topo, "part :>> campaignSchedule")
    assert "attribute :>> totalJudgedRuns = 24;" in sched
    assert "attribute :>> shapedZoneRuns = 1;" in sched
    assert "attribute :>> unshapedControlRuns = 1;" in sched
    assert "attribute :>> directRouteRuns = 1;" in sched
    assert "attribute :>> clockSyncAndOffsetRuns = 6;" in sched
    assert "attribute :>> faultRuns = 15;" in sched
    assert "attribute :>> delayFaultMs = 300;" in sched

    stream = braced_body(topo, "part :>> recordedCommandStreamBinding")
    assert 'attribute :>> sourceIncrement = "INC-DRIVING-002";' in stream
    assert 'attribute :>> streamSha256 = "19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6";' in stream
    assert "attribute :>> replayedCommandCountPerRun = 200;" in stream

    config_roles = re.findall(r'part\s*:>>\s*(\w+ConfigRole)\s*\{', topo)
    assert len(config_roles) == 11, config_roles


def test_naming_lexical_hygiene_and_unique_top_level_names() -> None:
    raw = _raw(SLICE)
    code = _code(SLICE)
    guide_p10 = _raw(GUIDE).split(GUIDE_HEADING, 1)[1].split("\n## ", 1)[0]

    assert check_naming.check_identifier_tokens_in_text(raw, display_path=SLICE.name, suffix=".sysml") == []
    assert check_naming.check_identifier_tokens_in_text(_raw(GUIDE), display_path=GUIDE.name, suffix=".md") == []
    assert not re.search(r"CRC-?32", guide_p10, re.I)

    for label, text in ((SLICE.name, raw), ("guide Phase 10 section", guide_p10)):
        assert not APPROVAL.findall(text), (label, APPROVAL.findall(text))
        assert not DATED.findall(text), (label, DATED.findall(text))
        assert not CLAUSE_NUMBER.findall(text), (label, CLAUSE_NUMBER.findall(text))
        assert not re.search(r"\b[123][ab]\b", text), label
        assert not re.search(r"\bEE-P\d+\b", text), label
        assert not re.search(r"(?i)\b(?:the owner said|owner's words|in his words|he said)\b", text), label
        assert not re.search(r"(?i)\b(?:issue|pull request|PR)\s*#?\d+|#\d{2,}", text), label

    code_no_strings = re.sub(r'"(?:[^"\\]|\\.)*"', '""', code)
    assert not re.search(r"\b(?:realizedBy|validatedBy|constrainedBy|satisfy)\b", code_no_strings)
    assert all(ord(ch) < 128 for ch in code_no_strings), "non-ASCII character in SysML code"

    decl = re.compile(
        r"(?m)^  (?:enum|calc|item|part|verification|requirement|dependency|view)"
        r"(?:\s+def)?\s+(?:<'[^']+'>\s+)?(\w+)\b"
    )
    body = braced_body(code, f"package {PACKAGE}")
    declared = set(decl.findall(body))
    assert len(declared) >= 75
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
        "Phase 10 verification cases (`VC-EE-011` to `VC-EE-023`) and System 2 timed "
        "bench deployment model. Also holds 26 retained evidence records (`EVID-EE-020` to `EVID-EE-045`), "
        "assurance structure and two review views."
    ) in frame_sec

    assert guide.count(GUIDE_HEADING + "\n") == 1
    assert guide.index("## Variability and configuration (Phase 9)") < guide.index(GUIDE_HEADING) \
        < guide.index("## What the framing already records as open")
    raw_section = guide.split(GUIDE_HEADING, 1)[1].split("\n## ", 1)[0]
    assert f"]({GUIDE_LINK})" in raw_section
    assert all(len(line) <= 78 or "](" in line for line in raw_section.splitlines()), "the guide wraps at 78"
    section = _flat(raw_section)
    for token in (
        PACKAGE,
        "VC-EE-011",
        "VC-EE-023",
        "REQ-EE-011",
        "REQ-EE-020",
        "REQ-EE-023",
        "EE-CONFIG-002",
        "zoneControllerRoute",
        "directLinkRoute",
        "SC-EE-008",
        "SC-EE-012",
        "RetainedEETimedVehicleNetworkRunEvidence",
        "RetainedEETimedVehicleNetworkRealizationInspection",
        "VVStatus::Completed",
        "EVID-EE-020",
        "EVID-EE-045",
        "ee-timed-c2-20261206",
        "eb23f669",
        "gapEETimingVerificationEnvironmentOpen",
        "eeNetworkTimingAssuranceView",
        "eeNetworkTimingVerificationCasesView",
        "eeNetworkTimingVerificationCasesConcern",
        "eeTimedBenchRuntimeTopology",
        "eeTimingVerdictConcern",
        "tests/test_ee_network_timing_verification_evidence.py",
        "tests/test_ee_network_timing_c2_evidence.py",
    ):
        assert token in section, token

    flat = _flat(guide)
    assert flat.count(GUIDE_STATUS) == 1
    nxt = _flat(guide.split("## Next obligation and execution limits", 1)[1].split("\n## ", 1)[0])
    assert nxt.count(GUIDE_NEXT) == 1
    assert flat.count("The next model obligation is") == 1
    check = _flat(guide.split("## Check the framing change", 1)[1])
    assert "tests/test_ee_network_timing_verification_evidence.py" in check
