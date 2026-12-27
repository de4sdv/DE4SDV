"""Content and disposition pins for INC-ODD-001 Phase 11 baseline closure (BL-ODD-001-P11).

Verifies the owner's 2026-12-06 Phase 11 decision:
- Accept Phases 0 to 10 (ODD-CONFIG-001), the pure-SysML-projected ADR 0011 exporter
  and runtime ODD monitor bench at merged commit 7ecb7ac8 (tested feature commit
  595eb71e, tree e5735996), and bounded closed-loop verification evidence from
  campaign odd-live-20261206 (EVID-ODD-001..EVID-ODD-022, 21/21 runs, 13/13
  VC-ODD-001..VC-ODD-013 pass under independent V&V audit).
- Establish DE4SDV's SysML v2 ODD specification, ASAM OpenODD 1.0.0 JSON projection,
  and Eclipse S-CORE runtime ODD monitor as a candidate for ODD-CONFIG-001, while
  explicitly not admitting ODD-CONFIG-001 or runtime ODD monitoring to governed
  product-line scope under ADR 0014.
- Exact LifecycleDisposition on all 10 IncrementGap elements (1 accepted, 4 deferred,
  5 invalidated), mirrored in oddMonitoringBaselineDecision and the increment guide.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_prose_clarity  # noqa: E402
from odd_sources import SYSTEM, odd_sources, original_file, original_framing, original_source  # noqa: E402
from sysml_shapes import braced_body, strip_comments  # noqa: E402

ODD_DIR = ROOT / "textual-notation-of-model/packages/features/odd"
FRAMING = ODD_DIR / "odd_monitoring_framing.sysml"
VIEWS_INDEX = ODD_DIR / "VIEWS.md"
GUIDE = ROOT / "docs/guides/odd-monitoring-increment.md"
BENCH_README = ROOT / "implementation/odd-monitoring-bench/README.md"
IMPL_README = ROOT / "implementation/README.md"

BASELINE_DECL = "item oddMonitoringBaselineDecision : IncrementBaselineDecision"
# Compare the closed record against the original package set, not a reconstruction
# from the names of the surviving architecture files.
SLICES = tuple(ODD_DIR / f"odd_monitoring_{suffix}.sysml" for suffix in (
    "framing", "operational_context", "capability_classification", "needs_requirements",
    "functional_architecture", "logical_architecture", "physical_software_realization",
    "variability_configuration", "verification_evidence",
))

EXPECTED_DISPOSITIONS: dict[str, str] = {
    # Framing gaps (7)
    "gapODDNumericBoundsAndDeadlinesOpen": "invalidated",
    "gapODDObservabilityOracleVsOnboard": "accepted",
    "gapODDFallbackMechanismOpen": "invalidated",
    "gapODDOpenODDProjectionContractOpen": "invalidated",
    "gapODDCameraPathLossCarryover": "invalidated",
    "gapODDHmiPresentationBoundaryOpen": "invalidated",
    "gapODDProductLineAdmissionOpen": "deferred",
    # Physical software realization gaps (2)
    "gapODDCandidateGateConsumerUnbuilt": "deferred",
    "gapODDStatusGuestBrokerAndAppUnbuilt": "deferred",
    # Verification evidence gap (1)
    "gapODDVerificationEnvironmentOpen": "deferred",
}

EXPECTED_CASES = [f"VC-ODD-{i:03d}" for i in range(1, 14)]


def _flat(text: str) -> str:
    return " ".join(text.split())


def _doc(raw: str, declaration: str) -> str:
    body = braced_body(raw, declaration)
    match = re.search(r"\bdoc\s*/\*(.*?)\*/", body, re.S)
    assert match, f"{declaration} has no doc"
    return " ".join(re.sub(r"(?m)^\s*\*\s?", "", match.group(1)).split())


def _all_gap_bodies(*, living: bool = False) -> dict[str, tuple[Path, str, str]]:
    """Map gap name -> (path, code_body, raw_body) across all 9 INC-ODD-001 slices."""
    records: dict[str, tuple[Path, str, str]] = {}
    total_gap_usages = 0
    for path in odd_sources() if living else SLICES:
        raw = path.read_text(encoding="utf-8") if living else original_source(path.stem)
        code = strip_comments(raw)
        total_gap_usages += len(
            re.findall(r"\b(?:item|part)\s+(?:<'[^']*'>\s*)?\w+\s*:\s*(?:\w+::)?IncrementGap\b", code)
        )
        for match in re.finditer(r"\b(item|part)\s+(?:<'([^']*)'>\s*)?(\w+)\s*:\s*IncrementGap\s*\{", code):
            kind, short, name = match.group(1), match.group(2), match.group(3)
            assert kind == "item", f"{name} in {path.name}: IncrementGap must be declared as item, not {kind}"
            decl = f"item <'{short}'> {name} : IncrementGap" if short else f"item {name} : IncrementGap"
            assert name not in records, f"duplicate gap {name}"
            records[name] = (path, braced_body(code, decl), braced_body(raw, decl))
    assert total_gap_usages == len(records), "bodyless or malformed IncrementGap usage detected"
    return records


def test_increment_has_exactly_one_baseline_decision_beside_framing_decision() -> None:
    assert len(SLICES) == 9
    codes = {path.name: strip_comments(original_source(path.stem)) for path in SLICES}
    assert len(codes) == 9, f"expected 9 INC-ODD-001 SysML packages, found {len(codes)}"
    declared = [
        (name, found)
        for name, code in codes.items()
        for found in re.findall(
            r"\b(?:item|part)\s+(?:<'[^']*'>\s*)?(\w+)\s*:\s*(?:\w+::)?IncrementBaselineDecision\b",
            code,
        )
    ]
    assert declared == [(FRAMING.name, "oddMonitoringBaselineDecision")]

    framing_code = codes[FRAMING.name]
    body = braced_body(framing_code, BASELINE_DECL)
    assert re.findall(r"\battribute\s*:>>\s*disposition\s*=\s*LifecycleDisposition::(\w+)\s*;", body) == [
        "accepted"
    ]
    assert "private import DE4SDV_IncrementGovernance::*;" in framing_code
    assert not re.search(r"\b(?:part|item) def \w*(?:Baseline|Lifecycle)Decision\b", framing_code)
    assert "disposition" not in braced_body(framing_code, "item oddMonitoringDecision : IncrementLifecycleDecision")

    exposed = re.findall(r"\bexpose\s+(\w+)\s*;", braced_body(framing_code, "view oddMonitoringFramingView"))
    assert exposed.index("oddMonitoringBaselineDecision") == exposed.index("oddMonitoringDecision") + 1

    views_md = original_file(VIEWS_INDEX.name)
    framing_view_sec = views_md.split("### `oddMonitoringFramingView`", 1)[1].split("\n### ", 1)[0]
    assert "`oddMonitoringBaselineDecision`" in framing_view_sec


def test_package_ownership_uses_declarations_not_only_filenames(tmp_path: Path, monkeypatch) -> None:
    import odd_sources as model

    for folder in ("ADAS", "VERIFICATION", "CONFIGURED"):
        owner = tmp_path / folder
        owner.mkdir()
        monkeypatch.setattr(model, folder, owner)
    files = []
    for historical in SLICES:
        name = SYSTEM.name if historical == FRAMING else historical.name
        layer = Path(name).stem.removeprefix("odd_monitoring_")
        owner = {"verification_evidence": model.VERIFICATION, "variability_configuration": model.CONFIGURED}.get(
            layer, model.ADAS,
        )
        path = owner / name
        package = "DE4SDV_ODDMonitoring" + layer.title().replace("_", "")
        path.write_text(f"package {package} {{}}", encoding="utf-8")
        files.append(path)
    name = "DE4SDV_ODDMonitoringCapabilityClassification"
    duplicate = f"package {name} {{}}"
    extra = model.ADAS / "extra.sysml"
    extra.write_text(f"/* {duplicate} */ package Other {{ {duplicate} }}", encoding="utf-8")
    assert model.odd_sources() == sorted(files)
    extra.write_text(duplicate, encoding="utf-8")
    with pytest.raises(AssertionError, match=name):
        model.odd_sources()
    extra.write_text("package Other {}", encoding="utf-8")
    layer = model.ADAS / "odd_monitoring_capability_classification.sysml"
    layer.rename(model.VERIFICATION / layer.name)
    with pytest.raises(AssertionError, match=name):
        model.odd_sources()


def test_only_enduring_gaps_keep_their_dispositions_with_the_responsible_system() -> None:
    records = _all_gap_bodies(living=True)
    expected = {name: disp for name, disp in EXPECTED_DISPOSITIONS.items() if disp != "invalidated"}
    assert set(records) == set(expected)
    history = _all_gap_bodies()
    for name, (path, body, _) in records.items():
        previous = history[name][0]
        assert path.name == (SYSTEM.name if previous == FRAMING else previous.name), name
        assert re.findall(r"\battribute\s*:>>\s*disposition\s*=\s*LifecycleDisposition::(\w+)\s*;", body) == [expected[name]]
    actual = odd_sources()
    assert sorted(p.name for p in actual) == sorted(SYSTEM.name if p == FRAMING else p.name for p in SLICES)
    for path in actual:
        if path.parent != ODD_DIR:
            assert not (ODD_DIR / path.name).exists(), path.name
        code = strip_comments(path.read_text(encoding="utf-8"))
        assert "IncrementBaselineDecision" not in code and "IncrementCharter" not in code, path
    assert "oddMonitoringFramingView" not in VIEWS_INDEX.read_text(encoding="utf-8")


def test_baseline_decision_records_candidate_pattern_and_non_admission() -> None:
    raw = original_framing()
    assert BASELINE_DECL in strip_comments(raw)
    doc = _doc(raw, BASELINE_DECL)

    required_phrases = (
        "BL-ODD-001-P11.",
        "The baseline of INC-ODD-001 accepts the highway ODD monitoring increment as built.",
        "ODD-CONFIG-001",
        "7ecb7ac8",
        "595eb71e",
        "e5735996",
        "odd-live-20261206",
        "EVID-ODD-001 to EVID-ODD-022",
        "VC-ODD-001 to VC-ODD-013",
        "passBoundedVerification",
        "owner decision of 2026-12-06",
        "as a candidate for ODD-CONFIG-001",
        "does not admit ODD-CONFIG-001 or runtime ODD monitoring to governed product-line scope under ADR 0014",
        "GAP-ODD-001",
        "GAP-ODD-002",
        "GAP-ODD-003",
        "SC-ODD-007 to SC-ODD-016",
        "1,372 COD samples",
        "10.179 ms",
        "33 engagement gates",
        "60 status frames",
        "21/21 accepted sdv_core_cf TCP subscriptions",
        "0x4dee to 0x4df3 unchanged",
        "acc96cee",
        "No onboard meteorological perception, hardware sensor, on-road, operational validation, safety, SOTIF, freedom-from-interference, compliance, type-approval, certification, homologation, or product-line admission claim follows from this baseline.",
    )
    for phrase in required_phrases:
        assert phrase in doc, f"missing required baseline phrase: {phrase!r}"

    for forbidden in (
        "admits ODD-CONFIG-001",
        "admits runtime ODD monitoring",
        "product-line scope is admitted",
        "installed on sdv_ivi_cf",
    ):
        assert forbidden not in doc, f"baseline overclaims: {forbidden!r}"


def test_all_10_increment_gaps_state_exact_dispositions_and_baseline_notes() -> None:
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
    doc = _doc(original_framing(), BASELINE_DECL)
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
        end = ordered[idx + 1][1] if idx + 1 < len(ordered) else doc.index("No onboard meteorological perception")
        slices[disp] = doc[start:end]

    for gap_name, expected_disp in EXPECTED_DISPOSITIONS.items():
        found_in = [disp for disp, text in slices.items() if re.search(rf"\b{re.escape(gap_name)}\b", text)]
        assert found_in == [expected_disp], f"{gap_name}: expected in {expected_disp}, found in {found_in}"


def test_guide_and_readmes_record_phase_11_baseline_and_candidate_outcome() -> None:
    guide = GUIDE.read_text(encoding="utf-8")
    flat_guide = _flat(guide)
    assert "**Status: baselined (Phase 11).**" in flat_guide
    assert "## Baseline (Phase 11)" in guide
    assert (
        guide.index("## Verification and evidence (Phase 10, slices 10a and 10b)")
        < guide.index("## Baseline (Phase 11)")
        < guide.index("## What the framing already records as open")
        < guide.index("## Next obligation and execution limits")
    )

    baseline_section = guide.split("## Baseline (Phase 11)", 1)[1].split("\n## ", 1)[0]
    for ln in baseline_section.splitlines():
        if not ln.startswith("|") and "](" not in ln:
            assert len(ln) <= 79, f"wrap guide Phase 11 prose at 79 chars ({len(ln)}): {ln}"
    flat_section = _flat(baseline_section)
    for phrase in (
        "`oddMonitoringBaselineDecision` (`BL-ODD-001-P11`)",
        "10 gap records",
        "establishes DE4SDV's SysML v2 ODD model, OpenODD projection, and Eclipse S-CORE runtime ODD monitor as a candidate",
        "does not admit `ODD-CONFIG-001` or runtime ODD monitoring to governed product-line scope under ADR 0014",
        "`GAP-ODD-001`",
        "`GAP-ODD-002`",
        "`GAP-ODD-003`",
        (
            "No onboard meteorological perception, hardware sensor, on-road, operational "
            "validation, safety, SOTIF, freedom-from-interference, compliance, "
            "type-approval, certification, homologation, or product-line admission claim "
            "follows from this baseline. Every verdict holds for the executed `Town06_Opt` "
            "configuration only (`asmODDSimulatedWorldStandsIn`)."
        ),
    ):
        assert phrase in flat_section, phrase

    # Prose clarity and SysML <= 80-char doc line-wrap pins.
    framing_raw = original_framing()
    assert check_prose_clarity.check_text(
        framing_raw, path=FRAMING.relative_to(ROOT).as_posix(), suffix=".sysml"
    ) == []
    next_section = guide.split("## Next obligation and execution limits", 1)[1].split("\n## ", 1)[0]
    assert check_prose_clarity.check_text(
        baseline_section + "\n" + next_section, path=GUIDE.relative_to(ROOT).as_posix(), suffix=".md"
    ) == []
    baseline_raw_body = braced_body(framing_raw, BASELINE_DECL)
    for ln in baseline_raw_body.splitlines():
        if ln.lstrip().startswith("*"):
            assert len(ln) <= 80, f"baseline doc line > 80 chars ({len(ln)}): {ln}"
    for name, (_path, _code_body, raw_body) in _all_gap_bodies().items():
        for ln in raw_body.splitlines():
            if ln.lstrip().startswith("*"):
                assert len(ln) <= 80, f"{name} doc line > 80 chars ({len(ln)}): {ln}"

    # Every VC-ODD-001..VC-ODD-013 row appears in the baseline table with verdict pass.
    rows = dict(re.findall(r"(?m)^\| (VC-ODD-\d{3}) \| (\w+) \|", baseline_section))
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
        found_gaps = set(re.findall(r"`(gapODD\w+)`", chunk))
        expected_gaps = {name for name, d in EXPECTED_DISPOSITIONS.items() if d == disp}
        assert found_gaps == expected_gaps, (disp, found_gaps ^ expected_gaps)

    nxt = _flat(guide.split("## Next obligation and execution limits", 1)[1].split("\n## ", 1)[0])
    assert nxt.startswith("The increment ended at its baseline decision.")
    assert "The next model obligation is" not in flat_guide
    assert "tests/test_odd_monitoring_baseline.py" in _flat(guide.split("## Check the framing change", 1)[1])

    bench_readme = _flat(BENCH_README.read_text(encoding="utf-8"))
    assert "Phase 11 baselined" in bench_readme
    assert "BL-ODD-001-P11" in bench_readme
    assert "does not admit" in bench_readme

    impl_readme = _flat(IMPL_README.read_text(encoding="utf-8"))
    assert "BL-ODD-001-P11" in impl_readme
    assert "without product-line scope admission" in impl_readme
