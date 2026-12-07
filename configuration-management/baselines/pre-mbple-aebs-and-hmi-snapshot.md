# Pre-MBPLE snapshot: AEBS and HMI domains (`1ff71fdc`)

This note records the exact pre-refactor state of the AEBS and HMI domains at
commit `1ff71fdc` (anchor tag `baseline/pre-mbple-consolidation-2026-12`).
Neither domain held a formal Phase 11 or Phase 12 `BL-*` baseline decision item
in SysML at `1ff71fdc`.

## AEBS (`INC-AEBS-001` to `INC-AEBS-010`)

- **System 1 packages:** `textual-notation-of-model/packages/features/aebs/aebs_*.sysml`
  cover framing, context, needs, requirements, architecture, software
  realization, and simulation deployment. Separate slices cover `009B` to
  `009I` verification (nominal, pedestrian, bicycle, degraded input,
  non-activation, override, partial intervention, and regulatory criteria).
- **System 2 visualization test system (`INC-AEBS-010`, `AEBS-CONFIG-010-001`):**
  `aebs_visualization_*.sysml` specifies the read-only AEBS visualization bench
  and binds retained artifacts under
  `implementation/aebs-aaos-sdv-visualization-bench/evidence/010/`.
- **Evidence boundary:** System 2 evidence dispositions remain bounded
  (`observedUnidentifiedBuild` / `contradictedByRetainedData` /
  `deferred_not_proven`) with zero safety, regulatory compliance,
  homologation, or vehicle-command claim.

## HMI display (`INC-HMI-001`)

- **Configuration:** `HMI-CONFIG-001` (`HmiDisplayVisionPilotSCOREConfiguredProduct`)
- **Packages:** `textual-notation-of-model/packages/features/hmi/hmi_display_*.sysml`
  cover Phases 0 through 10a (`VC-HMI-001` to `VC-HMI-010` planned against
  `SC-HMI-001` to `SC-HMI-007`; validation `SC-HMI-008` to `SC-HMI-013`
  planned).
- **Evidence boundary:** At `1ff71fdc`, no verification case has executed, no
  runtime evidence record exists, and every requirement retains status
  `NotStarted`.
- **Open HMI gaps:** realization and verification gaps `GAP-HMI-001`,
  `GAP-HMI-002`, `GAP-HMI-003`, `GAP-HMI-005`, and `GAP-HMI-006` stay open.
  Framing gaps `gapHmiSceneOutput`, `gapHmiSceneContent`,
  `gapHmiRendererCollisionWarning`, `gapHmiRendererIntegration`,
  `gapHmiWarningPresentation`, `gapHmiWarningAvailability`,
  `gapHmiMemberGuestLayout`, `gapHmiStandaloneLinuxDisplay`,
  `gapHmiAAOSIntegratedGuestDisplay`, `gapHmiDisplayInProductLine`, and
  `gapHmiUpstreamContact` also stay open.
