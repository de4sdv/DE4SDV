# Program Gate Decision: DEC-REL-001 (`v0.1.0` Release Candidate)

- **Decision ID:** `DEC-REL-001`
- **Decision Type:** Release Program Gate ([GOVERNANCE §10](../../GOVERNANCE.md#10-program-and-systems-engineering-coordination))
- **Target Release:** `v0.1.0 — first reviewable engineering baseline` (GitHub Milestone `#2`)
- **Date:** `2026-12-01`
- **Decider:** Orkun Yilmaz (Lead Maintainer — holding both Program Owner and Chief Systems Engineer accountabilities)
- **Disposition:** **`Conditional Go`**

> **Boundary notice:** This Markdown document is a release-level Program Gate
> record under `GOVERNANCE.md §10`. It is **not** a
> `de4sdv.acceptance-decision.v1` campaign-acceptance record under
> [`de4sdv.acceptance.maintainer-decision.v1`](../method-evaluation/acceptance-policy.md)
> (which uses `.yaml`/`.yml`/`.json` records for `INC-AEBS-009D` campaign
> profiles), and it makes **no** certification, homologation, safety, or
> regulatory approval claim.

---

## 1. Program Owner Evaluation

Evaluated separately per [GOVERNANCE §10](../../GOVERNANCE.md#10-program-and-systems-engineering-coordination):

| Criterion | Assessment | Evidence / Notes |
|---|---|---|
| Milestone `#2` (`v0.1.0`) exit | **PASS** | `0` open issues, `11` closed issues (`#37` closed; no unresolved P0/P1 items). |
| Program outcome alignment | **PASS** | All four outcomes in `GOVERNANCE.md §2` / `ROADMAP.md` have maintained artifacts and working gates; cutting `v0.1.0` now directly mitigates Risk `R5` (scope creep as `INC-EE-002` progresses). |
| Open pull-request triage | **PASS** | Stale PRs `#426`, `#279`, `#284`, and `#517` closed with explicit dispositions. PR `#399` (docs writing-style discussion, zero code/model/workflow impact) is explicitly deferred past `v0.1.0`. |
| Operational register parity (`R2`) | **PASS (pre-tag)** | `configuration-management/baseline-register.md` records all 5 increment baselines and 16 GitHub-green production deploys through `6179b239`; `python scripts/sync_baseline_register.py --check` passes. |
| Release notes & communication | **PASS** | [`configuration-management/releases/v0.1.0.md`](../../configuration-management/releases/v0.1.0.md) explicitly separates demonstrated, experimental, incubating, dormant, and deferred assets. |
| Risk register review (`R1`–`R5`) | **PASS** | `R1` (single-maintainer review bottleneck) and `R4` (upstream pin churn) remain actively mitigated; `R2`, `R3`, and `R5` addressed by this gate. |

**Program Owner verdict:** **Conditional Go** (proceed to exact-SHA candidate ingestion, production deploy, and `v0.1.0` tagging).

---

## 2. Chief Systems Engineer Evaluation

Evaluated separately per [GOVERNANCE §10](../../GOVERNANCE.md#10-program-and-systems-engineering-coordination):

| Criterion | Assessment | Evidence / Notes |
|---|---|---|
| Baselined increment integrity | **PASS** | Five increment baselines recorded (`BL-MW-010-P12`, `BL-MW-011-P12`, `BL-DRIVING-001-P11`, `BL-DRIVING-002-P11`, `BL-EE-001-P11`). `INC-MW-011`, `INC-DRIVING-001`, `INC-DRIVING-002`, and `INC-EE-001` pass Phase 11 checks with accepted dispositions. |
| Evidence honesty and open gaps | **PASS** | Bounded limits are preserved without dilution: `BL-DRIVING-001-P11` explicitly states no evidence of record (draft verdicts only); `BL-DRIVING-002-P11` preserves recorded candidate fails and inconclusive cases; `BL-EE-001-P11` scopes all 10 passes to virtual-vehicle campaign `ee-s2-20261129`; all open `IncrementGap` items remain declared in SysML. |
| Deferred / in-progress increments | **PASS** | `INC-AEBS-010` (Phase 11 pending), `INC-HMI-001` (Phase 10b target runtime & Phase 11 pending), and `INC-EE-002` (Phases 0–2 merged; Phases 3–11 active) are explicitly excluded from `v0.1.0` baseline claims and carried into `v0.2.0`. |
| Non-overclaim wording audit | **PASS** | Case-insensitive audit executed `2026-12-01` across `README.md`, `ROADMAP.md`, `GOVERNANCE.md`, `CONTRIBUTING.md`, `configuration-management/`, `compliance/`, `continuous-homologation/`, `docs/getting-started/`, and `deployment/README.md`: zero affirmative certification, homologation, UNECE R152, ISO 26262, ASIL, or regulatory-approval claims found. |
| Method-conformance & scanner integrity | **PASS** | This record uses `.md` so `de4sdv/semantic/method_pilot.py::scan_acceptance_registry` continues scanning `docs/acceptance-decisions/` cleanly (`scanned-clean`, `0` campaign decisions) without conflating release governance with `INC-AEBS-009D` campaign acceptance. |

**Chief Systems Engineer verdict:** **Conditional Go** (technical baseline and evidence boundaries are honest; final release requires exact-SHA privileged ingestion and live deploy verification on the candidate commit).

---

## 3. Composite Decision & Exit Conditions to Tag `v0.1.0`

**Composite disposition:** **`Conditional Go`** — authorized upon maintainer merge of the PR committing this record to `main` (forming candidate commit `<V010_SHA>`).

The annotated tag `v0.1.0` may be created on `<V010_SHA>` and GitHub Milestone `#2` closed **only after all three exit conditions pass on exact commit `<V010_SHA>`**:

1. **Clean public checks:** `CI` (`checks` job, including `scripts/check_repo.py`, `scripts/smoke_test.py`, `tools/check_markdown_links.py`, and full pytest suites) passes on `<V010_SHA>`.
2. **Exact-SHA privileged ingestion:** `Privileged Full-Model API Ingestion` completes `success` on `<V010_SHA>` (`ref=<V010_SHA>`), verifying licensed Syside export, baseline API import, live semantic batteries (`allocatedTo` parity, product-line scope, MCP), and `scripts/check_release_evidence.py`.
3. **Exact-SHA production deployment:** `Deploy Public SysML API` completes `success` on `<V010_SHA>` with explicit maintainer approval of `sysml-api-production`, confirming live public API and viewer services report `<V010_SHA>`.

Immediately after tagging `v0.1.0`, run `python scripts/sync_baseline_register.py --write` in a follow-up PR to append `<V010_SHA>`'s green deploy run to [`baseline-register.md`](../../configuration-management/baseline-register.md#production-releases).
