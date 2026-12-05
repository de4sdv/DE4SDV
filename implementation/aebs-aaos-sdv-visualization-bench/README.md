# INC-AEBS-010 — AEBS visualization implementation bench

System 2 implementation of the AEBS visualization on AAOS SDV. `INC-AEBS-010`
Phases 0–10 are modeled and evidenced (`evidence/010/`), and the Phase 11
baseline decision is pending.

## Architecture (one direction, always)

```text
pinned native Autoware AEB + DE4SDV 009B coordinator  (vmB, ROS 2)
    -> de4sdv_aebs_010_bridge (read-only ROS 2 adapter, subscriptions only)
    -> length-delimited frame stream, NEW port 4721 (INC-MW-010 port not reused)
    -> de4sdv_aebs_ingress (native service in sdv_ivi_cf guest)
    -> SDV Gateway Data Tunnel (documented client APIs only)
    -> De4sdvAebsVisualizationApp (Java center-display app)
```

Per-field provenance is enforced in code, not comments. Native RSS and the
exact `aeb_emergency_stop` diagnostic carry `nativeAutowareAEB`. The target
projection of the native cloud is `displayDerived`. Warning, braking, and
lifecycle carry `de4sdvAebsCoordinator`. The coordinator's combined object
distance is never relabeled as native output.

## Layout

```text
config/test-article.yaml   configured test article (Phase 9 accepted baseline)
interface/aebs_visualization.proto   wire contract (SysML is the semantic authority)
src/de4sdv_aebs_010_bridge/          ROS bridge (frame_assembler, source_adapter, ros_node)
aosp/vendor/de4sdv/aebs_visualization/   AOSP overlay (ingress service, Java app, sepolicy)
scripts/                    staging + campaign tooling
evidence/010/               retained Phase 10 evidence
```

## Local tests (no ROS, no AOSP, no GCP)

```bash
cd src/de4sdv_aebs_010_bridge
PYTHONPATH=. python -m pytest -q test/
```

47 tests cover the provenance contract, monotonic sequencing, and sink-side
validation (schema, sequence, age, finiteness, and range). They also cover the
presentation watchdog (stale, unavailable, invalid, and restored), point-cloud
projection geometry, length-delimited transport, and **non-interference**.
Non-interference verifies no publishers, no services or actions, no
control-topic references, a send-only server, and an unreused `INC-MW-010` port.

## Staging into AOSP (on vmA, budget-guarded)

```bash
python scripts/stage_aosp_overlay.py --aosp ~/aosp
# In the AOSP shell:
source build/envsetup.sh && lunch sdv_ivi_cf-aosp_current-userdebug
m De4sdvAebsIngressService De4sdvAebsVisualizationApp
m
```

Stop `vmA` and `vmB` when idle.

## Claim boundary

Code in this directory is implemented and locally tested. Retained Phase 10
campaign artifacts live under `evidence/010/` (real `sdv_ivi_cf` guest, real
pinned bench), while the Phase 11 baseline decision remains pending. No
production-HMI, safety, compliance, or `INC-MW-010`-modifying claim is made.
