# Acceptance decision registry

The maintainer activated
[`de4sdv.acceptance.maintainer-decision.v1`](../method-evaluation/acceptance-policy.md)
as written on 2026-10-05. This registry currently contains **zero acceptance
decisions**; activation is not acceptance of the INC-AEBS-009D campaign.

The scanner reads only `.yaml`, `.yml`, and `.json` decision records. This
README and Markdown release Program Gate records (such as
[`DEC-REL-001-v0.1.0-program-gate.md`](DEC-REL-001-v0.1.0-program-gate.md),
governed by [`GOVERNANCE.md §10`](../../GOVERNANCE.md#10-program-and-systems-engineering-coordination))
are ignored by the campaign scanner. A complete scan of this registry with no
`.yaml`/`.yml`/`.json` campaign records is `scanned-clean` with zero campaign
decisions: uncovered profiles are `ASSESSED`/`COMPLETE`/`FAIL`
(`ACCEPTANCE_AUTHORITY_MISSING`), not PASS and not missing-input INDETERMINATE.

Only Orkun Yilmaz acting as DE4SDV maintainer may authorize and commit a
decision under the active policy. Synthetic test records belong in temporary
fixtures, never in this registry.
