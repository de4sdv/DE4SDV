"""Vehicle-target AEBS: check authored boundaries, not runtime performance."""

import re
from collections import Counter

import yaml

from sysml_shapes import MODEL_ROOT, REPO_ROOT, braced_body, strip_comments

PACKAGES = MODEL_ROOT / "packages"
ADAS = PACKAGES / "shared-assets/adas-ad"


def _code(name: str) -> str:
    files = list(PACKAGES.rglob(name))
    assert len(files) == 1, files
    text = re.sub(r'"(?:\\.|[^"\\])*"', '""', files[0].read_text(encoding="utf-8"))
    text = re.sub(r"\bdoc\s*(?=/\*)", "", text)
    return " ".join(strip_comments(text).split())


def _body(code: str, declaration: str) -> str:
    header = declaration + " {"
    assert code.count(header) == 1, declaration
    return braced_body(code, declaration).strip()


def _statements(body: str) -> Counter[str]:
    assert body.endswith(";")
    return Counter(statement.strip() for statement in body[:-1].split(";"))


def test_vehicle_story_binds_only_the_subject_and_its_operational_partners():
    code = _code("aebs_operational_context.sysml")
    assert "part def AEBSSubjectVehicle :> SubjectVehicle;" in code
    context = _body(code, "part aebsOperationalContext : SystemContext")
    roles = {"driver": "Driver", "vehicleTarget": "VehicleTarget", "roadEnvironment": "RoadEnvironment"}
    assert _statements(context) == Counter([
        "part subjectVehicle : AEBSSubjectVehicle :>> systemOfInterest",
        *(f"part {role} : {kind}" for role, kind in roles.items()),
    ])
    definition = _body(code, "use case def MitigateVehicleTargetForwardCollisionRisk :> SYSMODSystemUseCaseBase")
    story = _body(code, "use case vehicleTargetForwardCollisionStory : MitigateVehicleTargetForwardCollisionRisk")
    for scope in (definition, story):
        assert not re.search(r"\b(?:OpenSourceReviewer|DE4SDVEvidenceBaseline|reviewer|evidenceBaseline)\b", scope)
    assert definition.startswith("subject subjectVehicle : AEBSSubjectVehicle;")
    assert Counter(re.findall(r"\bactor (\w+) : (\w+);", definition)) == Counter(roles.items())
    assert story.startswith("subject subjectVehicle = aebsOperationalContext::subjectVehicle;")
    assert _statements(story) == Counter([
        "subject subjectVehicle = aebsOperationalContext::subjectVehicle",
        *(f"actor {role} = aebsOperationalContext::{role}" for role in roles),
    ])
    assert "expose aebsOperationalContext;" in _body(code, "view aebsOperationalContextView")
    assert "expose vehicleTargetForwardCollisionStory;" in _body(code, "view aebsOperationalStoryView")
    assert "DE4SDVEvidenceBaseline" not in code
    # The assurance system still has its own reviewer and evidence manifest.
    bench = _code("aebs_visualization_operational_context.sysml")
    assert "actor reviewer = aebsVisualizationOperationalContext::displayReviewer;" in bench
    assert "ref item :>> evidenceBaseline = aebsVisualizationOperationalContext::visualizationEvidenceBaseline;" in bench
    assert (ADAS / "aebs_operational_context.sysml").is_file()


