"""Tests of host_render_manifest.py: one manifest JSON per rendered PNG and an index.json, from the run's facts.

The tool versions are read from real outputs captured on the test host (tests/fixtures): `java -version` of Temurin
21.0.13+9, `gradle --version` of Gradle 9.9.2 (its first run, with the welcome text, and a later one), and
/etc/os-release of Ubuntu 24.04 (its one URL line for problem reports left out under the
repository's word rules). A scratch git repository stands in for the worktree.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
TOOL = HERE.parent / "host_render_manifest.py"
FIXTURES = HERE / "fixtures"
SIZE_SOURCE = "placeholder: a size source for the test"
GIT_ENV = {"GIT_AUTHOR_NAME": "probe", "GIT_AUTHOR_EMAIL": "probe@invalid", "GIT_COMMITTER_NAME": "probe",
           "GIT_COMMITTER_EMAIL": "probe@invalid", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}


def _module():
    assert TOOL.is_file(), f"the manifest tool is missing: {TOOL}"
    spec = importlib.util.spec_from_file_location("host_render_manifest_under_test", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _git(repo: Path, *args: str) -> str:
    env = {**os.environ, **GIT_ENV}
    return subprocess.run(["git", "-C", str(repo), *args], env=env, check=True, capture_output=True,
                          text=True).stdout.strip()


def _record(case_id: str, input_file: str | None) -> dict:
    return {
        "caseId": case_id,
        "image": f"{case_id}.png",
        "sceneArea": {"widthPx": 800, "heightPx": 720, "rectInPng": [0, 0, 800, 720]},
        "caption": {"line1": f"Stand-in line one of {case_id}", "line2": f"case {case_id}  code 00000000"},
        "inputFile": input_file,
        "sceneId": None,
        "sceneLook": None,
        "scenePalette": None,
        "sdkLevel": 35,
        "graphicsMode": "NATIVE",
        "renderedAtUtc": "2026-11-27T18:00:00Z",
    }


@pytest.fixture
def run(tmp_path: Path) -> dict:
    """A committed repo with one input file, a render dir with two images and their render records."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "scenes").mkdir()
    (repo / "scenes" / "input.json").write_text('{"committed": true}\n')
    _git(repo, "add", "scenes/input.json")
    _git(repo, "commit", "-q", "-m", "input")
    commit = _git(repo, "rev-parse", "HEAD")
    out = tmp_path / "out"
    out.mkdir()
    for case_id, input_file in (("case-a", "scenes/input.json"), ("case-b", None)):
        (out / f"{case_id}.png").write_bytes(b"\x89PNG\r\n\x1a\n" + case_id.encode())
        (out / f"{case_id}.render.json").write_text(json.dumps(_record(case_id, input_file)))
    jar = tmp_path / "android-all-instrumented-15-robolectric-14663667-2-i7.jar"
    jar.write_bytes(b"stand-in jar bytes")
    tools = tmp_path / "render-tools.json"
    tools.write_text(json.dumps({"robolectric": "4.18.1", "androidRuntimeArtifact": {
        "coordinates": "org.robolectric:android-all-instrumented:15-robolectric-14663667-2-i7", "file": str(jar)}}))
    return {"repo": repo, "commit": commit, "out": out, "tools": tools, "jar": jar}


def _argv(run: dict, *extra: str) -> list[str]:
    return ["--repo", str(run["repo"]), "--commit", run["commit"], "--render-dir", str(run["out"]),
            "--tools-json", str(run["tools"]), "--java-version", str(FIXTURES / "java-version-temurin-21.txt"),
            "--gradle-version", str(FIXTURES / "gradle-version-9.9.2.txt"),
            "--os-release", str(FIXTURES / "os-release-ubuntu-24.04.txt"), "--kernel", "Linux 7.0.0-1018-gcp",
            "--host", "de4sdv-test-x86", "--size-source", SIZE_SOURCE, *extra]


def _manifest(run: dict, case_id: str) -> dict:
    path = run["out"] / f"{case_id}.manifest.json"
    assert path.is_file(), f"no manifest written: {path}"
    return json.loads(path.read_text())


def test_parses_the_real_java_version_output() -> None:
    jdk = _module().parse_java_version((FIXTURES / "java-version-temurin-21.txt").read_text())
    runtime = "OpenJDK Runtime Environment Temurin-21.0.13+9 (build 21.0.13+9-LTS)"
    assert jdk == {"version": "21.0.13", "runtime": runtime}


@pytest.mark.parametrize("sample", ["gradle-version-9.9.2.txt", "gradle-version-9.9.2-first-run.txt"])
def test_parses_the_real_gradle_version_output(sample: str) -> None:
    assert _module().parse_gradle_version((FIXTURES / sample).read_text()) == "9.9.2"


def test_parses_the_real_os_release() -> None:
    assert _module().parse_os_release((FIXTURES / "os-release-ubuntu-24.04.txt").read_text()) == "Ubuntu 24.04.5 LTS"


