"""Host-JVM tests of the scene drawing app's drawing core (INC-HMI-001, slice 10b, first look).

The form follows the driver-assistance bench's warning app (its tests/test_app_jvm.py), with the host's JDK and no
Android, no JUnit jar and no network:

1. The Android-free classes under app/src/ and their tests under app/tests/ are compiled together with a stand-in
   for the part of JUnit 4 they use (tests/jvm/junit/) and run by tests/jvm/runner/TestMain.java. Every @Test
   method must run and pass; the count is taken from the test sources, so a test that silently stops running fails.

The JDK is found from DE4SDV_JDK, then JAVA_HOME, then PATH. Without one the JVM tests skip and say so.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PACKAGE = "org.de4sdv.hmidisplay.scene"
SRC = ROOT / "app" / "src" / Path(*PACKAGE.split("."))
TESTS = ROOT / "app" / "tests" / Path(*PACKAGE.split("."))
JVM = HERE / "jvm"
MODEL_CLASSES = [
    "ActedOnLabel.java",
    "DisplayScene.java",
    "DrawList.java",
    "PixelPoint.java",
    "Primitive.java",
    "PrimitiveKind.java",
    "SceneLayout.java",
    "SceneLook.java",
    "SceneMapping.java",
    "SceneObject.java",
    "ScenePalette.java",
    "ScenePoint.java",
]
ANDROID_CLASSES: list[str] = []
# The @Test methods of app/tests/, by class: a deleted or renamed test fails here.
EXPECTED_TESTS = {
    "ActedOnLabelTest": 4,
    "DisplaySceneTest": 4,
    "SceneLayoutTest": 40,
    "SceneLookTest": 2,
}


def _jdk_bin() -> Path | None:
    for variable in ("DE4SDV_JDK", "JAVA_HOME"):
        home = os.environ.get(variable)
        if home and (Path(home) / "bin" / "javac").is_file():
            return Path(home) / "bin"
    javac = shutil.which("javac")
    return Path(javac).resolve().parent if javac else None


JDK = _jdk_bin()
needs_jdk = pytest.mark.skipif(JDK is None, reason="no JDK (set DE4SDV_JDK or JAVA_HOME, or put javac on PATH)")


def _javac(out: Path, sources: list[Path]) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(JDK / "javac"), "-Xlint:all", "-Werror", "-encoding", "UTF-8", "-d", str(out), *map(str, sources)],
        capture_output=True,
        text=True,
        timeout=300,
    )


def _imports(path: Path) -> list[str]:
    return re.findall(r"^import\s+(?:static\s+)?([\w.]+)", path.read_text(encoding="utf-8"), flags=re.M)


def test_the_source_split_matches_the_folder():
    on_disk = sorted(p.name for p in SRC.glob("*.java"))
    assert on_disk == sorted(MODEL_CLASSES + ANDROID_CLASSES)


def test_the_model_classes_import_no_android_and_read_no_file():
    for name in MODEL_CLASSES:
        text = (SRC / name).read_text(encoding="utf-8")
        imports = _imports(SRC / name)
        assert all(i.startswith("java.") for i in imports), (name, imports)
        assert not [i for i in imports if i.startswith(("java.io", "java.nio", "java.net"))], (name, imports)
        assert "android." not in text, name


@needs_jdk
def test_the_jvm_tests_run_and_pass(tmp_path):
    sources = [*(JVM / "junit" / "org" / "junit").glob("*.java"), JVM / "runner" / "TestMain.java"]
    sources += [SRC / n for n in MODEL_CLASSES]
    test_files = sorted(TESTS.glob("*Test.java"))
    assert [f.stem for f in test_files] == sorted(EXPECTED_TESTS), "the test classes on disk"
    sources += test_files
    compiled = _javac(tmp_path, sources)
    assert compiled.returncode == 0, compiled.stdout + compiled.stderr

    counted = {f.stem: len(re.findall(r"^\s*@Test\b", f.read_text(encoding="utf-8"), flags=re.M))
               for f in test_files}
    assert counted == EXPECTED_TESTS, "the @Test methods per class"
    expected = sum(counted.values())
    classes = [f"{PACKAGE}.{f.stem}" for f in test_files]
    ran = subprocess.run(
        [str(JDK / "java"), "-cp", str(tmp_path), "TestMain", *classes],
        capture_output=True,
        text=True,
        timeout=300,
    )
    print(ran.stdout)
    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert f"RESULT run={expected} failed=0" in ran.stdout
