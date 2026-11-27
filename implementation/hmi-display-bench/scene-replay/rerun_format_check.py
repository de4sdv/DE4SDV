"""Format check of the driving candidate's Rerun recordings (INC-HMI-001 slice 10b, the replay).

    <rerun python> rerun_format_check.py <file.rrd> [<file.rrd> ...]

Prints one JSON report to stdout: the reader's version and, per file named on the command line and in that order,
its size and SHA-256, the recording stores, every timeline with its type and range, every entity path with its
archetypes, components, row count and the number of `frame` values that have it, the first three rows of each scalar
entity, the minimum and maximum of the fused closest object's distance, the set of detection labels and the number of
frames with a detection. It reads only the files named; it computes nothing of its own beyond these counts.

Rerun's reader is a test-side tool (owner decision of 2026-11-27): it is imported here, never in the CI venv, and the
script runs only with the interpreter of the lane's own venv.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

#: The entity paths that the candidate's logger writes (VisionPilot/modules/logging/src/logger.cpp at 014e0e7a,
#: lines 115 and 106), in the reader's own form with the leading slash.
FUSED_DISTANCE = "/fusion/cipo/distance_m"
DETECTIONS = "/images/cropped/auto_speed_detections"
DETECTION_LABELS = "Boxes2D:labels"
SCALARS = "rerun.archetypes.Scalars"
FRAME = "frame"
FIRST_ROWS = 3


def _field_meta(field) -> dict:
    return {key.decode(): value.decode() for key, value in (field.metadata or {}).items()}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _index_values(batch, name: str) -> list:
    import pyarrow as pa

    column = batch.column(name)
    if pa.types.is_timestamp(column.type) or pa.types.is_duration(column.type):
        column = column.cast(pa.int64())
    return column.to_pylist()


def check_file(path: Path) -> dict:
    from rerun.experimental import RrdReader

    reader = RrdReader(path)
    entry: dict = {
        "path": str(path),
        "bytes": path.stat().st_size,
        "sha256": _sha256(path),
        "recordings": [{"applicationId": store.application_id, "recordingId": store.recording_id}
                       for store in reader.recordings()],
        "blueprints": len(reader.blueprints()),
    }
    timelines: dict = {}
    entities: dict = {}
    scalar_rows: dict = {}
    labels: set = set()
    detection_frames: set = set()
    for chunk in reader.stream().to_chunks():
        batch = chunk.to_record_batch()
        entity = entities.setdefault(chunk.entity_path, {"static": chunk.is_static, "archetypes": set(),
                                                         "components": set(), "rows": 0, "frames": set()})
        entity["static"] = entity["static"] and chunk.is_static
        entity["rows"] += chunk.num_rows
        frames = None
        data_columns = []
        for field in batch.schema:
            meta = _field_meta(field)
            kind = meta.get("rerun:kind")
            if kind == "index":
                values = _index_values(batch, field.name)
                timeline = timelines.setdefault(field.name, {"type": str(field.type), "values": set()})
                timeline["values"].update(value for value in values if value is not None)
                if field.name == FRAME:
                    frames = values
            elif kind == "data":
                entity["archetypes"].add(meta.get("rerun:archetype", ""))
                entity["components"].add(meta.get("rerun:component", field.name))
                data_columns.append(field.name)
        if frames is not None:
            entity["frames"].update(value for value in frames if value is not None)
        if chunk.entity_path == DETECTIONS and DETECTION_LABELS in batch.schema.names:
            for index, row in enumerate(batch.column(DETECTION_LABELS).to_pylist()):
                if row:
                    labels.update(row)
                    if frames is not None:
                        detection_frames.add(frames[index])
        if frames is not None and data_columns and entity["archetypes"] == {SCALARS}:
            for index, frame in enumerate(frames):
                scalar_rows.setdefault(chunk.entity_path, []).append(
                    {"frame": frame, "values": batch.column(data_columns[0])[index].as_py()})
    entry["timelines"] = {name: {"type": value["type"], "min": min(value["values"], default=None),
                                 "max": max(value["values"], default=None), "values": len(value["values"])}
                          for name, value in sorted(timelines.items())}
    entry["entities"] = {path: {"static": value["static"], "archetypes": sorted(value["archetypes"]),
                                "components": sorted(value["components"]), "rows": value["rows"],
                                "frames": len(value["frames"])}
                         for path, value in sorted(entities.items())}
    entry["scalarFirstRows"] = {path: sorted(rows, key=lambda row: row["frame"])[:FIRST_ROWS]
                                for path, rows in sorted(scalar_rows.items())}
    distances = [value for row in scalar_rows.get(FUSED_DISTANCE, []) for value in row["values"]]
    entry["fusedDistance"] = ({"entity": FUSED_DISTANCE, "min": min(distances), "max": max(distances)}
                              if distances else None)
    entry["detections"] = {"entity": DETECTIONS, "labels": sorted(labels),
                           "framesWithADetection": len(detection_frames)}
    return entry


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: rerun_format_check.py <file.rrd> [<file.rrd> ...]", file=sys.stderr)
        return 2
    import rerun

    report = {"reader": {"rerunSdkVersion": rerun.__version__, "python": sys.version.split()[0]},
              "files": [check_file(Path(name)) for name in argv]}
    print(json.dumps(report, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
