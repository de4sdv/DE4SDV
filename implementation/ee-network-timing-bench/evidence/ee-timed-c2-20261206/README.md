# INC-EE-002 Evidence of Record: Campaign `ee-timed-c2-20261206`

This directory holds the small machine-readable records of the judged Phase 10b
verification campaign `ee-timed-c2-20261206` for `INC-EE-002`
(`EE-CONFIG-002`). The campaign ran against merged commit
`eb23f669672b1368b3714834c5b963a593ba7075` (tree
`b5376a378901ad32f059eb63bccb4fe6ee1f50ee`). Repository presence proves only
that Git controls these records at a revision; rules are in
[Evidence Management](../../../../docs/evidence-management.md).

## What Ran

- **Bench commit:** `eb23f669672b1368b3714834c5b963a593ba7075` (tree
  `b5376a378901ad32f059eb63bccb4fe6ee1f50ee`, empty working-tree diff SHA-256
  `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`).
- **Host and span:** `2026-12-06T03:05:50.956Z` to `2026-12-06T03:18:20.384Z`
  on GCP `e2-standard-4` (`Ubuntu 24.04.5 LTS`, non-PREEMPT_RT kernel
  `7.0.0-1017-gcp`). Four isolated Linux `ip netns` namespaces ran native C++20
  `-c opt` daemons over Eclipse S-CORE `score_communication` `0.6.0` (`mw::com`
  LoLa SHM, service `7411`), shared 10 Mbps Ethernet (`tc htb` strict-priority
  VLAN 100 PCP 6 versus PCP 0, and paired unshaped `tc tbf` FIFO), and Linux
  SocketCAN FD (`vxcan`/`vcan`, MTU 72).
- **Manifest validation:** `scripts/generate_ee_timed_bench_artifacts.py
  --verify` exited 0 with zero committed YAML or JSON manifests. The build
  materialized all six ephemeral runtime artifacts into the session workspace,
  and `vxedge 0.35.1 manifest validate` exited 0 (`1 vehicle(s), 4 device(s),
  1 slice(s)`).
- **C++20 build and unit test:** `bazel build -c opt` compiled all five timed
  node targets, and `bazel test -c opt //de4sdv_ee_timed_bench:ee_timed_nodes_cpp_test`
  passed under `-c opt`.
- **Complete 24-run Phase 5 paired run set:** 1 shaped zone-route run
  (`SC-EE-008`), 1 paired unshaped zone-route control (`SC-EE-010`), 1 direct
  CAN FD route run under backbone load (`SC-EE-009`), 6 clock-sync and
  `±150 ms` offset-injection runs (`SC-EE-011` across both routes), and 15
  single-link fault runs (`SC-EE-012`: loss, 300 ms FIFO delay, repetition,
  corruption, and link-down across `eeTimedEthernetBackbone`,
  `eeTimedActuationZoneCANFDBus`, and `eeTimedDirectCANFDLink`). Every run
  replayed the first 200 contiguous commands (`20.0 s`) of the SHA-256-verified
  `INC-DRIVING-002` `SC-DRIVING-013@30/r1` stream
  (`19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6`).
- **Independent V&V audit:** An independent read-only auditor verified all 443
  archived raw files (`SHA256SUMS`, 0 mismatches), all 125 daemon exits (`rc=0`),
  and all 34,197 raw JSONL lines (0 discrepancies against `campaign_records.json`).
  The auditor reproduced 109/109 tracked files, 11/11 authoritative `configDigests`,
  and 6/6 projected runtime artifacts from a clean `eb23f669` checkout, audited
  all five transit elements for zero detection-part recomputation, and evaluated
  all thirteen `VC-EE-011`..`VC-EE-023` cases with `require_full_run_set=True`
  (overall audit verdict `PASS_AUDIT`).

## Condition of Record

Every executed bench runtime file and the pure-SysML runtime projector remain
byte-identical to merged commit `eb23f669672b1368b3714834c5b963a593ba7075`.
Verify on `main`:

```bash
git diff --stat eb23f669672b1368b3714834c5b963a593ba7075 HEAD -- \
  implementation/ee-network-timing-bench/contracts \
  implementation/ee-network-timing-bench/nodes \
  implementation/ee-network-timing-bench/runner \
  implementation/ee-network-timing-bench/evaluators \
  implementation/ee-network-timing-bench/BUILD.bazel \
  scripts/generate_ee_timed_bench_artifacts.py
```

That diff must remain empty.

## Key Measured Results (`13/13 passBoundedVerification`)

