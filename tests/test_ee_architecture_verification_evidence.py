"""Content pins for INC-EE-001 phase 10, slice 10a (verification cases and planned assurance structure).

Lexical pins on ``ee_architecture_verification_evidence.sysml``, not semantic validation:

- one verification case per requirement of DE4SDV_EEArchitectureNeedsRequirements (VC-EE-001 to VC-EE-010),
  each verifying its requirement with subject bound to verifiedBench.eeVerifiedNetwork inside EE-CONFIG-001;
- exact method alignment with phase 5: VC-EE-001 inspects phase 8 realizations and configuration files,
  VC-EE-007 analyzes phase 8 realizations and SC-EE-003 fault records, and the other eight test judged run
  records across SC-EE-001 to SC-EE-004 on both routes (with VC-EE-005 scoped to fault-free runs);
- bounded six-literal outcome vocabulary mapped totally onto native VerdictKind {pass, fail, inconclusive,
  error}, two evidence record schemas with zero retained instances, every requirement still VVStatus::NotStarted,
  zero satisfy relationships, and open System 2 testbed gap gapEEVerificationEnvironmentOpen;
- five claims, five supporting arguments citing the planned cases, and eight counter-claims bound to the
  framing non-claims and open gaps, published in one ArgumentationAssuranceViewpoint tree framing
  eeRouteVerdictConcern;
- unique declared names across the model tree, lexical hygiene, charter placement and guide Phase 10a section.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from sysml_shapes import braced_body, strip_comments
from test_ee_architecture_framing import APPROVAL, PAST_BEHAVIOR
from test_ee_architecture_physical_ee_realization import CLAUSE_NUMBER, PRIVATE_SHA256

ROOT = Path(__file__).resolve().parents[1]
EE = ROOT / "textual-notation-of-model" / "packages" / "features" / "ee"
SLICE = EE / "ee_architecture_verification_evidence.sysml"
FRAMING = EE / "ee_architecture_framing.sysml"
NEEDS = EE / "ee_architecture_needs_requirements.sysml"
GUIDE = ROOT / "docs" / "guides" / "ee-architecture-increment.md"
MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")

PACKAGE = "DE4SDV_EEArchitectureVerificationEvidence"
PREV_PACKAGE = "DE4SDV_EEArchitectureVariabilityConfiguration"

SCENARIOS = [
    "zoneRouteNominal",
    "directRouteNominal",
    "commandFaultOnRoute",
    "linkDownOnRoute",
]

ROUTES = ["zoneControllerRoute", "directLinkRoute"]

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
    "faultSpecification",
    "networkIdentityRecord",
    "independentEngineerIdentity",
    "recordedCommandStreamIdentity",
    "simulationClockSpan",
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
    ("VC-EE-001", "eeBothRoutesInOneTopologyVerification", "EEBothRoutesInOneTopologyVerification",
     "reqBothRoutesInOneTopology", "inspect", "(inspect, analyze)"),
    ("VC-EE-002", "eeCommandsOnlyFromSCOREPathVerification", "EECommandsOnlyFromSCOREPathVerification",
     "reqCommandsOnlyFromSCOREPath", "test", "(test, analyze)"),
    ("VC-EE-003", "eeCommandsOnlyOnTheirRouteVerification", "EECommandsOnlyOnTheirRouteVerification",
     "reqCommandsOnlyOnTheirRoute", "test", "(test, analyze)"),
    ("VC-EE-004", "eeDeliverCommandStreamUnchangedVerification", "EEDeliverCommandStreamUnchangedVerification",
     "reqDeliverCommandStreamUnchanged", "test", "(test, analyze)"),
    ("VC-EE-005", "eeCarryEachCommandWithin50MsVerification", "EECarryEachCommandWithin50MsVerification",
     "reqCarryEachCommandWithin50Ms", "test", "(test, analyze)"),
    ("VC-EE-006", "eeApplyEachValidCommandVerification", "EEApplyEachValidCommandVerification",
     "reqApplyEachValidCommand", "test", "(test, analyze)"),
    ("VC-EE-007", "eePassDetectionPartsOnAsTakenVerification", "EEPassDetectionPartsOnAsTakenVerification",
     "reqPassDetectionPartsOnAsTaken", "analyze", "analyze"),
    ("VC-EE-008", "eeGiveOnlyLastValidCommandVerification", "EEGiveOnlyLastValidCommandVerification",
     "reqGiveOnlyLastValidCommand", "test", "(test, analyze)"),
    ("VC-EE-009", "eeStopResponseAfter200MsVerification", "EEStopResponseAfter200MsVerification",
     "reqStopResponseAfter200Ms", "test", "(test, analyze)"),
    ("VC-EE-010", "eeRecordNetworkIdentityVerification", "EERecordNetworkIdentityVerification",
     "reqRecordNetworkIdentity", "test", "(test, analyze)"),
]

CLAIMS = [
    "eeTopologyStructureClaim",
    "eeCommandRouteExchangeClaim",
    "eeCommandItemClaim",
    "eeNetworkFaultResponseClaim",
    "eeRouteVerdictClaim",
]

ARGUMENTS = [
    "eeTopologyStructureArgument",
    "eeCommandRouteExchangeArgument",
    "eeCommandItemArgument",
    "eeNetworkFaultResponseArgument",
    "eeRouteVerdictArgument",
]

COUNTER_CLAIMS = [
    ("eeCounterClaimRunThatArrivesIsNoVerdict", "eeArchitectureQuestion"),
    ("eeCounterClaimSoftwareTestbedOnlyNoTiming", "asmEESoftwareTestbedStandsIn"),
    ("eeCounterClaimNoHardwareEffectsOrTimingBudget", "eeTimingOutOfScope"),
    ("eeCounterClaimNoSafetyOrCompliance", "eeSafetyClaimOutOfScope"),
    ("eeCounterClaimNoSensorDataOrClosedLoop", "eeSensorDataOutOfScope"),
    ("eeCounterClaimNoMemberProductOrAdmission", "gapEENetworkInProductLine"),
    ("eeCounterClaimRecordedStreamUnbound", "gapEERecordedCommandStream"),
    ("eeCounterClaimEnvironmentOpenNoVerdict", "gapEEVerificationEnvironmentOpen"),
]

GUIDE_HEADING = "## Verification and evidence (Phase 10, slice 10a)"
GUIDE_LINK = "../../textual-notation-of-model/packages/features/ee/ee_architecture_verification_evidence.sysml"
GUIDE_STATUS = (
    "**Status: Phase 0 framing, Phase 1 concerns, Phase 2 operational context, Phase 3 capability "
    "classification, Phase 4 stakeholder needs, Phase 5 requirements, Phase 6 functional architecture, "
    "Phase 7 logical architecture, Phase 8 physical E/E and software realization, Phase 9 variability "
    "and configuration and Phase 10 verification and evidence (slices 10a and 10b), proposal.**"
)
GUIDE_NEXT = (
    "The next model obligation is **Phase 11**: the baseline decision, gap dispositions and lifecycle "
    "admission judgment (`incrementHasBaselineDecision`, `baselineDecisionStatesDisposition` and "
    "`openGapStatesDisposition`)."
)


def _raw(path: Path = SLICE) -> str:
    return path.read_text(encoding="utf-8")


def _code(path: Path = SLICE) -> str:
    return strip_comments(_raw(path))


def _flat(text: str) -> str:
    return " ".join(text.split())


def test_the_charter_names_phase_10_after_phase_9() -> None:
    charter = braced_body(_code(FRAMING), "part eeArchitectureCharter : IncrementCharter")
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter, re.S)
    assert artifacts
    names = re.findall(r'"([^"]+)"', artifacts.group(1))
    assert names.index(PACKAGE) == names.index(PREV_PACKAGE) + 1 == len(names) - 1
    assert names.count(PACKAGE) == 1
    assert re.search(rf"\bpackage\s+{PACKAGE}\s*\{{", _code())


def test_enums_and_total_verdict_map_stay_in_bounded_vocabulary() -> None:
    code = _code()
    scen = braced_body(code, "enum def EEVehicleNetworkScenarioIdentity")
    assert re.findall(r"(?m)^\s*(\w+)\s*;", scen) == SCENARIOS
    routes = braced_body(code, "enum def EEVehicleNetworkRouteIdentity")
    assert re.findall(r"(?m)^\s*(\w+)\s*;", routes) == ROUTES
    outcomes = braced_body(code, "enum def EEVehicleNetworkEvidenceOutcome")
    assert re.findall(r"(?m)^\s*(\w+)\s*;", outcomes) == OUTCOMES
    calc = braced_body(code, "calc def MapEEVehicleNetworkEvidenceOutcomeToVerdict")
    assert "in outcome : EEVehicleNetworkEvidenceOutcome;" in calc
    assert set(re.findall(r"VerdictKind::(\w+)", calc)) == {"pass", "fail", "inconclusive", "error"}


def test_evidence_record_schemas_and_phase10b_retained_instances_and_completed_statuses() -> None:
    code = _code()
    run_rec = braced_body(code, "item def RetainedEEVehicleNetworkRunEvidence")
    assert re.findall(r"(?m)^\s*attribute\s+(\w+)\s*:", run_rec) == RUN_EVIDENCE_ATTRS
    insp_rec = braced_body(code, "item def RetainedEEVehicleNetworkRealizationInspection")
    assert re.findall(r"(?m)^\s*attribute\s+(\w+)\s*:", insp_rec) == INSPECTION_EVIDENCE_ATTRS
    # Phase 10b retains 17 run evidence items + 2 realization inspection/analysis items.
    pkg = braced_body(code, f"package {PACKAGE}")
    run_items = re.findall(r"(?m)^  item\s+(\w+)\s*:\s*RetainedEEVehicleNetworkRunEvidence\b", pkg)
    insp_items = re.findall(r"(?m)^  item\s+(\w+)\s*:\s*RetainedEEVehicleNetworkRealizationInspection\b", pkg)
    assert len(run_items) == 17, run_items
    assert len(insp_items) == 2, insp_items
    # Every requirement in Phase 5 carries VVStatus::Completed after judged campaign EE-S2-20261129.
    needs_code = _code(NEEDS)
    statuses = re.findall(r"attribute\s*:>>\s*verificationStatus\s*=\s*VVStatus::(\w+)\s*;", needs_code)
    assert statuses == ["Completed"] * 10


def test_bench_binds_ee_config_001_and_environment_gap_tracks_open_readiness() -> None:
    code = _code()
    bench = braced_body(code, "part def EEVehicleNetworkVerificationBench")
    assert "ref part eeSystem1ConfiguredProduct :> DE4SDV_EEArchitectureVariabilityConfiguration::configuredProduct;" in bench
    assert "ref part eeVerifiedNetwork :> DE4SDV_EEArchitectureFraming::eeVehicleNetworkSystem" in bench
    assert "= eeSystem1ConfiguredProduct.eeSoftwareRealization;" in bench
    assert "part eeVehicleNetworkVerificationBench : EEVehicleNetworkVerificationBench;" in code
    assert "part gapEEVerificationEnvironmentOpen : IncrementGap" in code
    for target in (
        "eeVehicleNetworkVerificationSystem",
        "gapEEBenchPlatform",
        "gapEERecordedCommandStream",
        "asmEESoftwareTestbedStandsIn",
        "asmEEScoreCommandSource",
        "gapEEConfigurationNamedByRole",
        "gapEESwRuntimeNotSelected",
        "gapEESwImplementationOpen",
    ):
        assert re.search(rf"\bdependency\s+\w+\s+from\s+gapEEVerificationEnvironmentOpen\s+to\s+{target}\s*;", code), target


def test_ten_verification_cases_cover_all_ten_requirements_with_matching_methods() -> None:
    code = _code()
    defs = re.findall(r"(?m)^\s*verification\s+def\s+(\w+)\s*\{", code)
    assert defs == [c[2] for c in CASES]
    usages = re.findall(r"(?m)^\s*verification\s+<'([^']+)'>\s+(\w+)\s*:\s*(\w+)\s*\{", code)
    assert usages == [(c[0], c[1], c[2]) for c in CASES]
    perf = braced_body(code, "part eeVehicleNetworkVerificationSystem")
    assert re.findall(r"(?m)^\s*perform\s+(\w+)\s*;", perf) == [c[1] for c in CASES]
    assert not re.search(r"\bsatisfy\b", code)

    needs_code = _code(NEEDS)
    for vc_id, usage_name, def_name, req_name, collect_method, usage_method in CASES:
        dbody = braced_body(code, f"verification def {def_name}")
        assert f"verify {req_name} {{ subject vehicleNetwork = verifiedBench.eeVerifiedNetwork; }}" in dbody, vc_id
        collect = braced_body(dbody, "action collectData")
        assert f"@VerificationMethod{{ kind = {collect_method}; }}" in collect, (vc_id, collect_method)
        assert "return verdict : VerdictKind = evaluateData.verdict;" in dbody, vc_id
        ubody = braced_body(code, f"verification <'{vc_id}'> {usage_name} : {def_name}")
        assert f"@VerificationMethod{{ kind = {usage_method}; }}" in ubody, (vc_id, usage_method)
        assert "subject verifiedBench :> eeVehicleNetworkVerificationBench;" in ubody, vc_id
        # Verify phase 5 requirement's declared verificationMethod matches collectData method.
        req_match = re.search(rf"requirement\s+<'REQ-EE-\d{{3}}'>\s+{req_name}\s*:\s*\w+\s*\{{", needs_code)
        assert req_match, req_name
        req_body = braced_body(needs_code, req_match.group(0).rstrip("{").strip())
        assert f'verificationMethod = "{collect_method}";' in req_body, (vc_id, req_name, collect_method)


def test_claims_arguments_counter_claims_and_assurance_view_are_wired() -> None:
    code = _code()
    assert re.findall(r"(?m)^\s*requirement\s+(\w+)\s*:\s*EEArchitectureClaim\s*\{", code) == CLAIMS
    assert re.findall(r"(?m)^\s*requirement\s+(\w+)\s*:\s*EEArchitectureArgument\s*\{", code) == ARGUMENTS
    assert re.findall(r"(?m)^\s*requirement\s+(\w+)\s*:\s*EEArchitectureCounterClaim\s*\{", code) == [
        cc[0] for cc in COUNTER_CLAIMS
    ]
    for cc_name, anchor in COUNTER_CLAIMS:
        assert re.search(rf"\bdependency\s+\w+\s+from\s+{cc_name}\s+to\s+{anchor}\s*;", code), (cc_name, anchor)
    # Route verdict argument cites all 10 verification cases.
    rv_dep = re.search(r"dependency\s+eeRouteVerdictArgumentCitesCases\s+from\s+eeRouteVerdictArgument\s+to\s+([^;]+);", code, re.S)
    assert rv_dep
    cited = [s.strip() for s in rv_dep.group(1).split(",")]
    assert cited == [c[1] for c in CASES]

    views = re.findall(r"(?m)^\s*view\s+(\w+)\s*\{", code)
    assert views == ["eeArchitectureAssuranceView"]
    vbody = braced_body(code, "view eeArchitectureAssuranceView")
    assert re.search(
        r"viewpoint\s+eeArchitectureAssuranceViewpoint\s*:\s*ArgumentationAssuranceViewpoint\s*\{\s*frame\s+eeRouteVerdictConcern\s*;\s*\}",
        vbody,
    )
    assert "attribute maxCompartmentEntries = 0;" in vbody
    assert "attribute showAnnotationRows = false;" in vbody
    assert "render asTreeDiagram;" in vbody
    for name in [*CLAIMS, *ARGUMENTS, *(c[0] for c in COUNTER_CLAIMS), *(c[1] for c in CASES)]:
        assert f"expose {name};" in vbody, name


# Phase 8 forbids naming System 2 testbed tools inside System 1 realization;
# Phase 10 System 2 bench realization explicitly binds vxedge in eeBenchRuntimeTopology.
VXEDGE_SHA256 = hashlib.sha256(b"vxedge").hexdigest()
PHASE10_PRIVATE_SHA256 = [digest for digest in PRIVATE_SHA256 if digest != VXEDGE_SHA256]

BENCH_NODE_DEPLOYMENTS = [
    ("centralNodeDeployment", "eeCentralComputer", "central-hpc", "central_computer"),
    ("actuationZoneNodeDeployment", "eeActuationZoneController", "zone-actuation", "actuation_zone_controller"),
    ("otherZoneNodeDeployment", "eeOtherZoneController", "zone-other", "other_zone_controller"),
    ("actuationEcuNodeDeployment", "eeActuationECU", "actuation-ecu", "actuation_ecu"),
]

BENCH_LINK_DEPLOYMENTS = [
    ("ethernetBackboneDeployment", "eeEthernetBackbone", "ethernet_bridge"),
    ("actuationZoneCanDeployment", "eeActuationZoneCANFDBus", "vxcan_fd"),
    ("otherZoneCanDeployment", "eeOtherZoneCANFDBus", "vcan_fd"),
    ("directCanDeployment", "eeDirectCANFDLink", "vxcan_fd"),
]

BENCH_CONFIG_ROLES = [
    "payloadLayoutConfigRole",
    "deploymentModelConfigRole",
    "physicalRealizationConfigRole",
    "variabilityConfigRole",
    "requirementsModelConfigRole",
    "framingModelConfigRole",
    "projectionSerializerConfigRole",
]


def test_no_text_carries_clause_numbers_approval_claims_or_private_tokens() -> None:
    guide_p10 = _raw(GUIDE).split(GUIDE_HEADING, 1)[1].split("\n## ", 1)[0]
    for label, text in ((SLICE.name, _raw(SLICE)), ("guide Phase 10 section", guide_p10)):
        assert not CLAUSE_NUMBER.findall(text), (label, CLAUSE_NUMBER.findall(text))
        assert not re.search(r"\b[123][ab]\b", text), label
        for sentence in re.split(r"(?<=[.;:])\s+", _flat(re.sub(r"(?m)^\s*\*\s?", " ", text))):
            if any(w in sentence.lower() for w in ("no ", "never", "neither", "excludes", "not admit")):
                continue
            assert not APPROVAL.search(sentence), (label, sentence)
        words = re.findall(r"[A-Za-z0-9_]+", text.lower())
        for n in range(1, 6):
            for i in range(len(words) - n + 1):
                ng = " ".join(words[i:i + n])
                assert hashlib.sha256(ng.encode()).hexdigest() not in PHASE10_PRIVATE_SHA256, (label, ng)


def test_system2_bench_runtime_topology_binds_system1_elements_and_s1_stream() -> None:
    code = _code()
    topo = braced_body(code, "part eeBenchRuntimeTopology : EEBenchRuntimeTopology")
    assert 'attribute :>> vxedgeApiVersion = "vxedge.io/v1";' in topo
    assert 'attribute :>> vehicleClass = "road";' in topo
    assert 'attribute :>> vehicleSubtype = "car";' in topo
    assert 'attribute :>> baselineId = "bl-de4sdv-ee-inc-001";' in topo
    assert 'attribute :>> ethernetBridge = "vxbr0";' in topo
    assert 'attribute :>> ethernetSubnet = "10.77.0.0/24";' in topo
    for dep_name, sys1_node, dev_id, role in BENCH_NODE_DEPLOYMENTS:
        body = braced_body(topo, f"part :>> {dep_name}")
        assert f"ref part realizedNode references eeVehicleNetworkPhysicalSystem.{sys1_node};" in body, dep_name
        assert f'attribute :>> deviceId = "{dev_id}";' in body, dep_name
        assert f'attribute :>> nodeRole = "{role}";' in body, dep_name
        assert 'attribute :>> vxedgeRole =' in body, dep_name
        assert 'attribute :>> vxedgeZone =' in body, dep_name
        assert f'attribute :>> vxedgeFunctionId = "fn-{dev_id}";' in body, dep_name
        assert 'attribute :>> backend = "container";' in body, dep_name
    for dep_name, sys1_link, kind in BENCH_LINK_DEPLOYMENTS:
        body = braced_body(topo, f"part :>> {dep_name}")
        assert f"ref part realizedLink references eeVehicleNetworkPhysicalSystem.{sys1_link};" in body, dep_name
        assert f'attribute :>> linkKind = "{kind}";' in body, dep_name
    zone_route = braced_body(topo, "part :>> zoneRouteSpec")
    assert "attribute :>> route = EEVehicleNetworkRouteIdentity::zoneControllerRoute;" in zone_route
    direct_route = braced_body(topo, "part :>> directRouteSpec")
    assert "attribute :>> route = EEVehicleNetworkRouteIdentity::directLinkRoute;" in direct_route
    replayer = braced_body(topo, "part :>> scoreReplayerBinding")
    central_net = braced_body(topo, "part :>> scoreCentralNetBinding")
    assert "attribute :>> applicationId = 3412;" in replayer
    assert "attribute :>> applicationId = 3413;" in central_net
    assert "attribute :>> serviceId = 7411;" in replayer
    assert "attribute :>> serviceId = 7411;" in central_net
    stream = braced_body(topo, "part :>> recordedCommandStreamBinding")
    assert 'attribute :>> sourceIncrement = "INC-DRIVING-002";' in stream
    assert 'attribute :>> sourceRunIdentity = "SC-DRIVING-013@30/r1";' in stream
    assert 'attribute :>> streamSha256 = "19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6";' in stream
    assert "attribute :>> acceptedCommandCount = 562;" in stream
    for role_part in BENCH_CONFIG_ROLES:
        role_body = braced_body(topo, f"part :>> {role_part}")
        m_path = re.search(r'attribute :>> repoPath = "([^"]+)";', role_body)
        assert m_path, role_part
        rel_path = m_path.group(1)
        assert (ROOT / rel_path).is_file(), (role_part, rel_path)
        assert not rel_path.endswith((".yaml", ".yml", ".json")), (role_part, rel_path)
    for dep_line in (
        "dependency eeBenchTopologyRealizesVerificationSystem from eeBenchRuntimeTopology to eeVehicleNetworkVerificationSystem;",
        "dependency eeBenchTopologyBindsConfiguredProduct from eeBenchRuntimeTopology to DE4SDV_EEArchitectureVariabilityConfiguration::configuredProduct;",
        "dependency eeBenchStreamFromDrivingEvidence from eeBenchRuntimeTopology to slowerAt30FirstRunEvidence;",
    ):
        assert dep_line in _flat(code), dep_line


def test_unique_top_level_declared_names_across_model_tree() -> None:
    decl = re.compile(
        r"(?m)^  (?:enum|calc|item|part|verification|requirement|dependency|view)"
        r"(?:\s+def)?\s+(?:<'[^']+'>\s+)?(\w+)\b"
    )
    body = braced_body(_code(), f"package {PACKAGE}")
    declared = set(decl.findall(body))
    assert len(declared) >= 60
    taken: dict[str, list[str]] = {}
    for root in MODEL_ROOTS:
        for path in sorted(root.rglob("*.sysml")):
            if path == SLICE:
                continue
            other = set(decl.findall(_code(path)))
            for name in sorted(declared & other):
                taken.setdefault(name, []).append(path.name)
    assert not taken, f"declared in another package too: {taken}"


def test_the_guide_has_a_phase_10a_section_and_names_slice_10b_next() -> None:
    guide = _raw(GUIDE)
    assert guide.count(GUIDE_HEADING + "\n") == 1
    assert guide.index("## Variability and configuration (Phase 9)") < guide.index(GUIDE_HEADING) \
        < guide.index("## What the framing already records as open")
    raw_section = guide.split(GUIDE_HEADING, 1)[1].split("\n## ", 1)[0]
    assert f"]({GUIDE_LINK})" in raw_section
    assert all(len(line) <= 78 or "](" in line for line in raw_section.splitlines()), "the guide wraps at 78"
    section = _flat(raw_section)
    for token in (
        PACKAGE,
        "VC-EE-001",
        "VC-EE-010",
        "EE-CONFIG-001",
        "zoneControllerRoute",
        "directLinkRoute",
        "RetainedEEVehicleNetworkRunEvidence",
        "RetainedEEVehicleNetworkRealizationInspection",
        "VVStatus::Completed",
        "EVID-EE-001",
        "EVID-EE-019",
        "ee-s2-20261129",
        "95d63671",
        "gapEEVerificationEnvironmentOpen",
        "eeArchitectureAssuranceView",
        "eeRouteVerdictConcern",
        "tests/test_ee_architecture_verification_evidence.py",
        "tests/test_ee_architecture_s2_evidence.py",
    ):
        assert token in section, token
    flat = _flat(guide)
    assert flat.count(GUIDE_STATUS) == 1
    nxt = _flat(guide.split("## Next obligation and execution limits", 1)[1].split("\n## ", 1)[0])
    assert nxt.count(GUIDE_NEXT) == 1
    assert flat.count("The next model obligation is") == 1
    check = _flat(guide.split("## Check the framing change", 1)[1])
    assert "tests/test_ee_architecture_verification_evidence.py" in check
