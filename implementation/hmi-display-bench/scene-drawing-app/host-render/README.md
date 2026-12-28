# Host render harness of the scene drawing app

Status: draft, not yet validated. Test tooling, not a model element.

## The problem

The scene drawing app draws each scene of the display on the bench.
Before the bench exists, a reviewer wants to see real pixels from the
app's own view code. They want a reproducible render from a known commit
and a known input. A sketch or a mock-up would show what someone thinks
the view draws, not what it draws.

## What the harness does

It renders Android view code into PNG files on a plain Linux x86_64 host:

- a JVM Gradle project with no Android Gradle Plugin and no Android SDK;
- Robolectric in its native graphics mode, so the view draws through the
  real Android graphics code into an ARGB_8888 bitmap, text included;
- every artifact pinned by SHA-256 in `gradle/verification-metadata.xml`.
  Robolectric takes the SDK jar from the verified Gradle artifact, and the
  test JVM has no network (no download at test time);
- below the scene area the harness draws a caption band; the scene area's
  pixels are the view's alone;
- one manifest JSON per image and an `index.json` record traceability.
  They tie each image to its code commit, input file bytes at that
  commit, and tool versions.

The main source set compiles `../app/src` and bundles `../app/resources`
whole: no class or bundled font resource is excluded. It compiles against
the SDK jar and, compile only, the Robolectric artifact. The instrumented
SDK jar's `View` implements Robolectric's bytecode interfaces, so
`SceneView` (a `View`) compiles only with them on the class path. The
harness also proves itself on a fixture view of its own
(`FixtureRenderCases`: shapes, a polyline and text in known colours).

## What an image is and is not

An image shows the scene area as the view drew it on a test host. It is
not the car's display, not the IVI VM, and not the renderer's plane. The
scene area is one part of a display that the model lays out elsewhere.
Every caption states that it shows a stand-in scene or a recorded-run
replay, not the car's display. It also notes that the image carries no
vehicle speed, warning, or timing meaning.

The harness runs no verification case and claims nothing: "every claim of
this slice is a claim to be proven"
(`hmi_verification.sysml, hmiCounterClaimEnvironmentOpenNoVerdict`). The app is "a build
item, named here, not claimed"
([`SceneDrawingApplication`](../../../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_physical_software_realization.sysml)).
How the scene looks is out of the model's scope
(`HmiDisplaySystem` in the shared display model). The drawing tolerance is
not set (`gapHmiDrawingToleranceUnset` in the realization), so no text
here states one. The [HMI design](../../../../textual-notation-of-model/packages/shared-assets/hmi/)
uses the [shared display boundary](../../../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_system.sysml)
and the [verification cases](../../../../textual-notation-of-model/packages/shared-assets/verification/hmi_verification.sysml).

The scene area is 800 x 720 px, a placeholder: the model sets no place or
size of the scene area. Each manifest records where its size came from.

## Scene render cases

`SceneFileCases` turns a scene file (`../../scene-form/README.md`) into
render cases, five per scene in file order. `SceneView` draws `plan`,
`road`, `strip`, and `chase` in both `dark` and `light` palettes (the
start setting `scenePalette`). It reads the file with the `org.json`
classes of the Android runtime that Robolectric loads; no JSON library is
added. The case set `stand-in` (`RenderCaseSets`) is the stand-in file
`../../scene-stand-in/scenes/first-look-stand-in.json`: six scenes, 30
cases, each named `<sceneId>-<look>` or, for the chase look,
`<sceneId>-chase-<palette>`. The `replay` case set uses two files from
`../../scene-replay/scenes/`: `replay-20261119-score-run1.json` (one
scene) and `replay-20261119-score-calib-steer.json` (two scenes). This
gives 15 cases, each naming its own file.

Caption line 1 follows `source.kind`: `scripted-stand-in` (stand-in) or
`recorded-run-replay` (replay), not the car's display. It adds that the
image has no vehicle speed, warning, or timing meaning. Any other kind is
refused. A replay's line 1 names the UTC calendar date of
`source.detail.session`, an optional prefix and UTC stamp (such as
`incoming_20261119T174606Z` or `20261128T081500Z`). A missing session, a
malformed stamp, text after `Z`, or an invalid date or time refuses the
whole file. The first look's replay files, of 2026-11-19, keep their line
1 byte for byte. A stand-in needs no session. Line 2 reads
`scene <id>  look <look>  code <8 hex>  input <file> sha256 <8 hex>`, with
`  palette <palette>` after the look for the chase look. The manifest
records the input file's repo path, its SHA-256 at the code commit, the
look, and `scenePalette` (null for non-chase looks).

`PngRenderer.wrap` wraps each line to the band's width. Line 2 joins fields
with two spaces. It wraps only between fields, never inside one, so
`<file> sha256 <8 hex>` stays on one row. Line 1 wraps at its spaces.

`SceneRenderTest` checks plan, road, and strip pixels against the
`SceneLayout` draw list for each scene, look, and size, using
`ScenePalette` colours:

- the centre pixel of each object mark has its level's colour;
- with an acted-on pair, a probe on the bar has the acted-on colour. The
  probe picks the first point along the bar from its first end beyond
  `size() + 2 px` from any later primitive. For a bar outside the look's
  range, one pixel of the acted-on colour within the bar's width suffices;
  no first-look scene has such a bar;
- without the pair, no pixel of the scene area has the acted-on colour;
- the four corners, inset 2 px, have the background colour, unless a
  primitive lies within its `size()` + 2 px of the corner;
- for every look, the caption band lies below the scene area and holds
  glyph pixels. The scene area matches the view drawn without the band. In
  the chase look, each case has one own car in its colour, with its rear
  centre at the bottom centre.

`ChaseRenderTest` checks chase-look pixels in both palettes against values
computed from `render.js` (projection, fog, car box/colours, pill,
vignette). Each check uses a stated per-channel tolerance:
- each car's roof centre matches its level's colour (tolerance 8);
- the acted-on car's ring has the accent colour on its left end (24);
- the pill has the accent colour (6) and holds its white text;
- the own car's light bar has the tail colour in its row band (10);
- lane lines appear at 10 m to 40 m (at least 20 off the empty scene) and
  nowhere without lane points (matching the empty scene);
- the ground has each palette's colours (4).
The tolerances say only how close the host render comes to the mockups'
formulas.

Each check reads pixels where the draw list leaves no doubt. None sets a
drawing tolerance, which is not set
(GAP-HMI-003, `gapHmiDrawingToleranceUnset`), and none runs
a verification case. `tests/test_host_render_scene_cases.py` renders the
sets `stand-in` and `replay` end to end and checks each manifest.

## An input outside the repository (previews only)

A preview can draw an uncommitted scene file, such as a whole recorded
run's scene file that is too large to commit. Such a render is never a
render of record: its input has no commit that holds it.

- The `scene-file` case set reads the file at `-Dde4sdv.render.sceneFile`
  via `SceneFileCases.fromBytes`. Its caption follows `source.kind` just
  like committed files. A missing property, a relative path or an
  unreadable file is refused.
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
