"""Host-JVM tests of the scene drawing app's drawing core (INC-HMI-001, slice 10b, first look).

The form follows the driver-assistance bench's warning app (its tests/test_app_jvm.py), with the host's JDK and no
Android, no JUnit jar and no network:

1. The Android-free classes under app/src/ and their tests under app/tests/ are compiled together with a stand-in
   for the part of JUnit 4 they use (tests/jvm/junit/) and run by tests/jvm/runner/TestMain.java. Every @Test
   method must run and pass; the count is taken from the test sources, so a test that silently stops running fails.
2. Every source of the app, SceneView included, compiles against compile-only stand-ins of the Android classes it
   calls (tests/jvm/stubs/). The AOSP tree compiles it against the real classes.
3. A harness (tests/jvm/harness/) runs SceneView against recording stand-ins of View and Canvas: its onDraw makes
   exactly the draw calls of the scene's draw list, and nothing before the first scene is shown.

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
    "ScenePalette.java",
    "ScenePoint.java",
]
ANDROID_CLASSES = ["ChaseTypefaces.java", "SceneView.java"]
# What SceneView may import: the platform classes it draws with, nothing else (no androidx, no JSON reader).
VIEW_IMPORTS = {"android.content.Context", "android.graphics.BlurMaskFilter", "android.graphics.Canvas",
                "android.graphics.LinearGradient", "android.graphics.Paint", "android.graphics.Path",
                "android.graphics.RadialGradient", "android.graphics.Shader", "android.graphics.Typeface",
                "android.view.View"}
# What ChaseTypefaces may import: only Context, Typeface and local file I/O for bundled font resources.
FONT_LOADER_IMPORTS = {"android.content.Context", "android.graphics.Typeface", "java.io.File",
                       "java.io.FileOutputStream", "java.io.IOException", "java.io.InputStream",
                       "java.io.OutputStream"}
# The @Test methods of app/tests/, by class: a deleted or renamed test fails here.
EXPECTED_TESTS = {
    "ActedOnLabelTest": 4,
    "ChaseLayoutTest": 27,
    "ChasePaletteTest": 7,
    "DisplaySceneTest": 5,
    "SceneLayoutTest": 43,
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


def test_the_view_imports_only_the_platform_classes_it_draws_with():
    allowed = {"SceneView.java": VIEW_IMPORTS, "ChaseTypefaces.java": FONT_LOADER_IMPORTS}
    assert sorted(allowed) == sorted(ANDROID_CLASSES)
    for name in ANDROID_CLASSES:
        imports = set(_imports(SRC / name))
        assert imports <= allowed[name] | {i for i in imports if i.startswith("java.util.")}, (name, imports)


def test_the_stand_ins_are_not_part_of_the_app():
    # The stand-ins must never reach the app's tree: they would shadow the platform's classes.
    assert not list((ROOT / "app").rglob("stubs"))
    assert not list((ROOT / "app").rglob("teststubs"))


@needs_jdk
def test_every_app_source_compiles_against_the_platform_stand_ins(tmp_path):
    stubs = sorted((JVM / "stubs").rglob("*.java"))
    sources = [*stubs, *(SRC / n for n in MODEL_CLASSES + ANDROID_CLASSES)]
    compiled = _javac(tmp_path, sources)
    assert compiled.returncode == 0, compiled.stdout + compiled.stderr
    for name in ANDROID_CLASSES:
        assert (tmp_path / Path(*PACKAGE.split(".")) / name.replace(".java", ".class")).is_file()


@needs_jdk
def test_the_scene_view_draws_exactly_the_draw_list_and_nothing_before_a_scene(tmp_path):
    harness = JVM / "harness" / Path(*PACKAGE.split(".")) / "SceneViewHarness.java"
    assert harness.is_file(), "the view harness is missing"
    sources = [*sorted((JVM / "stubs").rglob("*.java")), *(SRC / n for n in MODEL_CLASSES + ANDROID_CLASSES),
               harness]
    compiled = _javac(tmp_path, sources)
    assert compiled.returncode == 0, compiled.stdout + compiled.stderr
    resources = ROOT / "app" / "resources"
    classpath = f"{tmp_path}{os.pathsep}{resources}" if resources.is_dir() else str(tmp_path)
    ran = subprocess.run([str(JDK / "java"), f"-Djava.io.tmpdir={tmp_path}", "-cp", classpath,
                          f"{PACKAGE}.SceneViewHarness"],
                         capture_output=True, text=True, timeout=120)
    print(ran.stdout)
    assert ran.returncode == 0, ran.stdout + ran.stderr
    out = {}
    for line in ran.stdout.splitlines():
        parts = line.split(" ", 2)
        if len(parts) == 3 and parts[0] == "HARNESS" and parts[1].isupper():
            out[parts[1]] = parts[2]
    # 3 looks x 2 sizes x 3 scenes; each case's calls equal its draw list's, in order
    assert out.get("CASES") == "18 MISMATCHES 0", ran.stdout
    assert int(out["CALLS"]) > 18 * 10, "every case draws its scene"
    assert out["DRAWN_BEFORE_SHOW"] == "0", "nothing is drawn before the first scene is shown"
    assert out["SHOW"] == "[view:invalidate]", "showing a scene asks for a new frame and does nothing else"
    assert out["BACKGROUND"] == "[view:setBackgroundColor ff101418]", "the view's background is the palette's"
    # the scene at 3 m in the road look at both sizes: below the near limit, one outside-range bar each
    assert out.get("OUTSIDE_BARS") == "2", "the outside-range bar reaches the view"
    assert int(out["DASHES"]) > 2 * 2, "the outside-range bar is drawn dashed, in more than one dash"
    assert out.get("NULL_LOOK") == "refused", "the view's constructor refuses a null look"
    # the chase look: 2 palettes x 2 sizes x 3 scenes, by its own drawing rules
    assert out.get("CHASE_CASES") == "12 MISMATCHES 0", ran.stdout
    assert int(out["CHASE_CALLS"]) > 12 * 40, "every chase case draws its background rows and its scene"
    assert out["CHASE_DRAWN_BEFORE_SHOW"] == "0", "the chase look draws nothing before the first scene"
    assert out["CHASE_BACKGROUND_DARK"] == "[view:setBackgroundColor ff05070b]", "the dark palette's sky top"
    assert out["CHASE_BACKGROUND_LIGHT"] == "[view:setBackgroundColor fff4f6f9]", "the light palette's sky top"
    assert out.get("CHASE_WITHOUT_PALETTE") == "refused", "the chase look needs a palette"
