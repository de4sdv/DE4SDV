"""Write the six scripted stand-in scenes of the HMI display's first look (INC-HMI-001 slice 10b).

The scenes are scripted for the first look: they are no perception of the driving candidate, not the simulator's
record of a scene and not representative of a run. The table below is the data, and scene_form.dump, the form's
one canonical writer, writes it to scenes/first-look-stand-in.json. ../scene-form/README.md describes the form.

    python make_first_look_scenes.py            # write the scene file
    python make_first_look_scenes.py --check    # exit 1 when the committed file differs from what it would write
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scene-form"))

import scene_form  # noqa: E402  (the form's folder is put on the path just above)

SCENE_FILE = HERE / "scenes" / "first-look-stand-in.json"
SOURCE_KIND = "scripted-stand-in"
SOURCE_DETAIL = {
    "what": "scripted stand-in scenes for the first look",
    "not": "not a perception of the driving candidate and not the simulator's record of a scene",
    "times": "scripted simulation seconds; no timing meaning",
}
#: Common to all six scenes: lane points along the lane centre, at left 0 m, for ahead 5 m, 15 m, ..., 155 m in
#: increasing order, as the driving candidate's lane points are its lane waypoints down the middle of its lane; path
#: points at left 0 m for ahead 2 m, 4 m, ..., 100 m. Points are (ahead m, left m).
LANE_POINTS = [(float(ahead), 0.0) for ahead in range(5, 156, 10)]
PATH_POINTS = [(float(ahead), 0.0) for ahead in range(2, 101, 2)]
#: One row per scene, in scene order:
#: - sceneId;
#: - captureTime in scripted simulation seconds, one scene per 0.1 s, with no timing meaning;
#: - sceneObjects as (ahead in m, left in m, level), level 1 for the same lane and 2 for the adjacent lane;
#: - the object that the system acts on, as (actedOnObjectDistance in m, actedOnObjectSpeed in m/s, negative while
#:   it approaches), or None for a scene that has none. The distance equals an object's ahead here for readability
#:   only: the form does not tie the two.
SCENES = (
    ("own-lane-near", 100.0, [(18.4, 0.2, 1), (35.0, 3.5, 2)], (18.4, -2.6)),
    ("own-lane-mid", 100.1, [(46.7, -0.3, 1), (70.0, -3.4, 2), (60.0, -7.0, 3)], (46.7, 1.3)),
    ("own-lane-far", 100.2, [(97.2, 0.4, 1), (120.0, 3.6, 2)], (97.2, -0.08)),
    ("cut-in-adjacent-lane", 100.3, [(55.0, 0.0, 1), (22.3, 2.1, 2)], (22.3, -4.1)),
    ("closest-at-the-limit", 100.4, [(150.0, 0.0, 1)], None),
    ("no-object", 100.5, [], None),
)


def document() -> dict:
    """The scene file's document, built from the table."""
    scenes = []
    for scene_id, capture_time, objects, acted_on in SCENES:
        scene_objects = [{"objectPosition": {"ahead": ahead, "left": left}, "level": level}
                         for ahead, left, level in objects]
        message = {
            "captureTime": capture_time,
            "lanePoints": [{"ahead": ahead, "left": left} for ahead, left in LANE_POINTS],
            "pathPoints": [{"ahead": ahead, "left": left} for ahead, left in PATH_POINTS],
            "sceneObjects": scene_objects,
        }
        if acted_on is not None:
            message["actedOnObjectDistance"], message["actedOnObjectSpeed"] = acted_on
        scenes.append({"sceneId": scene_id, "message": message})
    return {
        "carrier": scene_form.CARRIER,
        "carrierVersion": scene_form.CARRIER_VERSION,
        "source": {"kind": SOURCE_KIND, "detail": dict(SOURCE_DETAIL)},
        "scenes": scenes,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true",
                        help="write nothing; exit 1 when the file differs from what the generator would write")
    parser.add_argument("--out", type=Path, default=SCENE_FILE, help="the scene file (default: %(default)s)")
    args = parser.parse_args(argv)
    text = scene_form.dump(document()).encode("ascii")
    if args.check:
        if not args.out.is_file() or args.out.read_bytes() != text:
            print(f"{args.out}: differs from what {Path(__file__).name} writes; run it to write the file again")
            return 1
        print(f"{args.out}: up to date")
        return 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
