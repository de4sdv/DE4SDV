#!/usr/bin/env python3
"""Offline dry-run campaign planner for INC-ODD-001 (zero cloud spend, zero remote calls)."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BENCH = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(BENCH)):
    if p not in sys.path:
        sys.path.insert(0, p)

from scripts import export_odd_openodd_json as exporter  # noqa: E402
from world_side_import import load_scenarios_module  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Dry-run planner for the 21-run INC-ODD-001 campaign (EUR 0).")
    p.add_argument("--export-bundle", type=Path, required=True)
    args = p.parse_args(argv)

    scenarios = load_scenarios_module(BENCH)
    with tempfile.TemporaryDirectory(prefix="odd-plan-") as tmp:
        out = exporter.export_all(
            exporter.load_model_from_export_bundle(args.export_bundle),
            out_dir=Path(tmp),
            emit_runtime_configs=True,
        )
        topo = json.loads((Path(tmp) / "runtime" / "odd_bench_topology.json").read_text(encoding="utf-8"))
        live_plan = scenarios.build_town06_live_scenario_plan(topo)
        print(
            json.dumps(
                {
                    "mode": "offline_dry_run_only",
                    "cloud_spend_eur": 0.0,
                    "openodd_sha256": out["openodd_sha256"],
                    "total_judged_runs": len(live_plan["runs"]),
                    "live_execution_gates": [
                        "Refresh GCP regional pricing, capacity, and credit balance.",
                        "Obtain explicit owner spend authorization.",
                        "Verify bounded shutdown and evidence export kill nets.",
                    ],
                    "runs": live_plan["runs"],
                },
                indent=2,
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
