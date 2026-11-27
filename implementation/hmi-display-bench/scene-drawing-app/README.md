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
exactly that list in one of four looks. The first look of slice 10b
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
(`hmi_display_framing.sysml:228-233`). The four looks, and the chase
look's two palettes, are start settings
of the app, one of "the settings of its start, verbatim" that the display
identity records (`hmi_display_needs_requirements.sysml:425`); no model
element is added for them. Rendering them on a test host for the first
look follows the owner decision of 2026-11-27.

## What the drawing core does

`SceneLayout.layout(scene, look, widthPx, heightPx)` gives a `DrawList`:
ordered primitives whose kind comes from a closed list, `PrimitiveKind`:
`LANE_POINT`, `PATH`, `OBJECT`, `ACTED_ON_BAR`, `ACTED_ON_LABEL`,
`SCALE_TICK`, `SCALE_LABEL`, `OBJECT_OUTSIDE_RANGE`,
`ACTED_ON_BAR_OUTSIDE_RANGE`, `OWN_VEHICLE` and `BACKGROUND`. There is no
kind for a vehicle speed, a warning, a symbol or a time, so the view
cannot draw one. The chase look draws one look mark of the own vehicle
(`OWN_VEHICLE`) and its background rows (`BACKGROUND`), never a value;
the other looks draw neither. The chase look is laid out with its
palette, `SceneLayout.layout(scene, look, palette, widthPx, heightPx)`
(below). Nothing reads a file. The rules in this list are those of the
plan, road and strip looks; the chase look's are in its own section.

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

The start setting `sceneLook` takes `plan`, `road`, `strip` or `chase`,
verbatim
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
- `CHASE`: with D = ahead + 12 m, f = 1.5 H and t = 0.2,
  x = W/2 - f x sqrt(1 + t^2) x left/(D + 5 t),
  y = H/2 + f x (5 - t D)/(D + 5 t). Range: ahead 0 to 160 m, and to
  either side as far as the area's edges reach at that distance. Its
  section below gives the rest.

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

## The chase look

The chase look shows the scene seen from behind and above the own
vehicle, in perspective, as a calm and minimal view. It draws what the
scene gives, right or wrong, and two marks of its own that are never
values. Its rules, each pinned by `ChaseLayoutTest` and the render
cases:

1. Only what the scene gives: its lane points, its path, its objects
   with their levels, and the distance and the speed of the object that
   the system acts on. The look's own marks are the background, one mark
   of the own vehicle as the view's anchor, and the caption band of the
   render harness. It draws no vehicle speed, no warning symbol, no time
   and no road edge.
2. Every object is one block of one shape and one nominal size,
   1.8 m wide and 1.5 m high, sized only by perspective. The scene gives
   no type and no size of an object; its level is the system's class
   relative to its path. The block suggests a vehicle seen from behind
   (rounded body, darker upper band), because the candidate's targets
   are vehicles (pedestrian and bicycle targets are out of scope,
   `driver_assistance_framing.sysml:168`), and it looks the same for
   every object. The block's size is the look's, not the object's.
3. The level shows in the block's colour: one for level 1, one for
   level 2, and a third for any other level, with its number drawn small
   to the right of the block.
4. Lane points are drawn one by one, never joined, where the scene puts
   them: each is a small dot elongated along the ahead direction,
   0.06 m long and 0.05 m wide in perspective (1.2 px to 1.6 px wide),
   finer than a painted marking. They are drawn above the path band, so
   that a lane point that lies on the path stays visible. The look styles
   no lane boundary and fills no lane surface. The scene gives one list
   with no line index; the stand-in scenes script the points at the lane
   edges, while the candidate's own lane points lie along its path, down
   the middle of its lane, so in the replay scenes they lie on the band.
5. The path is joined in its order: one translucent band 2 m wide
   through its points, cut where it crosses 0 m ahead.
6. The object that the system acts on is an element of its own: a bar
   across the path band at ahead = `actedOnObjectDistance`, 1.5 m to
   either side of the own vehicle's line ahead, 0.25 m wide in
   perspective (2.5 px to 0.008 of the shorter side), and a label pill
   beside its right end, kept inside the area, that reads
   "18 m  -9 km/h" by the rounding rules above. No block is highlighted:
   the bar stands at the scene's distance, and a block keeps its level's
   colour (`hmi_display_needs_requirements.sysml:446`). Without the pair
   there is no bar and no acted-on colour.
7. An object outside the range is an open block at the range's nearest
   point (`OBJECT_OUTSIDE_RANGE`); an acted-on distance outside it would
   be an `ACTED_ON_BAR_OUTSIDE_RANGE`, which no scene can give, since
   the range covers 0 m to 160 m and the distance lies below 150 m.
