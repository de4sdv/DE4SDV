"""The declared frame selection of the replay (INC-HMI-001 slice 10b): which frames of a recording become scenes.

A rule fixed before any frame is looked at, never chosen by looking at images. From the frames that have a scene
(a frame without a fused value has none and is skipped before), per recording:

1. the first frame with an object that the system acts on;
2. the frame with the most scene objects;
3. the first frame with an object of level 2;
4. the first frame without an object that the system acts on;
5. the first frame without a scene object.

"First" is the lowest frame id, and ties go to the lowest frame id. A frame that several items pick is taken once;
at most six frames are taken, in frame order.
"""

from __future__ import annotations

MAX_FRAMES = 6
RULE = ("first frame with an acted-on object; the frame with the most scene objects; first frame with a level-2 "
        "object; first frame without an acted-on object; first frame without a scene object; ties to the lowest "
        "frame id; at most six, in frame order; frames without a fused value skipped")


def _first(candidates: list[tuple[int, dict]], keep) -> int | None:
    return next((frame for frame, message in candidates if keep(message)), None)


def select(candidates: list[tuple[int, dict]]) -> list[tuple[int, dict]]:
    """The selected (frame id, message) pairs, in frame order."""
    ordered = sorted(candidates, key=lambda item: item[0])
    picks = [
        _first(ordered, lambda message: "actedOnObjectDistance" in message),
        max(ordered, key=lambda item: (len(item[1]["sceneObjects"]), -item[0]))[0] if ordered else None,
        _first(ordered, lambda message: any(item["level"] == 2 for item in message["sceneObjects"])),
        _first(ordered, lambda message: "actedOnObjectDistance" not in message),
        _first(ordered, lambda message: not message["sceneObjects"]),
    ]
    chosen = sorted({frame for frame in picks if frame is not None})[:MAX_FRAMES]
    by_frame = dict(ordered)
    return [(frame, by_frame[frame]) for frame in chosen]
