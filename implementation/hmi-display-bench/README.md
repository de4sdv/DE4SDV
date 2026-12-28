# HMI display bench (INC-HMI-001)

Status: draft, not yet validated.

## The problem

The driver-facing HMI display draws the scene that the driving candidate gives. It draws the lane points, the path, and the objects with their levels. When the scene has an object that the system acts on, the display also draws that object's distance and the closest object's speed. In the vehicle design, [`SceneDrawingApplication`](../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_physical_software_realization.sysml) draws that scene in the scene area of the IVI VM display.

Host- and contract-tested bench parts for the IVI VM exist (`scene-contract/`, `scene-drawing-app/`, `har-customization/`, `bench-session/`). However, AOSP compilation, on-guest Cuttlefish execution, and target verification remain pending. Alongside this, the first look of slice 10b shows the app's own drawing on a test host. It renders scenes in the display's own form through the app's view code and saves images. Reviewers can therefore inspect and judge the drawing early. The look of the scene is out of the model's scope (`HmiDisplaySystem` in the shared display model).

The [HMI design](../../textual-notation-of-model/packages/shared-assets/hmi/)
uses the [shared display boundary](../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_system.sysml)
and the [verification cases](../../textual-notation-of-model/packages/shared-assets/verification/hmi_verification.sysml).

## What the folder holds

Now:

- [`scene-form/`](scene-form/README.md): the scene file form, the file in
  which the first look's scenes travel from a scene source to the render
  harness. A validator, a loader and one canonical writer, with tests.
- [`scene-contract/`](scene-contract/README.md): the additive SOME/IP and
  SDV Gateway Data Tunnel contract (`0x4df2` `DisplaySceneMessage` and
  `0x4df3` renderer vehicle-data ext topics). It holds strict binary wire
  codecs, generated VSIDL, ACL policies, and host staging scripts, with
  tests.
- [`scene-drawing-app/`](scene-drawing-app/README.md): the drawing core
  (`org.de4sdv.hmidisplay.scene`) and the AAOS IVI guest wrapper
  (`org.de4sdv.hmidisplay.ivi`, `Android.bp`, manifest, SEPolicy, staging
  script). The wrapper handles SDV Gateway subscription, frame-commit
  logging, and HAR heartbeat forwarding, with host JVM and staging tests.
- [`scene-drawing-app/host-render/`](scene-drawing-app/host-render/README.md):
  the harness that renders the app's view on a test host into images, each
  with a caption band and a manifest.
- [`scene-stand-in/`](scene-stand-in/README.md): the scripted stand-in
  scenes of the first look, one file in the scene file form.
- [`scene-replay/`](scene-replay/README.md): the replay extractor, frame
  selector, and translator from a recorded candidate run into the scene
  file form. Includes committed replay scene files and tests.
- [`har-customization/`](har-customization/README.md): the OEM patch series
  and localized string bundle (`default.protobuf`) for the pinned AAOS
  Display Safety reference HAR app. It adds a `km/h` speed display,
  collision warning banner + chime, and warning-unavailable notice on
  external SOME/IP topics. It never modifies `framework/` and includes
  patch-hygiene and locale tests.
- [`bench-session/`](bench-session/README.md): the live SOME/IP-SD + TCP
  feeder (`0x4df2` scene, `0x4df3` speed, collision-warning, and
  warning-unavailable). It also holds the 3-guest Cuttlefish HAR-over-IVI
  overlay generator, boot and capture scripts, and time-aligned CARLA +
  cluster video composer, with loopback and alignment tests.

The AAOS IVI guest wrapper, SOME/IP interop assets, and HAR patch series
are host- and contract-tested only. AOSP image compilation and on-guest
execution on the Cuttlefish bench are not yet performed.

The suite `hmi-display-bench (INC-HMI-001)` in
`tools/run_bench_unit_tests.py` lists the test folders of all these parts;
the runner skips each folder that holds no tracked test yet.

## What it is, and what it is not

- The folder holds System 2 tooling (the scene form, render harness,
  stand-in scenes, and replay) and one System 1 build item. That item is
  the scene drawing app, "a build item, named here, not claimed"
  (`SceneDrawingApplication` in `hmi_display_physical_software_realization.sysml`).
- It is no evidence. No verification case has started and no evidence
  record exists; every claim of the slice is a claim to be proven
  (`hmi_verification.sysml, hmiCounterClaimEnvironmentOpenNoVerdict`). An image of the
  first look is no frame of the car's display. It has no vehicle speed, no
  warning and no timing meaning.
- The candidate gives no scene at its boundary, so the scenes are those of
  a context stand-in. A verdict of REQ-HMI-001 or REQ-HMI-002 would hold for
  the scenes of that stand-in, not for an output of the candidate
  (`hmi_verification.sysml, hmiCounterClaimSceneFromAStandIn`).
- How a drawn position is read against the scene is not set yet
  (GAP-HMI-003, `gapHmiDrawingToleranceUnset` in `hmi_display_physical_software_realization.sysml`).
