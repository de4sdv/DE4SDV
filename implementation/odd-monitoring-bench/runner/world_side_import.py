"""Small loader helper for hyphenated bench directories (world-side, evaluators)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType


def _load_module(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module {name} from {path}")
    mod = importlib.util.module_from_spec(spec)
    import sys

    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def load_scenarios_module(bench_root: Path) -> ModuleType:
    return _load_module("odd_bench_scenarios", bench_root / "world-side" / "scenarios.py")


def load_evaluator_module(bench_root: Path) -> ModuleType:
    return _load_module("odd_bench_evaluators", bench_root / "evaluators" / "evaluate_odd_campaign.py")
