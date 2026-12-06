# INC-ODD-001 Evidence of Record: Campaign `odd-live-20261206`

This directory holds the machine-readable records of judged Phase 10b campaign
`odd-live-20261206` (`stage3-live-campaign-20261206T163546Z`) for `INC-ODD-001`
(`ODD-CONFIG-001`). The campaign ran on tested commit
`595eb71eb3e09ba37c4decafb36b2c98a389bef1`, which merged to `main` as
`7ecb7ac87ea42de84780268bd1ffff71c26f5338` with identical tree
`e5735996ce6bef73af2841767673917750e841ae`. Repository presence proves only that
Git controls these records at a revision. See
[Evidence Management](../../../../docs/evidence-management.md) for evidence
rules.

## What ran

- **Bench commit:** `7ecb7ac87ea42de84780268bd1ffff71c26f5338` (tested feature
  commit `595eb71eb3e09ba37c4decafb36b2c98a389bef1`, identical tree
  `e5735996ce6bef73af2841767673917750e841ae`, empty diff SHA-256
  `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`).
- **Session span:** `2026-12-06T16:35:47Z` to `2026-12-06T16:48:09Z` (`final_exit_code=0`,
  zero VMs left running, `crosvm == 0` after stop).
- **Simulator host:** Live CARLA `1.0-14ac3b1a5` on `Carla/Maps/Town06_Opt`
  with fixed delta `0.05 s` and `100 ms` Current Operational Domain (COD)
  cadence.
- **Eclipse S-CORE host:** Native `x86_64` C++20 `-c opt` binaries over
  Eclipse S-CORE `score_communication` `0.6.0` (`mw::com` LoLa SHM, services
  `7420` to `7425`), `gatewayd`, and `someipd` (`0x4df4`, TCP `30514`).
- **AAOS SDV guest host:** Booted `sdv_core_cf` and `sdv_ivi_cf` (`CP2A.260605.016`,
  both `Enforcing`), bridged over `vx98` VXLAN (`192.168.98.1` to
  `192.168.98.3`). Sibling services `0x4dee` to `0x4df3` stayed byte-unchanged
  (`f1ba071d8a83e5e42dac642b830c5600b53eb9b3c97633d8ebb25c8e5acfab86`), and
  `sdv_ivi_cf` images stayed unchanged.
- **ADR 0011 projection:** `scripts/export_odd_openodd_json.py` projected
  `highway_corridor.openodd.json` (`acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f`)
  and eleven ephemeral runtime configs on demand from serialized SysML export
  `93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7` with zero
  committed YAML or JSON files outside `evidence/`.
- **Complete 21-run judged set:** Two `SC-ODD-001` nominal runs, seven
  `SC-ODD-002` single-attribute pre-activation inhibition runs, three
  `SC-ODD-003` weather or illumination exit runs, two `SC-ODD-004` speed or
  zone exit runs, five `SC-ODD-005` pre-activation and active observation-loss
  runs, and two `SC-ODD-006` recovery hysteresis and manual re-engagement runs.

## Condition of record

Every executed runtime, exporter, and evaluator file remains byte-identical to
merged commit `7ecb7ac87ea42de84780268bd1ffff71c26f5338`. Verify on `main`:

```bash
git diff --stat 7ecb7ac87ea42de84780268bd1ffff71c26f5338 HEAD -- \
  implementation/odd-monitoring-bench/contracts \
  implementation/odd-monitoring-bench/monitor \
  implementation/odd-monitoring-bench/candidate-gate \
  implementation/odd-monitoring-bench/ivi-status \
  implementation/odd-monitoring-bench/ivi-status-app \
  implementation/odd-monitoring-bench/score-build \
  implementation/odd-monitoring-bench/world-side \
  implementation/odd-monitoring-bench/evaluators \
  scripts/export_odd_openodd_json.py
```

That diff must remain empty.

## Key measured results (`13/13 passBoundedVerification`)

