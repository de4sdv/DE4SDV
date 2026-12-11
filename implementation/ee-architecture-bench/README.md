# E/E Architecture Bench (`INC-EE-001` Historical Archive)

**Status: Superseded historical baseline (`BL-EE-001-P11`, 2026-11-30).** Bounded
virtual-vehicle verification evidence stays retained for `EE-CONFIG-001` at
commit `95d63671` (`ee-s2-20261129`, 10/10 `pass`). The living E/E vehicle
network model now consolidates `INC-EE-001` and `INC-EE-002` under
`textual-notation-of-model/packages/shared-assets/ee-vehicle-network/`, and
[`implementation/ee-network-timing-bench/`](../ee-network-timing-bench/README.md)
is the active living E/E verification bench.

This directory stays on disk for two reasons:

- `contracts/` (`//de4sdv_ee_bench:ee_contracts` in `BUILD.bazel`) provides the
  shared 24-byte `driving_command.h` and `ieee1722_acf_can.h` headers reused by
  `implementation/ee-network-timing-bench/`.
- [`evidence/ee-s2-20261129/`](evidence/ee-s2-20261129/README.md) retains the
  immutable `BL-EE-001-P11` campaign artifacts and `SHA256SUMS` referenced by
  [`configuration-management/baselines/bl-ee-001-p11.md`](../../configuration-management/baselines/bl-ee-001-p11.md).

To reproduce the original `INC-EE-001` SysML model and projector, check out tag
`baseline/pre-mbple-consolidation-2026-12` (commit `1ff71fdc`) or commit
`95d63671`.

## Non-claims

- Retained `BL-EE-001-P11` evidence holds for commit `95d63671` only.
- No hardware timing, safety, freedom-from-interference, compliance, or
  product-line admission claim is made.
