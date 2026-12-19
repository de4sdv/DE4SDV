"""INC-AEBS-010 Phase 6–8 architecture guard tests."""

import re
from pathlib import Path

import pytest
import yaml

from sysml_shapes import strip_comments

MODEL_DIR = Path("textual-notation-of-model/packages/shared-assets/verification")
PILOT = Path(
    "methodologies/sysmod-sysmlv2/pilots/aebs-010-visualization-architecture.yaml"
)
FUNC = MODEL_DIR / "aebs_visualization_functional_architecture.sysml"
LOGIC = MODEL_DIR / "aebs_visualization_logical_architecture.sysml"
PHYS = MODEL_DIR / "aebs_visualization_physical_software_realization.sysml"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_functional_slice_defines_frame_with_per_field_provenance() -> None:
    func = _read(FUNC)
    assert "item def VisualizationFieldValue" in func
    assert "attribute sourceKind : VisualizationSourceKind;" in func
    assert "enum def VisualizationSourceKind" in func
    for kind in ("nativeAutowareAEB", "de4sdvAebsCoordinator", "displayDerived"):
        assert kind in func


def test_functional_slice_models_health_state_machine_with_guards() -> None:
    func = _read(FUNC)
    assert "state def VisualizationPresentationMachine" in func
    for state in ("unavailable", "monitoring", "warning", "intervention", "released", "stale", "invalid"):
        assert f"state {state};" in func
    # Guarded health semantics must be documented per transition and every
    # disposition (stale/unavailable/invalid/restored) must be reachable.
    for disposition in ("stale", "invalid", "unavailable", "monitoring"):
        assert f"then {disposition};" in func


def test_functional_slice_allocations_match_the_pilot_record() -> None:
    """The functional slice allocates exactly the (REQ id, function) pairs the
    pilot's ``requirement_allocations`` declare: each requirement usage's doc
    names its id, each ``allocate`` line names a function usage the flow
    declares, and the pilot must record the same pairs — never a count, never
    a set of ids blind to which function a requirement lands on."""
    func = _read(FUNC)
    needs = _read(MODEL_DIR / "aebs_visualization_needs_requirements.sysml")
    req_ids = dict(re.findall(
        r"requirement (req\w+) : VisualizationInstrumentRequirementCandidate \{\s*"
        r"doc /\* (REQ-AEBS-S2-\d+)\b", needs))
    allocated = re.findall(r"^\s*allocate (req\w+) to \w+::(\w+);", func, re.M)
    assert allocated, "the functional slice allocates no requirement"
    flow = _definition_body(func, "action def AebsVisualizationFunctionalFlow ")
    functions = set(re.findall(r"^\s*action (\w+) :", flow, re.M))
    undeclared = sorted({function for _, function in allocated} - functions)
    assert not undeclared, undeclared
    unknown = sorted({name for name, _ in allocated} - set(req_ids))
    assert not unknown, unknown
    modeled = sorted((req_ids[name], function) for name, function in allocated)
    entries = yaml.safe_load(_read(PILOT))["traceability"]["requirement_allocations"]
    declared = sorted((req, function) for entry in entries for req, function in entry.items())
    assert declared, "the pilot declares no requirement allocation"
    assert modeled == declared


def test_logical_adapter_has_no_command_path() -> None:
    logic = _read(LOGIC)
    adapter = logic.split("part def VisualizationSourceAdapterRole")[1].split("}")[0]
    # Only inbound observation ports plus one frame output may exist.
    assert "port rssDistanceIn" in adapter
    assert "port frameOut : VisualizationFrameOutput" in adapter
    forbidden = [line for line in adapter.splitlines() if "port" in line and ("Out" in line and "frameOut" not in line)]
    assert not forbidden, forbidden


def test_logical_flow_is_one_directional_sources_to_evidence() -> None:
    logic = _read(LOGIC)
    system = logic.split("part def AEBSVisualizationLogicalSystem")[1].split("part def VisualizationHealthSupervisorRole")[0]
    flows = [line.strip() for line in system.splitlines() if line.strip().startswith("connect ")]
    assert flows, "no flows modeled"
    for flow in flows:
        # No connection may end at a source role; sources are publish-only.
        assert not flow.endswith("nativeAebSource;") and "to nativeAebSource" not in flow, flow
        assert "to coordinatorSource" not in flow, flow


def test_physical_slice_pins_the_autoware_source_revision() -> None:
    phys = _read(PHYS)
    assert "f603d8759c92fb2f423f1544844e13086d79ad09" in phys
    yaml_data = yaml.safe_load(_read(PILOT))
    assert (
        yaml_data["selected_realization"]["autoware_runtime"]["source_revision"]
        == "f603d8759c92fb2f423f1544844e13086d79ad09"
    )


def test_physical_slice_selects_display_capable_ivi_target() -> None:
    phys = _read(PHYS)
    assert "sdv_ivi_cf-aosp_current-userdebug" in phys
    assert "not transferable to an HMI realization" in phys
    yaml_data = yaml.safe_load(_read(PILOT))
    assert yaml_data["selected_realization"]["aaos_target"]["lunch_target"] == (
        "sdv_ivi_cf-aosp_current-userdebug"
    )


