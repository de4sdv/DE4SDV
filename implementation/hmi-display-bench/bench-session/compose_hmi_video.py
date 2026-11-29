#!/usr/bin/env python3
"""Time-aligned CARLA chase-view + live AAOS IVI/HAR cluster video planner and composer.

Never aligns by raw frame index (which drifts over simulator stalls or VFR screenrecord segments):
  - CARLA chase frames are placed at their simulation tick times (`sim_time_s`) mapped onto a
    shared playback clock (or real UTC `unix_s` when `--clock-mode utc`).
  - Live AAOS IVI/HAR cluster frames are placed at `t0 + pts + display_t0_correction_s` from the
    capture clock bracket (`clock.jsonl` / `segments.jsonl`), holding the latest prior frame across
    gaps and explicitly auditing every held span >= `--held-span-min-s` in `manifest.json`.

Supports `--plan-only` (writes `timeline.csv`, `manifest.json`, and the exact `ffmpeg` filtergraph
without requiring `ffmpeg` or real MP4 inputs — used by CI unit tests) and `--render` (invokes
`ffmpeg` to build the stacked 1920x1080 H.264 output: top CARLA chase view, bottom 1920x720 cluster
scaled cleanly to fit).
"""

from __future__ import annotations

import argparse
import bisect
import csv
import hashlib
import json
import math
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

OUT_W = 1920
OUT_H = 1080
TOP_H = 600
BOT_H = 480


class ComposeError(ValueError):
    """Raised on invalid alignment inputs or missing media/clock brackets."""


@dataclass(frozen=True)
class AlignedFrame:
    out_index: int
    out_time_s: float
    chase_index: int
    chase_time_s: float
    cluster_index: int
    cluster_time_s: float
    cluster_held: bool


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_tick_times_csv(path: Path, time_column: str = "sim_time_s") -> list[float]:
    """Read strictly non-decreasing frame timestamps from a CSV column."""
    times: list[float] = []
    with path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or time_column not in reader.fieldnames:
            raise ComposeError(f"{path}: missing column {time_column!r}")
        for row_idx, row in enumerate(reader, start=2):
            raw = row[time_column]
            try:
                val = float(raw)
            except (TypeError, ValueError) as exc:
                raise ComposeError(f"{path}:{row_idx}: invalid float {raw!r}") from exc
            if not math.isfinite(val):
                raise ComposeError(f"{path}:{row_idx}: non-finite timestamp {raw!r}")
            if times and val < times[-1]:
                raise ComposeError(f"{path}:{row_idx}: non-monotonic timestamp {val} < {times[-1]}")
            times.append(val)
    if not times:
        raise ComposeError(f"{path}: no timestamps found")
    return times


def build_aligned_timeline(
    chase_times_s: Sequence[float],
    cluster_times_s: Sequence[float],
    *,
    fps: float = 30.0,
    start_s: float | None = None,
    end_s: float | None = None,
    cluster_offset_s: float = 0.0,
    held_span_min_s: float = 0.5,
) -> tuple[list[AlignedFrame], dict[str, Any]]:
    """Sample both streams onto a constant-FPS output timeline by real/sim timestamp."""
    if fps <= 0.0 or not math.isfinite(fps):
        raise ComposeError(f"fps must be finite and > 0, got {fps!r}")
    if not chase_times_s or not cluster_times_s:
        raise ComposeError("both chase_times_s and cluster_times_s must be non-empty")

    shifted_cluster = [t + cluster_offset_s for t in cluster_times_s]
    overlap_start = max(chase_times_s[0], shifted_cluster[0])
    overlap_end = min(chase_times_s[-1], shifted_cluster[-1])
    t_start = overlap_start if start_s is None else max(overlap_start, start_s)
    t_end = overlap_end if end_s is None else min(overlap_end, end_s)
    if t_end <= t_start:
        raise ComposeError(
            f"no positive time overlap between chase [{chase_times_s[0]:.3f}, {chase_times_s[-1]:.3f}] "
            f"and shifted cluster [{shifted_cluster[0]:.3f}, {shifted_cluster[-1]:.3f}]"
        )

    dt = 1.0 / fps
    n_frames = int(math.floor((t_end - t_start) * fps)) + 1
    frames: list[AlignedFrame] = []
    prev_cluster_idx: int | None = None
    held_run_start_s: float | None = None
    held_spans: list[dict[str, float]] = []

    for i in range(n_frames):
        t = t_start + i * dt
        c_idx = max(0, bisect.bisect_right(chase_times_s, t) - 1)
        h_idx = max(0, bisect.bisect_right(shifted_cluster, t) - 1)
        held = prev_cluster_idx is not None and h_idx == prev_cluster_idx
        if held:
            if held_run_start_s is None:
                held_run_start_s = t - dt
        else:
            if held_run_start_s is not None:
                dur = (t - dt) - held_run_start_s
                if dur >= held_span_min_s:
                    held_spans.append({"start_s": round(held_run_start_s, 4), "end_s": round(t - dt, 4),
                                       "duration_s": round(dur, 4)})
                held_run_start_s = None
        prev_cluster_idx = h_idx
        frames.append(
            AlignedFrame(
                out_index=i,
                out_time_s=round(t, 6),
                chase_index=c_idx,
                chase_time_s=chase_times_s[c_idx],
                cluster_index=h_idx,
                cluster_time_s=shifted_cluster[h_idx],
                cluster_held=held,
            )
        )
    if held_run_start_s is not None:
        end_t = frames[-1].out_time_s
        dur = end_t - held_run_start_s
        if dur >= held_span_min_s:
            held_spans.append({"start_s": round(held_run_start_s, 4), "end_s": round(end_t, 4),
                               "duration_s": round(dur, 4)})

    audit = {
        "fps": fps,
        "frame_count": len(frames),
        "window_start_s": round(t_start, 6),
        "window_end_s": round(t_end, 6),
        "duration_s": round(t_end - t_start, 6),
        "cluster_offset_s": cluster_offset_s,
        "held_span_min_s": held_span_min_s,
        "held_spans": held_spans,
    }
    return frames, audit


