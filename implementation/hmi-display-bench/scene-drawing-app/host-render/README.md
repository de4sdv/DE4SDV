# Host render harness of the scene drawing app

Status: draft, not yet validated. Test tooling, not a model element.

## The problem

The scene drawing app draws each scene of the display on the bench. Before
the bench exists, a reviewer wants to see real pixels from the app's own view
code: what a scene looks like when the view draws it, made reproducibly from
a known commit and a known input. A sketch or a mock-up would show what
someone thinks the view draws, not what it draws.

## What the harness does

It renders Android view code into PNG files on a plain Linux x86_64 host:

- a JVM Gradle project with no Android Gradle Plugin and no Android SDK;
- Robolectric in its native graphics mode, so the view draws through the
  real Android graphics code into an ARGB_8888 bitmap, text included;
- every artifact pinned by SHA-256 in `gradle/verification-metadata.xml`;
  Robolectric takes the SDK jar from the verified Gradle artifact, and the
  test JVM has no network (no download at test time);
- below the scene area the harness draws a caption band; the scene area's
  pixels are the view's alone;
- one manifest JSON per image and an `index.json` tie each image to its code
  commit, its input file's bytes at that commit and the tool versions.

The main source set compiles `../app/src` and bundles `../app/resources`
whole: no class or bundled font resource is excluded. It compiles against the SDK jar and, compile only,
the Robolectric artifact: the instrumented SDK jar's `View` implements
Robolectric's bytecode interfaces, so `SceneView`, a `View`, compiles only
with them on the class path. The harness also proves itself on a fixture
view of its own (`FixtureRenderCases`: shapes, a polyline and text in
known colours).

## What an image is and is not

An image shows the scene area as the view drew it on a test host. It is not
the car's display, not the IVI VM and not the renderer's plane: the scene
area is one part of a display that the model lays out elsewhere. Every
caption says so: a stand-in scene (or a replay of a recorded run), not the
car's display, with no vehicle speed, no warning and no timing meaning.

The harness runs no verification case and claims nothing: "every claim of
this slice is a claim to be proven"
(`hmi_display_verification_evidence.sysml:1166-1171`). The app is "a build
item, named here, not claimed"
(`hmi_display_physical_software_realization.sysml:348-351`). How the scene
looks is out of the model's scope (`hmi_display_framing.sysml:228-233`).
The drawing tolerance is not set (`gapHmiDrawingToleranceUnset`,
`hmi_display_physical_software_realization.sysml:977-986`), so no text here
states one. The model files are under
`textual-notation-of-model/packages/features/hmi/`.

The scene area is 800 x 720 px, a placeholder: the model sets no place or
size of the scene area. Each manifest records where its size came from.

## Scene render cases

`SceneFileCases` turns a scene file (`../../scene-form/README.md`) into
render cases: five per scene, in the file's order, each drawn by the
app's `SceneView`: the looks `plan`, `road` and `strip`, then the look
`chase` in the palettes `dark` and `light` (the start setting
`scenePalette`). It reads the file with
the `org.json` classes of the Android runtime that Robolectric loads; no
JSON library is added. The case set `stand-in` (`RenderCaseSets`) is the
stand-in file `../../scene-stand-in/scenes/first-look-stand-in.json`: six
scenes, 30 cases, each named `<sceneId>-<look>` or, for the chase look,
`<sceneId>-chase-<palette>`. The case set `replay` is
the two replay files of `../../scene-replay/scenes/`, score_run1's
(`replay-20261119-score-run1.json`, one scene) and then
score_calib_steer's (`replay-20261119-score-calib-steer.json`, two
scenes): 15 cases, each naming its own file.

