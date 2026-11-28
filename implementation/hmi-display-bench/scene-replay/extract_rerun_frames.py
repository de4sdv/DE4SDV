"""Extraction of the driving candidate's logged values per frame (INC-HMI-001 slice 10b, the replay).

    <rerun python> extract_rerun_frames.py <recording.rrd> <out frames.json>

Writes one JSON document: the recording's file name, size and SHA-256, the reader's version, its `frame` values and,
per frame, the logged values of the entities that the scene's translation reads, each under its entity path and
component name, verbatim as the reader returns them, with each row's `log_time`. Nothing is computed. Image columns
are never read: of the raw image only its format (the size) is kept. An entity that a frame does not log is left out
of that frame; an entity with more than one row in one frame refuses the whole recording.

Rerun's reader is a test-side tool (owner decision of 2026-11-27): it is imported here lazily and the script runs
only with the interpreter of the lane's own venv, never in the CI venv.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

#: The entities and components read, as the candidate's logger writes them (VisionPilot/modules/logging/src/
#: logger.cpp at 014e0e7a): images :54, AutoSteer points :86-89, boxes :106-111, fused values :115-116, filtered
#: cross-track error :117, path strip :140-143.
ENTITIES = {
    "/fusion/cipo/distance_m": ["Scalars:scalars"],
    "/fusion/cipo/velocity_ms": ["Scalars:scalars"],
    "/fusion/lateral/cte_m": ["Scalars:scalars"],
    "/bev/filtered_path": ["LineStrips2D:strips"],
    "/images/cropped/auto_steer_waypoints": ["Points2D:positions"],
    "/inference/auto_steer/num_waypoints": ["Scalars:scalars"],
    "/images/cropped/auto_speed_detections": ["Boxes2D:centers", "Boxes2D:half_sizes", "Boxes2D:labels"],
    "/images/raw": ["Image:format"],
}
FRAME = "frame"
LOG_TIME = "log_time"


class ExtractionError(ValueError):
    """A recording that the extraction refuses."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def extract(path: Path) -> dict:
    import pyarrow as pa
    import rerun
    from rerun.experimental import RrdReader

    components = sorted({component for names in ENTITIES.values() for component in names})
    stream = RrdReader(path).stream().filter(content=sorted(ENTITIES), components=components)
    frames: dict[int, dict] = {}
    for chunk in stream:
        entity = chunk.entity_path
        if entity not in ENTITIES or chunk.is_static:
            continue
        batch = chunk.to_record_batch()
        if FRAME not in batch.schema.names:
            raise ExtractionError(f"{entity}: a chunk without the frame timeline")
        frame_ids = batch.column(FRAME).to_pylist()
        log_times = (batch.column(LOG_TIME).cast(pa.int64()).to_pylist() if LOG_TIME in batch.schema.names
                     else [None] * batch.num_rows)
        wanted = [name for name in ENTITIES[entity] if name in batch.schema.names]
        columns = {name: batch.column(name).to_pylist() for name in wanted}
        for row, frame_id in enumerate(frame_ids):
            values = {name: columns[name][row] for name in wanted if columns[name][row] is not None}
            if not values:
                continue
            frame = frames.setdefault(frame_id, {})
            if entity in frame:
                raise ExtractionError(f"frame {frame_id}: {entity} has more than one row; the extraction takes "
                                      f"one row per entity per frame")
            if entity == "/images/raw":
                formats = values["Image:format"]
                if len(formats) != 1:
                    raise ExtractionError(f"frame {frame_id}: {entity} holds {len(formats)} image formats, not one")
                values = {"Image:format": formats[0]}
            frame[entity] = {"logTimeNs": log_times[row], **values}
    ids = sorted(frames)
    return {
        "extractor": {"script": "extract_rerun_frames.py", "rerunSdkVersion": rerun.__version__},
        "recording": {"file": path.name, "bytes": path.stat().st_size, "sha256": _sha256(path)},
        "frameIds": ids,
        "frames": [{"frame": frame_id, "entities": frames[frame_id]} for frame_id in ids],
    }


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: extract_rerun_frames.py <recording.rrd> <out frames.json>", file=sys.stderr)
        return 2
    try:
        document = extract(Path(argv[0]))
    except ExtractionError as error:
        print(f"refused: {error}", file=sys.stderr)
        return 1
    Path(argv[1]).write_text(json.dumps(document, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
