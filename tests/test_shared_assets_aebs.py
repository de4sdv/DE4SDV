"""Vehicle-target AEBS: check authored boundaries, not runtime performance."""

import ast
import json
import re
from collections import Counter
from xml.etree import ElementTree

import yaml

from sysml_shapes import MODEL_ROOT, REPO_ROOT, braced_body, code_with_offsets, strip_comments

PACKAGES = MODEL_ROOT / "packages"
ADAS = PACKAGES / "shared-assets/adas-ad"
VERIFICATION = PACKAGES / "shared-assets/verification"
PILOTS = REPO_ROOT / "methodologies/sysmod-sysmlv2/pilots"
VSS_MAP = PILOTS / "aebs-simulation-deployment/vss-simulation-realization.yaml"
SOURCE_CONTRACT = PILOTS / "aebs-physical-software-realization.yaml"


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


def test_vehicle_story_keeps_the_scope_of_the_original_encounter():
    raw = (ADAS / "aebs_operational_context.sysml").read_text(encoding="utf-8")
    [head] = re.finditer(
        r"\buse case vehicleTargetForwardCollisionStory\s*:\s*MitigateVehicleTargetForwardCollisionRisk\s*\{",
        code_with_offsets(raw),
    )
    doc = re.match(r"\s*doc\s*/\*(.*?)\*/", raw[head.end():], re.DOTALL)
    assert doc, "the encounter has no scope on its usage"
    scope = " ".join(doc[1].replace("*", "").split())
    assert "STORY-AEBS-VEHICLE-TARGET-001" in scope
    assert "passenger car in the same lane" in scope
    assert "excludes pedestrian and bicycle targets and traffic that cuts in or out" in scope
    assert "GAP-AEBS-OP-001: Speed, distance, road adhesion, weather and target conditions remain open" in scope
    assert "GAP-AEBS-OP-002: Activation, warning, braking, override and non-activation criteria remain open" in scope
    assert "ALT-AEBS-NO-ACTIVATION: If the risk does not meet the activation conditions" in scope
    assert "no emergency braking command, even without an override" in scope
    assert "Explain action or non-action against the selected assumptions" in scope


def _encounter_source() -> str:
    source = ADAS / "aebs_vehicle_target_encounters.sysml"
    assert source.is_file(), "missing vehicle-target alternatives to the same-lane story"
    return source.read_text(encoding="utf-8")


def _encounters() -> str:
    code = code_with_offsets(_encounter_source())
    code = " ".join(re.sub(r"\bdoc\b", "", code).split())
    package = "package DE4SDV_AEBSVehicleTargetOperationalContext"
    assert code.startswith(package + " {")
    return _body(code, package)


def _direct_members(body: str) -> str:
    """Keep member headers and statements, not lookalikes in a nested scope."""
    while "{" in body:
        body, removed = re.subn(r"\{[^{}]*\}", ";", body)
        assert removed, "unbalanced braces"
    assert "}" not in body
    return body


def _member_body(scope: str, declaration: str) -> str:
    [header] = re.finditer(re.escape(declaration) + r" \{", scope)
    prefix = scope[:header.start()]
    assert prefix.count("{") == prefix.count("}"), declaration
    return braced_body(scope[header.start():], declaration).strip()


def test_encounters_separate_warning_and_braking_for_each_road_outcome():
    code = _encounters()
    expected = {
        "stationaryCarInPath": ("true", "true"),
        "stationaryCarBesidePath": ("false", "false"),
        "slowerCarWithConflict": ("true", "true"),
        "driverSlowsAfterWarning": ("true", "false"),
        "slowerCarWithoutConflict": ("false", "false"),
        "stationaryCarBeyondBend": ("false", "false"),
        "turningCarClearsPath": ("false", "false"),
        "turningCarBlocksPath": ("true", "true"),
    }
    members = _direct_members(code)
    assert Counter(re.findall(r"\boccurrence (\w+) : VehicleTargetEncounter\b", members)) == Counter(expected.keys())
    [targets] = re.findall(r"\bdependency roadAlternatives from approachVehicleTarget to ([^;]+);", members)
    assert Counter(targets.split(", ")) == Counter(expected.keys())
    for name, (warning, braking) in expected.items():
        body = _member_body(code, f"occurrence {name} : VehicleTargetEncounter")
        assert _statements(body) == Counter([
            f"attribute :>> driverWarningExpected = {warning}",
            f"attribute :>> emergencyBrakingExpected = {braking}",
        ]), name


def test_encounters_use_the_original_vehicle_roles_before_the_intervention_decision():
    code = _encounters()
    members = _direct_members(code)
    assert "private import DE4SDV_AEBSOperationalContext::aebsOperationalContext;" in members
    use_case = "use case def ApproachVehicleTarget :> SYSMODSystemUseCaseBase"
    roles = re.findall(r"\b(?:subject|actor) [^;]+;", _direct_members(_member_body(code, use_case)))
    assert roles == [
        "subject subjectVehicle : AEBSSubjectVehicle;", "actor driver : Driver;",
        "actor vehicleTarget : VehicleTarget;", "actor roadEnvironment : RoadEnvironment;",
    ]
    story = _member_body(code, "use case approachVehicleTarget : ApproachVehicleTarget")
    assert _statements(story) == Counter([
        "subject subjectVehicle = aebsOperationalContext::subjectVehicle",
        "actor driver = aebsOperationalContext::driver",
        "actor vehicleTarget = aebsOperationalContext::vehicleTarget",
        "actor roadEnvironment = aebsOperationalContext::roadEnvironment",
    ])
    definition = _member_body(code, "occurrence def VehicleTargetEncounter :> Scenario")
    assert _statements(definition) == Counter([
        "attribute driverWarningExpected : Boolean", "attribute emergencyBrakingExpected : Boolean",
    ])
    for question in ("missedIntervention", "unnecessaryIntervention"):
        concern = _member_body(code, f"concern {question} : OperationalStoryConcern")
        assert _statements(concern) == Counter([
            "subject vehicle : AEBSSubjectVehicle", "stakeholder driver : RoadUser",
            "stakeholder occupant : VehicleOccupant", "stakeholder otherRoadUser : RoadUser",
        ])
    view = _member_body(code, "view aebsVehicleTargetEncounterView")
    framing = _member_body(view, "viewpoint encounterStory : OperationalStoryViewpoint")
    assert _statements(framing) == Counter(["frame missedIntervention", "frame unnecessaryIntervention"])
    scenarios = re.findall(r"\boccurrence (\w+) : (?:VehicleTargetEncounter|Scenario)\b", members)
    assert Counter(re.findall(r"\bexpose ([^;]+);", _direct_members(view))) == Counter(
        f"DE4SDV_AEBSVehicleTargetOperationalContext::{name}" for name in ["approachVehicleTarget", *scenarios]
    )


def test_encounters_challenge_the_same_application_history_on_different_roads():
    code = _direct_members(_encounters())
    challenges = {"missedTarget", "weakBraking", "missingCycle", "lostTargetReport"}
    assert Counter(re.findall(r"\boccurrence (\w+) : Scenario\b", code)) == Counter(challenges)
    # A missing report is neither clearance nor a trigger. The same challenge
    # must reach contrasting outcomes, not just another braking example.
    expected = {
        "mitigationReference": ("approachVehicleTarget", "DE4SDV_AEBSOperationalContext::vehicleTargetForwardCollisionStory"),
        "missedTargetContrast": ("missedTarget", "stationaryCarInPath, stationaryCarBesidePath"),
        "stationaryUnderbraking": ("weakBraking", "stationaryCarInPath"),
        "weakBrakingContrast": ("weakBraking", "slowerCarWithConflict, driverSlowsAfterWarning"),
        "missingCycleContrast": ("missingCycle", "stationaryCarInPath, stationaryCarBeyondBend"),
        "lostReportContrast": ("lostTargetReport", "turningCarBlocksPath, turningCarClearsPath"),
    }
    links = re.findall(r"\bdependency (?!roadAlternatives )([\w]+) from (\w+) to ([^;]+);", code)
    assert Counter(links) == Counter((name, *ends) for name, ends in expected.items())


def _encounter_text(declaration: str) -> str:
    """Use masked offsets to read only the named declaration's own text."""
    raw = _encounter_source()
    code = code_with_offsets(raw)
    [header] = re.finditer(re.escape(declaration) + r"\s*\{", code)
    start = header.end()
    end = start + len(braced_body(code[header.start():], declaration))
    return raw[start:end]


def _encounter_doc(declaration: str) -> str:
    doc = re.match(r"\s*doc\s*/\*(.*?)\*/", _encounter_text(declaration), re.DOTALL)
    assert doc, declaration
    return " ".join(doc[1].replace("*", "").split())


def test_encounters_start_before_the_threshold_and_distinguish_report_histories():
    text = _encounter_text("use case def ApproachVehicleTarget :> SYSMODSystemUseCaseBase")
    masked = code_with_offsets(text)
    expected = {
        "ucTrigger": "The vehicle approaches a car ahead or beside its path.",
        "ucResult": (
            "The vehicle warns the driver when needed and brakes if the remaining risk "
            "warrants it and the driver does not override."
        ),
    }
    for name, value in expected.items():
        [assignment] = re.finditer(rf"\battribute redefines {name}\s*=", masked)
        prefix = masked[:assignment.start()]
        assert prefix.count("{") == prefix.count("}"), name
        assert re.match(rf'\s*"{re.escape(value)}"\s*;', text[assignment.end():]), name
    story = _encounter_doc("use case approachVehicleTarget : ApproachVehicleTarget")
    assert "monitors risk continuously while enabled" in story
    assert "does not wait for a driving application" in story
    missed = _encounter_doc("occurrence missedTarget : Scenario")
    assert "keeps sending commands but never reports the car" in missed
    assert "reports the lead car, then stops reporting it" in _encounter_doc("occurrence lostTargetReport : Scenario")
    assert "No new command arrives" in _encounter_doc("occurrence missingCycle : Scenario")
    assert "asks for too little braking" in _encounter_doc("occurrence weakBraking : Scenario")