def test_os_release_parser_ignores_unknown_keys() -> None:
    sample = (FIXTURES / "os-release-ubuntu-24.04.txt").read_text()
    unknown = 'DE4SDV_UNKNOWN_KEY="a key that os-release does not define"\n'
    assert "DE4SDV_UNKNOWN_KEY" not in sample, "the real sample must not hold the stand-in key"
    assert _module().parse_os_release(unknown + sample + unknown) == "Ubuntu 24.04.5 LTS"


def test_refuses_version_text_it_does_not_recognise() -> None:
    module = _module()
    with pytest.raises(ValueError):
        module.parse_java_version("Welcome to Gradle 9.9.2!\n")
    with pytest.raises(ValueError):
        module.parse_gradle_version("Welcome to Gradle 9.9.2!\n")


def test_writes_every_field_of_the_manifest(run: dict) -> None:
    assert _module().main(_argv(run)) == 0
    m = _manifest(run, "case-a")
    assert set(m) == {"image", "imageSha256", "caseId", "codeCommit", "treeClean", "inputFile", "inputFileSha256",
                      "sceneId", "sceneLook", "scenePalette", "sceneArea", "caption", "tools", "renderedAtUtc",
                      "host"}
    assert set(m["sceneArea"]) == {"widthPx", "heightPx", "rectInPng", "sizeSource"}
    assert set(m["caption"]) == {"line1", "line2"}
    assert set(m["tools"]) == {"jdk", "gradle", "robolectric", "androidRuntimeArtifact", "sdkLevel", "graphicsMode",
                               "os", "kernel"}
    assert m["codeCommit"] == run["commit"] and len(m["codeCommit"]) == 40
    assert m["treeClean"] is True
    assert m["imageSha256"] == hashlib.sha256((run["out"] / "case-a.png").read_bytes()).hexdigest()
    assert m["sceneArea"]["sizeSource"] == SIZE_SOURCE
    assert m["tools"]["gradle"] == "9.9.2"
    assert m["tools"]["jdk"]["version"] == "21.0.13"
    assert m["tools"]["robolectric"] == "4.18.1"
    assert m["tools"]["androidRuntimeArtifact"] == {
        "coordinates": "org.robolectric:android-all-instrumented:15-robolectric-14663667-2-i7",
        "sha256": hashlib.sha256(run["jar"].read_bytes()).hexdigest()}
    assert (m["tools"]["sdkLevel"], m["tools"]["graphicsMode"]) == (35, "NATIVE")
    assert (m["tools"]["os"], m["tools"]["kernel"]) == ("Ubuntu 24.04.5 LTS", "Linux 7.0.0-1018-gcp")
    assert (m["host"], m["renderedAtUtc"]) == ("de4sdv-test-x86", "2026-11-27T18:00:00Z")


def test_fixture_cases_have_no_input_file(run: dict) -> None:
    assert _module().main(_argv(run)) == 0
    m = _manifest(run, "case-b")
    assert (m["inputFile"], m["inputFileSha256"], m["sceneId"], m["sceneLook"]) == (None, None, None, None)
    assert "scenePalette" in m, "the manifest names no scenePalette"
    assert m["scenePalette"] is None


def test_the_manifest_names_the_scene_palette_of_its_render_record(run: dict) -> None:
    record_path = run["out"] / "case-a.render.json"
    record = json.loads(record_path.read_text())
    record.update(sceneId="own-lane-near", sceneLook="chase", scenePalette="light")
    record_path.write_text(json.dumps(record))
    assert _module().main(_argv(run)) == 0
    m = _manifest(run, "case-a")
    assert "scenePalette" in m, "the manifest names no scenePalette"
    assert (m["sceneLook"], m["scenePalette"]) == ("chase", "light")


def test_caption_lines_equal_the_render_record(run: dict) -> None:
    assert _module().main(_argv(run)) == 0
    record = json.loads((run["out"] / "case-a.render.json").read_text())
    assert _manifest(run, "case-a")["caption"] == record["caption"]


def test_index_lists_every_manifest(run: dict) -> None:
    assert _module().main(_argv(run)) == 0
    index_path = run["out"] / "index.json"
    assert index_path.is_file(), "no index.json written"
    index = json.loads(index_path.read_text())
    assert index["codeCommit"] == run["commit"]
    assert [(e["caseId"], e["image"], e["manifest"]) for e in index["images"]] == [
        ("case-a", "case-a.png", "case-a.manifest.json"), ("case-b", "case-b.png", "case-b.manifest.json")]
    for entry in index["images"]:
        assert entry["imageSha256"] == hashlib.sha256((run["out"] / entry["image"]).read_bytes()).hexdigest()


def test_refuses_a_dirty_tree_without_allow_dirty(run: dict, capsys: pytest.CaptureFixture[str]) -> None:
    (run["repo"] / "stray.txt").write_text("not committed\n")
    assert _module().main(_argv(run)) == 2
    assert "not clean" in capsys.readouterr().err
    assert not list(run["out"].glob("*.manifest.json")), "a manifest was written for a dirty tree"
    assert not (run["out"] / "index.json").exists()


