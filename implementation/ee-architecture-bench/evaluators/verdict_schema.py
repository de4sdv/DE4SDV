"""Phase 10a verification outcome vocabulary and verdict mapping.

Mirrors ``DE4SDV_EEArchitectureVerificationEvidence`` in
``textual-notation-of-model/packages/features/ee/ee_architecture_verification_evidence.sysml``.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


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


def map_outcome_to_verdict(outcome: EEVehicleNetworkEvidenceOutcome) -> str:
    """Exact mirror of ``MapEEVehicleNetworkEvidenceOutcomeToVerdict``."""
    if outcome in (
        EEVehicleNetworkEvidenceOutcome.PASS_BOUNDED_VERIFICATION,
        EEVehicleNetworkEvidenceOutcome.PASS_BOUNDED_VALIDATION,
    ):
        return "pass"
    if outcome == EEVehicleNetworkEvidenceOutcome.FAIL_OBSERVED_BEHAVIOR:
        return "fail"
    if outcome == EEVehicleNetworkEvidenceOutcome.ERROR_EVIDENCE:
        return "error"
    return "inconclusive"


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
    return CaseEvaluationResult(
        case_id=case_id,
        requirement_id=requirement_id,
        outcome=outcome,
        verdict=map_outcome_to_verdict(outcome),
        reasons=tuple(reasons),
        checked_runs=checked_runs,
    )
