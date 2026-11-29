# INC-EE-001 Evidence of Record: Campaign `ee-s2-20261129`

This directory holds the small machine-readable records of the judged Phase 10b
verification campaign for `INC-EE-001` (`EE-CONFIG-001`), executed against
merged commit `95d636710f674e2fee3f401469e5d07ee0bc4793` (tree
`3cac72dd7946591c93d5984c0f9e89a571af3970`). Repository presence proves only
that the records are controlled at a revision; rules are in
[Evidence Management](../../../../docs/evidence-management.md).

## What Ran

- **Bench commit:** `95d636710f674e2fee3f401469e5d07ee0bc4793` (tree
  `3cac72dd7946591c93d5984c0f9e89a571af3970`, empty working-tree diff SHA-256
  `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`).
- **Session span:** `2026-11-29T23:11:17Z` to `2026-11-29T23:17:23Z` on an
  x86_64 Linux host running 4 isolated rootless Podman containers (`NET_ADMIN`),
  Eclipse S-CORE `score_communication` 0.6.0 (`mw::com` LoLa SHM, service
  7411), Layer-2 Ethernet backbone switch (`AF_PACKET`), and Linux SocketCAN FD
  (`vxcan`/`vcan`, MTU 72).
- **Manifest validation:** `scripts/generate_ee_bench_artifacts.py --verify`
  passed (`0 committed YAML/JSON copies`), ephemeral runtime manifests were
  materialized into the session workspace, and `vxedge 0.30.0 manifest
  validate` exited 0 (`1 vehicle(s), 4 device(s), 1 slice(s)`).
- **C++20 build and unit test:** `bazel build -c opt` (4 targets) and
  `bazel test -c opt //de4sdv_ee_bench:ee_nodes_cpp_test` passed under
  identical `-c opt` mode.
- **Complete 17-run Phase 5 Run set:** 2 fault-free nominal runs (`SC-EE-001`,
  `SC-EE-002`), 12 single-command fault runs (`SC-EE-003`: loss, 300 ms FIFO
  delay, repetition, corruption on each of `eeEthernetBackbone`,
  `eeActuationZoneCANFDBus`, and `eeDirectCANFDLink`), and 3 link-down runs
  (`SC-EE-004` on each active link). Every run executed the first 50 commands
  of the SHA-256-verified `INC-DRIVING-002` `SC-DRIVING-013@30/r1` stream
  (`19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6`).
- **Independent V&V audit:** An independent verification agent session with no
  access to session notes re-verified all 243 raw archive checksums, re-checked
  every raw JSONL and wire log across all 17 runs (0 discrepancies), reproduced
  all 7 authoritative source digests and all 6 projected runtime digests from a
  clean `git archive 95d63671` checkout, audited the C++20 transit sources for
  zero detection-part recomputation, and executed the unmodified `95d63671`
  evaluators with `require_full_run_set=True`.

## Condition of Record

Every executable bench file that ran on the Linux host is byte-identical to
merged commit `95d636710f674e2fee3f401469e5d07ee0bc4793`. Verify on `main`:

```bash
git diff --stat 95d636710f674e2fee3f401469e5d07ee0bc4793 HEAD -- \
  implementation/ee-architecture-bench/contracts \
  implementation/ee-architecture-bench/nodes \
  implementation/ee-architecture-bench/runner \
  implementation/ee-architecture-bench/evaluators \
  implementation/ee-architecture-bench/BUILD.bazel
```

That diff must remain empty.

## Committed Files and External Raw Archive

| File | Role |
|---|---|
| `verdicts.json` | Unmodified `95d63671` evaluator verdicts (`VC-EE-001` to `VC-EE-010`, `require_full_run_set=True`) |
| `session_summary.json` | Complete 17-run metrics, latency/stop statistics, 7 source digests, 6 projected runtime digests, 4 binary digests, and external raw archive identity |
| `inspection_and_reproduction.json` | Independent `VC-EE-001` topology inspection, `VC-EE-007` transit code & live backbone corruption proof, `VC-EE-010` clean-checkout hash reproduction, residual caveats (`C1`, `C2`), and explicit non-claims |
| `SHA256SUMS` | SHA-256 digests of all 243 archived raw session files (`ee_s2_20261129_raw.tar.gz`, SHA-256 `63631788c897a94d2d720f3020c3763068d7970c0a83042e85314d5cd3103607`, held in `maintainer_archive` outside Git per `docs/evidence-management.md`) |

## Verdicts (`VC-EE-001` to `VC-EE-010`)

| Case | Requirement | Outcome | Verdict | Checked Runs |
|---|---|---|---:|---:|
| `VC-EE-001` | `REQ-EE-001` | `passBoundedVerification` | pass | 1 |
| `VC-EE-002` | `REQ-EE-002` | `passBoundedVerification` | pass | 17 |
| `VC-EE-003` | `REQ-EE-003` | `passBoundedVerification` | pass | 17 |
| `VC-EE-004` | `REQ-EE-004` | `passBoundedVerification` | pass | 17 |
| `VC-EE-005` | `REQ-EE-005` | `passBoundedVerification` | pass | 2 |
| `VC-EE-006` | `REQ-EE-006` | `passBoundedVerification` | pass | 17 |
| `VC-EE-007` | `REQ-EE-007` | `passBoundedVerification` | pass | 12 |
| `VC-EE-008` | `REQ-EE-008` | `passBoundedVerification` | pass | 17 |
| `VC-EE-009` | `REQ-EE-009` | `passBoundedVerification` | pass | 17 |
| `VC-EE-010` | `REQ-EE-010` | `passBoundedVerification` | pass | 17 |

## Per-Run Summary (All 17 Runs Judged)

