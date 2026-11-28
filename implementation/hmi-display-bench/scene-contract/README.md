# HMI display scene contract and SDV Core SOME/IP interop (INC-HMI-001 slice 10b)

Status: draft, bench-only, not yet validated.

## Scope

Typed Data Tunnel and SOME/IP interop contract connecting the S-CORE host to the AAOS SDV Core,
IVI, and Media guests for INC-HMI-001:

- **Service `0x4df2` (reliable TCP `30512`, event `0x8001`):** `de4sdv.hmi.v1.DisplaySceneMessage`
  translated in AOSP SOME/IP `REFLECTION` mode onto Data Tunnel service unit
  `de4sdv-hmi-display-scene` (`MAP-HMI-SCENE`).
- **Service `0x4df3` (reliable TCP `30513`, events `0x8001`..`0x8003`):** HAR external vehicle
  data topics (`vehicle-speed-ext`, `collision-warning-ext`, `warning-unavailable-ext`) bridged
  into `com.sdv.google.display_safety.{VehicleSpeed,TellTaleStatus}` (`MAP-HMI-VEHICLE-SPEED`,
  `gapHmiRendererCollisionWarning`, `GAP-HMI-001`).
- **Additive over prior benches:** retains `0x4dee` (`30509`), `0x4df0` (`30510`), and `0x4df1`
  (`30511`) unchanged; `scripts/render_stack_config.py` refuses any config that alters or drops
  an existing service or acceptance range.

## Files

- `service_ids.json`: single source of truth for SOME/IP IDs, Data Tunnel units, array bounds,
  IVI subject, and HAR heartbeat channel parameters.
- `contract/de4sdv_hmi_display_scene.proto`: PDK29 VSIDL publication protobuf consumed by both
  SDV Core `vsidlc` and `scene-drawing-app/contract/Android.bp`.
- `codec/scene_someip.py`: independent big-endian SOME/IP struct encoder/decoder and lossless
  converter from `scene_form.py` messages.
- `interop/`: canonical SOME/IP type definitions, generated `de4sdv_hmi_display_scene.vsidl`
  (`python3 scripts/gen_scene_someip_vsidl.py --check`), broker bundle/ACL overlays, IVI ACLs,
  and `vsomeip_config.json` template.
- `scripts/stage_sdv_core_interop.sh`: `check`, `render`, `stage`, and `revert` into `AOSP_TOP`.
