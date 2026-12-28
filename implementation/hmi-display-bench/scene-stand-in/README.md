# Scripted stand-in scenes (INC-HMI-001, slice 10b, first look)

Status: draft, not yet validated.

## The problem

The first look shows the scene drawing app's own drawing of a scene on a
test host. The display draws the scene that the driving candidate gives.
However, the candidate gives no scene at its boundary yet. Whether the
scene can leave the candidate's process without changing what it perceives
and plans is open (`gapHmiSceneOutput` in `hmi_display_system.sysml`).
Until the candidate gives a scene, a context stand-in gives the display
its scenes.

This folder holds that stand-in for the first look as files on the host.
It provides six scripted scenes in the display's own form,
`DisplaySceneMessage`, each stamped with a simulation time, in one
scene-form file (`../scene-form/README.md`). By the owner decision of
2026-11-27, the stand-in publishes scripted scenes in the display's own
form rather than scenes from a simulator run record. The publisher of the
scene topic in the SDV Core VM comes later and is not built here.

The scenes are scripted. They are no perception of the driving
candidate, not the simulator's record of a scene, and not representative
of a run. Their times are scripted simulation seconds with no timing
meaning.

## What the folder holds

- `make_first_look_scenes.py`: the scenes as a table that a reviewer can
  read, written through `scene_form.dump`, the form's one canonical
  writer.
- `scenes/first-look-stand-in.json`: the scene file it writes (generated;
  committed; never edited by hand).
- `tests/test_stand_in_first_look_scenes.py`: the tests of the scenes and
  of the generator's check.

## The six scenes

Common to all six:

- lane points along the lane centre, at `left` = 0 m, for `ahead` = 5,
  15, ..., 155 m in increasing order (16 points). Both the driving
  candidate and the stand-ins script lane points along the lane middle.
  Until slice 10b's chase2 look, stand-ins used lane edges (+1.75 m and
  -1.75 m);
- path points at `left` = 0 m for `ahead` = 2, 4, ..., 100 m, in their
  order (50 points);
- `captureTime` = 100.0 s for the first scene, then 0.1 s later for each
  next one, up to 100.5 s. This matches the MAP-HMI-SCENE rate of one
  scene per 0.1 s of simulation time
  (`sceneIngressMappingRecord::timingQualityAndState` in the realization).

Each object uses (`ahead` m, `left` m, `level`). The acted-on pair uses
`actedOnObjectDistance` in m and `actedOnObjectSpeed` in m/s, negative
while the object approaches.

1. `own-lane-near`, at 100.0 s: objects (18.4, 0.2, 1) and
   (35.0, 3.5, 2); acted-on pair 18.4 m, -2.6 m/s. An object in the own
   lane, near.
2. `own-lane-mid` (100.1 s): objects (46.7, -0.3, 1), (70.0, -3.4, 2),
   (60.0, -7.0, 3); acted-on 46.7 m, +1.3 m/s. Middle own-lane object,
   positive speed, level outside 1 and 2.
3. `own-lane-far`, at 100.2 s: objects (97.2, 0.4, 1) and
   (120.0, 3.6, 2); acted-on pair 97.2 m, -0.08 m/s. An object in the
   own lane, far, with a speed that rounds to zero in whole km/h.
4. `cut-in-adjacent-lane`, at 100.3 s: objects (55.0, 0.0, 1) and
   (22.3, 2.1, 2); acted-on pair 22.3 m, -4.1 m/s. A cut-in: the object
   of the adjacent lane lies nearer than the object of the own lane.
5. `closest-at-the-limit`, at 100.4 s: one object, (150.0, 0.0, 1); no
   acted-on pair. The closest object lies at 150 m, so the scene has no
   object that the system acts on.
6. `no-object`, at 100.5 s: no object and no acted-on pair; lanes and
   path only.

The acted-on distance of each scene equals the `ahead` of one of its
objects for readability only. The form does not tie them: the distance
is the one that the fusion gives, which need not be any detection's.
Every object lies inside `ahead` 0 m to 160 m and `left` -12 m to
+12 m, the scene view's default ranges.

The file's source is `scripted-stand-in`. Its `source.detail` states that
these are scripted stand-in scenes for the first look, not candidate
perceptions or simulator records. Their simulation seconds are scripted
and carry no timing meaning.

## Model elements

The [HMI design](../../../textual-notation-of-model/packages/shared-assets/hmi/)
uses the [shared display boundary](../../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_system.sysml)
and the [verification cases](../../../textual-notation-of-model/packages/shared-assets/verification/hmi_verification.sysml).

- The context stand-in: the scene reaches the display as a Data Tunnel
  topic. The model states it is one "that a context stand-in publishes,
  since the scene's way out of the candidate is open"
  ([`HmiDisplaySDVCoreGuest`](../../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_physical_software_realization.sysml)).
  The comment `phase8SceneOutputHeld` in the same realization
  states: "what stands in, and how, is decided with the scene's way out of
  the candidate".
- The form: `DisplaySceneMessage`, `DisplayScenePoint` and
  `DisplaySceneObject` in the realization, the inherited fields of
  [`DisplaySceneInput`](../../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_functional_architecture.sysml),
  and the units of MAP-HMI-SCENE (`sceneIngressMappingRecord::dataTypeAndUnit`).
- See [`termsHmiDisplayRequirements`](../../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_needs_requirements.sysml).
  `level` is 1 for the same lane, 2 for the adjacent lane, and any other
  class as given. An object that the system acts on is valid below 150 m;
  a scene with its closest object at 150 m or more has none. The closest
  object is "the nearest detection of the first level, or of the second
  when that one is nearer, a cut-in"
  (REQ-HMI-002, `rationale`).
- What is out of scope: the simulator's own record of the scene
  (`HmiDisplaySystem` in the shared display model).

## What it is not

The stand-in verifies nothing. "The scene that the cases read is the one
that the context stand-in of phase 8 publishes"
(`hmi_verification.sysml, hmiCounterClaimSceneFromAStandIn`). A verdict of
REQ-HMI-001 or REQ-HMI-002 holds only for the scenes of that stand-in,
not for an output of the candidate
(`hmi_verification.sysml, hmiCounterClaimSceneFromAStandIn`). No case has
started and no evidence record exists; every claim of the slice is a
claim to be proven
(`hmi_verification.sysml, hmiCounterClaimEnvironmentOpenNoVerdict`). The scenes claim
no realism and stand for no run.

## Regenerate and check

From the repository root:

```bash
S=implementation/hmi-display-bench/scene-stand-in
python $S/make_first_look_scenes.py
python $S/make_first_look_scenes.py --check
```

The first writes the scene file from the table; commit it with the
change of the table. The second writes nothing and exits 1 when the
committed file differs from what the generator would write. The tests:

```bash
PYTHONPATH=implementation/hmi-display-bench/scene-form \
  python -m pytest -q implementation/hmi-display-bench/scene-stand-in/tests
```

`python tools/run_bench_unit_tests.py` runs them in the suite
`hmi-display-bench (INC-HMI-001)`.