Caption line 1 follows the file's `source.kind`: a stand-in scene
(`scripted-stand-in`) or a replay of a recorded run
(`recorded-run-replay`), not the car's display, with no vehicle speed, no
warning and no timing meaning. Any other kind is refused. A replay's
line 1 names the bench run's date: the calendar date, UTC, of the file's
own `source.detail.session`, an optional prefix and a UTC stamp such as
`incoming_20261119T174606Z` or `20261128T081500Z`. A missing session, a
value that is no such stamp or text after its `Z`, and a stamp of no real
date or time refuse the whole file. The first look's replay files, of
2026-11-19, keep their line 1 byte for byte. A stand-in needs no session.
Line 2 reads
`scene <id>  look <look>  code <8 hex>  input <file> sha256 <8 hex>`, with
`  palette <palette>` after the look for the chase look. The manifest
names the file's repo path, the SHA-256 of its bytes at the code commit,
the look and the palette (`scenePalette`, null for the other looks).

`PngRenderer.wrap` wraps each line to the band's width. Line 2 is a line of
fields joined by two spaces: it wraps only between its fields, never inside
one, so `<file> sha256 <8 hex>` stays on one row. Line 1 wraps at its
spaces.

`SceneRenderTest` checks each case's pixels against the draw list that
`SceneLayout` gives for the same scene, look and size, in the colours of
`ScenePalette`, for the plan, road and strip looks:

- the centre pixel of each object mark has its level's colour;
- with an acted-on pair, a probe on the bar has the acted-on colour. The
  probe is the first point along the bar, from its first end, that lies
  more than its `size()` + 2 px from every primitive drawn after the bar.
  For a bar outside the look's range, one pixel of the acted-on colour
  within the bar's width suffices; no first-look scene has such a bar;
- without the pair, no pixel of the scene area has the acted-on colour;
- the four corners, inset 2 px, have the background colour, unless a
  primitive lies within its `size()` + 2 px of the corner;
- for every look, the caption band lies below the scene area and holds
  glyph pixels, and the scene area equals the view drawn without the
  band; in the chase look, each case has one own car, in its colour,
  with its rear centre at the bottom centre.

`ChaseRenderTest` checks the chase look's pixels, in both palettes,
against values it computes itself from the mockups' formulas (`render.js`:
the projection, the fog, the car's box and colours, the pill and the
vignette), each within a tolerance per channel that it states: each car's
roof centre has its level's colour (8), the ring of the acted-on car has
the accent colour on its left end (24), the pill has the accent colour
(6) and holds its white text, the own car's light bar has the tail colour
in its row band (10), the lane lines show at 10 m to 40 m (at least 20
off the empty scene) and nowhere in a scene without lane points (equal to
the empty scene), and the ground has each palette's colours (4). The
tolerances say only how close the host render comes to the mockups'
formulas.

Each check reads pixels where the draw list leaves no doubt. None sets a
drawing tolerance, which is not set
(`hmi_display_physical_software_realization.sysml:977-986`), and none runs
a verification case. `tests/test_host_render_scene_cases.py` renders the
sets `stand-in` and `replay` end to end and checks each manifest.

## An input outside the repository (previews only)

A preview can draw a scene file that is not committed, such as the scene
file of a whole recorded run, which is too large to commit. Such a render
is never a render of record: its input has no commit that holds it.

- The case set `scene-file` reads the file at the absolute path in
  `-Dde4sdv.render.sceneFile` through `SceneFileCases.fromBytes`, so the
  caption follows its `source.kind` as for the committed files. A missing
  property, a relative path or an unreadable file is refused.
- `-Dde4sdv.render.looks` takes a comma list of `sceneLook` settings,
  verbatim, and keeps the cases of those looks in any case set. A value
  that `SceneLook.fromSetting` does not take is refused. Without it, every
  look renders, as before.
- `-Dde4sdv.render.palettes` takes a comma list of `scenePalette` settings,
  verbatim, and filters looks that carry a palette (`chase`) to those
  palettes while leaving other looks untouched. Invalid values are refused
  by `ChasePalette.fromSetting`. Without it, both palettes render.
