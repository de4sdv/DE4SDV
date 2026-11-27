"""End-to-end tests of scripts/render_scenes.sh, the test host side of a render run.

render_scenes.sh <worktree> <out dir> <width>x<height> <case set> checks that the worktree is clean, runs the
Robolectric render of the case set through Gradle, collects the tool versions and writes the manifests. Its last
line is `RENDER_DONE rc=<n>`. The refusals run anywhere (a scratch git repository stands in for the worktree); the
render itself needs DE4SDV_GRADLE and runs on the test host only, twice at one commit, so that a reader can tell
whether two renders of one commit are byte-equal.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCRIPT = ROOT / "scripts" / "render_scenes.sh"
GRADLE = os.environ.get("DE4SDV_GRADLE")
GIT_ENV = {"GIT_AUTHOR_NAME": "probe", "GIT_AUTHOR_EMAIL": "probe@invalid", "GIT_COMMITTER_NAME": "probe",
           "GIT_COMMITTER_EMAIL": "probe@invalid", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
# The SHA-256 that Maven Central publishes for android-all-instrumented-15-robolectric-14663667-2-i7.jar.
ANDROID_ALL_SHA256 = "725bfeef52877008fda3ee2ab764577f50d4195ac8954ee54b937f1266bf48bb"
FIXTURE_CASES = ["fixture-plain", "fixture-shapes-and-text"]  # index.json lists case ids in sorted order
CAPTION_WORDS = ["Stand-in", "not the car's display", "No vehicle speed, no warning, no timing meaning."]


def _render(worktree: Path, out: Path, size: str, case_set: str, **extra_env: str) -> subprocess.CompletedProcess:
    assert SCRIPT.is_file(), f"the render script is missing: {SCRIPT}"
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env.update(extra_env)
    return subprocess.run(["bash", str(SCRIPT), str(worktree), str(out), size, case_set], env=env,
                          capture_output=True, text=True, timeout=1800)


def _last_line(proc: subprocess.CompletedProcess) -> str:
    lines = proc.stdout.strip().splitlines()
    return lines[-1] if lines else ""


@pytest.fixture
def scratch_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    env = {**os.environ, **GIT_ENV}
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True, env=env)
    (repo / "README.md").write_text("scratch\n")
    subprocess.run(["git", "-C", str(repo), "add", "README.md"], check=True, env=env)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "scratch"], check=True, env=env)
    return repo


def test_refuses_a_dirty_worktree(scratch_repo: Path, tmp_path: Path) -> None:
    (scratch_repo / "stray.txt").write_text("not committed\n")
    proc = _render(scratch_repo, tmp_path / "out", "800x720", "fixture")
    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert "not clean" in proc.stderr
    assert _last_line(proc) == "RENDER_DONE rc=2"
    assert not (tmp_path / "out").exists() or not any((tmp_path / "out").iterdir())


def test_refuses_an_area_size_whose_source_is_not_named(scratch_repo: Path, tmp_path: Path) -> None:
    proc = _render(scratch_repo, tmp_path / "out", "640x480", "fixture")
    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert "size source" in proc.stderr
    assert _last_line(proc) == "RENDER_DONE rc=2"


@pytest.fixture(scope="module")
def two_renders(tmp_path_factory: pytest.TempPathFactory) -> list[tuple[subprocess.CompletedProcess, Path]]:
    if not GRADLE:
        pytest.skip("DE4SDV_GRADLE is not set: the render runs on the test host only")
    worktree = Path(subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--show-toplevel"], capture_output=True,
                                   text=True, check=True).stdout.strip())
    runs = []
    for n in (1, 2):
        out = tmp_path_factory.mktemp(f"render{n}") / "out"
        runs.append((_render(worktree, out, "800x720", "fixture",
                             DE4SDV_RENDER_WORK=str(tmp_path_factory.mktemp(f"work{n}"))), out))
    return runs


def test_renders_the_fixture_cases_with_manifests(two_renders) -> None:
    proc, out = two_renders[0]
    assert proc.returncode == 0 and _last_line(proc) == "RENDER_DONE rc=0", proc.stdout[-4000:] + proc.stderr[-4000:]
    index_path = out / "index.json"
    assert index_path.is_file(), "no index.json written"
    index = json.loads(index_path.read_text())
    head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    assert index["codeCommit"] == head and index["treeClean"] is True
    assert [e["caseId"] for e in index["images"]] == FIXTURE_CASES
    for entry in index["images"]:
        png = out / entry["image"]
        assert png.is_file(), f"no image: {png}"
        m = json.loads((out / entry["manifest"]).read_text())
        assert m["imageSha256"] == hashlib.sha256(png.read_bytes()).hexdigest()
        assert m["sceneArea"]["widthPx"] == 800 and m["sceneArea"]["heightPx"] == 720
        assert m["sceneArea"]["rectInPng"] == [0, 0, 800, 720]
        assert m["sceneArea"]["sizeSource"].startswith("placeholder: the middle of the renderer's demo plane")
        assert m["tools"]["robolectric"] == "4.18.1" and m["tools"]["gradle"] == "9.9.2"
        assert m["tools"]["androidRuntimeArtifact"]["sha256"] == ANDROID_ALL_SHA256
        assert (m["tools"]["sdkLevel"], m["tools"]["graphicsMode"]) == (35, "NATIVE")
        assert m["tools"]["jdk"]["version"].startswith("21.")
        for words in CAPTION_WORDS:
            assert words in m["caption"]["line1"], f"caption line one lacks {words!r}"
        assert head[:8] in m["caption"]["line2"]
        assert (m["inputFile"], m["sceneId"], m["sceneLook"]) == (None, None, None)


def test_two_renders_of_one_commit_are_byte_equal(two_renders) -> None:
    hashes = []
    for proc, out in two_renders:
        assert proc.returncode == 0, proc.stdout[-3000:] + proc.stderr[-3000:]
        hashes.append({p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob("*.png"))})
    print("RENDER_HASHES", json.dumps(hashes))
    assert hashes[0] and hashes[0] == hashes[1], f"the two renders differ: {hashes}"