8. Draw order: the background rows, the path band, the lane points,
   then the blocks and the bar far to near, so a nearer block covers a
   farther one (the bar comes before the blocks at its own distance),
   the own vehicle's mark, and the label last. Everything is drawn
   anti-aliased.

What the look adds that the scene does not give: the own vehicle's mark
and the one nominal size of the blocks. Neither carries a value.

### The camera

A pinhole camera 12 m behind the vehicle's front (ahead 0) and 5 m
above the ground, pitched down by t = tan(pitch) = 0.2, with its focal
length f = 1.5 H and its axis through the area's centre. With
D = ahead + 12 m:

```text
y = H/2 + f (5 - t D) / (D + 5 t)
x = W/2 - f sqrt(1 + t^2) left / (D + 5 t)
horizon row = H/2 - f t
inverse: u = (y - H/2) / f, D = 5 (1 - t u) / (u + t),
         left = (W/2 - x) (D + 5 t) / (f sqrt(1 + t^2))
```

At 800 x 720 px (f = 1080 px, sqrt(1.04) = 1.0198039), the values the
tests pin, computed by hand:

| Point | Arithmetic | Pixel (x, y) |
| --- | --- | --- |
| horizon | 360 - 1080 x 0.2 | row 144 (H/5) |
| 0 m ahead | 360 + 1080 x 2.6 / 13 | (400, 576) |
| 50 m ahead | 360 - 1080 x 7.4 / 63 | (400, 233.143) |
| 150 m ahead | 360 - 1080 x 27.4 / 163 | (400, 178.454) |
| 10 m, 6 m left | 400 - 1080 x 1.0198039 x 6 / 23 | (112.681, 388.174) |
| 10 m, 6 m right | 400 + 1080 x 1.0198039 x 6 / 23 | (687.319, 388.174) |

At 800 x 480 px, 0 m lies on row 384 (240 + 720 x 2.6 / 13). So
150 m lies 34 px below the horizon, inside the area; 0 m lies on four
fifths of the height, just above the own vehicle's mark; 6 m to either
side at 10 m stays inside the area. The first renders used a camera 8 m
behind with tan(pitch) 0.28 and f = 1.08 H: the scene filled a narrow
band and far blocks were small, so the camera moved back and the focal
length grew.

The own vehicle's mark is a flat stylised car seen from behind and
above, at the bottom centre: 0.22 of the shorter side wide, 0.16 high,
its bottom 0.015 above the area's bottom edge (at 800 x 720 px, rows
594 to 709.2, 18 px below 0 m). A body, a cabin and a window, no wheels
and no lights. The label's text is 0.032 of the shorter side.

### The palettes

The start setting `scenePalette` takes `dark` or `light`, verbatim
(`ChasePalette.fromSetting`); any other value is refused. It sets the
chase look's colours; the plan, road and strip looks keep
`ScenePalette`'s colours whatever it says. The background is a vertical
gradient: each row's channel is the top's plus the difference to the
bottom times (row + 0.5)/H, rounded. ARGB values:

| Role | `dark` | `light` |
| --- | --- | --- |
| background, top to bottom | FF14161A to FF2A2E34 | FFF3F4F6 to FFCDD1D7 |
| lane points | FFA9B0BA | FF4A525E |
| path band (translucent) | 593D8BFD | 4D1F6FE0 |
| level 1 (upper band) | FFE4E7EB (FFA9AFB8) | FF3B4250 (FF20252E) |
| level 2 (upper band) | FFF2A23A (FFB87420) | FFD9800F (FF9A5600) |
| other levels (upper band) | FF868D97 (FF5C626B) | FF6F7784 (FF4A515C) |
| acted-on bar and pill | FF4AA3FF | FF0A6FE8 |
| label text | FFFFFFFF | FFFFFFFF |
| own vehicle (window) | FFF4F6F8 (FF3A4048) | FF2E333A (FF9BA2AC) |

The owner picks the start value from the renders. The colours carry no
meaning of a warning.

## What it does not do

The drawing core has no subscription to the scene topic through the SDV
Gateway, sends no heartbeat to the renderer, writes no frame record, and
has no `Android.bp` and no manifest yet: these are the app's integration,
built after the first look. It draws no vehicle speed, no warning, no
time and no value that the scene does not give. The chase look's
own-vehicle mark is one look mark, never a value.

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
  stand-ins of `View`, `Canvas`, `Paint` and `Path`: for each look (the
  chase look in both palettes), both sizes and three scenes, its draw
  calls equal those of the draw list by each look's rules,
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
