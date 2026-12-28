# Scene file form (INC-HMI-001, slice 10b, first look)

Status: draft, not yet validated.

## The problem

The first look shows the scene drawing app's own drawing of a scene on a
test host. Its scenes come from more than one source: the scripted stand-in
and, later, a replay of a recorded run. The render harness reads what the
sources write. If each source wrote its own format, the harness would read
several. Each format could then carry a value or a field that the model
does not give.

This folder holds the one file form for these scenes: a validator, a loader
and one canonical writer, `scene_form.py`, with its tests. Every producer
writes through `dump`, so the same scenes give the same bytes.

The file is a carrier of System 2, the test environment. It is not the
bench's contract. On the bench, the scene travels as the Data Tunnel topic
of [`sceneTopicToIVIOverDataTunnel`](../../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_physical_software_realization.sysml), which is built
later. The message inside the file is the display's own form,
`DisplaySceneMessage`, field for field.

## Model elements it carries

The [HMI design](../../../textual-notation-of-model/packages/shared-assets/hmi/)
uses the [shared display boundary](../../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_system.sysml)
and the [verification cases](../../../textual-notation-of-model/packages/shared-assets/verification/hmi_verification.sysml).

- `DisplaySceneMessage` in `hmi_display_physical_software_realization.sysml`:
  `lanePoints` and `pathPoints`, each `DisplayScenePoint[0..*] ordered`, and
  `sceneObjects : DisplaySceneObject[0..*]`.
- From [`DisplaySceneInput`](../../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_functional_architecture.sysml):
  `captureTime`, `actedOnObjectDistance [0..1]` and `actedOnObjectSpeed [0..1]`.
- `DisplayScenePoint` in the realization: `ahead` and `left`, in m.
- `DisplaySceneObject` in the realization:
  `objectPosition` and `level`, an integer. `level` is 1 for the same lane,
  2 for the adjacent lane, "and any other class as the scene gives it".
- MAP-HMI-SCENE (`sceneIngressMappingRecord` in the realization): the fields
  (`softwareContractField`) and units (`dataTypeAndUnit`). Capture time is
  in simulation seconds, and positions and distance are in m.
  Closest-object speed is in m/s,
  negative while it approaches. The rate is one scene per 0.1 s of
  simulation time (`timingQualityAndState`), which the form does not check.
  The `transformationRule` specifies "none on the path".
- The term "object that the system acts on"
  in [`termsHmiDisplayRequirements`](../../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_needs_requirements.sysml): valid below 150 m. A
  scene whose closest object lies at 150 m or more (150 m included) has
  none.

`DisplaySceneMessage::obstacleDistance` is the COVESA VSS typing of
the same distance at the port. Its value is the inherited
`actedOnObjectDistance` in m. The file carries the distance once, as
`actedOnObjectDistance`, and has no `obstacleDistance` key.

## The form (carrier version 1)

One JSON document per file:

```json
{
 "carrier": "de4sdv-hmi-display-scene-file",
 "carrierVersion": 1,
 "source": {"kind": "scripted-stand-in", "detail": {}},
 "scenes": [
  {
   "sceneId": "own-lane-near",
   "message": {
    "captureTime": 100.0,
    "lanePoints": [{"ahead": 5.0, "left": 1.75}],
    "pathPoints": [{"ahead": 2.0, "left": 0.0}],
    "sceneObjects": [
     {"objectPosition": {"ahead": 18.4, "left": 0.2}, "level": 1}
    ],
    "actedOnObjectDistance": 18.4,
    "actedOnObjectSpeed": -2.6
   }
  }
 ]
}
```

The validator refuses every document that breaks one of these rules:

- The top level has exactly the keys `carrier`, `carrierVersion`, `source`
  and `scenes`; `carrier` is `de4sdv-hmi-display-scene-file` and
  `carrierVersion` the integer 1.
- `source` has exactly `kind` and `detail`. `kind` is
  `scripted-stand-in` or `recorded-run-replay`. `detail` is an object of
  JSON values that the producer defines; the form reads nothing in it.
- `scenes` is a list of at least one scene. Each scene has exactly
  `sceneId` and `message`.
- `sceneId` is unique in the file and uses lower-case letters and digits in
  single-hyphen segments. Each segment starts with a letter. For example,
  `own-lane-near` and `scene2` are valid scene ids, while `s-1` and
  `Own-lane` are not.
- `message` keys come only from the closed list `captureTime`,
  `lanePoints`, `pathPoints`, `sceneObjects`, `actedOnObjectDistance` and
  `actedOnObjectSpeed`. The first four are required; an empty list is
  allowed (`[0..*]`).
- Each point has exactly `ahead` and `left`; each object exactly
  `objectPosition` and `level`.
- Every number is finite: no NaN, no infinity, no number written as a
  string, no boolean as a number, no null. `level` is an integer, never
  `1.0`.
- `actedOnObjectDistance` and `actedOnObjectSpeed` are both present or both
  absent. `DisplaySceneMessage` carries both values when the scene has
  an object that the system acts on. When present, the distance is at
  least 0 m and below 150 m.
- `captureTime` increases strictly from each scene to the next. The newest
  input value has the latest time
  ("Time of a value" in `termsHmiDisplayRequirements`).

The loader also refuses non-JSON files, invalid Unicode text, or objects
with repeated keys. A repeated key would otherwise let the last value
replace the first unseen.

## Use

- `scene_form.load(path)` reads a file, validates it and returns the
  document as plain JSON values.
- `scene_form.validate(document)` checks a document built in memory.
- `scene_form.dump(document)` validates the document and returns the one
  canonical text with one trailing newline. It calls `json.dumps(...,
  indent=1, ensure_ascii=True, allow_nan=False)` with the form's key order
  and sorted `detail` keys. A producer writes this text to its file as it
  is.
- Every refusal raises `scene_form.SceneFormError`, whose message names the
  scene (by index and scene id) and the field.

The form changes no value: it rounds nothing, fills in nothing and drops
nothing. A number is written back as Python's shortest text that reads as
the same value, and an integer stays an integer.

## Tests

`tests/test_scene_form.py` holds one refusal test for each rule above. Each
builds its bad document from the good fixture `tests/fixtures/minimal.json`
(one scene with every field) by one change. A further test checks that
`dump(load(f))` reproduces each fixture byte-for-byte. Those fixtures are
`minimal.json` and `no-acted-on.json` (scenes without an object that the
system acts on). `tests/test_suite_registration.py` pins this bench's entry
in `tools/run_bench_unit_tests.py`.

From the repository root:

```bash
PYTHONPATH=implementation/hmi-display-bench/scene-form \
  python -m pytest -q implementation/hmi-display-bench/scene-form/tests
```

`python tools/run_bench_unit_tests.py` runs the same tests in the suite
`hmi-display-bench (INC-HMI-001)`, with the same import path.

## What it is not

The form verifies nothing. It meets no requirement and runs no
verification case. No evidence record exists, and every claim of the slice
is a claim to be proven (`hmi_verification.sysml, hmiCounterClaimEnvironmentOpenNoVerdict`). A file
in this form holds the scenes of a stand-in or of a replay. It is no output
of the candidate at its boundary, which gives no scene yet. A verdict read
on these scenes holds for them, not for a candidate output
(`hmi_verification.sysml, hmiCounterClaimSceneFromAStandIn`).