def test_allow_dirty_records_the_reason(run: dict) -> None:
    (run["repo"] / "stray.txt").write_text("not committed\n")
    assert _module().main(_argv(run, "--allow-dirty", "a probe of the tool")) == 0
    m = _manifest(run, "case-a")
    assert m["treeClean"] is False
    assert m["dirtyReason"] == "a probe of the tool"


def test_input_hash_is_taken_from_the_commit_not_the_working_file(run: dict) -> None:
    committed = (run["repo"] / "scenes" / "input.json").read_bytes()
    (run["repo"] / "scenes" / "input.json").write_text('{"committed": false}\n')
    assert _module().main(_argv(run, "--allow-dirty", "the working file differs on purpose")) == 0
    assert _manifest(run, "case-a")["inputFileSha256"] == hashlib.sha256(committed).hexdigest()


def test_refuses_a_commit_that_is_not_the_checked_out_head(run: dict, capsys: pytest.CaptureFixture[str]) -> None:
    argv = _argv(run)
    argv[argv.index("--commit") + 1] = "0" * 40
    assert _module().main(argv) == 2
    assert "HEAD" in capsys.readouterr().err


# An input outside the repository (the case set scene-file): for previews only, never a render of record.
PRODUCER = "a test producer of the outside scene file"
PREVIEW_NOTE = "an input outside the repository: for previews only, never a render of record"


@pytest.fixture
def outside(run: dict, tmp_path: Path) -> dict:
    """The run, plus case-c whose render record names a scene file outside the repository by its absolute path."""
    scene_file = tmp_path / "elsewhere" / "drive-sample.json"
    scene_file.parent.mkdir()
    scene_file.write_text('{"outside": true}\n')
    (run["out"] / "case-c.png").write_bytes(b"\x89PNG\r\n\x1a\ncase-c")
    (run["out"] / "case-c.render.json").write_text(json.dumps(_record("case-c", str(scene_file))))
    return {**run, "scene_file": scene_file}


def _main(argv: list[str]) -> object:
    """main()'s return code, or the exception it raised, so that a test fails at its own assertion."""
    try:
        return _module().main(argv)
    except SystemExit as error:  # argparse refuses an option it does not know
        return error.code
    except Exception as error:  # noqa: BLE001 - reported by the assertion that follows
        return f"raised {type(error).__name__}: {error}"


def test_an_outside_input_takes_the_sha256_of_its_bytes_and_names_its_producer(outside: dict) -> None:
    assert _main(_argv(outside, "--input-producer", PRODUCER)) == 0
    m = _manifest(outside, "case-c")
    assert m["inputFile"] == str(outside["scene_file"])
    assert m["inputFileSha256"] == hashlib.sha256(outside["scene_file"].read_bytes()).hexdigest()
    assert (m.get("inputCommitted"), m.get("inputProducer"), m.get("inputNote")) == (False, PRODUCER, PREVIEW_NOTE)


def test_the_index_carries_the_outside_input_fields(outside: dict) -> None:
    assert _main(_argv(outside, "--input-producer", PRODUCER)) == 0
    index = json.loads((outside["out"] / "index.json").read_text())
    [entry] = [e for e in index["images"] if e["caseId"] == "case-c"]
    sha = hashlib.sha256(outside["scene_file"].read_bytes()).hexdigest()
    assert {k: entry.get(k) for k in ("inputFile", "inputFileSha256", "inputCommitted", "inputProducer",
                                      "inputNote")} == {
        "inputFile": str(outside["scene_file"]), "inputFileSha256": sha, "inputCommitted": False,
        "inputProducer": PRODUCER, "inputNote": PREVIEW_NOTE}


def test_refuses_an_outside_input_without_a_producer(outside: dict, capsys: pytest.CaptureFixture[str]) -> None:
    assert _main(_argv(outside)) == 2
    assert "--input-producer" in capsys.readouterr().err
    assert not list(outside["out"].glob("*.manifest.json")), "a manifest was written without a producer"
    assert not (outside["out"] / "index.json").exists()


def test_refuses_an_absolute_input_path_inside_the_repository(run: dict,
                                                              capsys: pytest.CaptureFixture[str]) -> None:
    inside = run["repo"] / "scenes" / "input.json"
    (run["out"] / "case-c.png").write_bytes(b"\x89PNG\r\n\x1a\ncase-c")
    (run["out"] / "case-c.render.json").write_text(json.dumps(_record("case-c", str(inside))))
    assert _main(_argv(run, "--input-producer", PRODUCER)) == 2
    assert "inside the repository" in capsys.readouterr().err
    assert not list(run["out"].glob("*.manifest.json"))


def test_committed_inputs_are_unchanged_when_a_producer_is_given(run: dict) -> None:
    # A declared guard: a committed input keeps the manifest of before, with no outside-input field.
    assert _main(_argv(run, "--input-producer", PRODUCER)) == 0
    m = _manifest(run, "case-a")
    assert not {"inputCommitted", "inputProducer", "inputNote"} & set(m)
    assert m["inputFileSha256"] == hashlib.sha256((run["repo"] / "scenes" / "input.json").read_bytes()).hexdigest()
