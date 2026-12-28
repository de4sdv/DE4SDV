# Scene drawing app: scene model and scene view (INC-HMI-001, first look)

Status: draft, not yet validated.

## The problem

The driver-facing HMI display draws the scene that the driving candidate
gives. It draws the lane points, path, and objects with their levels.
When the scene has an object that the system acts on, it draws that
object's distance and the closest object's speed. The scene drawing app
draws the scene in the scene area of the IVI VM display. A drawing that
adds, moves or drops anything shows a different scene from the one the
candidate gave.

This folder holds the drawing core of that app: an Android-free scene
model and layout, plus a view. The model and layout turn one scene into
an ordered list of drawable primitives with the label's rounding rules.
The view draws that exact list in one of four looks. Slice 10b's first
look renders this view on a test host; this folder makes no image.

## Model elements it realizes

The [HMI design](../../../textual-notation-of-model/packages/shared-assets/hmi/)
uses the [shared display boundary](../../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_system.sysml)
and the [verification cases](../../../textual-notation-of-model/packages/shared-assets/verification/hmi_verification.sysml).

- [`SceneDrawingApplication`](../../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_physical_software_realization.sysml),
  its drawing part only. When the scene has an object that the system acts
  on, the app draws it as a separate element in the scene area.
  It "draws neither the vehicle speed nor the collision warning and gives
  no sound". It is "a build item, named here, not claimed".
  `drawerToSceneDrawingApplication` allocates the logical `sceneDrawer` to
  `sceneDrawingApp` in the IVI VM.
- The scene: `DisplaySceneMessage`, `DisplayScenePoint` and
  `DisplaySceneObject` in the same realization, plus the fields the message
  inherits from [`DisplaySceneInput`](../../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_functional_architecture.sysml).
  The Java classes `DisplayScene`, `ScenePoint` and `SceneObject` keep the model's field
  names: `captureTime`, `lanePoints`, `pathPoints`, `sceneObjects`,
  `actedOnObjectDistance`, `actedOnObjectSpeed`, `ahead`, `left`,
  `objectPosition`, `level`.
- The terms: level, object that the system acts on, distance, speed of the
  closest object (see [`termsHmiDisplayRequirements`](../../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_needs_requirements.sysml)).
- The rules below serve the drawing clauses of REQ-HMI-001 and REQ-HMI-002
  (`successCriteria` in `hmi_display_needs_requirements.sysml`).
  Their cases VC-HMI-001 and VC-HMI-002
  (`hmi_verification.sysml, VC-HMI-001 and VC-HMI-002`) have not started;
  nothing here runs them.

The look of the scene is out of the model's scope
(`HmiDisplaySystem` in the shared display model). The four looks and the chase look's
two palettes are start settings of the app. Each is one of "the settings
of its start, verbatim" that the display identity records
("Display identity" in `termsHmiDisplayRequirements`). The model adds no
element for them. Rendering them on a test host for the first look follows the
owner decision of 2026-11-27.

## What the drawing core does

`SceneLayout.layout(scene, look, widthPx, heightPx)` gives a `DrawList` of
ordered primitives. Each primitive kind comes from the closed
`PrimitiveKind` list: `LANE_POINT`, `PATH`, `OBJECT`, `ACTED_ON_BAR`,
`ACTED_ON_LABEL`, `SCALE_TICK`, `SCALE_LABEL`, `OBJECT_OUTSIDE_RANGE`,
`ACTED_ON_BAR_OUTSIDE_RANGE`, `OWN_VEHICLE`, `BACKGROUND`, `LANE` and
`VIGNETTE`. There is no kind for a vehicle speed, a warning, a symbol or
a time, so the view cannot draw one. The chase look draws its own marks,
never a value: `OWN_VEHICLE`, `BACKGROUND`, distance ticks (`SCALE_TICK`,
`SCALE_LABEL`), `VIGNETTE`, and the `LANE` around lane points. The other
looks draw none of those marks except the strip look's scale. The chase
look is laid out with its palette,
`SceneLayout.layout(scene, look, palette, widthPx, heightPx)` (below).
Nothing reads a file. The rules in this list are those of the plan, road
and strip looks; the chase look's are in its own section.

- Lane points: one `LANE_POINT` per point, never joined. The scene gives
  one ordered list with no line index
  (`DisplaySceneMessage::lanePoints`).
