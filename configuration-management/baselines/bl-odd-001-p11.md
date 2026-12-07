# BL-ODD-001-P11: Highway ODD monitoring baseline

- **Baseline ID:** `BL-ODD-001-P11`
- **Increment:** `INC-ODD-001`
- **Configuration:** `ODD-CONFIG-001` (`ODDMonitoringVisionPilotSCOREConfiguredProduct`)
- **Decision date:** 2026-12-06
- **Disposition:** Accepted as built (bounded Town06_Opt simulated candidate)
- **Executed bench:** merged commit `7ecb7ac8` (pre-squash tested `595eb71e`, tree `e5735996`), campaign `odd-live-20261206` (`EVID-ODD-001` to `EVID-ODD-022`)
- **Retained evidence manifest:** `implementation/odd-monitoring-bench/evidence/odd-live-20261206/SHA256SUMS` (`implementation/odd-monitoring-bench/evidence/odd-live-20261206/verdicts.json`, `implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json`)
- **Pre-refactor anchor:** commit `1ff71fdc` (tag `baseline/pre-mbple-consolidation-2026-12`)
- **Original SysML record:** `textual-notation-of-model/packages/features/odd/odd_monitoring_framing.sysml` (`oddMonitoringBaselineDecision`)

## Accepted scope and evidence

This baseline accepts the highway ODD model (Phases 0 to 10), ASAM OpenODD
`1.0.0` JSON exporter, and Eclipse S-CORE runtime ODD monitor at commit
`7ecb7ac8`. The bench runs CARLA `1.0-14ac3b1a5` on `Town06_Opt`, C++20 Eclipse
S-CORE `0.6.0` `mw::com` services (`7420` to `7425`), and enforcing AAOS SDV
guests over SOME/IP `0x4df4`.

Campaign `odd-live-20261206` covers all `21` judged runs across `SC-ODD-001` to
`SC-ODD-006` under unmodified `7ecb7ac8` evaluators and independent audit. All
thirteen verification cases (`VC-ODD-001` to `VC-ODD-013`) pass within the
simulated `Town06_Opt` boundary:

- all `1,372` COD samples match the reference oracle with `10.179 ms` worst
  latency (limit `<= 100 ms`), zero collisions, and `0.0` weather readback
  error;
- all `33` engagement gates match `odd_candidate_gate_consumer` (`0/21`
  mismatches);
- all `60` status frames traverse `mw::com` `7424` and SOME/IP `0x4df4` with
  `21/21` accepted subscriptions and zero AEBS writes;
- clean-checkout projection reproduces `highway_corridor.openodd.json` and
  `11/11` runtime configs with zero mismatches.

## Open limits and deferrals

- **Accepted known limit:** `gapODDObservabilityOracleVsOnboard` (CARLA
  telemetry stands in for onboard weather perception).
- **Deferred:** `gapODDProductLineAdmissionOpen` defers multi-member ODD
  variability, ML OOD/OMS, lateral MRM, sensor calibration, and ADR 0014
  admission. `GAP-ODD-001` (VisionPilot gate wiring), `GAP-ODD-002` (IVI APK
  install), and `GAP-ODD-003` (residual bench limits and `SC-ODD-007` to
  `SC-ODD-016`) stay deferred.
- **Withdrawn at baseline:** `gapODDNumericBoundsAndDeadlinesOpen`,
  `gapODDFallbackMechanismOpen`, `gapODDOpenODDProjectionContractOpen`,
  `gapODDCameraPathLossCarryover`, and `gapODDHmiPresentationBoundaryOpen`.

## Claim boundary

This baseline makes no onboard meteorological perception, hardware sensor,
on-road, operational validation, safety, SOTIF, freedom-from-interference,
compliance, type-approval, certification, homologation, or product-line
admission claim. Verdicts hold for the executed `Town06_Opt` configuration only.
