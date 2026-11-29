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
`ACTED_ON_BAR_OUTSIDE_RANGE`, `OWN_VEHICLE`, `BACKGROUND`, `LANE` and
`VIGNETTE`. There is no kind for a vehicle speed, a warning, a symbol or
a time, so the view cannot draw one. The chase look draws its own marks,
never a value: the own car (`OWN_VEHICLE`), the sky and the ground
(`BACKGROUND`), its distance ticks (`SCALE_TICK`, `SCALE_LABEL`) and the
vignette (`VIGNETTE`), and the lane around the scene's lane points
(`LANE`); the other looks draw none of these but the strip look's scale. The chase look is laid out with its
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
- `CHASE`: the camera of the lead's chase2 mockups, in perspective, with
  points above the ground too. Range: ahead 0 to 160 m, and to either
  side as far as the area's edges reach at that distance. Its section
  below gives the formula and the rest.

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

The chase look shows the scene seen from behind and above the own car,
in perspective, drawn as the lead's chase2 mockups draw it: the
renderer `renderChase2` of `render.js` in the first look's working folder
(`phase10/first-look/chase2-mockups/`, outside the repository), approved
by the owner "for now" as the direction of the look. The app's view draws
everything that function draws except the caption band and the mockup's
tag, which the render harness owns. It draws what the scene gives, right
or wrong, and marks of its own that are never values. Its rules, each
pinned by `ChaseLayoutTest`, `ChasePaletteTest` and the render test
`ChaseRenderTest`:

1. From the scene: its lane points, its path, its objects' positions and
   levels, and the distance and the speed of the object that the system
   acts on. Nominal, the look's own: the lane's width of 3.5 m, the cars'
   size, the own car, the distance ticks, the sky, the ground and the
   vignette. It draws no vehicle speed, no warning symbol, no time and no
   other lane than the candidate's own.
2. The lane: the lane points, sorted by their distance ahead and joined,
   are the lane's centre, as the candidate's lane points are its lane
   waypoints down the middle of its lane (the stand-in scenes script
   theirs the same way). Two lane lines run 1.75 m to either side of them,
   along the local normal, with a faint fill between them that fades in
   at the near end. The 3.5 m are nominal: the scene gives no lane width
   and no lane edge. A scene with fewer than two lane points has no lane.
3. The path: a ribbon 1.9 m wide along the path points, sorted by their
   distance ahead, translucent, with its edges, fading in at the near end
   and out towards its far end.
4. Every object is a drawn car of one nominal size, 4.5 m long, 1.86 m
   wide and 1.45 m high, seen from behind, its rear's centre at its
   position, sized only by perspective: the scene gives no type and no
   size of an object; the car stands for one because the candidate's
   targets are vehicles (pedestrian and bicycle targets are out of scope,
   `driver_assistance_framing.sysml:168`). Its body's colour is its
   level's: one for level 1, one for level 2, and a third for any other
   level, shaded, fading into the fog with its distance ahead,
   fog = clamp((ahead - 20 m)/140 m, 0, 0.8). It has a soft shadow, glass,
   a roof and a light bar. The cars are drawn far to near.
5. The object that the system acts on: the placed object in range whose
   distance ahead lies nearest the scene's `actedOnObjectDistance`, within
   0.6 m, gets a ring in the accent colour around its base and the label
   above its roof. Without such an object, a bar 2.5 m long lies across
   the path at that distance, centred on the path's lateral position there
   (on left 0 without a path), with the label above it. The label is a
   pill in the accent colour that reads the distance in bold, then the
   speed of the closest object: "22 m  −15 km/h", by the rounding rules
   above, the minus sign U+2212, "+" for a positive speed and none for 0.
   It is kept inside the area; when its default spot above the anchor would
   come within 4 px (scaled by H/720) of any drawn car box, `ChasePainter`
   moves it to the nearest non-overlapping spot at or above the anchor
   inside the 8 px area margins (falling back below only if no clear spot
   at or above exists), leaving non-colliding scenes unchanged. For visual
   framing above 50 m ahead, `ChaseLayout.visualAhead` smoothly compresses
   projected depth into 50..70 m (`50 + 20 * (1 - exp(-(a - 50) / 35))`)
   while keeping 0..50 m exact 1:1, fog on the true distance, lane/path
   ribbons strictly on input points (fading smoothly to transparent at the
   far end without extrapolating), and the pill label on the true unwarped
   distance. Without the pair there
   is no ring, no bar and no label. The ring follows the lead's ruling of 2026-11-28, made
   when the owner approved the mockups' direction; it revises the earlier
   rule that no car be marked. The ring stands on a car only when the
   scene's distance matches its position within 0.6 m.