def test_vehicle_performs_the_flow_used_at_both_allocation_ends():
    functional = _code("aebs_functional_architecture.sysml")
    needs = _code("aebs_needs_requirements.sysml")
    logical = _code("aebs_logical_architecture.sysml")
    vehicle = _body(functional, "part def AEBSSubjectVehicleFunctionalBoundary :> AEBSSubjectVehicle")
    assert vehicle == "part vehicleTargetAEBSFunctionalChain : VehicleTargetAEBSFunctionalChain;"
    chain = _body(functional, "part def VehicleTargetAEBSFunctionalChain")
    flow = "vehicleTargetAEBSFunctionalFlow"
    flow_type = "VehicleTargetAEBSFunctionalFlow"
    assert re.findall(rf"\baction (\w+) : {flow_type}\b", functional + logical + needs) == [flow]
    performed = _body(chain, f"perform {flow} : {flow_type}")
    directions = {
        "driverOverrideInput": "in", "aebsFailureStatus": "in", "driverWarningRequest": "out",
        "emergencyBrakingCommand": "out", "failureIndicationRequest": "out", "aebsEvidenceEvent": "out",
    }
    assert _statements(performed) == Counter(
        f"{direction} item {item} = {item}{direction.title()}.{item}" for item, direction in directions.items()
    )
    leaves = {"acquireState", "assessRisk", "requestWarning", "evaluateOverride", "requestBraking",
              "monitorFailure", "recordEvidence"}
    assert set(re.findall(r"\baction (\w+) :", _body(functional, f"action def {flow_type}"))) == leaves
    prefix = f"DE4SDV_AEBSFunctionalArchitecture::{flow}"
    responsibilities = {
        "acquireState": ("reqDetectForwardCollisionRisk", ["stateAcquisition"]),
        "assessRisk": ("reqDetectForwardCollisionRisk", ["egoPathPrediction", "targetProcessing", "collisionRiskEvaluation"]),
        "requestWarning": ("reqProvideCollisionWarning", ["warningManagement"]),
        "evaluateOverride": ("reqAllowDriverOverride", ["interventionDecision"]),
        "requestBraking": ("reqCommandEmergencyBraking", ["interventionDecision", "emergencyCoordination"]),
        "monitorFailure": ("reqDetectAEBSFailureCondition", ["healthSupervision"]),
        "recordEvidence": ("reqTraceRequirementVVAndGaps", ["evidenceRecording"]),
    }
    assert set(responsibilities) == leaves
    links = re.findall(rf"\ballocate (\w+) to {prefix}\.(\w+);", needs)
    assert Counter(links) == Counter((req, leaf) for leaf, (req, _) in responsibilities.items())
    allocations = re.findall(rf"\ballocate {flow}\.(\w+) to system\.(\w+);", logical)
    assert Counter(allocations) == Counter(
        (leaf, element) for leaf, (_, elements) in responsibilities.items() for element in elements
    )
    assert Counter(re.findall(rf"\bexpose {flow}::(\w+);", logical)) == Counter(leaves)
    assert (ADAS / "aebs_functional_architecture.sysml").is_file()


def test_signal_candidates_trace_to_neutral_fields_without_claiming_port_bindings():
    functional = _code("aebs_functional_architecture.sysml")
    assert not re.search(r"\b(?:COVESA_VSS|DE4SDV_VSS_Extensions|Vehicle_\w+)\b", functional)
    physical = _code("aebs_physical_software_realization.sysml")
    catalog = _body(physical, "item def AEBSSignalCandidates")
    source = REPO_ROOT / "methodologies/sysmod-sysmlv2/pilots/aebs-functional-interfaces.yaml"
    rows = yaml.safe_load(source.read_text(encoding="utf-8"))["signal_classification"]
    owners = {"generated": "COVESA_VSS::SignalDefinitions", "de4sdv_extension": "DE4SDV_VSS_Extensions"}
    quantities = {
        "vehicleSpeed": "ISQ::SpeedValue", "longitudinalAcceleration": "ISQ::AccelerationValue",
        "obstacleDistance": "ISQ::LengthValue", "obstacleTimeGap": "ISQ::DurationValue",
        "obstacleWarningType": "ScalarValues::String",
    }
    fields, types, targets = Counter(), set(), Counter()
    for row in rows:
        item, name = row["item"], row["attribute"]
        fields[item, name, quantities.get(name, "ScalarValues::Boolean")] += 1
        signal = row["vss_path"].replace(".", "_")
        types.add(f"attribute {name} : {owners[row['vss_source']]}::{signal}")
        targets[name, item, name] += 1
    assert len(fields) == len(rows) == 20 and len(types) == 17
    actual = Counter(
        (item, name, kind)
        for item, body in re.findall(r"\bitem def (\w+) \{([^{}]*)\}", functional)
        for name, kind in re.findall(r"\battribute (\w+) : ([\w:]+);", body)
    )
    assert actual == fields
    assert _statements(catalog) == Counter(types)
    traces = re.findall(
        r"\bdependency \w+ from AEBSSignalCandidates::(\w+) "
        r"to DE4SDV_AEBSFunctionalArchitecture::(\w+)::(\w+);", physical,
    )
    assert Counter(traces) == targets
    assert physical.count("AEBSSignalCandidates::") == len(traces)