def test_encounters_do_not_count_ordinary_braking_as_an_emergency_intervention():
    meaning = _encounter_doc("occurrence def VehicleTargetEncounter :> Scenario")
    assert "the driver receives a collision warning" in meaning
    assert "the vehicle brakes in response to an AEBS emergency request" in meaning
    assert "Ordinary braking by the driver or the driving application does not count" in meaning
    assert "A request alone establishes neither result" in meaning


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
    needs = _code("aebs_needs_requirements.sysml") + " " + _code("aebs_assurance_needs_requirements.sysml")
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
    ports = re.findall(r"\bport (\w+) : (\w+);", chain)
    assert Counter(name for name, _ in ports) == Counter(key + d.title() for key, d in directions.items())
    for name, kind in ports:
        item = name.removesuffix("In").removesuffix("Out")
        payload = _body(functional, f"port def {kind}")
        assert payload == f"{directions[item]} item {item} : {kind.removesuffix('Inbound').removesuffix('Outbound')};"
        assert payload in _body(functional, f"action def {flow_type}")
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
        "recordEvidence": (None, ["evidenceRecording"]),
    }
    assert set(responsibilities) == leaves
    links = re.findall(rf"\ballocate (\w+) to {prefix}\.(\w+);", needs)
    assert Counter(links) == Counter((req, leaf) for leaf, (req, _) in responsibilities.items() if req)
    # Resolve the assignment at the same occurrence that the vehicle performs.
    assert re.findall(r"\ballocation (\w+) : AEBSResponsibility allocate (\w+) to (\w+);", logical) == [
        ("aebsAssignment", flow, "system")
    ]
    assert logical.count("part system : VehicleTargetAEBSLogicalSystem;") == 1
    recipe = _body(logical, "allocation def AEBSResponsibility")
    assert re.findall(r"\bend (\w+) : (\w+);", recipe) == [
        ("response", flow_type), ("aebs", "VehicleTargetAEBSLogicalSystem")
    ]
    allocations = re.findall(r"\ballocate response\.(\w+) to aebs\.(\w+);", recipe)
    assert recipe.count("allocate ") == len(allocations)
    assert f"allocate {flow}." not in logical
    assert Counter(allocations) == Counter(
        (leaf, element) for leaf, (_, elements) in responsibilities.items() for element in elements
    )
    assert Counter(re.findall(rf"\bexpose {flow}::(\w+);", logical)) == Counter(leaves)
    assert (ADAS / "aebs_functional_architecture.sysml").is_file()


def test_engineering_team_maintains_requirement_traces_not_the_vehicle_recorder():
    assurance = _code("aebs_assurance_needs_requirements.sysml")
    context = _body(assurance, "part assuranceContext : SystemContext")
    assert "part engineeringTeam : AEBSAssuranceTeam :>> systemOfInterest;" in context
    team = _body(assurance, "part def AEBSAssuranceTeam")
    assert "action maintainTraces : MaintainAEBSRequirementTraces;" in team
    assert re.findall(r"\ballocate reqTraceRequirementVVAndGaps to ([^;]+);", assurance) == [
        "assuranceContext.engineeringTeam.maintainTraces"
    ]
    assert ("dependency reqTraceRequirementVVAndGapsTracedToRecordEvidenceCandidate "
            "from reqTraceRequirementVVAndGaps to vehicleTargetAEBSFunctionalFlow::recordEvidence;") in assurance


def test_signal_candidates_trace_to_neutral_fields_without_claiming_port_bindings():
    functional = _code("aebs_functional_architecture.sysml")
    assert not re.search(r"\b(?:COVESA_VSS|DE4SDV_VSS_Extensions|Vehicle_\w+)\b", functional)
    physical = _code("aebs_physical_software_realization.sysml")
    catalog = _body(physical, "item def AEBSSignalCandidates")
    rows = yaml.safe_load(VSS_MAP.read_text(encoding="utf-8"))["mappings"]
    owners = {"covesa": "COVESA_VSS::SignalDefinitions", "de4sdv_candidate": "DE4SDV_VSS_Extensions"}
    quantities = {
        "vehicleSpeed": "ISQ::SpeedValue", "longitudinalAcceleration": "ISQ::AccelerationValue",
        "obstacleDistance": "ISQ::LengthValue", "obstacleTimeGap": "ISQ::DurationValue",
        "obstacleWarningType": "ScalarValues::String",
    }
    fields, types, targets = Counter(), set(), Counter()
    for row in rows:
        item, name = row["functional_item"], row["functional_attribute"]
        fields[item, name, quantities.get(name, "ScalarValues::Boolean")] += 1
        signal = row["vss_path"].replace(".", "_")
        types.add(f"attribute {name} : {owners[row['vss_origin']]}::{signal}")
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


def test_nominal_coordinator_owns_only_bounded_contributions_not_the_native_warning_gap():
    name = "aebs_nominal_physical_software_realization.sysml"
    assert (ADAS / name).is_file(), "the nominal coordinator has no shared software home"
    code = _code(name)
    assert "#PhysicalSoftwareRealization part nominalCoordinator : NominalAEBSCoordinatorRole;" in code
    assert "IndependentScenarioEvidenceObserverRole" not in code
    assert "DE4SDV_AEBSNominalEvidence" not in code
    role = _body(code, "part def NominalAEBSCoordinatorRole")
    links = {
        "riskTelemetryIn": ("RiskTelemetryInput", "warningManagement"),
        "obstacleCloudIn": ("ObstacleCloudInput", "warningManagement"),
        "warningRequestOut": ("WarningRequestOutput", "warningManagement"),
        "overrideSampleIn": ("OverrideSampleInput", "interventionDecision"),
        "interventionDiagnosticIn": ("InterventionDiagnosticInput", "interventionDecision"),
        "overrideEvaluationOut": ("OverrideEvaluationOutput", "interventionDecision"),
        "overrideAuthorizationOut": ("OverrideAuthorizationOutput", "interventionDecision"),
        "riskAssessmentOut": ("RiskAssessmentOutput", "warningManagement"),
        "egoMotionIn": ("EgoMotionInput", "emergencyCoordination"),
        "nominalCommandIn": ("NominalCommandInput", "emergencyCoordination"),
        "brakingRequestOut": ("BrakingRequestOutput", "emergencyCoordination"),
        "controlCommandOut": ("NominalCommandOutput", "emergencyCoordination"),
        "lifecycleStateOut": ("LifecycleStateOutput", "emergencyCoordination"),
    }
    assert _statements(role) == Counter(f"port {port} : {kind}" for port, (kind, _) in links.items())
    source = r"DE4SDV_AEBSLogicalArchitecture::system::(\w+)"
    partial = re.findall(
        rf"\ballocation \w+ : PartialLogicalToPhysicalSoftwareRealization allocate {source} to nominalCoordinator;", code,
    )
    assert Counter(partial) == Counter({logical for _, logical in links.values()})
    mappings = re.findall(
        rf"\ballocation \w+ : SystemToSoftwareSignalMappingCandidate allocate {source} to nominalCoordinator\.(\w+) \{{", code,
    )
    assert Counter(mappings) == Counter((logical, port) for port, (_, logical) in links.items())
    assert code.count(" allocate ") == len(partial) + len(mappings)
    assert code.count("attribute :>> disposition = SignalMappingDisposition::candidate;") == len(links)
    assert "attribute requested : DE4SDV_VSS_Extensions::Vehicle_ADAS_AEBS_DriverWarning_IsActive;" in _body(
        code, "item def DriverWarningRequest",
    )
    assert "attribute active : DE4SDV_VSS_Extensions::Vehicle_ADAS_AEBS_DriverOverride_IsActive;" in _body(
        code, "item def DriverOverrideSample",
    )
    native = _code("aebs_physical_software_realization.sysml")
    gap = _body(native, "item driverWarningRealizationGap : MissingPhysicalRealizationRecord")
    assert "ref part systemRole = DE4SDV_AEBSLogicalArchitecture::system::warningManagement;" in gap
    assert "ref part requiredPhysicalRole = requiredWarningProvider;" in gap
    assert "nominalCoordinator" not in native


