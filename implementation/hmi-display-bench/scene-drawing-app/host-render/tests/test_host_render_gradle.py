"""Driver of the Robolectric render tests of the host render harness (src/test/java), run through Gradle.

The render tests need Gradle, a JDK and the pinned artifacts, so they run on the test host only: set DE4SDV_GRADLE to
the Gradle launcher (scripts/install_gradle.sh installs it) and DE4SDV_JDK to the JDK. Without DE4SDV_GRADLE they skip
and say so (CI runs the pure tests of this folder only). DE4SDV_GRADLE_OFFLINE=1 adds --offline.

Every @Test method of src/test/java must appear in Gradle's JUnit reports as run and passed: a test that is skipped,
or silently not run, fails the driver. The Gradle run must leave the source tree clean (its build and cache
directories go to a scratch folder).
"""

from __future__ import annotations

import os
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
JAVA_TESTS = ROOT / "src" / "test" / "java"
FIXTURES = HERE / "fixtures"
GRADLE = os.environ.get("DE4SDV_GRADLE")

needs_gradle = pytest.mark.skipif(
    not GRADLE, reason="DE4SDV_GRADLE is not set: the Robolectric render tests run on the test host only")


def expected_java_tests() -> set[str]:
    """Every @Test method of the Java test sources, as 'ClassName.method'."""
    found = set()
    for source in JAVA_TESTS.rglob("*Test.java"):
        text = source.read_text(encoding="utf-8")
        package = re.search(r"^package\s+([\w.]+);", text, re.M)
        prefix = (package.group(1) + ".") if package else ""
        for method in re.findall(r"@Test\s+public\s+void\s+(\w+)\s*\(", text):
            found.add(f"{prefix}{source.stem}.{method}")
    return found


def read_junit_report(report: Path) -> dict[str, str]:
    """Map 'ClassName.method' to 'passed', 'failed', 'error' or 'skipped', from one Gradle TEST-*.xml report."""
    outcomes = {}
    for case in ET.parse(report).getroot().iter("testcase"):
        name = f"{case.get('classname')}.{case.get('name')}"
        if case.find("failure") is not None:
            outcomes[name] = "failed"
        elif case.find("error") is not None:
            outcomes[name] = "error"
        elif case.find("skipped") is not None:
            outcomes[name] = "skipped"
        else:
            outcomes[name] = "passed"
    return outcomes


def read_junit_reports(folder: Path) -> dict[str, str]:
    outcomes: dict[str, str] = {}
    for report in sorted(folder.glob("TEST-*.xml")):
        outcomes.update(read_junit_report(report))
    return outcomes


def run_gradle(tmp: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env["DE4SDV_RENDER_BUILD_DIR"] = str(tmp / "build")
    if os.environ.get("DE4SDV_JDK"):
        env["JAVA_HOME"] = os.environ["DE4SDV_JDK"]
    command = [GRADLE, "--no-daemon", "--console=plain", "--project-cache-dir", str(tmp / "project-cache"), *extra]
    if os.environ.get("DE4SDV_GRADLE_OFFLINE") == "1":
        command.append("--offline")
    return subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True, timeout=1200)


def test_reads_a_real_gradle_junit_report() -> None:
    # A report that Gradle 9.9.2 wrote on the test host for a passing Robolectric test (the lane's spike).
    outcomes = read_junit_report(FIXTURES / "gradle-junit-report-pass.xml")
    assert outcomes == {"spike.SpikeRenderTest.rendersShapesAndText": "passed"}


def test_reads_a_real_gradle_junit_report_with_failures() -> None:
    # A report that Gradle 9.9.2 wrote on the test host at the caption band's RED commit: three tests failed.
    outcomes = read_junit_report(FIXTURES / "gradle-junit-report-fail.xml")
    prefix = "org.de4sdv.hmidisplay.render.CaptionBandTest."
    assert outcomes == {prefix + "bandHoldsGlyphPixels": "failed", prefix + "bandLiesBelowTheSceneArea": "failed",
                        prefix + "captionLinesWrapInsideTheBandWidth": "failed",
                        prefix + "sceneAreaPixelsEqualTheViewDrawnWithoutTheBand": "passed"}


def test_finds_the_java_tests_of_the_harness() -> None:
    assert expected_java_tests(), "no @Test method found under src/test/java"


@needs_gradle
def test_every_robolectric_render_test_runs_and_passes(tmp_path: Path) -> None:
    proc = run_gradle(tmp_path, "test")
    log = proc.stdout + proc.stderr
    reports = tmp_path / "build" / "test-results" / "test"
    outcomes = read_junit_reports(reports) if reports.is_dir() else {}
    expected = expected_java_tests()
    not_run = sorted(expected - set(outcomes))
    not_passed = sorted(f"{name}: {state}" for name, state in outcomes.items() if state != "passed")
    assert proc.returncode == 0 and not not_run and not not_passed, (
        f"gradle rc={proc.returncode}; not run: {not_run}; not passed: {not_passed}\n{log[-6000:]}")
    status = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all", "--", "."], cwd=ROOT,
                            capture_output=True, text=True)
    assert status.stdout == "", f"the Gradle run left files in the source tree:\n{status.stdout}"