- Path: one `PATH` polyline through the path points in their order
  (`DisplaySceneMessage::pathPoints`).
- Objects: one `OBJECT` mark per object, centred on its `objectPosition`.
  Level 1 is a filled circle, and level 2 is a filled diamond. Any other
  level is a filled triangle with its number to its right, each in its own
  colour. The mark has one fixed symbol size that carries no meaning: no
  vehicle size, no box, no vehicle type.
- The object that the system acts on, present exactly when the scene has
  one. It adds an `ACTED_ON_BAR` across the scene at
  `ahead = actedOnObjectDistance` and an `ACTED_ON_LABEL`. The label reads "18 m  -9 km/h" (distance, two
  spaces, speed). The bar sits on no object's mark, around none, and in no
  object's colour. The scene names no object as that one, and choosing one
  would be an estimate of the display's own
  (REQ-HMI-002, `rationale`).
- When an acted-on distance lies outside a look's range, it gets one
  `ACTED_ON_BAR_OUTSIDE_RANGE` at the range's nearest edge. This applies to
  the `ROAD` look below 5 m and any look with a far edge below 150 m. The
  label renders as usual, with no plain `ACTED_ON_BAR` at a distance the
  scene omits. The view draws it dashed in `ScenePalette.ACTED_ON`: one
  line per dash, dashes 3 bar widths long with gaps of 2 widths. So in
  every look the acted-on element is present exactly when the scene has
  one.
- Order: lane points, path, scale, bar and label, then the objects, so no
  other primitive covers an object's mark.
- An object outside a look's range is never dropped and never drawn as a
  plain mark at a position its scene does not give. It gets one
  `OBJECT_OUTSIDE_RANGE` at the nearest range point: an open circle in its
  level's colour. Levels outside 1 and 2 also include the level number.
  `DrawList.outsideRange()` counts them.

`SceneView` (an `android.view.View`, final) is made with its look,
`new SceneView(context, look)`, and shown a scene with `showScene(scene)`.
Its `onDraw` draws exactly the draw list of the shown scene for the view's
size, one rule per kind, and nothing before the first scene. Its
background is `ScenePalette.BACKGROUND`. `ScenePalette` holds the colours
as ARGB ints, public for the pixel checks of the render cases.

## The rounding rules (REQ-HMI-002)

`ActedOnLabel` writes the distance rounded to the whole metre. It writes
the closest object's speed times 3.6, rounded to the whole km/h with its
sign (REQ-HMI-002, `successCriteria`). Both round half
away from zero on the exact binary value of the number. A positive speed
reads "+", a negative one "-" (ASCII), and a speed that rounds to zero
reads "0 km/h", never "-0 km/h". Tests pin these examples: 18.4 m reads
"18 m", 18.5 m "19 m", and -2.6 m/s "-9 km/h". Also, 1.3 m/s reads
"+5 km/h", -0.08 m/s "0 km/h", and -1.25 m/s (exactly -4.5 km/h) "-5 km/h".

`DisplayScene` throws `IllegalArgumentException` on an acted-on distance
without a speed or a speed without a distance. It also refuses a distance
outside 0 m to below 150 m, as the scene form does. See "Object that the
system acts on" in `termsHmiDisplayRequirements` for the upper limit.
Its constructor refuses a NaN distance too, since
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
- `CHASE`: the camera of the lead's chase2 mockups, in perspective, with
  points above the ground too. Range: ahead 0 to 160 m, and to either
  side as far as the area's edges reach at that distance. Its section
  below gives the formula and the rest.

In detail:

- `PLAN`: top-down; ahead upwards from the bottom edge, left to the left of
  the centre line; both scales linear. The bar is horizontal across the
  whole width.
- `ROAD`: the ground plane in perspective, with a 3 m eye height and
  horizon row at a quarter height. Its focal length f puts 5 m ahead on
  the bottom edge (900 px at 800 x 720, 600 px at 800 x 480). **Its near
  limit is 5 m**: an object nearer than 5 m, or behind, is outside range.
  A lane point nearer than 5 m lies below the bottom edge and is omitted.
  The path is cut where it crosses 5 m between two points, so a path
  leaving and re-entering the ground plane renders in parts. An acted-on
  distance below 5 m gets its label and an outside-range bar on the
  bottom edge (5 m row). The bar is the ground line across the whole width
  at its distance.
