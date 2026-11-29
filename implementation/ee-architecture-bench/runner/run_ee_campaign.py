#!/usr/bin/env python3
"""DE4SDV E/E architecture bench (INC-EE-001): campaign orchestrator.

Supports:
- ``--dry-run``: offline plan generation (17-run Phase 5 Run set), authoritative
  source-of-truth config hashing, in-memory SysML runtime projection digesting,
  and contract validation with zero cloud/container execution.
- ``--live``: live execution of all 17 runs inside 4 isolated rootless Podman
  containers with on-demand materialized runtime manifests, real Eclipse S-CORE
  LoLa SHM, Layer-2 Ethernet backbone switch, Linux SocketCAN FD (vxcan/vcan
  mtu 72), FIFO delay fault injection, active eeOtherZoneController isolation
  monitor, and passive wire captures (requires an authorized Linux x86_64 host
  with compiled binaries and verified S1 stream).
"""

from __future__ import annotations

import argparse
from dataclasses import asdict
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

BENCH_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BENCH_ROOT.parents[1]

try:
    from runner.fault_schedule import CampaignRunSpec, build_canonical_campaign
    from runner.s1_stream import sha256_file
except ImportError:
    from fault_schedule import CampaignRunSpec, build_canonical_campaign  # type: ignore[no-redef]
    from s1_stream import sha256_file  # type: ignore[no-redef]


