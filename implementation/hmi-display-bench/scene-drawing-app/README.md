# Scene drawing app: scene model and scene view (INC-HMI-001, first look)

Status: draft, not yet validated.

## The problem

The driver-facing HMI display draws the scene that the driving candidate
gives: its lane points, its path, its objects with their levels and, when
the scene has one, the object that the system acts on, with its distance
and the speed of the closest object. The scene drawing app draws it in the
scene area of the display of the IVI VM. A drawing that adds, moves or
drops anything shows another scene than the one the candidate gave.

This folder holds the drawing core of that app: an Android-free scene
model and layout that turn one scene into an ordered list of drawable
primitives, with the rounding rules of the label, and a view that draws
exactly that list in one of three looks. The first look of slice 10b
renders this view on a test host; this folder makes no image.

## Model elements it realizes

The model files named here lie in
`textual-notation-of-model/packages/features/hmi/`.

- `SceneDrawingApplication`
  (`hmi_display_physical_software_realization.sysml:348-371`), its drawing
  part only: it draws each scene "with the object that the system acts on,
  when the scene has one, as an element of its own, in the scene area"
  (lines 352-355) and "draws neither the vehicle speed nor the collision
  warning and gives no sound" (lines 359-360). It is "a build item, named
  here, not claimed" (lines 350-351). The scene drawer of the logical
  architecture is allocated to it (lines 673-675).
- The scene: `DisplaySceneMessage` (lines 167-186), `DisplayScenePoint`
  (lines 188-195), `DisplaySceneObject` (lines 197-205), and the fields it
  inherits from `DisplaySceneInput`
  (`hmi_display_functional_architecture.sysml:466-477`). The Java classes
  `DisplayScene`, `ScenePoint` and `SceneObject` keep the model's field
  names: `captureTime`, `lanePoints`, `pathPoints`, `sceneObjects`,
  `actedOnObjectDistance`, `actedOnObjectSpeed`, `ahead`, `left`,
  `objectPosition`, `level`.
- The terms: level, object that the system acts on, distance, speed of the
  closest object (`hmi_display_needs_requirements.sysml:343-361`).
- The drawing clauses of REQ-HMI-001 and REQ-HMI-002
  (`hmi_display_needs_requirements.sysml:432-450`) are what the rules below
  serve. Their cases VC-HMI-001 and VC-HMI-002
  (`hmi_display_verification_evidence.sysml:646-678`) have not started;
  nothing here runs them.

The look of the scene is out of the model's scope
(`hmi_display_framing.sysml:228-233`). The three looks are a start setting
of the app, one of "the settings of its start, verbatim" that the display
identity records (`hmi_display_needs_requirements.sysml:425`); no model
element is added for them. Rendering them on a test host for the first
look follows the owner decision of 2026-11-27.

## What the drawing core does

`SceneLayout.layout(scene, look, widthPx, heightPx)` gives a `DrawList`:
ordered primitives whose kind comes from a closed list, `PrimitiveKind`:
`LANE_POINT`, `PATH`, `OBJECT`, `ACTED_ON_BAR`, `ACTED_ON_LABEL`,
`SCALE_TICK`, `SCALE_LABEL`, `OBJECT_OUTSIDE_RANGE` and
`ACTED_ON_BAR_OUTSIDE_RANGE`. There is no kind
for a vehicle speed, a warning, a symbol, an own-vehicle mark or a time,
so the view cannot draw one. Nothing reads a file.

- Lane points: one `LANE_POINT` per point, never joined. The scene gives
  one ordered list with no line index
  (`hmi_display_physical_software_realization.sysml:183`).
- Path: one `PATH` polyline through the path points in their order
  (line 184).
- Objects: one `OBJECT` mark per object, centred on its `objectPosition`.
  Level 1 is a filled circle, level 2 a filled diamond, any other level a
  filled triangle with its number to its right, each in its own colour.
  The mark has one fixed symbol size that carries no meaning: no vehicle
  size, no box, no vehicle type.
