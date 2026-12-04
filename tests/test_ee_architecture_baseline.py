"""Content and disposition pins for INC-EE-001 Phase 11 baseline closure (BL-EE-001-P11).

Verifies the owner's 2026-11-30 Phase 11 decisions:
- Decision 1C: accept the INC-EE-001 model, bench at 95d63671, and bounded functional
  verification evidence (ee-s2-20261129, 10/10 VC-EE-001..VC-EE-010 pass) as a retained
  candidate, while holding reference vehicle network admission until a later increment
  runs a productive E/E simulation (Ethernet timing, latency/jitter, traffic shaping /
  competing load, sensor feedback, closed-loop driving, and safety-path containment).
- Decision 2A: exact LifecycleDisposition on all 14 IncrementGap elements (7 invalidated,
  1 accepted, 6 deferred), mirrored in eeArchitectureBaselineDecision and the increment
  guide.
"""

from __future__ import annotations

import re
from pathlib import Path

from sysml_shapes import braced_body, strip_comments

ROOT = Path(__file__).resolve().parents[1]
EE_DIR = ROOT / "textual-notation-of-model/packages/features/ee"
FRAMING = EE_DIR / "ee_architecture_framing.sysml"
GUIDE = ROOT / "docs/guides/ee-architecture-increment.md"
BENCH_README = ROOT / "implementation/ee-architecture-bench/README.md"
IMPL_README = ROOT / "implementation/README.md"

BASELINE_DECL = "item eeArchitectureBaselineDecision : IncrementBaselineDecision"
SLICES = sorted(EE_DIR.glob("ee_architecture_*.sysml"))

EXPECTED_DISPOSITIONS: dict[str, str] = {
    # Framing gaps (8)
    "gapEESafetyPathArchitecture": "deferred",
    "gapEEZoneRouteInVehicles": "accepted",
    "gapEEActuationEnd": "invalidated",
    "gapEEBrakeHandoff": "deferred",
    "gapEEStackAndNetworkBoundary": "invalidated",
    "gapEENetworkInProductLine": "deferred",
    "gapEEBenchPlatform": "invalidated",
    "gapEERecordedCommandStream": "invalidated",
    # Physical E/E realization gaps (3)
    "gapEECentralComputerHandover": "deferred",
    "gapEEConfigurationNamedByRole": "invalidated",
    "gapEENodeSoftwareOpen": "invalidated",
    # Physical software realization gaps (2)
    "gapEESwRuntimeNotSelected": "deferred",
    "gapEESwImplementationOpen": "invalidated",
    # Verification evidence gap (1)
    "gapEEVerificationEnvironmentOpen": "deferred",
}

EXPECTED_CASES = [f"VC-EE-{i:03d}" for i in range(1, 11)]


def _flat(text: str) -> str:
    return " ".join(text.split())


def _doc(raw: str, declaration: str) -> str:
    body = braced_body(raw, declaration)
    match = re.search(r"\bdoc\s*/\*(.*?)\*/", body, re.S)
    assert match, f"{declaration} has no doc"
    return " ".join(re.sub(r"(?m)^\s*\*\s?", "", match.group(1)).split())


def _all_gap_bodies() -> dict[str, tuple[Path, str, str]]:
    """Map gap name -> (path, code_body, raw_body) across all 10 INC-EE-001 slices."""
    records: dict[str, tuple[Path, str, str]] = {}
    for path in SLICES:
        raw = path.read_text(encoding="utf-8")
        code = strip_comments(raw)
        for match in re.finditer(r"\bitem\s+(?:<'([^']*)'>\s*)?(\w+)\s*:\s*IncrementGap\s*\{", code):
            short, name = match.group(1), match.group(2)
            decl = f"item <'{short}'> {name} : IncrementGap" if short else f"item {name} : IncrementGap"
            assert name not in records, f"duplicate gap {name}"
            records[name] = (path, braced_body(code, decl), braced_body(raw, decl))
    return records


