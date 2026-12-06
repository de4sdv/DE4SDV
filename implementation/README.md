# Implementation

Reference implementation code lives here. Each implementation must state its
execution maturity and retain reproducible evidence rather than treating static
configuration or model validation as runtime proof.

## Active implementations

- [`aebs-autoware-executable-bench`](aebs-autoware-executable-bench/README.md)
  — INC-AEBS-009A reproducible Autoware build, launch, and readiness bench.
- [`aebs-autoware-nominal-vehicle-target-bench`](aebs-autoware-nominal-vehicle-target-bench/README.md)
  — INC-AEBS-009B replay-validated nominal moving-vehicle-target chain.
- [`aebs-autoware-stationary-target-bench`](aebs-autoware-stationary-target-bench/README.md)
  — INC-AEBS-009C replay-validated, explicitly partial stationary-target
  native-intervention-to-MRM/gate chain. Negative, override, degraded, and
  pedestrian/bicycle matrices remain later increments.
- [`aebs-aaos-sdv-visualization-bench`](aebs-aaos-sdv-visualization-bench/README.md)
  — INC-AEBS-010 read-only AEBS visualization bridge, AAOS SDV ingress, and
  center-display app. Implemented and locally tested; runtime evidence
  pending the Phase 10 campaign.
- [`score-reference-interop-bench`](score-reference-interop-bench/README.md)
  — INC-MW-011 Eclipse S-CORE member. Includes the one-process AutowareToSCORE
  adapter (S-CORE communication and ROS 2), its CI build, the REQ-MW-018
  abort matrix, and a soak on GitHub-hosted runners. CI regression and design
  data, not evidence of record.
- [`score-broker-path-bench`](score-broker-path-bench/README.md)
  — INC-MW-011 phase 10 AAOS SDV broker path. Includes two-VM bench scripts
  (SDV Core image build, two-VM launch, host SD route and isolation firewall,
  IVI relay provisioning, clock, recovery). Also includes the recording harness
  and pure evaluators that verdict the HMI-path cases (VC-MW-015/016/017/020)
  from raw run artifacts. Bench tooling and evaluators, not evidence of record.
- [`closed-loop-driving-bench`](closed-loop-driving-bench/README.md)
  — INC-DRIVING-001 slice 10b closed-loop driving bench. Includes drivingAgent
  (S-CORE FEO with the pinned AutoE2E checkpoint in process) and the CARLA
  world side. Also includes the actuation adapter, state publisher, navigation,
  typed IVI observer, and verification-case evaluators. Bench tooling, stand-ins
  and evaluators, not evidence of record.
- [`hmi-display-bench`](hmi-display-bench/README.md)
  — INC-HMI-001 slice 10b, the HMI display (draft, not yet validated). Includes
  the first look's scene form, scene app, host render harness, stand-in scenes,
  and replay translator. Not evidence of record.
- [`ee-architecture-bench`](ee-architecture-bench/README.md)
  — INC-EE-001 Phase 11 baselined (`BL-EE-001-P11`) virtual E/E bench. Bounded
  virtual-vehicle verification evidence is retained for `EE-CONFIG-001`
  (`ee-s2-20261129` at `95d63671`, 17/17 runs judged, 10/10
  `VC-EE-001`..`VC-EE-010` `pass` under independent V&V audit). It is retained
  as a candidate without reference vehicle-network admission. The bench
  provides C++20 Phase 8 HAL-backed node cores, Linux/S-CORE daemons, and
  on-demand SysML-projected runtime manifests (zero committed YAML/JSON). It
  also provides the 17-run `SC-EE-001`..`SC-EE-004` runner and fail-closed
  evaluators. Neither the bench nor its retained evidence is evidence of
  record for any member product.
- [`ee-network-timing-bench`](ee-network-timing-bench/README.md)
  — INC-EE-002 Phase 11 baselined (`BL-EE-002-P11`) timed virtual E/E bench
  for `EE-CONFIG-002`. Bounded software-virtual verification evidence is
  retained in
  [`evidence/ee-timed-c2-20261206/`](ee-network-timing-bench/evidence/ee-timed-c2-20261206/README.md)
  (`ee-timed-c2-20261206` at `eb23f669`, 24/24 runs judged, 13/13
  `VC-EE-011`..`VC-EE-023` `pass` under independent V&V audit). It advances as
  a candidate without reference vehicle-network admission. The bench provides
  C++20 Phase 8 HAL-backed node cores, Linux x86_64 daemons, and on-demand
  SysML-projected runtime manifests (zero committed YAML or JSON configs). It
  also provides the 24-run `SC-EE-008`..`SC-EE-012` campaign harness and
  thirteen fail-closed evaluators. Neither the bench nor its retained evidence
  is operational validation, hardware timing, safety, or member-product
  admission.
- [`odd-monitoring-bench`](odd-monitoring-bench/README.md)
  — INC-ODD-001 Phase 11 baselined (`BL-ODD-001-P11`) runtime ODD monitor and
  closed-loop verification bench for `ODD-CONFIG-001`. Bounded closed-loop
  verification evidence is retained in
  [`evidence/odd-live-20261206/`](odd-monitoring-bench/evidence/odd-live-20261206/README.md)
  (`odd-live-20261206` at `7ecb7ac8`, `21/21` runs judged, `13/13`
  `VC-ODD-001`..`VC-ODD-013` `pass`). It advances as a candidate without
  product-line scope admission. The bench provides the ADR 0011
  SysML-to-ASAM OpenODD 1.0.0 JSON exporter (zero committed YAML or JSON) and
  C++20 Eclipse S-CORE monitor. It also provides the candidate gate seam
  (`GAP-ODD-001`), AAOS SDV `0x4df4` broker and IVI app (`GAP-ODD-002`), live
  `Town06_Opt` harness and thirteen fail-closed evaluators. Neither the bench
  nor its retained evidence is operational validation, hardware sensing,
  on-road, safety, SOTIF, compliance or member-product admission.