6. An object outside the range is an open car at the range's nearest
   point (`OBJECT_OUTSIDE_RANGE`).
7. The own car: the same drawn car with its rear at -4.5 m (its front at
   0 m), in its own colours, drawn after the scene.
8. Distance ticks: faint lines across the ground at 10 m to 80 m, and
   labels "10 m" to "50 m" at left = -4.5 m, drawn before the lane and
   the path. They are a nominal scale of the look, never a value.
9. Draw order: the sky and the ground, the ticks, the lane, the path, the
   cars far to near, the bar, the label, the own car, the vignette.

### The camera

The mockup's pinhole camera (`render.js`, `proj`): 20.0 m behind the own
car's rear, which lies 4.5 m behind ahead 0, 9.0 m above the ground,
pitched down 22.0 deg. At a scene area of 800 x 720 px its focal length
is F = 1500 px and its principal point (400, 596); at other sizes
F = 1500/720 x H, cy = 596/720 x H and the centre column W/2. A point
ahead a, left l and up z:

```text
d = a + 24.5 m,  h = z - 9 m
depth = d cos(22 deg) - h sin(22 deg),  up = d sin(22 deg) + h cos(22 deg)
x = W/2 - F l / depth,  y = cy - F up / depth
horizon row = cy - F tan(22 deg)
```

At 800 x 720 px, from `render.js`'s own formula: the horizon lies on row
-10.04, just above the area; 0 m ahead on row 548.09, 10 m on 401.74,
33 m on 246.82 and 50 m on 190.94; the lane lines of a straight lane at
10 m on x 325.75 and 474.25, at 30 m on x 351.29 and 448.71. The own car
spans rows 485.95 to 654.35 and is 127.3 px wide. Fonts, line widths and
blurs given in px scale with H/720. The tests use 800 x 720 px and
800 x 480 px; the 800 x 720 px is a placeholder, not a scene area that
the model sets.

### Drawing

`ChaseLayout` gives the draw list; `ChasePainter`, Android-free, turns it
into paint operations (`PaintOp`), as `render.js` paints: gradients,
curves, a clip and blurs. `SceneView` makes one platform call per
operation. A blur of the mockup's canvas becomes a `BlurMaskFilter` of
the same standard deviation; a canvas shadow (the ring's, the bar's, the
light bars' glows and the pill's shadow) becomes a blurred copy of the
shape drawn before it. The text widths come from the platform's
`Paint.measureText` using the bundled DejaVu Sans typefaces
(`ChaseTypefaces`, unpacking `DejaVuSans.ttf` SHA-256 `690243ad` and
`DejaVuSans-Bold.ttf` SHA-256 `d1c3ff99` from
`app/resources/org/de4sdv/hmidisplay/scene/fonts/`, with `LICENSE-DejaVu.txt`
under the Bitstream Vera and public-domain terms); the text's baseline lies
0.35 of its size below the middle that the mockup's canvas centres it on.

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
Gateway, gRPC, and file-I/O dependencies; it draws no vehicle speed, no
warning, no time, and no value that the scene does not give. The chase
look's own car, lane width, car size, and ticks are the look's own, never
values.

The AAOS IVI guest wrapper lives alongside the drawing core in
`org.de4sdv.hmidisplay.ivi` (`app/Android.bp`, `contract/Android.bp`,
`app/AndroidManifest.xml`, `sepolicy/de4sdv_hmi_scene_app.te`, and
`scripts/stage_scene_drawing_app.sh`): it subscribes to
`de4sdv.hmi.v1.DisplaySceneMessage` through the SDV Gateway, maps valid
messages into `DisplayScene` for `SceneView` (defaulting to `chase` +
`dark`), writes frame-commit JSONL records, and sends heartbeats to the
HAR `DriverUIService`. Its pure-Java mapping, heartbeat policy, and record
writer are host-JVM-tested (`tests/test_ivi_app_jvm.py`); AOSP compilation
and on-guest Cuttlefish execution are not yet performed.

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
  stand-ins of `View`, `Canvas`, `Paint`, `Path` and the shaders, mask
  filters and typefaces the chase look uses: for each look, both sizes
  and three scenes, its draw calls equal those of the draw list by each
  look's rules (the chase look in both palettes: one call per paint
  operation of `ChasePainter`),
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
