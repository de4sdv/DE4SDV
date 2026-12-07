"""Verification outcome vocabulary and verdict mapping for the E/E vehicle-network bench.

Projected directly in memory from ``DE4SDV_EEVehicleNetworkVerification``
and its linked living ``shared-assets/ee-vehicle-network/`` SysML v2 packages via
``scripts/generate_ee_timed_bench_artifacts.py`` — zero committed JSON copies
exist under ``implementation/ee-network-timing-bench/``.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import importlib.util
from pathlib import Path
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]


def load_sysml_projector(repo_root: Path = REPO_ROOT) -> Any:
    """Import ``scripts/generate_ee_timed_bench_artifacts.py`` without polluting ``sys.path``."""
    mod_name = "_de4sdv_generate_ee_timed_bench_artifacts"
    script_path = (repo_root / "scripts" / "generate_ee_timed_bench_artifacts.py").resolve()
    cached = sys.modules.get(mod_name)
    if cached is not None and Path(getattr(cached, "__file__", "")).resolve() == script_path:
        return cached
    spec = importlib.util.spec_from_file_location(mod_name, script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load INC-EE-002 SysML projector at {script_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = module
    spec.loader.exec_module(module)
    return module


_PROJECTOR = load_sysml_projector(REPO_ROOT)
_CATALOGUE = _PROJECTOR.build_case_catalogue_dict(REPO_ROOT)

INCREMENT_ID: str = _CATALOGUE["increment"]
CONFIGURATION_IDENTITY: str = _CATALOGUE["configurationIdentity"]
VERDICT_MAP: dict[str, str] = dict(_CATALOGUE["verdictMap"])
CASE_REQUIREMENTS: dict[str, str] = {
    entry["caseId"]: entry["requirementId"] for entry in _CATALOGUE["cases"]
}


class EETimedVehicleNetworkRouteIdentity(str, Enum):
    ZONE_CONTROLLER_ROUTE = "zoneControllerRoute"
    DIRECT_LINK_ROUTE = "directLinkRoute"


class EETimedVehicleNetworkScenarioIdentity(str, Enum):
    ZONE_ROUTE_SHAPED_LOAD = "zoneRouteShapedLoad"
    DIRECT_ROUTE_BACKBONE_LOAD = "directRouteBackboneLoad"
    ZONE_ROUTE_UNSHAPED_CONTROL = "zoneRouteUnshapedControl"
    CLOCK_SYNC_AND_OFFSET_UNDER_LOAD = "clockSyncAndOffsetUnderLoad"
    FAULT_OR_UNTIMELY_UNDER_LOAD = "faultOrUntimelyUnderLoad"


class EETimedTrafficShapingMode(str, Enum):
    SHAPED_STRICT_PRIORITY = "shapedStrictPriority"
    UNSHAPED_BASELINE = "unshapedBaseline"


class EETimedClockTestCondition(str, Enum):
    SYNCHRONIZED_BOUNDED_DRIFT = "synchronizedBoundedDrift"
    OFFSET_INJECTED_PLUS_150_MS = "offsetInjectedPlus150Ms"
    OFFSET_INJECTED_MINUS_150_MS = "offsetInjectedMinus150Ms"


class EETimedVehicleNetworkEvidenceOutcome(str, Enum):
    PASS_BOUNDED_VERIFICATION = "passBoundedVerification"
    PASS_BOUNDED_VALIDATION = "passBoundedValidation"
    FAIL_OBSERVED_BEHAVIOR = "failObservedBehavior"
    INCONCLUSIVE_MISSING_EVIDENCE = "inconclusiveMissingEvidence"
    BLOCKED_TARGET_RUNTIME = "blockedTargetRuntime"
    ERROR_EVIDENCE = "errorEvidence"


# Fail closed at import if Python enum bindings ever drift from the SysML model.
if [r.value for r in EETimedVehicleNetworkRouteIdentity] != _CATALOGUE["routes"]:
    raise RuntimeError("EETimedVehicleNetworkRouteIdentity drifted from SysML model")
if [s.value for s in EETimedVehicleNetworkScenarioIdentity] != _CATALOGUE["scenarios"]:
    raise RuntimeError("EETimedVehicleNetworkScenarioIdentity drifted from SysML model")
if [m.value for m in EETimedTrafficShapingMode] != _CATALOGUE["shapingModes"]:
    raise RuntimeError("EETimedTrafficShapingMode drifted from SysML model")
if [c.value for c in EETimedClockTestCondition] != _CATALOGUE["clockConditions"]:
    raise RuntimeError("EETimedClockTestCondition drifted from SysML model")
if [o.value for o in EETimedVehicleNetworkEvidenceOutcome] != _CATALOGUE["outcomes"]:
    raise RuntimeError("EETimedVehicleNetworkEvidenceOutcome drifted from SysML model")
if len(CASE_REQUIREMENTS) != 13:
    raise RuntimeError(f"Expected 13 INC-EE-002 cases in SysML, found {len(CASE_REQUIREMENTS)}")


def map_outcome_to_verdict(outcome: EETimedVehicleNetworkEvidenceOutcome) -> str:
    """Resolve ``VerdictKind`` from SysML ``MapEEVehicleNetworkEvidenceOutcomeToVerdict``."""
    return VERDICT_MAP[outcome.value]


@dataclass(frozen=True)
class CaseEvaluationResult:
    case_id: str
    requirement_id: str
    outcome: EETimedVehicleNetworkEvidenceOutcome
    verdict: str
    reasons: tuple[str, ...]
    checked_runs: int = 0


def make_result(
    case_id: str,
    requirement_id: str,
    outcome: EETimedVehicleNetworkEvidenceOutcome,
    reasons: list[str] | tuple[str, ...],
    *,
    checked_runs: int = 0,
) -> CaseEvaluationResult:
    expected_req = CASE_REQUIREMENTS.get(case_id)
    if expected_req is None or expected_req != requirement_id:
        raise ValueError(f"{case_id} maps to {expected_req!r} in SysML, not {requirement_id!r}")
    return CaseEvaluationResult(
        case_id=case_id,
        requirement_id=requirement_id,
        outcome=outcome,
        verdict=map_outcome_to_verdict(outcome),
        reasons=tuple(reasons),
        checked_runs=checked_runs,
    )
