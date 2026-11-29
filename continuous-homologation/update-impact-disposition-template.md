# Update Impact and Disposition Record Template

Status: **draft/example**. Copy this template for each assessed software or
configuration-parameter update candidate. Retain completed records permanently
under version control, including updates disposed as requiring no approval
authority notification.

Completing this template prepares engineering assurance evidence only; it does
**not** constitute legal compliance, approval extension, or certification.

---

## 1. Change and baseline identity

| Field | Value |
|---|---|
| Disposition identifier | `<disposition-id>` |
| Change reference (PR / issue / tag) | `<pr-or-issue-ref>` |
| Member-product configuration (PLEML) | `<member-config>` |
| Before baseline (Git commit + semantic binding) | `<before-commit-sha>` / `<before-sai-binding>` |
| After baseline (Git commit + semantic binding) | `<after-commit-sha>` / `<after-sai-binding>` |
| Update purpose | `<concise engineering purpose>` |
| Update criticality | `maintenance` / `functional` / `security` / `safety` / `recall` |
| Change kind(s) | `executable_software` / `model_checkpoint` / `configuration_parameter` / `dependency` |

## 2. Model-derived impact snapshot

Derive structural links from the revision-bound SysML v2 model rather than
maintaining shadow inventories:

- **Changed model / software / parameter elements:** `<element-ids-and-versions>`
- **Directly affected systems and functions:** `<allocated-functions-and-systems>`
- **Interdependent systems (coupled interfaces or flows):** `<coupled-systems>`
- **Affected requirements:** `<requirement-ids>`
- **Affected regulatory anchors:** `<SRC-... anchors, or none>`
- **Affected verification cases:** `<verification-case-ids>`

## 3. Mandatory impact determinations (`SRC-UNECE-R156`)

Every row must be answered explicitly. When the answer is `No`, state the
engineering rationale so periodic sampling audits can review non-notified
decisions.

| Determination | Answer (`Yes` / `No` / `N/A`) | Rationale and linked evidence |
|---|---|---|
| Does the update affect any regulatory-scoped / type-approved system? | TBD | TBD |
| Does the update affect fulfillment of any requirement of an affected regulatory-scoped system? | TBD | TBD |
| Does the update alter any type-approval parameter or require editing the approval information package? | TBD | TBD |
| Do prior verification and test results still cover the modified configuration? | TBD | TBD (list invalidated verification cases if `No`) |
| Does the update add, alter, enable, or disable any function compared to the prior approved/registered baseline? | TBD | TBD |
| Does the update affect any other system required for safe and continued vehicle operation? | TBD | TBD |
| Is approval-authority notification or approval extension required? | TBD | TBD (mandatory rationale even when `No`) |
| Is an RXSWIN increment required for any affected regulatory anchor? | TBD | TBD (list per-regulation before/after RXSWIN below) |

### Per-regulation RXSWIN transitions

| Regulatory anchor | Mandated series | RXSWIN before | RXSWIN after | Increment required? | Software artifact digest manifest ref |
|---|---|---|---|---|---|
| `SRC-UNECE-...` | TBD | `<rxswin-before>` | `<rxswin-after>` | `Yes` / `No` | `<lockfile-or-manifest-ref>` |

## 4. Target compatibility and execution policy

| Field | Value |
|---|---|
| Target PLEML configuration compatibility verdict | `compatible` / `incompatible` / `blocked_unknown_baseline` |
| Compatible predecessor HW/SW baseline range | `<baseline-range>` |
| Delivery channel | `workshop_wired` / `ota` |
| Execution mode | `stationary_only` / `background_download_stationary_activate` / `in_motion_assessed` |
| In-motion safety assessment ref (if applicable) | `N/A` or `<assessment-ref>` |
| Skilled post-update action required (e.g. sensor recalibration)? | `No` / `Yes` (`<action-and-lock-description>`) |
| Safe and secure execution confirmation ref | `<evidence-ref>` |
| Structured pre- and post-update user notice ref (if OTA) | `N/A` or `<notice-ref>` |

## 5. Verification evidence and virtual-test qualification (`SRC-EU-2018-858-ANNEX8`)

| Verification case | Evidence record | Method (`inspect`/`analyze`/`demo`/`test`) | Physical-correlation status | Simulation blind spots / limits |
|---|---|---|---|---|
| TBD | TBD | TBD | `not_validated_physically` / `partially_correlated` / `validated_with_authority_report` / `invalidated_pending_revalidation` | TBD |

- **Virtual-test legal scope note:** State explicitly whether the evidence is
  engineering simulation only or falls under an authorized virtual-testing
  provision with authority agreement.
- **Reproducibility package ref:** `<bench-lockfile-and-rerun-command-ref>`

## 6. Sign-off and retention classification

| Field | Value |
|---|---|
| Decision owner | `<named-owner-and-role>` |
| Decision timestamp (UTC) | `<iso-8601-utc-timestamp>` |
| Documentation part | `formal_submission_index` / `retained_for_inspection` |
| Immutable archive / content digest ref | `<sha256-and-archive-ref>` |
| Retention expectation | `minimum_10_years_post_eop` (target homologation program policy) |