def load_sysml_projector(repo_root: Path = REPO_ROOT) -> Any:
    """Import ``scripts/generate_ee_bench_artifacts.py`` directly from ``repo_root``."""
    mod_name = "_de4sdv_generate_ee_bench_artifacts"
    script_path = (repo_root / "scripts" / "generate_ee_bench_artifacts.py").resolve()
    cached = sys.modules.get(mod_name)
    if cached is not None and Path(getattr(cached, "__file__", "")).resolve() == script_path:
        return cached
    spec = importlib.util.spec_from_file_location(mod_name, script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load SysML projector at {script_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = module
    spec.loader.exec_module(module)
    return module


_PROJECTOR = load_sysml_projector(REPO_ROOT)
_TOPOLOGY_DEFAULTS = _PROJECTOR.build_topology_dict(REPO_ROOT)

# All 7 authoritative REQ-EE-010 source-of-truth configuration roles declared in
# SysML (5 EE SysML model files + driving_command.h + runtime projection serializer).
REQUIRED_CONFIG_FILES: tuple[str, ...] = tuple(
    entry["repoPath"] for entry in _TOPOLOGY_DEFAULTS["configurationRoles"]
)
TOPOLOGY_MODEL_KEY: str = _PROJECTOR.EVIDENCE_PATH

SCORE_GATEWAY_COMMIT = "d9eac670b7534352749da3d30f52aebf5129f168"
SCORE_COMMUNICATION_VERSION = _TOPOLOGY_DEFAULTS["scoreRuntime"]["scoreCommunicationVersion"]
SCORE_BASELIBS_VERSION = _TOPOLOGY_DEFAULTS["scoreRuntime"]["scoreBaselibsVersion"]
BAZEL_VERSION = "8.6.0"


def collect_config_digests(repo_root: Path = REPO_ROOT) -> dict[str, str]:
    """Compute SHA-256 digests for all 7 authoritative REQ-EE-010 source-of-truth files."""
    projector = load_sysml_projector(repo_root)
    topology = projector.build_topology_dict(repo_root)
    digests: dict[str, str] = {}
    for entry in topology["configurationRoles"]:
        rel = entry["repoPath"]
        path = repo_root / rel
        if not path.is_file():
            raise FileNotFoundError(f"Missing authoritative configuration file: {rel}")
        digests[rel] = sha256_file(path)
    return digests


def collect_runtime_projection_digests(repo_root: Path = REPO_ROOT) -> dict[str, str]:
    """Compute deterministic SHA-256 digests for all 6 in-memory projected runtime files."""
    projector = load_sysml_projector(repo_root)
    rendered = projector.render_runtime_artifacts(repo_root)
    return {
        rel: hashlib.sha256(content.encode("utf-8")).hexdigest()
        for rel, content in sorted(rendered.items())
    }


def capture_git_identity(repo_root: Path) -> tuple[str, str]:
    """Return (commit_sha, diff_sha256) for the running checkout."""
    rev = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=True,
    )
    diff = subprocess.run(
        ["git", "diff", "HEAD"],
        cwd=repo_root,
        capture_output=True,
        check=True,
    )
    return rev.stdout.strip(), hashlib.sha256(diff.stdout).hexdigest()


def build_campaign_plan(
    *,
    repo_root: Path = REPO_ROOT,
    s1_stream_sha256: str,
    command_count: int = 50,
    inject_after_seq: int = 10,
) -> dict[str, object]:
    """Build the deterministic 17-run session execution plan directly from SysML v2."""
    projector = load_sysml_projector(repo_root)
    topology = projector.build_topology_dict(repo_root)
    runs: tuple[CampaignRunSpec, ...] = build_canonical_campaign(
        command_count=command_count,
        inject_after_seq=inject_after_seq,
    )
    config_digests = collect_config_digests(repo_root)
    runtime_projection_digests = collect_runtime_projection_digests(repo_root)
    return {
        "schema": "de4sdv.ee_campaign_plan.v2",
        "increment": topology["increment"],
        "configurationIdentity": topology["configurationIdentity"],
        "scoreOverlay": {
            "incSomeipGatewayCommit": SCORE_GATEWAY_COMMIT,
            "scoreCommunicationVersion": topology["scoreRuntime"]["scoreCommunicationVersion"],
            "scoreBaselibsVersion": topology["scoreRuntime"]["scoreBaselibsVersion"],
            "bazelVersion": BAZEL_VERSION,
        },
        "s1StreamSha256": s1_stream_sha256,
        "configDigests": config_digests,
        "generatedRuntimeDigests": runtime_projection_digests,
        "runCount": len(runs),
        "runs": [
            {
                **asdict(r),
                "runDurationMs": r.run_duration_ms,
                "injectionTimeMs": r.injection_time_ms,
                "expectsStopResponse": r.expects_stop_response,
            }
            for r in runs
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="validate SysML projection and emit deterministic 17-run campaign plan without launching containers",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="execute all 17 runs inside isolated rootless Podman containers on Linux x86_64",
    )
    parser.add_argument("--s1-sha256", required=True, help="expected SHA-256 of S1 actuationAdapter.jsonl")
    parser.add_argument("--command-count", type=int, default=50)
    parser.add_argument("--inject-after-seq", type=int, default=10)
    parser.add_argument("--out-plan", type=Path, default=None)
    parser.add_argument("--session-id", type=str, default=None, help="live session identifier")
    parser.add_argument("--session-dir", type=Path, default=None, help="live session output directory")
    parser.add_argument("--bin-dir", type=Path, default=None, help="directory containing compiled C++20 node binaries")
    parser.add_argument("--stream-bin", type=Path, default=None, help="verified binary S1 command stream path")
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT, help="DE4SDV repository checkout root")
    args = parser.parse_args(argv)

    plan = build_campaign_plan(
        repo_root=args.repo_root,
        s1_stream_sha256=args.s1_sha256,
        command_count=args.command_count,
        inject_after_seq=args.inject_after_seq,
    )
    text = json.dumps(plan, indent=2, sort_keys=True) + "\n"
    if args.out_plan is not None:
        args.out_plan.parent.mkdir(parents=True, exist_ok=True)
        args.out_plan.write_text(text, encoding="utf-8")
    elif args.dry_run:
        sys.stdout.write(text)

    if args.dry_run:
        return 0

    if not args.live:
        sys.stderr.write(
            "Refusing unmanaged live execution without --live and explicit session paths.\n"
        )
        return 2

    if not args.session_id or args.session_dir is None or args.bin_dir is None or args.stream_bin is None:
        sys.stderr.write(
            "--live requires --session-id, --session-dir, --bin-dir, and --stream-bin.\n"
        )
        return 2

    try:
        from runner.live_container_campaign import run_live_campaign
    except ImportError:
        from live_container_campaign import run_live_campaign  # type: ignore[no-redef]

    return run_live_campaign(
        session_id=args.session_id,
        session_dir=args.session_dir,
        repo_root=args.repo_root,
        bin_dir=args.bin_dir,
        stream_bin=args.stream_bin,
        s1_stream_sha256=args.s1_sha256,
        command_count=args.command_count,
        inject_after_seq=args.inject_after_seq,
    )


if __name__ == "__main__":
    raise SystemExit(main())
