# Operational Design Domain monitoring bench (`INC-ODD-001`)

This folder holds the Phase 10b-2 software implementation and offline
verification bench for `INC-ODD-001` (`ODD-CONFIG-001`).

**Status: offline implementation, C++20 unit tests and rehearsal only.** No live
`Town06_Opt` CARLA campaign has run and no Phase 10 verification evidence is
retained. `GAP-ODD-003` stays open and all thirteen requirements keep
`VVStatus::NotStarted`. No hardware sensor, on-road, safety, SOTIF, compliance
or product-line admission claim follows.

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
  `7420` to `7425`, 16-byte big-endian SOME/IP `0x4df4` codec, SHA-256 helper
  and offline `highway_corridor.openodd.json` loader. Zero hard-coded highway
  threshold overrides and zero AEBS interfaces exist.
- `monitor/`: C++20 cores for `ODDRulesetAndIdentityService` (writes
  `odd_run_identity.json` before the first COD sample) and
  `ODDComplianceMonitorSCOREApplication`. Includes all four monitor modules,
  Eclipse S-CORE mains, `BUILD.bazel`, and native C++20 unit tests.
- `candidate-gate/` (`GAP-ODD-001`): bounded `mw::com 7423` engagement-gate
  consumer seam wrapping candidate command publication without altering
  `implementation/driver-assistance-bench/` or protected AEBS.
- `ivi-status/` and `ivi-status-app/` (`GAP-ODD-002`): AAOS SDV Core `0x4df4`
  (TCP `30514`) protobuf (`de4sdv.odd.v1.MonitorStatusNotification`), SOME/IP
  type definition, and on-demand VSIDL generator. Includes one-way ACLs,
  idempotent staging preserving `0x4dee` to `0x4df3`, and
  `ODDStatusPresentationApplication`.
- `world-side/` and `runner/`: 21-run `SC-ODD-001` to `SC-ODD-006` scenario
  catalog, placeholder `hosts.env`, dry-run campaign planner and offline C++20
  closed-loop rehearsal runner (`offline_rehearsal_not_phase10_evidence`).
- `evaluators/`: fail-closed deterministic evaluators for `VC-ODD-001` to
  `VC-ODD-013` mapping outcomes through `MapODDMonitoringEvidenceOutcomeToVerdict`.
- `tests/`: ADR 0011 exporter, C++20 monitor, candidate gate, `0x4df4` interop,
  21-run offline rehearsal and 20 hostile evaluator mutation tests.

## Running unit tests

```bash
python tools/run_bench_unit_tests.py --suite "odd-monitoring-bench (INC-ODD-001)"
```
