"""Tests for scripts/check_public_hygiene.py."""

from __future__ import annotations

from pathlib import Path
import subprocess

import pytest

from scripts import check_public_hygiene as hygiene


def _synthetic_hosts_env(overrides: dict[str, str] | None = None, extra: str = "") -> str:
    defaults = {
        "GCLOUD_CONFIGURATION": "bench-gcp",
        "SIM_VM": "bench-sim-vm",
        "SIM_PROJECT": "bench-sim-project",
        "SIM_ZONE": "bench-zone-a",
        "SCORE_VM": "bench-score-vm",
        "SCORE_PROJECT": "bench-main-project",
        "SCORE_ZONE": "bench-zone-a",
        "GUEST_VM": "bench-guest-vm",
        "GUEST_PROJECT": "bench-main-project",
        "GUEST_ZONE": "bench-zone-a",
    }
    if overrides:
        defaults.update(overrides)
    lines = [f': "${{{k}:={v}}}"' for k, v in defaults.items()]
    if extra:
        lines.append(extra)
    return "\n".join(lines) + "\n"


def test_live_repository_passes_public_hygiene() -> None:
    assert hygiene.run_check_errors(hygiene.ROOT) == []


@pytest.mark.parametrize(
    ("rule_name", "payload"),
    [
        ("private-key", "-----BEGIN " + "OPENSSH PRIVATE KEY-----"),
        ("github-token", "token = " + "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2"),
        ("github-token", "token = " + "github_pat_" + "1234567890abcdefghij_xyz"),
        ("google-api-key", "key=" + "AIza" + "SyD" + "0123456789abcdef0123456789abcdef"),
        ("aws-access-key", "id=" + "AKIA" + "0123456789ABCDEF"),
        ("gcp-service-account-key", '{"private_' + 'key_id": "' + "a1b2c3d4e5" * 4 + '"}'),
        ("macos-home-path", "path=" + "/Users/" + "alice/repo"),
        ("windows-home-path", "path=" + "C:\\" + "Users\\alice\\repo"),
        ("tailscale-cgnat-ip", "ssh " + "100." + "75.12.34"),
    ],
)
def test_strict_rules_block_active_and_frozen_files(rule_name: str, payload: str) -> None:
    active_errors = hygiene.check_text("docs/example.md", payload)
    assert any(f"[{rule_name}]" in err for err in active_errors), active_errors
    frozen_rel = "implementation/driver-assistance-bench/evidence/s1-20261121T014447Z/notes.txt"
    frozen_errors = hygiene.check_text(frozen_rel, payload)
    assert any(f"[{rule_name}]" in err for err in frozen_errors), frozen_errors


@pytest.mark.parametrize(
    ("rule_name", "payload"),
    [
        ("gcp-uuid-project-id", "project=" + "project-" + "01234567-89ab-cdef-012"),
        ("gcp-hex-project-id", "project=" + "de4sdv-" + "carla-" + "a1b2"),
        ("gcp-probe-vm", "vm=" + "de4sdv-" + "probe-gpu-1"),
        ("gcp-bucket-uri", "uri=" + "gs://" + "de4sdv-assets-pkg/object.tar.gz"),
        (
            "gcp-bucket-uri",
            "https://storage.googleapis.com/storage/v1/b/" + "de4sdv-assets-pkg/o/obj",
        ),
        ("gcloud-config-name", "gcloud " + "--configuration=" + "de4sdv-ops"),
        ("gcloud-config-name", ': "${' + "GCLOUD_CONFIGURATION:=" + 'de4sdv-ops}"'),
        ("linux-operator-home", "cd " + "/home/" + "alice/worktrees"),
        ("operator-ssh-target", "ssh " + "alice" + "@10.250.0.3"),
        ("aosp-operator-fingerprint", "fingerprint=generic/x:17/ID/" + "eng." + "alice:eng/test-keys"),
    ],
)
def test_host_metadata_rules_block_active_files_but_allow_frozen_evidence(
    rule_name: str, payload: str
) -> None:
    active_errors = hygiene.check_text("implementation/driver-assistance-bench/README.md", payload)
    assert any(f"[{rule_name}]" in err for err in active_errors), active_errors
    frozen_rel = "implementation/driver-assistance-bench/evidence/s1-20261121T014447Z/records.json"
    assert hygiene.check_text(frozen_rel, payload) == []
    owner = "textual-notation-of-model/packages/shared-assets/verification/driver_assistance_verification_evidence.sysml"
    assert hygiene.check_text(owner, payload) == []
    for path in ("textual-notation-of-model/packages/features/driving/driver_assistance_verification_evidence.sysml",
                 "textual-notation-of-model/packages/shared-assets/verification/other.sysml"):
        assert any(f"[{rule_name}]" in err for err in hygiene.check_text(path, payload)), path


def test_generic_placeholders_are_allowed() -> None:
    clean_text = "\n".join(
        [
            "GCLOUD_CONFIGURATION:=bench-gcp",
            "SIM_VM:=bench-sim-vm",
            "SIM_PROJECT:=bench-sim-project",
            "cd $HOME/de4sdv-worktrees/p10-$C",
            "path=/home/bench/da-kit/out",
            "path=/home/user/workspace/demo",
            "ssh bench@10.250.0.3",
            "fingerprint=generic/sdv_core_cf:17/ID/eng.bench.20261117:eng/test-keys",
            "fingerprint=generic/sdv_core_cf:17/ID/eng.fake.20261117:eng/test-keys",
            "gs://<packages-bucket>/carla-1.0-14ac3b1a5/CARLA_UE5_Weekly_AdditionalMaps.tar.gz",
            "ip=192.0.2.10",
            "tailscale_doc=100.63.0.1",
        ]
    )
    assert hygiene.check_text("implementation/driver-assistance-bench/session/README.md", clean_text) == []


def test_hosts_env_checks_enforce_placeholders_and_ban_zones_and_ips(tmp_path: Path) -> None:
    hosts_path = tmp_path / hygiene.HOSTS_ENV_REL
    hosts_path.parent.mkdir(parents=True)

    hosts_path.write_text(_synthetic_hosts_env(), encoding="utf-8")
    assert hygiene.run_check_errors(tmp_path) == []

    hosts_path.write_text(_synthetic_hosts_env({"SIM_VM": "real-gpu-host"}), encoding="utf-8")
    errors = hygiene.run_check_errors(tmp_path)
    assert any("[hosts-env-placeholder]" in err and "SIM_VM" in err for err in errors), errors

    hosts_path.write_text(_synthetic_hosts_env({"SIM_ZONE": "us-central1-a"}), encoding="utf-8")
    errors = hygiene.run_check_errors(tmp_path)
    assert any("[hosts-env-zone]" in err for err in errors), errors

    hosts_path.write_text(_synthetic_hosts_env(extra="# host at 10.199.0.2"), encoding="utf-8")
    errors = hygiene.run_check_errors(tmp_path)
    assert any("[hosts-env-private-ip]" in err for err in errors), errors


def test_git_ls_files_only_checks_tracked_files(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    tracked = tmp_path / "tracked.md"
    tracked.write_text("clean content\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(tmp_path), "add", "tracked.md"], check=True)
    untracked = tmp_path / "local.env"
    untracked.write_text("path=" + "/Users/" + "alice/secret\n", encoding="utf-8")
    assert hygiene.run_check_errors(tmp_path) == []
