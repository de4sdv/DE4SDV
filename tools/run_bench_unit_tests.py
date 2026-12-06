#!/usr/bin/env python3
"""Run tracked implementation-bench unit/contract suites in isolated processes.

The benches use same-named bare imports (e.g. ``evidence_document``) with
per-bench module shapes, so their test directories must not share one Python
process. This runner executes each suite separately, records required import
paths, and fails on any suite failure. It covers only repository-tracked
unit/contract tests; it does not build containers, run ROS, or produce
runtime evidence.

Usage:
    python tools/run_bench_unit_tests.py            # run all suites
    python tools/run_bench_unit_tests.py --dry-run  # list suites only
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class GitInventoryError(RuntimeError):
    """The git file inventory could not be read (fail closed)."""


# One entry per isolated suite: test paths plus required PYTHONPATH entries
# (bench packages imported as bare modules by their tests).
SUITES: list[dict[str, object]] = [
    {
        "name": "aaos-sdv-reference-interop-bench",
        "tests": [
            "implementation/aaos-sdv-reference-interop-bench/tests",
            "implementation/aaos-sdv-reference-interop-bench/ros2"
            "/vehicle_speed_tcp_bridge/tests",
        ],
        "pythonpath": [],
    },
    {
        "name": "aebs-aaos-sdv-visualization-bench (010 bridge)",
        "tests": [
            "implementation/aebs-aaos-sdv-visualization-bench/src"
            "/de4sdv_aebs_010_bridge/test",
        ],
        "pythonpath": [],
    },
    {
        "name": "aebs-autoware-nominal-vehicle-target-bench (009B/009D)",
        "tests": [
            "implementation/aebs-autoware-nominal-vehicle-target-bench/src"
            "/de4sdv_aebs_009b_bench/test",
        ],
        "pythonpath": [
            "implementation/aebs-autoware-nominal-vehicle-target-bench/src"
            "/de4sdv_aebs_009b_bench",
            "implementation/aebs-bench-framework",
        ],
    },
    {
        "name": "aebs-autoware-stationary-target-bench (009C)",
        "tests": [
            "implementation/aebs-autoware-stationary-target-bench/src"
            "/de4sdv_aebs_009c_bench/test",
        ],
        "pythonpath": ["implementation/aebs-bench-framework"],
    },
    {
        "name": "vss-vehicle-speed-adapter",
        "tests": ["implementation/vss-vehicle-speed-adapter/tests"],
        "pythonpath": [],
    },
    {
        "name": "score-reference-interop-bench (evaluators)",
        "tests": ["implementation/score-reference-interop-bench/tests"],
        "pythonpath": [],
    },
    {
        "name": "score-broker-path-bench (evaluators)",
        "tests": ["implementation/score-broker-path-bench/tests"],
        "pythonpath": [],
    },
    {
        "name": "driver-assistance-bench (INC-DRIVING-002)",
        "tests": [
            "implementation/driver-assistance-bench/interfaces/tests",
            "implementation/driver-assistance-bench/score-interface/tests",
            "implementation/driver-assistance-bench/ivi-warning/tests",
            "implementation/driver-assistance-bench/actuation-adapter/tests",
            "implementation/driver-assistance-bench/launch-manager/tests",
            "implementation/driver-assistance-bench/score-build/tests",
            "implementation/driver-assistance-bench/world-side/tests",
            "implementation/driver-assistance-bench/ivi-warning-app/tests",
            "implementation/driver-assistance-bench/guest-build/tests",
            "implementation/driver-assistance-bench/session/tests",
            "implementation/driver-assistance-bench/recording/tests",
            "implementation/driver-assistance-bench/identity-recorder/tests",
            "implementation/driver-assistance-bench/ivi-warning/injector/tests",
            "implementation/driver-assistance-bench/score-path/tests",
            "implementation/driver-assistance-bench/case-evaluators/tests",
        ],
        "pythonpath": [],
    },
    {
        "name": "hmi-display-bench (INC-HMI-001)",
        "tests": [
            "implementation/hmi-display-bench/scene-form/tests",
            "implementation/hmi-display-bench/scene-contract/tests",
            "implementation/hmi-display-bench/scene-drawing-app/tests",
            "implementation/hmi-display-bench/scene-drawing-app/host-render/tests",
            "implementation/hmi-display-bench/scene-stand-in/tests",
            "implementation/hmi-display-bench/scene-replay/tests",
            "implementation/hmi-display-bench/har-customization/tests",
            "implementation/hmi-display-bench/bench-session/tests",
        ],
        # The stand-in and the replay import scene_form as a bare module.
        "pythonpath": ["implementation/hmi-display-bench/scene-form"],
    },
    {
        "name": "ee-architecture-bench (INC-EE-001)",
        "tests": ["implementation/ee-architecture-bench/tests"],
        "pythonpath": ["implementation/ee-architecture-bench"],
    },
    {
        "name": "ee-network-timing-bench (INC-EE-002)",
        "tests": ["implementation/ee-network-timing-bench/tests"],
        "pythonpath": ["implementation/ee-network-timing-bench"],
    },
    {
        "name": "odd-monitoring-bench (INC-ODD-001)",
        "tests": ["implementation/odd-monitoring-bench/tests"],
        "pythonpath": [
            "implementation/odd-monitoring-bench/tests",
            "implementation/odd-monitoring-bench/runner",
        ],
    },
]


def _tracked_test_paths(paths: list[str]) -> list[str]:
    """Keep only test paths that contain tracked test files.

    Raises :class:`GitInventoryError` when git itself fails: an unreadable
    inventory must fail the run, never shrink it to zero suites.
    """
    existing: list[str] = []
    for rel in paths:
        absolute = ROOT / rel
        if not absolute.is_dir():
            continue
        completed = subprocess.run(
            ["git", "ls-files", "--", rel],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        if completed.returncode != 0:
            raise GitInventoryError(
                f"git ls-files -- {rel} failed: {completed.stderr.strip()}"
            )
        if not completed.stdout.strip():
            continue
        existing.append(rel)
    return existing


def _select_suites(
    include: list[str] | None, exclude: list[str] | None
) -> list[dict[str, object]]:
    known = {str(suite["name"]) for suite in SUITES}
    unknown = sorted((set(include or []) | set(exclude or [])) - known)
    if unknown:
        raise ValueError(f"Unknown bench suite(s): {', '.join(unknown)}")
    selected = list(SUITES)
    if include:
        wanted = set(include)
        selected = [s for s in selected if str(s["name"]) in wanted]
    if exclude:
        blocked = set(exclude)
        selected = [s for s in selected if str(s["name"]) not in blocked]
    return selected


def _build_suite_command(
    suite: dict[str, object],
    tests: list[str],
    *,
    xdist: str | None,
    shard: int | None,
    total_shards: int | None,
) -> tuple[list[str], dict[str, str]]:
    environment = os.environ.copy()
    pythonpath = [str(ROOT / entry) for entry in suite["pythonpath"]]  # type: ignore[arg-type]
    existing = environment.get("PYTHONPATH", "")
    path_parts = [*pythonpath]
    if existing:
        path_parts.append(existing)
    command = [sys.executable, "-m", "pytest", "-q", "--tb=short"]
    if xdist:
        command.extend(["-n", xdist, "--dist", "worksteal"])
    if shard is not None and total_shards is not None:
        environment["DE4SDV_PYTEST_SHARD"] = str(shard)
        environment["DE4SDV_PYTEST_TOTAL_SHARDS"] = str(total_shards)
        # Append ROOT last so suite-specific bare imports keep precedence while
        # tools._pytest_shard remains importable inside isolated processes.
        if str(ROOT) not in path_parts:
            path_parts.append(str(ROOT))
        command.extend(["-p", "tools._pytest_shard"])
    if path_parts:
        environment["PYTHONPATH"] = os.pathsep.join(path_parts)
    command.extend(tests)
    return command, environment


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dry-run", action="store_true", help="list suites without running"
    )
    parser.add_argument(
        "--suite",
        action="append",
        dest="suites",
        help="run only the named suite (repeatable; must match SUITES)",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        dest="excludes",
        help="skip the named suite (repeatable; must match SUITES)",
    )
    parser.add_argument(
        "--jobs",
        type=int,
        default=1,
        help="number of isolated bench suites to execute concurrently (default: 1)",
    )
    parser.add_argument(
        "--xdist",
        default=None,
        help="forward '-n <value> --dist worksteal' to each suite's pytest process",
    )
    parser.add_argument(
        "--shard",
        type=int,
        default=None,
        help="1-based deterministic test-item shard index (requires --total-shards)",
    )
    parser.add_argument(
        "--total-shards",
        type=int,
        default=None,
        help="total number of test-item shards (requires --shard)",
    )
    arguments = parser.parse_args()

    if arguments.jobs < 1:
        parser.error("--jobs must be >= 1")
    if (arguments.shard is None) != (arguments.total_shards is None):
        parser.error("--shard and --total-shards must be provided together")
    if arguments.shard is not None and arguments.total_shards is not None:
        if arguments.total_shards < 1 or not (
            1 <= arguments.shard <= arguments.total_shards
        ):
            parser.error(
                f"invalid shard range: {arguments.shard}/{arguments.total_shards}"
            )

    try:
        selected_suites = _select_suites(arguments.suites, arguments.excludes)
    except ValueError as error:
        parser.error(str(error))

    if not arguments.dry_run:
        # Verify the git inventory is readable BEFORE running any suite: a
        # broken inventory would otherwise silently shrink the run to zero
        # suites and report success.
        try:
            subprocess.run(
                ["git", "rev-parse", "--git-dir"],
                cwd=ROOT,
                capture_output=True,
                check=True,
            )
        except subprocess.CalledProcessError as error:
            print(
                "Bench unit/contract runner failed: git inventory is "
                f"unreadable ({error})",
                file=sys.stderr,
            )
            return 1

    planned: list[tuple[dict[str, object], list[str]]] = []
    for suite in selected_suites:
        try:
            tests = _tracked_test_paths(suite["tests"])  # type: ignore[arg-type]
        except GitInventoryError as error:
            print(
                "Bench unit/contract runner failed: unreadable git inventory "
                f"({error})",
                file=sys.stderr,
            )
            return 1
        if not tests:
            print(f"[skip] {suite['name']}: no tracked test paths", flush=True)
            continue
        if arguments.dry_run:
            print(f"[suite] {suite['name']}: {', '.join(tests)}", flush=True)
            continue
        planned.append((suite, tests))

    if arguments.dry_run:
        return 0

    failures: list[str] = []
    if arguments.jobs == 1 or len(planned) <= 1:
        for suite, tests in planned:
            command, environment = _build_suite_command(
                suite,
                tests,
                xdist=arguments.xdist,
                shard=arguments.shard,
                total_shards=arguments.total_shards,
            )
            print(f"[run] {suite['name']}", flush=True)
            completed = subprocess.run(command, cwd=ROOT, env=environment)
            if completed.returncode != 0:
                failures.append(str(suite["name"]))
    else:
        def _run_one(
            suite: dict[str, object], tests: list[str]
        ) -> tuple[str, int, str, str]:
            command, environment = _build_suite_command(
                suite,
                tests,
                xdist=arguments.xdist,
                shard=arguments.shard,
                total_shards=arguments.total_shards,
            )
            completed = subprocess.run(
                command,
                cwd=ROOT,
                env=environment,
                capture_output=True,
                text=True,
            )
            return (
                str(suite["name"]),
                completed.returncode,
                completed.stdout,
                completed.stderr,
            )

        with ThreadPoolExecutor(max_workers=arguments.jobs) as executor:
            futures = [
                executor.submit(_run_one, suite, tests) for suite, tests in planned
            ]
            for future in as_completed(futures):
                name, returncode, stdout, stderr = future.result()
                print(f"[run] {name}", flush=True)
                if stdout:
                    print(stdout, end="" if stdout.endswith("\n") else "\n", flush=True)
                if stderr:
                    print(
                        stderr,
                        end="" if stderr.endswith("\n") else "\n",
                        file=sys.stderr,
                        flush=True,
                    )
                if returncode != 0:
                    failures.append(name)

    if failures:
        print(
            f"\nBench unit/contract suites FAILED: {', '.join(failures)}", flush=True
        )
        return 1
    print("\nAll bench unit/contract suites passed.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