def test_nominal_observer_and_display_follow_the_shared_role_not_the_gate_input():
    evidence = _code("aebs_evidence.sysml")
    bench = _body(evidence, "part def NominalMovingVehicleTargetBench")
    assert "part coordinator : NominalAEBSCoordinatorRole;" in bench
    gate = _body(evidence, "part def NominalVehicleCommandGateRole")
    assert _statements(gate) == Counter(["port controlCommandIn : NominalCommandInput", "port gateCommandOut : GateCommandOutput"])
    assert "part evidenceObserver : IndependentScenarioEvidenceObserverRole;" in bench
    assert "bind obstacleCloudIn = coordinator.obstacleCloudIn;" in bench
    assert "evidenceObserver.overrideSampleIn" not in bench
    assert "bind nominalCommandIn = coordinator.nominalCommandIn;" in bench
    flows = re.findall(r"\bflow from coordinator\.(\S+) to ([^;]+);", bench)
    assert Counter(flows) == Counter([
        ("warningRequestOut.warningRequest", "evidenceObserver.warningRequestIn.warningRequest"),
        ("brakingRequestOut.brakingRequest", "evidenceObserver.brakingRequestIn.brakingRequest"),
        ("lifecycleStateOut.lifecycleState", "evidenceObserver.lifecycleStateIn.lifecycleState"),
        ("overrideEvaluationOut.evaluation", "evidenceObserver.overrideEvaluationIn.evaluation"),
        ("overrideAuthorizationOut.authorization", "evidenceObserver.overrideAuthorizationIn.authorization"),
        ("riskAssessmentOut.assessment", "evidenceObserver.riskAssessmentIn.assessment"),
        ("controlCommandOut.command", "evidenceObserver.controlCommandIn.command"),
        ("controlCommandOut.command", "nominalGate.controlCommandIn.command"),
    ])
    assert "part def NominalAEBSCoordinatorRole" not in evidence
    display = _code("aebs_visualization_physical_software_realization.sysml")
    assert "part def De4sdv009bCoordinatorExecution :> NominalAEBSCoordinatorRole" in display
    assert "connect coordinator.warningRequestOut to instrument.sourceAdapter.warningIn;" in display
    assert "connect coordinator.brakingRequestOut to instrument.sourceAdapter.brakingIn;" in display
    assert "connect coordinator.lifecycleStateOut to instrument.sourceAdapter.lifecycleIn;" in display
    assert "coordinator.controlCommandOut" not in display