- `STRIP`: a lane strip from 30 % to 70 % of the height, with +12 m on
  its top edge. Ahead runs along it from 5 % (0 m) to 95 % (160 m) of the
  width. Below it, a `SCALE_TICK` and `SCALE_LABEL` ("0 m", "50 m",
  "100 m", "150 m") sit at 0, 50, 100 and 150 m. The bar crosses the strip
  at its distance.

The ranges are defaults set so that the six stand-in scenes of the first
look fit. Each mapping has an inverse, and the tests pin
`toScene(toPixel(p))` equal to `p` within 1e-6 m over each look's range.
This makes a tolerance of a drawn position statable later. However, how a
drawn position is read against the scene is unset (GAP-HMI-003,
`gapHmiDrawingToleranceUnset` in the realization), and nothing
here states one.

Sizes are fractions of the shorter side of the area. They are 0.005 for
lane point radius, 0.005 for path width, 0.014 for mark radius, 0.006 for
bar width, and 0.04 for text size. The tests use a scene area of 800 x 720 px, and 800 x 480 px as a second
size. Here, 800 x 720 px is a placeholder from the renderer's demo plane
in the probe session grab (1920 x 720). The model sets no scene area.

## The chase look

The chase look shows the scene from behind and above the own car, in
perspective, matching the lead's chase2 mockups. Specifically, it follows
`renderChase2` in `render.js` under the first look's working folder
(`phase10/first-look/chase2-mockups/`, outside the repository), approved
by the owner "for now". The app's view draws everything that function
draws except the caption band and the mockup's tag, which the render
harness owns. It draws what the scene gives, right or wrong, and marks of
its own that are never values. Its rules, each pinned by
`ChaseLayoutTest`, `ChasePaletteTest` and the render test
`ChaseRenderTest`:

1. From the scene: lane points, path, object positions and levels, and the
   acted-on object's distance and speed. Nominal look marks: car sizes,
   own car, distance ticks, sky, ground, and vignette. It draws no vehicle
   speed, no warning symbol, no time, and no fabricated lane edges.
2. Lane points: each `AutoSteer` centerline waypoint, sorted by distance
   ahead, renders on the ground. Each dot scales with perspective and
   fades into fog. The driving system gives only centerline waypoints (no
   lane width or markings). Thus, the chase look draws no nominal lane
   lines.
3. Path: a translucent 1.9 m ribbon with edges along the distance-sorted
   path points. It fades in at the near end and out toward the far end.
