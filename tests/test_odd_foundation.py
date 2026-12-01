"""Structural and boundary tests for the System 3 ODD method foundation.

Pins the minimal ODD kernel definitions in DE4SDV_OperationalContext, the
reusable ISQ-typed Operational Domain value types in DE4SDV_OperationalDomain
(free of VSS coupling), the kernel-internal-declarations accounting, and the
glossary disambiguation between GfSE SAF Operational Domain and ISO 34503 OD.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

from sysml_shapes import braced_body, strip_comments

ROOT = Path(__file__).resolve().parents[1]
OP_CONTEXT = ROOT / "textual-notation-of-model/packages/methods/de4sdv/de4sdv_operational_context.sysml"
OP_DOMAIN = ROOT / "textual-notation-of-model/packages/architecture/operational_domain.sysml"
KERNEL_MANIFEST = ROOT / "de4sdv/semantic/contract-data/kernel-internal-declarations.yaml"
GLOSSARY = ROOT / "docs/terminology/glossary.md"
NAMING = ROOT / "docs/naming/naming-conventions.md"

ODD_KERNEL_DECLARATIONS = (
    "part def OperationalDesignDomain",
    "part def ODDAttributeConstraint",
    "part def CurrentOperationalDomain",
)

EXPECTED_ENUMS = {
    "RoadwayClass": ("motorway", "dividedHighway", "ruralRoad", "urbanStreet", "offRampOrJunction", "unknown"),
    "LaneMarkingState": ("clear", "degraded", "absent", "unknown"),
    "OperationalZoneStatus": ("insideAuthorizedZone", "approachingZoneBoundary", "outsideAuthorizedZone", "unknown"),
    "PrecipitationClass": ("none", "lightRain", "moderateRain", "heavyRain", "snowOrSleet", "unknown"),
    "IlluminationClass": ("daylight", "twilight", "night", "glareOrLowSun", "unknown"),
    "PerceptionInputHealth": ("valid", "degraded", "occluded", "stale", "unavailable"),
    "ODDComplianceState": ("inODD", "boundaryWarning", "outOfODD", "unknownFailClosed"),
}

EXPECTED_SAMPLE_ATTRIBUTES = {
    "roadwayClass": "RoadwayClass",
    "laneMarkingState": "LaneMarkingState",
    "zoneStatus": "OperationalZoneStatus",
    "precipitation": "PrecipitationClass",
    "visibilityRange": "ISQ::LengthValue",
    "illumination": "IlluminationClass",
    "egoSpeed": "ISQ::SpeedValue",
    "perceptionHealth": "PerceptionInputHealth",
    "sampleTime": "ISQ::DurationValue",
    "sampleValid": "Boolean",
}


def test_operational_context_kernel_defines_minimal_odd_entities_without_new_kernel_enums() -> None:
    code = strip_comments(OP_CONTEXT.read_text(encoding="utf-8"))
    for decl in ODD_KERNEL_DECLARATIONS:
        assert decl in code, decl
    for part_name in ("OperationalDesignDomain", "ODDAttributeConstraint", "CurrentOperationalDomain"):
        assert re.search(rf"\bpart\s+def\s+{part_name}\s*:>\s*OperationalEntity\b", code), part_name
    assert "enum def ODDComplianceState" not in code, "ODDComplianceState lives in DE4SDV_OperationalDomain"


def test_odd_kernel_declarations_are_accounted_in_manifest() -> None:
    manifest = yaml.safe_load(KERNEL_MANIFEST.read_text(encoding="utf-8"))
    entries = manifest["declarations"][
        "textual-notation-of-model/packages/methods/de4sdv/de4sdv_operational_context.sysml"
    ]
    for decl in ODD_KERNEL_DECLARATIONS:
        assert decl in entries and entries[decl].strip(), decl


def test_operational_domain_package_uses_isq_quantities_and_no_vss() -> None:
    raw = OP_DOMAIN.read_text(encoding="utf-8")
    code = strip_comments(raw)
    assert re.search(r"^package\s+DE4SDV_OperationalDomain\s*\{", code, re.MULTILINE)
    assert "COVESA_VSS" not in code
    assert "DE4SDV_VSS_Extensions" not in code
    for enum_name, expected_literals in EXPECTED_ENUMS.items():
        body = braced_body(code, f"enum def {enum_name}")
        literals = tuple(re.findall(r"\b(\w+)\s*;", body))
        assert literals == expected_literals, (enum_name, literals)
    sample_body = braced_body(code, "item def OperationalDomainSample")
    attrs = dict(re.findall(r"\battribute\s+(\w+)\s*:\s*([\w:]+)\s*;", sample_body))
    assert attrs == EXPECTED_SAMPLE_ATTRIBUTES


def test_glossary_and_naming_disambiguate_od_odd_cod_and_saf_operational_domain() -> None:
    glossary = " ".join(GLOSSARY.read_text(encoding="utf-8").split())
    for term in (
        "| Operational Domain (OD) |",
        "| Operational Design Domain (ODD) |",
        "| Current Operational Domain (COD) |",
        "| ODD specification |",
        "| ODD monitoring |",
    ):
        assert term in glossary, term
    assert "Distinct from the GfSE SAF Operational Domain" in glossary
    assert "distinct from out-of-distribution (OOD) input monitoring and out-of-model-scope (OMS)" in glossary
    naming = NAMING.read_text(encoding="utf-8")
    assert "| `ODD` | Operational Design Domain |" in naming
