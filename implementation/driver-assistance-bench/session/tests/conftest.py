"""Pytest session fixture for the persistent fake_gcloud Unix-socket daemon.

Tests never import this file by name (test_bench_collection.py enforces that);
shared helpers live in fake_gcloud_daemon.py.
"""

from __future__ import annotations

import os
from pathlib import Path
import sys

import pytest

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import fake_gcloud_daemon  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _fake_gcloud_daemon_session():
    daemon = fake_gcloud_daemon.start_daemon()
    prev_bin = os.environ.get("FAKE_GCLOUD_BIN")
    if daemon is not None:
        fake_gcloud_daemon.set_active_client(daemon.client_bin)
        os.environ["FAKE_GCLOUD_BIN"] = str(daemon.client_bin)
    try:
        yield daemon
    finally:
        fake_gcloud_daemon.set_active_client(None)
        if prev_bin is None:
            os.environ.pop("FAKE_GCLOUD_BIN", None)
        else:
            os.environ["FAKE_GCLOUD_BIN"] = prev_bin
        if daemon is not None:
            daemon.stop()
