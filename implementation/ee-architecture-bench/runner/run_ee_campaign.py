#!/usr/bin/env python3
"""DE4SDV E/E architecture bench (INC-EE-001): campaign orchestrator.

Supports ``--dry-run`` (offline plan generation, config hashing, and contract
validation with zero cloud/container execution) and live execution on the
target Linux x86_64 host carrying vxedge + rootless Podman + vxcan.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import subprocess
import sys

BENCH_ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = BENCH_ROOT / "config"

try:
    from runner.fault_schedule import CampaignRunSpec, build_canonical_campaign
    from runner.s1_stream import sha256_file
except ImportError:
    from fault_schedule import CampaignRunSpec, build_canonical_campaign  # type: ignore[no-redef]
    from s1_stream import sha256_file  # type: ignore[no-redef]

_TOPOLOGY_DEFAULTS = json.loads((CONFIG_DIR / "topology.json").read_text(encoding="utf-8"))

REQUIRED_CONFIG_FILES: tuple[str, ...] = tuple(
    entry["repoPath"].removeprefix("implementation/ee-architecture-bench/")
    for entry in _TOPOLOGY_DEFAULTS["configurationRoles"]
    if entry["repoPath"].startswith("implementation/ee-architecture-bench/config/")
)

SCORE_GATEWAY_COMMIT = "d9eac670b7534352749da3d30f52aebf5129f168"
SCORE_COMMUNICATION_VERSION = _TOPOLOGY_DEFAULTS["scoreRuntime"]["scoreCommunicationVersion"]
SCORE_BASELIBS_VERSION = _TOPOLOGY_DEFAULTS["scoreRuntime"]["scoreBaselibsVersion"]
BAZEL_VERSION = "8.6.0"


def collect_config_digests(bench_root: Path = BENCH_ROOT) -> dict[str, str]:
    """Compute SHA-256 digests for all canonical Phase 8/10 bench configs."""
    digests: dict[str, str] = {}
    for rel in REQUIRED_CONFIG_FILES:
        path = bench_root / rel
        if not path.is_file():
            raise FileNotFoundError(f"Missing required bench config file: {rel}")
        digests[rel] = sha256_file(path)
    return digests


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
    bench_root: Path = BENCH_ROOT,
    s1_stream_sha256: str,
    command_count: int = 50,
    inject_after_seq: int = 10,
) -> dict[str, object]:
    """Build the deterministic session execution plan for INC-EE-001."""
    topology = json.loads((bench_root / "config" / "topology.json").read_text(encoding="utf-8"))
    runs: tuple[CampaignRunSpec, ...] = build_canonical_campaign(
        command_count=command_count,
        inject_after_seq=inject_after_seq,
    )
    config_digests = collect_config_digests(bench_root)
    return {
        "schema": "de4sdv.ee_campaign_plan.v1",
        "increment": "INC-EE-001",
        "configurationIdentity": topology["configurationIdentity"],
        "scoreOverlay": {
            "incSomeipGatewayCommit": SCORE_GATEWAY_COMMIT,
            "scoreCommunicationVersion": SCORE_COMMUNICATION_VERSION,
            "scoreBaselibsVersion": SCORE_BASELIBS_VERSION,
            "bazelVersion": BAZEL_VERSION,
        },
        "s1StreamSha256": s1_stream_sha256,
        "configDigests": config_digests,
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
        help="validate configs and emit deterministic campaign plan without launching containers",
    )
    parser.add_argument("--s1-sha256", required=True, help="expected SHA-256 of S1 actuationAdapter.jsonl")
    parser.add_argument("--command-count", type=int, default=50)
    parser.add_argument("--inject-after-seq", type=int, default=10)
    parser.add_argument("--out-plan", type=Path, default=None)
    args = parser.parse_args(argv)

    plan = build_campaign_plan(
        s1_stream_sha256=args.s1_sha256,
        command_count=args.command_count,
        inject_after_seq=args.inject_after_seq,
    )
    text = json.dumps(plan, indent=2, sort_keys=True) + "\n"
    if args.out_plan is not None:
        args.out_plan.parent.mkdir(parents=True, exist_ok=True)
        args.out_plan.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)

    if args.dry_run:
        return 0

    sys.stderr.write(
        "Live container/vxcan execution requires an authorized x86_64 Linux "
        "bench session (Phase 10b PR 2).\n"
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