- The object that the system acts on, exactly when the scene has one: an
  `ACTED_ON_BAR` across the scene at `ahead = actedOnObjectDistance` and an
  `ACTED_ON_LABEL` "18 m  -9 km/h" (distance, two spaces, speed). The bar
  is put on no object's mark, around none and in no object's colour: the
  scene names no object as that one, and choosing one would be an estimate
  of the display's own (`hmi_display_needs_requirements.sysml:446`).
- An acted-on distance outside a look's range (the `ROAD` look below its
  5 m near limit; a look whose far edge lay below the 150 m limit, beyond
  it) gets one `ACTED_ON_BAR_OUTSIDE_RANGE` at the range's nearest edge,
  with the label as usual, and no plain `ACTED_ON_BAR` at a distance its
  scene does not give. The view draws it dashed in `ScenePalette.ACTED_ON`:
  one line per dash, dashes 3 bar widths long with gaps of 2 widths. So in
  every look the acted-on element is present exactly when the scene has
  one.
- Order: lane points, path, scale, bar and label, then the objects, so no
  other primitive covers an object's mark.
- An object outside a look's range is never dropped and never drawn as a
  plain mark at a position its scene does not give. It gets one
  `OBJECT_OUTSIDE_RANGE`: an open circle in its level's colour (with the
  number for a level other than 1 and 2) at the point of the range nearest
  to it. `DrawList.outsideRange()` counts them.

`SceneView` (an `android.view.View`, final) is made with its look,
`new SceneView(context, look)`, and shown a scene with `showScene(scene)`.
Its `onDraw` draws exactly the draw list of the shown scene for the view's
size, one rule per kind, and nothing before the first scene. Its
background is `ScenePalette.BACKGROUND`. `ScenePalette` holds the colours
as ARGB ints, public for the pixel checks of the render cases.

## The rounding rules (REQ-HMI-002)

`ActedOnLabel` writes the distance rounded to the whole metre and the
speed of the closest object times 3.6, rounded to the whole km/h, with its
sign (`hmi_display_needs_requirements.sysml:444-448`). Both round half
away from zero on the exact binary value of the number. A positive speed
reads "+", a negative one "-" (ASCII), and a speed that rounds to zero
reads "0 km/h", never "-0 km/h". Examples, pinned by the tests: 18.4 m
reads "18 m", 18.5 m "19 m"; -2.6 m/s reads "-9 km/h", 1.3 m/s "+5 km/h",
-0.08 m/s "0 km/h", -1.25 m/s (exactly -4.5 km/h) "-5 km/h".

`DisplayScene` refuses (IllegalArgumentException) an acted-on distance
without a speed or a speed without a distance, and a distance outside
0 m to below 150 m (`hmi_display_needs_requirements.sysml:353-356`), as
the scene form does. Its constructor refuses a NaN distance too, since
the range check holds for none. `SceneMapping.of`, and so
`SceneLayout.layout`, refuses a null look and an area without pixels;
the `SceneView` constructor refuses a null look. The tests pin each
refusal.

## The looks

The start setting `sceneLook` takes `plan`, `road` or `strip`, verbatim
(`SceneLook.fromSetting`); any other value is refused. The drawing
constants are the view's own: they say nothing of a camera, the
candidate's or the simulator's. `SceneMapping` maps each look both ways
(`toPixel`, `toScene`) and states its range (`inRange`, `clampToRange`).
W and H are the scene area's width and height in px; x runs right and y
down from its top left corner.

- `PLAN`: x = W/2 - left x W/24, y = H - ahead x H/160. Range: ahead 0
  to 160 m, left -12 to +12 m.
- `ROAD`: f = 0.75 x H x 5/3, x = W/2 - f x left/ahead,
  y = H/4 + f x 3/ahead. Range: ahead 5 to 160 m, and to either side as
  far as the area's edges reach at that distance.
- `STRIP`: x = 0.05 W + ahead x 0.9 W/160, y = H/2 - left x 0.4 H/24.
  Range: ahead 0 to 160 m, left -12 to +12 m.

In detail:

- `PLAN`: top-down; ahead upwards from the bottom edge, left to the left of
  the centre line; both scales linear. The bar is horizontal across the
  whole width.
