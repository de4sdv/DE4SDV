"""End-to-end test of the scene render cases: render_scenes.sh renders the case set `stand-in`, every scene of the
stand-in scene file in each look (the chase look in both palettes), and the case set `replay`, every scene of both
replay scene files in the same way. Each manifest names its own scene file, that file's SHA-256 at the commit, the
scene id, the look and the chase look's palette. The render needs
DE4SDV_GRADLE and runs on the test host only; without it the tests skip and say so.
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
STAND_IN = "implementation/hmi-display-bench/scene-stand-in/scenes/first-look-stand-in.json"
# The start settings of each scene's cases, as the case ids name them: the look, and the chase look's palette.
SETTINGS = ["plan", "road", "strip", "chase-dark", "chase-light"]
# The stand-in caption of the lane plan, verbatim.
STAND_IN_LINE_1 = ("Stand-in scene, not the car's display. A scripted scene in the display's own form, drawn by the "
                   "scene drawing app's view on a test host. No vehicle speed, no warning, no timing meaning.")
REPLAY_FILES = ["implementation/hmi-display-bench/scene-replay/scenes/replay-20261119-score-run1.json",
                "implementation/hmi-display-bench/scene-replay/scenes/replay-20261119-score-calib-steer.json"]
# The replay caption of the lane plan, verbatim.
REPLAY_LINE_1 = ("Replay of a recorded run, not the car's display. A scene made from the driving candidate's own "
                 "recording of a bench run of 2026-11-19, drawn by the scene drawing app's view on a test host. No "
                 "vehicle speed, no warning, no timing meaning.")


def _split(case_id: str) -> tuple[str, str, str | None]:
    """The scene id, the look and the palette (or None) of a case id."""
    for settings in SETTINGS:
        if case_id.endswith("-" + settings):
            look, _, palette = settings.partition("-")
            return case_id[:-len(settings) - 1], look, palette or None
    raise AssertionError(f"a case id with no known settings: {case_id}")


def _line2(scene: str, look: str, palette: str | None, head: str, file: str, sha: str) -> str:
    shown = f"  palette {palette}" if palette else ""
    return f"scene {scene}  look {look}{shown}  code {head[:8]}  input {file} sha256 {sha[:8]}"


def _git(*args: str) -> bytes:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, check=True).stdout


def _render(tmp_path_factory: pytest.TempPathFactory, case_set: str) -> tuple[subprocess.CompletedProcess, Path]:
    if not GRADLE:
        pytest.skip("DE4SDV_GRADLE is not set: the render runs on the test host only")
    worktree = Path(_git("rev-parse", "--show-toplevel").decode().strip())
    out = tmp_path_factory.mktemp("scene-render") / "out"
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env["DE4SDV_RENDER_WORK"] = str(tmp_path_factory.mktemp("scene-work"))
    proc = subprocess.run(["bash", str(SCRIPT), str(worktree), str(out), "800x720", case_set], env=env,
                          capture_output=True, text=True, timeout=1800)
    return proc, out


@pytest.fixture(scope="module")
def stand_in_render(tmp_path_factory: pytest.TempPathFactory) -> tuple[subprocess.CompletedProcess, Path]:
    return _render(tmp_path_factory, "stand-in")


@pytest.fixture(scope="module")
def replay_render(tmp_path_factory: pytest.TempPathFactory) -> tuple[subprocess.CompletedProcess, Path]:
    return _render(tmp_path_factory, "replay")


def test_each_scene_manifest_names_the_scene_file_its_hash_at_the_commit_the_scene_and_the_look(
        stand_in_render) -> None:
    proc, out = stand_in_render
    last = proc.stdout.strip().splitlines()[-1:] or [""]
    assert proc.returncode == 0 and last[0] == "RENDER_DONE rc=0", (
        f"the stand-in render failed (rc={proc.returncode}):\n{proc.stdout[-4000:]}\n{proc.stderr[-4000:]}")
    index_path = out / "index.json"
    assert index_path.is_file(), "the render wrote no index.json"
    index = json.loads(index_path.read_text())
    head = _git("rev-parse", "HEAD").decode().strip()
    committed = _git("show", f"{head}:{STAND_IN}")
    file_sha = hashlib.sha256(committed).hexdigest()
    scenes = [s["sceneId"] for s in json.loads(committed)["scenes"]]
    expected = sorted(f"{scene}-{settings}" for scene in scenes for settings in SETTINGS)
    assert [e["caseId"] for e in index["images"]] == expected
    assert index["codeCommit"] == head and index["treeClean"] is True
    hashes = {}
    for entry in index["images"]:
        png = out / entry["image"]
        assert png.is_file(), f"no image: {png}"
        manifest = json.loads((out / entry["manifest"]).read_text())
        scene, look, palette = _split(entry["caseId"])
        assert manifest["inputFile"] == STAND_IN, entry["caseId"]
        assert manifest["inputFileSha256"] == file_sha, entry["caseId"]
        assert "scenePalette" in manifest, f"{entry['caseId']}: the manifest names no scenePalette"
        assert (manifest["sceneId"], manifest["sceneLook"], manifest["scenePalette"]) == (scene, look, palette)
        assert manifest["imageSha256"] == hashlib.sha256(png.read_bytes()).hexdigest()
        assert manifest["caption"]["line1"] == STAND_IN_LINE_1
        assert manifest["caption"]["line2"] == _line2(scene, look, palette, head, "first-look-stand-in.json",
                                                      file_sha)
        assert manifest["sceneArea"]["rectInPng"] == [0, 0, 800, 720]
        hashes[entry["image"]] = manifest["imageSha256"]
    print("SCENE_E2E", json.dumps(hashes, sort_keys=True))


def test_each_replay_manifest_names_its_own_scene_file_its_hash_at_the_commit_the_scene_and_the_look(
        replay_render) -> None:
    proc, out = replay_render
    last = proc.stdout.strip().splitlines()[-1:] or [""]
    assert proc.returncode == 0 and last[0] == "RENDER_DONE rc=0", (
        f"the replay render failed (rc={proc.returncode}):\n{proc.stdout[-4000:]}\n{proc.stderr[-4000:]}")
    index_path = out / "index.json"
    assert index_path.is_file(), "the render wrote no index.json"
    index = json.loads(index_path.read_text())
    head = _git("rev-parse", "HEAD").decode().strip()
    file_of, sha_of = {}, {}
    for path in REPLAY_FILES:
        committed = _git("show", f"{head}:{path}")
        sha_of[path] = hashlib.sha256(committed).hexdigest()
        for scene in json.loads(committed)["scenes"]:
            assert scene["sceneId"] not in file_of, f"scene id in both replay files: {scene['sceneId']}"
            file_of[scene["sceneId"]] = path
    assert sorted(file_of) == ["score-calib-steer-frame2", "score-calib-steer-frame275", "score-run1-frame2"]
    expected = sorted(f"{scene}-{settings}" for scene in file_of for settings in SETTINGS)
    assert [e["caseId"] for e in index["images"]] == expected
    assert index["codeCommit"] == head and index["treeClean"] is True
    hashes = {}
    for entry in index["images"]:
        png = out / entry["image"]
        assert png.is_file(), f"no image: {png}"
        manifest = json.loads((out / entry["manifest"]).read_text())
        scene, look, palette = _split(entry["caseId"])
        path = file_of[scene]
        assert manifest["inputFile"] == path, entry["caseId"]
        assert manifest["inputFileSha256"] == sha_of[path], entry["caseId"]
        assert "scenePalette" in manifest, f"{entry['caseId']}: the manifest names no scenePalette"
        assert (manifest["sceneId"], manifest["sceneLook"], manifest["scenePalette"]) == (scene, look, palette)
        assert manifest["imageSha256"] == hashlib.sha256(png.read_bytes()).hexdigest()
        assert manifest["caption"]["line1"] == REPLAY_LINE_1
        assert manifest["caption"]["line2"] == _line2(scene, look, palette, head, Path(path).name, sha_of[path])
        assert manifest["sceneArea"]["rectInPng"] == [0, 0, 800, 720]
        hashes[entry["image"]] = manifest["imageSha256"]
    print("REPLAY_E2E", json.dumps(hashes, sort_keys=True))