def test_increment_has_exactly_one_baseline_decision_beside_framing_decision() -> None:
    codes = {path.name: strip_comments(path.read_text(encoding="utf-8")) for path in SLICES}
    assert len(codes) == 10, f"expected 10 INC-EE-001 SysML packages, found {len(codes)}"
    declared = [
        (name, found)
        for name, code in codes.items()
        for found in re.findall(
            r"\bitem\s+(?:<'[^']*'>\s*)?(\w+)\s*:\s*(?:\w+::)?IncrementBaselineDecision\b",
            code,
        )
    ]
    assert declared == [(FRAMING.name, "eeArchitectureBaselineDecision")]

    framing_code = codes[FRAMING.name]
    body = braced_body(framing_code, BASELINE_DECL)
    assert re.findall(r"\battribute\s*:>>\s*disposition\s*=\s*LifecycleDisposition::(\w+)\s*;", body) == [
        "accepted"
    ]
    assert "private import DE4SDV_IncrementGovernance::*;" in framing_code
    assert not re.search(r"\bpart def \w*(?:Baseline|Lifecycle)Decision\b", framing_code)
    assert "disposition" not in braced_body(framing_code, "item eeArchitectureDecision : IncrementLifecycleDecision")

    exposed = re.findall(r"\bexpose\s+(\w+)\s*;", braced_body(framing_code, "view eeArchitectureFramingView"))
    assert exposed.index("eeArchitectureBaselineDecision") == exposed.index("eeArchitectureDecision") + 1


def test_baseline_decision_records_1c_candidate_retention_and_non_admission() -> None:
    raw = FRAMING.read_text(encoding="utf-8")
    assert BASELINE_DECL in strip_comments(raw)
    doc = _doc(raw, BASELINE_DECL)

    required_phrases = (
        "BL-EE-001-P11.",
        "The baseline of INC-EE-001 accepts the E/E vehicle-network increment as built:",
        "95d63671",
        "EE-S2-20261129",
        "EVID-EE-001 to EVID-EE-019",
        "VC-EE-001 to VC-EE-010",
        "passBoundedVerification",
        "owner decision of 2026-11-30",
        "retains the zonal vehicle-network topology with both routes as a candidate",
        "does not admit this topology as the reference vehicle network of the product line",
        "productive E/E simulation",
        "traffic shaping",
        "closed-loop driving",
        "vxedge vehicle up",
        "No hardware timing, safety, freedom-from-interference, on-road, compliance, type-approval, certification, homologation or product-line admission claim follows from this baseline.",
    )
    for phrase in required_phrases:
        assert phrase in doc, f"missing required baseline phrase: {phrase!r}"

    for forbidden in (
        "admits this zonal vehicle network",
        "adopted as the reference vehicle network",
        "reference vehicle network of the product line is admitted",
    ):
        assert forbidden not in doc, f"baseline overclaims admission: {forbidden!r}"


def test_all_14_increment_gaps_state_exact_2a_dispositions_and_baseline_notes() -> None:
    records = _all_gap_bodies()
    assert set(records) == set(EXPECTED_DISPOSITIONS), (
        f"missing={sorted(set(EXPECTED_DISPOSITIONS) - set(records))}, "
        f"extra={sorted(set(records) - set(EXPECTED_DISPOSITIONS))}"
    )

    stated: dict[str, list[str]] = {}
    for name, (path, code_body, raw_body) in records.items():
        disps = re.findall(r"\battribute\s*:>>\s*disposition\s*=\s*LifecycleDisposition::(\w+)\s*;", code_body)
        stated[name] = disps
        match = re.search(r"\bdoc\s*/\*(.*?)\*/", raw_body, re.S)
        assert match, f"{name} in {path.name} has no doc"
        doc_text = " ".join(re.sub(r"(?m)^\s*\*\s?", "", match.group(1)).split())
        assert doc_text.count("At the baseline decision:") == 1, f"{name}: missing baseline paragraph"
        assert doc_text.index("At the baseline decision:") > 100, f"{name}: original text must stay first"

    assert stated == {name: [disp] for name, disp in EXPECTED_DISPOSITIONS.items()}


