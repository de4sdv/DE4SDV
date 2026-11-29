"""Unit and parity tests for the persistent fake_gcloud Unix-socket daemon."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import signal
import subprocess
import time

import pytest

from fake_gcloud_daemon import FAKE_GCLOUD_PY, get_fake_gcloud, start_daemon

G4 = "de4sdv-probe-g4-carla"
PROJECT = "de4sdv-carla-d19a"


def _run_gcloud(bin_path: Path, fake_dir: Path, args: list[str], **extra: str) -> subprocess.CompletedProcess:
    fake_dir.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith("FAKE_")}
    env["FAKE_DIR"] = str(fake_dir)
    env.update(extra)
    return subprocess.run([str(bin_path), *args], env=env, capture_output=True)


def test_daemon_matches_standalone_fake_gcloud_output_and_state(tmp_path: Path) -> None:
    client = get_fake_gcloud()
    assert client != FAKE_GCLOUD_PY, "expected compiled fake_gcloud_client under active daemon"
    assert "fake_gcloud" in client.name

    calls = [
        ["--project", PROJECT, "compute", "instances", "describe", G4, "--format=value(status)"],
        ["--project", PROJECT, "compute", "instances", "start", G4, "--zone", "europe-west4-a"],
        ["--project", PROJECT, "compute", "instances", "describe", G4, "--format=value(status)"],
        ["--project", PROJECT, "compute", "ssh", G4, "--command", "true"],
        ["--project", PROJECT, "compute", "instances", "stop", G4, "--zone", "europe-west4-a"],
        ["--project", PROJECT, "compute", "instances", "delete", G4],
    ]
    dir_standalone = tmp_path / "standalone"
    dir_daemon = tmp_path / "daemon"
    for args in calls:
        r_py = _run_gcloud(FAKE_GCLOUD_PY, dir_standalone, args)
        r_c = _run_gcloud(client, dir_daemon, args)
        assert r_c.returncode == r_py.returncode, args
        assert r_c.stdout == r_py.stdout, args
        assert r_c.stderr == r_py.stderr, args

    st_py = json.loads((dir_standalone / "state.json").read_text())
    st_c = json.loads((dir_daemon / "state.json").read_text())
    assert st_c == st_py

    log_py = [json.loads(line)[1:] for line in (dir_standalone / "calls.log").read_text().splitlines()]
    log_c = [json.loads(line)[1:] for line in (dir_daemon / "calls.log").read_text().splitlines()]
    assert log_c == log_py


def test_daemon_transfers_binary_dd_stream_exact_bytes(tmp_path: Path) -> None:
    client = get_fake_gcloud()
    remote = tmp_path / "remote"
    (remote / "out").mkdir(parents=True)
    payload = bytes(range(256)) * 5000 + b"\x00\xff\x0a\x0d" * 100
    (remote / "out" / "video.bin").write_bytes(payload)

    fake_dir = tmp_path / "fake"
    res = _run_gcloud(
        client,
        fake_dir,
        [
            "--project", PROJECT, "compute", "ssh", G4, "--ssh-flag=-T",
            "--command", "dd if=$HOME/da-kit/T/out/video.bin bs=1M skip=0 count=2 status=none",
        ],
        FAKE_INIT=f"{G4}:RUNNING",
        FAKE_REMOTE_FILES=str(remote),
    )
    assert res.returncode == 0, res.stderr
    assert res.stdout == payload
    assert res.stderr == b""


def test_daemon_unblocks_promptly_when_sleeping_client_is_killed(tmp_path: Path) -> None:
    with start_daemon() as daemon:
        assert daemon is not None
        fake_dir = tmp_path / "fake"
        fake_dir.mkdir()
        env = {k: v for k, v in os.environ.items() if not k.startswith("FAKE_")}
        env.update(
            FAKE_DIR=str(fake_dir),
            FAKE_INIT=f"{G4}:RUNNING",
            FAKE_HANG_STEP="slow_step:30",
        )
        proc = subprocess.Popen(
            [
                str(daemon.client_bin),
                "--project", PROJECT, "compute", "ssh", G4,
                "--command", "bash $HOME/da-kit/T/bench/session/remote/host_step.sh run slow_step",
            ],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and not (fake_dir / "calls.log").exists():
            time.sleep(0.02)
        assert (fake_dir / "calls.log").exists()
        proc.send_signal(signal.SIGTERM)
        proc.wait(timeout=5)
        assert proc.returncode == -signal.SIGTERM
        # Subsequent call on the same daemon answers immediately (no leaked 30s lock/sleep).
        t0 = time.monotonic()
        probe = _run_gcloud(
            daemon.client_bin,
            fake_dir,
            ["--project", PROJECT, "compute", "instances", "describe", G4, "--format=value(status)"],
            FAKE_INIT=f"{G4}:RUNNING",
        )
        assert probe.returncode == 0
        assert probe.stdout == b"RUNNING\n"
        assert time.monotonic() - t0 < 2.0


def test_daemon_handles_concurrent_clients_without_corrupting_logs(tmp_path: Path) -> None:
    client = get_fake_gcloud()
    fake_dir = tmp_path / "fake"
    fake_dir.mkdir()

    def _one(idx: int) -> int:
        res = _run_gcloud(
            client,
            fake_dir,
            ["--project", PROJECT, "compute", "instances", "describe", G4, f"--format=value(status)"],
        )
        assert res.stdout == b"TERMINATED\n"
        return res.returncode

    with ThreadPoolExecutor(max_workers=8) as pool:
        rcs = list(pool.map(_one, range(24)))
    assert rcs == [0] * 24
    lines = (fake_dir / "calls.log").read_text().splitlines()
    assert len(lines) == 24
    parsed = [json.loads(line) for line in lines]
    assert all(len(row) == 8 for row in parsed)


def test_client_falls_back_to_standalone_python_when_socket_is_unavailable(tmp_path: Path) -> None:
    client = get_fake_gcloud()
    fake_dir = tmp_path / "fake"
    res = _run_gcloud(
        client,
        fake_dir,
        ["--project", PROJECT, "compute", "instances", "describe", G4, "--format=value(status)"],
        GCLOUD_DAEMON_SOCK=str(tmp_path / "no-such-socket"),
    )
    assert res.returncode == 0, res.stderr
    assert res.stdout == b"TERMINATED\n"