- `ROAD`: the ground plane in perspective, with an eye height of 3 m, the
  horizon row at a quarter of the height, and a focal length f that puts
  5 m ahead on the bottom edge (900 px at 800 x 720, 600 px at 800 x 480).
  **Its near limit is 5 m**: an object nearer than 5 m, or behind, is
  outside the range; a lane point nearer than 5 m lies below the bottom
  edge and is left out; the path is cut where it crosses 5 m, on the
  segment between two of its points, so a path that leaves the ground
  plane and comes back is drawn in parts. An acted-on distance below 5 m
  gets its label and an outside-range bar on the bottom edge, the row of
  5 m. The bar is the ground line across the whole width at its distance.
- `STRIP`: a lane strip from 30 % to 70 % of the height, +12 m on its top
  edge; ahead along it from 5 % (0 m) to 95 % (160 m) of the width; a
  `SCALE_TICK` and a `SCALE_LABEL` ("0 m", "50 m", "100 m", "150 m") below
  it at 0, 50, 100 and 150 m. The bar crosses the strip at its distance.

The ranges are defaults set so that the six stand-in scenes of the first
look fit. Each mapping has an inverse, and the tests pin
`toScene(toPixel(p))` equal to `p` within 1e-6 m over each look's range.
This makes a tolerance of a drawn position statable later; how a drawn
position is read against the scene is not set (GAP-HMI-003,
`hmi_display_physical_software_realization.sysml:977-986`), and nothing
here states one.

Sizes are fractions of the shorter side of the area: lane point radius
0.005, path width 0.005, mark radius 0.014, bar width 0.006, text size
0.04. The tests use a scene area of 800 x 720 px, and 800 x 480 px as a
second size. The 800 x 720 px is a placeholder: the middle of the
renderer's demo plane in the probe session's grab (1920 x 720), not a
scene area that the model sets.

## What it does not do

The drawing core has no subscription to the scene topic through the SDV
Gateway, sends no heartbeat to the renderer, writes no frame record, and
has no `Android.bp` and no manifest yet: these are the app's integration,
built after the first look. It draws no vehicle speed, no warning, no
time, no own-vehicle mark and no value that the scene does not give.

It verifies nothing. It meets no requirement and runs no verification
case; no evidence record exists, and every claim of the slice is a claim
to be proven (`hmi_display_verification_evidence.sysml:1166-1172`). The
scenes it is shown in the first look are those of a context stand-in, so
a verdict read on them would hold for that stand-in, not for an output of
the candidate (lines 1109-1117). While the drawing tolerance is not set,
VC-HMI-001 gives no pass, whatever a frame shows (lines 1158-1164).

## Tests

`tests/test_scene_app_jvm.py` follows the driver-assistance bench's
warning app (`implementation/driver-assistance-bench/ivi-warning-app/`):
with the host's JDK, and no Android, no JUnit jar and no network, it

- compiles the Android-free classes with their tests under `app/tests/`
  and a stand-in for the part of JUnit 4 they use (`tests/jvm/junit/`),
  runs them with `tests/jvm/runner/TestMain.java` and checks that every
  `@Test` method counted in the sources ran and passed;
- compiles every source, `SceneView` included, against compile-only
  stand-ins of the Android classes it calls (`tests/jvm/stubs/`);
- runs `SceneView` in a harness (`tests/jvm/harness/`) against recording
  stand-ins of `View`, `Canvas`, `Paint` and `Path`: for each look, both
  sizes and three scenes, its draw calls equal those of the draw list,
  the outside-range bar is drawn dashed, and nothing is drawn before the
  first scene is shown.

The JUnit stand-in, the runner and the call recorder are copied from the
driver-assistance bench's warning app; the JUnit stand-in adds the delta
form of `assertEquals` for doubles. The JDK is found from `DE4SDV_JDK`,
then `JAVA_HOME`, then `PATH`; without one the JVM tests skip and say so.
From the repository root:

```bash
DE4SDV_JDK=<a JDK 21> python -m pytest -q \
  implementation/hmi-display-bench/scene-drawing-app/tests
```

`python tools/run_bench_unit_tests.py` runs them in the suite
`hmi-display-bench (INC-HMI-001)`.
