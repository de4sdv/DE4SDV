# DE4SDV Baseline Records

This directory holds immutable Markdown records for accepted engineering
baselines under
[ADR 0029](../architecture-decisions/0029-adopt-living-shared-assets-and-full-pleml-mbple.md).
Each record binds one baseline decision to its Git commit or tag, configured
product, retained evidence, open gaps, and claim boundary.

Production API and viewer deployments stay tracked in
[baseline-register.md](../../configuration-management/baseline-register.md).
Active engineering work packages live in GitHub Issues and Milestones.

## Pre-refactor anchor (`1ff71fdc`)

Before consolidating `packages/features/` into living `packages/shared-assets/`,
all seven formal baselines and two pre-refactor domain snapshots are archived
here. Their frozen SysML v2 files and retained evidence stay permanently intact
at commit `1ff71fdc` (anchor tag `baseline/pre-mbple-consolidation-2026-12`).

| Record | Increment | Configuration | Disposition | Executed bench / evidence |
|---|---|---|---|---|
| [BL-MW-010-P12](bl-mw-010-p12.md) | `INC-MW-010` | `MW-CONFIG-001` | Accepted (2026-08-27) | `E-MW-011` to `E-MW-014` |
| [BL-MW-011-P12](bl-mw-011-p12.md) | `INC-MW-011` | `MW-CONFIG-002` | Accepted | Retained S-CORE windows (`BL-MW-011-P12`) |
| [BL-DRIVING-001-P11](bl-driving-001-p11.md) | `INC-DRIVING-001` | `DRIVING-CONFIG-001` | Accepted as built (2026-11-11) | No accepted evidence; draft branch runs only |
| [BL-DRIVING-002-P11](bl-driving-002-p11.md) | `INC-DRIVING-002` | `DRIVING-CONFIG-002` | Accepted as built (2026-11-21) | Session S1 (`20261121T014447Z`, bench `508649ba`) |
| [BL-EE-001-P11](bl-ee-001-p11.md) | `INC-EE-001` | `EE-CONFIG-001` | Accepted as built (2026-11-30) | Campaign `ee-s2-20261129` (bench `95d63671`, `EVID-EE-001` to `EVID-EE-019`) |
| [BL-EE-002-P11](bl-ee-002-p11.md) | `INC-EE-002` | `EE-CONFIG-002` | Accepted as built (2026-12-06) | Campaign `ee-timed-c2-20261206` (bench `eb23f669`, `EVID-EE-020` to `EVID-EE-045`) |
| [BL-ODD-001-P11](bl-odd-001-p11.md) | `INC-ODD-001` | `ODD-CONFIG-001` | Accepted as built (2026-12-06) | Campaign `odd-live-20261206` (bench `7ecb7ac8`, `EVID-ODD-001` to `EVID-ODD-022`) |
| [AEBS & HMI snapshot](pre-mbple-aebs-and-hmi-snapshot.md) | `INC-AEBS-001` to `INC-AEBS-010`, `INC-HMI-001` | `AEBS-CONFIG-010-001`, `HMI-CONFIG-001` | No formal `BL-*` ID at `1ff71fdc` | Bounded AEBS 009B–010 artifacts; HMI `NotStarted` |

## Evidence preservation rule

Refactored shared assets never silently inherit fresh runtime verdicts from
these records. Prior verdicts remain strictly bound to the pre-refactor commit
and configuration that produced them until a new campaign runs.
