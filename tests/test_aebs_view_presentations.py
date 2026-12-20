import re
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

from sysml_shapes import braced_body, code_with_offsets


MODEL = Path(
    "textual-notation-of-model/packages/shared-assets/verification/"
    "aebs_simulation_deployment.sysml"
)


def _block(text: str, declaration: str) -> str:
    start = text.index(declaration)
    opening = text.index("{", start)
    depth = 0
    for index in range(opening, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return text[start : index + 1]
    raise AssertionError(f"unterminated block: {declaration}")


def test_physical_context_exchange_frames_system1_against_system2() -> None:
    text = MODEL.read_text(encoding="utf-8")
    deployment = _block(text, "part def AEBTwoSystemSimulationDeployment")
    concern = _block(text, "concern physicalContextExchangeConcern")
    view = _block(text, "view aebsSimulationPhysicalContextExchangeView")

    assert "part candidateVehicleSystem1 : AEBSCandidateSoftwareRealization;" in deployment
    assert "part simulationEvidenceSystem2 : AEBSystem2SimulationAssets;" in deployment
    assert "part system1" not in deployment
    assert "part system2" not in deployment
    assert "subject candidateSystem : AEBSCandidateSoftwareRealization;" in concern
    assert "AEBTwoSystemSimulationDeployment" not in concern
    assert "expose deployment::candidateVehicleSystem1;" in view
    assert "expose deployment::simulationEvidenceSystem2;" in view
    assert "candidateVehicleSystem1::*[istype SysML::PortUsage]" in view
    assert "simulationEvidenceSystem2::*[istype SysML::PortUsage]" in view
    assert "deployment::*[istype SysML::FlowUsage]" in view
    assert "hastype SysML::FlowUsage" not in view
    assert "render asInterconnectionDiagram;" in view
    assert "attribute depth = -1;" in view


INTERNAL_VIEW = "aebsSimulationPhysicalInternalExchangeView"
CONVERTER = "commandModeToOperationModeAvailabilityConverter"
INTERNAL = (
    ("aebDiagnostics", "aeb.diagnosticsOut", "aggregator.diagnosticsIn", "diagnostics"),
    ("commandAvailability", "aggregator.commandAvailabilityOut", f"{CONVERTER}.commandAvailabilityIn", "availability"),
    ("operationAvailability", f"{CONVERTER}.operationAvailabilityOut", "mrmHandler.operationAvailabilityIn", "availability"),
    ("stopRequest", "mrmHandler.operateMrmOut", "emergencyStopOperator.operateMrmIn", "request"),
    ("operatorStatus", "emergencyStopOperator.operatorStatusOut", "mrmHandler.emergencyStopStatusIn", "status"),
    ("maneuverState", "mrmHandler.mrmStateOut", "legacyVehicleCommandGate.mrmStateIn", "mrmState"),
    ("emergencyControl", "emergencyStopOperator.emergencyControlCommandOut",
     "legacyVehicleCommandGate.emergencyControlCommandIn", "command"),
    ("emergencyGear", "mrmHandler.emergencyGearOut", "legacyVehicleCommandGate.emergencyGearIn", "gear"),
    ("gearFeedback", "legacyVehicleCommandGate.gatedGearOut", "mrmHandler.gearIn", "gear"),
    ("initialCommandFeedback", "legacyVehicleCommandGate.gatedControlCommandOut",
     "emergencyStopOperator.initialControlCommandIn", "command"),
)


def _deployment_code() -> str:
    return " ".join(code_with_offsets(MODEL.read_text(encoding="utf-8")).split())


def test_internal_connections_match_the_directed_payloads_including_both_feedback_paths() -> None:
    system1 = braced_body(_deployment_code(), "part def AEBSCandidateSoftwareRealization")
    assert len(re.findall(r"\bflow\b", system1)) == len(INTERNAL) == 10
    assert Counter(re.findall(r"\bflow from (\S+) to (\S+);", system1)) == Counter(
        (f"{src}.{item}", f"{dst}.{item}") for _, src, dst, item in INTERNAL
    )
    assert Counter(re.findall(r"\bconnection (\w+) connect (\S+) to (\S+);", system1)) == Counter(
        (name, src, dst) for name, src, dst, _ in INTERNAL
    )
    assert len(re.findall(r"\b(?:connection|connect)\b", system1)) == 2 * len(INTERNAL)


def test_internal_exchange_frames_only_candidate_ports_and_their_connections() -> None:
    text = _deployment_code()
    concern = braced_body(text, "concern physicalInternalExchangeConcern")

    assert "subject candidateSystem : AEBSCandidateSoftwareRealization;" in concern
    assert "AEBTwoSystemSimulationDeployment" not in concern
    assert text.count(f"view {INTERNAL_VIEW} {{") == 1
    view = braced_body(text, f"view {INTERNAL_VIEW}")
    assert "viewpoint selected : PhysicalInternalExchangeViewpoint { frame physicalInternalExchangeConcern; }" in view
    endpoints = {port for _, src, dst, _ in INTERNAL for port in (src, dst)}
    roles = {port.split(".")[0] for port in endpoints}
    paths = roles | {p.replace(".", "::") for p in endpoints} | {name for name, *_ in INTERNAL}
    owner = "deployment::candidateVehicleSystem1"
    assert Counter(re.findall(r"\bexpose ([^;]+);", view)) == Counter(
        [owner, *(f"{owner}::{path}" for path in paths)]
    )
    assert Counter(re.findall(r"\bfilter ([^;]+);", view)) == Counter(
        f"not (@ SysML::{kind})" for kind in ("AllocationUsage", "BindingConnectorAsUsage", "FlowUsage")
    )
    assert "render asInterconnectionDiagram;" in view
    assert "attribute showAnnotationRows = false;" in view
    structure = braced_body(text, "view aebsSimulationPhysicalStructureView")
    assert "filter not (@ SysML::ConnectionUsage);" in structure


def test_internal_exchange_drawing_has_all_ten_links_and_no_context_or_loose_ends() -> None:
    path = MODEL.parent / "diagrams" / f"diagram-{INTERNAL_VIEW}.svg"
    assert path.is_file(), "The internal paths need a licensed rendering before publication"
    drawing = ElementTree.parse(path)
    # Syside also prints the query. Exposure rows and unwired port glyphs are not edges.
    wires = [line for line in drawing.iterfind(".//{*}polyline") if line.get("stroke") == "#1A1A1A"]
    assert len(wires) == len(INTERNAL)
    labels = ["".join(node.itertext()).strip() for node in drawing.iterfind(".//{*}text")]
    labels = [label for label in labels if not label.startswith(("expose ", "filter "))]
    assert labels.count("candidateVehicleSystem1 : AEBSCandidateSoftwareRealization") == 1
    for name, src, dst, _ in INTERNAL:
        assert labels.count(name) == 1, name
        for endpoint in (src, dst):
            role, port = endpoint.split(".")
            assert any(label.lstrip("^").startswith(role + " : ") for label in labels), role
            assert any(label.lstrip("^").split(" : ")[0] == port for label in labels), port
    for token in ("«end»", "«flow»", "simulationEvidenceSystem2", "AEBSystem2SimulationAssets", "evidenceCollector"):
        assert not any(token in label for label in labels), token


def test_exchange_views_suppress_non_topology_compartment_noise() -> None:
    text = MODEL.read_text(encoding="utf-8")
    view = _block(text, "view aebsSimulationPhysicalContextExchangeView")
    assert "attribute showAnnotationRows = false;" in view
    assert "attribute maxCompartmentEntries = 0;" in view


def test_dependent_execution_environment_uses_descriptive_system1_role() -> None:
    execution_model = Path(
        "textual-notation-of-model/packages/shared-assets/verification/"
        "aebs_execution_environment.sysml"
    ).read_text(encoding="utf-8")
    assert "system1" not in execution_model
    assert "candidateVehicleSystem1" in execution_model
