"""Tests of the scene file form of the HMI display's first look (INC-HMI-001 slice 10b).

Each refusal test builds its bad document from the good minimal fixture by one change, so it fails only on its own
rule. The model lines that each rule rests on are named in ../README.md. The fixtures are read with the plain json
module here, never with the module under test, so a fault of the module cannot hide in the good document.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import scene_form

FIXTURES = Path(__file__).resolve().parent / "fixtures"
MINIMAL = FIXTURES / "minimal.json"
NO_ACTED_ON = FIXTURES / "no-acted-on.json"
SCENE_ID = "own-lane-near"
ALL_MESSAGE_KEYS = ["captureTime", "lanePoints", "pathPoints", "sceneObjects", "actedOnObjectDistance",
                    "actedOnObjectSpeed"]


def _good() -> dict:
    assert MINIMAL.is_file(), f"the minimal fixture is missing: {MINIMAL}"
    return json.loads(MINIMAL.read_text(encoding="utf-8"))


def _message(document: dict, index: int = 0) -> dict:
    return document["scenes"][index]["message"]


def _second_scene(document: dict, scene_id: str, capture_time: float) -> dict:
    scene = json.loads(json.dumps(document["scenes"][0]))
    scene["sceneId"] = scene_id
    scene["message"]["captureTime"] = capture_time
    document["scenes"].append(scene)
    return document


def _refused(document: object, *words: str) -> str:
    with pytest.raises(scene_form.SceneFormError) as caught:
        scene_form.validate(document)
    text = str(caught.value)
    for word in words:
        assert word in text, f"the refusal does not name {word!r}: {text}"
    return text


def _reversed_keys(value: object) -> object:
    if isinstance(value, dict):
        return {key: _reversed_keys(value[key]) for key in reversed(list(value))}
    if isinstance(value, list):
        return [_reversed_keys(item) for item in value]
    return value


# ----- the good documents, and the canonical writer -----


def test_the_minimal_fixture_loads_with_every_field() -> None:
    document = scene_form.load(MINIMAL)
    assert document == _good()
    assert list(_message(document)) == ALL_MESSAGE_KEYS


def test_the_no_acted_on_fixture_loads_without_the_acted_on_pair() -> None:
    assert NO_ACTED_ON.is_file(), f"the fixture is missing: {NO_ACTED_ON}"
    document = scene_form.load(NO_ACTED_ON)
    assert document == json.loads(NO_ACTED_ON.read_text(encoding="utf-8"))
    for scene in document["scenes"]:
        assert "actedOnObjectDistance" not in scene["message"]
        assert "actedOnObjectSpeed" not in scene["message"]


@pytest.mark.parametrize("fixture", [MINIMAL, NO_ACTED_ON], ids=lambda path: path.name)
def test_dump_of_the_loaded_fixture_equals_its_bytes(fixture: Path) -> None:
    assert fixture.is_file(), f"the fixture is missing: {fixture}"
    assert scene_form.dump(scene_form.load(fixture)).encode("ascii") == fixture.read_bytes()


def test_dump_is_the_brief_form_with_one_trailing_newline() -> None:
    document = _good()
    expected = json.dumps(document, indent=1, ensure_ascii=True, allow_nan=False) + "\n"
    assert scene_form.dump(document) == expected


def test_dump_puts_the_keys_in_the_form_order() -> None:
    shuffled = _reversed_keys(_good())
    assert list(shuffled)[0] == "scenes", "the test document must start in another order"
    assert scene_form.dump(shuffled).encode("ascii") == MINIMAL.read_bytes()


def test_dump_writes_ascii_only() -> None:
    document = _good()
    document["source"]["detail"]["note"] = "caf\u00e9"
    text = scene_form.dump(document)
    assert text.isascii()
    assert "caf\\u00e9" in text


def test_dump_changes_no_value() -> None:
    document = _good()
    message = _message(document)
    message["captureTime"] = 123.456789012345
    message["lanePoints"][0]["ahead"] = 0.1 + 0.2
    message["pathPoints"][0]["left"] = 1e-9
    message["sceneObjects"][0]["objectPosition"]["left"] = -0.30000000000000004
    message["actedOnObjectDistance"] = 149.99999999999997
    message["actedOnObjectSpeed"] = -2.6000000000000001
    text = scene_form.dump(document)
    assert "0.30000000000000004" in text
    assert "149.99999999999997" in text
    again = json.loads(text)
    assert again == document
    assert _message(again)["lanePoints"][0]["ahead"] == 0.1 + 0.2


def test_dump_sorts_the_keys_of_the_detail() -> None:
    document = _good()
    document["source"]["detail"] = {"b": 1, "a": {"d": 2, "c": [{"f": 3, "e": 4}]}}
    text = scene_form.dump(document)
    assert text.index('"a"') < text.index('"b"')
    assert text.index('"c"') < text.index('"d"')
    assert text.index('"e"') < text.index('"f"')


def test_dump_refuses_an_invalid_document() -> None:
    document = _good()
    document["carrier"] = "another-carrier"
    with pytest.raises(scene_form.SceneFormError):
        scene_form.dump(document)


# ----- load: what only the file shows -----


def test_load_refuses_a_file_that_is_not_json(tmp_path: Path) -> None:
    path = tmp_path / "broken.json"
    path.write_text('{"carrier": ', encoding="ascii")
    with pytest.raises(scene_form.SceneFormError) as caught:
        scene_form.load(path)
    assert "broken.json" in str(caught.value)


def test_load_refuses_bytes_that_are_not_utf8(tmp_path: Path) -> None:
    path = tmp_path / "latin.json"
    path.write_bytes(MINIMAL.read_bytes().replace(b"minimal", b"minim\xe1l"))
    with pytest.raises(scene_form.SceneFormError) as caught:
        scene_form.load(path)
    assert "latin.json" in str(caught.value)


def test_load_refuses_a_repeated_key(tmp_path: Path) -> None:
    path = tmp_path / "twice.json"
    text = MINIMAL.read_text(encoding="ascii")
    once = '"ahead": 18.4,'
    assert text.count(once) == 1
    path.write_text(text.replace(once, once + ' "ahead": 99.0,'), encoding="ascii")
    with pytest.raises(scene_form.SceneFormError) as caught:
        scene_form.load(path)
    assert "ahead" in str(caught.value)


@pytest.mark.parametrize("constant", ["NaN", "Infinity", "-Infinity", "1e400"])
def test_load_refuses_a_number_in_the_file_that_is_not_finite(tmp_path: Path, constant: str) -> None:
    path = tmp_path / "constant.json"
    text = MINIMAL.read_text(encoding="ascii")
    assert text.count('"actedOnObjectSpeed": -2.6') == 1
    path.write_text(text.replace('"actedOnObjectSpeed": -2.6', f'"actedOnObjectSpeed": {constant}'), encoding="ascii")
    with pytest.raises(scene_form.SceneFormError) as caught:
        scene_form.load(path)
    assert "actedOnObjectSpeed" in str(caught.value)


# ----- the top level -----


def test_refuses_a_document_that_is_not_an_object() -> None:
    _refused([_good()], "document")


@pytest.mark.parametrize("key", ["carrier", "carrierVersion", "source", "scenes"])
def test_refuses_a_missing_top_level_key(key: str) -> None:
    document = _good()
    del document[key]
    _refused(document, key)


def test_refuses_an_extra_top_level_key() -> None:
    document = _good()
    document["valid"] = True
    _refused(document, "valid")


def test_refuses_another_carrier() -> None:
    document = _good()
    document["carrier"] = "de4sdv-hmi-display-scene"
    _refused(document, "carrier")


@pytest.mark.parametrize("version", [2, 0, True, 1.0, "1", None])
def test_refuses_another_carrier_version(version: object) -> None:
    document = _good()
    document["carrierVersion"] = version
    _refused(document, "carrierVersion")


@pytest.mark.parametrize("kind", ["simulator-truth", "Scripted-stand-in", "", 1])
def test_refuses_a_source_kind_outside_the_list(kind: object) -> None:
    document = _good()
    document["source"]["kind"] = kind
    _refused(document, "kind")


def test_accepts_both_source_kinds() -> None:
    for kind in ("scripted-stand-in", "recorded-run-replay"):
        document = _good()
        document["source"]["kind"] = kind
        scene_form.validate(document)


@pytest.mark.parametrize("detail", ["free text", [], None, 1])
def test_refuses_a_source_detail_that_is_not_an_object(detail: object) -> None:
    document = _good()
    document["source"]["detail"] = detail
    _refused(document, "detail")


@pytest.mark.parametrize("change", ["extra", "missing-kind", "missing-detail", "not-an-object"])
def test_refuses_source_keys_other_than_kind_and_detail(change: str) -> None:
    document = _good()
    if change == "extra":
        document["source"]["producer"] = "x"
        word = "producer"
    elif change == "missing-kind":
        del document["source"]["kind"]
        word = "kind"
    elif change == "missing-detail":
        del document["source"]["detail"]
        word = "detail"
    else:
        document["source"] = "scripted-stand-in"
        word = "source"
    _refused(document, word)


@pytest.mark.parametrize("value", [(1, 2), {1, 2}, float("nan"), float("inf"), b"bytes", object()],
                         ids=["tuple", "set", "nan", "inf", "bytes", "object"])
def test_refuses_a_source_detail_that_is_not_json(value: object) -> None:
    document = _good()
    document["source"]["detail"]["deep"] = [{"value": value}]
    _refused(document, "detail")


def test_refuses_a_source_detail_key_that_is_not_a_string() -> None:
    document = _good()
    document["source"]["detail"][1] = "one"
    _refused(document, "detail")


def test_refuses_empty_scenes() -> None:
    document = _good()
    document["scenes"] = []
    _refused(document, "scenes")


def test_refuses_scenes_that_are_not_a_list() -> None:
    document = _good()
    document["scenes"] = document["scenes"][0]
    _refused(document, "scenes")


# ----- the scene -----


def test_refuses_a_scene_that_is_not_an_object() -> None:
    document = _good()
    document["scenes"].append([SCENE_ID])
    _refused(document, "scenes[1]")


@pytest.mark.parametrize("change", ["extra", "missing-id", "missing-message"])
def test_refuses_scene_keys_other_than_scene_id_and_message(change: str) -> None:
    document = _good()
    scene = document["scenes"][0]
    if change == "extra":
        scene["id"] = 7
        _refused(document, SCENE_ID, "id")
    elif change == "missing-id":
        del scene["sceneId"]
        _refused(document, "scenes[0]", "sceneId")
    else:
        del scene["message"]
        _refused(document, SCENE_ID, "message")


@pytest.mark.parametrize("scene_id", ["Own-lane-near", "1st-scene", "own--lane", "own-lane-", "-own-lane", "own_lane",
                                      "own lane", "s-1", "level-2", "own-lane-2", "", 5, None])
def test_refuses_a_scene_id_of_another_shape(scene_id: object) -> None:
    document = _good()
    document["scenes"][0]["sceneId"] = scene_id
    _refused(document, "sceneId", repr(scene_id))


@pytest.mark.parametrize("scene_id", ["a", "own-lane-near", "scene2", "lane2-near", "closest-at-the-limit"])
def test_accepts_a_scene_id_of_the_form_shape(scene_id: str) -> None:
    document = _good()
    document["scenes"][0]["sceneId"] = scene_id
    scene_form.validate(document)


def test_refuses_a_repeated_scene_id() -> None:
    document = _second_scene(_good(), SCENE_ID, 100.1)
    _refused(document, SCENE_ID, "sceneId")


# ----- the message -----


def test_refuses_a_message_that_is_not_an_object() -> None:
    document = _good()
    document["scenes"][0]["message"] = [1, 2]
    _refused(document, SCENE_ID, "message")


@pytest.mark.parametrize("key", ["obstacleDistance", "valid", "objectId", "sampleTime", "captureTimeWall"])
def test_refuses_a_message_key_outside_the_closed_list(key: str) -> None:
    document = _good()
    _message(document)[key] = 1.0
    _refused(document, SCENE_ID, key)


@pytest.mark.parametrize("key", ["captureTime", "lanePoints", "pathPoints", "sceneObjects"])
def test_refuses_a_missing_required_message_key(key: str) -> None:
    document = _good()
    del _message(document)[key]
    _refused(document, SCENE_ID, key)


@pytest.mark.parametrize("key", ["lanePoints", "pathPoints", "sceneObjects"])
def test_refuses_a_point_or_object_list_that_is_not_a_list(key: str) -> None:
    document = _good()
    _message(document)[key] = {"ahead": 1.0, "left": 0.0}
    _refused(document, SCENE_ID, key)


def test_accepts_empty_point_and_object_lists() -> None:
    document = _good()
    message = _message(document)
    message["lanePoints"] = []
    message["pathPoints"] = []
    message["sceneObjects"] = []
    scene_form.validate(document)


# ----- numbers -----

NUMBER_PLACES = ["captureTime", "lane-ahead", "path-left", "object-ahead", "distance", "speed"]


def _put(document: dict, place: str, value: object) -> str:
    """Write value at one number place of the first scene; return the field name the refusal must name."""
    message = _message(document)
    if place == "captureTime":
        message["captureTime"] = value
        return "captureTime"
    if place == "lane-ahead":
        message["lanePoints"][0]["ahead"] = value
        return "lanePoints[0].ahead"
    if place == "path-left":
        message["pathPoints"][0]["left"] = value
        return "pathPoints[0].left"
    if place == "object-ahead":
        message["sceneObjects"][0]["objectPosition"]["ahead"] = value
        return "sceneObjects[0].objectPosition.ahead"
    if place == "distance":
        message["actedOnObjectDistance"] = value
        return "actedOnObjectDistance"
    message["actedOnObjectSpeed"] = value
    return "actedOnObjectSpeed"


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")], ids=["nan", "inf", "-inf"])
@pytest.mark.parametrize("place", NUMBER_PLACES)
def test_refuses_a_number_that_is_not_finite(place: str, value: float) -> None:
    document = _good()
    field = _put(document, place, value)
    _refused(document, SCENE_ID, field)


@pytest.mark.parametrize("place", NUMBER_PLACES)
def test_refuses_a_string_number(place: str) -> None:
    document = _good()
    field = _put(document, place, "18.4")
    _refused(document, SCENE_ID, field)


@pytest.mark.parametrize("value", [True, False])
@pytest.mark.parametrize("place", NUMBER_PLACES)
def test_refuses_a_boolean_as_a_number(place: str, value: bool) -> None:
    document = _good()
    field = _put(document, place, value)
    _refused(document, SCENE_ID, field)


@pytest.mark.parametrize("place", NUMBER_PLACES)
def test_refuses_null_as_a_number(place: str) -> None:
    document = _good()
    field = _put(document, place, None)
    _refused(document, SCENE_ID, field)


def test_accepts_integers_where_the_model_has_a_quantity() -> None:
    document = _good()
    for place in NUMBER_PLACES:
        _put(document, place, 5 if place != "speed" else -3)
    scene_form.validate(document)


@pytest.mark.parametrize("level", [1.0, True, "1", None, float("nan")], ids=["float", "bool", "string", "null", "nan"])
def test_refuses_a_level_that_is_not_an_integer(level: object) -> None:
    document = _good()
    _message(document)["sceneObjects"][0]["level"] = level
    _refused(document, SCENE_ID, "sceneObjects[0].level")


def test_accepts_any_integer_level() -> None:
    document = _good()
    for level in (2, 0, 7, -1):
        _message(document)["sceneObjects"][0]["level"] = level
        scene_form.validate(document)


# ----- points and objects -----


@pytest.mark.parametrize("where", ["lanePoints[0]", "pathPoints[0]", "sceneObjects[0].objectPosition"])
@pytest.mark.parametrize("change", ["extra", "missing-ahead", "missing-left", "not-an-object"])
def test_refuses_point_keys_other_than_ahead_and_left(where: str, change: str) -> None:
    document = _good()
    message = _message(document)
    if where == "sceneObjects[0].objectPosition":
        holder, key = message["sceneObjects"][0], "objectPosition"
    else:
        holder, key = message[where[:-3]], 0
    if change == "extra":
        holder[key]["up"] = 0.0
        word = "up"
    elif change == "missing-ahead":
        del holder[key]["ahead"]
        word = "ahead"
    elif change == "missing-left":
        del holder[key]["left"]
        word = "left"
    else:
        holder[key] = [1.0, 0.0]
        word = where
    _refused(document, SCENE_ID, where, word)


@pytest.mark.parametrize("change", ["extra", "missing-position", "missing-level", "not-an-object"])
def test_refuses_object_keys_other_than_position_and_level(change: str) -> None:
    document = _good()
    objects = _message(document)["sceneObjects"]
    if change == "extra":
        objects[0]["objectId"] = 4
        word = "objectId"
    elif change == "missing-position":
        del objects[0]["objectPosition"]
        word = "objectPosition"
    elif change == "missing-level":
        del objects[0]["level"]
        word = "level"
    else:
        objects[0] = 1
        word = "sceneObjects[0]"
    _refused(document, SCENE_ID, word)


# ----- the object that the system acts on -----


def test_refuses_a_distance_without_a_speed() -> None:
    document = _good()
    del _message(document)["actedOnObjectSpeed"]
    _refused(document, SCENE_ID, "actedOnObjectSpeed")


def test_refuses_a_speed_without_a_distance() -> None:
    document = _good()
    del _message(document)["actedOnObjectDistance"]
    _refused(document, SCENE_ID, "actedOnObjectDistance")


# REQ-HMI terms (hmi_display_needs_requirements.sysml, termsHmiDisplayRequirements): an object that the system acts on is valid at a
# distance below 150 m; a scene whose closest object lies at 150 m or more, 150 m included, has none.
@pytest.mark.parametrize("distance", [150, 150.0, 150.00000000000003, 200.0, 1e9])
def test_refuses_a_distance_at_or_beyond_150_m(distance: float) -> None:
    document = _good()
    _message(document)["actedOnObjectDistance"] = distance
    _refused(document, SCENE_ID, "actedOnObjectDistance")


@pytest.mark.parametrize("distance", [-0.1, -1e-9, -150.0])
def test_refuses_a_negative_distance(distance: float) -> None:
    document = _good()
    _message(document)["actedOnObjectDistance"] = distance
    _refused(document, SCENE_ID, "actedOnObjectDistance")


@pytest.mark.parametrize("distance", [0, 0.0, 1e-9, 149.99, 149.99999999999997])
def test_accepts_a_distance_from_0_m_to_below_150_m(distance: float) -> None:
    document = _good()
    _message(document)["actedOnObjectDistance"] = distance
    scene_form.validate(document)


# ----- capture times -----


@pytest.mark.parametrize("later", [100.0, 99.9, -1.0], ids=["equal", "earlier", "negative"])
def test_refuses_a_capture_time_that_does_not_increase(later: float) -> None:
    document = _second_scene(_good(), "own-lane-mid", later)
    _refused(document, "own-lane-mid", "captureTime")


def test_accepts_strictly_increasing_capture_times() -> None:
    document = _second_scene(_good(), "own-lane-mid", 100.1)
    document = _second_scene(document, "own-lane-far", 100.2)
    scene_form.validate(document)
