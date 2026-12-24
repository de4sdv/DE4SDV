# Driver-assistance bench (INC-DRIVING-002)

Status: under construction, not yet validated. Eleven sessions have started bench hosts; `session/README.md` lists them
all. The results of these four stand, each at the bench commit named:

- p10-3 run 2 (SID 20261119T130414Z, 2026-11-19, `410293bb`): 21 of 21 test requests received on the IVI guest,
  conditional on a permissive IVI.
- p10-1 try 4 (SID 20261119T160111Z, 2026-11-19, `eae0a6ef`): C1 to C4, C6 and C7 met; C5 and C8 not run by design.
- p10-2 attempt 3 (SID 20261120T092051Z, 2026-11-20, `39a964a2`): both SC-DRIVING-012@20 runs judged; a fail of the
  pinned candidate.
- The judged session S1 (SID 20261121T014447Z, 2026-11-21, `508649ba`), exit 0: 14 runs of SC-DRIVING-012 to
  SC-DRIVING-015 plus the stop run. Six of those 14 runs are judged runs; SC-DRIVING-014 and SC-DRIVING-015 have no
  judged-run term. VC-DRIVING-036, -037, and -042 fail. VC-DRIVING-039 passes by a desk analysis of the realization.
  VC-DRIVING-038, -040, -041, -043, and -044 are inconclusive because of dropped camera images. The warm start of D-S1-1
  ran in all 16 runs, including the steering calibration run (2 passes, 678.3 to 706.8 ms). Even so, each of the 14 runs
  drops 23 or 24 camera images in its first 5 s. Later, up to its last tick (run end), each of those 14 runs drops 0 to
  2 isolated images. The stop run drops 24 images in its first 5 s. It then drops 8 in a row right after the stop instant
  (sim 2870.36 to 2871.06 s). After the stop instant, the interface keeps receiving images and drops them because the
  candidate that takes them is stopped.

A fail is a fail of the pinned candidate on this bench in simulation. No outcome is a compliance claim. The evidence
records and the case statuses come in the phase 10 evidence pull request.

INC-DRIVING-002 judges VisionPilot at `014e0e7a56ee8e597c2cab8175233f74edd9b856` on the Eclipse S-CORE path. The
bench has three hosts:

- the simulator host, which runs CARLA 1.0 at a fixed step of 0.05 s;
- the S-CORE host, which runs the candidate, the identity recorder, the actuation adapter, gatewayd and someipd;
- the guest host, which runs the AAOS SDV guests that present the warning.

The SysML model is the authority for what this bench implements, in particular the phase 8 realization
`textual-notation-of-model/packages/shared-assets/adas-ad/driver_assistance_physical_software_realization.sysml` and the
phase 10 verification cases. The guide is `docs/guides/driver-assistance-increment.md`.

The [current requirements](../../textual-notation-of-model/packages/shared-assets/adas-ad/driver_assistance_needs_requirements.sysml)
and the live criteria record use the ADAS/AD path. For the original model line numbers in the world-side and
session code and tests, see `packages/features/driving/` under `textual-notation-of-model/` at S1 execution `508649ba`.
The retained verdicts cite the criteria and evaluator at `44fe1608`, not the live record.

| Folder | Content |
|---|---|
| `interfaces/` | The interface control document, its machine-readable ids (`service_ids.json`) and the payload header that the components share |
| `score-interface/` | The VisionPilot patch series: the visualization recorder and the DE4SDV S-CORE interface module |
| `score-path/config/` | The S-CORE host's configs of the warning request: gatewayd, someipd and their mw::com manifests |
| `score-path/scripts/` | S-CORE host session entries: stage the bundle, start Launch Manager as root, wait for readiness, stop it with SIGTERM, and collect every log. Also holds the path-only configuration without the candidate. |
| `identity-recorder/` | The identity recorder (B4): hashes every input of the candidate and writes the candidate record into the run folder. It offers that record on event 7413 to late subscribers and reports running. Also holds the late-subscriber probe of p10-1. |
| `ivi-warning/` | The warning request on the guests: the Data Tunnel message, the SOME/IP mapping, the ACLs and the SDV Core staging |
| `ivi-warning/injector/` | The p10-3 test publisher of the warning request (event 7412): sends true and false edges with issue times. It logs each send with the S-CORE host's real and monotonic clocks. This is evidence of the path, not of the candidate. |
| `launch-manager/` | The S-CORE host's Launch Manager configuration: the start order, the alive supervision of the candidate's process and the adapter, and the recovery target without both |
| `actuation-adapter/` | The actuation end of the S-CORE path: rejects a lost, repeated, corrupted or delayed driving command and applies an accepted one as CARLA's Ackermann control |
| `score-build/` | The S-CORE build of VisionPilot: the Bazel workspace, the build script, the S-CORE host GPU runtime, and the fallback CMake route. Also holds the p10-1 check (`scripts/p10_1_check.sh`). |
| `ivi-warning-app/` | The warning presentation on the IVI guest (`CollisionWarningPresentationApplication`): the app that shows the warning on the display and starts the sound, with its timestamp record |
| `guest-build/` | The incremental guest build on the guest host. It adds the SDV Core side of the warning request and the IVI app to the kept AAOS SDV images. It installs and verifies them, then stops the guests. |
| `world-side/` | The simulator host's world side on CARLA 1.0: SC-DRIVING-012 with its entry-condition checks and setting records. Also holds the ASM-DRIVING-005/006 calibrations, the camera calibration file, and the session entries (`scripts/`). |
| `session/` | The bench session orchestrator: starts the simulator, S-CORE and guest hosts in order, runs each host's steps, stops everything it started, against a cost cap |
| `recording/` | The chase-view recorder, the IVI display capture with its clock, and the side-by-side composition of the two captures |
| `case-evaluators/` | The evaluators of the S1 verification cases. They read one fetched S1 session and give VC-DRIVING-036 to -038 and -040 to -044 their outcomes, plus an evidence record per run. `OBSERVABLES.md` defines the contract of the records they read. |
