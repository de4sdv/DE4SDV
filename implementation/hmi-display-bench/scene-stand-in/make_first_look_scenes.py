"""Write the six scripted stand-in scenes of the HMI display's first look (INC-HMI-001 slice 10b).

The scenes are scripted for the first look: they are no perception of the driving candidate, not the simulator's
record of a scene and not representative of a run. The table below is the data, and scene_form.dump, the form's
one canonical writer, writes it to scenes/first-look-stand-in.json. ../scene-form/README.md describes the form.

    python make_first_look_scenes.py
"""

from __future__ import annotations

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
#: One row per scene, in scene order:
#: - sceneId;
#: - captureTime in scripted simulation seconds, one scene per 0.1 s, with no timing meaning;
#: - the object that the system acts on, as (actedOnObjectDistance in m, actedOnObjectSpeed in m/s, negative while
#:   it approaches), or None for a scene that has none.
SCENES = (
    ("own-lane-near", 100.0, (18.4, -2.6)),
    ("own-lane-mid", 100.1, (46.7, 1.3)),
    ("own-lane-far", 100.2, (97.2, -0.08)),
    ("cut-in-adjacent-lane", 100.3, (22.3, -4.1)),
    ("closest-at-the-limit", 100.4, None),
    ("no-object", 100.5, None),
)


def document() -> dict:
    """The scene file's document, built from the table."""
    scenes = []
    for scene_id, capture_time, acted_on in SCENES:
        message = {"captureTime": capture_time, "lanePoints": [], "pathPoints": [], "sceneObjects": []}
        if acted_on is not None:
            message["actedOnObjectDistance"], message["actedOnObjectSpeed"] = acted_on
        scenes.append({"sceneId": scene_id, "message": message})
    return {
        "carrier": scene_form.CARRIER,
        "carrierVersion": scene_form.CARRIER_VERSION,
        "source": {"kind": SOURCE_KIND, "detail": dict(SOURCE_DETAIL)},
        "scenes": scenes,
    }


def main() -> int:
    SCENE_FILE.parent.mkdir(parents=True, exist_ok=True)
    SCENE_FILE.write_bytes(scene_form.dump(document()).encode("ascii"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
