# HMI display bench session: SOME/IP feeder, 3-guest overlay, and video composition (INC-HMI-001)

Status: draft, host- and contract-tested only; not yet validated on GCP.

## Purpose

These tools connect a scene and telemetry source to the live 3-guest AAOS Cuttlefish stack. In that stack, `vm0` HAR overlays `vm1` IVI display 1, while `vm2` SDV Core runs `someip_broker`:

- [`someip_sd.py`](someip_sd.py) — Pure-Python SOME/IP-SD (`OfferService`, `FindService`,
  `SubscribeEventgroup`, `SubscribeEventgroupAck`) and SOME/IP Notification framing matching
  `vsomeip` 3.x and `score-broker-path-bench`.
- [`timeline.py`](timeline.py) — Builds a deterministic timeline from validated `scene-form` or
  `scene-replay` files and real `score_interface.jsonl` telemetry. It converts `in.vehicle_speed`
  (`speed_mps * 3.6` to `km/h`), reads `out.warning_request` transitions, and applies explicit
  `warning_unavailable` fault schedules. It never invents synthetic scene geometry or simulator truth.
- [`someip_feeder.py`](someip_feeder.py) — Provides an async TCP and UDP SOME/IP-SD provider for
  `0x4df2` (TCP `30512`, `DisplaySceneMessage`) and `0x4df3` (TCP `30513`). Service `0x4df3`
  carries `vehicle-speed-ext`, `collision-warning-ext`, and `warning-unavailable-ext`. It supports
  real-time replay and `--stream-stdin` live NDJSON feeding, and logs every transmitted packet to
  `feeder_tx.jsonl`.
- [`cuttlefish_overlay.py`](cuttlefish_overlay.py) — Generates and validates the 3-guest `cvd load`
  overlay JSON and an explicit SELinux-mode manifest (`overlay_manifest.json`). In that overlay,
  `vm0` HAR (`1920x720`) overlays `vm1` IVI display 1 (`1920x720`), and `vm2` SDV Core sets
  `androidboot.sdv.someip.enable=true`.
- [`scripts/boot_hmi_three_guests.sh`](scripts/boot_hmi_three_guests.sh) — Checks the Vulkan
  SwiftShader ICD, renders the overlay JSON, and boots the 3-guest group. It then installs
  `De4sdvHmiSceneDrawingApp.apk` and launches `MainActivity` (`chase` + `dark`) on IVI display 1
  beneath HAR.
- [`scripts/capture_hmi_session.sh`](scripts/capture_hmi_session.sh) — Records IVI cluster
  video with host/guest clock brackets, captures HAR DRM framebuffers via
  `har_screencap_dump --output`, pulls `scene_frames.jsonl` and logcats, and writes `SHA256SUMS`.
- [`compose_hmi_video.py`](compose_hmi_video.py) — Time-aligned CARLA chase-view + cluster
  video planner (`--plan-only`) and `ffmpeg` stacked composer (`--render`), auditing held
  frames in `manifest.json` and `timeline.csv`.

## Explicit non-claims

- All tests under `tests/` exercise wire framing, loopback sockets, overlay config invariants,
  and alignment math on the test host only.
- On-guest Cuttlefish overlay composition, HAR chime playback, and `VC-HMI-*` verification
  cases have not yet been executed.