def test_baseline_decision_lists_every_gap_under_its_exact_disposition() -> None:
    doc = _doc(FRAMING.read_text(encoding="utf-8"), BASELINE_DECL)
    sections = {
        "accepted": "Accepted as a known limit, open in this baseline:",
        "deferred": "Deferred to a later increment:",
        "invalidated": "Withdrawn at the baseline decision:",
    }
    positions: dict[str, int] = {}
    for disp, heading in sections.items():
        assert doc.count(heading) == 1, f"heading {heading!r} must appear once"
        positions[disp] = doc.index(heading)

    ordered = sorted(positions.items(), key=lambda item: item[1])
    slices: dict[str, str] = {}
    for idx, (disp, start) in enumerate(ordered):
        end = ordered[idx + 1][1] if idx + 1 < len(ordered) else doc.index("No hardware timing, safety")
        slices[disp] = doc[start:end]

    for gap_name, expected_disp in EXPECTED_DISPOSITIONS.items():
        found_in = [disp for disp, text in slices.items() if re.search(rf"\b{re.escape(gap_name)}\b", text)]
        assert found_in == [expected_disp], f"{gap_name}: expected in {expected_disp}, found in {found_in}"


def test_guide_and_readmes_record_phase_11_baseline_and_1c_outcome() -> None:
    guide = GUIDE.read_text(encoding="utf-8")
    flat_guide = _flat(guide)
    assert "**Status: baselined (Phase 11).**" in flat_guide
    assert "## Baseline (Phase 11)" in guide
    assert (
        guide.index("## Verification and evidence (Phase 10, slice 10a)")
        < guide.index("## Baseline (Phase 11)")
        < guide.index("## What the framing already records as open")
        < guide.index("## Next obligation and execution limits")
    )

    baseline_section = guide.split("## Baseline (Phase 11)", 1)[1].split("\n## ", 1)[0]
    flat_section = _flat(baseline_section)
    for phrase in (
        "`eeArchitectureBaselineDecision` (BL-EE-001-P11)",
        "14 gap records",
        "retains the zonal vehicle-network topology with both routes as a candidate",
        "does not admit this topology as the reference vehicle network of the product line",
        "productive E/E simulation",
    ):
        assert phrase in flat_section, phrase

    # Every VC-EE-001..VC-EE-010 row appears in the baseline table with verdict pass.
    rows = dict(re.findall(r"(?m)^\| (VC-EE-\d{3}) \| (\w+) \|", baseline_section))
    assert rows == {vc: "pass" for vc in EXPECTED_CASES}

    # Every gap appears under its exact bullet in the guide's baseline section.
    bullet_map = {
        "accepted": "**Known limits: accepted, open in this baseline.**",
        "deferred": "**Deferred to a later increment.**",
        "invalidated": "**Withdrawn at the baseline decision.**",
    }
    bullet_pos = {disp: flat_section.index(marker) for disp, marker in bullet_map.items()}
    ordered_bullets = sorted(bullet_pos.items(), key=lambda item: item[1])
    for idx, (disp, start) in enumerate(ordered_bullets):
        end = ordered_bullets[idx + 1][1] if idx + 1 < len(ordered_bullets) else flat_section.index("| Case |")
        chunk = flat_section[start:end]
        found_gaps = set(re.findall(r"`(gapEE\w+)`", chunk))
        expected_gaps = {name for name, d in EXPECTED_DISPOSITIONS.items() if d == disp}
        assert found_gaps == expected_gaps, (disp, found_gaps ^ expected_gaps)

    nxt = _flat(guide.split("## Next obligation and execution limits", 1)[1].split("\n## ", 1)[0])
    assert nxt.startswith("The increment ended at its baseline decision.")
    assert "The next model obligation is" not in flat_guide
    assert "tests/test_ee_architecture_baseline.py" in _flat(guide.split("## Check the framing change", 1)[1])

    bench_readme = _flat(BENCH_README.read_text(encoding="utf-8"))
    assert "Phase 11 baselined" in bench_readme
    assert "BL-EE-001-P11" in bench_readme
    assert "does not admit" in bench_readme

    impl_readme = _flat(IMPL_README.read_text(encoding="utf-8"))
    assert "BL-EE-001-P11" in impl_readme
