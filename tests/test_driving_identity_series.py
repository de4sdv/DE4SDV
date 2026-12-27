"""Both driving candidates share one series across the model roots.

The work identities stay in the baseline. Every other original identifier must
remain discoverable exactly once, including the signal mappings and cases.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess

from driving_sources import ADAS, CONFIGURED, SNAPSHOT, VERIFICATION
from sysml_shapes import short_name_declarations, strip_comments

ROOT = Path(__file__).resolve().parents[1]
MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")


def test_each_short_name_of_the_driving_series_is_declared_once_in_the_model():
    declared = short_name_declarations(r"[A-Z]+-DRIVING-[A-Z0-9-]+", MODEL_ROOTS)
    original = subprocess.check_output(
        ["git", "grep", "-hEo", "<'[A-Z]+-DRIVING-[A-Z0-9-]+'>", SNAPSHOT, "--",
         *(f"{root.relative_to(ROOT).as_posix()}/*.sysml" for root in MODEL_ROOTS)], cwd=ROOT, text=True,
    )
    previous = [literal[2:-2] for literal in original.splitlines()]
    assert len(previous) == len(set(previous)) == 145, "the pinned pre-consolidation inventory"
    retired = {"INC-DRIVING-001", "INC-DRIVING-002"}
    assert {name for name in previous if name.startswith("INC-")} == retired
    assert not {name for name in declared if name.startswith("INC-")}
    missing = set(previous) - retired - declared.keys()
    assert not missing, f"lost driving identities: {sorted(missing)}"
    more_than_once = {short: [path.name for path in paths] for short, paths in declared.items() if len(paths) != 1}
    assert not more_than_once, f"a short name of the series is never used a second time: {more_than_once}"


def test_driving_systems_do_not_repeat_work_history():
    for stem in ("closed_loop_driving", "driver_assistance"):
        candidate = re.compile(r"\bpart candidate(?:Driving|DriverAssistance)System\s*:")
        systems = [p for p in ADAS.glob(f"{stem}_*.sysml")
                   if candidate.search(strip_comments(p.read_text(encoding="utf-8")))]
        assert len(systems) == 1, systems
        text = " ".join(systems[0].read_text(encoding="utf-8").replace("*", "").split())
        assert not re.search(r"At the baseline decision:|\w+(?:In|OutOf)Scope\b|\bphase \d+\b|"
                             r"\bthis increment\b|the owner approved|upstream comment decision", text, re.I)
        assert systems[0].name == f"{stem}_system.sysml"


def test_driving_bench_premises_have_one_owner_and_are_visible_in_assurance():
    for stem, records in (
        ("driver_assistance", ("asmSimulatorPathUsable", "asmProcessorInferenceSufficient",
                               "asmSimulatedConfigurationStandsIn")),
        ("closed_loop_driving", ("gapBoundedCloudCampaign",)),
    ):
        owner = VERIFICATION / f"{stem}_verification_evidence.sysml"
        sources = {p: strip_comments(p.read_text(encoding="utf-8"))
                   for folder in (ADAS, VERIFICATION, CONFIGURED) for p in folder.glob(f"{stem}_*.sysml")}
        for name in records:
            kind = "IncrementAssumption" if name.startswith("asm") else "IncrementGap"
            declaration = rf"\bitem\s+{name}\s*:\s*{kind}\b"
            assert [p for p, code in sources.items() for _ in re.finditer(declaration, code)] == [owner], name
            assert f"expose {name};" in sources[owner], name


def test_driving_shared_and_configured_packages_have_a_unique_archive_source():
    metadata = json.loads((ROOT / ".meta.json").read_text(encoding="utf-8"))
    expected = {}
    for folder in (ADAS, VERIFICATION):
        for stem in ("closed_loop_driving", "driver_assistance"):
            for path in folder.glob(f"{stem}_*.sysml"):
                code = strip_comments(path.read_text(encoding="utf-8"))
                name, = re.findall(r"(?m)^package (DE4SDV_\w+) \{", code)
                assert name not in expected, name
                expected[name] = path.relative_to(ROOT).as_posix()
    assert len(expected) == 16
    configured = {
        "DE4SDV_ClosedLoopDrivingVariabilityConfiguration": CONFIGURED / "closed_loop_driving_variability_configuration.sysml",
        "DE4SDV_DriverAssistanceVariabilityConfiguration": CONFIGURED / "driver_assistance_variability_configuration.sysml",
    }
    for name, path in configured.items():
        assert name not in expected
        code = strip_comments(path.read_text(encoding="utf-8"))
        assert re.findall(r"(?m)^package (DE4SDV_\w+) \{", code) == [name]
        expected[name] = path.relative_to(ROOT).as_posix()
    assert {key: value for key, value in metadata["index"].items()
            if key.startswith(("DE4SDV_ClosedLoopDriving", "DE4SDV_DriverAssistance"))
            or value in expected.values()} == expected
    for path in expected.values():
        assert metadata["checksum"].get(path) == {"algorithm": "NONE", "value": ""}, path
