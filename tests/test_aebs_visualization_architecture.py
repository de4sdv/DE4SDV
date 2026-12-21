"""INC-AEBS-010 Phase 6–8 architecture guard tests."""

import re
from collections import Counter
from pathlib import Path

import pytest
import yaml

from sysml_shapes import SHORT_NAME, braced_body, code_with_offsets, strip_comments

MODEL_DIR = Path("textual-notation-of-model/packages/shared-assets/verification")
TEST_ARTICLE = Path("implementation/aebs-aaos-sdv-visualization-bench/config/test-article.yaml")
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


def _responsible_stage(requirement_id: str, origins: set[str]) -> str:
    """Use the governed needs (independently checked in the framing tests), not a copy of the allocation table."""
    if origins == {"needFailClosedDegradation"}:
        # Frame rejection belongs to validation; the supervisor owns the resulting health dispositions.
        return "validate" if requirement_id == "REQ-AEBS-S2-008" else "supervise"
    if origins == {"needCorrelatableEvidence"}:
        return "record"
    if origins == {"needLiveVisualizationOnAAOS", "needCorrelatableEvidence"}:
        return "present"
    if origins == {"needLiveVisualizationOnAAOS", "needPreservedSourceProvenance"}:
        return "assemble"
    assert origins in ({"needLiveVisualizationOnAAOS"}, {"needNonInterference"}), (requirement_id, origins)
    return "observe"


def _check_functional_allocations(source: str, raw: str | None = None) -> None:
    if raw is None:
        raw = _read(MODEL_DIR / "aebs_visualization_needs_requirements.sysml")
    needs = braced_body(raw, "package VisualizationRequirements")
    derivations = re.findall(r"\bDerivesFromNeed\s+connect\s+(\w+)\s+to\s+(\w+);", code_with_offsets(raw))
    req_ids = {}
    for usage in re.finditer(
        rf"\brequirement\s+{SHORT_NAME}(req\w+)\s*:\s*VisualizationInstrumentRequirementCandidate\s*\{{",
        code_with_offsets(needs, keep_identifiers=True),
    ):
        identity = re.match(r"\s*doc\s*/\*\s*(REQ-AEBS-S2-\d{3})\b", needs[usage.end():])
        assert identity and usage[1] not in req_ids, usage[1]
        req_ids[usage[1]] = identity[1]

    # A set of IDs cannot detect two exchanged identities. The order here is
    # the reviewed ID sequence, independent of declaration and allocation order.
    for number, name in enumerate((
        "reqSourceFidelity", "reqNativeParticipation", "reqDe4sdvParticipation",
        "reqNonInterference", "reqFailClosedFreshness", "reqAvailabilityDisposition",
        "reqInvalidRejection", "reqRestorationBehavior", "reqRealAAOSRendering", "reqEvidenceCorrelation",
    ), 2):
        assert req_ids.get(name) == f"REQ-AEBS-S2-{number:03d}", f"reviewed identity: {name}"

    func = " ".join(code_with_offsets(source, keep_identifiers=True).split())
    assert func.startswith("package DE4SDV_AEBSVisualizationFunctionalArchitecture {")
    assert "private import DE4SDV_AEBSVisualizationNeedsRequirements::*;" in func
    assert func.count("action def AebsVisualizationFunctionalFlow {") == 1
    flow = braced_body(func, "action def AebsVisualizationFunctionalFlow ")
    functions = Counter(re.findall(rf"\baction {SHORT_NAME}(\w+) :", flow))
    matches = list(re.finditer(
        rf"\ballocation {SHORT_NAME}(\w+) : System2RequirementToFunction "
        r"allocate (req\w+) to AebsVisualizationFunctionalFlow::(\w+);", func,
    ))
    assert len(matches) == len(re.findall(r"\ballocate\b", func)), "unexpected allocation owner or type"
    assert len({match[1] for match in matches}) == len(matches)
    for match in matches:
        name, requirement, target = match.groups()
        prefix = func[:match.start()]
        assert prefix.count("{") - prefix.count("}") == 1, "unexpected allocation scope"
        assert requirement in req_ids and functions[target] == 1, (name, requirement, target)
        origins = {need for need, req in derivations if req == requirement}
        expected = _responsible_stage(req_ids[requirement], origins)
        assert target == expected, f"redirected allocation: {requirement} to {target}, expected {expected}"
    ids = sorted(req_ids[match[2]] for match in matches)
    assert ids == [f"REQ-AEBS-S2-{n:03d}" for n in range(2, 12)], "allocation coverage"


def test_functional_slice_allocates_the_reviewed_requirements_to_their_stages() -> None:
    _check_functional_allocations(_read(FUNC))


