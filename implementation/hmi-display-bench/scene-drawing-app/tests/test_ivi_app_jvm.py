"""Pure-JVM unit tests and Android-free boundary checks for org.de4sdv.hmidisplay.ivi."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCENE_SRC = ROOT / "app" / "src" / "org" / "de4sdv" / "hmidisplay" / "scene"
IVI_SRC = ROOT / "app" / "src" / "org" / "de4sdv" / "hmidisplay" / "ivi"
IVI_TESTS = ROOT / "app" / "tests" / "org" / "de4sdv" / "hmidisplay" / "ivi"
JVM = HERE / "jvm"

IVI_MODEL_CLASSES = [
    "FrameCommitRecord.java",
    "FrameRecordWriter.java",
    "HeartbeatPolicy.java",
    "SceneMessageMapper.java",
]
IVI_ANDROID_CLASSES = [
    "HarHeartbeatSender.java",
    "MainActivity.java",
    "SceneGatewaySubscriber.java",
]
SCENE_MODEL_CLASSES = [
    "ActedOnLabel.java",
    "ChaseLayout.java",
    "ChasePainter.java",
    "ChasePalette.java",
    "DisplayScene.java",
    "DrawList.java",
    "PaintOp.java",
    "PixelPoint.java",
    "Primitive.java",
    "PrimitiveKind.java",
    "SceneLayout.java",
    "SceneLook.java",
    "SceneMapping.java",
    "SceneObject.java",
    "ScenePoint.java",
    "ScenePalette.java",
]
EXPECTED_IVI_TESTS = {
    "FrameCommitRecordTest": 2,
    "HeartbeatPolicyTest": 3,
    "SceneMessageMapperTest": 4,
}


def _jdk_bin() -> Path | None:
    for variable in ("DE4SDV_JDK", "JAVA_HOME"):
        home = os.environ.get(variable)
        if home and (Path(home) / "bin" / "javac").is_file():
            return Path(home) / "bin"
    javac = shutil.which("javac")
    if not javac:
        return None
    # macOS ships a /usr/bin/javac shim that exits non-zero when no JDK is installed.
    probe = subprocess.run([javac, "-version"], capture_output=True, text=True)
    return Path(javac).resolve().parent if probe.returncode == 0 else None


JDK = _jdk_bin()
needs_jdk = pytest.mark.skipif(JDK is None, reason="no working JDK available")


def test_ivi_source_split_and_android_free_model() -> None:
    on_disk = sorted(p.name for p in IVI_SRC.glob("*.java"))
    assert on_disk == sorted(IVI_MODEL_CLASSES + IVI_ANDROID_CLASSES)
    for name in IVI_MODEL_CLASSES:
        text = (IVI_SRC / name).read_text(encoding="utf-8")
        assert "android." not in text, name
        assert "google.sdv." not in text, name
        assert "io.grpc." not in text, name


@needs_jdk
def test_ivi_model_jvm_tests_compile_and_pass(tmp_path: Path) -> None:
    sources = [
        *(JVM / "junit" / "org" / "junit").glob("*.java"),
        JVM / "runner" / "TestMain.java",
        *(SCENE_SRC / n for n in SCENE_MODEL_CLASSES),
        *(IVI_SRC / n for n in IVI_MODEL_CLASSES),
    ]
    test_files = sorted(IVI_TESTS.glob("*Test.java"))
    assert [f.stem for f in test_files] == sorted(EXPECTED_IVI_TESTS)
    sources += test_files

    compiled = subprocess.run(
        [str(JDK / "javac"), "-Xlint:all", "-Werror", "-encoding", "UTF-8", "-d", str(tmp_path), *map(str, sources)],
        capture_output=True, text=True, timeout=300,
    )
    assert compiled.returncode == 0, compiled.stdout + compiled.stderr

    counted = {
        f.stem: len(re.findall(r"^\s*@Test\b", f.read_text(encoding="utf-8"), flags=re.M))
        for f in test_files
    }
    assert counted == EXPECTED_IVI_TESTS

    classes = [f"org.de4sdv.hmidisplay.ivi.{f.stem}" for f in test_files]
    ran = subprocess.run(
        [str(JDK / "java"), "-cp", str(tmp_path), "TestMain", *classes],
        capture_output=True, text=True, timeout=120,
    )
    assert ran.returncode == 0, ran.stdout + ran.stderr
