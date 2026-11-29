"""The HMI display bench's suite entry in tools/run_bench_unit_tests.py (INC-HMI-001 slice 10b).

The paths are pinned as literals: the eight test folders of the slice and the one import path, the scene-form
folder, from which the stand-in and the replay import scene_form as a bare module. The runner skips a listed folder
that holds no tracked test yet.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RUNNER = ROOT / "tools" / "run_bench_unit_tests.py"
NAME = "hmi-display-bench (INC-HMI-001)"


def _suites() -> list[dict]:
    assert RUNNER.is_file(), f"the bench runner is missing: {RUNNER}"
    spec = importlib.util.spec_from_file_location("run_bench_unit_tests_for_hmi_display", RUNNER)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.SUITES


def _entry() -> dict:
    entries = [suite for suite in _suites() if suite["name"] == NAME]
    assert len(entries) == 1, f"the runner lists {len(entries)} suites named {NAME!r}, not one"
    return entries[0]


def test_the_runner_lists_the_hmi_display_suite_with_its_eight_test_folders() -> None:
    assert _entry()["tests"] == [
        "implementation/hmi-display-bench/scene-form/tests",
        "implementation/hmi-display-bench/scene-contract/tests",
        "implementation/hmi-display-bench/scene-drawing-app/tests",
        "implementation/hmi-display-bench/scene-drawing-app/host-render/tests",
        "implementation/hmi-display-bench/scene-stand-in/tests",
        "implementation/hmi-display-bench/scene-replay/tests",
        "implementation/hmi-display-bench/har-customization/tests",
        "implementation/hmi-display-bench/bench-session/tests",
    ]


def test_the_hmi_display_suite_imports_from_the_scene_form_folder() -> None:
    assert _entry()["pythonpath"] == ["implementation/hmi-display-bench/scene-form"]
