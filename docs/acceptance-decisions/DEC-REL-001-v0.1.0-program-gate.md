# Program Gate Decision: DEC-REL-001 (`v0.1.0` Release Candidate)

- **Decision ID:** `DEC-REL-001`
- **Decision Type:** Release Program Gate ([GOVERNANCE §10](../../GOVERNANCE.md#10-program-and-systems-engineering-coordination))
- **Target Release:** `v0.1.0 — first reviewable engineering baseline` (GitHub Milestone `#2`)
- **Date:** `2026-12-05` (originally drafted `2026-12-01`; refreshed for `#631` and `#616`–`#638`)
- **Decider:** Orkun Yilmaz (Lead Maintainer — holding both Program Owner and Chief Systems Engineer accountabilities)
- **Disposition:** **`Conditional Go`**

> **Boundary notice:** This Markdown file is a release Program Gate record
> under `GOVERNANCE.md §10`. It is **not** a `de4sdv.acceptance-decision.v1`
> campaign-acceptance record under
> [`de4sdv.acceptance.maintainer-decision.v1`](../method-evaluation/acceptance-policy.md).
> Campaign records use `.yaml`, `.yml`, or `.json` files for `INC-AEBS-009D`.
> This record makes **no** certification, homologation, safety, or regulatory
> approval claim.

---

## 1. Program Owner Evaluation

Evaluated separately per [GOVERNANCE §10](../../GOVERNANCE.md#10-program-and-systems-engineering-coordination):

| Criterion | Assessment | Evidence / Notes |
|---|---|---|
| Milestone `#2` (`v0.1.0`) exit | **PASS** | `0` open issues, `11` closed issues (`#37` closed; no unresolved P0/P1 items). |
| Program outcome alignment | **PASS** | All four outcomes in `GOVERNANCE.md §2` and `ROADMAP.md` have maintained artifacts and working gates. Cutting `v0.1.0` now directly mitigates Risk `R5`. |
| Open pull-request triage | **PASS** | Stale PRs `#426`, `#279`, `#284`, `#517`, and `#399` are closed. Kernel slimming (`#631`) and prose clarity (`#616`–`#638`) merged. Active drafts `#625` and `#626` are tracked separately. |
| Operational register parity (`R2`) | **PASS (pre-tag)** | `configuration-management/baseline-register.md` records 5 increment baselines and 16 green production deploys through `6179b239`. `python scripts/sync_baseline_register.py --check` passes. |
| Release notes & communication | **PASS** | [`configuration-management/releases/v0.1.0.md`](../../configuration-management/releases/v0.1.0.md) separates demonstrated, experimental, incubating, dormant, and deferred assets. |
| Risk register review (`R1`–`R5`) | **PASS** | `R1` (review bottleneck) and `R4` (upstream churn) stay mitigated. This gate addresses `R2`, `R3`, and `R5`. |

**Program Owner verdict:** **Conditional Go.** Proceed to exact-SHA candidate
ingestion, production deploy, and `v0.1.0` tagging.

---

## 2. Chief Systems Engineer Evaluation

Evaluated separately per [GOVERNANCE §10](../../GOVERNANCE.md#10-program-and-systems-engineering-coordination):

| Criterion | Assessment | Evidence / Notes |
|---|---|---|
| Baselined increment integrity | **PASS** | Five baselines recorded (`BL-MW-010-P12`, `BL-MW-011-P12`, `BL-DRIVING-001-P11`, `BL-DRIVING-002-P11`, `BL-EE-001-P11`). `INC-MW-011`, `INC-DRIVING-001`, `INC-DRIVING-002`, and `INC-EE-001` pass Phase 11 checks under the slimmed kernel (`ADR 0028`). |
| Evidence honesty and open gaps | **PASS** | Bounded limits stay intact. `BL-DRIVING-001-P11` has no evidence of record; `BL-DRIVING-002-P11` keeps mixed verdicts; `BL-EE-001-P11` scopes passes to `ee-s2-20261129`. All open `IncrementGap` items stay in SysML. |
| Deferred / in-progress increments | **PASS** | `INC-AEBS-010`, `INC-HMI-001`, `INC-EE-002` (Phases 0–5 merged; `#625` draft), and `INC-ODD-001` (Phases 0–4 merged; `#626` draft) stay outside `v0.1.0` baseline claims. |
| Non-overclaim wording audit | **PASS** | Case-insensitive audit re-run `2026-12-05` across top-level docs, `configuration-management/`, `compliance/`, `continuous-homologation/`, `docs/getting-started/`, and `deployment/README.md`. Zero unsupported certification, homologation, UNECE R152, ISO 26262, or ASIL claims found. |
| Method-conformance & scanner integrity | **PASS** | Using `.md` keeps `de4sdv/semantic/method_pilot.py::scan_acceptance_registry` at `scanned-clean` with `0` campaign decisions. Release governance stays separate from `INC-AEBS-009D` campaign acceptance. |

**Chief Systems Engineer verdict:** **Conditional Go.** Technical baseline and
evidence boundaries are honest. Final release requires exact-SHA privileged
ingestion and live deploy verification on the candidate commit.

---

## 3. Composite Decision & Exit Conditions to Tag `v0.1.0`

**Composite disposition:** **`Conditional Go`**, authorized once the maintainer
merges this PR to `main` (forming candidate commit `<V010_SHA>`).

Create tag `v0.1.0` on `<V010_SHA>` and close GitHub Milestone `#2` only after
all three exit conditions pass on `<V010_SHA>`:

1. **Clean public checks:** CI (`checks`, including repo check, smoke test,
   markdown links, and full pytest suites) passes on `<V010_SHA>`.
2. **Exact-SHA privileged ingestion:** `Privileged Full-Model API Ingestion`
   passes on `<V010_SHA>`, verifying export, API import, semantic batteries,
   and release evidence.
3. **Exact-SHA production deploy:** `Deploy Public SysML API` passes on
   `<V010_SHA>` after `sysml-api-production` approval, serving `<V010_SHA>`
   live.

After tagging `v0.1.0`, run `python scripts/sync_baseline_register.py --write`
in a follow-up PR to append `<V010_SHA>` to
[`baseline-register.md`](../../configuration-management/baseline-register.md#production-releases).
