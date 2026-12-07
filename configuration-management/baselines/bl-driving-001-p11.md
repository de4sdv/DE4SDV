# BL-DRIVING-001-P11: Closed-loop driving (AutoE2E) baseline

- **Baseline ID:** `BL-DRIVING-001-P11`
- **Increment:** `INC-DRIVING-001`
- **Configuration:** `DRIVING-CONFIG-001` (`ClosedLoopDrivingAutoE2ESCOREConfiguredProduct`)
- **Decision date:** 2026-11-13 (PR #523, commit `fe454ef5`; pre-merge runs ended 2026-11-11)
- **Disposition:** Accepted as built (no accepted evidence)
- **Pre-refactor anchor:** commit `1ff71fdc` (tag `baseline/pre-mbple-consolidation-2026-12`)
- **Original SysML record:** `textual-notation-of-model/packages/features/driving/closed_loop_driving_framing.sysml` (`closedLoopDrivingBaselineDecision`)

## Accepted scope and evidence

This baseline retains the closed-loop driving model (Phases 0 to 10) and bench
as built. The pinned AutoE2E checkpoint runs inside an Eclipse S-CORE FEO
agent. Commands reach the simulated vehicle through the actuation adapter.
Plans, vehicle state, and health reach the IVI VM observer as typed messages.

This baseline accepts no runtime evidence. Runs ended on 2026-11-11 on
pre-merge bench branches, and the merged bench did not run. Every verification
case and requirement retains status `NotStarted`. Three post-fix draft runs
judged `23` cases on pre-merge bench branches. Twelve cases passed in all three
runs, `VC-DRIVING-001` failed in two, and six stayed inconclusive
(`VC-DRIVING-002`, `-005`, `-011`, `-012`, `-016`, and `-033`). Across all draft
runs, twelve cases had neither pass nor fail. That set covers those six,
`VC-DRIVING-035`, three uninjected faults (`VC-DRIVING-014`, `-024`, `-028`),
and two unrun cases (`VC-DRIVING-018`, `-019`).

## Open limits and deferrals

- **Accepted known limits:** `GAP-DRIVING-010` (motion history deviation),
  `GAP-DRIVING-011` (checkpoint route turns), `GAP-DRIVING-012` (lane keeping),
  `GAP-DRIVING-013` (planning period margin), `gapClosedLoopPerformance`, and
  `gapModelInputAndFeedback`.
- **Deferred:** `GAP-DRIVING-001`, `GAP-DRIVING-003`, `GAP-DRIVING-006`,
  `GAP-DRIVING-007`, and `GAP-DRIVING-009` stay deferred.
  `gapTransportAndControl`, `gapProductLineAdmission`, `gapAdoptionAndRights`,
  and `gapBoundedCloudCampaign` stay deferred as well.

## Claim boundary

This baseline makes no driving-quality, real-time, safety, certification,
compliance, homologation, product-line membership, or evidence acceptance claim.
