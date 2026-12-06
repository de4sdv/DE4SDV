#!/usr/bin/env python3
"""DE4SDV timed virtual E/E bench (INC-EE-002): campaign orchestrator CLI.

Supports:
- ``--dry-run``: offline 24-run Phase 5 paired campaign plan generation,
  all 11 authoritative REQ-EE-023 configuration file SHA-256 digests, all 6
  in-memory SysML runtime projection digests, and zero cloud/container execution.
- ``--live``: live execution entrypoint for all 24 runs on an authorized Linux
  x86_64 host with compiled C++20 node binaries and verified S1 command stream.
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
    from runner.campaign_schedule import TimedCampaignRunSpec, build_canonical_timed_campaign
    from runner.competing_load import load_competing_load_profile
    from runner.shaping_control import describe_runtime_shaping_settings, load_shaping_parameters
except ImportError:
    from campaign_schedule import TimedCampaignRunSpec, build_canonical_timed_campaign  # type: ignore[no-redef]
    from competing_load import load_competing_load_profile  # type: ignore[no-redef]
    from shaping_control import describe_runtime_shaping_settings, load_shaping_parameters  # type: ignore[no-redef]


def load_sysml_projector(repo_root: Path = REPO_ROOT) -> Any:
    """Import ``scripts/generate_ee_timed_bench_artifacts.py`` directly from ``repo_root``."""
    mod_name = "_de4sdv_generate_ee_timed_bench_artifacts"
    script_path = (repo_root / "scripts" / "generate_ee_timed_bench_artifacts.py").resolve()
    cached = sys.modules.get(mod_name)
    if cached is not None and Path(getattr(cached, "__file__", "")).resolve() == script_path:
        return cached
    spec = importlib.util.spec_from_file_location(mod_name, script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load INC-EE-002 SysML projector at {script_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = module
    spec.loader.exec_module(module)
    return module


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def collect_config_digests(repo_root: Path = REPO_ROOT) -> dict[str, str]:
    """Compute SHA-256 digests for all 11 authoritative REQ-EE-023 configuration roles."""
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
    """Return ``(commit_sha, diff_sha256)`` for the running checkout."""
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


def build_timed_campaign_plan(
    *,
    repo_root: Path = REPO_ROOT,
    s1_stream_sha256: str | None = None,
    command_count: int | None = None,
    inject_after_seq: int = 40,
) -> dict[str, Any]:
    """Build the deterministic 24-run paired execution plan directly from SysML v2."""
    projector = load_sysml_projector(repo_root)
    topology = projector.build_topology_dict(repo_root)
    shaping_params = load_shaping_parameters(repo_root)
    load_prof = load_competing_load_profile(repo_root)

    expected_s1_sha = topology["recordedCommandStream"]["streamSha256"]
    stream_sha = expected_s1_sha if s1_stream_sha256 is None else s1_stream_sha256

    runs: tuple[TimedCampaignRunSpec, ...] = build_canonical_timed_campaign(
        repo_root=repo_root,
        command_count=command_count,
        inject_after_seq=inject_after_seq,
    )
    config_digests = collect_config_digests(repo_root)
    runtime_projection_digests = collect_runtime_projection_digests(repo_root)

    steady_pkts, burst_pkts = load_prof.expected_offered_packets(
        runs[0].command_count * runs[0].command_cadence_ms
    )
    return {
        "schema": "de4sdv.ee_timed_campaign_plan.v1",
        "increment": topology["increment"],
        "configurationIdentity": topology["configurationIdentity"],
        "scoreRuntime": {
            "scoreCommunicationVersion": topology["scoreRuntime"]["scoreCommunicationVersion"],
            "scoreBaselibsVersion": topology["scoreRuntime"]["scoreBaselibsVersion"],
            "applicationIds": [b["applicationId"] for b in topology["scoreRuntime"]["bindings"]],
        },
        "s1StreamSha256": stream_sha,
        "s1StreamMatchesPinnedModel": stream_sha == expected_s1_sha,
        "competingLoadBudget": {
            "steadyPacketsPerRun": steady_pkts,
            "burstPacketsPerRun": burst_pkts,
            "offeredBytesPerRun": load_prof.expected_offered_bytes(
                runs[0].command_count * runs[0].command_cadence_ms
            ),
            "averageOfferedMbps": round(
                load_prof.average_offered_mbps(runs[0].command_count * runs[0].command_cadence_ms),
                3,
            ),
        },
        "configDigests": config_digests,
        "generatedRuntimeDigests": runtime_projection_digests,
        "runCount": len(runs),
        "runs": [
            {
                **asdict(r),
                "runDurationMs": r.run_duration_ms,
                "injectionTimeMs": r.injection_time_ms,
                "expectsStopResponse": r.expects_stop_response,
                "runtimeShapingSettings": describe_runtime_shaping_settings(
                    r.shaping_mode, shaping_params
                ),
            }
            for r in runs
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate SysML projection and emit deterministic 24-run campaign plan offline",
    )
    mode.add_argument(
        "--live",
        action="store_true",
        help="Run the 24-run live campaign on an authorized x86_64 Linux host",
    )
    parser.add_argument("--s1-sha256", default=None, help="Expected SHA-256 of S1 actuationAdapter.jsonl")
    parser.add_argument("--command-count", type=int, default=200)
    parser.add_argument("--inject-after-seq", type=int, default=40)
    parser.add_argument("--out-plan", type=Path, default=None)
    parser.add_argument("--session-id", type=str, default=None)
    parser.add_argument("--session-dir", type=Path, default=None)
    parser.add_argument("--bin-dir", type=Path, default=None)
    parser.add_argument("--stream-bin", type=Path, default=None)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    args = parser.parse_args(argv)

    plan = build_timed_campaign_plan(
        repo_root=args.repo_root,
        s1_stream_sha256=args.s1_sha256,
        command_count=args.command_count,
        inject_after_seq=args.inject_after_seq,
    )
    if args.dry_run:
        rendered = json.dumps(plan, indent=2) + "\n"
        if args.out_plan is not None:
            args.out_plan.parent.mkdir(parents=True, exist_ok=True)
            args.out_plan.write_text(rendered, encoding="utf-8")
        else:
            print(rendered, end="")
        return 0

    from runner.live_timed_campaign import LiveTimedSessionConfig, run_live_timed_campaign

    if not (args.session_id and args.session_dir and args.bin_dir and args.stream_bin):
        parser.error("--live requires --session-id, --session-dir, --bin-dir, and --stream-bin")
    summary = run_live_timed_campaign(
        LiveTimedSessionConfig(
            session_id=args.session_id,
            session_dir=args.session_dir,
            bin_dir=args.bin_dir,
            stream_bin=args.stream_bin,
            repo_root=args.repo_root,
            s1_stream_sha256=plan["s1StreamSha256"],
            command_count=args.command_count,
            inject_after_seq=args.inject_after_seq,
        )
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
