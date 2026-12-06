#!/usr/bin/env python3
"""Deterministic ADR 0011 SysML-to-ASAM OpenODD 1.0.0 JSON exporter for INC-ODD-001.

SysML v2 (``DE4SDV_ODDMonitoringVerificationEvidence::oddMonitoringBenchRuntimeTopology``)
is the single source of truth. This tool reads exclusively from:

1. An official serialized SysML v2 API baseline export bundle
   (``--export-bundle``, schema ``de4sdv-sysml-api-baseline-export/v1``), OR
2. A live SysML v2 API server (``--api-url``, ``--project-id``, ``--commit-id``)
   using :class:`de4sdv.sysml_api.client.ApiClient`.

It never parses ``.sysml`` source text directly for ODD bounds and never commits
generated JSON or YAML files into ``implementation/odd-monitoring-bench/``.

On demand, it emits:
- ``highway_corridor.openodd.json``: the single read-only ASAM OpenODD 1.0.0 JSON
  artifact serving as both the projected OpenODD specification and the offline
  runtime monitor ruleset (zero redundant YAML copy, zero hard-coded overrides).
- Optional runtime Eclipse S-CORE, SOME/IP, Launch Manager, and bench topology
  JSON artifacts under ``--out-dir/runtime/`` when ``--emit-runtime-configs`` is set.

Notice: DE4SDV makes no ASAM OpenODD tool conformance, safety, SOTIF, or on-road
claim from this projection.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

BENCH_DIR = Path("implementation/odd-monitoring-bench")
EXPECTED_EXPORT_SCHEMA = "de4sdv-sysml-api-baseline-export/v1"
EXPECTED_OPENODD_SCHEMA = "de4sdv.openodd.projected_ruleset.v1"
EXPECTED_TOPOLOGY_SCHEMA = "de4sdv.odd_bench_topology.v1"

REQUIRED_ENUMS: tuple[str, ...] = (
    "RoadwayClass",
    "LaneMarkingState",
    "OperationalZoneStatus",
    "PrecipitationClass",
    "IlluminationClass",
    "PerceptionInputHealth",
    "ODDComplianceState",
    "ODDEngagementGateKind",
    "ODDStatusCause",
    "ODDMonitoringScenarioIdentity",
    "ODDMonitoringEvidenceOutcome",
)

PROCESS_DEPLOYMENTS: tuple[str, ...] = (
    "rulesetIdentityServiceDeployment",
    "someipdDeployment",
    "gatewaydDeployment",
    "complianceMonitorAppDeployment",
)

EVENT_BINDINGS: tuple[str, ...] = (
    "rulesetBoundsEventBinding",
    "onboardObservationEventBinding",
    "externalWorldObservationEventBinding",
    "engagementGateEventBinding",
    "statusNotificationEventBinding",
    "activationRequestEventBinding",
)

WEATHER_PRESETS: tuple[str, ...] = (
    "clearDayPreset",
    "lightRainPreset",
    "heavyRainPreset",
    "denseFogPreset",
    "nightDarkPreset",
)

CONFIG_ROLES: tuple[str, ...] = (
    "framingModelConfigRole",
    "operationalDomainModelConfigRole",
    "operationalContextModelConfigRole",
    "needsRequirementsModelConfigRole",
    "functionalArchitectureModelConfigRole",
    "logicalArchitectureModelConfigRole",
    "physicalSoftwareModelConfigRole",
    "variabilityConfigRole",
    "verificationEvidenceModelConfigRole",
    "openOddExporterConfigRole",
    "benchContractsConfigRole",
)


class ProjectionError(RuntimeError):
    """Raised when the ADR 0011 SysML graph is incomplete or fails invariant checks."""


@dataclass(frozen=True)
class ModelSource:
    elements: list[dict[str, Any]]
    git_commit: str
    source_kind: str


class SysmlGraphReader:
    """Strict KerML/SysML v2 API JSON graph reader (zero .sysml text parsing)."""

    def __init__(self, elements: list[dict[str, Any]]) -> None:
        if not elements:
            raise ProjectionError("SysML element graph is empty")
        self.elements = elements
        self.by_id: dict[str, dict[str, Any]] = {}
        for elem in elements:
            eid = elem.get("@id")
            if isinstance(eid, str):
                self.by_id[eid] = elem

    def get(self, ref: Any) -> dict[str, Any] | None:
        if isinstance(ref, dict) and isinstance(ref.get("@id"), str):
            return self.by_id.get(ref["@id"])
        return None

    def resolve_name(self, elem: dict[str, Any]) -> str | None:
        name = elem.get("declaredName") or elem.get("name")
        if isinstance(name, str) and name:
            return name
        for rel_ref in elem.get("ownedRelationship", []):
            rel = self.get(rel_ref)
            if not rel:
                continue
            if rel.get("@type") == "Redefinition":
                redef = self.get(rel.get("redefinedFeature"))
                if redef:
                    rname = redef.get("declaredName") or redef.get("name")
                    if isinstance(rname, str) and rname:
                        return rname
        return None

    def find_unique(
        self,
        *,
        element_type: str,
        name: str | None = None,
        short_name: str | None = None,
    ) -> dict[str, Any]:
        hits: list[dict[str, Any]] = []
        for elem in self.elements:
            if elem.get("@type") != element_type:
                continue
            if name is not None and self.resolve_name(elem) != name:
                continue
            if short_name is not None and (
                elem.get("declaredShortName") != short_name and elem.get("shortName") != short_name
            ):
                continue
            hits.append(elem)
        if len(hits) != 1:
            raise ProjectionError(
                f"Expected exactly 1 {element_type} (name={name!r}, short_name={short_name!r}), "
                f"found {len(hits)}"
            )
        return hits[0]

    def read_enum_literals(self, enum_name: str) -> list[str]:
        enum_def = self.find_unique(element_type="EnumerationDefinition", name=enum_name)
        literals: list[str] = []
        for rel_ref in enum_def.get("ownedRelationship", []):
            rel = self.get(rel_ref)
            if not rel or rel.get("@type") not in ("VariantMembership", "OwningMembership", "FeatureMembership"):
                continue
            for mid in rel.get("ownedRelatedElement", []):
                mem = self.get(mid)
                if mem and mem.get("@type") == "EnumerationUsage":
                    lname = self.resolve_name(mem)
                    if lname:
                        literals.append(lname)
        if not literals or len(literals) != len(set(literals)):
            raise ProjectionError(f"Invalid or duplicate enum literals for {enum_name}: {literals}")
        return literals

    def eval_expression(self, expr: dict[str, Any]) -> Any:
        etype = expr.get("@type")
        if etype in ("LiteralString", "LiteralInteger", "LiteralRational", "LiteralBoolean"):
            return expr.get("value")
        if etype == "FeatureReferenceExpression":
            for rel_ref in expr.get("ownedRelationship", []):
                rel = self.get(rel_ref)
                if rel and rel.get("@type") == "Membership":
                    mem = self.get(rel.get("memberElement"))
                    if mem:
                        lname = self.resolve_name(mem)
                        if lname:
                            return lname
            raise ProjectionError(f"Unresolvable FeatureReferenceExpression: {expr.get('@id')}")
        if etype == "OperatorExpression":
            op = expr.get("operator")
            args: list[Any] = []
            for rel_ref in expr.get("ownedRelationship", []):
                rel = self.get(rel_ref)
                if not rel or rel.get("@type") not in ("ParameterMembership", "FeatureMembership"):
                    continue
                for mid in rel.get("ownedRelatedElement", []):
                    param = self.get(mid)
                    if not param:
                        continue
                    for prel_ref in param.get("ownedRelationship", []):
                        prel = self.get(prel_ref)
                        if prel and prel.get("@type") == "FeatureValue":
                            for val_ref in prel.get("ownedRelatedElement", []):
                                val_el = self.get(val_ref)
                                if val_el is not None:
                                    args.append(self.eval_expression(val_el))
            if op == ",":
                flat: list[Any] = []
                for arg in args:
                    if isinstance(arg, list):
                        flat.extend(arg)
                    else:
                        flat.append(arg)
                return flat
            if op == "-" and len(args) == 1 and isinstance(args[0], (int, float)):
                return -args[0]
            raise ProjectionError(f"Unsupported OperatorExpression operator={op!r} args={args!r}")
        raise ProjectionError(f"Unsupported SysML value expression @type={etype!r}")

    def read_reference_subsetting_chain(self, part_usage: dict[str, Any]) -> str | None:
        for rel_ref in part_usage.get("ownedRelationship", []):
            rel = self.get(rel_ref)
            if not rel or rel.get("@type") != "ReferenceSubsetting":
                continue
            ref_feat = self.get(rel.get("referencedFeature"))
            if not ref_feat:
                continue
            chain: list[str] = []
            for crel_ref in ref_feat.get("ownedRelationship", []):
                crel = self.get(crel_ref)
                if crel and crel.get("@type") == "FeatureChaining":
                    cfeat = self.get(crel.get("chainingFeature"))
                    if cfeat:
                        cname = self.resolve_name(cfeat)
                        if cname:
                            chain.append(cname)
            if chain:
                return ".".join(chain)
            direct = self.resolve_name(ref_feat)
            if direct:
                return direct
        return None

    def read_part(self, part_usage: dict[str, Any]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for rel_ref in part_usage.get("ownedRelationship", []):
            rel = self.get(rel_ref)
            if not rel or rel.get("@type") not in ("FeatureMembership", "OwningMembership"):
                continue
            for mid in rel.get("ownedRelatedElement", []):
                mem = self.get(mid)
                if not mem:
                    continue
                mtype = mem.get("@type")
                mname = self.resolve_name(mem)
                if not mname:
                    continue
                if mtype == "AttributeUsage":
                    for mrel_ref in mem.get("ownedRelationship", []):
                        mrel = self.get(mrel_ref)
                        if mrel and mrel.get("@type") == "FeatureValue":
                            vals = [
                                self.eval_expression(v)
                                for vref in mrel.get("ownedRelatedElement", [])
                                if (v := self.get(vref)) is not None
                            ]
                            if len(vals) != 1:
                                raise ProjectionError(
                                    f"Expected 1 FeatureValue on attribute {mname!r}, found {len(vals)}"
                                )
                            out[mname] = vals[0]
                elif mtype == "PartUsage":
                    chain = self.read_reference_subsetting_chain(mem)
                    if chain is not None:
                        out[mname] = chain
                    else:
                        out[mname] = self.read_part(mem)
        return out

    def read_verification_cases(self) -> list[dict[str, str]]:
        # Index verification case definitions first for table attributes.
        vc_defs: dict[str, dict[str, str]] = {}
        for elem in self.elements:
            if elem.get("@type") != "VerificationCaseDefinition":
                continue
            dname = self.resolve_name(elem)
            if not dname or not dname.startswith("ODD"):
                continue
            attrs = self.read_part(elem)
            if "verifiedRequirement" in attrs:
                vc_defs[dname] = {
                    "verifiedRequirement": str(attrs["verifiedRequirement"]),
                    "verificationMethod": str(attrs["verificationMethod"]),
                    "verificationScenarios": str(attrs["verificationScenarios"]),
                    "verificationCriteria": str(attrs["verificationCriteria"]),
                    "verificationStatus": str(attrs["verificationStatus"]),
                }

        cases: list[dict[str, str]] = []
        for elem in self.elements:
            if elem.get("@type") != "VerificationCaseUsage":
                continue
            short = elem.get("declaredShortName") or elem.get("shortName")
            if not isinstance(short, str) or not short.startswith("VC-ODD-"):
                continue
            uname = self.resolve_name(elem) or ""
            def_name = ""
            for rel_ref in elem.get("ownedRelationship", []):
                rel = self.get(rel_ref)
                if rel and rel.get("@type") == "FeatureTyping":
                    t = self.get(rel.get("type"))
                    if t:
                        def_name = self.resolve_name(t) or ""
            if def_name not in vc_defs:
                raise ProjectionError(f"{short} ({uname}) missing VerificationCaseDefinition attributes ({def_name!r})")
            info = vc_defs[def_name]
            cases.append(
                {
                    "caseId": short,
                    "caseUsage": uname,
                    "caseDefinition": def_name,
                    **info,
                }
            )
        cases.sort(key=lambda c: c["caseId"])
        if len(cases) != 13:
            raise ProjectionError(f"Expected 13 VC-ODD verification cases, found {len(cases)}")
        return cases


def _as_list(value: Any, *, field: str) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return list(value)
    return [value]


def _require_str(mapping: dict[str, Any], key: str, *, ctx: str) -> str:
    val = mapping.get(key)
    if not isinstance(val, str):
        raise ProjectionError(f"Expected string {ctx}.{key}, got {val!r}")
    return val


def _require_int(mapping: dict[str, Any], key: str, *, ctx: str) -> int:
    val = mapping.get(key)
    if isinstance(val, bool) or not isinstance(val, int):
        raise ProjectionError(f"Expected integer {ctx}.{key}, got {val!r}")
    return val


def _require_num(mapping: dict[str, Any], key: str, *, ctx: str) -> float:
    val = mapping.get(key)
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ProjectionError(f"Expected real number {ctx}.{key}, got {val!r}")
    return float(val)


def _require_bool(mapping: dict[str, Any], key: str, *, ctx: str) -> bool:
    val = mapping.get(key)
    if not isinstance(val, bool):
        raise ProjectionError(f"Expected boolean {ctx}.{key}, got {val!r}")
    return val


def _require_part(mapping: dict[str, Any], key: str, *, ctx: str) -> dict[str, Any]:
    val = mapping.get(key)
    if not isinstance(val, dict):
        raise ProjectionError(f"Expected child part {ctx}.{key}, got {val!r}")
    return val


def load_model_from_export_bundle(bundle_path: Path) -> ModelSource:
    if not bundle_path.is_file():
        raise ProjectionError(f"Missing SysML export bundle: {bundle_path}")
    try:
        raw = json.loads(bundle_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ProjectionError(f"Malformed JSON in export bundle {bundle_path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ProjectionError(f"Export bundle root must be a JSON object: {bundle_path}")
    schema = raw.get("schema")
    if schema != EXPECTED_EXPORT_SCHEMA:
        raise ProjectionError(
            f"Unexpected export bundle schema {schema!r} (expected {EXPECTED_EXPORT_SCHEMA!r})"
        )
    elements = raw.get("elements")
    if not isinstance(elements, list) or not elements:
        raise ProjectionError(f"Export bundle has no elements: {bundle_path}")
    git_commit = str(raw.get("git_commit") or "unknown")
    return ModelSource(elements=elements, git_commit=git_commit, source_kind="baseline_export_bundle")


def load_model_from_api(
    *,
    api_url: str,
    project_id: str,
    commit_id: str,
    token: str | None = None,
    client: Any = None,
) -> ModelSource:
    if client is None:
        from de4sdv.sysml_api.client import ApiClient

        api = ApiClient(base_url=api_url, token=token)
    else:
        api = client
    elements = api.get_all(f"/projects/{project_id}/commits/{commit_id}/elements")
    if not isinstance(elements, list) or not elements:
        raise ProjectionError(
            f"SysML v2 API returned no elements for project={project_id!r} commit={commit_id!r}"
        )
    return ModelSource(elements=elements, git_commit=commit_id, source_kind="sysml_v2_api")


def extract_odd_projection(source: ModelSource) -> dict[str, Any]:
    """Extract and validate all INC-ODD-001 ruleset and bench topology data from ADR 0011 graph."""
    graph = SysmlGraphReader(source.elements)

    enums: dict[str, list[str]] = {name: graph.read_enum_literals(name) for name in REQUIRED_ENUMS}

    configured_product = graph.find_unique(element_type="PartUsage", short_name="ODD-CONFIG-001")
    cfg_attrs = graph.read_part(configured_product)
    receipt_sha256 = _require_str(cfg_attrs, "receiptSha256", ctx="ODD-CONFIG-001")
    if len(receipt_sha256) != 64 or any(c not in "0123456789abcdef" for c in receipt_sha256):
        raise ProjectionError(f"Invalid ODD-CONFIG-001 receiptSha256: {receipt_sha256!r}")

    topo_el = graph.find_unique(element_type="PartUsage", name="oddMonitoringBenchRuntimeTopology")
    topo = graph.read_part(topo_el)

    increment_id = _require_str(topo, "incrementId", ctx="topology")
    config_id = _require_str(topo, "configurationId", ctx="topology")
    bench_id = _require_str(topo, "benchId", ctx="topology")
    sim_map = _require_str(topo, "simulatorMap", ctx="topology")
    sim_pin = _require_str(topo, "simulatorVersionPin", ctx="topology")
    vehicle_bp = _require_str(topo, "vehicleBlueprint", ctx="topology")
    fixed_dt = _require_num(topo, "fixedDeltaSeconds", ctx="topology")
    cod_stride = _require_int(topo, "codStrideTicks", ctx="topology")
    min_post_tail = _require_num(topo, "minPostEventTailSeconds", ctx="topology")
    min_rec_tail = _require_num(topo, "minRecoveryTailSeconds", ctx="topology")
    cand_baseline = _require_str(topo, "candidateBaselineRef", ctx="topology")
    cand_pin = _require_str(topo, "candidateCommitPin", ctx="topology")

    # 1. Projected Ruleset Spec (single source of truth for highway_corridor.openodd.json)
    rs = _require_part(topo, "projectedRulesetSpec", ctx="topology")
    allowed_roadways = _as_list(rs.get("allowedRoadwayClasses"), field="allowedRoadwayClasses")
    allowed_markings = _as_list(rs.get("allowedLaneMarkingStates"), field="allowedLaneMarkingStates")
    allowed_zones = _as_list(rs.get("allowedZoneStatuses"), field="allowedZoneStatuses")
    boundary_zone = _require_str(rs, "boundaryWarningZoneStatus", ctx="projectedRulesetSpec")
    allowed_precips = _as_list(rs.get("allowedPrecipitations"), field="allowedPrecipitations")
    allowed_illums = _as_list(rs.get("allowedIlluminations"), field="allowedIlluminations")
    req_health = _require_str(rs, "requiredPerceptionHealth", ctx="projectedRulesetSpec")
    startup_state = _require_str(rs, "startupComplianceState", ctx="projectedRulesetSpec")

    def _validate_enum_members(vals: list[Any], enum_name: str, field: str) -> list[str]:
        valid = set(enums[enum_name])
        if not vals:
            raise ProjectionError(f"Empty enum list projectedRulesetSpec.{field}")
        out_vals: list[str] = []
        for v in vals:
            if not isinstance(v, str) or v not in valid or v == "unknown":
                raise ProjectionError(f"Invalid {enum_name} literal {v!r} in projectedRulesetSpec.{field}")
            out_vals.append(v)
        return out_vals

    allowed_roadways_s = _validate_enum_members(allowed_roadways, "RoadwayClass", "allowedRoadwayClasses")
    allowed_markings_s = _validate_enum_members(allowed_markings, "LaneMarkingState", "allowedLaneMarkingStates")
    allowed_zones_s = _validate_enum_members(allowed_zones, "OperationalZoneStatus", "allowedZoneStatuses")
    if boundary_zone not in allowed_zones_s:
        raise ProjectionError(
            f"boundaryWarningZoneStatus {boundary_zone!r} must be inside allowedZoneStatuses {allowed_zones_s!r}"
        )
    allowed_precips_s = _validate_enum_members(allowed_precips, "PrecipitationClass", "allowedPrecipitations")
    allowed_illums_s = _validate_enum_members(allowed_illums, "IlluminationClass", "allowedIlluminations")
    if req_health not in enums["PerceptionInputHealth"]:
        raise ProjectionError(f"Invalid PerceptionInputHealth {req_health!r}")
    if startup_state not in enums["ODDComplianceState"]:
        raise ProjectionError(f"Invalid ODDComplianceState {startup_state!r}")

    min_vis_m = _require_num(rs, "minVisibilityRangeMeters", ctx="projectedRulesetSpec")
    max_speed_kmh = _require_num(rs, "maxEgoSpeedKmh", ctx="projectedRulesetSpec")
    freshness_ms = _require_int(rs, "freshnessCeilingMs", ctx="projectedRulesetSpec")
    rec_min_ms = _require_int(rs, "recoveryWindowMinimumMs", ctx="projectedRulesetSpec")
    rec_max_ms = _require_int(rs, "recoveryWindowMaximumMs", ctx="projectedRulesetSpec")
    cod_cadence_ms = _require_int(rs, "codCadenceMs", ctx="projectedRulesetSpec")
    eval_dl_ms = _require_int(rs, "evaluationDeadlineMs", ctx="projectedRulesetSpec")
    act_dl_ms = _require_int(rs, "activationGateDeadlineMs", ctx="projectedRulesetSpec")
    dep_dl_ms = _require_int(rs, "departureDisengageDeadlineMs", ctx="projectedRulesetSpec")
    inv_dl_ms = _require_int(rs, "invalidSampleDisengageDeadlineMs", ctx="projectedRulesetSpec")
    sil_dl_ms = _require_int(rs, "silenceDisengageDeadlineMs", ctx="projectedRulesetSpec")
    pub_dl_ms = _require_int(rs, "statusPublishDeadlineMs", ctx="projectedRulesetSpec")

    if fixed_dt <= 0 or cod_stride <= 0 or min_post_tail <= 0 or min_rec_tail <= 0:
        raise ProjectionError("Simulation step, COD stride, and tail durations must be positive")
    if min_vis_m <= 0 or max_speed_kmh <= 0 or freshness_ms <= 0:
        raise ProjectionError("Visibility, speed ceiling, and freshness ceiling must be positive")
    if any(
        d <= 0
        for d in (eval_dl_ms, act_dl_ms, dep_dl_ms, inv_dl_ms, sil_dl_ms, pub_dl_ms)
    ):
        raise ProjectionError("All simulation-time deadlines in projectedRulesetSpec must be positive")
    if sil_dl_ms <= freshness_ms:
        raise ProjectionError(
            f"silenceDisengageDeadlineMs ({sil_dl_ms}) must strictly exceed freshnessCeilingMs ({freshness_ms})"
        )
    if not (0 < rec_min_ms < rec_max_ms):
        raise ProjectionError(f"Invalid recovery window [{rec_min_ms}, {rec_max_ms}] ms")
    if startup_state != "unknownFailClosed":
        raise ProjectionError(f"startupComplianceState must be 'unknownFailClosed', got {startup_state!r}")
    expected_cadence = int(round(fixed_dt * 1000.0 * cod_stride))
    if cod_cadence_ms != expected_cadence:
        raise ProjectionError(f"codCadenceMs {cod_cadence_ms} != fixedDeltaSeconds*1000*codStrideTicks {expected_cadence}")

    ruleset_spec = {
        "openOddVersion": _require_str(rs, "openOddVersion", ctx="projectedRulesetSpec"),
        "oddSpecificationMode": _require_str(rs, "oddSpecificationMode", ctx="projectedRulesetSpec"),
        "artifactFilename": _require_str(rs, "artifactFilename", ctx="projectedRulesetSpec"),
        "moduleName": _require_str(rs, "moduleName", ctx="projectedRulesetSpec"),
        "taxonomyName": _require_str(rs, "taxonomyName", ctx="projectedRulesetSpec"),
        "runIdentityFilename": _require_str(rs, "runIdentityFilename", ctx="projectedRulesetSpec"),
        "allowedRoadwayClasses": allowed_roadways_s,
        "allowedLaneMarkingStates": allowed_markings_s,
        "allowedZoneStatuses": allowed_zones_s,
        "boundaryWarningZoneStatus": boundary_zone,
        "allowedPrecipitations": allowed_precips_s,
        "allowedIlluminations": allowed_illums_s,
        "requiredPerceptionHealth": req_health,
        "startupComplianceState": startup_state,
        "minVisibilityRangeMeters": min_vis_m,
        "maxEgoSpeedKmh": max_speed_kmh,
        "freshnessCeilingMs": freshness_ms,
        "recoveryWindowMinimumMs": rec_min_ms,
        "recoveryWindowMaximumMs": rec_max_ms,
        "codCadenceMs": cod_cadence_ms,
        "evaluationDeadlineMs": eval_dl_ms,
        "activationGateDeadlineMs": act_dl_ms,
        "departureDisengageDeadlineMs": dep_dl_ms,
        "invalidSampleDisengageDeadlineMs": inv_dl_ms,
        "silenceDisengageDeadlineMs": sil_dl_ms,
        "statusPublishDeadlineMs": pub_dl_ms,
    }
    if ruleset_spec["artifactFilename"] != "highway_corridor.openodd.json":
        raise ProjectionError(
            f"Unexpected projected artifactFilename {ruleset_spec['artifactFilename']!r} "
            "(expected 'highway_corridor.openodd.json')"
        )

    # 2. Harness binding & forbidden write targets
    hb = _require_part(topo, "benchHarnessBinding", ctx="topology")
    forbidden_svcs = [int(x) for x in _as_list(hb.get("forbiddenMonitorWriteServiceIds"), field="forbiddenMonitorWriteServiceIds")]
    forbidden_someip = [str(x) for x in _as_list(hb.get("forbiddenMonitorWriteSomeIpHex"), field="forbiddenMonitorWriteSomeIpHex")]
    harness_binding = {
        "candidateGateConsumerAppId": _require_int(hb, "candidateGateConsumerAppId", ctx="benchHarnessBinding"),
        "reusedCandidateAppId": _require_int(hb, "reusedCandidateAppId", ctx="benchHarnessBinding"),
        "worldPublisherAppId": _require_int(hb, "worldPublisherAppId", ctx="benchHarnessBinding"),
        "busObserverAppId": _require_int(hb, "busObserverAppId", ctx="benchHarnessBinding"),
        "forbiddenMonitorWriteServiceIds": forbidden_svcs,
        "forbiddenMonitorWriteSomeIpHex": forbidden_someip,
    }

    # 3. Four System 1 S-CORE process deployments
    processes: list[dict[str, Any]] = []
    seen_app_ids: set[int] = set()
    launch_by_part: dict[str, int] = {}
    for pname in PROCESS_DEPLOYMENTS:
        pb = _require_part(topo, pname, ctx="topology")
        realized = _require_str(pb, "realizedElement", ctx=pname)
        if not realized.startswith("oddMonitoringPhysicalSystem."):
            raise ProjectionError(f"{pname}.realizedElement must reference oddMonitoringPhysicalSystem, got {realized!r}")
        app_id = _require_int(pb, "applicationId", ctx=pname)
        if app_id in seen_app_ids:
            raise ProjectionError(f"Duplicate applicationId {app_id} on {pname}")
        seen_app_ids.add(app_id)
        order = _require_int(pb, "launchOrder", ctx=pname)
        launch_by_part[pname] = order
        pub_ids = [int(x) for x in _as_list(pb.get("publishedServiceIds"), field=f"{pname}.publishedServiceIds")]
        sub_ids = [int(x) for x in _as_list(pb.get("subscribedServiceIds"), field=f"{pname}.subscribedServiceIds")]
        overlap = set(pub_ids) & set(forbidden_svcs)
        if overlap:
            raise ProjectionError(f"{pname} publishes forbidden service ID(s): {sorted(overlap)}")
        processes.append(
            {
                "deploymentPart": pname,
                "realizedElement": realized,
                "processName": _require_str(pb, "processName", ctx=pname),
                "configRole": _require_str(pb, "configRole", ctx=pname),
                "mwComConfigFilename": _require_str(pb, "mwComConfigFilename", ctx=pname),
                "applicationId": app_id,
                "launchOrder": order,
                "publishedServiceIds": pub_ids,
                "subscribedServiceIds": sub_ids,
                "republishRateHz": _require_int(pb, "republishRateHz", ctx=pname),
                "scoreCommunicationVersion": _require_str(pb, "scoreCommunicationVersion", ctx=pname),
                "scoreBaselibsVersion": _require_str(pb, "scoreBaselibsVersion", ctx=pname),
            }
        )
    if not (
        launch_by_part["rulesetIdentityServiceDeployment"]
        < launch_by_part["someipdDeployment"]
        < launch_by_part["gatewaydDeployment"]
        < launch_by_part["complianceMonitorAppDeployment"]
    ):
        raise ProjectionError(f"Invalid S-CORE launchOrder: {launch_by_part}")

    for k in ("candidateGateConsumerAppId", "reusedCandidateAppId", "worldPublisherAppId", "busObserverAppId"):
        aid = harness_binding[k]
        if aid in seen_app_ids:
            raise ProjectionError(f"Duplicate applicationId {aid} in benchHarnessBinding.{k}")
        seen_app_ids.add(aid)

    # 4. Six mw::com event bindings (7420..7425)
    events: list[dict[str, Any]] = []
    seen_svc_ids: set[int] = set()
    for ename in EVENT_BINDINGS:
        eb = _require_part(topo, ename, ctx="topology")
        svc_id = _require_int(eb, "serviceId", ctx=ename)
        if svc_id in seen_svc_ids or svc_id in forbidden_svcs:
            raise ProjectionError(f"Duplicate or forbidden mw::com serviceId {svc_id} on {ename}")
        seen_svc_ids.add(svc_id)
        slots = _require_int(eb, "numberOfSampleSlots", ctx=ename)
        max_sub = _require_int(eb, "maxSubscribers", ctx=ename)
        payload_bytes = _require_int(eb, "samplePayloadBytes", ctx=ename)
        if max_sub <= 0 or payload_bytes <= 0:
            raise ProjectionError(f"{ename} maxSubscribers ({max_sub}) and samplePayloadBytes ({payload_bytes}) must be positive")
        min_slots = 21 if svc_id == 7424 else (max_sub * 8 + 1)
        if slots < min_slots:
            raise ProjectionError(f"{ename} LoLa slots {slots} < required {min_slots}")
        events.append(
            {
                "bindingPart": ename,
                "mappingId": _require_str(eb, "mappingId", ctx=ename),
                "payloadRole": _require_str(eb, "payloadRole", ctx=ename),
                "serviceTypeName": _require_str(eb, "serviceTypeName", ctx=ename),
                "versionMajor": _require_int(eb, "versionMajor", ctx=ename),
                "versionMinor": _require_int(eb, "versionMinor", ctx=ename),
                "transportBinding": _require_str(eb, "transportBinding", ctx=ename),
                "serviceId": svc_id,
                "eventName": _require_str(eb, "eventName", ctx=ename),
                "eventId": _require_int(eb, "eventId", ctx=ename),
                "instanceSpecifier": _require_str(eb, "instanceSpecifier", ctx=ename),
                "instanceId": _require_int(eb, "instanceId", ctx=ename),
                "libraryAsilLiteral": _require_str(eb, "libraryAsilLiteral", ctx=ename),
                "numberOfSampleSlots": slots,
                "maxSubscribers": max_sub,
                "samplePayloadBytes": payload_bytes,
                "vssTypedField": _require_str(eb, "vssTypedField", ctx=ename),
            }
        )
    expected_event_ids = {7420, 7421, 7422, 7423, 7424, 7425}
    if seen_svc_ids != expected_event_ids:
        raise ProjectionError(f"Expected mw::com event service IDs {sorted(expected_event_ids)}, got {sorted(seen_svc_ids)}")
    for proc in processes:
        part = proc["deploymentPart"]
        allowed_for_proc = seen_svc_ids | ({6400} if part in ("someipdDeployment", "gatewaydDeployment") else set())
        unknown_pub = sorted(set(proc["publishedServiceIds"]) - allowed_for_proc)
        unknown_sub = sorted(set(proc["subscribedServiceIds"]) - allowed_for_proc)
        if unknown_pub or unknown_sub:
            raise ProjectionError(
                f"Process {part} references unknown mw::com service IDs "
                f"(published={unknown_pub}, subscribed={unknown_sub})"
            )

    # 5. SOME/IP 0x4df4 and AAOS SDV guest notification binding
    gb = _require_part(topo, "someIpAndGuestNotificationBinding", ctx="topology")
    realized_core = _require_str(gb, "realizedSDVCoreGuest", ctx="guest")
    realized_ivi = _require_str(gb, "realizedIVIPresentation", ctx="guest")
    if not realized_core.startswith("oddMonitoringPhysicalSystem.") or not realized_ivi.startswith("oddMonitoringPhysicalSystem."):
        raise ProjectionError(
            f"Guest ReferenceSubsetting paths must reference oddMonitoringPhysicalSystem: {realized_core!r}, {realized_ivi!r}"
        )
    someip_hex = _require_str(gb, "someIpServiceIdHex", ctx="guest")
    someip_dec = _require_int(gb, "someIpServiceIdDecimal", ctx="guest")
    if int(someip_hex, 16) != someip_dec:
        raise ProjectionError(f"SOME/IP service hex {someip_hex} != decimal {someip_dec}")
    ev_hex = _require_str(gb, "someIpEventIdHex", ctx="guest")
    ev_dec = _require_int(gb, "someIpEventIdDecimal", ctx="guest")
    if int(ev_hex, 16) != ev_dec:
        raise ProjectionError(f"SOME/IP event hex {ev_hex} != decimal {ev_dec}")
    tcp_port = _require_int(gb, "someIpTcpPort", ctx="guest")
    someip_payload_bytes = _require_int(gb, "someIpPayloadBytes", ctx="guest")
    if tcp_port <= 0 or someip_payload_bytes <= 0:
        raise ProjectionError(f"Invalid SOME/IP TCP port ({tcp_port}) or payload size ({someip_payload_bytes})")
    forbidden_someip_ints = {int(x, 16) for x in forbidden_someip}
    if someip_dec in forbidden_someip_ints:
        raise ProjectionError(f"SOME/IP service {someip_hex} collides with forbidden services {forbidden_someip}")
    kept_disjoint = [str(x) for x in _as_list(gb.get("keptDisjointSomeIpServices"), field="keptDisjointSomeIpServices")]
    for entry in kept_disjoint:
        if ":" not in entry:
            raise ProjectionError(f"Malformed keptDisjointSomeIpServices entry {entry!r}")
        k_hex, k_port_s = entry.split(":", 1)
        if int(k_hex, 16) == someip_dec or int(k_port_s) == tcp_port:
            raise ProjectionError(
                f"SOME/IP service {someip_hex}:{tcp_port} collides with kept disjoint service {entry!r}"
            )
    guest_binding = {
        "realizedSDVCoreGuest": realized_core,
        "realizedIVIPresentation": realized_ivi,
        "someIpServiceIdHex": someip_hex,
        "someIpServiceIdDecimal": someip_dec,
        "someIpInstanceIdHex": _require_str(gb, "someIpInstanceIdHex", ctx="guest"),
        "someIpEventIdHex": ev_hex,
        "someIpEventIdDecimal": ev_dec,
        "someIpEventGroupIdHex": _require_str(gb, "someIpEventGroupIdHex", ctx="guest"),
        "someIpTransport": _require_str(gb, "someIpTransport", ctx="guest"),
        "someIpTcpPort": tcp_port,
        "someIpPayloadBytes": someip_payload_bytes,
        "someIpByteOrder": _require_str(gb, "someIpByteOrder", ctx="guest"),
        "someIpUnicastAddress": _require_str(gb, "someIpUnicastAddress", ctx="guest"),
        "someIpNetmask": _require_str(gb, "someIpNetmask", ctx="guest"),
        "someIpNetworkName": _require_str(gb, "someIpNetworkName", ctx="guest"),
        "gatewayServiceTypeName": _require_str(gb, "gatewayServiceTypeName", ctx="guest"),
        "dataTunnelTopic": _require_str(gb, "dataTunnelTopic", ctx="guest"),
        "dataTunnelServiceUnit": _require_str(gb, "dataTunnelServiceUnit", ctx="guest"),
        "sdvCoreCatalogDir": _require_str(gb, "sdvCoreCatalogDir", ctx="guest"),
        "iviPackageName": _require_str(gb, "iviPackageName", ctx="guest"),
        "iviBundleName": _require_str(gb, "iviBundleName", ctx="guest"),
        "collisionWarningServiceIdHex": _require_str(gb, "collisionWarningServiceIdHex", ctx="guest"),
        "collisionWarningServiceUnit": _require_str(gb, "collisionWarningServiceUnit", ctx="guest"),
        "keptDisjointSomeIpServices": kept_disjoint,
    }

    # 6. Town06_Opt corridor geometry & five weather presets
    geom_raw = _require_part(topo, "corridorGeometryProfile", ctx="topology")
    corridor_geometry = {
        "corridorRoadId": _require_int(geom_raw, "corridorRoadId", ctx="corridorGeometryProfile"),
        "corridorLaneId": _require_int(geom_raw, "corridorLaneId", ctx="corridorGeometryProfile"),
        "corridorLengthMeters": _require_num(geom_raw, "corridorLengthMeters", ctx="corridorGeometryProfile"),
        "nominalSpawnSMeters": _require_num(geom_raw, "nominalSpawnSMeters", ctx="corridorGeometryProfile"),
        "approachingZoneStartSMeters": _require_num(geom_raw, "approachingZoneStartSMeters", ctx="corridorGeometryProfile"),
        "zoneExitSpawnSMeters": _require_num(geom_raw, "zoneExitSpawnSMeters", ctx="corridorGeometryProfile"),
        "exitRoadId": _require_int(geom_raw, "exitRoadId", ctx="corridorGeometryProfile"),
        "missingMarkingRoadId": _require_int(geom_raw, "missingMarkingRoadId", ctx="corridorGeometryProfile"),
        "missingMarkingLaneId": _require_int(geom_raw, "missingMarkingLaneId", ctx="corridorGeometryProfile"),
        "missingMarkingSMeters": _require_num(geom_raw, "missingMarkingSMeters", ctx="corridorGeometryProfile"),
        "clearMarkingSMeters": _require_num(geom_raw, "clearMarkingSMeters", ctx="corridorGeometryProfile"),
        "nominalCruiseSpeedKmh": _require_num(geom_raw, "nominalCruiseSpeedKmh", ctx="corridorGeometryProfile"),
        "overspeedTargetKmh": _require_num(geom_raw, "overspeedTargetKmh", ctx="corridorGeometryProfile"),
        "zoneExitCruiseSpeedKmh": _require_num(geom_raw, "zoneExitCruiseSpeedKmh", ctx="corridorGeometryProfile"),
        "maxAbsLaneOffsetMeters": _require_num(geom_raw, "maxAbsLaneOffsetMeters", ctx="corridorGeometryProfile"),
    }

    weather_presets: list[dict[str, Any]] = []
    for wp_part in WEATHER_PRESETS:
        wp = _require_part(topo, wp_part, ctx="topology")
        mp = _require_str(wp, "mappedPrecipitation", ctx=wp_part)
        mv = _require_num(wp, "mappedVisibilityMeters", ctx=wp_part)
        mi = _require_str(wp, "mappedIllumination", ctx=wp_part)
        exp_in_odd = _require_bool(wp, "expectedInOdd", ctx=wp_part)
        calc_in_odd = (mp in allowed_precips_s) and (mv >= min_vis_m) and (mi in allowed_illums_s)
        if calc_in_odd != exp_in_odd:
            raise ProjectionError(
                f"Weather preset {wp_part} expectedInOdd={exp_in_odd} disagrees with projectedRulesetSpec ({calc_in_odd})"
            )
        weather_presets.append(
            {
                "partName": wp_part,
                "presetName": _require_str(wp, "presetName", ctx=wp_part),
                "cloudiness": _require_num(wp, "cloudiness", ctx=wp_part),
                "precipitationPercent": _require_num(wp, "precipitationPercent", ctx=wp_part),
                "fogDensity": _require_num(wp, "fogDensity", ctx=wp_part),
                "fogDistanceMeters": _require_num(wp, "fogDistanceMeters", ctx=wp_part),
                "fogFalloff": _require_num(wp, "fogFalloff", ctx=wp_part),
                "sunAltitudeDegrees": _require_num(wp, "sunAltitudeDegrees", ctx=wp_part),
                "mappedPrecipitation": mp,
                "mappedVisibilityMeters": mv,
                "mappedIllumination": mi,
                "expectedInOdd": exp_in_odd,
            }
        )

    # 7. Campaign schedule (21 runs across SC-ODD-001..SC-ODD-006)
    sc = _require_part(topo, "campaignSchedule", ctx="topology")
    run_keys = [str(x) for x in _as_list(sc.get("judgedRunKeys"), field="judgedRunKeys")]
    total_runs = _require_int(sc, "totalJudgedRuns", ctx="campaignSchedule")
    by_sc = {
        "nominalHighwayRuns": _require_int(sc, "nominalHighwayRuns", ctx="campaignSchedule"),
        "preActivationInhibitionRuns": _require_int(sc, "preActivationInhibitionRuns", ctx="campaignSchedule"),
        "weatherOrIlluminationExitRuns": _require_int(sc, "weatherOrIlluminationExitRuns", ctx="campaignSchedule"),
        "speedOrZoneBoundaryExitRuns": _require_int(sc, "speedOrZoneBoundaryExitRuns", ctx="campaignSchedule"),
        "unavailableOrStaleObservationRuns": _require_int(sc, "unavailableOrStaleObservationRuns", ctx="campaignSchedule"),
        "eligibilityRecoveryRuns": _require_int(sc, "eligibilityRecoveryRuns", ctx="campaignSchedule"),
    }
    if sum(by_sc.values()) != total_runs or len(run_keys) != total_runs or len(set(run_keys)) != total_runs:
        raise ProjectionError(
            f"Campaign schedule count mismatch: total={total_runs}, sum={sum(by_sc.values())}, keys={len(run_keys)}"
        )
    campaign_schedule = {
        "totalJudgedRuns": total_runs,
        **by_sc,
        "judgedRunKeys": run_keys,
        "orchestrationMode": _require_str(sc, "orchestrationMode", ctx="campaignSchedule"),
    }

    # 8. Eleven REQ-ODD-013 configuration roles
    config_roles: list[dict[str, str]] = []
    for role_part in CONFIG_ROLES:
        rb = _require_part(topo, role_part, ctx="topology")
        config_roles.append(
            {
                "partName": role_part,
                "roleName": _require_str(rb, "roleName", ctx=role_part),
                "repoPath": _require_str(rb, "repoPath", ctx=role_part),
            }
        )

    verification_cases = graph.read_verification_cases()

    return {
        "incrementId": increment_id,
        "configurationId": config_id,
        "receiptSha256": receipt_sha256,
        "modelGitCommit": source.git_commit,
        "sourceKind": source.source_kind,
        "benchId": bench_id,
        "simulatorMap": sim_map,
        "simulatorVersionPin": sim_pin,
        "vehicleBlueprint": vehicle_bp,
        "fixedDeltaSeconds": fixed_dt,
        "codStrideTicks": cod_stride,
        "minPostEventTailSeconds": min_post_tail,
        "minRecoveryTailSeconds": min_rec_tail,
        "candidateBaselineRef": cand_baseline,
        "candidateCommitPin": cand_pin,
        "enums": enums,
        "projectedRulesetSpec": ruleset_spec,
        "processes": processes,
        "events": events,
        "guestNotification": guest_binding,
        "harnessBinding": harness_binding,
        "corridorGeometry": corridor_geometry,
        "weatherPresets": weather_presets,
        "campaignSchedule": campaign_schedule,
        "configurationRoles": config_roles,
        "verificationCases": verification_cases,
    }


def build_openodd_document(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Build the single canonical ASAM OpenODD 1.0.0 JSON document from the extracted SysML graph."""
    rs = snapshot["projectedRulesetSpec"]
    enums = snapshot["enums"]
    return {
        "schema": EXPECTED_OPENODD_SCHEMA,
        "openodd_version": rs["openOddVersion"],
        "odd_type": rs["oddSpecificationMode"],
        "meta_data": {
            "artifact_filename": rs["artifactFilename"],
            "run_identity_filename": rs["runIdentityFilename"],
            "increment": snapshot["incrementId"],
            "configuration_identity": snapshot["configurationId"],
            "receipt_sha256": snapshot["receiptSha256"],
            "model_git_commit": snapshot["modelGitCommit"],
            "projection_authority": "ADR 0011",
            "sysml_source_element": "DE4SDV_ODDMonitoringVerificationEvidence::oddMonitoringBenchRuntimeTopology::projectedRulesetSpec",
            "non_claim": (
                "Projected deterministically from SysML v2 for closed-loop Town06_Opt simulation on "
                "ODD-CONFIG-001 only. Makes no ASAM OpenODD tool conformance, hardware sensor, "
                "on-road, safety, SOTIF, compliance, or product-line admission claim."
            ),
        },
        "taxonomy": {
            "name": rs["taxonomyName"],
            "version": rs["openOddVersion"],
            "concepts": {
                "scenery": {
                    "roadway_class": {
                        "type": "enumeration",
                        "sysml_type": "DE4SDV_OperationalDomain::RoadwayClass",
                        "values": enums["RoadwayClass"],
                        "observability_channel": "external_world_observation",
                    },
                    "lane_marking_state": {
                        "type": "enumeration",
                        "sysml_type": "DE4SDV_OperationalDomain::LaneMarkingState",
                        "values": enums["LaneMarkingState"],
                        "observability_channel": "onboard_observation",
                    },
                    "operational_zone_status": {
                        "type": "enumeration",
                        "sysml_type": "DE4SDV_OperationalDomain::OperationalZoneStatus",
                        "values": enums["OperationalZoneStatus"],
                        "observability_channel": "external_world_observation",
                    },
                },
                "environmental_conditions": {
                    "precipitation": {
                        "type": "enumeration",
                        "sysml_type": "DE4SDV_OperationalDomain::PrecipitationClass",
                        "values": enums["PrecipitationClass"],
                        "observability_channel": "external_world_observation",
                    },
                    "visibility_range_m": {
                        "type": "numeric",
                        "unit": "m",
                        "observability_channel": "external_world_observation",
                    },
                    "illumination": {
                        "type": "enumeration",
                        "sysml_type": "DE4SDV_OperationalDomain::IlluminationClass",
                        "values": enums["IlluminationClass"],
                        "observability_channel": "external_world_observation",
                    },
                },
                "dynamic_elements": {
                    "ego_speed_kmh": {
                        "type": "numeric",
                        "unit": "km/h",
                        "vss_signal": "Vehicle.Speed",
                        "observability_channel": "onboard_observation",
                    },
                },
                "internal_preconditions": {
                    "perception_health": {
                        "type": "enumeration",
                        "sysml_type": "DE4SDV_OperationalDomain::PerceptionInputHealth",
                        "values": enums["PerceptionInputHealth"],
                        "observability_channel": "onboard_observation",
                    },
                },
            },
        },
        "modules": {
            rs["moduleName"]: {
                "type": "ODD",
                "INCLUDE_AND": {
                    "scenery.roadway_class": rs["allowedRoadwayClasses"],
                    "scenery.lane_marking_state": rs["allowedLaneMarkingStates"],
                    "scenery.operational_zone_status": rs["allowedZoneStatuses"],
                    "environmental_conditions.precipitation": rs["allowedPrecipitations"],
                    "environmental_conditions.visibility_range_m": {
                        "op": ">=",
                        "value": rs["minVisibilityRangeMeters"],
                        "unit": "m",
                    },
                    "environmental_conditions.illumination": rs["allowedIlluminations"],
                    "dynamic_elements.ego_speed_kmh": {
                        "op": "<=",
                        "value": rs["maxEgoSpeedKmh"],
                        "unit": "km/h",
                    },
                    "internal_preconditions.perception_health": [rs["requiredPerceptionHealth"]],
                },
                "boundary_warning_condition": {
                    "scenery.operational_zone_status": rs["boundaryWarningZoneStatus"],
                },
            }
        },
        "runtime_supervision": {
            "startup_compliance_state": rs["startupComplianceState"],
            "freshness_ceiling_ms": rs["freshnessCeilingMs"],
            "recovery_window_min_ms": rs["recoveryWindowMinimumMs"],
            "recovery_window_max_ms": rs["recoveryWindowMaximumMs"],
            "cod_cadence_ms": rs["codCadenceMs"],
            "deadlines_ms": {
                "evaluation_max_ms": rs["evaluationDeadlineMs"],
                "activation_gate_max_ms": rs["activationGateDeadlineMs"],
                "departure_disengage_max_ms": rs["departureDisengageDeadlineMs"],
                "invalid_sample_disengage_max_ms": rs["invalidSampleDisengageDeadlineMs"],
                "silence_disengage_max_ms": rs["silenceDisengageDeadlineMs"],
                "status_publish_max_ms": rs["statusPublishDeadlineMs"],
            },
        },
    }


