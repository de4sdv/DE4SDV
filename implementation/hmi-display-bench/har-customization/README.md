# DE4SDV HAR OEM customization patch series (INC-HMI-001 slice 10b)

Status: draft, bench-only, not yet validated on GCP Media build.

## Pin and scope boundary

Targets AOSP `platform/packages/services/display_safety` at `android17-release` commit
`951af0fd68b691a69bab68542c981291ad4cf1c3`.

Per AAOS Display Safety documentation, Google provides the `framework/` crates and PAL while OEMs
customize the reference HAR app (`reference/`), service catalog (`service/`), and assets. Every
patch in this series stays strictly outside `framework/` (enforced by `tests/test_har_customization.py`).

## Patch series

1. **`patches/0001-de4sdv-har-metric-kmh-and-locale-default.diff`** (`GAP-HMI-006`):
   - Initializes `harry-app-core` with `Locale::Default` (activating `default.protobuf` string
     localization in `TextHelper`) and `DistanceUnit::Metric`.
   - Treats incoming `VehicleSpeed` as `km/h` directly (COVESA VSS `Vehicle.Speed`) and scales
     the cluster speedometer needle over `0..160 km/h`.
2. **`patches/0002-de4sdv-har-collision-warning-and-ext-topics.diff`** (`gapHmiRendererCollisionWarning`, `GAP-HMI-001`):
   - Adds `collision-warning` / `collision-warning-ext` and `warning-unavailable` /
     `warning-unavailable-ext` `TellTaleStatus` topics to `vehicledata_system.vsidl`, SDV service
     ACLs (including `SomeIpBrokerPublisher` on `TellTaleStatus`), `har-sdv-service`,
     `vehicledata_publisher_service`, `harry-control-api`, `harry-grpcio-server`,
     `harry-tonic-server`, and `harry-rpc-client`.
   - Wires `ActiveAlert::CollisionWarning` at highest priority with a red `NotificationVariant::Emergency`
     banner and immediate audible `Alert` chime on rising edge. Also wires
     `ActiveAlert::WarningUnavailable` at lower priority with an amber `NotificationVariant::Warning`
     banner. Both alerts stay active until cleared.
   - Fixes `VehicleState::update_alerts` alert removal (`remove(&alert_type)` instead of the
     wildcard `matches!` pattern that cleared unrelated alerts).
3. **`patches/0003-de4sdv-har-hide-center-weather-panel.diff`**:
   - Binds `#har-panel2-2` and `Weather/M` in `reference/harry-app-core/src/ui/model.rs` to
     `Visibility(false)`. That hides the stock weather/date card so it does not overlay the ego
     vehicle inside the center IVI ADAS scene window.
4. **`patches/0004-de4sdv-har-loopback-audio-and-fcw-hold.diff`**:
   - Adds a `DeviceMode::LoopbackMono` (`card 4, device 0`, 48 kHz mono S16_LE) fallback in
     `reference/platforms/har-platform-android/src/audio/v2.rs`. With this fallback, `AudioManager`
     initializes cleanly and plays `AppAudioAsset::Alert` on `sdv_har_cf` when `sdv_audio_mixer`
     holds `card 0, device 0` exclusively.
   - Adds an optional `collision_warning_min_hold_ms` field to `HarryAppOptions` with default `0`.
     That default preserves immediate clear latency for `REQ-HMI-004`, while non-zero values
     configure a minimum visual dwell floor on bench runs.
5. **`assets/default.protobuf`** (generated deterministically by `scripts/generate_metric_locale.py`
   from `assets/upstream_default_locale.json` + `assets/locale_overrides.json`):
   - Sets `label_mph = "km/h"`, `label_high_voltage_alert = "COLLISION WARNING"`,
     `desc_charge_now_to_avoid_malfunction[_1] = "BRAKE NOW"`,
     `label_low_tire_pressure = "WARNING UNAVAILABLE"`, and
     `label_please_check_tire_pressure = "Collision warning offline"`.
6. **`scripts/patch_warning_banner_dcf.py`** (applied deterministically in place to
   `service/harry-prebuilt/data/assets/common/figma/CuF1b1eAIukB6YszX6B5OZ` by `apply_har_patches.sh`):
   - Fixes upstream `Alert/S` vertical clipping (`172 px` card at `ty = -35` inside a `102 px`
     container). It sizes `Alert/S` to `571 × 94 px` (`ty = 4`) with zero spacer overflow and
     `539 px` full-width centered text.
   - Replaces the dark charcoal `VariableColor` card fill with solid safety red (`#CC1818`) for
     `NotificationVariant::Emergency` and warning amber (`#C2720A`) for
     `NotificationVariant::Warning`. It sets bold pure-white title text (`700`) and crisp
     warm-white subtitle text (`600`).
   - Moves the `Notification` instance in `#HAR-stage` from `y = 612` (overlapping the center IVI
     ego vehicle) to `y = 24` (clear top-center cluster space between dials).