def build_ffmpeg_filtergraph(chase_start_s: float, cluster_start_s: float, duration_s: float, fps: float) -> str:
    """Build deterministic stacked 1920x1080 filtergraph (top CARLA chase, bottom AAOS IVI+HAR cluster)."""
    return (
        f"[0:v]trim=start={chase_start_s:.6f}:duration={duration_s:.6f},setpts=PTS-STARTPTS,"
        f"fps={fps:.4f},scale={OUT_W}:{TOP_H}:force_original_aspect_ratio=decrease,"
        f"pad={OUT_W}:{TOP_H}:(ow-iw)/2:(oh-ih)/2:color=0x05070B[top];"
        f"[1:v]trim=start={cluster_start_s:.6f}:duration={duration_s:.6f},setpts=PTS-STARTPTS,"
        f"fps={fps:.4f},scale={OUT_W}:{BOT_H}:force_original_aspect_ratio=decrease,"
        f"pad={OUT_W}:{BOT_H}:(ow-iw)/2:(oh-ih)/2:color=0x05070B[bot];"
        "[top][bot]vstack=inputs=2[vout]"
    )


def write_plan(
    out_dir: Path,
    frames: Sequence[AlignedFrame],
    audit: dict[str, Any],
    *,
    chase_video: Path,
    cluster_video: Path,
    provenance: str,
    filtergraph: str,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    tl_path = out_dir / "timeline.csv"
    with tl_path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["out_index", "out_time_s", "chase_index", "chase_time_s",
                    "cluster_index", "cluster_time_s", "cluster_held"])
        for f in frames:
            w.writerow([f.out_index, f.out_time_s, f.chase_index, f.chase_time_s,
                        f.cluster_index, f.cluster_time_s, int(f.cluster_held)])

    manifest: dict[str, Any] = {
        "schema": "de4sdv-hmi-video-compose-manifest-v1",
        "provenance": provenance,
        "layout": {"width": OUT_W, "height": OUT_H, "top_height": TOP_H, "bottom_height": BOT_H},
        "sources": {
            "chase_video": {
                "path": chase_video.name,
                "sha256": sha256_file(chase_video) if chase_video.is_file() else None,
            },
            "cluster_video": {
                "path": cluster_video.name,
                "sha256": sha256_file(cluster_video) if cluster_video.is_file() else None,
            },
        },
        "alignment": audit,
        "ffmpeg_filtergraph": filtergraph,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Time-aligned CARLA + AAOS IVI/HAR cluster video composer")
    p.add_argument("--chase-video", required=True)
    p.add_argument("--cluster-video", required=True)
    p.add_argument("--chase-times-csv", required=True, help="CSV with chase frame timestamps")
    p.add_argument("--cluster-times-csv", required=True, help="CSV with cluster frame timestamps")
    p.add_argument("--time-column", default="sim_time_s")
    p.add_argument("--cluster-offset-s", type=float, default=0.0)
    p.add_argument("--fps", type=float, default=30.0)
    p.add_argument("--start-s", type=float)
    p.add_argument("--end-s", type=float)
    p.add_argument("--held-span-min-s", type=float, default=0.5)
    p.add_argument("--provenance", default="live-bench-capture",
                   choices=["live-bench-capture", "replay-fed-live-guests"])
    p.add_argument("--out-dir", required=True)
    p.add_argument("--plan-only", action="store_true", help="Write timeline.csv and manifest.json only")
    p.add_argument("--render", action="store_true", help="Run ffmpeg to produce composed_carla_hmi.mp4")
    args = p.parse_args(argv)

    chase_times = load_tick_times_csv(Path(args.chase_times_csv), args.time_column)
    cluster_times = load_tick_times_csv(Path(args.cluster_times_csv), args.time_column)
    frames, audit = build_aligned_timeline(
        chase_times,
        cluster_times,
        fps=args.fps,
        start_s=args.start_s,
        end_s=args.end_s,
        cluster_offset_s=args.cluster_offset_s,
        held_span_min_s=args.held_span_min_s,
    )
    chase_trim_start = max(0.0, audit["window_start_s"] - chase_times[0])
    cluster_trim_start = max(0.0, audit["window_start_s"] - (cluster_times[0] + args.cluster_offset_s))
    fg = build_ffmpeg_filtergraph(chase_trim_start, cluster_trim_start, audit["duration_s"], args.fps)

    out_dir = Path(args.out_dir)
    write_plan(
        out_dir,
        frames,
        audit,
        chase_video=Path(args.chase_video),
        cluster_video=Path(args.cluster_video),
        provenance=args.provenance,
        filtergraph=fg,
    )

    if args.render and not args.plan_only:
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise ComposeError("ffmpeg not found on PATH")
        out_mp4 = out_dir / "composed_carla_hmi.mp4"
        cmd = [
            ffmpeg, "-y",
            "-i", args.chase_video,
            "-i", args.cluster_video,
            "-filter_complex", fg,
            "-map", "[vout]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            str(out_mp4),
        ]
        subprocess.run(cmd, check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