def canonical_json_bytes(doc: dict[str, Any]) -> bytes:
    return (json.dumps(doc, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _mw_com_service_type_entry(ev: dict[str, Any]) -> dict[str, Any]:
    return {
        "serviceTypeName": ev["serviceTypeName"],
        "version": {"major": ev["versionMajor"], "minor": ev["versionMinor"]},
        "bindings": [
            {
                "binding": ev["transportBinding"],
                "serviceId": ev["serviceId"],
                "events": [{"eventName": ev["eventName"], "eventId": ev["eventId"]}],
            }
        ],
    }


def _mw_com_service_instance_entry(ev: dict[str, Any]) -> dict[str, Any]:
    return {
        "instanceSpecifier": ev["instanceSpecifier"],
        "serviceTypeName": ev["serviceTypeName"],
        "version": {"major": ev["versionMajor"], "minor": ev["versionMinor"]},
        "instances": [
            {
                "instanceId": ev["instanceId"],
                "asil-level": ev["libraryAsilLiteral"],
                "binding": ev["transportBinding"],
                "events": [
                    {
                        "eventName": ev["eventName"],
                        "numberOfSampleSlots": ev["numberOfSampleSlots"],
                        "maxSubscribers": ev["maxSubscribers"],
                    }
                ],
            }
        ],
    }


def _someipd_method_service_type() -> dict[str, Any]:
    return {
        "serviceTypeName": "/score/someip/SomeipdService",
        "version": {"major": 1, "minor": 0},
        "bindings": [
            {
                "binding": "SHM",
                "serviceId": 6400,
                "methods": [{"methodName": "AddServiceConfiguration", "methodId": 1}],
            }
        ],
    }


def _someipd_method_service_instance() -> dict[str, Any]:
    return {
        "instanceSpecifier": "someipd/daemon",
        "serviceTypeName": "/score/someip/SomeipdService",
        "version": {"major": 1, "minor": 0},
        "instances": [
            {
                "instanceId": 1,
                "asil-level": "QM",
                "binding": "SHM",
                "methods": [{"methodName": "AddServiceConfiguration", "queueSize": 1}],
            }
        ],
    }


def build_runtime_configs(snapshot: dict[str, Any], *, openodd_sha256: str) -> dict[str, dict[str, Any]]:
    """Build ephemeral Eclipse S-CORE, SOME/IP, Launch Manager, and bench topology configs."""
    ev_by_id = {ev["serviceId"]: ev for ev in snapshot["events"]}
    configs: dict[str, dict[str, Any]] = {}

    def _manifest(app_id: int, service_ids: list[int], *, include_someipd_method: bool = False) -> dict[str, Any]:
        unknown = [sid for sid in service_ids if sid not in ev_by_id and sid != 6400]
        if unknown:
            raise ProjectionError(f"Unknown mw::com service ID(s) in manifest for app {app_id}: {unknown}")
        stypes = [_mw_com_service_type_entry(ev_by_id[sid]) for sid in service_ids if sid in ev_by_id]
        sinsts = [_mw_com_service_instance_entry(ev_by_id[sid]) for sid in service_ids if sid in ev_by_id]
        if include_someipd_method or 6400 in service_ids:
            stypes.append(_someipd_method_service_type())
            sinsts.append(_someipd_method_service_instance())
        return {
            "serviceTypes": stypes,
            "serviceInstances": sinsts,
            "global": {"applicationID": app_id},
        }

    ev_by_part = {ev["bindingPart"]: ev for ev in snapshot["events"]}
    for proc in snapshot["processes"]:
        sids = sorted(set(proc["publishedServiceIds"]) | set(proc["subscribedServiceIds"]))
        configs[proc["mwComConfigFilename"]] = _manifest(
            proc["applicationId"],
            sids,
            include_someipd_method=(6400 in sids),
        )

    hb = snapshot["harnessBinding"]
    gate_sid = ev_by_part["engagementGateEventBinding"]["serviceId"]
    onboard_sid = ev_by_part["onboardObservationEventBinding"]["serviceId"]
    external_sid = ev_by_part["externalWorldObservationEventBinding"]["serviceId"]
    act_sid = ev_by_part["activationRequestEventBinding"]["serviceId"]
    all_event_sids = sorted(ev_by_id)
    configs["mw_com_config_odd_candidate_gate.json"] = _manifest(hb["candidateGateConsumerAppId"], [gate_sid])
    configs["mw_com_config_odd_world_publisher.json"] = _manifest(
        hb["worldPublisherAppId"], sorted([onboard_sid, external_sid, act_sid])
    )
    configs["mw_com_config_odd_bus_observer.json"] = _manifest(hb["busObserverAppId"], all_event_sids)

    gn = snapshot["guestNotification"]
    ev_status = ev_by_part["statusNotificationEventBinding"]
    configs["someip_gateway_config_odd.json"] = {
        "service_types": [
            {
                "service_type_name": gn["gatewayServiceTypeName"],
                "service_id": gn["someIpServiceIdDecimal"],
                "service_version_major": ev_status["versionMajor"],
                "service_version_minor": ev_status["versionMinor"],
                "events": [
                    {
                        "event_name": ev_status["eventName"],
                        "event_id": gn["someIpEventIdDecimal"],
                        "serialization_config_type": "NullSerializerConfig",
                        "serialization_config": {"max_message_size": ev_status["samplePayloadBytes"]},
                        "eventgroup_ids": [int(gn["someIpEventGroupIdHex"], 16)],
                    }
                ],
                "local_service_instances": [
                    {
                        "instance_specifier": ev_status["instanceSpecifier"],
                        "instance_id": ev_status["instanceId"],
                    }
                ],
            }
        ]
    }

    configs["vsomeip_someipd_odd.json"] = {
        "unicast": gn["someIpUnicastAddress"],
        "netmask": gn["someIpNetmask"],
        "network": gn["someIpNetworkName"],
        "logging": {"level": "info", "console": "true", "dlt": "false"},
        "applications": [{"name": "someipd", "id": "0x0100"}],
        "services": [
            {
                "service": gn["someIpServiceIdHex"],
                "instance": gn["someIpInstanceIdHex"],
                "reliable": str(gn["someIpTcpPort"]),
                "events": [
                    {
                        "event": gn["someIpEventIdHex"],
                        "is_field": "false",
                        "is_reliable": "true",
                    }
                ],
                "eventgroups": [
                    {
                        "eventgroup": gn["someIpEventGroupIdHex"],
                        "events": [gn["someIpEventIdHex"]],
                    }
                ],
            }
        ],
        "endpoint-queue-limit-external": "65536",
        "routing": "someipd",
        "service-discovery": {
            "enable": "true",
            "multicast": "224.0.0.0",
            "port": "30490",
            "protocol": "udp",
            "initial_delay_min": "10",
            "initial_delay_max": "100",
            "repetitions_base_delay": "200",
            "repetitions_max": "3",
            "ttl": "3",
            "cyclic_offer_delay": "1000",
            "request_response_delay": "500",
        },
    }

    ordered_procs = sorted(snapshot["processes"], key=lambda p: p["launchOrder"])
    lm_apps: list[dict[str, Any]] = []
    prev_name: str | None = None
    for proc in ordered_procs:
        entry: dict[str, Any] = {
            "name": proc["processName"],
            "launch_order": proc["launchOrder"],
            "application_id": proc["applicationId"],
            "mw_com_config": proc["mwComConfigFilename"],
            "depends_on": [prev_name] if prev_name else [],
        }
        lm_apps.append(entry)
        prev_name = proc["processName"]
    configs["launch_manager_config_odd.json"] = {
        "schema": "de4sdv.odd_launch_manager.v1",
        "openodd_artifact_sha256": openodd_sha256,
        "applications": lm_apps,
    }

    configs["odd_bench_topology.json"] = {
        "schema": EXPECTED_TOPOLOGY_SCHEMA,
        "openodd_artifact_sha256": openodd_sha256,
        **snapshot,
    }
    return configs


def find_stray_committed_artifacts(repo_root: Path = ROOT) -> list[str]:
    """Fail-closed check: zero YAML/JSON files may be committed under implementation/odd-monitoring-bench/
    outside evidence/."""
    bench_root = repo_root / BENCH_DIR
    if not bench_root.exists():
        return []
    stray: list[str] = []
    for path in sorted(bench_root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(bench_root)
        if rel.parts and rel.parts[0] == "evidence":
            continue
        if path.suffix.lower() in (".json", ".yaml", ".yml"):
            stray.append(path.relative_to(repo_root).as_posix())
    return stray


def export_all(
    source: ModelSource,
    *,
    out_dir: Path,
    emit_runtime_configs: bool = False,
) -> dict[str, Any]:
    snapshot = extract_odd_projection(source)
    openodd_doc = build_openodd_document(snapshot)
    openodd_bytes = canonical_json_bytes(openodd_doc)
    openodd_sha256 = hashlib.sha256(openodd_bytes).hexdigest()

    out_dir.mkdir(parents=True, exist_ok=True)
    openodd_path = out_dir / snapshot["projectedRulesetSpec"]["artifactFilename"]
    openodd_path.write_bytes(openodd_bytes)

    emitted_runtime: dict[str, str] = {}
    if emit_runtime_configs:
        rt_dir = out_dir / "runtime"
        rt_dir.mkdir(parents=True, exist_ok=True)
        for fname, doc in build_runtime_configs(snapshot, openodd_sha256=openodd_sha256).items():
            # vsomeip 3.6.1 reads service JSON keys sequentially; service/instance must precede events/eventgroups.
            if fname == "vsomeip_someipd_odd.json":
                raw = (json.dumps(doc, indent=2, sort_keys=False) + "\n").encode("utf-8")
            else:
                raw = canonical_json_bytes(doc)
            target = rt_dir / fname
            target.write_bytes(raw)
            emitted_runtime[fname] = hashlib.sha256(raw).hexdigest()

    return {
        "openodd_path": str(openodd_path),
        "openodd_sha256": openodd_sha256,
        "runtime_dir": str(out_dir / "runtime") if emit_runtime_configs else None,
        "runtime_files": emitted_runtime,
        "increment": snapshot["incrementId"],
        "configuration_identity": snapshot["configurationId"],
        "model_git_commit": snapshot["modelGitCommit"],
    }


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Deterministic ADR 0011 SysML-to-ASAM OpenODD 1.0.0 JSON exporter for INC-ODD-001."
    )
    src = p.add_argument_group("ADR 0011 SysML source (choose either --export-bundle or --api-url)")
    src.add_argument("--export-bundle", type=Path, help="Path to official de4sdv-sysml-api-baseline-export/v1 JSON.")
    src.add_argument("--api-url", help="Base URL of SysML v2 REST API server.")
    src.add_argument("--project-id", help="SysML v2 API project ID.")
    src.add_argument("--commit-id", help="SysML v2 API commit ID.")
    src.add_argument("--api-token", default=os.environ.get("SYSML_API_TOKEN"), help="Optional bearer token.")
    p.add_argument("--out-dir", type=Path, help="Output directory for generated highway_corridor.openodd.json.")
    p.add_argument(
        "--emit-runtime-configs",
        action="store_true",
        help="Also emit ephemeral Eclipse S-CORE, SOME/IP, Launch Manager, and topology JSONs under <out-dir>/runtime/.",
    )
    p.add_argument(
        "--verify-no-committed-artifacts",
        action="store_true",
        help="Fail if any stray .json/.yaml/.yml file exists under implementation/odd-monitoring-bench/ outside evidence/.",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    if args.verify_no_committed_artifacts:
        stray = find_stray_committed_artifacts(ROOT)
        if stray:
            print(f"ERROR: stray generated/static YAML or JSON artifact(s) under {BENCH_DIR}: {stray}", file=sys.stderr)
            return 1
        if not args.export_bundle and not args.api_url:
            print(f"OK: zero stray YAML/JSON artifacts under {BENCH_DIR} (outside evidence/).")
            return 0

    if bool(args.export_bundle) == bool(args.api_url):
        print("ERROR: provide exactly one of --export-bundle or --api-url.", file=sys.stderr)
        return 2
    if args.out_dir is None:
        print("ERROR: --out-dir is required when exporting.", file=sys.stderr)
        return 2

    if args.export_bundle:
        source = load_model_from_export_bundle(args.export_bundle)
    else:
        if not args.project_id or not args.commit_id:
            print("ERROR: --project-id and --commit-id are required with --api-url.", file=sys.stderr)
            return 2
        source = load_model_from_api(
            api_url=args.api_url,
            project_id=args.project_id,
            commit_id=args.commit_id,
            token=args.api_token,
        )

    result = export_all(source, out_dir=args.out_dir, emit_runtime_configs=args.emit_runtime_configs)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
