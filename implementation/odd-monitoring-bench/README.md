# Operational Design Domain monitoring bench (`INC-ODD-001`)

This folder holds the `INC-ODD-001` (`ODD-CONFIG-001`) software implementation,
Eclipse S-CORE `mw::com` live harness, CARLA `Town06_Opt` driver and offline
verification bench.

**Status: Phase 11 baselined (`BL-ODD-001-P11`, 2026-12-06).** Judged live
campaign `odd-live-20261206` executed on `Town06_Opt` at merged commit
`7ecb7ac8` (tested feature commit `595eb71e`, identical tree `e5735996`).
Machine-readable evidence sits in
[`evidence/odd-live-20261206/`](evidence/odd-live-20261206/README.md)
(`21/21` runs judged, `13/13` `VC-ODD-001`..`VC-ODD-013` `Pass (bounded)`),
and all thirteen requirements carry `VVStatus::Completed`. The baseline
establishes this pattern as a candidate and does not admit `ODD-CONFIG-001` or
runtime ODD monitoring to governed product-line scope under ADR 0014. Explicit
residual bounds stay deferred in `GAP-ODD-001` to `GAP-ODD-003`. No operational
validation, hardware sensor, on-road, safety, SOTIF, compliance or product-line
admission claim follows.

## Single SysML source and on-demand ADR 0011 projection

SysML v2 (`oddMonitoringBenchRuntimeTopology`) is the sole authority for all
highway ODD bounds and bench parameters. Zero static YAML or JSON copies exist
under this folder outside `evidence/`.

Run the ADR 0011 exporter against an official serialized SysML v2 export bundle
or live SysML v2 API:

```bash
python scripts/export_odd_openodd_json.py \
  --export-bundle <path/to/model-export.json> \
  --out-dir /tmp/odd-projected \
  --emit-runtime-configs
```

The exporter writes one canonical ASAM OpenODD 1.0.0 JSON file
(`highway_corridor.openodd.json`) plus ephemeral Eclipse S-CORE, SOME/IP and
Launch Manager configs into `--out-dir`. Run
`python scripts/export_odd_openodd_json.py --verify-no-committed-artifacts` to
confirm zero stray YAML or JSON files exist in git.

## Contents

- `contracts/include/de4sdv/odd_bench/`: C++20 wire payloads for `mw::com`
  `7420` to `7425`, Eclipse S-CORE 0.6.0 `mw::com` LoLa traits, 16-byte
  big-endian SOME/IP `0x4df4` codec, SHA-256 helper and OpenODD loader. Zero
  hard-coded highway threshold overrides and zero AEBS interfaces exist.
- `monitor/` and `score-build/`: C++20 cores and Eclipse S-CORE 0.6.0 `mw::com`
  executables for `ODDRulesetAndIdentityService` and
  `ODDComplianceMonitorSCOREApplication`, plus Bazel overlays and
  `build_odd_score_bench.sh` (`--dry-run` verified).
- `candidate-gate/` (`GAP-ODD-001`): bounded `mw::com 7423` engagement-gate
  consumer executable and library seam wrapping candidate command publication
  without altering `implementation/driver-assistance-bench/` or AEBS.
- `ivi-status/` and `ivi-status-app/` (`GAP-ODD-002`): AAOS SDV Core `0x4df4`
  (TCP `30514`) protobuf (`de4sdv.odd.v1.MonitorStatusNotification`), SOME/IP
  type definition and on-demand VSIDL generator. Includes one-way ACLs,
  sibling-preserving staging (`0x4dee` to `0x4df3`) and
  `ODDStatusPresentationApplication`.
- `world-side/`: 21-run `SC-ODD-001` to `SC-ODD-006` scenario catalog, live
  CARLA 1.0 `Town06_Opt` closed-loop driver (`carla_town06_driver.py`) and
  System 2 Eclipse S-CORE bridge executables (`odd_world_publisher` and
  `odd_bus_observer`).
- `runner/`: placeholder `hosts.env`, offline C++20 rehearsal runner, fail-closed
  live session orchestrator (`odd_live_session.sh`), cumulative-cost watchdog
  (`odd_watchdog.sh`) and remote host safety, staging and campaign scripts.
- `evaluators/`: fail-closed deterministic evaluators for `VC-ODD-001` to
  `VC-ODD-013` mapping outcomes through `MapODDMonitoringEvidenceOutcomeToVerdict`.
- [`evidence/odd-live-20261206/`](evidence/odd-live-20261206/README.md):
  retained Phase 10b live campaign evidence (`verdicts.json`,
  `session_summary.json`, `inspection_and_reproduction.json` and `570`
  `SHA256SUMS` digests at commit `7ecb7ac8`).
- `tests/`: ADR 0011 exporter, C++20 monitor, mock Eclipse S-CORE builds,
  candidate gate, `0x4df4` interop, fake-CARLA `Town06_Opt` 21-run campaign,
  fake-cloud session lifecycle, safety-net and mutation tests.

## Live session pre-flight gates

`runner/odd_live_session.sh` supports `build-score`, `stage-guests` and
`live-campaign`. Before starting any cloud VM, it enforces five fail-closed
checks:

1. Verify `--go-decision-id` is marked `APPROVED` without `HELD`, `NO-GO`,
   `REJECTED` or `BLOCKED` in `--decisions-file`.
2. Verify every entry in `--freeze-manifest` matches `--freeze-root` by SHA-256.
3. Require `--owner-ok-guest-host` whenever the protected AAOS guest host is in
   scope.
4. Refuse placeholder `bench-*` hosts or projects outside `--dry-run`.
5. Confirm every target VM is `TERMINATED` before start and refresh expired Spot
   `terminationTime` while keeping `instanceTerminationAction=STOP`.

## Running unit tests

```bash
python tools/run_bench_unit_tests.py --suite "odd-monitoring-bench (INC-ODD-001)"
```
