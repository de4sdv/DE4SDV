"""Phase 10 verification outcome vocabulary and verdict mapping.

Projected directly in memory from ``DE4SDV_EEArchitectureVerificationEvidence``
(and its linked ``INC-EE-001`` SysML v2 packages) via
``scripts/generate_ee_bench_artifacts.py`` — no committed JSON copy exists in
the repository.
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
    """Import ``scripts/generate_ee_bench_artifacts.py`` without polluting ``sys.path``."""
    mod_name = "_de4sdv_generate_ee_bench_artifacts"
    script_path = (repo_root / "scripts" / "generate_ee_bench_artifacts.py").resolve()
    cached = sys.modules.get(mod_name)
    if cached is not None and Path(getattr(cached, "__file__", "")).resolve() == script_path:
        return cached
    spec = importlib.util.spec_from_file_location(mod_name, script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load SysML projector at {script_path}")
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


class EEVehicleNetworkRouteIdentity(str, Enum):
    ZONE_CONTROLLER_ROUTE = "zoneControllerRoute"
    DIRECT_LINK_ROUTE = "directLinkRoute"


class EEVehicleNetworkScenarioIdentity(str, Enum):
    ZONE_ROUTE_NOMINAL = "zoneRouteNominal"
    DIRECT_ROUTE_NOMINAL = "directRouteNominal"
    COMMAND_FAULT_ON_ROUTE = "commandFaultOnRoute"
    LINK_DOWN_ON_ROUTE = "linkDownOnRoute"


class EEVehicleNetworkEvidenceOutcome(str, Enum):
    PASS_BOUNDED_VERIFICATION = "passBoundedVerification"
    PASS_BOUNDED_VALIDATION = "passBoundedValidation"
    FAIL_OBSERVED_BEHAVIOR = "failObservedBehavior"
    INCONCLUSIVE_MISSING_EVIDENCE = "inconclusiveMissingEvidence"
    BLOCKED_TARGET_RUNTIME = "blockedTargetRuntime"
    ERROR_EVIDENCE = "errorEvidence"


# Fail closed at import if Python enum bindings ever drift from the SysML model.
if [r.value for r in EEVehicleNetworkRouteIdentity] != _CATALOGUE["routes"]:
    raise RuntimeError("EEVehicleNetworkRouteIdentity drifted from SysML model")
if [s.value for s in EEVehicleNetworkScenarioIdentity] != _CATALOGUE["scenarios"]:
    raise RuntimeError("EEVehicleNetworkScenarioIdentity drifted from SysML model")
if [o.value for o in EEVehicleNetworkEvidenceOutcome] != _CATALOGUE["outcomes"]:
    raise RuntimeError("EEVehicleNetworkEvidenceOutcome drifted from SysML model")


def map_outcome_to_verdict(outcome: EEVehicleNetworkEvidenceOutcome) -> str:
    """Resolve ``VerdictKind`` from the SysML ``MapEEVehicleNetworkEvidenceOutcomeToVerdict`` map."""
    return VERDICT_MAP[outcome.value]


@dataclass(frozen=True)
class CaseEvaluationResult:
    case_id: str
    requirement_id: str
    outcome: EEVehicleNetworkEvidenceOutcome
    verdict: str
    reasons: tuple[str, ...]
    checked_runs: int = 0


def make_result(
    case_id: str,
    requirement_id: str,
    outcome: EEVehicleNetworkEvidenceOutcome,
    reasons: list[str] | tuple[str, ...],
    *,
    checked_runs: int = 0,
) -> CaseEvaluationResult:
    expected_req = CASE_REQUIREMENTS.get(case_id)
    if expected_req is not None and expected_req != requirement_id:
        raise ValueError(f"{case_id} maps to {expected_req} in SysML, not {requirement_id}")
    return CaseEvaluationResult(
        case_id=case_id,
        requirement_id=requirement_id,
        outcome=outcome,
        verdict=map_outcome_to_verdict(outcome),
        reasons=tuple(reasons),
        checked_runs=checked_runs,
    )
