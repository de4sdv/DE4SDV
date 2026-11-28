"""Tests of render_scenes.sh with an input outside the repository (the case set scene-file), for previews only.

DE4SDV_RENDER_SCENE_FILE names the scene file by an absolute path, DE4SDV_RENDER_INPUT_PRODUCER what made it, and
DE4SDV_RENDER_LOOKS the looks to render (a comma list of sceneLook settings). The refusals run anywhere (a scratch
git repository stands in for the worktree); the render needs DE4SDV_GRADLE and runs on the test host only.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCRIPT = ROOT / "scripts" / "render_scenes.sh"
GRADLE = os.environ.get("DE4SDV_GRADLE")
GIT_ENV = {"GIT_AUTHOR_NAME": "probe", "GIT_AUTHOR_EMAIL": "probe@invalid", "GIT_COMMITTER_NAME": "probe",
           "GIT_COMMITTER_EMAIL": "probe@invalid", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
CALIB_STEER = "implementation/hmi-display-bench/scene-replay/scenes/replay-20261119-score-calib-steer.json"
PRODUCER = "a test copy of the committed calib_steer replay scene file"
PREVIEW_NOTE = "an input outside the repository: for previews only, never a render of record"
REPLAY_LINE_1 = ("Replay of a recorded run, not the car's display. A scene made from the driving candidate's own "
                 "recording of a bench run of 2026-11-19, drawn by the scene drawing app's view on a test host. No "
                 "vehicle speed, no warning, no timing meaning.")


def _run(worktree: Path, out: Path, case_set: str, **extra_env: str) -> subprocess.CompletedProcess:
    assert SCRIPT.is_file(), f"the render script is missing: {SCRIPT}"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "DE4SDV_RENDER_"))}
    env.update(extra_env)
    return subprocess.run(["bash", str(SCRIPT), str(worktree), str(out), "800x720", case_set], env=env,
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


@pytest.fixture
def outside_file(tmp_path: Path) -> Path:
    path = tmp_path / "elsewhere" / "drive-sample.json"
    path.parent.mkdir()
    shutil.copyfile(Path(_toplevel()) / CALIB_STEER, path)
    return path


def _toplevel() -> str:
    return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                          check=True).stdout.strip()


def test_refuses_an_outside_scene_file_without_a_producer(scratch_repo: Path, outside_file: Path,
                                                         tmp_path: Path) -> None:
    proc = _run(scratch_repo, tmp_path / "out", "scene-file", DE4SDV_GRADLE="/nonexistent/gradle",
                DE4SDV_RENDER_SCENE_FILE=str(outside_file))
    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert "DE4SDV_RENDER_INPUT_PRODUCER" in proc.stderr, proc.stderr
    assert _last_line(proc) == "RENDER_DONE rc=2"


def test_refuses_a_scene_file_that_is_not_an_absolute_path_to_a_file(scratch_repo: Path, tmp_path: Path) -> None:
    for value in ("drive-sample.json", str(tmp_path / "no-such-file.json")):
        proc = _run(scratch_repo, tmp_path / "out", "scene-file", DE4SDV_GRADLE="/nonexistent/gradle",
                    DE4SDV_RENDER_SCENE_FILE=value, DE4SDV_RENDER_INPUT_PRODUCER=PRODUCER)
        assert proc.returncode == 2, proc.stdout + proc.stderr
        assert "DE4SDV_RENDER_SCENE_FILE" in proc.stderr, value + ": " + proc.stderr
        assert _last_line(proc) == "RENDER_DONE rc=2"


def test_still_refuses_a_dirty_worktree_with_an_outside_input(scratch_repo: Path, outside_file: Path,
                                                             tmp_path: Path) -> None:
    # A declared guard: the clean-tree check stays for a run with an outside input.
    (scratch_repo / "stray.txt").write_text("not committed\n")
    proc = _run(scratch_repo, tmp_path / "out", "scene-file", DE4SDV_RENDER_SCENE_FILE=str(outside_file),
                DE4SDV_RENDER_INPUT_PRODUCER=PRODUCER)
    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert "not clean" in proc.stderr


def test_renders_the_outside_scene_file_in_the_named_look_with_preview_manifests(outside_file: Path,
                                                                                 tmp_path: Path) -> None:
    if not GRADLE:
        pytest.skip("DE4SDV_GRADLE is not set: the render runs on the test host only")
    out = tmp_path / "render" / "out"
    proc = _run(Path(_toplevel()), out, "scene-file", DE4SDV_GRADLE=GRADLE,
                DE4SDV_RENDER_WORK=str(tmp_path / "work"), DE4SDV_RENDER_SCENE_FILE=str(outside_file),
                DE4SDV_RENDER_INPUT_PRODUCER=PRODUCER, DE4SDV_RENDER_LOOKS="road",
                **{k: os.environ[k] for k in ("DE4SDV_JDK", "DE4SDV_GRADLE_OFFLINE") if k in os.environ})
    assert proc.returncode == 0 and _last_line(proc) == "RENDER_DONE rc=0", (
        f"the render failed (rc={proc.returncode}):\n{proc.stdout[-4000:]}\n{proc.stderr[-4000:]}")
    index_path = out / "index.json"
    assert index_path.is_file(), "the render wrote no index.json"
    index = json.loads(index_path.read_text())
    sha = hashlib.sha256(outside_file.read_bytes()).hexdigest()
    head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True,
                          check=True).stdout.strip()
    assert [e["caseId"] for e in index["images"]] == ["score-calib-steer-frame2-road",
                                                      "score-calib-steer-frame275-road"]
    assert index["codeCommit"] == head and index["treeClean"] is True
    fields = {"inputFile": str(outside_file), "inputFileSha256": sha, "inputCommitted": False,
              "inputProducer": PRODUCER, "inputNote": PREVIEW_NOTE}
    hashes = {}
    for entry in index["images"]:
        assert {k: entry.get(k) for k in fields} == fields, entry["caseId"]
        manifest = json.loads((out / entry["manifest"]).read_text())
        assert {k: manifest.get(k) for k in fields} == fields, entry["caseId"]
        scene = entry["caseId"].rsplit("-", 1)[0]
        assert (manifest["sceneId"], manifest["sceneLook"]) == (scene, "road")
        assert manifest["caption"]["line1"] == REPLAY_LINE_1
        assert manifest["caption"]["line2"] == (f"scene {scene}  look road  code {head[:8]}  input "
                                                f"drive-sample.json sha256 {sha[:8]}")
        png = out / entry["image"]
        assert manifest["imageSha256"] == hashlib.sha256(png.read_bytes()).hexdigest()
        hashes[entry["image"]] = manifest["imageSha256"]
    print("INPUT_E2E", json.dumps(hashes, sort_keys=True))


def test_renders_the_outside_scene_file_in_the_named_chase_palette_only(outside_file: Path,
                                                                        tmp_path: Path) -> None:
    if not GRADLE:
        pytest.skip("DE4SDV_GRADLE is not set: the render runs on the test host only")
    out = tmp_path / "render" / "out"
    proc = _run(Path(_toplevel()), out, "scene-file", DE4SDV_GRADLE=GRADLE,
                DE4SDV_RENDER_WORK=str(tmp_path / "work"), DE4SDV_RENDER_SCENE_FILE=str(outside_file),
                DE4SDV_RENDER_INPUT_PRODUCER=PRODUCER, DE4SDV_RENDER_LOOKS="chase", DE4SDV_RENDER_PALETTES="dark",
                **{k: os.environ[k] for k in ("DE4SDV_JDK", "DE4SDV_GRADLE_OFFLINE") if k in os.environ})
    assert proc.returncode == 0 and _last_line(proc) == "RENDER_DONE rc=0", (
        f"the render failed (rc={proc.returncode}):\n{proc.stdout[-4000:]}\n{proc.stderr[-4000:]}")
    index = json.loads((out / "index.json").read_text())
    assert [e["caseId"] for e in index["images"]] == ["score-calib-steer-frame2-chase-dark",
                                                      "score-calib-steer-frame275-chase-dark"]
    for entry in index["images"]:
        manifest = json.loads((out / entry["manifest"]).read_text())
        assert (manifest["sceneLook"], manifest["scenePalette"]) == ("chase", "dark")
