"""The scene file form of the HMI display's first look (INC-HMI-001 slice 10b): load, validate, one canonical writer.

The file carries scenes from a scene source (the scripted stand-in, a replay of a recorded run) to the render harness
of the first look. Its message is the display's own form, DisplaySceneMessage, field for field; ../README.md names
the model lines of every field and rule. The form changes no value: nothing is rounded, filled in or left out.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

CARRIER = "de4sdv-hmi-display-scene-file"
CARRIER_VERSION = 1
SOURCE_KINDS = ("scripted-stand-in", "recorded-run-replay")
TOP_KEYS = ("carrier", "carrierVersion", "source", "scenes")
SOURCE_KEYS = ("kind", "detail")
SCENE_KEYS = ("sceneId", "message")
#: The closed list of the message's keys, in the writer's order; the first four are required.
MESSAGE_KEYS = ("captureTime", "lanePoints", "pathPoints", "sceneObjects", "actedOnObjectDistance",
                "actedOnObjectSpeed")
REQUIRED_MESSAGE_KEYS = MESSAGE_KEYS[:4]
ACTED_ON_KEYS = MESSAGE_KEYS[4:]
POINT_KEYS = ("ahead", "left")
OBJECT_KEYS = ("objectPosition", "level")
#: An object that the system acts on is valid at a distance below 150 m; 150 m itself has none.
ACTED_ON_DISTANCE_LIMIT_M = 150.0
#: Lower-case letters and digits in segments joined by single hyphens; every segment starts with a letter.
SCENE_ID = re.compile(r"[a-z][a-z0-9]*(?:-[a-z][a-z0-9]*)*")


class SceneFormError(ValueError):
    """The one exception type of every refusal of the form."""


def _keys(value: dict, expected: tuple[str, ...], where: str, required: tuple[str, ...] | None = None) -> None:
    required = expected if required is None else required
    extra = [key for key in value if key not in expected]
    if extra:
        raise SceneFormError(f"{where}: keys outside {', '.join(expected)}: {', '.join(map(str, extra))}")
    missing = [key for key in required if key not in value]
    if missing:
        raise SceneFormError(f"{where}: missing {', '.join(missing)}")


def _object(value: object, where: str) -> dict:
    if not isinstance(value, dict):
        raise SceneFormError(f"{where}: must be an object, got {type(value).__name__}")
    return value


def _list(value: object, where: str) -> list:
    if not isinstance(value, list):
        raise SceneFormError(f"{where}: must be a list, got {type(value).__name__}")
    return value


def _number(value: object, where: str) -> float:
    if isinstance(value, bool):
        raise SceneFormError(f"{where}: must be a number, got a boolean {value!r}")
    if not isinstance(value, (int, float)):
        raise SceneFormError(f"{where}: must be a number, got {value!r}")
    if not math.isfinite(value):
        raise SceneFormError(f"{where}: must be finite, got {value!r}")
    return value


def _json_only(value: object, where: str) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise SceneFormError(f"{where}: keys must be strings, got {key!r}")
            _json_only(item, f"{where}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _json_only(item, f"{where}[{index}]")
    elif isinstance(value, float):
        if not math.isfinite(value):
            raise SceneFormError(f"{where}: must be finite, got {value!r}")
    elif value is not None and not isinstance(value, (str, int)):
        raise SceneFormError(f"{where}: must be JSON, got {type(value).__name__}")


def _point(value: object, where: str) -> None:
    point = _object(value, where)
    _keys(point, POINT_KEYS, where)
    for key in POINT_KEYS:
        _number(point[key], f"{where}.{key}")


def _scene_object(value: object, where: str) -> None:
    item = _object(value, where)
    _keys(item, OBJECT_KEYS, where)
    _point(item["objectPosition"], f"{where}.objectPosition")
    level = item["level"]
    if type(level) is not int:
        raise SceneFormError(f"{where}.level: must be an integer, got {level!r}")


def _message(value: object, label: str) -> float:
    message = _object(value, f"{label}: message")
    _keys(message, MESSAGE_KEYS, f"{label}: message", REQUIRED_MESSAGE_KEYS)
    capture_time = _number(message["captureTime"], f"{label}: captureTime")
    for key in ("lanePoints", "pathPoints"):
        for index, point in enumerate(_list(message[key], f"{label}: {key}")):
            _point(point, f"{label}: {key}[{index}]")
    for index, item in enumerate(_list(message["sceneObjects"], f"{label}: sceneObjects")):
        _scene_object(item, f"{label}: sceneObjects[{index}]")
    present = [key for key in ACTED_ON_KEYS if key in message]
    if len(present) == 1:
        absent = ACTED_ON_KEYS[1 - ACTED_ON_KEYS.index(present[0])]
        raise SceneFormError(f"{label}: {present[0]} without {absent}: both or neither")
    if present:
        distance = _number(message["actedOnObjectDistance"], f"{label}: actedOnObjectDistance")
        _number(message["actedOnObjectSpeed"], f"{label}: actedOnObjectSpeed")
        if not 0 <= distance < ACTED_ON_DISTANCE_LIMIT_M:
            raise SceneFormError(f"{label}: actedOnObjectDistance: must be at least 0 m and below 150 m, "
                                 f"got {distance!r}")
    return capture_time


def validate(document: object) -> None:
    """Refuse, with SceneFormError, every document that is not the form; return None for one that is."""
    top = _object(document, "document")
    _keys(top, TOP_KEYS, "document")
    if top["carrier"] != CARRIER:
        raise SceneFormError(f"carrier: must be {CARRIER!r}, got {top['carrier']!r}")
    if type(top["carrierVersion"]) is not int or top["carrierVersion"] != CARRIER_VERSION:
        raise SceneFormError(f"carrierVersion: must be {CARRIER_VERSION}, got {top['carrierVersion']!r}")
    source = _object(top["source"], "source")
    _keys(source, SOURCE_KEYS, "source")
    if not isinstance(source["kind"], str) or source["kind"] not in SOURCE_KINDS:
        raise SceneFormError(f"source.kind: must be one of {', '.join(SOURCE_KINDS)}, got {source['kind']!r}")
    _json_only(_object(source["detail"], "source.detail"), "source.detail")
    scenes = _list(top["scenes"], "scenes")
    if not scenes:
        raise SceneFormError("scenes: must hold at least one scene")
    seen: set[str] = set()
    last_time: float | None = None
    for index, value in enumerate(scenes):
        where = f"scenes[{index}]"
        scene = _object(value, where)
        scene_id = scene.get("sceneId")
        label = f"{where} (scene {scene_id!r})" if "sceneId" in scene else where
        _keys(scene, SCENE_KEYS, label)
        if not isinstance(scene_id, str) or not SCENE_ID.fullmatch(scene_id):
            raise SceneFormError(f"{where}: sceneId: must be lower-case letters and digits in segments joined by "
                                 f"single hyphens, each segment starting with a letter, got {scene_id!r}")
        if scene_id in seen:
            raise SceneFormError(f"{label}: sceneId: repeated in the file")
        seen.add(scene_id)
        capture_time = _message(scene["message"], label)
        if last_time is not None and not capture_time > last_time:
            raise SceneFormError(f"{label}: captureTime: must be later than the scene before ({last_time!r}), "
                                 f"got {capture_time!r}")
        last_time = capture_time


def _no_repeated_keys(pairs: list[tuple[str, object]]) -> dict:
    keys = [key for key, _ in pairs]
    repeated = sorted({key for key in keys if keys.count(key) > 1})
    if repeated:
        raise SceneFormError(f"an object repeats the key {', '.join(repeated)}")
    return dict(pairs)


def load(path: str | Path) -> dict:
    """Read one scene file, validate it and return the document as plain JSON values."""
    path = Path(path)
    try:
        text = path.read_bytes().decode("utf-8")
        document = json.loads(text, object_pairs_hook=_no_repeated_keys)
    except SceneFormError as error:
        raise SceneFormError(f"{path}: {error}") from None
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise SceneFormError(f"{path}: not a JSON document in UTF-8: {error}") from None
    try:
        validate(document)
    except SceneFormError as error:
        raise SceneFormError(f"{path}: {error}") from None
    return document


def _sorted_json(value: object) -> object:
    if isinstance(value, dict):
        return {key: _sorted_json(value[key]) for key in sorted(value)}
    if isinstance(value, list):
        return [_sorted_json(item) for item in value]
    return value


def _canonical_point(point: dict) -> dict:
    return {key: point[key] for key in POINT_KEYS}


def _canonical_message(message: dict) -> dict:
    out: dict = {}
    for key in MESSAGE_KEYS:
        if key not in message:
            continue
        if key in ("lanePoints", "pathPoints"):
            out[key] = [_canonical_point(point) for point in message[key]]
        elif key == "sceneObjects":
            out[key] = [{"objectPosition": _canonical_point(item["objectPosition"]), "level": item["level"]}
                        for item in message[key]]
        else:
            out[key] = message[key]
    return out


def dump(document: dict) -> str:
    """The one canonical writer: validate, put the keys in the form's order, and write the JSON text."""
    validate(document)
    canonical = {
        "carrier": document["carrier"],
        "carrierVersion": document["carrierVersion"],
        "source": {"kind": document["source"]["kind"], "detail": _sorted_json(document["source"]["detail"])},
        "scenes": [{"sceneId": scene["sceneId"], "message": _canonical_message(scene["message"])}
                   for scene in document["scenes"]],
    }
    return json.dumps(canonical, indent=1, ensure_ascii=True, allow_nan=False) + "\n"
