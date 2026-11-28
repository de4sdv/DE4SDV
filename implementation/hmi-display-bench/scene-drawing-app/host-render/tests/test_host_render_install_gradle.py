"""Tests of scripts/install_gradle.sh, the pinned Gradle installer of the host render harness.

The installer runs on the test host only. These tests give it a fake download folder (a file:// URL)
and a scratch tools folder, so they need no network and no Gradle. They need bash, curl and unzip,
as the installer does, and skip when one is missing.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "scripts" / "install_gradle.sh"
VERSION = "9.9.2"

pytestmark = pytest.mark.skipif(
    any(shutil.which(tool) is None for tool in ("bash", "curl", "unzip")),
    reason="the installer needs bash, curl and unzip",
)


def _fake_distribution(folder: Path, version: str = VERSION) -> str:
    """Write gradle-<version>-bin.zip into folder and return its SHA-256."""
    folder.mkdir(parents=True, exist_ok=True)
    archive = folder / f"gradle-{version}-bin.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        launcher = zipfile.ZipInfo(f"gradle-{version}/bin/gradle")
        launcher.external_attr = 0o100755 << 16
        zf.writestr(launcher, f"#!/bin/sh\necho 'Gradle {version}'\n")
        zf.writestr(f"gradle-{version}/lib/placeholder.txt", "fake distribution\n")
    return hashlib.sha256(archive.read_bytes()).hexdigest()


def _snapshot(root: Path) -> dict[str, float]:
    return {str(p.relative_to(root)): p.stat().st_mtime for p in root.rglob("*")}


def _run(tmp: Path, version: str, sha256: str) -> subprocess.CompletedProcess[str]:
    assert SCRIPT.is_file(), f"the installer is missing: {SCRIPT}"
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(tmp / "home"),
        "DE4SDV_TOOLS_DIR": str(tmp / "tools"),
        "DE4SDV_GRADLE_BASE_URL": (tmp / "dist").as_uri(),
    }
    (tmp / "home").mkdir(exist_ok=True)
    return subprocess.run(["bash", str(SCRIPT), version, sha256], env=env, capture_output=True, text=True,
                          timeout=120)


def test_installs_the_distribution_whose_sha256_matches(tmp_path: Path) -> None:
    sha = _fake_distribution(tmp_path / "dist")
    proc = _run(tmp_path, VERSION, sha)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    launcher = tmp_path / "tools" / f"gradle-{VERSION}" / "bin" / "gradle"
    assert launcher.is_file(), "no launcher in the target folder"
    assert os.access(launcher, os.X_OK), "the launcher lost its execute bit"
    assert f"INSTALLED gradle-{VERSION}" in proc.stdout


def test_refuses_a_sha256_mismatch_and_leaves_no_target(tmp_path: Path) -> None:
    sha = _fake_distribution(tmp_path / "dist")
    wrong = ("0" if sha[0] != "0" else "1") + sha[1:]
    proc = _run(tmp_path, VERSION, wrong)
    assert proc.returncode == 3, proc.stdout + proc.stderr
    assert "SHA-256 mismatch" in proc.stderr
    assert not (tmp_path / "tools" / f"gradle-{VERSION}").exists(), "a refused download left a target folder"
    leftovers = sorted(p.name for p in (tmp_path / "tools").iterdir()) if (tmp_path / "tools").exists() else []
    assert leftovers == [], f"a refused download left files behind: {leftovers}"


def test_second_run_is_idempotent_and_downloads_nothing(tmp_path: Path) -> None:
    sha = _fake_distribution(tmp_path / "dist")
    first = _run(tmp_path, VERSION, sha)
    assert first.returncode == 0, first.stdout + first.stderr
    before = _snapshot(tmp_path / "tools")
    (tmp_path / "dist" / f"gradle-{VERSION}-bin.zip").unlink()
    second = _run(tmp_path, VERSION, sha)
    assert second.returncode == 0, second.stdout + second.stderr
    assert f"ALREADY gradle-{VERSION}" in second.stdout
    assert _snapshot(tmp_path / "tools") == before, "a second run changed the installed tree"


def test_refuses_an_install_made_from_another_sha256(tmp_path: Path) -> None:
    sha = _fake_distribution(tmp_path / "dist")
    assert _run(tmp_path, VERSION, sha).returncode == 0
    other = ("0" if sha[0] != "0" else "1") + sha[1:]
    proc = _run(tmp_path, VERSION, other)
    assert proc.returncode == 3, proc.stdout + proc.stderr
    assert "installed from another SHA-256" in proc.stderr


def test_writes_nothing_outside_its_target(tmp_path: Path) -> None:
    sha = _fake_distribution(tmp_path / "dist")
    (tmp_path / "tools").mkdir()
    (tmp_path / "home").mkdir()
    before = _snapshot(tmp_path)
    assert _run(tmp_path, VERSION, sha).returncode == 0
    after = _snapshot(tmp_path)
    target = f"tools{os.sep}gradle-{VERSION}"
    new_or_changed = sorted(k for k in after if after[k] != before.get(k))
    outside = [k for k in new_or_changed if k != "tools" and not k.startswith(target)]
    assert outside == [], f"the installer wrote outside its target: {outside}"


@pytest.mark.parametrize("version", ["../9.9.2", "9.9.2/..", "latest", ""])
def test_refuses_a_version_that_is_not_dotted_digits(tmp_path: Path, version: str) -> None:
    sha = _fake_distribution(tmp_path / "dist")
    proc = _run(tmp_path, version, sha)
    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert "usage" in proc.stderr.lower()
    assert not (tmp_path / "tools").exists() or list((tmp_path / "tools").iterdir()) == []


def test_refuses_a_sha256_that_is_not_64_hex_digits(tmp_path: Path) -> None:
    _fake_distribution(tmp_path / "dist")
    proc = _run(tmp_path, VERSION, "abc")
    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert "usage" in proc.stderr.lower()