| Metric | Bound | Measured (`ee-timed-c2-20261206`) |
|---|---|---|
| Judged runs / daemon exits | `24/24`, all `rc=0` | `24/24` judged, `125/125` exits `rc=0`, S-CORE share max `1.413 ms <= 50 ms` |
| `VC-EE-016` max unaffected carriage delay | `<= 20.0 ms` (20 runs) | **`2.004 ms`** across all `3,508` unaffected commands (`sc009 seq=49`) |
| Paired `SC-EE-008` shaped (`tc htb` 10 Mbps) | `<= 20 ms`, spread `<= 5 ms` | `p50=0.820 ms`, `p99=1.368 ms`, spread **`0.548 ms`**, max **`1.458 ms`**, bg `100.0%` |
| Paired `SC-EE-010` unshaped (`tc tbf` 10 Mbps) | Unshaped control | `p50=0.966 ms`, `p99=51.395 ms`, spread **`50.429 ms`**, max **`51.456 ms`** (`51/200 > 20 ms`), bg `100.0%` |
| `VC-EE-017` fault-free `p99 - p50` spread | `<= 5.0 ms` (8 runs) | **`0.333–0.696 ms`** across all 8 fault-free runs |
| `VC-EE-018` remote node `|clock offset|` | `<= 5.0 ms` (13 runs, 3 nodes) | Per-run max **`0.867–1.667 ms`** across all 13 synchronized runs (`<= 1.667 ms`) |
| `VC-EE-015` background byte carriage | `>= 80%` (23 runs) | **`100.0%`** across all 23 non-backbone-loss runs (`19.4%` on backbone link-down) |
| `VC-EE-020` bad-CRC transit passthrough | Zero recomputation (22 runs) | `4,239/4,239` traces unaltered; `sc012_zone_backbone_corruption seq=40` passed through verbatim (`crcOk=false`) |
| `VC-EE-022` stop response onset & misfires | `(200, 300] ms`, `-4.0 m/s^2`, `0` misfires | All `16/16` stop runs latched `-4.00 m/s^2` in **`200.019–200.568 ms`**; `0` misfires on `8/8` non-stop runs |

## Committed Files and External Raw Archive

| File | Role |
|---|---|
| [`verdicts.json`](verdicts.json) | Unmodified `eb23f669` evaluator verdicts (`VC-EE-011`..`VC-EE-023`, `require_full_run_set=True`) |
| [`session_summary.json`](session_summary.json) | Complete 24-run metrics, paired shaping contrast, 11 source digests, 6 projected runtime digests, 5 binary digests, and raw archive identity |
| [`inspection_and_reproduction.json`](inspection_and_reproduction.json) | Independent `VC-EE-011` inspection, `VC-EE-020` transit analysis and bad-CRC proof, `VC-EE-023` off-VM clean checkout reproduction, caveats `F1`–`F7`, and non-claims |
| [`SHA256SUMS`](SHA256SUMS) | SHA-256 digests of all 443 raw archived session files (raw session archive tarball named in `session_summary.json`, `4,020,508 B`, SHA-256 `353220a33a1a821798685c197811750d820550879fbc2675f5985624d7296deb`) |

## Residual Caveats and Explicit Non-Claims

- `vxedge 0.35.1` validated the projected `vehicle.yaml` and `parts.yaml`
  manifests offline (`vxedge manifest validate`), while live execution ran
  native `-c opt` binaries inside isolated Linux `ip netns` namespaces rather
  than `vxedge vehicle up` containers (`F1`).
- `SC-EE-011` `±150 ms` clock-offset injection uses a segregated CLI-gated
  testbed hook inside `SoftwareClockServo`, inactive in all 20 non-injection
  runs (`F2`).
- `SC-EE-010` degrades latency to `51.456 ms` max and `50.429 ms` spread
  without exceeding the `100 ms` command-age ceiling; `SC-EE-012` `delay_300ms`
  models ordered head-of-line FIFO queueing (`F6`).
- All 8 non-stop runs record one post-run teardown `stop_response` event at
  `runEndSimS + 99.7..100.7 ms` during daemon linger before `SIGTERM`, outside
  the Phase 5 `Run` window; zero within-run misfires occurred (`F5`).
- This campaign provides bounded software-virtual verification of
  `EE-CONFIG-002` at `eb23f669` only. It makes no operational validation claim
  (`SC-EE-013`..`SC-EE-016` remain planned), no closed-loop CARLA or upstream
  CAN sensor feedback claim, no hardware NIC/PHY/TSN/PTP/MCU or PREEMPT_RT
  timing claim, no ISO 26262 safety, ASIL, freedom-from-interference,
  cybersecurity, UNECE R152 compliance or certification claim, and no governed
  product-line member admission claim (`ADR 0014` stays open).