| Evidence | Run | Route | Scenario | Fault | Acc/Rej | Max Net | Stop Response |
|---|---|---|---|---|---:|---:|---|
| `EVID-EE-001` | `zone_nominal_sc001` | `zoneControllerRoute` | `SC-EE-001` | `none` @ `none` | 50/0 | 2.431 ms | none |
| `EVID-EE-002` | `direct_nominal_sc002` | `directLinkRoute` | `SC-EE-002` | `none` @ `none` | 50/0 | 1.549 ms | none |
| `EVID-EE-003` | `zone_backbone_fault_loss_sc003` | `zoneControllerRoute` | `SC-EE-003` | `loss` @ `eeEthernetBackbone` | 10/39 | 2.794 ms | +200.974 ms (-4.0 m/s^2) |
| `EVID-EE-004` | `zone_backbone_fault_delay_300ms_sc003` | `zoneControllerRoute` | `SC-EE-003` | `delay_300ms` @ `eeEthernetBackbone` | 10/40 | 301.843 ms | +200.889 ms (-4.0 m/s^2) |
| `EVID-EE-005` | `zone_backbone_fault_repetition_sc003` | `zoneControllerRoute` | `SC-EE-003` | `repetition` @ `eeEthernetBackbone` | 50/1 | 7.430 ms | none |
| `EVID-EE-006` | `zone_backbone_fault_corruption_sc003` | `zoneControllerRoute` | `SC-EE-003` | `corruption` @ `eeEthernetBackbone` | 10/40 | 2.825 ms | +200.108 ms (-4.0 m/s^2) |
| `EVID-EE-007` | `zone_backbone_link_down_sc004` | `zoneControllerRoute` | `SC-EE-004` | `link_down` @ `eeEthernetBackbone` | 10/0 | 2.785 ms | +200.134 ms (-4.0 m/s^2) |
| `EVID-EE-008` | `zone_can_fault_loss_sc003` | `zoneControllerRoute` | `SC-EE-003` | `loss` @ `eeActuationZoneCANFDBus` | 10/39 | 2.729 ms | +201.007 ms (-4.0 m/s^2) |
| `EVID-EE-009` | `zone_can_fault_delay_300ms_sc003` | `zoneControllerRoute` | `SC-EE-003` | `delay_300ms` @ `eeActuationZoneCANFDBus` | 10/40 | 302.118 ms | +201.012 ms (-4.0 m/s^2) |
| `EVID-EE-010` | `zone_can_fault_repetition_sc003` | `zoneControllerRoute` | `SC-EE-003` | `repetition` @ `eeActuationZoneCANFDBus` | 50/1 | 6.975 ms | none |
| `EVID-EE-011` | `zone_can_fault_corruption_sc003` | `zoneControllerRoute` | `SC-EE-003` | `corruption` @ `eeActuationZoneCANFDBus` | 10/40 | 2.838 ms | +200.360 ms (-4.0 m/s^2) |
| `EVID-EE-012` | `zone_can_link_down_sc004` | `zoneControllerRoute` | `SC-EE-004` | `link_down` @ `eeActuationZoneCANFDBus` | 10/0 | 2.508 ms | +200.744 ms (-4.0 m/s^2) |
| `EVID-EE-013` | `direct_fault_loss_sc003` | `directLinkRoute` | `SC-EE-003` | `loss` @ `eeDirectCANFDLink` | 10/39 | 1.201 ms | +200.483 ms (-4.0 m/s^2) |
| `EVID-EE-014` | `direct_fault_delay_300ms_sc003` | `directLinkRoute` | `SC-EE-003` | `delay_300ms` @ `eeDirectCANFDLink` | 10/40 | 300.804 ms | +200.810 ms (-4.0 m/s^2) |
| `EVID-EE-015` | `direct_fault_repetition_sc003` | `directLinkRoute` | `SC-EE-003` | `repetition` @ `eeDirectCANFDLink` | 50/1 | 5.911 ms | none |
| `EVID-EE-016` | `direct_fault_corruption_sc003` | `directLinkRoute` | `SC-EE-003` | `corruption` @ `eeDirectCANFDLink` | 10/40 | 1.576 ms | +200.775 ms (-4.0 m/s^2) |
| `EVID-EE-017` | `direct_link_down_sc004` | `directLinkRoute` | `SC-EE-004` | `link_down` @ `eeDirectCANFDLink` | 10/0 | 1.587 ms | +201.121 ms (-4.0 m/s^2) |

## Residual Caveats and Non-Claims

- **C1 (runtime launch boundary, low):** `vxedge 0.30.0 manifest validate`
  exited 0 on the SysML-projected manifests, while the live runner launched the
  4 containers directly via `podman run` and wired host veth/`vxcan` wire-taps
  for deterministic per-sequence fault injection. No `vxedge vehicle up`
  execution is claimed.
- **C2 (live branch coverage, low):** `CommandDropReason::kDelay` (masked by
  the 200 ms watchdog before the 300 ms FIFO hold releases) and the 0-degree
  zero-prior-valid-command fallback are verified by `bazel test -c opt
  //de4sdv_ee_bench:ee_nodes_cpp_test`, not triggered in live 17-run traffic.
- **Non-claims:** Bounded virtual-vehicle **verification** of `EE-CONFIG-001`
  on the 50-command S1 slice only. Makes no claim of operational validation
  (Phase 4 stakeholder reviews `SC-EE-005` to `SC-EE-007` remain open), full
  562-command or closed-loop driving, hardware timing budgets, physical CAN bit
  timing, multi-ECU clock synchronization, CAN sensor feedback, safety, freedom
  from interference, compliance, type approval, certification, or product-line
  member admission (deferred to Phase 11).
