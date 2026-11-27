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

The main source set compiles `../app/src`, the scene app's sources; until
they exist the harness proves itself on a fixture view of its own
(`FixtureRenderCases`: shapes, a polyline and text in known colours).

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
```

`render_scenes.sh` refuses a dirty worktree. It writes the PNG files, their
manifests, `index.json` and the tool outputs (`tools/`) into the out dir,
which must lie outside the worktree. Its last line is `RENDER_DONE rc=<n>`.
Set `DE4SDV_GRADLE_OFFLINE=1` once the Gradle cache holds the artifacts.
