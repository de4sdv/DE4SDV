# HMI display bench (INC-HMI-001)

Status: draft, not yet validated.

## The problem

The driver-facing HMI display draws the scene that the driving candidate
gives: the lane points, the path, the objects with their levels and, when
the scene has one, the object that the system acts on, with its distance and
the speed of the closest object. In the car's design the scene drawing app,
`SceneDrawingApplication`
(`hmi_display_physical_software_realization.sysml:348-371`), draws it in the
scene area of the display of the IVI VM.

The bench that runs the app in the IVI VM does not exist yet. Before it, the
first look of slice 10b shows the app's own drawing on a test host: scenes
in the display's own form, drawn by the app's view code and saved as
images, so that the drawing can be seen and judged early. The look of the
scene is out of the model's scope
(`hmi_display_framing.sysml:228-233`).

The model files named here lie in
`textual-notation-of-model/packages/features/hmi/`.

## What the folder holds

Now:

- [`scene-form/`](scene-form/README.md): the scene file form, the file in
  which the first look's scenes travel from a scene source to the render
  harness. A validator, a loader and one canonical writer, with tests.
- [`scene-contract/`](scene-contract/README.md): the additive SOME/IP and
  SDV Gateway Data Tunnel contract (`0x4df2` `DisplaySceneMessage` and
  `0x4df3` renderer vehicle-data ext topics), strict binary wire codecs,
  generated VSIDL, ACL policies, and host staging scripts, with tests.
- [`scene-drawing-app/`](scene-drawing-app/README.md): the scene drawing
  app's drawing core (`org.de4sdv.hmidisplay.scene`) plus the AAOS IVI
  guest wrapper (`org.de4sdv.hmidisplay.ivi`, `Android.bp`, manifest,
  SEPolicy, and staging script) for SDV Gateway subscription, frame-commit
  logging, and HAR heartbeat forwarding, with host JVM and staging tests.
- [`scene-drawing-app/host-render/`](scene-drawing-app/host-render/README.md):
  the harness that renders the app's view on a test host into images, each
  with a caption band and a manifest.
- [`scene-stand-in/`](scene-stand-in/README.md): the scripted stand-in
  scenes of the first look, one file in the scene file form.
- [`scene-replay/`](scene-replay/README.md): the replay extractor, frame
  selector and translator from a recorded run of the candidate into the
  same scene file form, with committed replay scene files and tests.
- [`har-customization/`](har-customization/README.md): the OEM patch series
  and localized string bundle (`default.protobuf`) for the pinned AAOS
  Display Safety reference HAR app (`km/h` speed display, collision warning
  banner + chime, and warning-unavailable notice on external SOME/IP topics,
  without modifying `framework/`), with patch-hygiene and locale tests.
- [`bench-session/`](bench-session/README.md): the live SOME/IP-SD + TCP
  feeder (`0x4df2` scene, `0x4df3` speed/collision-warning/warning-unavailable),
  3-guest Cuttlefish HAR-over-IVI overlay generator and boot/capture scripts,
  and time-aligned CARLA + cluster video composer, with loopback and alignment
  tests.

The AAOS IVI guest wrapper, SOME/IP interop assets, and HAR patch series
are host- and contract-tested only; AOSP image compilation and on-guest
execution on the Cuttlefish bench are not yet performed.

The suite `hmi-display-bench (INC-HMI-001)` in
`tools/run_bench_unit_tests.py` lists the test folders of all these parts;
the runner skips each folder that holds no tracked test yet.

## What it is, and what it is not

- The folder holds System 2 tooling (the scene form, the render harness,
  the stand-in scenes, the replay) and one build item of System 1 that the
  model names: the scene drawing app, "a build item, named here, not
  claimed" (`hmi_display_physical_software_realization.sysml:350-351`).
- It is no evidence. No verification case has started and no evidence
  record exists; every claim of the slice is a claim to be proven
  (`hmi_display_verification_evidence.sysml:1166-1172`). An image of the
  first look is no frame of the car's display. It has no vehicle speed, no
  warning and no timing meaning.
- The candidate gives no scene at its boundary, so the scenes are those of
  a context stand-in. A verdict of REQ-HMI-001 or REQ-HMI-002 would hold for
  the scenes of that stand-in, not for an output of the candidate
  (`hmi_display_verification_evidence.sysml:1109-1117`).
- How a drawn position is read against the scene is not set yet
  (GAP-HMI-003, `hmi_display_physical_software_realization.sysml:977-986`).