- `render_scenes.sh` passes `DE4SDV_RENDER_SCENE_FILE`,
  `DE4SDV_RENDER_LOOKS`, `DE4SDV_RENDER_PALETTES` and
  `DE4SDV_RENDER_INPUT_PRODUCER` through. A scene
  file must be the absolute path of a file, and it needs a producer. The
  clean-tree check stays.
- `host_render_manifest.py` takes the SHA-256 of such a file from its
  bytes. The manifest and the index entry say `inputCommitted: false`, and
  they name the path and the `inputProducer` (`--input-producer`, required
  for such an input). Their `inputNote` reads: "an input outside the
  repository: for previews only, never a render of record". An absolute
  path inside the repository is refused. Committed inputs keep the
  manifest of before.

```bash
DE4SDV_RENDER_SCENE_FILE=/abs/path/scenes.json \
DE4SDV_RENDER_INPUT_PRODUCER="what made the file" DE4SDV_RENDER_LOOKS=road \
  bash scripts/render_scenes.sh <worktree> <out dir> 800x720 scene-file
```

`tests/test_host_render_scene_file_input.py` renders a copy of a committed
replay file this way, end to end, and `SceneFileInputTest` holds the case
set and the filter.

## Pinned versions

| Item | Version |
| --- | --- |
| Gradle | 9.9.2, installed by `scripts/install_gradle.sh` |
| JDK | Temurin 21.0.13+9 |
| Robolectric | 4.18.1 |
| SDK level | 35 (`android-all-instrumented` 15-robolectric-14663667-2-i7) |
| Graphics mode | NATIVE (`nativeruntime-dist-compat` 1.0.20) |

Robolectric's own two `androidx.test` modules, `androidx.test:monitor` and
`androidx.test.espresso:espresso-idling-resource`, come from Google's Maven
repository and are AARs; the build hands the JVM their `classes.jar`. The
build declares that repository in an `exclusiveContent` block with exactly
these two modules: it serves nothing else, and they come from nowhere else.
Robolectric's Conscrypt provider is off (`@ConscryptMode(OFF)`): it would
initialise the SDK's build class outside the sandbox. The render tests need
no TLS.

## Files

| File | Role |
| --- | --- |
| `build.gradle.kts`, `settings.gradle.kts` | the JVM project |
| `gradle/verification-metadata.xml` | SHA-256 of every artifact |
| `src/test/java/.../render/` | `RenderCase`, `PngRenderer`, cases, tests |
| `host_render_manifest.py` | manifests and `index.json` of a render run |
| `scripts/install_gradle.sh` | pinned Gradle, checked by its SHA-256 |
| `scripts/render_scenes.sh` | one render run on the test host |
| `tests/` | pytest: installer, manifests, Gradle driver, end to end |

## How to rerun

The render tests run on the x86 test host only. In CI the pytest tests that
need no Gradle run and the Gradle ones skip, because `DE4SDV_GRADLE` is not
set.

```bash
bash scripts/install_gradle.sh 9.9.2 \
  971fcd7150ca4ba04852c0b2ca0d2d0ab9468e14b03473eab19528809914c76b
export DE4SDV_GRADLE=$HOME/tools/gradle-9.9.2/bin/gradle
export DE4SDV_JDK=/opt/jdk/jdk-21.0.13+9
python -m pytest -q tests
bash scripts/render_scenes.sh <worktree> <out dir> 800x720 fixture
bash scripts/render_scenes.sh <worktree> <out dir> 800x720 stand-in
bash scripts/render_scenes.sh <worktree> <out dir> 800x720 replay
```

`render_scenes.sh` refuses a dirty worktree. It writes the PNG files, their
manifests, `index.json` and the tool outputs (`tools/`) into the out dir,
which must lie outside the worktree. Its last line is `RENDER_DONE rc=<n>`.
Set `DE4SDV_GRADLE_OFFLINE=1` once the Gradle cache holds the artifacts.
