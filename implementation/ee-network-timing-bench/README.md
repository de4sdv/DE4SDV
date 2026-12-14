# Timed Virtual E/E Bench (`ee-vehicle-network` / `BL-EE-002-P11`)

**Status: Active living E/E verification bench; `BL-EE-002-P11` retained by
refactor-equivalence (ADR 0029).** Bounded software-virtual verification
evidence is retained for `EE-CONFIG-002` at commit `eb23f669`
(`ee-timed-c2-20261206`, 13/13 `pass`). No fresh live runtime campaign ran
after consolidating the E/E model under `packages/shared-assets/`. This
baseline advances the timed zonal topology as a candidate and does not admit
it as the product-line reference vehicle network. It makes no operational
validation, hardware timing, safety, compliance, or product-line member
admission claim.

This bench implements the System 2 virtual E/E timed testbed and System 1 node
software for the living `ee-vehicle-network` model (`EE-CONFIG-002`).

## Execution maturity and non-claims

Bounded software-virtual verification evidence for `EE-CONFIG-002` sits under
[`evidence/ee-timed-c2-20261206/`](evidence/ee-timed-c2-20261206/README.md).
Campaign `ee-timed-c2-20261206` ran at merged commit
`eb23f669672b1368b3714834c5b963a593ba7075` (24/24 runs judged, 13/13
`VC-EE-011`..`VC-EE-023` `pass` under independent V&V audit). All thirteen
requirements (`REQ-EE-011`..`REQ-EE-023`) carry process status
`VVStatus::Completed`.

Nothing here makes an operational validation, hardware timing, PREEMPT_RT,
safety, freedom-from-interference, compliance, certification, or member-product
admission claim.

## Architecture and SysML projection

`DE4SDV_VehicleNetworkVerification::eeBenchRuntimeTopology` is
the sole committed source of truth for runtime manifests and the case
catalogue. Zero generated YAML or JSON files sit under this directory.

The pure-SysML projector
[`scripts/generate_ee_timed_bench_artifacts.py`](../../scripts/generate_ee_timed_bench_artifacts.py)
verifies twelve `REQ-EE-023` configuration roles. The campaign now hashes
the [platform software](../../textual-notation-of-model/packages/shared-assets/platform-software/platform_physical_software_realization.sysml)
that owns the execution roles, clocks, timer and device access. The bench's
Linux HAL classes implement test interfaces. They do not require a separate
vehicle HAL. The non-actuation controller and bus keep their SysML short
names `eeOtherZoneController` and `eeOtherZoneCANFDBus` in the manifests.
The projector checks these against the owned parts before emitting either
key. The retained campaign keeps its original inputs.

The projector materializes six ephemeral
runtime files on demand outside this directory:

- `config/topology.json`
- `config/vxedge/vehicle.yaml`
- `config/vxedge/parts.yaml`
- `config/mw_com_config_replayer.json` (Eclipse S-CORE `applicationID = 3512`)
- `config/mw_com_config_central_net.json` (Eclipse S-CORE `applicationID = 3513`)
- `evaluators/ee_timed_case_catalogue.json`

Driving-command wire layout is reused directly from
[`implementation/ee-architecture-bench/contracts/include/de4sdv/ee_bench/driving_command.h`](../ee-architecture-bench/contracts/include/de4sdv/ee_bench/driving_command.h)
with zero copy.

## Directory layout

- [`contracts/include/de4sdv/ee_timed_bench/`](contracts/include/de4sdv/ee_timed_bench/clock_sync_protocol.h)
  — IEEE 802.1AS Ethernet sync, CanTSyn CAN FD sync, competing background
  header, and software clock servo. Also holds the startup identity protocol
  and Phase 8 node HALs.
- [`nodes/`](nodes/include/de4sdv/ee_timed_bench/timed_actuation_control_core.h)
  — Portable C++20 Phase 8 node cores across all four compute nodes, five
  Linux x86_64 daemons wired to Eclipse S-CORE `mw::com`, and C++20 unit tests.
- [`runner/`](runner/run_timed_campaign.py)
  — Authoritative strict-priority VLAN PCP shaping versus unshaped FIFO control
  (`shaping_control.py`) and the 24-run paired schedule
  (`campaign_schedule.py`). Also holds `competing_load.py`, `wire_faults.py`,
  `live_timed_campaign.py`, `run_timed_campaign.py`, `build_linux_nodes.sh`,
  and placeholder `hosts.env`.
- [`evaluators/`](evaluators/evaluate_ee_timed_cases.py)
  — SysML-bound verdict schema (`verdict_schema.py`) and thirteen fail-closed
  evaluators (`VC-EE-011`..`VC-EE-023`) separating `pass`, `fail`,
  `inconclusive`, and `error`.
- [`tests/`](tests/test_vc_ee_timed_evaluators.py)
  — Offline contract, C++20 compilation, byte-parity, runner, and
  hostile-mutation pytest suites.

## Local offline verification

Run the projector check, dry-run planner, and full offline bench suite:

```bash
python3 scripts/generate_ee_timed_bench_artifacts.py --verify
PYTHONPATH=implementation/ee-network-timing-bench \
  python3 implementation/ee-network-timing-bench/runner/run_timed_campaign.py --dry-run
python3 tools/run_bench_unit_tests.py --suite "ee-network-timing-bench (ee-vehicle-network)"
```

## Key engineering contracts

- **Clock source:** the four daemons implement a central gPTP master.
  The Linux runner explicitly requests `--replay-clock` on the actuation ECU.
  Without that option the daemon refuses to start. The first active-route
  command with a valid CRC and finite issue time can set the replay epoch.
  It does not count as a CanTSyn update. The ready event marks replay mode.
  This clock cannot prove vehicle startup or independent time quality.
- **Vehicle time contract:** the C++ supervisor defaults to qualified time.
  It rejects replay samples, missing synchronization, wrong domains, failed
  integrity checks and error bounds outside 0 to 5 ms. The sample must
  match the monotonic receive timestamp and precede its finite expiry.
  The target must supply both timestamps together and arm the watchdog
  independently of command reception. Unit tests exercise that interface,
  not a target clock driver or the zonal time source.
- **Command age window (`REQ-EE-019`, `REQ-EE-021`):** the actuation ECU checks
  command issue time across `[-5.0 ms, +100.0 ms]` of simulation time against
  its local synchronized clock.
- **Stop response (`REQ-EE-022`):** continuous monotonic elapsed absence above
  `200.0 ms` stays separate from synchronized clock steps. It latches
  `-4.0 m/s^2` within `(200.0, 300.0] ms`, holds to run end, and drops later
  commands.
- **Detection-part integrity (`REQ-EE-020`):** no transit element recomputes
  issue time, sequence count, or check value.
- **Paired control (`SC-EE-008` / `SC-EE-010`):** both runs share the `10 Mbps`
  backbone ceiling, commit, build, and competing load. They differ solely in
  Ethernet traffic shaping.
