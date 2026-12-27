"""Content pins for the ODD monitoring physical and software realization (phase 8), not semantic validation.

INC-ODD-001 phase 8 places the five logical elements of phase 7 onto System 1
software on the vehicle's central computer and traces the Eclipse S-CORE and
AAOS SDV notification path beside the INC-DRIVING-002 driver-assistance
candidate, while keeping the protected emergency braking path unaltered. Method
Check holds the DefinePhysicalRealization rule (each logical element allocated
to a physical element; advisories: each physical element earns its place, each
crossing has a complete signal mapping with its semantic source). These pins
hold what the design fixes on top of it:

- System 1 only: ODDComplianceMonitorSoftwareRealization specializes
  ODDComplianceMonitorSystem under the #PhysicalSoftwareRealization anchor and
  owns two Eclipse S-CORE C++ programs (ODDRulesetAndIdentityService and
  ODDComplianceMonitorSCOREApplication with four modules); the central computer
  uses generic OSPlatformLayer and HypervisorLayer references for phase 9
  binding, and no System 2 simulator host or bench guest host is modeled as a
  System 1 part;
- exact 1-to-1 allocation of the five phase 7 logical elements to the five
  plain SysML v2 software elements (zero retired marker bases under ADR 0028);
- REQ-ODD-009 and REQ-ODD-012 carried by native dependencies from the realizing
  elements, with zero static port or connection touching protectedAEBSPath;
- separate onboard (mw::com 7421, COVESA VSS Vehicle_Speed at port) and
  external world (mw::com 7422, telemetry/oracle-bound) ingress contracts, plus
  separate engagement gate (mw::com 7423) and ODD status notification (mw::com
  7424 -> SOME/IP 0x4df4 TCP 30514 -> Data Tunnel de4sdv-odd-monitor-status ->
  IVI ODDStatusPresentationApplication, distinct from collision warning 0x4df1
  TCP 30511 and HMI services 0x4df2/0x4df3);
- seven complete SystemToSoftwareSignalMappingCandidate records covering every
  crossing logical element, explicit comments recording Town06_Opt probe P1
  outcomes on the design elements and assumptions, two concrete realization gaps
  (GAP-ODD-001, GAP-ODD-002), and three canonical phase 8 SAF views answering
  both phase 1 physical concerns;
- lexical hygiene, prose clarity, cross-model declaration uniqueness, and guide
  parity.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys

import pytest

from sysml_shapes import braced_body, strip_comments

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import check_naming, check_prose_clarity  # noqa: E402

PAST_BEHAVIOR = re.compile(
    r"(?i)\b(?:braked|stopped|rejected|detected|routed|forwarded|passed|failed|"
    r"dropped|recovered|crashed|hung|delivered)\b"
)
APPROVAL = re.compile(r"(?i)\b(?:compliant|complies|certified|homologated|type-approved|admitted)\b")
DATED = re.compile(r"(?i)\b(?:already|still|yet|today|currently|settled?)\b")

ADAS = ROOT / "textual-notation-of-model/packages/shared-assets/adas-ad"
MODEL = ADAS / "odd_monitoring_physical_software_realization.sysml"
LOGICAL = ADAS / "odd_monitoring_logical_architecture.sysml"
FUNCTIONAL = ADAS / "odd_monitoring_functional_architecture.sysml"
NEEDS = ADAS / "odd_monitoring_needs_requirements.sysml"
GUIDE = ROOT / "docs/guides/odd-monitoring-increment.md"
MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")

PACKAGE = "DE4SDV_ODDMonitoringPhysicalSoftwareRealization"
LOGICAL_PACKAGE = "DE4SDV_ODDMonitoringLogicalArchitecture"
LOGICAL_SYSTEM = "ODDComplianceMonitorLogicalSystem"
REALIZATION_ROOT = "ODDComplianceMonitorSoftwareRealization"
PHYSICAL_SYSTEM = "ODDMonitoringPhysicalSystem"
PHYSICAL_USAGE = "oddMonitoringPhysicalSystem"
CENTRAL = "ODDMonitoringCentralComputer"
SOI = "ODDComplianceMonitorSystem"

#: The five governed plain SysML v2 software elements carrying phase 7 logical elements, in file order.
SOFTWARE_ELEMENTS = [
    "ODDRulesetAndIdentityService",
    "ODDObservationIngressModule",
    "ODDComplianceEngineModule",
    "ODDEngagementGateModule",
    "ODDStatusPublisherModule",
]

#: Container and System 1 context part definitions (not carrying logical elements directly).
OTHER_PART_DEFS = [
    "ODDComplianceMonitorSCOREApplication",
    REALIZATION_ROOT,
    CENTRAL,
    "ODDMonitoringSDVCoreGuest",
    "ODDStatusPresentationApplication",
    "ODDMonitoringIVIGuest",
    PHYSICAL_SYSTEM,
]

#: Item definitions declared in Phase 8 -> (supertype, attributes (name, type)).
ITEMS = {
    "ODDRulesetBoundsPayload": (
        "ODDProjectedRulesetBounds",
        [
            ("openOddArtifactName", "String"),
            ("openOddSha256", "String"),
        ],
    ),
    "ODDOnboardObservationEventPayload": (
        "OnboardOperatingObservation",
        [
            ("egoSpeed", "Vehicle_Speed"),
            ("laneMarkingState", "LaneMarkingState"),
            ("perceptionHealth", "PerceptionInputHealth"),
            ("sampleTime", "Real"),
            ("sampleValid", "Boolean"),
        ],
    ),
    "ODDExternalWorldObservationEventPayload": (
        "ExternalWorldObservation",
        [
            ("roadwayClass", "RoadwayClass"),
            ("zoneStatus", "OperationalZoneStatus"),
            ("precipitation", "PrecipitationClass"),
            ("visibilityRangeMeters", "Real"),
            ("illumination", "IlluminationClass"),
            ("sampleTime", "Real"),
            ("sampleValid", "Boolean"),
        ],
    ),
    "ODDActivationRequestEventPayload": (
        "AssistanceActivationRequest",
        [
            ("requested", "Boolean"),
            ("requestTime", "Real"),
        ],
    ),
    "ODDEngagementGateEventPayload": (
        "EngagementGateCommand",
        [
            ("gateKind", "ODDEngagementGateKind"),
            ("cause", "ODDStatusCause"),
            ("issueTime", "Real"),
            ("sequenceCount", "Natural"),
        ],
    ),
    "ODDStatusNotificationEventPayload": (
        "ODDStatusNotificationRequest",
        [
            ("complianceState", "ODDComplianceState"),
            ("cause", "ODDStatusCause"),
            ("issueTime", "Real"),
            ("sequenceCount", "Natural"),
        ],
    ),
}

#: Port definitions declared in Phase 8 -> (direction, item name, item type).
PORT_ITEMS = {
    "ODDRulesetBoundsEventOut": ("out", "rulesetBounds", "ODDRulesetBoundsPayload"),
    "ODDRulesetBoundsEventIn": ("in", "rulesetBounds", "ODDRulesetBoundsPayload"),
    "ODDOnboardObservationEventOut": ("out", "onboardObservation", "ODDOnboardObservationEventPayload"),
    "ODDOnboardObservationEventIn": ("in", "onboardObservation", "ODDOnboardObservationEventPayload"),
    "ODDExternalWorldObservationEventOut": ("out", "worldObservation", "ODDExternalWorldObservationEventPayload"),
    "ODDExternalWorldObservationEventIn": ("in", "worldObservation", "ODDExternalWorldObservationEventPayload"),
    "ODDSupervisedSampleOut": ("out", "supervisedSample", "ODDSupervisedCODSample"),
    "ODDSupervisedSampleIn": ("in", "supervisedSample", "ODDSupervisedCODSample"),
    "ODDComplianceAssessmentEventOut": ("out", "complianceAssessment", "ODDComplianceAssessment"),
    "ODDComplianceAssessmentEventIn": ("in", "complianceAssessment", "ODDComplianceAssessment"),
    "ODDActivationRequestEventOut": ("out", "activationRequest", "ODDActivationRequestEventPayload"),
    "ODDActivationRequestEventIn": ("in", "activationRequest", "ODDActivationRequestEventPayload"),
    "ODDEngagementGateEventOut": ("out", "engagementGate", "ODDEngagementGateEventPayload"),
    "ODDEngagementGateEventIn": ("in", "engagementGate", "ODDEngagementGateEventPayload"),
    "ODDGateEventOut": ("out", "gateEvent", "ODDGateDecisionEvent"),
    "ODDGateEventIn": ("in", "gateEvent", "ODDGateDecisionEvent"),
    "ODDStatusNotificationEventOut": ("out", "statusNotification", "ODDStatusNotificationEventPayload"),
    "ODDStatusNotificationEventIn": ("in", "statusNotification", "ODDStatusNotificationEventPayload"),
}

#: Untyped logical-to-physical allocations: (name, logical element, physical element path under PHYSICAL_USAGE).
ALLOCATIONS = [
    (
        "rulesetAuthorityToRulesetService",
        "oddRulesetAuthority",
        "centralComputer::oddMonitorSoftware::oddRulesetAndIdentityService",
    ),
    (
        "observationSupervisorToIngressModule",
        "oddObservationSupervisor",
        "centralComputer::oddMonitorSoftware::oddComplianceMonitorApplication::oddObservationIngress",
    ),
    (
        "complianceEvaluatorToEngineModule",
        "oddComplianceEvaluator",
        "centralComputer::oddMonitorSoftware::oddComplianceMonitorApplication::oddComplianceEngine",
    ),
    (
        "engagementGateToGateModule",
        "oddEngagementGate",
        "centralComputer::oddMonitorSoftware::oddComplianceMonitorApplication::oddEngagementGateModule",
    ),
    (
        "statusPublisherToPublisherModule",
        "oddStatusPublisher",
        "centralComputer::oddMonitorSoftware::oddComplianceMonitorApplication::oddStatusPublisherModule",
    ),
]

#: Phase 5 path and isolation requirements carried by Phase 8 native dependencies.
REQUIREMENT_DEPENDENCIES = [
    (
        "engagementGateCarriesSCOREPath",
        "ODDEngagementGateModule",
        "reqExchangeODDMonitorOutputsOverEclipseSCORE",
    ),
    (
        "statusPublisherCarriesSCOREPath",
        "ODDStatusPublisherModule",
        "reqExchangeODDMonitorOutputsOverEclipseSCORE",
    ),
    (
        "monitorRealizationCarriesAEBSIndependence",
        REALIZATION_ROOT,
        "reqIssueZeroCommandsToIndependentEmergencyBrakingPath",
    ),
]

#: Seven signal mappings covering all five logical elements and all contract crossings.
MAPPINGS = [
    (
        "oddRulesetBoundsMapping",
        "MAP-ODD-RULESET-BOUNDS",
        "oddRulesetBoundsMappingRecord",
        "oddRulesetAuthority",
        "centralComputer.oddMonitorSoftware.oddRulesetAndIdentityService.rulesetBoundsOut",
    ),
    (
        "oddOnboardObservationMapping",
        "MAP-ODD-ONBOARD-OBSERVATION",
        "oddOnboardObservationMappingRecord",
        "oddObservationSupervisor",
        "centralComputer.oddMonitorSoftware.oddComplianceMonitorApplication.oddObservationIngress.onboardObservationIn",
    ),
    (
        "oddExternalWorldObservationMapping",
        "MAP-ODD-EXTERNAL-WORLD-OBSERVATION",
        "oddExternalWorldObservationMappingRecord",
        "oddObservationSupervisor",
        "centralComputer.oddMonitorSoftware.oddComplianceMonitorApplication.oddObservationIngress.externalWorldObservationIn",
    ),
    (
        "oddComplianceAssessmentMapping",
        "MAP-ODD-COMPLIANCE-ASSESSMENT",
        "oddComplianceAssessmentMappingRecord",
        "oddComplianceEvaluator",
        "centralComputer.oddMonitorSoftware.oddComplianceMonitorApplication.oddComplianceEngine.complianceAssessmentOut",
    ),
    (
        "oddActivationRequestMapping",
        "MAP-ODD-ACTIVATION-REQUEST",
        "oddActivationRequestMappingRecord",
        "oddEngagementGate",
        "centralComputer.oddMonitorSoftware.oddComplianceMonitorApplication.oddEngagementGateModule.activationRequestIn",
    ),
    (
        "oddEngagementGateMapping",
        "MAP-ODD-ENGAGEMENT-GATE",
        "oddEngagementGateMappingRecord",
        "oddEngagementGate",
        "centralComputer.oddMonitorSoftware.oddComplianceMonitorApplication.oddEngagementGateModule.engagementGateOut",
    ),
    (
        "oddStatusNotificationMapping",
        "MAP-ODD-STATUS-NOTIFICATION",
        "oddStatusNotificationMappingRecord",
        "oddStatusPublisher",
        "centralComputer.oddMonitorSoftware.oddComplianceMonitorApplication.oddStatusPublisherModule.statusNotificationOut",
    ),
]

RECORD_ATTRIBUTES = (
    "semanticSource",
    "softwareContractArtifact",
    "softwareContractMessage",
    "softwareContractField",
    "dataTypeAndUnit",
    "timingQualityAndState",
    "transformationRule",
    "disposition",
    "owner",
    "nextAction",
    "evidenceOrGap",
)

COMMENTS = {
    "oddObservationSourceSeparation": "gapODDObservabilityOracleVsOnboard",
    "oddControlledDisengagementPolicy": "ODDEngagementGateModule",
    "oddProjectionContract": "ODDRulesetAndIdentityService",
    "oddCameraStartupAndSilence": "ODDObservationIngressModule",
    "oddStatusPathIsolation": "ODDStatusPublisherModule",
    "oddBoundsFeasibility": "asmODDDeclaredBoundsSufficient",
    "oddRealizationAdmissionLimit": "gapODDProductLineAdmissionOpen",
}

# Match each observation to the candidate contract, not just the campaign.
MAPPING_LIMITS = {
    "MAP-ODD-RULESET-BOUNDS": ("7420", "odd_run_identity.json"),
    "MAP-ODD-ONBOARD-OBSERVATION": ("7421", "odd-p1-20261205T224415Z", "10 Hz"),
    "MAP-ODD-EXTERNAL-WORLD-OBSERVATION": ("7422", "odd-p1-20261205T224415Z", "not onboard"),
    "MAP-ODD-COMPLIANCE-ASSESSMENT": ("assessments", "recovery"),
    "MAP-ODD-ACTIVATION-REQUEST": ("7425", "request"),
    "MAP-ODD-ENGAGEMENT-GATE": ("7423", "standalone", "GAP-ODD-001"),
    "MAP-ODD-STATUS-NOTIFICATION": ("7424", "0x4df4", "GAP-ODD-002"),
}

GAPS = {
    "GAP-ODD-001": "gapODDCandidateGateConsumerUnbuilt",
    "GAP-ODD-002": "gapODDStatusGuestBrokerAndAppUnbuilt",
}

STRUCTURE_VIEW = "oddMonitoringPhysicalStructureView"
MATRIX_VIEW = "oddMonitoringPhysicalLogicalMappingView"
EXCHANGE_VIEW = "oddMonitoringPhysicalInternalExchangeView"

VIEWS = {
    STRUCTURE_VIEW: (
        None,
        "render asTreeDiagram;",
        ["oddMonitorRealizationStructureConcern"],
        "oddPhysicalStructureViewpoint",
        "PhysicalStructureDefinitionViewpoint",
    ),
    MATRIX_VIEW: (
        "MVD::MatrixView",
        None,
        ["oddMonitoringPhysicalLogicalMappingConcern"],
        "oddPhysicalLogicalMappingViewpoint",
        "PhysicalLogicalMappingViewpoint",
    ),
    EXCHANGE_VIEW: (
        None,
        "render asInterconnectionDiagram;",
        ["oddScoreMonitorAndNotificationPathConcern"],
        "oddPhysicalInternalExchangeViewpoint",
        "PhysicalInternalExchangeViewpoint",
    ),
}

GRID = (
    "ODD monitor logical-to-software mapping",
    "Maps the five logical elements of the runtime ODD monitor to the five software elements that carry them.",
    "logical elements (part usages)",
    "software elements (part usages)",
)

FORBIDDEN_PLACEHOLDERS = re.compile(r"(?i)\b(?:TBD|TODO|FIXME|placeholder|to be determined)\b")
FORBIDDEN_BENCH_PARTS = re.compile(r"\b(?:AAOSGuestHost|DriverAssistanceSimulationServer|DriverAssistanceSCOREHost|DriverAssistanceSimulatorHost)\b")
CLAUSE_NUMBER = re.compile(r"(?i)\b(?:clause|section|chapter)\s+\d+(?:\.\d+)*\b")
GENERIC_REVIEWERS = re.compile(r"(?<!open-source )\breviewers?\b", re.IGNORECASE)


def _raw() -> str:
    return MODEL.read_text(encoding="utf-8")


def _code() -> str:
    return strip_comments(_raw())


def _flat(text: str) -> str:
    return " ".join(text.split())


def test_the_original_charter_names_the_package_after_the_logical_architecture() -> None:
    from odd_sources import original_framing

    charter = braced_body(
        strip_comments(original_framing()),
        "item oddMonitoringCharter : IncrementCharter",
    )
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter, re.S)
    assert artifacts
    names = re.findall(r'"([^"]+)"', artifacts.group(1))
    assert names.index(PACKAGE) == names.index(LOGICAL_PACKAGE) + 1
    assert names.count(PACKAGE) == 1
    assert re.search(rf"\bpackage\s+{PACKAGE}\s*\{{", _code())


def test_realization_imports_the_system_concerns_and_live_boundaries() -> None:
    code = _code()
    assert re.findall(r"\bprivate\s+import\s+DE4SDV_ODDMonitoringSystem::([\w*]+)\s*;", code) == [
        SOI,
        "oddMonitorRealizationStructureConcern",
        "oddScoreMonitorAndNotificationPathConcern",
        "asmODDDeclaredBoundsSufficient",
        "gapODDObservabilityOracleVsOnboard",
        "gapODDProductLineAdmissionOpen",
    ]
    assert re.search(rf"\bprivate\s+import\s+{LOGICAL_PACKAGE}::{LOGICAL_SYSTEM}\s*;", code)
    assert not re.search(r"(?i)\bphase\s*\d|DE4SDV_ODDMonitoringFraming|ForIncrement\b", _raw())
    assert set(re.findall(r"\bgapODD\w+", _raw())) == {
        "gapODDObservabilityOracleVsOnboard", "gapODDProductLineAdmissionOpen", *GAPS.values(),
    }


def test_system1_boundary_anchor_plain_software_elements_and_no_bench_parts() -> None:
    code = _code()
    # ADR 0028: root-only #PhysicalSoftwareRealization anchor on the System of Interest realization.
    assert re.search(
        rf"#PhysicalSoftwareRealization\s+part\s+def\s+{REALIZATION_ROOT}\s*:>\s*{SOI}\s*\{{",
        code,
    )
    anchors = re.findall(
        r"#(LogicalArchitecture|PhysicalEERealization|PhysicalSoftwareRealization)\s+(?:ref\s+)?part(?:\s+def)?\s+(\w+)",
        code,
    )
    assert anchors == [("PhysicalSoftwareRealization", REALIZATION_ROOT)]
    for retired in (
        "AllocatableFunction",
        "LogicalAllocationElement",
        "PhysicalAllocationElement",
        "ComputeNodeAllocationElement",
    ):
        assert retired not in code, retired
    assert "ComputeNode" not in code and "SoftwareToNodeAssignment" not in code
    assert not FORBIDDEN_BENCH_PARTS.search(code), "System 2 or bench-only host types must not appear in System 1"

    # Plain SysML v2 definitions for the five governed software elements.
    for elem in SOFTWARE_ELEMENTS:
        assert re.search(rf"\bpart\s+def\s+{elem}\s*\{{", code), f"{elem} must be a plain part def"

    # All declared part defs in expected order.
    declared_parts = re.findall(r"\bpart\s+def\s+(\w+)", code)
    assert declared_parts == SOFTWARE_ELEMENTS + OTHER_PART_DEFS

    placement = braced_body(_raw(), f"part def {CENTRAL}")
    doc = _flat(re.sub(r"(?m)^\s*\*\s?", " ", placement.split("*/", 1)[0]))
    assert "places the monitor on the main side of the vehicle central computer under its hypervisor" in doc
    assert "beside the reused VisionPilot Eclipse S-CORE services" in doc
    assert "No bench host belongs to this design." in doc

    # The configured product binds the generic operating system and hypervisor.
    central_body = braced_body(code, f"part def {CENTRAL}")
    assert "ref part os : OSPlatformLayer;" in central_body
    assert "ref part hypervisor : HypervisorLayer;" in central_body
    assert "part oddMonitorSoftware : ODDComplianceMonitorSoftwareRealization;" in central_body
    assert "part scoreServices : EclipseSCORE" in central_body

    # Zero port or connection touches protectedAEBSPath or AEBS collision warning.
    for forbidden in ("protectedAEBSPath", "ProtectedAEBSPath", "Vehicle_ADAS_AEBS", "CollisionWarningPresentationApplication"):
        assert forbidden not in code, forbidden


def test_items_vss_typing_and_one_direction_ports() -> None:
    code = _code()
    assert re.findall(r"\bitem\s+def\s+(\w+)", code) == list(ITEMS)
    for item_name, (supertype, attrs) in ITEMS.items():
        header = f"item def {item_name} :> {supertype}"
        body = braced_body(code, header)
        found_attrs = re.findall(r"\battribute\s+(\w+)\s*:\s*([\w:]+)\s*;", body)
        assert found_attrs == attrs, (item_name, found_attrs)

    # COVESA VSS Vehicle_Speed types egoSpeed at the onboard observation port only; no new VSS extension.
    assert "private import COVESA_VSS::SignalDefinitions::Vehicle_Speed;" in code
    assert "DE4SDV_VSS_Extensions" not in code
    assert "attribute egoSpeed : Vehicle_Speed;" in braced_body(
        code, "item def ODDOnboardObservationEventPayload :> OnboardOperatingObservation"
    )

    # Every port def carries one item in one direction.
    assert re.findall(r"\bport\s+def\s+(\w+)", code) == list(PORT_ITEMS)
    for port_name, (direction, item_name, item_type) in PORT_ITEMS.items():
        body = braced_body(code, f"port def {port_name}")
        assert re.findall(r"\b(in|out)\s+item\s+(\w+)\s*:\s*(\w+)\s*;", body) == [
            (direction, item_name, item_type)
        ], port_name


def test_allocations_dependencies_and_signal_mappings_are_complete() -> None:
    code = _code()
    # 5 untyped logical-to-physical allocations covering every Phase 7 logical element.
    untyped_allocs = re.findall(
        r"\ballocation\s+(\w+)\s+allocate\s+(\S+)\s+to\s+([^\s;{]+)\s*;",
        code,
    )
    expected_allocs = [
        (name, f"{LOGICAL_SYSTEM}::{logical}", f"{PHYSICAL_USAGE}::{phys}")
        for name, logical, phys in ALLOCATIONS
    ]
    assert untyped_allocs == expected_allocs

    # Verify all 5 Phase 7 logical elements are covered.
    logical_code = strip_comments(LOGICAL.read_text(encoding="utf-8"))
    logical_body = braced_body(logical_code, f"part def {LOGICAL_SYSTEM}")
    phase7_elements = re.findall(r"^\s*part\s+(\w+)\s*:\s*\w+\s*;", logical_body, re.M)
    assert [logical for _, logical, _ in ALLOCATIONS] == phase7_elements

    # Path and isolation requirements carried by native dependencies.
    deps = re.findall(r"\bdependency\s+(\w+)\s+from\s+(\w+)\s+to\s+(\w+)\s*;", code)
    assert deps == REQUIREMENT_DEPENDENCIES
    needs_code = strip_comments(NEEDS.read_text(encoding="utf-8"))
    for _, _, req_name in REQUIREMENT_DEPENDENCIES:
        assert req_name in needs_code, req_name

    # 7 complete signal mappings with zero placeholder text.
    found_mappings = re.findall(
        r"\ballocation\s+(\w+)\s*:\s*SystemToSoftwareSignalMappingCandidate\s+allocate\s+(\S+)\s+to\s+([^\s{]+)\s*\{",
        code,
    )
    expected_mappings = [
        (name, f"{LOGICAL_SYSTEM}::{logical}", f"{PHYSICAL_USAGE}.{port_chain}")
        for name, _, _, logical, port_chain in MAPPINGS
    ]
    assert found_mappings == expected_mappings
    assert {short for _, short, *_ in MAPPINGS} == set(MAPPING_LIMITS)

    for name, short_name, record_name, _, _ in MAPPINGS:
        alloc_body = braced_body(code, f"allocation {name} : SystemToSoftwareSignalMappingCandidate")
        assert f"item <'{short_name}'> {record_name} : LogicalToSoftwareSignalMappingRecord" in alloc_body
        record_body = braced_body(alloc_body, f"item <'{short_name}'> {record_name} : LogicalToSoftwareSignalMappingRecord")
        attr_names = re.findall(r"\battribute\s*:>>\s*(\w+)\s*=", record_body)
        assert tuple(attr_names) == RECORD_ATTRIBUTES, (name, attr_names)
        assert "attribute :>> disposition = SignalMappingDisposition::candidate;" in record_body
        assert 'attribute :>> owner = "DE4SDV maintainers";' in record_body
        assert not FORBIDDEN_PLACEHOLDERS.search(record_body), name


@pytest.mark.parametrize("mapping, limits", MAPPING_LIMITS.items(), ids=MAPPING_LIMITS)
def test_bench_observations_do_not_qualify_candidate_mappings(mapping, limits) -> None:
    record = braced_body(_code(), f"item <'{mapping}'>")
    evidence = re.findall(r'attribute\s*:>>\s*evidenceOrGap\s*=\s*"([^"]+)";', record)
    assert len(evidence) == 1
    for phrase in ("odd-live-20261206", "bench", "no deployment or mapping qualification", *limits):
        assert phrase in evidence[0], mapping
    assert "no runtime evidence of record" not in evidence[0]
    action = re.findall(r'attribute\s*:>>\s*nextAction\s*=\s*"([^"]+)";', record)
    assert len(action) == 1 and "REQ-ODD-" in action[0] and "phase" not in action[0].lower()


def test_projected_artifacts_channel_separation_comments_and_gaps() -> None:
    raw = _raw()
    code = _code()

    # Single generated-on-the-fly ASAM OpenODD 1.0.0 JSON artifact (ADR 0011) and run identity record.
    for artifact in (
        "highway_corridor.openodd.json",
        "odd_run_identity.json",
        "ADR 0011",
        "serialized model export",
        "never committed to git",
    ):
        assert artifact in raw, artifact

    # Guard against reintroducing a redundant YAML + second-JSON split.
    for forbidden in (
        "highway_corridor.openodd.yaml",
        "odd_monitor_ruleset.json",
        "rulesetArtifactName",
        "rulesetSha256",
    ):
        assert forbidden not in raw, forbidden

    # Distinct Eclipse S-CORE mw::com, SOME/IP, and AAOS SDV Data Tunnel channel IDs from kept benches.
    for token in (
        "7420",
        "7421",
        "7422",
        "7423",
        "7424",
        "7425",
        "0x4df4",
        "30514",
        "de4sdv.odd.v1.MonitorStatusNotification",
        "de4sdv-odd-monitor-status",
        "0x4df1",
        "30511",
        "1 Hz",
    ):
        assert token in raw, token

    # Verify zero service ID / TCP port / mw::com ID / Data Tunnel collision against existing bench contracts.
    odd_mw_com_ids = {7420, 7421, 7422, 7423, 7424, 7425}
    odd_someip_id = "0x4df4"
    odd_someip_port = 30514
    odd_service_unit = "de4sdv-odd-monitor-status"
    odd_message = "de4sdv.odd.v1.MonitorStatusNotification"

    da_ids = json.loads(
        (ROOT / "implementation/driver-assistance-bench/interfaces/service_ids.json").read_text(encoding="utf-8")
    )["icd"]
    hmi_ids = json.loads(
        (ROOT / "implementation/hmi-display-bench/scene-contract/service_ids.json").read_text(encoding="utf-8")
    )["icd"]

    used_mw_com = {int(entry["service_id"]) for entry in da_ids["mw_com_events"]}
    assert odd_mw_com_ids.isdisjoint(used_mw_com), used_mw_com

    used_someip_ids = {
        *(entry["service_id"].lower() for entry in da_ids["someip_kept"]),
        da_ids["someip_warning_request"]["service_id"].lower(),
        *(entry["service_id"].lower() for entry in hmi_ids["someip_kept"]),
        hmi_ids["someip_display_scene"]["service_id"].lower(),
        hmi_ids["someip_renderer_vehicle_data"]["service_id"].lower(),
    }
    used_ports = {
        *(int(entry["port"]) for entry in da_ids["someip_kept"]),
        int(da_ids["someip_warning_request"]["port"]),
        *(int(entry["port"]) for entry in hmi_ids["someip_kept"]),
        int(hmi_ids["someip_display_scene"]["port"]),
        int(hmi_ids["someip_renderer_vehicle_data"]["port"]),
    }
    used_units = {
        da_ids["data_tunnel"]["service_unit"],
        hmi_ids["data_tunnel"]["service_unit"],
        *(ev["service_unit"] for ev in hmi_ids["someip_renderer_vehicle_data"]["events"]),
    }
    used_messages = {
        da_ids["data_tunnel"]["message"],
        hmi_ids["data_tunnel"]["message"],
        *(ev["message"] for ev in hmi_ids["someip_renderer_vehicle_data"]["events"]),
    }
    assert odd_someip_id not in used_someip_ids, used_someip_ids
    assert odd_someip_port not in used_ports, used_ports
    assert odd_service_unit not in used_units, used_units
    assert odd_message not in used_messages, used_messages

    # Probe P1 informs the design; it does not verify the requirements.
    comments = re.findall(r"\bcomment\s+(\w+)\s+about\s+(\w+)\b", code)
    assert sorted(comments) == sorted(COMMENTS.items())
    assert "odd-p1-20261205T224415Z" in raw
    assert "14ac3b1a50" in raw


def test_realization_gaps_preserve_the_two_deferred_integrations() -> None:
    code = _code()
    gaps = re.findall(r"\bitem\s+<'([^']+)'>\s+(\w+)\s*:\s*IncrementGap\b", code)
    assert sorted(gaps) == sorted(GAPS.items())
    for short, name in gaps:
        decl = f"item <'{short}'> {name} : IncrementGap"
        assert re.findall(r"\bdisposition\s*=\s*LifecycleDisposition::(\w+)\s*;", braced_body(code, decl)) == ["deferred"]
        text = _flat(re.sub(r"(?m)^\s*\*\s?", "", braced_body(_raw(), decl)))
        assert "At the baseline decision:" not in text
        if short == "GAP-ODD-001":
            for phrase in ("014e0e7a", "odd_candidate_gate_consumer", "0/21", "score_interface", "independent emergency braking"):
                assert phrase in text
        else:
            for phrase in ("0x4df4", "Enforcing sdv_core_cf", "21/21", "e6dbfa53", "sdv_ivi_cf"):
                assert phrase in text


def test_views_concerns_and_grid_metadata() -> None:
    code = _code()
    declared_views = re.findall(r"^\s*view\s+(\w+)\s*(?::\s*(?!>)[\w:]+)?\s*\{", code, re.M)
    assert declared_views == list(VIEWS)

    for view_name, (view_type, render, frames, vp_usage, vp_type) in VIEWS.items():
        header = f"view {view_name}" + (f" : {view_type}" if view_type else "")
        view_body = braced_body(code, header)
        vp_body = braced_body(view_body, f"viewpoint {vp_usage} : {vp_type}")
        assert re.findall(r"\bframe\s+(\w+)\s*;", vp_body) == frames, view_name
        if render:
            assert render in view_body, view_name
        else:
            assert "render" not in view_body, view_name

    # Matrix maps 5 logical elements x 5 realizing software elements.
    matrix_body = braced_body(code, f"view {MATRIX_VIEW} : MVD::MatrixView")
    rows = braced_body(matrix_body, "view :>> rowView")
    cols = braced_body(matrix_body, "view :>> columnView")
    cells = braced_body(matrix_body, "view :>> cellView")
    assert re.findall(r"\bexpose\s+([\w:]+)\s*;", rows) == [
        f"{LOGICAL_SYSTEM}::{logical}" for _, logical, _ in ALLOCATIONS
    ]
    assert re.findall(r"\bexpose\s+([\w:]+)\s*;", cols) == [
        f"{PHYSICAL_USAGE}::{phys}" for _, _, phys in ALLOCATIONS
    ]
    assert re.findall(r"\bexpose\s+([\w:*]+)\s*;", cells) == [f"{PACKAGE}::*"]

    from scripts.render_grid_csv import GRID_METADATA

    metadata = GRID_METADATA[f"matrix-{MATRIX_VIEW}"]
    assert (metadata.title, metadata.description, metadata.row_label, metadata.column_label) == GRID


def test_lexical_hygiene_prose_clarity_and_cross_model_uniqueness() -> None:
    raw = _raw()
    code = _code()
    for ban in (PAST_BEHAVIOR, APPROVAL, DATED, CLAUSE_NUMBER, GENERIC_REVIEWERS):
        matches = ban.findall(raw)
        assert not matches, (ban.pattern, matches)
    assert check_naming.check_identifier_tokens_in_text(raw, display_path=MODEL.name, suffix=".sysml") == []
    assert check_prose_clarity.check_text(raw, path=MODEL.relative_to(ROOT).as_posix(), suffix=".sysml") == []

    # Top-level declaration uniqueness across all model roots.
    kinds = r"(?:part def|item def|port def|concern|view|allocation|dependency)"
    declared = set(re.findall(rf"(?m)^  (?:#\w+\s+)?{kinds}\s+(?:<'[^']*'>\s*)?(\w+)", code))
    assert len(declared) >= 40
    anywhere = re.compile(rf"(?m)^\s*(?:#\w+\s+)?{kinds}\s+(?:<'[^']*'>\s*)?(\w+)")
    taken: dict[str, list[str]] = {}
    for root in MODEL_ROOTS:
        for path in sorted(root.rglob("*.sysml")):
            if path == MODEL:
                continue
            for name in anywhere.findall(strip_comments(path.read_text(encoding="utf-8"))):
                if name in declared:
                    taken.setdefault(name, []).append(path.name)
    assert not taken, f"declaration collision with another package: {taken}"


def test_guide_documents_phase_8_and_advances_next_obligation_to_phase_9() -> None:
    guide = GUIDE.read_text(encoding="utf-8")
    flat = _flat(guide)
    assert guide.count("## Physical and software realization (Phase 8)\n") == 1
    assert (
        guide.index("## Logical architecture (Phase 7)")
        < guide.index("## Physical and software realization (Phase 8)")
        < guide.index("## Variability and configuration (Phase 9)")
        < guide.index("## What the framing already records as open")
    )
    assert "**Status: baselined (Phase 11).**" in flat
    assert "The increment ended at its baseline decision." in flat
    assert "The next model obligation is" not in flat

    sec = guide.split("## Physical and software realization (Phase 8)\n", 1)[1].split("\n## ", 1)[0]
    for token in (
        PACKAGE,
        REALIZATION_ROOT,
        "ODDRulesetAndIdentityService",
        "ODDComplianceMonitorSCOREApplication",
        "ODDObservationIngressModule",
        "ODDComplianceEngineModule",
        "ODDEngagementGateModule",
        "ODDStatusPublisherModule",
        "ODDStatusPresentationApplication",
        "highway_corridor.openodd.json",
        "odd_run_identity.json",
        "ADR 0011",
        "never committed to git",
        "Vehicle_Speed",
        "7420",
        "7421",
        "7422",
        "7423",
        "7424",
        "7425",
        "0x4df4",
        "30514",
        "de4sdv-odd-monitor-status",
        "REQ-ODD-009",
        "REQ-ODD-012",
        "GAP-ODD-001",
        "GAP-ODD-002",
        "odd-p1-20261205T224415Z",
        STRUCTURE_VIEW,
        MATRIX_VIEW,
        EXCHANGE_VIEW,
        "tests/test_odd_monitoring_physical_software_realization.py",
    ):
        assert token in sec, token
    for forbidden in ("highway_corridor.openodd.yaml", "odd_monitor_ruleset.json"):
        assert forbidden not in guide, forbidden
    assert "../../textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_physical_software_realization.sysml" in guide
