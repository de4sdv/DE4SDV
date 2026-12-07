# BL-DRIVING-002-P11: Driver assistance (VisionPilot) baseline

- **Baseline ID:** `BL-DRIVING-002-P11`
- **Increment:** `INC-DRIVING-002`
- **Configuration:** `DRIVING-CONFIG-002` (`DriverAssistanceVisionPilotSCOREConfiguredProduct`)
- **Decision date:** 2026-11-21
- **Disposition:** Accepted as built (bounded simulation session S1)
- **Executed bench:** merged commit `3f9f4f30` (PR #549; Phase 11 commit `0466e920`, PR #558; pre-squash commit `508649ba`), session S1 (`20261121T014447Z`), upstream VisionPilot `014e0e7a`
- **Retained evidence manifest:** `implementation/driver-assistance-bench/evidence/s1-20261121T014447Z/SHA256SUMS` (`implementation/driver-assistance-bench/evidence/s1-20261121T014447Z/verdicts.json`, `implementation/driver-assistance-bench/evidence/s1-20261121T014447Z/records.json`)
- **Pre-refactor anchor:** commit `1ff71fdc` (tag `baseline/pre-mbple-consolidation-2026-12`)
- **Original SysML record:** `textual-notation-of-model/packages/features/driving/driver_assistance_framing.sysml` (`driverAssistanceBaselineDecision`)

## Accepted scope and evidence

This baseline accepts the driver-assistance model (Phases 0 to 10), bench
implementation, and judged simulation session S1. Session S1 covers `14` runs
across `SC-DRIVING-012` to `SC-DRIVING-015`, with `6` judged runs. VisionPilot
runs under Eclipse S-CORE Launch Manager and sends driving commands to CARLA
1.0 and warning requests to AAOS SDV guests.

Recorded session S1 verdicts:

- `VC-DRIVING-036`, `VC-DRIVING-037`, and `VC-DRIVING-042` **failed** on
  stationary targets (`SC-DRIVING-012`; no warning request and deceleration
  limited to `0.46 m/s^2`).
- `VC-DRIVING-039` **passed** by independent desk analysis within its stated
  detection bounds.
- `VC-DRIVING-038`, `VC-DRIVING-040`, `VC-DRIVING-041`, `VC-DRIVING-043`, and
  `VC-DRIVING-044` stayed **inconclusive** due to startup camera frame drops
  (`23` to `24` dropped frames in the first `5 s`).
- `SC-DRIVING-014` and `SC-DRIVING-015` ran outside declared operating
  conditions and yielded no verdict.

## Open limits and deferrals

- **Accepted known limits:** `gapCandidateBehaviorUnverified` and
  `gapDeclaredOperatingConditions`.
- **Deferred:** `gapVehicleTargetCriteria`, `gapNoSeparateEmergencyFunction`,
  `gapWarningOutput`, `gapScoreIntegration`, `gapCameraImageAndGeometry`,
  `gapCandidateAdmission`, `gapUpstreamContactAndRights`,
  `gapDriverHmiInProductLine`, and `GAP-DRIVING-014` (camera drops, IVI sound
  onset, bench items B1 and B3, and upstream maintainer review).

## Claim boundary

This baseline makes no safety, on-road, compliance, UNECE R152, type-approval,
certification, homologation, or product-line membership claim. All verdicts
hold for simulated session S1 only.
