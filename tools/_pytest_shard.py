"""Deterministic round-robin pytest item sharding plugin for CI.

Activated via ``pytest -p tools._pytest_shard`` with environment variables:
  - ``DE4SDV_PYTEST_SHARD``: 1-based shard index
  - ``DE4SDV_PYTEST_TOTAL_SHARDS``: total number of shards (>= 1)
"""

from __future__ import annotations

import os
from typing import Sequence, TypeVar

import pytest

_T = TypeVar("_T")


def select_shard(
    items: Sequence[_T], shard: int, total_shards: int
) -> tuple[list[_T], list[_T]]:
    """Partition ``items`` deterministically by round-robin index."""
    if total_shards < 1 or not (1 <= shard <= total_shards):
        raise ValueError(
            f"Invalid shard specification: shard={shard}, total_shards={total_shards}"
        )
    target = shard - 1
    selected: list[_T] = []
    deselected: list[_T] = []
    for index, item in enumerate(items):
        if index % total_shards == target:
            selected.append(item)
        else:
            deselected.append(item)
    return selected, deselected


def _read_shard_env() -> tuple[int, int]:
    raw_shard = os.environ.get("DE4SDV_PYTEST_SHARD", "").strip()
    raw_total = os.environ.get("DE4SDV_PYTEST_TOTAL_SHARDS", "").strip()
    if not raw_shard or not raw_total:
        raise pytest.UsageError(
            "tools._pytest_shard requires DE4SDV_PYTEST_SHARD and "
            "DE4SDV_PYTEST_TOTAL_SHARDS to be set."
        )
    try:
        shard = int(raw_shard)
        total_shards = int(raw_total)
    except ValueError as error:
        raise pytest.UsageError(
            f"Invalid shard environment values: {raw_shard!r}/{raw_total!r}"
        ) from error
    if total_shards < 1 or not (1 <= shard <= total_shards):
        raise pytest.UsageError(
            f"Invalid shard range: {shard}/{total_shards}"
        )
    return shard, total_shards


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    shard, total_shards = _read_shard_env()
    original_count = len(items)
    selected, deselected = select_shard(items, shard, total_shards)
    config._de4sdv_shard_had_items = original_count > 0  # type: ignore[attr-defined]
    config._de4sdv_shard_selected = len(selected)  # type: ignore[attr-defined]
    if deselected:
        config.hook.pytest_deselected(items=deselected)
    items[:] = selected


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    # When a suite had tests before sharding but total_shards > len(items),
    # an empty shard is valid; never mask a truly empty collection.
    if (
        exitstatus == pytest.ExitCode.NO_TESTS_COLLECTED
        and getattr(session.config, "_de4sdv_shard_had_items", False)
        and getattr(session.config, "_de4sdv_shard_selected", 0) == 0
    ):
        session.exitstatus = pytest.ExitCode.OK