def test_physical_slice_keeps_mw010_transport_port_unreused() -> None:
    phys = _read(PHYS)
    assert "not reused" in phys
    assert "carries no" in phys


def test_provenance_records_prevent_relabeling_coordinator_output() -> None:
    phys = _read(PHYS)
    assert "shall not be relabeled as native" in phys
    assert 'provenanceKindValue = "de4sdvAebsCoordinator"' in phys
    assert 'provenanceKindValue = "nativeAutowareAEB"' in phys


def test_blocked_predicted_trajectory_not_smuggled_back() -> None:
    phys = _read(PHYS)
    assert "blockedPredictedTrajectoryRemainsDeferred" in phys
    yaml_data = yaml.safe_load(_read(PILOT))
    assert "predicted-trajectory branch (blocked at pinned revision)" in (
        yaml_data["selected_realization"]["deferred_sources"]
    )


def test_all_six_preflight_gates_modeled() -> None:
    phys = _read(PHYS)
    for gate in (
        "gateIviBuildBoot",
        "gateFrameworkServices",
        "gateGatewayJavaSample",
        "gateNativeToJavaPayload",
        "gateVmToVmConnectivity",
        "gateNoUpstreamFork",
    ):
        assert f"part {gate} : ReadinessPreflightGate" in phys
    yaml_data = yaml.safe_load(_read(PILOT))
    assert len(yaml_data["preflight_gates"]) == 6


def test_kill_gate_forbids_fallbacks() -> None:
    phys = _read(PHYS)
    assert "item realizationKillGate : IncrementLifecycleDecision" in phys
    for forbidden in ("host webpage", "screenshot mock", "unreviewed upstream fork"):
        assert forbidden in phys


# System 1 source roles sit in the observation context; System 2 roles sit
# inside the instrument (owner decision 2026-10-09, option C).
@pytest.mark.parametrize(
    "logical_role,physical_element",
    [
        ("nativeAebSource", "pinnedAeb"),
        ("coordinatorSource", "coordinator"),
        ("instrument.sourceAdapter", "instrument.sourceAdapter"),
        ("instrument.transport", "instrument.transport"),
        ("instrument.ingress", "instrument.iviGuest.gatewayIngress"),
        ("instrument.displayService", "instrument.iviGuest.dataTunnel"),
        ("instrument.application", "instrument.iviGuest.displayApp"),
        ("instrument.evidence", "instrument.evidenceRecorder"),
    ],
)
def test_logical_roles_allocated_to_selected_physical_elements(
    logical_role: str, physical_element: str
) -> None:
    phys = " ".join(strip_comments(_read(PHYS)).split())
    # Direct members use qualified names. Nested instrument paths are feature chains.
    sep = "." if "." in logical_role else "::"
    assert f"allocate logicalSystem{sep}{logical_role} to physicalSystem{sep}{physical_element};" in phys


def test_physical_system_declares_no_source_side_command_ports() -> None:
    phys = _read(PHYS)
    system = phys.split("part def AEBSVisualizationInstrumentRealization")[1].split(
        "part physicalSystem :"
    )[0]
    assert "part def AEBSVisualizationSoftwareRealization" in system
    for token in ("cmdIn", "commandIn", "controlOut", "brakeOut"):
        assert token not in system


def _definition_body(text: str, header: str) -> str:
    start = text.index(header)
    depth, index = 0, text.index("{", start)
    for position in range(index, len(text)):
        depth += {"{": 1, "}": -1}.get(text[position], 0)
        if depth == 0:
            return text[index + 1:position]
    raise AssertionError(header)


@pytest.mark.parametrize(
    "path,instrument_def,context_def",
    [
        (LOGIC, "AEBSVisualizationLogicalInstrument", "AEBSVisualizationLogicalSystem"),
        (PHYS, "AEBSVisualizationInstrumentRealization", "AEBSVisualizationSoftwareRealization"),
    ],
)
def test_instrument_specializes_the_soi_and_holds_no_system1_part(path, instrument_def, context_def) -> None:
    text = _read(path)
    assert f"part def {instrument_def} :> AEBSVisualizationTestSystem {{" in text
    instrument = _definition_body(text, f"part def {instrument_def} ")
    for system1 in ("NativeAEBSourceRole", "De4sdvCoordinatorSourceRole", "PinnedAutowareAEBExecution",
                    "De4sdv009bCoordinatorExecution"):
        assert system1 not in instrument, (instrument_def, system1)
    context = _definition_body(text, f"part def {context_def} ")
    assert f"part instrument : {instrument_def};" in context


def test_yaml_model_artifact_paths_exist() -> None:
    data = yaml.safe_load(_read(PILOT))
    for artifact in data["model_artifacts"]:
        assert Path(artifact["path"]).exists(), artifact["path"]


def test_yaml_claim_boundary_defers_evidence() -> None:
    data = yaml.safe_load(_read(PILOT))
    assert "No executable implementation" in data["claim_boundary"]
    assert "Preflight gates are planned questions, not results" in data["claim_boundary"]