| Metric | Bound | Measured (`odd-live-20261206`) |
|---|---|---|
| Judged runs / raw archive | `21/21` judged | `21/21` judged, `568` raw files (`10,245` JSONL lines), archive SHA-256 `db6d0b2f...` |
| `VC-ODD-001` ruleset & overrides | Zero overrides, zero copies | `10` C++20 files scanned, `0` override hits, `0` parallel copies, `21/21` exact SHA-256 |
| `VC-ODD-002` COD evaluation | `<= 100 ms`, 1:1 oracle match | `1,372/1,372` samples matched oracle 1:1; worst latency `10.179 ms` |
| `VC-ODD-003`..`005` gating & exit | `<= 200 ms` gate, `<= 300 ms` exit | `2/2` nominal permits, `7/7` attribute inhibits, `5/5` departures disengaged, `0` spurious |
| `VC-ODD-006`..`007` fail-closed loss | `<= 200 ms` invalid, `(200, 400] ms` silence | `3/3` pre-act inhibits; active invalid `<= 200 ms`; active silence `+300 ms` (`5.3 s`) |
| `VC-ODD-008`..`009` S-CORE & `0x4df4` | `<= 200 ms`, separate `0x4df4` | `60/60` status frames on `7424`/`0x4df4`; `21/21` accepted `sdv_core_cf` TCP subscriptions |
| `VC-ODD-010`..`011` recovery & latch | `[3.0, 3.5] s`, zero auto-permit | `12/12` warmups + `2/2` `SC-ODD-006` recoveries in `[3.0, 3.5] s`; `1` premature inhibit |
| `VC-ODD-012`..`013` AEBS & identity | Zero AEBS writes, pre-COD identity | `0` static or runtime AEBS writes; `21/21` `odd_run_identity.json` written pre-COD |
| CARLA `Town06_Opt` fidelity | `0` collisions, `<= 1.2 m` offset | `0` collisions, `0.0` weather error, `<= 0.0005 m` straight / `<= 0.1766 m` exit ramp |

## Retained files in this folder

- [`verdicts.json`](verdicts.json): deterministic `VC-ODD-001` to `VC-ODD-013`
  verdicts (`13 pass`, `0 fail`, `0 inconclusive`, `0 error`) plus adversarial
  missing-run fail-closed check confirmation.
- [`session_summary.json`](session_summary.json): per-run metrics for all
  twenty-one runs, AAOS guest staging and live `0x4df4` receipts, eleven
  `REQ-ODD-013` configuration-role digests, and eleven projected runtime
  artifact digests.
- [`inspection_and_reproduction.json`](inspection_and_reproduction.json):
  static realization inspection (`EVID-ODD-022`), clean-checkout `7ecb7ac8`
  OpenODD reproduction proof, live `0x4df4` summary, and explicit caveats.
- [`SHA256SUMS`](SHA256SUMS): `570` SHA-256 digests covering the raw campaign
  archive (`odd_campaign_out.tar.gz`), raw guest receipts, and all `568`
  extracted per-run traces and daemon logs.

## Explicit claim boundaries and non-claims

- Every verdict holds for `ODD-CONFIG-001` in simulated CARLA `Town06_Opt`
  only.
- External weather, visibility, illumination, roadway, and zone telemetry enter
  via `mw::com 7422`, not onboard camera sensing
  (`gapODDObservabilityOracleVsOnboard`).
- `odd_candidate_gate_consumer` exercised `mw::com 7423` live (`0/21`
  mismatches); VisionPilot internal `score_interface` wiring remains deferred
  (`GAP-ODD-001`).
- `sdv_core_cf` (`Enforcing`) accepted live `0x4df4` TCP subscriptions on all
  twenty-one runs, and `ODDStatusPresentationApplication` APK compiled cleanly
  (`e6dbfa53...`), but the APK was not installed or launched on `sdv_ivi_cf`
  (`GAP-ODD-002`).
- `sdv_someip_broker_agent` emits no per-frame INFO logs on reflection
  forwarding, so live wire proof stops at accepted reliable `0x4df4`
  subscription and `LocalNetworkService` forwarding into `sdv_core_cf`.
- These records grant no operational validation, hardware sensor, on-road,
  safety, SOTIF, compliance, certification, or product-line admission claim.
