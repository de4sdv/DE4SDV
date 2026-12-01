# E/E Architecture Bench (`INC-EE-001`)

**Status: Phase 11 baselined (`BL-EE-001-P11`, 2026-11-30).** Bounded
virtual-vehicle verification evidence is retained for `EE-CONFIG-001` at commit
`95d63671` (`ee-s2-20261129`, 10/10 `pass`). This baseline retains the zonal
topology as a candidate and does not admit it as the product-line reference
vehicle network. It makes no operational validation, hardware timing, safety,
compliance, or product-line member admission claim.

This directory holds the Phase 10b bench implementation, wire contracts,
17-run campaign orchestrator, `VC-EE-001`..`VC-EE-010` evaluators, and
retained machine-readable evidence
([evidence/ee-s2-20261129](evidence/ee-s2-20261129/README.md)) for
`INC-EE-001` (`EE-CONFIG-001`). Offline C++20 and pytest suites verify the
node logic cores, HAL interfaces, payload parity with `INC-DRIVING-002`,
pure-SysML projection contracts, and evaluator failure modes. Live 4-container
campaign `ee-s2-20261129` executed all 17 Phase 5 runs against merged commit
`95d63671` and passed independent V&V audit.

## Model Authority (Zero Committed YAML/JSON)

The SysML v2 model is the sole committed source of truth — **no generated
YAML or JSON manifests are committed under this directory**:

- Framing, scope, and gaps:
  [ee_architecture_framing.sysml](../../textual-notation-of-model/packages/features/ee/ee_architecture_framing.sysml)
- Requirements (`REQ-EE-001`..`REQ-EE-010`):
  [ee_architecture_needs_requirements.sysml](../../textual-notation-of-model/packages/features/ee/ee_architecture_needs_requirements.sysml)
- Physical E/E and software realizations (Phase 8):
  [ee_architecture_physical_ee_realization.sysml](../../textual-notation-of-model/packages/features/ee/ee_architecture_physical_ee_realization.sysml),
  [ee_architecture_physical_software_realization.sysml](../../textual-notation-of-model/packages/features/ee/ee_architecture_physical_software_realization.sysml)
- Verification cases (`VC-EE-001`..`VC-EE-010`) and System 2 bench deployment
  (`eeBenchRuntimeTopology`):
  [ee_architecture_verification_evidence.sysml](../../textual-notation-of-model/packages/features/ee/ee_architecture_verification_evidence.sysml)

Offline evaluators, planners, and tests project topology and case-catalogue
structures directly in memory from SysML via
`scripts/generate_ee_bench_artifacts.py`. Live build and container runs
materialize ephemeral `vxedge` YAML (`vehicle.yaml`, `parts.yaml`), S-CORE
`mw::com` JSON (`mw_com_config_*.json`), `topology.json`, and
`ee_case_catalogue.json` on demand into `<session_dir>/generated/` using
`--out-dir`. Any stray YAML or JSON placed under
`implementation/ee-architecture-bench/` fails `--verify`.

## Layout

| Path | Role |
|---|---|
| `contracts/include/de4sdv/ee_bench/` | 24-byte `DrivingCommandEventPayload` with IEEE 802.3 CRC32 (byte-exact parity with `INC-DRIVING-002`), plus 44-byte IEEE 1722 NTSCF/ACF_CAN framing. Also defines startup node-identity readback protocol (`REQ-EE-010`). Defines Phase 8 local node-level HAL abstract interfaces (`EECentralNetworkHAL`, `EEZoneNetworkHAL`, `EEActuationNetworkHAL`, `EEActuationOutputHAL`). |
| `nodes/` | Portable C++20 logic cores (`EENetworkIdentityRecorderService`, `EENetworkGatewayService`, `EEZoneGatewayFirmware`, `EEActuationControlFirmware`) and C++20 mock-HAL unit tests. Also holds Linux SocketCAN FD + UDP IEEE 1722 HAL adapters and Eclipse S-CORE `mw::com` (`score_communication` 0.6.0, service 7411) daemons. |
| `BUILD.bazel` | Bazel targets for the Eclipse S-CORE Communication v0.6.0 overlay workspace on an x86_64 Linux bench host. |
| `runner/` | SHA-256-verified S1 `actuationAdapter.jsonl` stream extractor (`s1_stream.py`, preserving IEEE 754 `-0.0f` sign bit). Complete 17-run `SC-EE-001`..`SC-EE-004` fault schedule covering every link of both routes (`fault_schedule.py`). Pure FIFO link-fault and Ethernet/IEEE 1722 packet helpers (`wire_faults.py`), plus Layer-2 Ethernet backbone switch helper (`backbone_switch_helper.py`). Live 4-container execution engine (`live_container_campaign.py`) and `-c opt` Linux Bazel build and `vxedge manifest validate` preflight script (`build_linux_nodes.sh`). Also includes placeholder `hosts.env` and CLI entrypoint (`run_ee_campaign.py`). |
| `evaluators/` | Fail-closed Python evaluators for `VC-EE-001`..`VC-EE-010` projecting outcome vocabulary, verdict map, topology, and case-to-requirement mapping directly from SysML in memory. |
| `tests/` | Offline unit, contract, and pure-SysML projection tests registered in `tools/run_bench_unit_tests.py`. |

## Verifying and Materializing Ephemeral Runtime Files

```bash
python3 scripts/generate_ee_bench_artifacts.py --verify
python3 scripts/generate_ee_bench_artifacts.py --out-dir /tmp/ee-session/generated
```

## Running Offline Unit & Contract Tests

```bash
python tools/run_bench_unit_tests.py --suite "ee-architecture-bench (INC-EE-001)"
```

## Non-claims

- Passing the offline C++20 and pytest suites proves contract consistency and
  logic behavior against mock HALs and synthetic fixtures only.
- Live container, `vxedge`, `vxcan` CAN FD, and Eclipse S-CORE `mw::com`
  evidence requires an authorized x86_64 Linux bench session executing a
  reviewed commit of this bench.
- No hardware timing, safety, freedom-from-interference, compliance, or
  product-line admission claim is made.