4. Each object renders as a nominal car (4.5 m long, 1.86 m wide, 1.45 m
   high) seen from behind. Perspective sets its size, and its rear centre
   sits at its position. The scene gives no object type or size. A car
   stands in because candidate targets are vehicles (pedestrian/bicycle
   out of scope, see [`pedestrianAndBicycleTargetsOutOfScope`](https://github.com/de4sdv/DE4SDV/blob/1ff71fdc0f48bb41aa18f00f38f8d5caf53c6735/textual-notation-of-model/packages/features/driving/driver_assistance_framing.sysml)). Body colour
   matches level (1, 2, or other), shaded into distance fog:
   `fog = clamp((ahead - 20 m)/140 m, 0, 0.8)`. Each car has a soft
   shadow, glass, roof, and light bar, drawn far to near.
5. Acted-on object: a placed in-range object within 0.6 m of
   `actedOnObjectDistance` gets an accent ring and pill label. Without
   that object, a 2.5 m bar crosses the path at that distance (lateral 0
   without a path). The label sits above the bar. The accent pill shows
   bold distance then speed (such as "22 m  −15 km/h"). It uses U+2212
   minus, "+" for positive, and none for 0. If the default spot is within
   4 px (`H/720` scaled) of any car box, `ChasePainter` moves it. It picks
   the nearest clear spot within 8 px margins at or above the anchor. It
   falls back below only if none exists above; clear scenes stay
   unchanged. Above 50 m ahead, `ChaseLayout.visualAhead` compresses depth
   into 50..70 m. The formula is `50 + 20 * (1 - exp(-(a - 50) / 35))`,
   while 0..50 m stays 1:1. Fog uses true distance; the pill uses true
   unwarped distance. Lane and path ribbons use exact input points, fading
   at the far end without extrapolation. Without the acted-on pair, there
   is no ring, bar, or label. The ring follows the lead's 2026-11-28
   ruling on mockup direction, revising the earlier no-marking rule. A
   ring stands on a car only when the scene's distance matches its
   position within 0.6 m.
6. An object outside the range is an open car at the range's nearest
   point (`OBJECT_OUTSIDE_RANGE`).
7. Own car: the same drawn car with its rear at -4.5 m (front at 0 m). It
   uses its own colours and renders after the scene.
8. Distance ticks: faint ground lines at 10 m to 80 m. Labels "10 m" to
   "50 m" sit at `left = -4.5 m`. Drawn before lane and path, they are a
   nominal look scale, never a value.
9. Draw order: sky and ground, ticks, path, lane points, cars far to near,
   bar, label, own car, then vignette.

### The camera

The mockup's pinhole camera (`render.js`, `proj`) sits 20.0 m behind the
own car's rear (4.5 m behind ahead 0). It is 9.0 m above the ground and
pitched down 22.0 deg. At a scene area of 800 x 720 px, focal length is
`F = 1500 px` and principal point is `(400, 596)`. At other sizes,
`F = 1500/720 x H`, `cy = 596/720 x H`, and the centre column is `W/2`. A
point ahead a, left l and up z:

```text
d = a + 24.5 m,  h = z - 9 m
depth = d cos(22 deg) - h sin(22 deg),  up = d sin(22 deg) + h cos(22 deg)
x = W/2 - F l / depth,  y = cy - F up / depth
horizon row = cy - F tan(22 deg)
```

At 800 x 720 px, from `render.js`'s own formula, the horizon lies on row
-10.04, just above the area. Ahead distances sit at row 548.09 (0 m),
401.74 (10 m), 246.82 (33 m), and 190.94 (50 m). Straight-lane lines sit
at x = 325.75 and 474.25 (10 m), and x = 351.29 and 448.71 (30 m). The own
car spans rows 485.95 to 654.35 and is 127.3 px wide. Fonts, line widths
and blurs given in px scale with H/720. The tests use 800 x 720 px and
800 x 480 px. Here, 800 x 720 px is a placeholder, not a scene area set by
the model.

### Drawing

`ChaseLayout` gives the draw list; `ChasePainter`, Android-free, turns it
into paint operations (`PaintOp`), as `render.js` paints: gradients,
curves, a clip and blurs. `SceneView` makes one platform call per
operation. A blur of the mockup's canvas becomes a `BlurMaskFilter` of
the same standard deviation. A canvas shadow (the ring's, bar's, light
bars' glows, and pill's shadow) becomes a blurred copy of the shape drawn
before it. Text widths come from platform `Paint.measureText` using the
bundled DejaVu Sans typefaces (`ChaseTypefaces`). `ChaseTypefaces` unpacks
`DejaVuSans.ttf` (SHA-256 `690243ad`) and `DejaVuSans-Bold.ttf` (SHA-256
`d1c3ff99`) from `app/resources/org/de4sdv/hmidisplay/scene/fonts/`, under
`LICENSE-DejaVu.txt` Bitstream Vera and public-domain terms. The text's
baseline lies 0.35 of its size below the middle that the mockup's canvas
centres it on.

### The palettes

The start setting `scenePalette` takes `dark` or `light`, verbatim
(`ChasePalette.fromSetting`); any other value is refused. It sets the
chase look's colours; the plan, road and strip looks keep
`ScenePalette`'s colours whatever it says. The colours are those of
`render.js`'s two palettes, as ARGB: an rgb triple is opaque, an rgba
colour's alpha is round(alpha x 255).

| Role | `dark` | `light` |
| --- | --- | --- |
| sky top | FF05070B | FFF4F6F9 |
| horizon | FF18202B | FFDFE4EA |
| ground at 0.35 (mix of the fog, truncated) | FF0F141C | FFD7DDE4 |
| ground near | FF0A0D12 | FFD3D9E0 |
| fog | FF18202B | FFDFE4EA |
| lane fill (road) | FF212832 | FFC4CBD4 |
| lane lines (road edge) | FF5C687A | FF96A0AE |
| ticks (grid) | FF283240 | FFBEC5CE |
| tick labels (center) | FF788496 | FF808A98 |
| path, its fill at 0.42 / 0.34 | FF388CFF | FF2470F0 |
| path edges | FF78B4FF | FF2470F0 |
| accent: ring, bar, pill | FF3B8BFF | FF1F6FE5 |
| pill text | FFFFFFFF | FFFFFFFF |
| own car | FFECEFF4 | FFFFFFFF |
| own car's glass | FF161C26 | FF303A48 |
| light bars | FFFF3B3B | FFE5383B |
| level 1 | FFC8CED7 | FF76808E |
| level 2 | FFECA43A | FFE28C1E |
| other levels | FF768090 | FFAAB2BE |
| other cars' glass | FF121821 | FF3C4654 |
| shadow | 8C000000 | 59283240 |
| vignette, outer | 73000000 | 1F3C4655 |

The ring's fill is 1F3B8BFF in both. `ChasePalette.DEFAULT` is `DARK`
(`dark`, owner decision of 2026-11-28), while `ChasePalette.fromSetting`
and `SceneView` still require an explicit verbatim `scenePalette` start
setting. The colours carry no meaning of a warning.

## What it does not do

The drawing core (`org.de4sdv.hmidisplay.scene`) remains free of SDV
Gateway, gRPC, and file-I/O dependencies. It draws no vehicle speed, no
warning, no time, and no value that the scene does not give. The chase
look's own car, lane width, car size, and ticks are the look's own, never
values.

The AAOS IVI guest wrapper lives alongside the drawing core in
`org.de4sdv.hmidisplay.ivi` (`app/Android.bp`, `contract/Android.bp`,
`app/AndroidManifest.xml`, `sepolicy/de4sdv_hmi_scene_app.te`,
`scripts/stage_scene_drawing_app.sh`). It subscribes to
`de4sdv.hmi.v1.DisplaySceneMessage` through SDV Gateway and maps valid
messages into `DisplayScene` for `SceneView` (`chase` + `dark` default).
It also writes frame-commit JSONL records and sends HAR `DriverUIService`
heartbeats. Its pure-Java mapping, heartbeat policy, and record writer are
host-JVM-tested (`tests/test_ivi_app_jvm.py`); AOSP compilation and
on-guest Cuttlefish execution are not yet performed.

It verifies nothing. It meets no requirement and runs no verification
case. No evidence record exists, and every claim of the slice is a claim
to be proven (`hmi_verification.sysml, hmiCounterClaimEnvironmentOpenNoVerdict`). The
first-look scenes come from a context stand-in. Any verdict read on them
holds for that stand-in, not for a candidate output
(`hmi_verification.sysml, hmiCounterClaimSceneFromAStandIn`).
While the drawing tolerance is not set, VC-HMI-001 gives no pass,
whatever a frame shows
(`hmi_verification.sysml, hmiCounterClaimDrawingToleranceUnset`).

## Tests

`tests/test_scene_app_jvm.py` follows the driver-assistance bench's
warning app (`implementation/driver-assistance-bench/ivi-warning-app/`).
With the host's JDK, and without Android, a JUnit jar, or network, it:

- compiles the Android-free classes with their `app/tests/` tests and a
  JUnit 4 subset stand-in (`tests/jvm/junit/`). It then runs them with
  `tests/jvm/runner/TestMain.java` and verifies that every `@Test`
  method counted in the sources ran and passed;
- compiles every source, `SceneView` included, against compile-only
  stand-ins of the Android classes it calls (`tests/jvm/stubs/`);
- runs `SceneView` in `tests/jvm/harness/` against recording stand-ins of
  `View`, `Canvas`, `Paint`, `Path`, shaders, mask filters, and chase
  typefaces. Across each look, both sizes, and three scenes, `SceneView`
  draw calls match the draw list rules. In the chase look (both palettes),
  that means one call per `ChasePainter` paint operation. It also draws
  the outside-range bar dashed, and draws nothing before the first scene.

The JUnit stand-in, runner, and call recorder come from the
driver-assistance bench's warning app. The JUnit stand-in adds the delta
form of `assertEquals` for doubles. The JDK is found from `DE4SDV_JDK`,
then `JAVA_HOME`, then `PATH`; without one the JVM tests skip and say so.
From the repository root:

```bash
DE4SDV_JDK=<a JDK 21> python -m pytest -q \
  implementation/hmi-display-bench/scene-drawing-app/tests
```

`python tools/run_bench_unit_tests.py` runs them in the suite
`hmi-display-bench (INC-HMI-001)`.