@pytest.mark.parametrize("mutation, reason", [
    ("missing", "allocation coverage"), ("duplicate", "allocation coverage"),
    ("wrong owner", "unexpected allocation owner"), ("swapped stages", "redirected allocation"),
    ("nested allocation", "unexpected allocation scope"),
])
def test_rejects_broken_functional_allocations(mutation: str, reason: str) -> None:
    source = _read(FUNC)
    line = "allocate reqSourceFidelity to AebsVisualizationFunctionalFlow::assemble;"
    assert source.count(line) == 1
    if mutation == "swapped stages":
        other = "allocate reqNativeParticipation to AebsVisualizationFunctionalFlow::observe;"
        assert source.count(other) == 1
        altered = source.replace(other, other.replace("observe", "assemble"))
        altered = altered.replace(line, line.replace("assemble", "observe"))
    elif mutation == "nested allocation":
        start = source.index("allocation sourceFidelityAllocation :")
        end = source.index(line) + len(line)
        altered = source[:start] + "package OtherOwner { " + source[start:end] + " }" + source[end:]
    elif mutation == "wrong owner":
        altered = source.replace(line, line.replace("AebsVisualizationFunctionalFlow", "OtherFlow"))
    elif mutation == "duplicate":
        altered = source.replace(line, line + "\n  allocation extra : System2RequirementToFunction " + line)
    else:
        altered = source.replace(line, "// " + line)
    with pytest.raises(AssertionError, match=reason):
        _check_functional_allocations(altered)


def test_allocation_rejects_exchanged_requirement_ids() -> None:
    raw = _read(MODEL_DIR / "aebs_visualization_needs_requirements.sysml")
    first, second = (f"doc /* REQ-AEBS-S2-00{n} " for n in (2, 3))
    assert raw.count(first) == raw.count(second) == 1
    swapped = raw.replace(first, "__swap__").replace(second, first).replace("__swap__", second)
    with pytest.raises(AssertionError, match="reviewed identity"):
        _check_functional_allocations(_read(FUNC), swapped)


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
    source = braced_body(_read(PHYS), "part def PinnedAutowareAEBExecution")
    lock = yaml.safe_load(_read(Path("implementation/aebs-autoware-nominal-vehicle-target-bench/runtime-lock.yaml")))
    commits = [s["commit"] for s in lock["sources"] if s["name"] == "autoware_universe"]
    assert commits == ["f603d8759c92fb2f423f1544844e13086d79ad09"]
    assert commits[0] in source


def test_physical_slice_selects_display_capable_ivi_target() -> None:
    target = braced_body(_read(PHYS), "part def SdvIviCfGuestTarget")
    assert "sdv_ivi_cf-aosp_current-userdebug" in target
    assert "not transferable to an HMI realization" in target
    instrument = braced_body(strip_comments(_read(PHYS)), "part def AEBSVisualizationInstrumentRealization")
    assert "part iviGuest : SdvIviCfGuestTarget {" in instrument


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
    branch = braced_body(
        _read(PHYS), "item blockedPredictedTrajectoryRemainsDeferred : BlockedRealizationBranchRecord"
    )
    assert "predicted-trajectory branch stays blocked at the pinned source" in branch
    assert "ref part pinnedSource = physicalSystem.pinnedAeb;" in strip_comments(branch)


def test_all_six_preflight_gates_modeled() -> None:
    phys = _read(PHYS)
    gates = []
    for match in re.finditer(r"\bpart (\w+) : ReadinessPreflightGate \{", code_with_offsets(phys)):
        identity = re.match(r"\s*doc\s*/\*\s*(PF-AEBS-010-\d{3}):", phys[match.end():])
        assert identity, match[1]
        gates.append(f"{identity[1]} {match[1]}")
    article = yaml.safe_load(_read(TEST_ARTICLE))["preflight_gates"]
    assert Counter(gates) == Counter(article["gates"])
    assert sorted(gate.split()[0] for gate in gates) == [f"PF-AEBS-010-{n:03d}" for n in range(1, 7)]
    assert {gate.split()[1] for gate in gates} == {
        "gateIviBuildBoot", "gateFrameworkServices", "gateGatewayJavaSample",
        "gateNativeToJavaPayload", "gateVmToVmConnectivity", "gateNoUpstreamFork",
    }
    assert article["kill_gate"] == "realizationKillGate"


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
    # Both direct sources and nested roles must retain their observation context.
    assert f"allocate logicalSystem.{logical_role} to physicalSystem.{physical_element};" in phys


def test_physical_system_declares_no_source_side_command_ports() -> None:
    phys = _read(PHYS)
    system = phys.split("part def AEBSVisualizationInstrumentRealization")[1].split(
        "part physicalSystem :"
    )[0]
    assert "part def AEBSVisualizationSoftwareRealization" in system
    for token in ("cmdIn", "commandIn", "controlOut", "brakeOut"):
        assert token not in system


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
    instrument = braced_body(text, f"part def {instrument_def} ")
    for system1 in ("NativeAEBSourceRole", "De4sdvCoordinatorSourceRole", "PinnedAutowareAEBExecution",
                    "De4sdv009bCoordinatorExecution"):
        assert system1 not in instrument, (instrument_def, system1)
    context = braced_body(text, f"part def {context_def} ")
    assert f"part instrument : {instrument_def};" in context


def test_architecture_selects_the_realization_without_claiming_execution() -> None:
    text = " ".join(_read(PHYS).replace("*", " ").split())
    assert "No execution evidence is claimed by this slice" in text
    assert "readiness preflight is recorded as gates, not as results" in text
    for path in (FUNC, LOGIC, PHYS):
        assert not re.search(r"\b(?:verification|verify|satisfy)\b", code_with_offsets(_read(path)))
