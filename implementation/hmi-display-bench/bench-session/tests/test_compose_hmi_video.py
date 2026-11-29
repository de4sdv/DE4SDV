"""Tests for time-aligned CARLA chase + AAOS IVI/HAR cluster video composer."""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

SESSION_ROOT = Path(__file__).resolve().parent.parent
if str(SESSION_ROOT) not in sys.path:
    sys.path.insert(0, str(SESSION_ROOT))

import compose_hmi_video as comp  # noqa: E402


def _write_csv(path: Path, times: list[float]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["frame", "sim_time_s"])
        for i, t in enumerate(times):
            w.writerow([i, f"{t:.4f}"])


def test_aligned_timeline_holds_across_cluster_gap_and_audits_span() -> None:
    chase = [i * 0.1 for i in range(0, 31)]  # 0.0 .. 3.0 s at 10 Hz
    # Cluster drops frames between 0.5 s and 1.8 s (1.3 s gap >= 0.5 s threshold).
    cluster = [0.0, 0.2, 0.4, 0.5, 1.8, 2.0, 2.2, 2.5, 3.0]

    frames, audit = comp.build_aligned_timeline(chase, cluster, fps=10.0, held_span_min_s=0.5)
    assert audit["frame_count"] == 31
    assert len(audit["held_spans"]) >= 1
    longest = max(s["duration_s"] for s in audit["held_spans"])
    assert longest >= 1.0
    # At t = 1.0 s (index 10), cluster must hold the 0.5 s frame (index 3).
    assert frames[10].cluster_index == 3
    assert frames[10].cluster_held is True


def test_plan_only_cli_writes_timeline_manifest_and_stacked_filtergraph(tmp_path: Path) -> None:
    chase_csv = tmp_path / "chase.csv"
    cluster_csv = tmp_path / "cluster.csv"
    chase_mp4 = tmp_path / "chase_view.mp4"
    cluster_mp4 = tmp_path / "ivi_cluster.mp4"
    chase_mp4.write_bytes(b"fake-chase")
    cluster_mp4.write_bytes(b"fake-cluster")
    _write_csv(chase_csv, [10.0, 10.5, 11.0, 11.5, 12.0])
    _write_csv(cluster_csv, [10.2, 10.6, 11.0, 11.4, 11.8])
    out_dir = tmp_path / "plan"

    res = subprocess.run(
        [
            sys.executable,
            str(SESSION_ROOT / "compose_hmi_video.py"),
            "--chase-video", str(chase_mp4),
            "--cluster-video", str(cluster_mp4),
            "--chase-times-csv", str(chase_csv),
            "--cluster-times-csv", str(cluster_csv),
            "--fps", "10",
            "--provenance", "replay-fed-live-guests",
            "--out-dir", str(out_dir),
            "--plan-only",
        ],
        capture_output=True, text=True,
    )
    assert res.returncode == 0, res.stdout + res.stderr

    manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["provenance"] == "replay-fed-live-guests"
    assert manifest["sources"]["chase_video"]["sha256"] == comp.sha256_file(chase_mp4)
    assert manifest["sources"]["cluster_video"]["sha256"] == comp.sha256_file(cluster_mp4)
    assert manifest["alignment"]["window_start_s"] == 10.2
    assert manifest["alignment"]["window_end_s"] == 11.8
    assert "vstack=inputs=2[vout]" in manifest["ffmpeg_filtergraph"]
    assert (out_dir / "timeline.csv").is_file()


def test_rejects_non_monotonic_csv_and_disjoint_windows(tmp_path: Path) -> None:
    bad = tmp_path / "bad.csv"
    _write_csv(bad, [1.0, 0.5])
    with pytest.raises(comp.ComposeError, match="non-monotonic"):
        comp.load_tick_times_csv(bad)

    with pytest.raises(comp.ComposeError, match="no positive time overlap"):
        comp.build_aligned_timeline([0.0, 1.0], [5.0, 6.0])
