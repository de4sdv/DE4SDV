# E/E Architecture Bench (`INC-EE-001`)

**Status: draft, unit and contract tested only — not evidence of record.**
This directory holds the Phase 10b bench implementation, contracts, manifests,
campaign planner, and `VC-EE-001`..`VC-EE-010` evaluators for `INC-EE-001`
(`EE-CONFIG-001`). Offline C++20 and pytest suites verify the node logic cores,
HAL interfaces, payload parity with `INC-DRIVING-002`, topology contracts, and
evaluator failure modes. No judged campaign run has executed yet, and no
requirement of `INC-EE-001` is claimed passed or failed by this code.

## Model Authority

The SysML v2 model is the authority:

- Framing, scope, and gaps:
  [ee_architecture_framing.sysml](../../textual-notation-of-model/packages/features/ee/ee_architecture_framing.sysml)
- Requirements (`REQ-EE-001`..`REQ-EE-010`):
  [ee_architecture_needs_requirements.sysml](../../textual-notation-of-model/packages/features/ee/ee_architecture_needs_requirements.sysml)
- Physical E/E and software realizations (Phase 8):
  [ee_architecture_physical_ee_realization.sysml](../../textual-notation-of-model/packages/features/ee/ee_architecture_physical_ee_realization.sysml),
  [ee_architecture_physical_software_realization.sysml](../../textual-notation-of-model/packages/features/ee/ee_architecture_physical_software_realization.sysml)
- Verification cases (`VC-EE-001`..`VC-EE-010`):
  [ee_architecture_verification_evidence.sysml](../../textual-notation-of-model/packages/features/ee/ee_architecture_verification_evidence.sysml)

## Layout

| Path | Role |
|---|---|
| `contracts/include/de4sdv/ee_bench/` | 24-byte `DrivingCommandEventPayload` + IEEE 802.3 CRC32 (byte-exact parity with `INC-DRIVING-002`), 44-byte IEEE 1722 NTSCF/ACF_CAN framing, startup node-identity readback protocol (`REQ-EE-010`), and Phase 8 local node-level HAL abstract interfaces (`EECentralNetworkHAL`, `EEZoneNetworkHAL`, `EEActuationNetworkHAL`, `EEActuationOutputHAL`). |
| `nodes/` | Portable C++20 logic cores (`EENetworkIdentityRecorderService`, `EENetworkGatewayService`, `EEZoneGatewayFirmware`, `EEActuationControlFirmware`), Linux SocketCAN FD + UDP IEEE 1722 HAL adapters, Eclipse S-CORE `mw::com` (`score_communication` 0.6.0, service 7411) daemons, and C++20 mock-HAL unit tests. |
| `BUILD.bazel` | Bazel targets for the Eclipse S-CORE Communication v0.6.0 overlay workspace on an x86_64 Linux bench host. |
| `config/` | Generated from SysML (`eeBenchRuntimeTopology` via `scripts/generate_ee_bench_artifacts.py --write`): dual-route `topology.json` (`EE-CONFIG-001`), `mw_com_config_*.json` manifests (service 7411), and `vxedge` manifests (`vehicle.yaml`, `parts.yaml`). Do not edit by hand; drift is rejected by `--check`. |
| `runner/` | SHA-256-verified S1 `actuationAdapter.jsonl` stream extractor (`s1_stream.py`, preserving IEEE 754 `-0.0f` sign bit), complete 17-run `SC-EE-001`..`SC-EE-004` fault schedule covering every link of both routes (`fault_schedule.py`), pure FIFO link-fault and Ethernet/IEEE 1722 packet helpers (`wire_faults.py`), Layer-2 Ethernet backbone switch helper (`backbone_switch_helper.py`), live 4-container execution engine (`live_container_campaign.py`), `-c opt` Linux Bazel build script (`build_linux_nodes.sh`), placeholder `hosts.env`, and CLI entrypoint (`run_ee_campaign.py`). |
| `evaluators/` | Fail-closed Python evaluators for `VC-EE-001`..`VC-EE-010` driven by the SysML-generated `ee_case_catalogue.json` (outcome vocabulary, verdict map, and case-to-requirement mapping). |
| `tests/` | Offline unit, contract, and SysML zero-drift tests registered in `tools/run_bench_unit_tests.py`. |

## Regenerating Manifests and Catalogue from SysML

SysML v2 (`textual-notation-of-model/packages/features/ee/ee_architecture_verification_evidence.sysml`) is the single source of truth for bench deployment manifests, S-CORE `mw::com` configs, and the `VC-EE-001`..`VC-EE-010` case catalogue:

```bash
python3 scripts/generate_ee_bench_artifacts.py --write
python3 scripts/generate_ee_bench_artifacts.py --check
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