def _ros_endpoints(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    messages = {
        alias.asname or alias.name: f"{node.module.replace('.', '/')}/{alias.name}"
        for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and (node.module or "").endswith(".msg")
        for alias in node.names
    }
    endpoints = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        if node.func.attr not in {"create_publisher", "create_subscription"}:
            continue
        direction = "Out" if node.func.attr == "create_publisher" else "In"
        topic = ast.literal_eval(node.args[1])
        assert (direction, topic) not in endpoints
        endpoints[direction, topic] = messages[node.args[0].id]
    return endpoints


def test_nominal_mappings_match_the_coordinator_and_the_live_gate_remap():
    src = REPO_ROOT / "implementation/aebs-autoware-nominal-vehicle-target-bench/src/de4sdv_aebs_009b_bench"
    nodes = src / "de4sdv_aebs_009b_bench"
    coordinator = _ros_endpoints(nodes / "aebs_coordinator.py")
    observer = _ros_endpoints(nodes / "scenario_observer.py")
    launch = ast.parse((src / "launch/aebs_009b_bench.launch.py").read_text(encoding="utf-8"))
    remaps = [ast.literal_eval(node.elts[1]) for node in ast.walk(launch) if isinstance(node, ast.Tuple)
              and len(node.elts) == 2 and isinstance(node.elts[0], ast.Constant)
              and node.elts[0].value == "input/auto/control_cmd"]
    assert remaps == ["/control/trajectory_follower/control_cmd"]
    local = "/de4sdv/aebs_009b/"
    assert ("In", local + "driver_override") not in observer
    topics = {
        "riskTelemetryIn": "/control/autonomous_emergency_braking/debug/rss_distance",
        "obstacleCloudIn": "/perception/obstacle_segmentation/pointcloud",
        "interventionDiagnosticIn": "/diagnostics",
        "overrideSampleIn": local + "driver_override",
        "egoMotionIn": "/localization/kinematic_state",
        "nominalCommandIn": local + "nominal_control_cmd",
        "controlCommandOut": remaps[0],
        "warningRequestOut": local + "warning_request",
        "brakingRequestOut": local + "emergency_braking_request",
        "lifecycleStateOut": local + "coordination_state",
        "overrideAuthorizationOut": "/de4sdv/aebs_009d/override_authorization",
        "overrideEvaluationOut": local + "override_evaluated_clear",
        "riskAssessmentOut": local + "risk_assessment",
    }
    path = ADAS / "aebs_nominal_physical_software_realization.sysml"
    assert path.is_file(), "no nominal mapping owner"
    source = strip_comments(path.read_text(encoding="utf-8"))
    assert len(topics) == len(coordinator)
    for port, topic in topics.items():
        direction = "Out" if port.endswith("Out") else "In"
        message = coordinator[direction, topic]
        if direction == "Out":
            assert observer["In", topic] == message
        mapping = _body(" ".join(source.split()), f"to nominalCoordinator.{port}")
        assert mapping.count(": LogicalToSoftwareSignalMappingRecord {") == 1
        for key, value in (("softwareContractArtifact", topic), ("softwareContractMessage", message)):
            assert re.findall(rf'attribute :>> {key} = "([^";]+)";', mapping) == [value], port
        for key in ("semanticSource", "softwareContractField", "dataTypeAndUnit", "timingQualityAndState",
                    "transformationRule", "owner", "nextAction", "evidenceOrGap"):
            values = re.findall(rf'attribute :>> {key} = "([^"]+)";', mapping)
            assert len(values) == 1 and values[0].strip(), (port, key)
        assert mapping.count("attribute :>> disposition = SignalMappingDisposition::candidate;") == 1


def test_nominal_clearance_is_a_report_not_an_independent_sample():
    path = PACKAGES / "shared-assets/verification/aebs_evidence.sysml"
    text = path.read_text(encoding="utf-8")
    observer = braced_body(text, "part def IndependentScenarioEvidenceObserverRole")
    assert "overrideSampleIn" not in strip_comments(observer)
    assert "coordinator reports" in observer and "does not observe the raw override sample" in observer
    gap = _body(_code(path.name), "item overrideObservationGap : IncrementGap")
    assert "attribute :>> disposition = LifecycleDisposition::deferred;" in gap
    assert ("dependency clearanceObservationLimit from evidenceContractFreshOverrideClear "
            "to overrideObservationGap;") in _code(path.name)


def test_vehicle_architecture_owns_the_canonical_aebs_elements():
    for name in ("aebs_logical_architecture.sysml", "aebs_physical_software_realization.sysml"):
        assert list(PACKAGES.rglob(name)) == [ADAS / name]


def _diagram_labels(folder, view):
    svg = ElementTree.parse(folder / "diagrams" / f"diagram-{view}.svg")
    return ["".join(node.itertext()).strip() for node in svg.iterfind(".//{*}text")]


def _delegations(labels):
    return Counter(
        (left, right)
        for marker, first, left, second, right in zip(labels, labels[1:], labels[2:], labels[3:], labels[4:])
        if (marker, first, second) == ("=", "«end»", "«end»")
    )


def test_logical_views_exclude_allocations_but_keep_the_system_and_its_exchanges():
    code = _code("aebs_logical_architecture.sysml")
    system = braced_body(code, "part def VehicleTargetAEBSLogicalSystem")
    roles = re.findall(r"\bpart (\w+) : \w+;", system)
    assert len(set(roles)) == len(roles) == 9
    structure = _body(code, "view aebsSystemStructureView")
    exchange = _body(code, "view aebsSystemInternalExchangeView")
    for view in (structure, exchange):
        assert re.findall(r"\bfilter ([^;]+);", view) == ["not (@ SysML::AllocationUsage)"]
    assert Counter(re.findall(r"\bexpose ([^;]+);", structure)) == Counter(
        ["system", *(f"system::{role}" for role in roles)]
    )
    assert re.findall(r"\bexpose ([^;]+);", exchange) == ["system", "system::**"]
    assert "render asInterconnectionDiagram;" in exchange
    assert "attribute depth = -1;" in exchange


def test_payload_paths_do_not_match_port_delegations():
    pair = ["=", "«end»", "::> sensorIn", "«end»", "::> node.sensorIn"]
    expected = Counter([("::> sensorIn", "::> node.sensorIn")])
    assert _delegations(pair) == expected
    assert _delegations(pair[:-1] + ["::> node.sensorIn.payload"]) != expected


def _view_section(view):
    index = (ADAS / "VIEWS.md").read_text(encoding="utf-8")
    return index.split(f"### `{view}`", 1)[1].split("\n##", 1)[0]


def test_physical_software_delegations_use_end_pairs():
    view = "aebsPhysicalSoftwareDelegationView"
    labels = _diagram_labels(ADAS, view)
    expected = re.findall(r"\bbind (\w+) = (\w+\.\w+);", _code("aebs_physical_software_realization.sysml"))
    assert labels.count("=") == len(expected) == 13
    assert _delegations(labels) == Counter((f"::> {a}", f"::> {b}") for a, b in expected)
    assert labels.count("«end»") == 2 * len(expected)
    section = _view_section(view)
    assert "**Presentation note:**" in section and "«end»" in section
    assert "They are not additional message paths." in section


def test_logical_exchange_shows_boundary_bindings_and_internal_flow_labels():
    view = "aebsSystemInternalExchangeView"
    source = "aebs_logical_architecture.sysml"
    code = _code(source)
    system = braced_body(code, "part def VehicleTargetAEBSLogicalSystem")
    labels = _diagram_labels(ADAS, view)
    assert not {"«end»", "«allocate»", "«end ref»"}.intersection(labels)

    # Syside groups inherited port and item rows by part, then labels each
    # binding with the two port names. Never guess an owner for an ambiguous end.
    owners = {}
    endpoints = Counter()
    owner = None
    for i, label in enumerate(labels):
        if label == "«part»":
            owner = labels[i + 1].removeprefix("^").split(" : ")[0]
        elif re.fullmatch(r"\^\w+", label):
            assert owner and label[1:] not in owners
            owners[label[1:]] = owner
        elif re.fullmatch(r"\^\w+\.\w+", label):
            endpoints[f"{owner}.{label[1:]}"] += 1

    bindings = re.findall(r"\bbind (\w+) = (\w+\.\w+);", system)
    assert len(owners) == labels.count("=") == len(bindings) == 9
    pairs = [labels[i + 1:i + 3] for i, label in enumerate(labels) if label == "="]
    assert Counter((outer, f"{owners[inner]}.{inner}") for outer, inner in pairs) == Counter(bindings)

    flows = re.findall(r"\bflow from (\w+\.\w+\.\w+) to (\w+\.\w+\.\w+);", system)
    assert labels.count("«flow»") == len(flows) == 17
    assert endpoints == Counter(end for flow in flows for end in flow)
    types = dict(re.findall(r"\bout item (\w+) : (\w+);", code))
    assert Counter(labels[i + 1] for i, label in enumerate(labels) if label == "«flow»") == Counter(
        f"of {types[start.rsplit('.', 1)[1]]}" for start, _ in flows
    )

    section = _view_section(view)
    assert "**Presentation note:**" in section and "«end»" not in section
    assert "nine boundary bindings" in section and "17 internal flows" in section
    assert "`VehicleTargetAEBSLogicalSystem`" in section
    assert "renderer draws bind and flow edges" not in (ADAS / source).read_text(encoding="utf-8")


def test_native_software_exposes_the_delegated_ports_and_not_a_second_transport():
    native = _code("aebs_physical_software_realization.sysml")
    view = _body(native, "view aebsPhysicalSoftwareDelegationView")
    assert "PhysicalInternalExchangeViewpoint { frame nativeExchangeConcern; }" in view
    assert "expose physicalSoftware; expose physicalSoftware::**;" in view
    assert "render asInterconnectionDiagram;" in view
    boundary = _body(native, "#PhysicalSoftwareRealization part def VehicleTargetAEBSSoftwareRealization")
    ports = re.findall(r"\bport (\w+) : (\w+);", boundary)
    node = _body(native, "part def AutowareAutonomousEmergencyBrakingNode")
    assert len(ports) == 13
    assert Counter(ports) == Counter(re.findall(r"\bport (\w+) : (\w+) \{", node))
    assert Counter(re.findall(r"\bbind (\w+) = aebNode\.(\w+);", boundary)) == Counter((p, p) for p, _ in ports)
    assert " flow " not in boundary and " connect " not in boundary


def test_native_interface_catalogue_includes_message_protocol_and_port_definitions():
    native = _code("aebs_physical_software_realization.sysml")
    view = _body(native, "view aebsPhysicalSoftwareInterfaceView")
    assert "PhysicalInterfaceDefinitionViewpoint { frame physicalInterfaceConcern; }" in view
    definitions = re.findall(r"\b(?:item|port) def (\w+) :> ROS2Topic\w+", native)
    assert len(definitions) == len(set(definitions)) == 25
    expected = definitions + ["ROS2TopicMessage", "ROS2TopicEndpoint", "ROS2TopicPublication",
                              "ROS2TopicSubscription", "ROS2PublishSubscribeTopicInterface",
                              "physicalSoftware::aebNode::*", "requiredRuntime"]
    assert Counter(re.findall(r"\bexpose ([^;]+);", view)) == Counter(expected)
    assert "render asTreeDiagram;" in view


def test_pinned_source_matches_the_bench_without_accepting_the_blocked_launch():
    source = yaml.safe_load(SOURCE_CONTRACT.read_text(encoding="utf-8"))
    bench = REPO_ROOT / "implementation/aebs-autoware-executable-bench"
    lock = yaml.safe_load((bench / "runtime-lock.yaml").read_text(encoding="utf-8"))
    [pin] = [row for row in lock["sources"] if row["name"] == "autoware_universe"]
    baseline = source["source_baseline"]
    assert baseline["commit"] == pin["commit"] and baseline["repository"] == pin["repository"].removesuffix(".git")
    assert baseline["inspection_status"] == "inspected"
    artifact = _definition_note(ADAS / "aebs_physical_software_realization.sysml", "AutowareAEBSourceArtifact")
    assert re.findall(r"Autoware Universe commit ([0-9a-f]{40})\.", artifact) == [pin["commit"]]
    defects = source["source_defects"]
    assert Counter(row["id"] for row in defects) == Counter(["DEF-AEBS-PHY-001", "DEF-AEBS-PHY-002"])
    for defect in defects:
        assert defect["status"] == "blocked" and f'/{pin["commit"]}/' in defect["source_url"]
    assert source["launch_contract"]["defect"] == "DEF-AEBS-PHY-002"
    assert source["launch_contract"]["accepted_inputs"] is False
    params = REPO_ROOT / lock["authoritative_controls"]["aeb_parameters"]
    raw = params.read_text(encoding="utf-8")
    # Inspect the pairs before loading: a dict hides duplicate selectors and scopes.
    mapping = yaml.compose(raw, Loader=yaml.SafeLoader)
    for scope in ("/**", "ros__parameters"):
        assert isinstance(mapping, yaml.MappingNode) and len(mapping.value) == 1
        [(key, mapping)] = mapping.value
        assert key.value == scope
    assert isinstance(mapping, yaml.MappingNode)
    assert all(isinstance(value, yaml.ScalarNode) for _, value in mapping.value)
    assert len({key.value for key, _ in mapping.value}) == len(mapping.value)
    settings = yaml.safe_load(raw)["/**"]["ros__parameters"]
    assert settings["use_predicted_trajectory"] is False and settings["use_imu_path"] is True
    launch = bench / "src/de4sdv_aebs_bench/launch/aebs_bench.launch.py"
    tree = ast.parse(launch.read_text(encoding="utf-8"))
    [node] = [a.value for a in ast.walk(tree) if isinstance(a, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == "aeb" for t in a.targets)]
    assert isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "Node"
    args = {kw.arg: kw.value for kw in node.keywords}
    assert not node.args and set(args) == {
        "package", "executable", "namespace", "name", "output", "parameters", "remappings",
    }
    # Pin the complete source list: an appended inline override can undo the locked selectors.
    assert (launch.parent.parent / "config/aebs.param.yaml").read_bytes() == params.read_bytes()
    sources = args["parameters"]
    assert isinstance(sources, ast.List) and len(sources.elts) == 2
    for value, share, package, filename in (
        (sources.elts[0], "package_share", "de4sdv_aebs_bench", "aebs.param.yaml"),
        (sources.elts[1], "vehicle_info_share", "autoware_vehicle_info_utils", "vehicle_info.param.yaml"),
    ):
        [binding] = [a.value for a in ast.walk(tree) if isinstance(a, ast.Assign)
                     and any(isinstance(t, ast.Name) and t.id == share for t in a.targets)]
        assert ast.dump(binding) == ast.dump(ast.parse(f"get_package_share_directory({package!r})", mode="eval").body)
        expected = ast.parse(f'f"{{{share}}}/config/{filename}"', mode="eval").body
        assert ast.dump(value) == ast.dump(expected)
    for key, field in (("package", "package"), ("executable", "executable"), ("name", "launch_node_name")):
        assert ast.literal_eval(args[key]) == source["physical_software_element"][field]
    remaps = [(row["private_name"], row["default_remap"]) for row in source["input_contracts"]
              if row["private_name"].startswith("~/")
              and ("selection_parameter" not in row or settings[row["selection_parameter"]])]
    assert Counter(ast.literal_eval(args["remappings"])) == Counter(remaps)
    retired = {"logical_component_coverage", "required_emergency_chain", "proposed_safe_pilot_configuration"}
    assert not retired & source.keys()


def test_native_signal_records_match_the_pinned_contracts_and_keep_the_blocked_branch():
    path = ADAS / "aebs_physical_software_realization.sysml"
    assert path.is_file(), "no shared native realization"
    native = _code(path.name)
    roles = {
        "pointCloudIn": ("~/input/pointcloud", "targetProcessing"),
        "velocityIn": ("~/input/velocity", "stateAcquisition"),
        "imuIn": ("~/input/imu", "egoPathPrediction"),
        "predictedTrajectoryIn": ("~/input/predicted_trajectory", "egoPathPrediction"),
        "predictedObjectsIn": ("~/input/objects", "targetProcessing"),
        "autowareStateIn": ("/autoware/state", "interventionDecision"),
        "diagnosticsOut": ("/diagnostics", "healthSupervision"),
        "metricsOut": ("~/metrics", "collisionRiskEvaluation"),
        "rssDistanceOut": ("~/debug/rss_distance", "collisionRiskEvaluation"),
        "debugPointCloudOut": ("~/debug/obstacle_pointcloud", "evidenceRecording"),
        "debugMarkersOut": ("~/debug/markers", "evidenceRecording"),
        "virtualWallOut": ("~/virtual_wall", "evidenceRecording"),
        "processingTimeOut": ("~/debug/processing_time_detail_ms", "evidenceRecording"),
    }
    source = yaml.safe_load(SOURCE_CONTRACT.read_text(encoding="utf-8"))
    vss = yaml.safe_load(VSS_MAP.read_text(encoding="utf-8"))
    assert vss["source_baselines"]["autoware_universe"]["commit"] == source["source_baseline"]["commit"]
    contracts = [(row.get("private_name", row.get("name")), direction, row) for direction in ("input", "output")
                 for row in source[f"{direction}_contracts"]]
    assert Counter(topic for topic, _, _ in contracts) == Counter(topic for topic, _ in roles.values())
    expected = Counter((logical, port) for port, (_, logical) in roles.items())
    mappings = re.findall(
        r"\ballocation \w+ : SystemToSoftwareSignalMappingCandidate allocate "
        r"DE4SDV_AEBSLogicalArchitecture::system::(\w+) to physicalSoftware\.aebNode\.(\w+) \{", native,
    )
    assert Counter(mappings) == expected
    assert {role for role, _ in mappings} == set(re.findall(
        r"\ballocate DE4SDV_AEBSLogicalArchitecture::system::(\w+) to physicalSoftware\.aebNode;", native,
    ))
    raw = " ".join(strip_comments(path.read_text(encoding="utf-8")).split())
    node = _body(native, "part def AutowareAutonomousEmergencyBrakingNode")
    assert Counter(re.findall(r"\bport (\w+) :", node)) == Counter(roles.keys())
    for port, (topic, _) in roles.items():
        [(direction, row)] = [(d, r) for name, d, r in contracts if name == topic]
        port_type = re.findall(rf"\bport {port} : (\w+) \{{", node)
        assert len(port_type) == 1
        protocol, keyword = ("Subscription", "in") if direction == "input" else ("Publication", "out")
        payload = _body(native, f"port def {port_type[0]} :> ROS2Topic{protocol}")
        match = re.fullmatch(rf"{keyword} item \w+ : (\w+) redefines payload;", payload)
        assert match, port
        message = row["message_type"]
        assert message in _body(" ".join(path.read_text(encoding="utf-8").split()),
                                f"item def {match[1]} :> ROS2TopicMessage")
        mapping = _body(raw, f"to physicalSoftware.aebNode.{port}")
        assert mapping.count(": LogicalToSoftwareSignalMappingRecord {") == 1
        for key, value in (("softwareContractArtifact", topic), ("softwareContractMessage", message)):
            assert re.findall(rf'attribute :>> {key} = "([^"]*)";', mapping) == [value], port
        assert f'Source contract: {SOURCE_CONTRACT.relative_to(REPO_ROOT).as_posix()}.' in mapping
        if port == "predictedTrajectoryIn":
            assert row["status"] == "blocked_at_pinned_source" and row["blocker"] == "DEF-AEBS-PHY-001"
            assert row["blocker"] in mapping
            disposition = "deferred"
        else:
            assert "blocker" not in row and "status" not in row
            disposition = "candidate"
        assert re.findall(r"attribute :>> disposition = SignalMappingDisposition::(\w+);", mapping) == [disposition]
    assert "attribute vehicleSpeed : COVESA_VSS::SignalDefinitions::Vehicle_Speed;" in _body(
        native, "item def VelocityReportMessage :> ROS2TopicMessage",
    )
    speed = _body(raw, "to physicalSoftware.aebNode.velocityIn")
    [record] = [row for row in vss["mappings"] if row["vss_path"] == "Vehicle.Speed"]
    assert record["ros_field"] in speed and record["transform"] in speed


def test_009a_simulation_and_host_are_only_in_shared_verification():
    for name in ("aebs_simulation_deployment.sysml", "aebs_execution_environment.sysml"):
        assert list(PACKAGES.rglob(name)) == [PACKAGES / "shared-assets/verification" / name]
    for path in ADAS.glob("*.sysml"):
        code = _code(path.name)
        assert not re.search(
            r"\b(?:DE4SDV_AEBS(?:SimulationDeployment|ExecutionEnvironment)|"
            r"AEBTwoSystemSimulationDeployment|AEBSystem2SimulationAssets|"
            r"INCAEBS009AJetsonExecutionEnvironment|EngineeringExecutionEnvironment)\b", code,
        ), path


def test_009a_simulation_crossings_and_observation_taps():
    code = _code("aebs_simulation_deployment.sysml")
    deployment = _body(code, "part def AEBTwoSystemSimulationDeployment")
    into_candidate = [
        ("pointCloudOut.pointCloud", "pointCloudIn.pointCloud"),
        ("autowareStateDrivingOut.autowareState", "autowareStateIn.autowareState"),
        ("velocityOut.velocity", "velocityFeedbackIn.velocity"),
        ("imuOut.imu", "imuFeedbackIn.imu"),
        ("tfAndVehicleInfoOut.configuration", "tfAndVehicleInfoIn.configuration"),
        ("apiOperationModeAutonomousOut.operationMode", "operationModeStateIn.operationMode"),
        ("systemOperationModeAutonomousOut.operationMode", "gateOperationModeStateIn.operationMode"),
        ("controlModeAutonomousOut.mode", "controlModeIn.mode"),
        ("kinematicStateOut.odometry", "kinematicStateIn.odometry"),
        ("kinematicStateOut.odometry", "gateKinematicStateIn.odometry"),
        ("accelerationOut.acceleration", "gateAccelerationIn.acceleration"),
        ("steeringOut.steering", "gateSteeringIn.steering"),
        ("engageOut.engage", "gateEngageIn.engage"),
    ]
    # The command goes to both the simulator and a separate, read-only tap.
    into_bench = [
        ("controlCommandOut.command", "controlCommandIn.command", "simulator.ackermannControlCommandIn"),
        ("gearCommandOut.gear", "gearCommandIn.gear", "simulator.gearCommandIn"),
        ("controlCommandOut.command", "controlCommandObservationIn.command", "evidenceCollector.controlCommandIn"),
        ("diagnosticsObservedOut.diagnostics", "diagnosticsIn.diagnostics", "evidenceCollector.diagnosticsIn"),
        ("commandAvailabilityObservedOut.availability", "commandAvailabilityIn.availability",
         "evidenceCollector.commandAvailabilityIn"),
        ("operationAvailabilityObservedOut.availability", "operationAvailabilityIn.availability",
         "evidenceCollector.operationAvailabilityIn"),
        ("mrmRequestObservedOut.request", "mrmRequestIn.request", "evidenceCollector.mrmRequestIn"),
        ("mrmStateObservedOut.mrmState", "mrmStateIn.mrmState", "evidenceCollector.mrmStateIn"),
    ]
    assert _statements(deployment) == Counter([
        "part candidateVehicleSystem1 : AEBSCandidateSoftwareRealization",
        "part simulationEvidenceSystem2 : AEBSystem2SimulationAssets",
        *(f"flow from simulationEvidenceSystem2.{src} to candidateVehicleSystem1.{dst}"
          for src, dst in into_candidate),
        *(f"flow from candidateVehicleSystem1.{src} to simulationEvidenceSystem2.{dst}"
          for src, dst, _ in into_bench),
    ])
    system2 = _body(code, "part def AEBSystem2SimulationAssets")
    assert not re.search(r"\bflow from evidenceCollector\.", system2)
    assert "{" not in system2
    actual = re.findall(r"\bbind (\w+) = ([\w.]+);", system2)
    assert Counter(actual) == Counter([
        *((dst.split(".")[0], endpoint) for _, dst, endpoint in into_bench),
        *((name, f"readinessInputs.{name}") for name in (
            "pointCloudOut", "autowareStateDrivingOut", "apiOperationModeAutonomousOut",
            "systemOperationModeAutonomousOut", "tfAndVehicleInfoOut", "engageOut",
        )),
        ("kinematicStateOut", "simulator.odometryOut"),
        *((name, f"simulator.{name}") for name in (
            "controlModeAutonomousOut", "velocityOut", "accelerationOut", "steeringOut", "imuOut",
        )),
    ])
    assert system2.count("bind ") == len(actual)


def test_009a_host_inspection_does_not_reidentify_the_historical_run():
    code = _code("aebs_execution_environment.sysml")
    host = _body(code, "part def AEBMaintainedJetsonEnvironmentContext :> AEBTwoSystemSimulationDeployment")
    assert "part executionEnvironment : INCAEBS009AJetsonExecutionEnvironment;" in host
    assert "bind candidateVehicleSystem1.host = executionEnvironment;" in host
    assert Counter(re.findall(r"\bdependency [^;]+;", host)) == Counter([
        "dependency historicalRuntimeEvidence from runtimeLockEvidence, containerIdentityEvidence, "
        "readinessEvidence to candidateVehicleSystem1;",
        "dependency maintainedHostIdentity from environmentIdentityEvidence to executionEnvironment;",
    ])
    for name in ("runtimeLockEvidence", "containerIdentityEvidence", "readinessEvidence", "environmentIdentityEvidence"):
        evidence = _body(host, f"item {name} : ExecutionEnvironmentEvidenceArtifact")
        method = "inspected" if name == "environmentIdentityEvidence" else "tested"
        assert _statements(evidence) == Counter([
            "attribute :>> maturity = ExecutionEnvironmentEvidenceMaturity::recorded",
            f"attribute :>> method = ExecutionEnvironmentEvidenceMethod::{method}",
        ])


def test_009a_views_keep_connector_details_out_of_structure_and_assurance():
    structure = _body(_code("aebs_simulation_deployment.sysml"), "view aebsSimulationPhysicalStructureView")
    assurance = _body(_code("aebs_execution_environment.sysml"), "view aebsExecutionEnvironmentAssuranceView")
    assert "filter not (@ SysML::BindingConnectorAsUsage);" in structure
    # Keep the filter, not the package wildcard that imported the view itself.
    # Exposing the environment alone also pulls in its host binding.
    assert re.findall(r"\bfilter\b[^;]*;", assurance) == ["filter not (@ SysML::BindingConnectorAsUsage);"]
    assert Counter(re.findall(r"\bexpose ([^;]+);", assurance)) == Counter(
        f"AEBMaintainedJetsonEnvironmentContext::{name}" for name in (
            "executionEnvironment", "runtimeLockEvidence", "containerIdentityEvidence",
            "readinessEvidence", "environmentIdentityEvidence", "historicalRuntimeEvidence", "maintainedHostIdentity"
        )
    )
    assert "filter not (@ SysML::AllocationUsage);" in structure
    assert "expose deployment::candidateVehicleSystem1::*;" in structure
    assert "expose deployment::simulationEvidenceSystem2::*;" in structure


def test_assurance_views_frame_the_evidence_reviewers_concern():
    for stem in ("bicycle_verification", "degraded_input_verification", "evidence", "execution_environment",
                 "non_activation_verification", "partial_intervention_verification", "pedestrian_verification",
                 "regulatory_criterion_verification"):
        code = _code(f"aebs_{stem}.sysml")
        concern = _body(code, "concern argumentationAssuranceConcern : ArgumentationAssuranceConcern")
        assert "stakeholder systemsEngineer : SystemsEngineer;" in concern, stem
        assert "stakeholder reviewer : OpenSourceReviewer;" in concern, stem
        assert "frame argumentationAssuranceConcern;" in code, stem
        assert "concern physicalStructureConcern" not in code, stem


def test_shared_aebs_packages_have_one_metadata_entry_per_source():
    metadata = json.loads((REPO_ROOT / ".meta.json").read_text(encoding="utf-8"))
    folders = (ADAS, PACKAGES / "shared-assets/verification")
    paths = [path for folder in folders for path in folder.glob("aebs_*.sysml")]
    expected = {}
    for path in paths:
        name = re.match(r"package (DE4SDV_\w+) \{", _code(path.name))
        assert name, path
        assert name[1] not in expected, name[1]
        expected[name[1]] = path.relative_to(REPO_ROOT).as_posix()
    assert expected and "DE4SDV_AEBSVisualizationVerificationEvidence" in expected
    assert {key: value for key, value in metadata["index"].items()
            if key in expected or value in expected.values()} == expected
    for source in expected.values():
        assert metadata["checksum"].get(source) == {"algorithm": "NONE", "value": ""}, source
    for source in [*metadata["index"].values(), *metadata["checksum"]]:
        assert "/features/aebs/" not in source, source


def test_010_instrument_belongs_to_verification_not_the_vehicle_or_its_catalogue():
    root = PACKAGES / "shared-assets/verification"
    expected = {root / f"aebs_visualization_{suffix}.sysml" for suffix in (
        "assurance", "operational_context", "needs_requirements", "functional_architecture",
        "logical_architecture", "physical_software_realization", "variability_configuration",
        "verification_evidence",
    )}
    assert set(PACKAGES.rglob("aebs_visualization_*.sysml")) == expected
    bench = " ".join(_code(path.name) for path in sorted(expected))
    assert not re.search(
        r"\b(?:IncrementCharter|EngineeringIncrement|OutOfScopeItem|IncrementBaselineDecision|"
        r"incAEBS010|CommonProductLineCapability|ProductLineFeatureCandidate|FeatureBinding)\b", bench,
    )
    external = re.compile(r"\b(?:DE4SDV_AEBSVisualization\w*|AEBSVisualization\w*|"
                          r"AEBSAutowareAAOSSDVVisualizationTestArticle|system2VisualizationInstrument)\b")
    ple = REPO_ROOT / "model-based-product-line-engineering"
    for folder in (PACKAGES / "shared-assets", ple / "feature-models", ple / "feature-configurations",
                   ple / "product-models"):
        for path in folder.rglob("*.sysml"):
            if root not in path.parents and "fixtures" not in path.parts:
                assert not external.search(strip_comments(path.read_text(encoding="utf-8"))), path


def test_010_assumptions_and_open_gaps_follow_the_test_instrument():
    assert (PACKAGES / "shared-assets/verification/aebs_visualization_assurance.sysml").is_file()
    code = _code("aebs_visualization_assurance.sysml")
    assert "dependency successorMandate from system2VisualizationInstrument to successorIncrementDecision010;" in code
    view = _body(code, "view aebsVisualizationBoundaryAssuranceView")
    for name in ("system2VisualizationInstrument", "asmSystem1Unchanged", "asmRealSourcesRequired",
                 "asmBoundedBenchClaim", "successorIncrementDecision010"):
        assert f"expose {name};" in view
    evidence = _code("aebs_visualization_verification_evidence.sysml")
    needs = _code("aebs_visualization_needs_requirements.sysml")
    gaps = re.findall(r"\bitem (\w+) : IncrementGap \{", needs + " " + evidence)
    assert Counter(gaps) == Counter([
        "gapAaosTargetUnproven", "gapFreshnessParametersOpen", "gap010RestorationUnexercised",
        "gap010LiveDegradationUnproven", "gapRetainedEvidenceIntegrity", "gapRequirementSuccessCriteriaMissing",
    ])
    for gap in gaps:
        body = _body(needs + " " + evidence, f"item {gap} : IncrementGap")
        # GAP-AEBS-010-009 is an accepted limitation, never an accepted take.
        disposition = "accepted" if gap == "gapRetainedEvidenceIntegrity" else "deferred"
        assert body == f"attribute :>> disposition = LifecycleDisposition::{disposition};", gap


def test_010_each_case_verifies_the_configured_instrument_not_the_member():
    code = _code("aebs_visualization_verification_evidence.sysml")
    bench = _body(code, "part def VisualizationVerificationBench")
    assert "part system2TestArticle :> testArticle;" in bench
    assert ("ref part system2Instrument :> system2VisualizationInstrument = "
            "system2TestArticle.visualizationChain.instrument;") in bench
    names = re.findall(r"\bverification (\w+) : (\w+) \{", code)
    assert len(names) == len(set(names)) == len({case for _, case in names}) == 10
    performed = _body(code, "part visualizationVerificationSystem")
    assert _statements(performed) == Counter(f"perform {name}" for name, _ in names)
    checked = set()
    for _, case in names:
        definition = _body(code, f"verification def {case}")
        bindings = re.findall(r"\bverify (\w+) \{ subject visualizationTestSystem = verifiedBench.system2Instrument; \}",
                              definition)
        assert len(bindings) == len(re.findall(r"\bverify\b", definition)) > 0, case
        checked.update(bindings)
    needs = _code("aebs_visualization_needs_requirements.sysml")
    requirements = re.findall(r"\brequirement (\w+) : VisualizationInstrumentRequirementCandidate \{", needs)
    assert len(requirements) == 20 and set(requirements) == checked


def test_010_observation_paths_never_issue_a_vehicle_command():
    logical = _code("aebs_visualization_logical_architecture.sysml")
    software = _code("aebs_visualization_physical_software_realization.sysml")
    for code, root, source, coordinator, obstacle in (
        (logical, "AEBSVisualizationLogicalSystem", "nativeAebSource", "coordinatorSource", "obstacleCloudOut"),
        (software, "AEBSVisualizationSoftwareRealization", "pinnedAeb", "coordinator", "debugPointCloudOut"),
    ):
        context = _body(code, f"part def {root}")
        links = re.findall(r"\bconnection \w+ connect ([\w.]+) to ([\w.]+);", context)
        assert len(re.findall(r"\b(?:connection|connect|bind|flow)\b", context)) == 12
        assert Counter(links) == Counter(
            (f"{role}.{out}", f"instrument.sourceAdapter.{target}") for role, out, target in (
                (source, "rssDistanceOut", "rssDistanceIn"), (source, obstacle, "obstacleCloudIn"),
                (source, "diagnosticsOut", "diagnosticsIn"), (coordinator, "warningRequestOut", "warningIn"),
                (coordinator, "brakingRequestOut", "brakingIn"), (coordinator, "lifecycleStateOut", "lifecycleIn"),
            )
        )
    for role, deployed in (("nativeAebSource", "pinnedAeb"), ("coordinatorSource", "coordinator")):
        assert f"allocate logicalSystem.{role} to physicalSystem.{deployed};" in software


def test_logical_instrument_view_keeps_all_internal_links_without_loose_boundary_ends():
    logical = _code("aebs_visualization_logical_architecture.sysml")
    exchange = _body(logical, "view aebsVisualizationLogicalInternalExchangeView")
    assert "part instrumentExchange : AEBSVisualizationLogicalInstrument;" in logical
    assert Counter(re.findall(r"\bexpose ([^;]+);", exchange)) == Counter([
        "instrumentExchange", "instrumentExchange::**",
    ])
    assert re.findall(r"\bfilter\b[^;]*;", exchange) == ["filter not (@ SysML::AllocationUsage);"]
    instrument = _body(logical, "part def AEBSVisualizationLogicalInstrument :> AEBSVisualizationTestSystem")
    expected = [
        ("adapterToTransport", "sourceAdapter.frameOut", "transport.frameIn"),
        ("transportToIngress", "transport.frameOut", "ingress.frameIn"),
        ("ingressToService", "ingress.frameOut", "displayService.publishedIn"),
        ("serviceToApplication", "displayService.subscriptionOut", "application.frameIn"),
        ("applicationToEvidence", "application.renderedOut", "evidence.renderedIn"),
        ("applicationToHealthSupervisor", "application.renderedOut", "healthSupervisor.renderedIn"),
    ]
    links = re.findall(r"\bconnection (\w+) connect ([\w.]+) to ([\w.]+);", instrument)
    assert len(re.findall(r"\b(?:connection|connect|flow|bind)\b", instrument)) == 2 * len(expected)
    assert Counter(links) == Counter(expected)


def test_instrument_diagram_shows_the_six_internal_exchanges():
    logical = _code("aebs_visualization_logical_architecture.sysml")
    instrument = _body(logical, "part def AEBSVisualizationLogicalInstrument :> AEBSVisualizationTestSystem")
    names = re.findall(r"\bconnection (\w+) connect", instrument)
    labels = _diagram_labels(VERIFICATION, "aebsVisualizationLogicalInternalExchangeView")
    assert len(names) == 6 and all(labels.count(name) == 1 for name in names)
    assert "«end»" not in labels


def test_host_assurance_diagram_separates_tested_records_from_later_inspection():
    labels = _diagram_labels(VERIFICATION, "aebsExecutionEnvironmentAssuranceView")
    expected = {
        "runtimeLockEvidence": "tested", "containerIdentityEvidence": "tested",
        "readinessEvidence": "tested", "environmentIdentityEvidence": "inspected",
    }
    starts = [i for i, label in enumerate(labels) if label == "«item»"]
    assert len(starts) == len(expected)
    methods = {}
    for start, stop in zip(starts, starts[1:] + [len(labels)]):
        name, kind = labels[start + 1].split(" : ")
        assert kind == "ExecutionEnvironmentEvidenceArtifact"
        [methods[name]] = [label.split("::")[-1] for label in labels[start:stop]
                           if label.startswith("method :>> method = ExecutionEnvironmentEvidenceMethod::")]
    assert methods == expected
    assert {"historicalRuntimeEvidence", "maintainedHostIdentity"} <= set(labels)
    assert "«end»" not in labels


def test_aebs_partitions_keep_one_authority_per_controlled_statement():
    product = ADAS / "aebs_needs_requirements.sysml"
    assurance = PACKAGES / "shared-assets/verification/aebs_assurance_needs_requirements.sysml"
    assert {product, assurance} == set(PACKAGES.rglob("aebs_*needs_requirements.sysml")) - {
        assurance.with_name("aebs_visualization_needs_requirements.sysml")
    }
    assert not (PACKAGES / "features/aebs").exists()
    assurance_ids = {"N-AEBS-002", "N-AEBS-003", "N-AEBS-004", "N-AEBS-005",
                     "REQ-AEBS-006", "REQ-AEBS-007", "REQ-AEBS-S2-001"}
    population = {f"N-AEBS-{n:03}" for n in (*range(1, 9), 14)}
    population.update(f"REQ-AEBS-{n:03}" for n in range(1, 16))
    population.add("REQ-AEBS-S2-001")
    assert len(population) == 25
    for path, expected, stem in ((product, population - assurance_ids, "aebs"),
                                 (assurance, assurance_ids, "aebsAssurance")):
        code = _code(path.name)
        assert not re.search(r"\b(?:IncrementCharter|CommonProductLineCapability|OutOfScopeItem|"
                             r"incAEBS\w+|IncrementBaselineDecision|variation|variant)\b", code)
        records = re.findall(r"\brequirement <'([^']+)'> (\w+) : (\w+) \{", code)
        assert Counter(identity for identity, _, _ in records) == Counter(expected)
        assert len(records) == len(re.findall(r"\brequirement (?!def )", code))
        for identity, name, kind in records:
            record = _body(code, f"requirement <'{identity}'> {name} : {kind}")
            assert record.count('require constraint statement { language ""') == 1, identity
            assert record.count("subject ") == 1, identity
            if identity.startswith("REQ-"):
                assert record.startswith("doc verificationPlan "), identity
                record = record.removeprefix("doc verificationPlan ")
            if path == assurance:
                assert record.startswith("subject increment : EngineeringIncrement;"), identity
            elif identity in {"N-AEBS-001", "N-AEBS-006", "N-AEBS-007"}:
                assert record.startswith("subject productLine : SDVProductLine;"), identity
            else:
                assert record.startswith("subject memberProduct : ProductLineMemberProduct;"), identity
            if identity.startswith("REQ-"):
                assert "attribute :>> verificationStatus = VVStatus::NotStarted;" in record
        for prefix, suffix in (("N-", "StakeholderNeedsView"), ("REQ-", "RequirementsView")):
            table = _body(code, f"view {stem}{suffix} : TVD::TableView")
            assert Counter(re.findall(r"\bexpose (\w+);", table)) == Counter(
                name for identity, name, _ in records if identity.startswith(prefix)
            )
            assert "CT::reqId" in table and "CT::constraintLanguage" in table
    assert "EngineeringIncrement" not in _code(product.name)
    assert "DE4SDV_AEBSAssuranceNeedsRequirements" not in _code(product.name)
    assert "import DE4SDV_AEBSAssuranceNeedsRequirements::needVisibleRegulatoryAssumptions;" in _code(
        "aebs_regulatory_criterion_verification.sysml"
    )
    assert "from evidenceContractSourceIdentity to needVisibleRegulatoryAssumptions;" in _code(
        "aebs_regulatory_criterion_verification.sysml"
    )
    assert "import DE4SDV_AEBSNeedsRequirements::needCommonAEBSCapability;" in (
        REPO_ROOT / "model-based-product-line-engineering/scoping/de4sdv_aebs_product_line_scope.sysml"
    ).read_text(encoding="utf-8")


def test_aebs_native_derivations_keep_the_reviewed_parents_by_owner():
    # Independent regression expectations, indexed by need suffix. The two
    # parents of 007 are intentional. A total alone misses swapped ends.
    product = {1: (1, 2, 3, 4), 6: (10, 14), 7: (11, 15), 8: (5, 9, 13), 14: (8, 12)}
    assurance = {2: ("S2-001",), 3: (6,), 4: (7,), 5: (7,)}
    for filename, groups, count in (("aebs_needs_requirements.sysml", product, 13),
                                    ("aebs_assurance_needs_requirements.sysml", assurance, 4)):
        code = _code(filename)
        names = re.findall(r"\brequirement <'([^']+)'> (\w+) :", code)
        ids = {name: identity for identity, name in names}
        assert len(names) == len(ids)
        parents = Counter((f"N-AEBS-{need:03}", f"REQ-AEBS-{str(req).zfill(3)}")
                          for need, children in groups.items() for req in children)
        links = re.findall(r"\bconnection \w+ : DerivesFromNeed connect (\w+) to (\w+);", code)
        assert len(links) == code.count(": DerivesFromNeed") == count
        assert Counter((ids[need], ids[req]) for need, req in links) == parents
        assert {req for _, req in parents} == {item for item in ids.values() if item.startswith("REQ-")}
        assert not re.search(r"\b(?:verify|satisfy)\b", code)


def _definition_note(path, owner):
    raw = path.read_text(encoding="utf-8")
    [head] = re.finditer(rf"\b(?:part|item|action)\s+def\s+{owner}\s*\{{\s*doc\b", code_with_offsets(raw))
    doc = re.match(r"\s*/\*(.*?)\*/", raw[head.end():], re.DOTALL)
    assert doc, owner
    return " ".join(doc[1].replace("*", "").split())


def _review_notes(path, family, owners, start=1):
    """Check the leading owned documentation, not a mention in a port or guide."""
    raw = path.read_text(encoding="utf-8")
    expected = [f"{family}-{i:03}" for i in range(start, start + len(owners))]
    assert Counter(re.findall(rf"\b{family}-\d+\b", raw)) == Counter(expected), path
    for identifier, owner in zip(expected, owners):
        assert identifier in _definition_note(path, owner), (owner, identifier)


def test_functional_review_follows_the_information_and_acquisition_owners():
    path = ADAS / "aebs_functional_architecture.sysml"
    shared = [
        "CollisionRiskAssessment", "DriverWarningRequest", "EmergencyBrakingCommand",
        "DriverOverrideInput", "AEBSFailureStatus", "FailureIndicationRequest", "AEBSEvidenceEvent",
    ]
    _review_notes(path, "GAP-AEBS-FUNC", ["VehicleMotionState", "ForwardTargetState", *shared])
    _review_notes(path, "GAP-AEBS-INT", [*shared, "AcquireVehicleAndTargetState"], start=3)
    decision = _definition_note(path, "DriverOverrideDecision")
    assert "decision semantics remain open" in decision and "DriverOverrideInput" in decision
    command = _definition_note(path, "EmergencyBrakingCommand")
    assert "ebaEngaged reports status to braking and recording" in command
    assert "brakeLightActive reports status to lighting and recording" in command
    assert "Neither observation is the command" in command


def test_logical_gaps_and_alternatives_stay_with_the_responsible_design_elements():
    path = ADAS / "aebs_logical_architecture.sysml"
    system = "VehicleTargetAEBSLogicalSystem"
    _review_notes(path, "DEC-AEBS-LOG", [system, system, "EmergencyInterventionRequest", system])
    _review_notes(path, "GAP-AEBS-LOG", [
        "CollisionRiskEvaluation", "DriverWarningManagement", "InterventionDecisionAndArbitration",
        "EmergencyInterventionCoordination", "HealthAndDegradationSupervision", "EvidenceRecording",
        system, "InterventionDecisionAndArbitration", "EgoPathPrediction", "EgoPathPrediction",
        "TargetProcessing", system, "StateAcquisitionAndNormalization",
    ])
    prediction = _definition_note(path, "EgoPathPrediction")
    assert "Resolve pose, frame, timestamp and validity for VehicleMotionState." in prediction
    assert "Provide heading or curvature, or justify a straight-line assumption." in prediction
    body = braced_body(path.read_text(encoding="utf-8"), f"part def {system}")
    doc = " ".join(body.split("*/", 1)[0].replace("*", "").split())
    assert "GAP-AEBS-LOG-007 (deferred" in doc
    assert (
        "A physical realization shall not insert an unverified HLOS or generic vehicle-platform "
        "middleware into the emergency-control path."
    ) in doc


def test_source_and_simulation_blockers_remain_separate():
    _review_notes(ADAS / "aebs_physical_software_realization.sysml", "BLK-AEBS-PHY", [
        "AutowareAutonomousEmergencyBrakingNode", "AutowareAEBSourceArtifact",
        "RequiredDiagnosticFailureBridgeBoundary", "VehicleTargetAEBSSoftwareRealization",
    ])
    _review_notes(VERIFICATION / "aebs_simulation_deployment.sysml", "BLK-AEBS-SIM", [
        "AEBParameterSelection", "DiagnosticGraphSelection", "DiagnosticGraphSelection",
        "DeferredControlCommandGateAlternative", "SimplePlanningSimulatorTestDouble", "AEBTwoSystemSimulationDeployment",
    ])
    path = VERIFICATION / "aebs_simulation_deployment.sysml"
    graph = _definition_note(path, "DiagnosticGraphSelection")
    assert "BLK-AEBS-SIM-002: The readiness run retained no independent proof of graph parsing" in graph
    assert "BLK-AEBS-SIM-003: Timeout and hysteresis remain provisional" in graph
    simulator = _definition_note(path, "SimplePlanningSimulatorTestDouble")
    assert "009C" in simulator and "only to the exact replay-validated fixture" in simulator
    assert "does not establish a simulated braking response or physical braking performance" in simulator


def test_scenario_harness_requires_capture_before_transition_injection():
    path = VERIFICATION / "aebs_simulation_deployment.sysml"
    plan = _definition_note(path, "PlannedAEBScenarioHarness")
    assert "Before 009B or 009C injects an AEB transition, establish and capture" in plan
    for topic, value in (
        ("/autoware/state", "DRIVING"),
        ("/api/operation_mode/state", "AUTONOMOUS"),
        ("/system/operation_mode/state", "AUTONOMOUS"),
        ("/vehicle/status/control_mode", "AUTONOMOUS"),
    ):
        assert f"{topic} = {value}" in plan
    for condition in (
        "Also capture fresh odometry on /localization/kinematic_state and fresh acceleration "
        "on /localization/acceleration before injection.",
        "Capture the current steering report on /vehicle/status/steering_status and current gear command "
        "on /control/command/gear_cmd before injection.",
        "Confirm and capture available emergency operator status on /system/mrm/emergency_stop/status before injection.",
        "load the intended map, set an initial pose, provide a trajectory and complete the engage sequence",
        "not evidence of trajectory initialization in 009A",
    ):
        assert condition in plan


def test_aebs_open_criteria_and_scope_stay_visible_after_charter_retirement():
    filename = "aebs_needs_requirements.sysml"
    code = _code(filename)
    assert (ADAS / filename).is_file()
    raw = (ADAS / filename).read_text(encoding="utf-8")
    gaps = re.findall(r"\bitem (\w+) : IncrementGap \{", code)
    assert len(gaps) == len(set(gaps)) == 16
    by_number = (
        "operatingConditionsGap", "detectionCriteriaGap", "warningCriteriaGap", "brakingActivationGap",
        "nonActivationGap", "overrideCriteriaGap", "failureDetectionGap", "variationModelingGap",
        "vssSignalGap", "satisfactionGap", "nonActivationScenarioGap", "degradedStateOwnershipGap",
        "regulatoryApplicabilityGap", "quantifiedThresholdGap", "pedestrianTargetGap", "bicycleTargetGap",
    )
    assert set(gaps) == set(by_number)
    for number, name in enumerate(by_number, 1):
        head = f"item {name} : IncrementGap"
        assert _body(code, head) == "attribute :>> disposition = LifecycleDisposition::deferred;"
        assert re.findall(r"doc\s*/\*\s*(GAP-AEBS-REQ-\d+):", braced_body(raw, head)) == [
            f"GAP-AEBS-REQ-{number:03}"
        ], name
    for target in ("pedestrian", "bicycle"):
        assert (f"connection {target}ResponseSourceProvenance : RegulatorySourceAssociation "
                f"connect req{target.title()}TargetResponse to controlledR152Revision2Source;") in code
    assurance = _code("aebs_assurance_needs_requirements.sysml")
    scope = _body(assurance, "view aebsAssuranceStakeholderNeedsView : TVD::TableView")
    for name in ("productLineCapabilityClassificationConcern", "regulatoryScopeWithoutComplianceClaimConcern"):
        assert f"frame {name};" in scope and f"concern {name} :" in assurance
    assert "reqTraceRequirementVVAndGaps" not in code


def test_scope_views_select_the_governed_decisions_and_regulatory_limits():
    code = _code("aebs_assurance_needs_requirements.sysml")
    scope = _body(code, "view aebsProductLineClassificationView")
    assert "ProductLineClassificationViewpoint { frame productLineCapabilityClassificationConcern; }" in scope
    for path in ("initialCommonCoreEngineeringContent::vehicleTargetAEBS",
                 "deferredVariabilitySet::expandedAEBSCapabilityVariability"):
        assert f"expose DE4SDV_AEBSProductLineScope::{path};" in scope
    limits = _body(code, "view aebsRegulatoryScopeView")
    assert "RegulatoryScopeViewpoint { frame regulatoryScopeWithoutComplianceClaimConcern; }" in limits
    for name in ("controlledR152Revision2Source", "regulatoryApplicabilityGap", "quantifiedThresholdGap",
                 "pedestrianTargetGap", "bicycleTargetGap"):
        assert f"expose DE4SDV_AEBSNeedsRequirements::{name};" in limits
    for view in (scope, limits):
        assert "filter " not in view and "render asTreeDiagram;" in view


def test_visualization_freshness_gap_keeps_the_unbound_rate_visible():
    path = PACKAGES / "shared-assets/verification/aebs_visualization_needs_requirements.sysml"
    gap = braced_body(path.read_text(encoding="utf-8"), "item gapFreshnessParametersOpen : IncrementGap")
    assert "frame rate" in gap and "10 Hz" in gap and "not a configuration" in gap
    assert "attribute :>> disposition = LifecycleDisposition::deferred;" in strip_comments(gap)


def test_aebs_bench_relevance_keeps_the_contract_and_the_candidate_distinct():
    # The same local contract name occurs on two different target benches.
    # Keep the owner and both ends, not just the number of dependencies.
    expected = {
        "aebs_evidence": {
            "WarningLead": ("002",),
            "FreshOverrideClear": ("003", "004"),
            "NominalBrakingPath": ("003",),
        },
        "aebs_partial_intervention_verification": {"MRMGateChain": ("003",)},
        "aebs_override_verification": {"OverrideFreshnessReplay": ("004",)},
        "aebs_non_activation_verification": {
            "WarningSilenceWindow": ("008",), "BrakingSilenceWindow": ("012",),
        },
        "aebs_degraded_input_verification": {
            "StateOwnership": ("009",), "StatusIndication": ("013",),
        },
        "aebs_pedestrian_verification": {
            "ConfiguredPedestrianTarget": ("010",), "IndependentFootprintOutcome": ("014",),
        },
        "aebs_bicycle_verification": {
            "ConfiguredBicycleTarget": ("011",), "IndependentFootprintOutcome": ("015",),
        },
        "aebs_regulatory_criterion_verification": {
            "PedestrianApplicableCriterion": ("010", "014"), "BicycleApplicableCriterion": ("011", "015"),
        },
    }
    ids = {
        name: identity
        for file in ("aebs_needs_requirements.sysml", "aebs_assurance_needs_requirements.sysml")
        for identity, name in re.findall(r"\brequirement <'(REQ-AEBS-[^']+)'> (\w+) :", _code(file))
    }
    assert len(ids) == 16
    related = set()
    root = PACKAGES / "shared-assets/verification"
    owners = {p.stem for p in root.glob("aebs_*.sysml") if ":> EvidenceContract;" in _code(p.name)}
    assert owners == set(expected)
    for owner, contracts in expected.items():
        code = _code(owner + ".sysml")
        edges = re.findall(r"\bdependency \w+ from (evidenceContract\w+) to (req\w+);", code)
        assert Counter((contract, ids[req]) for contract, req in edges) == Counter(
            ("evidenceContract" + name, "REQ-AEBS-" + suffix)
            for name, suffixes in contracts.items() for suffix in suffixes
        ), owner
        imports = set(re.findall(r"\bprivate import DE4SDV_AEBSNeedsRequirements::(\w+);", code))
        assert imports == {req for _, req in edges}
        targets = re.findall(r"\bverify (evidenceContract\w+);", code)
        assert len(targets) == len(re.findall(r"\bverify\b", code))
        assert {contract for contract, _ in edges} <= set(targets)
        related.update(ids[req] for _, req in edges)
    assert set(ids.values()) - related == {
        "REQ-AEBS-001", "REQ-AEBS-005", "REQ-AEBS-006", "REQ-AEBS-007", "REQ-AEBS-S2-001",
    }
