# Bench sessions (INC-DRIVING-002)

Status: draft, not yet validated. Beyond the dry runs below, eleven sessions have started bench hosts (each session's
`session.json`). The results of these four stand:

- p10-3 run 2 (SID 20261119T130414Z, 2026-11-19, `410293bb`): exit 0; 21 of 21 test requests received on the IVI guest.
- p10-1 try 4 (SID 20261119T160111Z, 2026-11-19, `eae0a6ef`): exit 0; C1 to C4, C6 and C7 met, C5 and C8 not run by
  design.
- p10-2 attempt 3 (SID 20261120T092051Z, 2026-11-20, `39a964a2`): exit 5 on the simulator host's fetch. The lead
  completed that fetch afterwards ("The evidence fetch", below). Both SC-DRIVING-012@20 runs were judged; the pinned
  candidate failed.
- The judged session S1 (SID 20261121T014447Z, 2026-11-21, `508649ba`): exit 0; the 14 runs of SC-DRIVING-012 to -015
  and the stop run. Its verdicts are in the bench README.

The seven others, each at the bench commit named:

- p10-3 run 1 (SID 20261119T094924Z, 2026-11-19, `7b940dc8`): exit 5 at the step `unit_inject`.
- p10-1 try 1 (SID 20261119T123015Z, 2026-11-19, `0a1d83c3`): exit 5 at the step `port_test`.
- p10-1 try 2 (SID 20261119T123937Z, 2026-11-19, `0a1d83c3`): exit 5 at the step `warmup`.
- p10-1 try 3 (SID 20261119T134840Z, 2026-11-19, `14b77ecb`): exit 12 after its steps: the p10_1 check FAILed (C2 to
  C4 failed, C5 and C8 not run).
- p10-2 attempt 1 (SID 20261119T174606Z, 2026-11-19, `414fff5f`): exit 5 at the step `rec_run1`.
- p10-2 attempt 2 (SID 20261119T203947Z, 2026-11-19, `39a964a2`): exit 5 at the step `app_restart_run1`.
- The `s1` rehearsal (SID 20261121T011350Z, 2026-11-21, `f03e3af9`): exit 6 at the S-CORE host's start. The simulator
  host started, and the S-CORE host did not (no capacity in 8 rounds, then a quota error on NVIDIA_L4_GPUS). No step
  ran.

## The problem

A bench run needs up to three cloud hosts in two GCP projects:

- the simulator host (a Spot G4 that is often reclaimed);
- the S-CORE host (an L4); and
- the protected guest host with the AAOS SDV guests.

Each host costs money while it runs, and the guests break if their host stops under them. A person driving the hosts by
hand forgets a stop, starts the expensive VM first, or stops the guest host before its guests. `da_session.sh` does it
in one command, in a fixed order, and stops everything it started on every exit.

## Session kinds

| Kind | Hosts, in start order | Steps after the starts |
|---|---|---|
| `p10-1` | simulator host, S-CORE host | Start the CARLA server and run the port test (CARLA's tcp 2000-2002 from the S-CORE host). Establish the session's road via the warm-up entry's survey and pass (no recorder). Spawn the world (`ready.json`), send the go, and run the S-CORE build check (`ENTRY_SCORE_P10_1`) with `DA_P10_1_CARLA_HOST` set to the simulator host. Wait for `run_end.json`, send the release, and wait for the world side's end. |
| `p10-3` | S-CORE host, guest host | Create both guests fresh, then install and verify the app and its ACLs. Bring up VXLAN at both ends and the S-CORE side (someipd offers 0x4df1 at 192.168.98.1:30511). Add the SD multicast route and check the IVI app's subscription to the unit (its own `link=SUBSCRIBED` line). Restart the app, set the IVI clock, start display capture, inject warning requests, stop capture, and stop the S-CORE side. |
| `p10-2` | simulator host, S-CORE host, guest host | Start the CARLA server, check CARLA reachability from the S-CORE host, and prepare the guests as in `p10-3`. Run warm-up with the chase recorder (no candidate), then ASM-DRIVING-005 and camera capture (no candidate). Build the calibration file on the lead host and upload it to the S-CORE host. Run ASM-DRIVING-006 and two SC-DRIVING-012 runs at 20 km/h. Each run uses its own S-CORE side start and stop, recorder, and display window (below). |
| `s1` | simulator host, S-CORE host, guest host | Run the `p10-2` steps up to the calibration file without the upfront disk check. Then run ASM-DRIVING-006 and every run in `s1_runs.tsv` (each setting twice, then the stop run). Each run has its own disk check before its S-CORE start, recorder, and display window. In the stop run, the S-CORE path stops at the go + 12 s (below). |

C1's full configuration needs a CARLA 1.0 server. The real `vision_pilot` and `actuation_adapter` exit at once on a
refused CARLA connection (S-CORE build session 5 on the L4, 2026-11-19). If `DA_P10_1_CARLA_HOST` is unset or its port
2000 does not answer, `p10_1_check.sh` never starts the full configuration. In that case, C1 is NOT RUN with that
reason and its path part's result (FAIL if the path part failed). C2 to C4 (the alive notifications, the
stalled-candidate fallback, the ASIL B command path) need a ticking CARLA world.

Therefore, a `p10-1` session also starts the simulator host (owner's approval of 2026-11-19) and runs the check while
the world ticks. It uses the world side's handshake from a `p10-2` run and sends the go before the check. The world
ticks through all three parts of the check, with the full start in the third part. The session writes the release only
after the check ends. Thus, the check stops its own Launch Manager starts while the world still ticks. The world side
holds (ticks) after `run_end.json` until the release file or `RELEASE_WAIT_S`, which the session sets above the check's
bound (`T_P10_1` plus 5 min).

The session sets `DA_P10_1_CARLA_HOST` itself to the simulator host's internal address read from gcloud (or
`--carla-host`). That variable is not a `--remote-env` setting and never comes from the caller's shell. Before the
warm-up, the port test connects from the S-CORE host to CARLA's tcp 2000, 2001, and 2002 (5 s each). It logs one
`PORT TEST` line. If any port is closed, the session ends (exit 5, `failed_step` `port_test`) before any Launch Manager
start.

No warm-up lap is judged. The warm-up entry runs because its survey writes the session's road (`world_start.json`),
which `run_scenario.sh` requires. Its pass with the hero moved by pose takes well under a minute. No calibration runs
because p10-1 judges no geometry. The check's own stand-in (upstream's `H.yaml` from the bundle, named as such in
`p10_1_calibration/SOURCE.txt`) stays. The session runs no `calibrate` step and no `make-h`.

C5 needs a receive line from `gatewayd`, which prints none per received sample (session 5: only its offer lines). Thus,
C5 stays NOT RUN, and `p10-3` judges receipt on the guest. C8 has no clip replayer yet. After the fetch, the session
reads `score/out/p10_1/p10_1_verdicts.json`. It writes one summary line into `session.log` and stores `p10_1` (the
line, `not_run`, `fail`, `pass`, `passed`) in `session.json`:

```text
P10-1: <n> of 8 checks NOT RUN: <ids>; FAIL: <ids>; P10-1 NOT passed
```

The FAIL part appears only when a check failed. The line ends with "passed" instead of "NOT passed" only when all 8
checks passed. A missing verdicts file counts all 8 as NOT RUN. Exit 0 of a `p10-1` session means its steps ran; it
never means that the check passed: read `p10_1.passed`.

The best a p10-1 session can read is not a pass. C5 (no receive line of `gatewayd`) and C8 (no clip replayer) are NOT
RUN in every p10-1. Therefore, a clean paid session ends with exit 0 and this expected best-outcome line:

```text
P10-1: 2 of 8 checks NOT RUN: C5_gatewayd_receives_from_asil_b_process, C8_candidate_on_a_replayed_clip; P10-1 NOT passed
```

A check that FAILs is the check's result, not a failed step. In that case, `p10_1_check.sh` exits 1. The session still
waits for `run_end.json`, releases the world, and waits for the world side's end. It then logs its `SEQUENCE` line,
fetches both hosts, and exits 12. Any other exit of the check is a failed step (exit 5).

The check starts its own Launch Manager with `setsid`, which the step's TERM does not reach. A cut (a signal, the cap,
or the step's time-out `T_P10_1`) therefore runs the check's own handler. That handler stops and collects the open
start into `p10_1/path/` or `p10_1/full/` (`score_side/`), bounded. It writes `p10_1_verdicts.json` with the verdicts
judged so far and the rest NOT RUN. The file names the cut in `cut`, and the summary line includes "the check was cut
by ...".

The session marks the S-CORE side up during the step, so its trap also runs the stop, into `p10_1/trap_stop/`.
`stop_score_side.sh` runs one stop of a stage at a time, so the second stop finds nothing running and only collects. On
every trap or abort path, an active world side receives its release file and then a TERM. This happens after the S-CORE
side's stop and before the simulator host's fetch, including in `p10-2` runs.

`T_P10_1` is 2400 s. From the check's own defaults, its longest run is about 1990 s plus a margin of about 20 %:

- Part 1: staging and start 180 s, late subscriber probe 60 s, and test publisher about 40 s. Then C5's wait is 5 s and
  the stop is about 90 s.
- Part 2: 3 networks at `DA_P10_1_ORT_TIMEOUT_S` (300 s each).
- Part 3: port probe 10 s, staging and start 180 s, and supervised wait 420 s. Then alive hold is 10 s, stall hold is
  3 s, and stop is about 90 s.

Assume every prior step reaches its bound: `sim_setup` 1200 s, port test call 60 s, `warmup` 900 s, and `ready.json`
300 s. Even then, `T_P10_1` and its TERM wait (6 polls of 20 s) finish within 4980 s. That is before the cap's 5316 s
for both hosts (EUR 3.50 at 1.887 + 0.483 EUR/h). Past that point, the S-CORE side's stop and the fetches may hit the
cap. In that case, the exit trap holds each at its bound within p10-1's pre-stop budget of 1560 s ("The exit trap's
pre-stop budget"). `tests/test_p10_1_bounds.py` checks both from the scripts' defaults.

Each run of `p10-2` (`world_run` in the script) runs in this order:

- Start the chase recorder (runs only) and wait for its `listening` file.
- Spawn the world side and wait for `ready.json`.
- Start the S-CORE side with the calibration file.
- Run the offer checks and open the window (runs only: the unit, `am start -S`, the IVI clock, and the capture).
- Write the go file and wait for `run_end.json`.
- Stop the S-CORE side while the world still ticks, then write the release file.
- Wait for the world side and the recorder to end, then end the capture.

The session log's last `SEQUENCE` line lists every step in order; `tests/test_session_dryrun.py` pins it for each kind.
The recorder (`../recording/chase_recorder.py`) writes `rec_<run>/listening` once it records the heroes already
present. The session polls for that file every 2 s up to `T_REC_LISTEN` (150 s) before starting `world_<run>`. Thus,
the run's hero is never in that initial list (T2 of the closure check of 8fae4100: about 4 s apart). Past the bound, or
after the recorder's own end, the run goes on with a `WARNING` line in `session.log`. The wait is no step of
`SEQUENCE`.

### What each `p10-2` run records

Each run's facts go to `session.json` `score_runs.<run>` (`calib_steer`, `run1`, `run2`):

- **The candidate's `speed_limit`.** The model has System 2 set it per scenario (PSR
  `VisionPilotSCOREApplication`). Before any VM starts, `run_setting.py` reads each run's setting from
  `../world-side/scenarios.py`. That setting is `SC-DRIVING-012@20` (calib_steer runs on its road and vehicle), with a
  tolerance of 20 to 22 km/h. The value is that file's proposal, the middle of the tolerance: 21 km/h, 5.833 m/s
  (`Setting.speed_limit_mps`, also in the world side's setting record). The session gives it to the S-CORE start as
  `DA_SPEED_LIMIT`. `speed_limit_source` begins with "bench proposal:": the model sets no value (`scenarios.py` marks it
  PROPOSAL). Why: the first recorded `p10-2` (20261119T174606Z) left upstream's 33.3 m/s, and in calib_steer the car
  reached 108.9 km/h.
- **What was staged.** The start prints one `SCORE_CONFIG` line with the staged `vision_pilot.conf` values,
  `adapter.json`'s `hero_wait_s`, and the conf's sha256. It also states whether the identity record hashes that same
  file. The session records that line in `staged`. If the value differs from the run's value, the session ends before
  the go (exit 5, `failed_step` `score_start_<run>`). It ends the same way if the identity record does not hash the
  staged conf. The session also ends the same way if any model-fixed value differs or is missing
  (`score_conf_fixed_check`, J4 of the closure review of 44a4be29). Those values are `engine.provider` `cuda`,
  `model.precision` `fp32`, `visualization_on` `false`, and `rrd_on` `true` (VisionPilotSCOREApplication,
  `driver_assistance_physical_software_realization.sysml:541-544` at S1 execution `508649ba`). The check also requires `source.mode` `score`, which
  the kit stages (`score-path/scripts/stage_score_side.py:67`). The fetched `score_<run>/vision_pilot.conf` and
  `score_<run>/score_config.json` carry the same.
- **The candidate's Rerun record.** `rrd_on = true` is the model's (PSR: the evaluators' record of the warnings), so it
  stays on. calib_steer's `visionpilot.rrd` of 20261119T174606Z was 4,729,613,610 B, and the S-CORE host's `out.tgz`
  took from 18:13 to about 18:32 to copy. So the record stays on the S-CORE host as the evaluators' record, to be
  fetched by a separate step later:
  - Where the stage and `<out>` share a filesystem, `stop_score_side.sh` collects it as a hard link so the disk holds
    it once. It computes the sha256 on the host and writes path, size, and sha256 to `score_<run>/candidate_rrd.json`.
  - `host_step.sh pack` leaves every `*.rrd` out and lists each with its size in `out/pack_excluded.tsv`.
  - `session.json` has `score_runs.<run>.candidate_rrd` and `not_fetched_from_hosts`, and the `p10-2` report line names
    each record kept on the S-CORE host. No Rerun record is deleted on any host.
- **The candidate's visualization recording.** The owner decided on 2026-11-17 to keep the DE4SDV visualization recorder
  (patch 0001) in every run and to state its delay. The Launch Manager configuration sets `DE4SDV_VISUALIZATION_RECORD`
  for `vision_pilot` (`launch-manager/README.md`). Every mode-full run therefore records the candidate's visualization
  (nvh264enc, 4000 kbit/s: about 0.5 MB/s). It also writes sidecars `.frames.csv` (one row per frame, `sim_time_s` last)
  and `.summary.txt`:
  - `stop_score_side.sh` moves those three files into `score_<run>/score_side/visualization/` by rename, so nothing in
    the stop copies the video. It hashes the video and writes `score_<run>/visualization_recording.json` (`path`,
    `sha256`, `bytes`, `frames`, `reason`) plus side file `visualization.mkv.sha256`.
  - `host_step.sh pack` leaves the video out and lists it with its size and sha256 in `out/pack_excluded.tsv`; the
    sidecars stay in the pack.
  - `session.json` stores `score_runs.<run>.visualization_recording` (which `case-evaluators/evidence_record.py` reads
    for the bench recording) and lists the video in `not_fetched_from_hosts.score`. `session.log` names each record and
    the post-session hand fetch, `fetch_chase.sh --role score` ("The chase videos" below).
  - If a run's stop wrote no record, or its video is missing or empty, the field gets `sha256` null and a named
    `reason`. Like the chase recorder's own end, that is never a failed step.
- **The disk check.** The first step of `p10-2` is `score:disk_check` (`ENTRY_SCORE_DISK`), before simulator setup and
  any run, so a short disk costs the least.
  - The budget is the candidate's highest record rate times each run's planned running, plus 10 % and 5 GB. In
    20261119T174606Z, calib_steer's record held 4,729,613,610 B for 542 passes (8,726,224 B per pass). The candidate
    runs at most 10 passes per second (front camera sensor_tick 0.1 s), giving 88 MB per second rounded up. A run's
    planned running is its setting's run cap (90 s) plus 60 s of hold until its S-CORE stop.
  - For the three runs that is 450 s: 48,560,000,000 B where the stage and `<out>` share a filesystem. Otherwise the
    longest run's 19,520,000,000 B are also needed on the stage's filesystem.
  - A short disk ends the session there: exit 5, `failed_step` `disk_check`, "DISK SPACE SHORT" in `session.log`.
    `session.json` `score_disk_check` holds the rate, the planned seconds, the need and the host's answer.
- **The actuation adapter's attach.** `score_runs.<run>.adapter` records fields from the fetched S-CORE adapter log
  (`score_<run>/score_side/run/score/actuationAdapter.jsonl`). It stores `heroActorId` from the `config` event and the
  text of the first `error` event (`simulator client: no vehicle with role_name hero`). If the S-CORE host was not
  fetched, it reads "not fetched"; if the log is missing, it reads "no adapter record fetched". The `p10-2` report line
  names every run with no attach. Such a run sent no command to the car, regardless of exit code. Why: in
  20261119T174606Z, run 1's adapter gave up and the Launch Manager switched to its fallback. The session still ended rc
  0 with nothing in `session.json` reporting that failure (T4 of the closure check of 8fae4100).
- **The chase view.** A chase recorder that ends with its own exit status, 0 or not, is a result of its run's window,
  never a failed step. `session.json` `chase_view.<run>` holds `complete` (the recorder's rc 0 only), `rc`, and from
  its `summary.json` in the fetched files the `end`, `written`, `gaps` and `ticks_seen`. rc 0 means the recorder
  attached, wrote at least one frame, and ffmpeg ended 0. It does not guarantee a gap-free view; read `written` and
  `gaps`. The `p10-2` report line states either "chase recorder ended rc 0 in every run" or "chase recorder NOT rc 0 in
  every run". It includes each run's rc and end, and `p10_2.chase_view_complete` records the same result. The session
  goes on with the window's capture stop, its receipts and the next run. Only a recorder still running at `T_REC_END`
  (it would attach to the next run's hero) or a lost host ends the session. Why: in 20261119T174606Z, the run's
  recorder ended rc 1 ("ego or camera deleted by another client", no frame). The session then skipped `receipts_run1`
  and all of run 2. The recorder's own fix is another lane's.

The order of `p10-3` follows the guest host operator's sequence from 2026-11-18 (`guest-prep-20261118`). It brings up
the VXLAN, the offer, the multicast route, the unit gate, and finally the IVI clock just before the window. Before the
S-CORE side starts, the session marks both guests' clocks (`logmark_<w>`), each on its own clock. It writes the SDV
Core guest's mark to `logcat_since.txt` and the IVI guest's mark to `ivi_logcat_since.txt`. The unit gate (`unit_<w>`)
then reads each guest's log only since its own mark. Thus, a broker error from before the offer cannot fail it, and a
line from an earlier boot or run cannot pass it. After the VXLAN both guests' neighbour caches are flushed (they learn
the S-CORE host's MAC for 192.168.98.1 at once).

Before each window, `remote/app_restart.sh` restarts the app (`am start -S -W`), which kills the process the unit gate
saw subscribe. It takes an IVI-clock mark right before `am start`. It then waits up to `APP_SUBSCRIBE_WAIT_S` (30 s)
for the new pid's `phase=link link=SUBSCRIBED` line in the IVI log since that mark. The new pid's last link line
decides. If a later `WAITING` or `UNAVAILABLE` appears, the link dropped, so the check keeps waiting. `UNAVAILABLE`
lines are counted and named, never decisive. At the bound, the step fails and prints the new pid's link lines.

After each window, the session counts the receipt events in the app's capture record (`app_record_receipts` in
`session.json`). It counts only lines where `"event"` is `"receipt"` after the window's app start (the start line of
the pid `app_restart.sh` read). It never counts total lines, because the record appends across runs and every app start
writes lifecycle, link, and status lines. It says `NO RECEIPT IN THE APP'S RECORD OF WINDOW <w>` when there are none:
only the app's record shows that a request arrived. The same count serves `p10-3` and each recorded `p10-2` run.

### What an `s1` session runs and records

`s1` runs the judged runs of S1 (the S1 build plan, section 4) in one session, in the order of `p10-2`:

- **The run list** is the committed `s1_runs.tsv`, read from the kit, one run a line: `<run id> TAB <run>`. Its rows are
  the shared contract of the S1 build. They list SC-DRIVING-012 (20, 42, 60 km/h), SC-DRIVING-013 (30, 60),
  SC-DRIVING-014 (30), and SC-DRIVING-015 (40), each as `r1` and `r2`. The final row is `stop further`, where the
  S-CORE path stops. That row has no setting and runs `S1_STOP_SCENARIO` `S1_STOP_SETTING` from `entrypoints.env`. A
  run's label names its steps: `SC-DRIVING-012@20 r1` is `012_20_r1`, the stop run `stop`. The session refuses any
  other line, duplicate run, or run after `stop` before starting any VM (exit 2). It also refuses any setting unknown
  to `run_setting.py` before starting any VM (exit 2). A dry run may name its own list (`DA_S1_RUNS`); a real session
  refuses that knob. A rehearsal names its own list with `--rehearsal --runs <tsv>` and is no evidence ("`s1`
  rehearsal" below); `--runs` without `--rehearsal` is refused. `tests/test_session_s1.py` pins the list against the
  model's seven settings and the `SEQUENCE` of a dry run.
- **The disk check before each S-CORE start** (C2) includes calib_steer. It replaces `p10-2`'s upfront check over all
  runs, which would need about 180 GB for S1. Each check budgets one run's Rerun record (88 MB/s) and visualization
  recording (0.5 MB/s) over the run cap plus 60 s. It adds 10 % and 5 GB (19,602,500,000 B for a 90 s cap). A short
  disk ends the session cleanly before that run, stopping and fetching hosts as on any failure. The session exits 5
  with `failed_step` `disk_check_<run>` and `ended_by` `disk short before run <run>: runs owed ...`. In `session.json`,
  `s1.runs_owed` lists that run and every later one, and no record is cut.
- **Per run**, `session.json` `score_runs.<run>` adds `run_id`, `runIdentity`, `scenario`, `setting`, `disk_check`, and
  `simulatedConfiguration` to `p10-2`'s fields. `runIdentity` uses `<run id>/<r1|r2|further>` for the first, second, or
  further run, and `disk_check` stores need, rc, and the host's answer. `simulatedConfiguration` holds the sha256 of
  the run's scenario definition (`scenario_digest.py` from the kit) plus the covered files. That digest covers the
  setting's record in `world-side/scenarios.py` and the sha256 of `scenarios.py`, `da_world_side.py`, `sites.py` (when
  present), and `scripts/common.sh`.
- **The stop run** (REQ-DRIVING-038 and -043 stop clauses) waits `PATH_STOP_AFTER_S` (12 s from the go file's touch)
  after its go. It then runs `path_stop_stop` (`ENTRY_SCORE_PATH_STOP`, `score-path/scripts/path_stop.sh` from the
  score-side lane, with no arguments). Its single JSON line (`runTarget` `path_stopped`, `stopInstantRealNs`,
  `stopInstantMonoNs`, `rc` 0) is the stop instant. `session.json` records `s1.stop_instant` and `s1.path_stop` (go and
  call times). A step that fails or a line that is missing or says anything else ends the session (exit 5,
  `failed_step` `path_stop_stop`). The world side ends the stop run at 42 s of simulation time after the go
  (`world-side/scenarios.py` `STOP_RUN_CAP_S`). The stop instant's bound is about 22.2 s after the go (12 s wait, step
  call, client connect, drain, and component shutdown). At least 10 s of run ticks therefore follow the stop instant.
- **The chase videos stay on the simulator host** (C3). `host_step.sh pack` excludes every `out/rec_*/chase_view.mp4`
  and lists each with its size and sha256 in `out/pack_excluded.tsv`. Those videos total about 144 MB per run (2.2 GB
  for S1), far past the IAP fetch bound. Nothing in the stop path scales with video size. Right after each recorder
  ends, the session has the host hash that video once (`host_step.sh hash`). That call writes `chase_view.mp4.sha256`
  with sha256, size, and mtime (one SSH call, 120 s max, not in `SEQUENCE`). During packing, the host reuses that
  sha256 when size and mtime still match. It hashes only a video missing that file, such as a run cut by session end.
  `session.json` lists them under `not_fetched_from_hosts.sim` and `s1.chase_videos_on_the_simulator_host`.
  `session.log` prints the post-session command to fetch them, `fetch_chase.sh` ("The chase videos" below). The
  recorder's `summary.json` is in the pack as before.
- **The evidence record's fields** that no other step writes (`evidence_fields.py`; `case-evaluators/evidence_record.py`
  reads them for RetainedAssistanceRunEvidence). A field the session cannot read is `{"absent": "<reason>"}`, never
  empty and never guessed, and the session goes on. None of them is a step of the `SEQUENCE`.
  - `configuration_identity`, `configuration_receipt_sha256`, and `configuration_receipt` are read in preflight from
    Git blobs at the session's commit. `configuration_receipt` records path, commit,
    model-bound digest, `equal_to_model`, and each source's file and line. These fields capture the configured product
    in `driver_assistance_variability_configuration.sysml` (which the evidence item must also bind) and the receipt
    file's SHA-256 named in its doc. No commit (no git) marks both absent.
  - The session reads the binding and recorder delay from one `driver_assistance_verification_evidence.sysml` file.
    At that commit it checks two paths under `textual-notation-of-model/`:
    `packages/features/driving/` and `packages/shared-assets/verification/`.
    If neither or both contain the file, the session marks the identity and delay absent and gives the reason.
    It can still record the receipt digest. The working tree never selects the source.
    The reader expects one flat `RetainedAssistanceRunEvidence` definition with one leading `doc`.
    It reads the binding and the delay from that `doc` only.
  - `visualization_recorder_delay` stores the model's sentence verbatim with file, lines, and commit
    (`driver_assistance_verification_evidence.sysml`, RetainedAssistanceRunEvidence). The session writes it only when
    every S-CORE start ran on the GPU named in that sentence (an NVIDIA L4). Otherwise it is absent, because a run on
    another host states its own measured delay.
  - `score_platform.{lifecycle_version, communication_version, someip_gateway_commit}` and
    `execution_environment.score_gpu` come from each S-CORE start's `SCORE_PLATFORM` and `SCORE_GPU` lines. Each run
    keeps them in `score_runs.<run>.score_platform` and `.score_gpu`. The session keeps the common value if every start
    agreed; otherwise it records absent and names each run's value.
  - `execution_environment.sdv_core_image` and `.ivi_image`: from `guest_up`'s `GUEST_IMAGE` lines (`guest_images.txt`),
    read from each booted guest: product, build id, fingerprint and vbmeta digest. Without the guest host both are
    absent.
- **The visualization videos stay on the S-CORE host** in the same way (above, "The candidate's visualization
  recording"). Each video is listed with its sha256 in that host's `out/pack_excluded.tsv`. `session.log` names their
  hand fetch, `fetch_chase.sh --role score`.
- **The report** of `p10-2` records each listed run's chase recorder end, adapter attach, and display recording. In
  `session.json`, `s1` also includes the camera calibration source and `conditional_on_permissive_ivi`.

### The chase videos: `fetch_chase.sh`, the simulator host alone after the session

`fetch_chase.sh <incoming dir>` (C6; adapted from the proven `sim-lead-fetch/fetch_g4_ranges.sh` of 20261120T092051Z)
fetches every video the session's `sim/out/pack_excluded.tsv` lists:

- It refuses unless the simulator host reads `TERMINATED` and no `da-session-*` user unit is active (exit 2).
- It starts the host, confirms `RUNNING`, waits for SSH through IAP, and arms the power-off safety net (fetch bound
  plus 15 min). Its EXIT trap stops the host and confirms `TERMINATED` (exit 11 otherwise).
- It reads each video in `FETCH_RANGE_MIB` MiB ranges with `dd` over `FETCH_PARALLEL` IAP tunnels (3 size-checked tries
  per range) and joins them. It keeps `sim/out/rec_<run>/chase_view.mp4` only if the sha256 matches the list (exit 5
  otherwise; nothing kept under that name). It skips any video already fetched whole.
- The whole fetch is bounded by 120 s plus the bytes at 0.5 MB/s (half the measured 1.03 MB/s).
- A start refused for capacity costs nothing: rounds run every 180 s, up to 20 rounds (an hour), then exit 4.
- A TERM to the main process (`systemctl stop` of its unit) reaches the round, whose trap kills every tunnel and stops
  the host. Each range worker outlives TERM until its tunnel is killed. No new round starts after TERM.
- Records go to `sim/fetch_chase/`: `fetch_chase.log`, `ranges.tsv`, and `fetch_chase.json`. `fetch_chase.json` stores
  each video's result, host start and stop, final status, and hourly cost.

For S1's 2.2 GB: about 37-43 min of ranges at 1.03 MB/s plus about 4 min of start and stop, EUR 1.3-1.5 at 1.887
EUR/h. Run it as the `s1` block below shows, in a user unit that never SIGKILLs its trap.

`fetch_chase.sh --role score <incoming dir>` fetches visualization videos the same way from the S-CORE host alone. It
fetches every `out/score_<run>/score_side/visualization/visualization.mkv` listed in `score/out/pack_excluded.tsv`. The
same rules apply: `TERMINATED` first, ranged reads, sha256 checks against the list, host stop in its trap, and 180 s
capacity retries. It reaches the S-CORE host as the session does (no IAP flag) and keeps its records in
`score/fetch_visualization/` (`fetch_visualization.log`, `ranges.tsv`, `fetch_visualization.json`). For S1, candidate
recording runs at about 0.5 MB/s across about 15 runs of 1.5-2.5 min each. That yields about 1 GB and takes about 20
min of ranges.

### The candidate: `--candidate pin|pr427`

The VisionPilot candidate (decision D4). `pin` (the default) is the S-CORE build's bundle `/opt/da-b2/bundle` and
changes no command. `pr427` is the variant build (`DA_CANDIDATE=pr427`, `score-build/build_score_bench.sh`). For it,
the session passes `DA_B2_BUNDLE=/opt/da-b2-pr427/bundle` to every S-CORE step through remote settings. That variable
is on the allow-list, but only `--candidate` sets it; `--remote-env DA_B2_BUNDLE=...` is refused. Each S-CORE start's
`SCORE_CONFIG` line lists `facts_diffs` (the source diffs hashed by the identity recorder). The session ends the run
before its go (exit 5, `failed_step` `score_start_<run>`) if `pr427` omits patch 0004 or `pin` includes it. It also
ends the run if `facts_diffs` lacks any patch in the kit's series (`score-interface/series.sh list`: `pin` 0001-0003
and 0005; `pr427` 0001-0005). Thus, a bundle built from an older series never runs as this kit's candidate.
`session.json` `candidate` records the name and the bundle.

### The display capture of a window

A window's capture runs from `window_open` (after the app restart and the IVI clock) to `window_close`. The session
tracks the open window. If the session ends inside one, it runs `display_capture.sh stop` first, then stops the S-CORE
side. Next, it fetches host files, and only then stops the guests. This applies on aborts (no `run_end.json`, or a
failed S-CORE stop, world side, or recorder), signals, and the cost cap. So the recording gets its SIGINT and its pull,
and the app's records and `capture.json` are written before the guest host is packed. That stop is bounded by
`T_CAPTURE_END`, and in the exit trap by what the pre-stop phase leaves. Its step is `capture_down<n>_<w>`
(`guest.steps.out`).

A capture ending with `end: error` (no guest answer for `ALIVE_UNKNOWN_S`, or two early ends) exits 1. Before exiting,
it writes `capture.done`, its app records, and `capture.json`. The session logs `DISPLAY CAPTURE ERROR IN WINDOW <w>`,
still reads the window's receipts, and goes on to the next run. Any other bad end of the capture (no `capture.done`,
another code) still ends the session with exit 5.

`session.json` keeps each window's capture in `display_capture`: `end` (from `capture.done`), `capture_rc`, `closed_by`
(`window close`, or `session end` for the stop above) and `guest_files_kept`. For `p10-2`,
`p10_2.display_recording_complete` states whether the display recording is complete. It is true only if every recorded
run's capture ended `stop` at window close with rc 0 and nothing kept on the guest. Otherwise, `reason` names each
window and what failed. With `--without-guest-host` it is null (no display capture). Exit 0 alone never means the
recording is complete.

The session passes the capture two caps derived from its own bounds (`display capture caps:` in `session.log`).
`--wait-cap-s`, the stop's cap, fits `capture_stop`'s bound:

```text
T_CAPTURE_END                                                240 s
- rstep's start SSH call (its time-out)                       60 s
- the stop's own last poll and exit                            2 s
- one status poll's SSH call that read "running" (time-out)   60 s
- POLL_S                                                      20 s
= --wait-cap-s                                                98 s
```

`--max-s` is the longest healthy window with every inner step at its bound. An rstep counts its start SSH call (60 s),
its bound, POLL_S, one poll (60 s), and its tail call (60 s). An rwait or rwaitfile counts its bound, POLL_S, and one
poll; a touch counts its SSH bound. A step past its bound aborts the session, and the stop above then ends the capture.

```text
the go file (GO_SSH_S)                                        35 s
run_end.json (T_RUN 900 + 20 + 60)                           980 s
score_stop_<w> (60 + T_SCORE_START 900 + 20 + 60 + 60)      1100 s
the release file (its SSH bound)                              60 s
the world side's end (T_RELEASE 400 + 20 + 60)               480 s
the recorder's end (T_REC_END 200 + 20 + 60)                 280 s
capture_stop_<w>'s start SSH call                             60 s
= --max-s of a p10-2 window                                 2995 s

inject (60 + T_INJECT 1200 + 20 + 60 + 60)                  1400 s
capture_stop_inject's start SSH call                          60 s
= --max-s of the p10-3 window                               1460 s

an s1 window: a p10-2 window                                2995 s
+ the stop run's wait to the path stop (PATH_STOP_AFTER_S)     12 s
+ path_stop_<w> (60 + T_STEP 300 + 20 + 60 + 60)              500 s
+ the chase video's hash at its recorder's end (SSH bound)     120 s
= --max-s of an s1 window                                   3627 s
```

A typical p10-2 window lasts 70 to 230 s, so the capture reaches its `--max-s` only when steps run near their bounds.
At 2995 s the capture records up to 18 segments of 170 s; the guest space this needs is in recording/README.md
("The guest's space").

### The unit gate of `p10-3` (and of each recorded `p10-2` run)

By default (`remote/offer_check.sh unit`, `UNIT_SOURCE=app`), the gate waits for `DE4SDV_COLLISION_WARNING:
event=lifecycle ... phase=link link=SUBSCRIBED detail="<vm>"`. The IVI app writes that line after its continuous
discovery listener (`addListenerForServiceUnitChangeByName`) sees broker unit `de4sdv-driving-warning-request` and
subscribes. The app subscribes to that one unit only. It waits up to `UNIT_WAIT_S` (120 s), polling every 5 s, and logs
the bound, the source and both marks in its first line.

The last link line since the IVI mark decides, regardless of which poll reads it. `link=SUBSCRIBED` passes
(`UNIT_SUBSCRIBED <unit> source=app`). If a later `link=WAITING` or `link=UNAVAILABLE` appears, the link dropped, so
the gate keeps waiting. If no link line appears since the mark by the bound, the FAIL line also names the last link
line before the mark. A naming problem is logged once, at app start.

`link=UNAVAILABLE` never decides. The app logs it for every failed `initComms`, subscribe, or read, then retries after
5 s (`RETRY_DELAY_MS` in `WarningRequestSubscriber.java`). The gate counts those lines, names the last detail, and
keeps waiting for `link=SUBSCRIBED` up to the bound. `link=WAITING` keeps waiting too. Until 2026-11-19, the gate
failed at once on the first `UNAVAILABLE`. That changed before the `p10-3` rerun, because an initial subscribe that the
app retries would otherwise fail a paid run. The one `UNAVAILABLE` the app does not retry, a naming problem in its own
configuration, also fails only at the bound. A broker error line in the core log since the core mark that names 4df1 or
the unit still fails the gate (`BROKER_ERROR_RE`). `UNIT_SOURCE=core` (only through `--remote-env UNIT_SOURCE=core`)
keeps the earlier gate: a core log line naming the unit and matching `UNIT_REGISTERED_RE`, negations refused.

Why the app's line (T6 of the `p10-3` record of 2026-11-19, session `20261119T094924Z`)? At its default log level, the
SDV Core guest's broker logs no line naming the unit. The core log since the mark held 867 lines and none named
`de4sdv-driving-warning-request`, so the earlier gate could not pass whatever its pattern. The S-CORE-to-core leg
worked in that log. The core's `sdv_someip_stack_agent` logged `create_remote_client: 192.168.98.1:30511 reliable`,
`REGISTER EVENT(1221): [4df1.0001.8001:is_provider=false]`, and `SUBSCRIBE(1221): [4df1.0001.0001:8001:1]`. The S-CORE
host's someipd logged `REMOTE SUBSCRIBE(0000): [4df1.0001.0001] from 192.168.98.3:4190 reliable was accepted.`. The
core-to-IVI leg was never read: the IVI app's last line, before the S-CORE side was up, was `link=WAITING`. The app's
own link line is the readiness signal of that leg.

How to read the gate's files (`guest/out/unit_<w>/` in the session's evidence folder, fetched with the guest host):

- `unit_context.txt` is kept on pass and fail. It holds the core's `REGISTER EVENT` and `SUBSCRIBE` lines for 4df1
  (S-CORE-to-core leg) and the app's link lines (core-to-IVI leg). Both legs belong in the run's record.
- `core_logcat.txt`, `ivi_logcat.txt`, `app_link_lines.txt`, `broker_errors.txt`: the last poll's reads since the
  marks; `logcat_since.txt` and `ivi_logcat_since.txt` name the marks.
- `diag/` is written on any fail before the step exits, with line counts in the step's `DIAGNOSTICS` line:
  - `ivi_collision_warning_since_boot.txt`: every app line since IVI boot, including any `link=UNAVAILABLE` or restart
    before the mark.
  - `ivi_sdv_service_manager_broker_mesh.txt`: the IVI's `SdvServiceManager`, `SomeIpBroker`, and mesh lines.
  - `core_sdv_service_manager_since_mark.txt` and `core_someip_service.txt`: core service manager lines since the mark
    and core someip lines naming 4df1.
  - `net_core.txt` and `net_ivi.txt`: `ip -br addr`, `ip route`, `ip rule`, and addresses in each network namespace
    (including the `sd_mesh_ns` mesh address).
  - `ivi_logcat_since_boot.txt`: the full IVI buffer from which the IVI files above come.

Reading a fail:

- If `unit_context.txt` has no `REGISTER EVENT`/`SUBSCRIBE` for 4df1, the offer did not reach the core (multicast
  route, VXLAN, or someipd).
- If those lines appear while the app stays `WAITING`, the unit did not reach the IVI (inter-guest mesh, broker
  registration, or app discovery).
- `UNAVAILABLE` names the app's own failing call.

The core's `SdvServiceManagerServer` logged a reconnect loop to `instance3` (192.168.99.5:2000, `Unable to connect to
mesh`) about every 9 s in that session. Our two guests are dev-mesh instance1 (SDV Core,
`androidboot.virt.address=3`) and instance2 (IVI, `sdv_ivi_instance2`, `androidboot.virt.address=4`, `sd_mesh`
192.168.99.4 in guest inventory). No third guest runs, so the `instance3` loop alone says nothing about the IVI. That
log does not show whether the core's mesh link to instance2 was up (no line names instance2 after the mark). At the
next fail, the IVI's mesh lines and both guests' namespace addresses in `diag/` answer that question.

Rules the script enforces (from the brief and the INC-DRIVING-001 bench):

- The simulator host starts first. Every host (all three are Spot) must still read `RUNNING` 30 s after start. A
  reclaimed start includes one accepted with rc 0 that already reads `TERMINATED` on the first status read. The session
  retries reclaimed starts in rounds (45 s pauses, 30 min deadline) before starting the next host. A host found stopped
  while the session waits for its SSH ends the session as preempted (exit 3). A capacity refusal is retried; a quota or
  other error ends the session.
- One GPU per project: the session refuses to start when another GPU VM runs in a project it starts a GPU VM in.
- A VM found running before the session is not adopted: the session refuses.
- The guest host starts only with `--owner-ok-guest-host`.
- Every VM is registered for the stop before its start call. The EXIT trap stops the GPU hosts first, then stops the
  guests with `GUEST_STOP_CMD` (`remote/guest_stop.sh`, `cvd stop` per group). It does not use `smoke_boot.sh`, whose
  image records have been stale since 2026-11-17. The trap checks that no `crosvm` remains, retries once, and only then
  stops the guest host. Guests that do not stop keep their host running: the session says `GUEST HOST LEFT RUNNING` and
  exits 11. It waits for `TERMINATED` and lists the VMs of both projects at the end. Nothing is created or deleted.
- Only the main session shell runs the exit cleanup. A signal to the process group must not let a child
  stop the hosts or overwrite `session.json` while the main shell collects the records.
  In a hand fetch, only the shell that starts the host can stop it. A range worker cannot.
- The exit trap ignores INT, TERM, and HUP while it runs. A second Ctrl-C, a hangup, or the watchdog's TERM never cuts
  it before the guest host stop and `session.json`. A failed status read of the guest host is read again; only a
  stopped host (`TERMINATED`, `STOPPING`, `SUSPENDED`) counts as "no guests". Any other status, one still unknown
  included, gets the guests' stop, and the host stops only after the session's own `crosvm` count read 0.
- One exception keeps an unreachable guest host from billing unarmed (S1). It applies only if the session sent no guest
  step (no `guest_up`, no guest launched) and SSH fails in the trap. In that case, the trap retries SSH for up to
  `GUEST_NOSSH_S` (180 s). If SSH still fails, it stops the host without a `crosvm` count and logs `GUEST HOST STOPPED
  WITHOUT A CROSVM COUNT`. This rests on one assumption: **nothing on the guest host's image starts Cuttlefish at
  boot**, so no guest runs before the session starts one. Every session checks that assumption: `guest_up` counts
  `crosvm` before launch and logs `crosvm processes on the guest host before guest_up: <n>`. `session.json` stores
  `crosvm_before_guest_up` (`S1 VOID: ...` if a guest was running, `unknown` if the count failed). Once a guest step
  was sent, an unknown count keeps the host running, as above.
- If a failure occurs after the S-CORE side starts, the session stops the S-CORE side first (`ENTRY_SCORE_STOP`,
  `score_stop_on_failure`), then fetches. That stop is the S-CORE side's only collector. Failures include a failed
  step, a wait time-out, a signal, or the cap. On a signal or the cap, the trap fetches every unfetched host before
  stopping it. Each fetch allows 120 s to pack, then up to 300 s for scp copy (or IAP ranges within the remaining 420 s
  slot). The trap's pre-stop phase covers ending the running step, stopping an open capture, stopping the S-CORE side,
  ending the world side, and running fetches. It is bounded at `PRESTOP_S`, the kind's pre-stop budget (below). Any
  host unfetched within that budget stops unfetched (`not_fetched`); its files stay on disk. A GPU host with nothing
  left to collect or fetch (no kit, or already fetched) stops first when the trap begins. A fetch the signal
  interrupted is not tried again and is named in `not_fetched`. An S-CORE stop exiting 7 (`stop_score_side.sh`: stopped
  and collected, something had to be killed) is no failure. `session.log` notes it, and `session.json` records every
  stop per run (`score_stops`: `step`, `rc`, `stop_killed`). In `p10-2`, if another run remains, an exit-7 stop ends
  the session after the current run (exit 5). Otherwise the next run would start from a suspect state while every VM
  bills. Exit 8 (collection failed) fails the session. `session.json` records what ended the session in `ended_by`
  (`steps`, `step <name>`, `signal <SIG>`, `cap`, `fetch`, or exit and message). It also lists fetched and unfetched
  hosts in `fetched` and `not_fetched`.
- Every step runs detached on its host (`remote/host_step.sh start`) and is polled by SSH calls of at most 60 s
  (`status`, then `tail`). A dropped connection costs one poll, not the step. A step reads `running` while any process
  of its process group lives, its leader gone or not. At a step's time-out, the session sends TERM to the step on its
  host and waits 6 polls before failing. On a signal or the cap during a step, the exit trap does the same before
  stopping the S-CORE side or any VM. Thus, the trap's guest stop never races a still-running guest launch. If a guest
  step stays alive after TERM, the guest host stays running (`GUEST HOST LEFT RUNNING`, exit 11) regardless of the
  `crosvm` count. Only the S-CORE side's stop after a failure (`score_stop_on_failure`) runs in the foreground of one
  call (bounded in the trap).
- A failed poll checks the host's status. If the host is stopped (Spot preemption), the session ends at once with exit
  3 (`not_fetched`, `ended_by` `host lost: <role> (<status>)`). That host is not fetched; the other hosts are collected
  and fetched as after any failure.
- **The host watch.** A host can be lost while none of its steps is polled. In 20261119T203947Z, the S-CORE host was
  preempted during guest steps. A guest step failed 87 s later on the missing offer; stop and fetch SSHed to the
  stopped VM without naming the loss. Every `HOST_WATCH_S` (30 s), a loop beside the cost watchdog checks the VMs this
  session started via one 25 s `instances list` per project. It checks each VM only after its preemption check passes
  and stops once the trap writes `.trap_stopping`. A VM that reads anything but `RUNNING` ends the session by TERM
  ("HOST LOST ... in the host watch" in `session.log`). The trap then sends that lost host no SSH, no stop step, and no
  fetch. It still ends the running step, stops the S-CORE side, ends the world side, and fetches every remaining
  unfetched host. In that case, a healthy host whose fetch that TERM cut is fetched again in its slot before its stop.
  The log notes: "the fetch from <vm> was cut by the host watch's TERM for the loss of <role>". The trap then stops
  every VM and exits 3 with `ended_by` `host lost: <role> (<status>)`, or the loss already named. The watch skips a
  role the session has already named lost (`host_lost` writes `.lost_known` first). Thus, it never ends the session
  again for a loss already being handled. This addresses R1 of the closure check of 1bfbd6b4: L4 preemption during G4's
  fetch previously cut G4's fetch for good.
- Every stop path that SSHes to a role host checks VM state if SSH fails (rc 255, or any copy failure). Those paths are
  `score_down`, fetch pack and copy, `step_down`, world release, and capture stop. A VM that is not `RUNNING` is a lost
  host as above, never "fetch ... failed or changed (remote '', local '')". A step that failed while a host was already
  gone stays `failed_step`. If GCP's preemption operation is older than the step's failure, `ended_by` names the host
  loss with exit 3. Otherwise, `ended_by` names the failed step with exit 5. The operation's timestamp errs late (in
  20261119T203947Z, 44 s after power-off). A step failing in that gap still reads as the end.
- `session.json` `hosts_lost.<role>` holds `status`, `detected_at`, `detected_by` (`host watch`, a poll, or the failed
  SSH), and `preempted_at`. `preempted_at` is the newest `compute.instances.preempted` operation since session start
  (`gcloud compute operations list`, UTC). It is null if GCP lists none or a signal cut the read. The row is written
  first, and `preempted_at` fills in after the read. The session's filter, run once by hand against the main project on
  2026-11-20, listed the S-CORE host's preemption of 20261119T203947Z as `2026-11-19T13:01:03.560-08:00`
  (21:01:03.560Z). `not_fetched` names a lost host as "`<role>`: records on its disk under ~/da-kit/`<id>`/out (fetch
  owed)", and the kind's report line names the loss. Fetch those records by hand before judging any run they cover.
  After a signal or the cap, `exit_code` and `ended_by` stay the signal's or the cap's. A host found lost in the trap
  is in `hosts_lost` and `not_fetched`: read those two first.
- Every remote call whose output the session reads writes to a file first, never through a pipe or command
  substitution. Thus, a signal or the cap ends the session at once, not after a 20-minute fetch copy.
- A watchdog writes `cost.log` every 30 s and ends the session at the cap. It computes an upper bound from each start
  call using hourly prices in `hosts.env`. Each VM also gets a safety-net power-off (`remote/safety_net.sh`) if the
  lead host loses the session. It fires at the cap plus the kind's pre-stop budget (below) plus 10 min from arming. On
  GPU hosts, a transient system timer runs `systemctl poweroff` (not `shutdown -h +N`, whose last 5 minutes lock out
  logins). On the guest host, the timer runs `GUEST_STOP_CMD` first and powers off only when no `crosvm` remains (lead
  answer B13.3). The arming lists its timer (`systemctl list-timers`, logged); a host whose timer is not listed ends
  the session (exit 4) before any step.
- Every internal IP comes from gcloud at run time (`networkInterfaces[0].networkIP`) and goes into `session.json`; none
  is configured. Committed defaults in `hosts.env` are dry-run placeholders (`bench-*`). Real runs source an untracked
  operator-local override at `~/.config/de4sdv/da-hosts.env` (or `$DA_HOSTS_LOCAL_ENV` / environment variables) and
  refuse to start if placeholders remain. `SIM_SSH_IAP=1` (the default in `hosts.env`) sends every ssh and scp to the
  simulator host with `--tunnel-through-iap`; `SIM_SSH_IAP=0` is the direct path. The CARLA port check from the S-CORE
  host stays in every `p10-2`, and every `p10-1` has its port test of tcp 2000-2002.
- SELinux: the SDV Core guest runs as it boots (Enforcing). A `p10-3` session runs with `--permissive-ivi` from its
  start (lead decision of 2026-11-19). On these images, B12's Enforcing run failed the IVI app's Gateway lookup
  (`ISdvGateway/default not declared`), so an Enforcing `p10-3` only wastes a session. That option sets only the IVI
  guest permissive, never the SDV Core guest. Every result of the session is conditional on a permissive IVI, recorded
  in `session.json` as `conditional_on_permissive_ivi`. `getenforce` of both guests is recorded per run: at the
  bring-up (`guest_identity.txt`) and at every window (`app_restart_<window>.txt`). Before each app restart,
  `remote/app_restart.sh` checks both guests' modes. SDV Core must read Enforcing, and IVI must read Permissive with
  `--permissive-ivi` (or Enforcing without it). Any other reading fails the step before the window. A session without
  `--permissive-ivi` (both guests Enforcing) stays the default only for a later re-test on new images.
- `remote/ivi_clock.sh` sets the IVI clock just before each window and writes its JSON under `LC_ALL=C`. The clock must
  then sit within `CLOCK_MAX_OFFSET_S` (0.1 s) of the guest host's; an ineffective set fails the step.
- Before any VM starts, the session builds the kit from the bench folder at `HEAD` (or on disk with
  `--kit-from-worktree`). It verifies that every required entry point is present and executable. Each host's upload is
  checked by its sha256.
- In each run of `p10-2` the go file must follow the S-CORE side's start within `GO_LIMIT_S` (380 s, under the
  candidate's 420 s ready time-out). That clock starts before the start step's SSH call, because the candidate's
  time-out runs from process start inside that step. The remaining 40 s cover the go's SSH call (IAP to the G4, at most
  `GO_SSH_S`, 35 s). A later go is refused, and the run is marked invalid in the log. The session sends TERM to the
  world side, stops and collects the S-CORE side, and exits 5. Every adb call of the guest entries has a time-out
  (`ADB_TO_S`, 30 s).
- `--cap-eur` must be a positive number (exit 2 otherwise). Each session id is used once. The session refuses an id
  matching any folder (`incoming_<id>` or archived `..._<id>` after rule 15's rename) or any `session.json` under the
  evidence root. It also refuses a host already holding `~/da-kit/<id>` (exit 4, before any step).
- Evidence goes into a new `incoming_<session id>/` (refused if it exists). It holds `session.log`, `commands.log`
  (every gcloud, ssh, and scp call), `cost.log`, `session.json`, `kit.tgz`, and per-host `<role>/out/` step logs and
  statuses. A fetched folder whose `session_id` is not this session's fails the session.

Exit codes: 0 done; 2 refused before any start; 3 no capacity, or a host lost (preempted) before any step failed
(`hosts_lost`). 4 SSH or upload failed; 5 a step failed; 6 start refused; 9 dry run refused; 10 cost cap. 12 a p10-1
check FAILed (every step ran, the world was released, both hosts fetched; `p10_1.fail` names the checks). 11 a VM left
running, replacing every other code: the guest host with its guests, or a VM not `TERMINATED` after its stop. That stop
is retried every minute during the 5-minute poll. 129, 130, and 143 indicate signals. `session.json` records the code 11
replaced (`exit_code_without_left_running`), each started VM's final status (`vm_status_after`), and `left_running`.
The session's last line names any VMs left running.

## Command lines for the lead

Rules behind every block, from the second review of the session runner (S3, S4):

- Run from a detached worktree pinned to the integration commit under test: the kit is `git archive HEAD` of it.
- Start every session, the dry runs too, from a clean environment (`env -i`). Exported shell variables (`UNIT_WAIT_S`,
  `B12_DIR`, `ADB`, `ENTRY_*`, `GUEST_STOP_CMD`, `DA_T_*`) never reach the session. Pass any per-session remote entry
  setting only through `--remote-env NAME=VALUE`.
- Run the session in a user unit that never SIGKILLs its exit trap: `SendSIGHUP=no`, `KillMode=mixed`, and
  `TimeoutStopSec=infinity`. The trap needs far longer than systemd's default 90 s stop time-out. Its pre-stop phase covers the
  running step's TERM and end, open capture stop, S-CORE stop, world end, and fetches. That phase is bounded at 26 to
  38 min per kind ("The exit trap's pre-stop budget" below). After it come the guests' stop (up to 2 x 5 min) and stop
  polls (5 min per VM). Do not use `nohup ... &` (the lead's terminal tool refuses it, and a tool-tracked background
  job dies with the agent). Also do not use plain `systemd-run --user` or `timeout -k`.
- End a session early only with SIGTERM to its main process. **Never `kill -9` a session**, and never use a launcher
  that SIGKILLs at a stop time-out. A SIGKILL skips the trap, leaves VMs running, and writes no `session.json`.
- Linger is on for the lead's user (`loginctl show-user "$USER" -p Linger` gives `Linger=yes`), so the unit outlives the
  lead's login.
- Launch from a host whose `date` is GNU coreutils (the lead host's is 8.32). The session prints milliseconds with
  `date +%3N` in commands.log and `preempted_at`. It also uses `%3N` in the two timestamps compared to order a step
  failure against a host loss. uutils coreutils' `date` 0.10.0 prints `%3N` without the fraction's leading zeros
  (.094 s as ".940"), and so does CI's ubuntu-26.04 image. On those hosts, such a timestamp reads up to almost one
  second late. A failure and a loss in the same second can then sort in the wrong order. The next bench change takes
  these times without `%3N`.

Once, before the first real session, populate `~/.config/de4sdv/da-hosts.env` (`chmod 600`) with your local
`GCLOUD_CONFIGURATION` and `SIM_*`, `SCORE_*`, and `GUEST_*` VM, project, and zone settings. Then verify read-only that
the real gcloud works from a clean environment:

```bash
env -i HOME="$HOME" PATH=/usr/bin:/bin bash -c '. ~/.config/de4sdv/da-hosts.env && ~/google-cloud-sdk/bin/gcloud --configuration="$GCLOUD_CONFIGURATION" config list'
```

### `p10-1` (the simulator host and the S-CORE host)

```bash
# one detached worktree at the integration commit under test
C=FULL_SHA_OF_THE_COMMIT_UNDER_TEST      # replace: the integration commit under test
git -C "$HOME/de4sdv-worktrees/da-integration" worktree add --detach "$HOME/de4sdv-worktrees/p10-$C" "$C"
cd $HOME/de4sdv-worktrees/p10-$C || exit 1
S=implementation/driver-assistance-bench/session
# a dry run first, with the tests' fake gcloud (the fake's state in its own folder)
D=$HOME/.hermes/cache/scratch/b13-dry-$(date -u +%H%M%S); mkdir -p "$D"
env -i HOME="$HOME" USER="$USER" PATH=/usr/bin:/bin FAKE_DIR="$D" DA_GCLOUD="$PWD/$S/tests/fake_gcloud.py" \
  bash $S/da_session.sh --kind p10-1 --dry-run --evidence-root "$D/ev"; echo "dry run rc=$?"   # expect 0
# the session: a user unit that never SIGKILLs the trap, a clean environment, its own output file
SID=$(date -u +%Y%m%dT%H%M%SZ)
systemd-run --user --unit=da-session-$SID --collect --working-directory="$PWD" \
  -p KillMode=mixed -p TimeoutStopSec=infinity -p SendSIGHUP=no \
  -p StandardOutput=append:$HOME/p10-1-$SID.out -p StandardError=append:$HOME/p10-1-$SID.out \
  /usr/bin/env -i HOME="$HOME" USER="$USER" PATH=/usr/bin:/bin \
  /bin/bash $S/da_session.sh --kind p10-1 --session-id "$SID"
# follow:  tail -f ~/.hermes/outputs/inc-driving-002/phase10/sessions/incoming_$SID/session.log
# end it early, if ever: systemctl --user kill --kill-who=main -s TERM da-session-$SID   (never kill -9)
# done when: systemctl --user is-active da-session-$SID prints "inactive"; then read session.json:
#   exit_code (11 = a VM is left running: stop it by hand at once), p10_1.line, p10_1.passed
```

### `p10-3` (the S-CORE host and the protected guest host, IVI permissive)

```bash
C=FULL_SHA_OF_THE_COMMIT_UNDER_TEST      # replace: the same integration commit as for p10-1
cd $HOME/de4sdv-worktrees/p10-$C || exit 1   # the same pinned worktree as for p10-1
S=implementation/driver-assistance-bench/session
D=$HOME/.hermes/cache/scratch/b13-dry-$(date -u +%H%M%S); mkdir -p "$D"
env -i HOME="$HOME" USER="$USER" PATH=/usr/bin:/bin FAKE_DIR="$D" DA_GCLOUD="$PWD/$S/tests/fake_gcloud.py" \
  bash $S/da_session.sh --kind p10-3 --owner-ok-guest-host --permissive-ivi --dry-run --evidence-root "$D/ev"; echo "dry run rc=$?"
SID=$(date -u +%Y%m%dT%H%M%SZ)
systemd-run --user --unit=da-session-$SID --collect --working-directory="$PWD" \
  -p KillMode=mixed -p TimeoutStopSec=infinity -p SendSIGHUP=no \
  -p StandardOutput=append:$HOME/p10-3-$SID.out -p StandardError=append:$HOME/p10-3-$SID.out \
  /usr/bin/env -i HOME="$HOME" USER="$USER" PATH=/usr/bin:/bin \
  /bin/bash $S/da_session.sh --kind p10-3 --owner-ok-guest-host --permissive-ivi --session-id "$SID"
# every result is conditional on the permissive IVI (the lead's decision of 2026-11-19); getenforce is recorded per run
# a per-session setting only on purpose, as an option, e.g. after the kind:
#   --remote-env UNIT_WAIT_S=300   (the unit gate's bound; its step bound follows: UNIT_WAIT_S + 240 s;
#   --remote-env UNIT_SOURCE=core: the earlier core-log gate)
# end it early: systemctl --user kill --kill-who=main -s TERM da-session-$SID   (or systemctl --user stop; never kill -9;
#   the trap TERMs the running step first and waits for its end, a guest launch included, before any stop)
# after it: exit_code 11 or "GUEST HOST LEFT RUNNING" in session.log = the guest host bills; follow the log's line
# exit 0 alone is not a pass (it means the steps ran): read p10_3.passed and p10_3.reason in session.json
#   (app_record_receipts.inject > 0: receipt events since the window's app start), conditional_on_permissive_ivi (true), and step_ended_by_term after an early end
```

Once, during the first `p10-3` while the guest host ran (after `session.log` showed `kit ok`), the operator checked
assumption S1. That assumption backs stopping an unreachable guest host that received no guest step: nothing on the
guest host's image starts Cuttlefish at boot. On the guest host:

```bash
systemctl list-unit-files | grep -i -E 'cvd|cuttlefish'
```

The answer of session `20261119T094924Z` (2026-11-19):

```text
cuttlefish-host-resources.service      generated       -
cuttlefish-operator.service            generated       -
```

`generated` units are made at boot by systemd's SysV generator from the packages' `/etc/init.d` scripts. Upstream
sources at the installed tag (android-cuttlefish `v1.51.0`) are `base/debian/cuttlefish-base.cuttlefish-host-resources.init`
and `frontend/debian/cuttlefish-user.cuttlefish-operator.init`. `cuttlefish-host-resources` enables IP forwarding and
creates bridges `cvd-ebr` and `cvd-wbr`, tap devices, and their `dnsmasq`. `cuttlefish-operator` starts the WebRTC
signalling server (`/usr/lib/cuttlefish-common/bin/operator`). Neither script calls `cvd`, `launch_cvd`, `run_cvd` or
`crosvm`: they prepare host networking and the operator for a guest, and start none. So that check does not void S1,
but it comes from upstream sources rather than files installed on the guest host. Moreover, a unit list cannot show
every way a guest could start. Every session therefore counts `crosvm` before `guest_up` (above). If a guest was
already running, `session.log` records `S1 VOID`. In that case, tell the lead before the next session and do not rely
on stopping without a count. An `enabled` unit that runs `cvd` voids the assumption the same way.

### `p10-2` (all three hosts)

A `p10-2` session runs with `--permissive-ivi` from its start (lead decision of 2026-11-19, as for `p10-3`). Its unit
gate and `app_restart` wait for the IVI app's `phase=link link=SUBSCRIBED` line. Under Enforcing on these images, the
app's Gateway lookup fails (SELinux, above). Every result of the session is conditional on a permissive IVI.
`session.json` records `conditional_on_permissive_ivi` (also in its `p10_2` report), and every write-up must state that
condition.

A `p10-2` session also runs with `--camcal settings` (lead decision of 2026-11-19, owner informed).
`camera_calibration.py make-h --source settings` (`H_settings`) computes the road-plane homography `H.yaml` from the
simulated camera's known pose and lens in upstream's layout. Upstream's `find_homography_C_matrix.py` derives
`homography_C_matrix.yaml` from it, matching upstream's build (VisionPilot/CMakeLists.txt:49-53 at 014e0e7a).

- Why: CARLA 1.0's `apply_texture` sets only material parameters named BaseColor, Difuse, Normal, Emissive, or ORMH
  (CarlaGameModeBase.cpp:505-548 at 14ac3b1a50). The engine plane material holding the boards
  (`/Engine/BasicShapes/Plane`) has none of those parameters. On the real G4, the boards render flat grey and
  upstream's calc_front_camera_homography.py finds 0 boards. The default source would therefore end the session at
  camera-capture.
- What is checked: four full-contrast boards rendered at the bench camera's real G4 pose. Upstream's procedure agrees
  with this `H.yaml` to 0.30 % of the distance at 10-60 m. The bench tolerance is 2 %
  (`test_gate_settings_h_yaml_agrees_with_upstreams_procedure_on_full_contrast_boards_at_the_g4_pose`).
- What is lost: upstream's procedure is not exercised on a real frame, and the session has no real-frame
  cross-check. `session.json` records `camera_calibration_source` `settings` with its reason and
  `camera_calibration_cross_check` "not run: no board rendered" (also in its `p10_2` report).
- camera-capture still runs and keeps its frame as evidence. Its board pre-check is recorded
  (`camera_capture_precheck`) and does not end the session. With the default source (`--camcal checkerboard`)
  nothing changes: a failing frame ends the session at camera-capture.
- The source comes only from the flag, never from a fallback. If make-h's record names another source, the session ends
  at `make_h`.
- `gapCameraImageAndGeometry` stays open. The settings homography is only as accurate as the camera settings read back
  by the world side, and no real frame confirms it.

```bash
C=FULL_SHA_OF_THE_COMMIT_UNDER_TEST      # replace: the integration commit under test
# --permissive-ivi: every result of the session is conditional on a permissive IVI (the lead's decision of 2026-11-19)
# --camcal settings: H.yaml from the simulated camera's settings and pose, not from a board frame (the boards render
# flat grey: CarlaGameModeBase.cpp:505-548 at 14ac3b1a50); no real-frame cross-check; gapCameraImageAndGeometry open
cd $HOME/de4sdv-worktrees/p10-$C || exit 1
S=implementation/driver-assistance-bench/session
# the dry run needs the VisionPilot clone at the pin (VP_CLONE, default ~/de4sdv-upstream/vision_pilot); make-h is
# the tests' stand-in there (the fake's capture files are no images); the session itself checks CV_PY's OpenCV
D=$HOME/.hermes/cache/scratch/b13-dry-$(date -u +%H%M%S); mkdir -p "$D"
env -i HOME="$HOME" USER="$USER" PATH=/usr/bin:/bin FAKE_DIR="$D" DA_GCLOUD="$PWD/$S/tests/fake_gcloud.py" \
  DA_MAKE_H="$PWD/$S/tests/stubs/make_h.sh" \
  bash $S/da_session.sh --kind p10-2 --owner-ok-guest-host --permissive-ivi --camcal settings --dry-run --evidence-root "$D/ev"; echo "dry run rc=$?"
SID=$(date -u +%Y%m%dT%H%M%SZ)
systemd-run --user --unit=da-session-$SID --collect --working-directory="$PWD" \
  -p KillMode=mixed -p TimeoutStopSec=infinity -p SendSIGHUP=no \
  -p StandardOutput=append:$HOME/p10-2-$SID.out -p StandardError=append:$HOME/p10-2-$SID.out \
  /usr/bin/env -i HOME="$HOME" USER="$USER" PATH=/usr/bin:/bin \
  /bin/bash $S/da_session.sh --kind p10-2 --owner-ok-guest-host --permissive-ivi --camcal settings --session-id "$SID"
# end it early: systemctl --user kill --kill-who=main -s TERM da-session-$SID   (never kill -9)
```

Then compose the video from the fetched files (see `../recording/README.md`).

### `s1` (all three hosts, the judged runs)

An `s1` session runs like `p10-2`, using `--permissive-ivi` and `--camcal settings` (decisions of 2026-11-19). It adds
`--ackermann-gains v1` (owner decision D-S1-2 of 2026-11-21 for the judged runs) and `--candidate pin` unless the lead
names `pr427`. Its run list is the committed `s1_runs.tsv`; its cap is EUR 8.00 (`CAP_EUR_S1`). After it, the chase
videos are fetched with the simulator host alone.

The judged runs use an on-demand L4 (owner decision D-S1-3 of 2026-11-21). Before the session, switch the S-CORE host's
provisioning model to on-demand while it is TERMINATED. Both `s1` lines set `SCORE_EUR_H=0.806`, the on-demand rate for
g2-standard-8 in europe-west4. `hosts.env`'s 0.483 is the Spot rate, which would undercount the cost watchdog by about
EUR 0.32 per hour (closure review of 44a4be29, J8). The rehearsal runs on Spot and gives none.

A run whose go would come more than `GO_LIMIT_S` (380 s) after its S-CORE start ends the whole session. The session
logs `INVALID RUN <run>` and exits 5 with `failed_step` `world_<run>`; the runs not yet done need a new session. Step
bounds between S-CORE start and go exceed 380 s, while p10-2 attempt 3 needed 155-160 s. Thus, the 380 s limit, not the
step bounds, decides (closure review of 44a4be29, J6).

```bash
C=FULL_SHA_OF_THE_COMMIT_UNDER_TEST      # replace: the integration commit under test
# --permissive-ivi, --camcal settings: as for p10-2 (the lead's decisions of 2026-11-19); every result is conditional
# on a permissive IVI. --candidate pin is the default; --candidate pr427 runs the second candidate's bundle
# --ackermann-gains v1: the owner's decision D-S1-2 of 2026-11-21 (the v1 gains for the judged runs)
# SCORE_EUR_H=0.806: the on-demand L4 of D-S1-3 (hosts.env's 0.483 is the Spot rate)
cd $HOME/de4sdv-worktrees/p10-$C || exit 1
S=implementation/driver-assistance-bench/session
D=$HOME/.hermes/cache/scratch/b13-dry-$(date -u +%H%M%S); mkdir -p "$D"
env -i HOME="$HOME" USER="$USER" PATH=/usr/bin:/bin FAKE_DIR="$D" DA_GCLOUD="$PWD/$S/tests/fake_gcloud.py" \
  DA_MAKE_H="$PWD/$S/tests/stubs/make_h.sh" SCORE_EUR_H=0.806 \
  bash $S/da_session.sh --kind s1 --owner-ok-guest-host --permissive-ivi --camcal settings --ackermann-gains v1 --dry-run --evidence-root "$D/ev"; echo "dry run rc=$?"
SID=$(date -u +%Y%m%dT%H%M%SZ)
systemd-run --user --unit=da-session-$SID --collect --working-directory="$PWD" \
  -p KillMode=mixed -p TimeoutStopSec=infinity -p SendSIGHUP=no \
  -p StandardOutput=append:$HOME/s1-$SID.out -p StandardError=append:$HOME/s1-$SID.out \
  /usr/bin/env -i HOME="$HOME" USER="$USER" PATH=/usr/bin:/bin SCORE_EUR_H=0.806 \
  /bin/bash $S/da_session.sh --kind s1 --owner-ok-guest-host --permissive-ivi --camcal settings --ackermann-gains v1 --session-id "$SID"
# end it early: systemctl --user kill --kill-who=main -s TERM da-session-$SID   (never kill -9)
# after it, once session.json is written and da-session-$SID is inactive: the chase videos, the simulator host alone
# (it refuses unless that host reads TERMINATED; its own unit, so its trap that stops the host is never SIGKILLed)
systemd-run --user --unit=da-chase-$SID --collect --working-directory="$PWD" \
  -p KillMode=mixed -p TimeoutStopSec=infinity -p SendSIGHUP=no \
  -p StandardOutput=append:$HOME/s1-chase-$SID.out -p StandardError=append:$HOME/s1-chase-$SID.out \
  /usr/bin/env -i HOME="$HOME" USER="$USER" PATH=/usr/bin:/bin \
  /bin/bash $S/fetch_chase.sh "$HOME/.hermes/outputs/inc-driving-002/phase10/sessions/incoming_$SID"
# then read sim/fetch_chase/fetch_chase.json: result ok, vm_status_after TERMINATED
# then the candidate's visualization videos, the S-CORE host alone, once da-chase-$SID is inactive (SCORE_EUR_H=0.806:
# the same on-demand L4, which fetch_visualization.json records):
systemd-run --user --unit=da-vis-$SID --collect --working-directory="$PWD" \
  -p KillMode=mixed -p TimeoutStopSec=infinity -p SendSIGHUP=no \
  -p StandardOutput=append:$HOME/s1-vis-$SID.out -p StandardError=append:$HOME/s1-vis-$SID.out \
  /usr/bin/env -i HOME="$HOME" USER="$USER" PATH=/usr/bin:/bin SCORE_EUR_H=0.806 \
  /bin/bash $S/fetch_chase.sh --role score "$HOME/.hermes/outputs/inc-driving-002/phase10/sessions/incoming_$SID"
# then read score/fetch_visualization/fetch_visualization.json: result ok, vm_status_after TERMINATED
```

### `s1` rehearsal (a short run list, not evidence)

A rehearsal runs `s1` on its own run list via `--rehearsal --runs <tsv>` in `s1_runs.tsv` format (lead decision of
2026-11-20). The block below runs one run and the stop run on the simulator host and the S-CORE host only. A rehearsal
is no evidence: `session.log` says `rehearsal: not evidence`, and `session.json` holds `rehearsal: true` and `runList`
(`path`, `sha256` of the file). Unless `--cap-eur` is set, its cap is EUR 2.00 (`CAP_EUR_S1_REHEARSAL`, about 50 min of
both hosts). The block below passes EUR 2.50 (about 63 min of both hosts), as named in the rehearsal decision (closure
review of 44a4be29, J3). `--runs` without `--rehearsal` is refused before any VM starts (exit 2), as `DA_S1_RUNS` is in
a real session. The SEQUENCE is that of `s1` for the listed runs (`tests/test_session_s1_int.py` pins the one below).

`--ackermann-gains default|v1` (lead decision of 2026-11-20, for every simulator-host kind) passes `DA_ACKERMANN_GAINS`
to `warmup`, `calibrate`, and `world_<run>`. `session.json` records it at top level and in `score_runs.<run>`. The
default is `default`; any other value is refused (exit 2). The owner chose `v1` for the judged runs (D-S1-2,
2026-11-21). Every `s1` line here therefore passes it, including the rehearsal, which runs as S1 does
(`tests/test_s1_readme_lines.py`).

```bash
C=FULL_SHA_OF_THE_COMMIT_UNDER_TEST      # replace: the integration commit under test
cd $HOME/de4sdv-worktrees/p10-$C || exit 1
S=implementation/driver-assistance-bench/session
# the rehearsal's run list, committed beside s1_runs.tsv: SC-DRIVING-012@20 r1, then stop further
R="$PWD/$S/s1_rehearsal_runs.tsv"
D=$HOME/.hermes/cache/scratch/b13-dry-$(date -u +%H%M%S); mkdir -p "$D"
env -i HOME="$HOME" USER="$USER" PATH=/usr/bin:/bin FAKE_DIR="$D" DA_GCLOUD="$PWD/$S/tests/fake_gcloud.py" \
  DA_MAKE_H="$PWD/$S/tests/stubs/make_h.sh" \
  bash $S/da_session.sh --kind s1 --without-guest-host --camcal settings --ackermann-gains v1 --cap-eur 2.50 --rehearsal --runs "$R" --dry-run --evidence-root "$D/ev"; echo "dry run rc=$?"
SID=$(date -u +%Y%m%dT%H%M%SZ)
systemd-run --user --unit=da-session-$SID --collect --working-directory="$PWD" \
  -p KillMode=mixed -p TimeoutStopSec=infinity -p SendSIGHUP=no \
  -p StandardOutput=append:$HOME/s1-rehearsal-$SID.out -p StandardError=append:$HOME/s1-rehearsal-$SID.out \
  /usr/bin/env -i HOME="$HOME" USER="$USER" PATH=/usr/bin:/bin \
  /bin/bash $S/da_session.sh --kind s1 --without-guest-host --camcal settings --ackermann-gains v1 --cap-eur 2.50 --rehearsal --runs "$R" --session-id "$SID"
# end it early: systemctl --user kill --kill-who=main -s TERM da-session-$SID   (never kill -9)
```

### The exit trap's pre-stop budget

On a signal or the cost cap, the exit trap runs these steps before any VM stops, each in a slot of its own bound. The
pre-stop phase (`PRESTOP_S`) is the sum of the slots of the kind's hosts (`pre-stop budget:` in `session.log`):

- Running step's end (300 s): TERM call (60 s) and `STEP_TERM_POLLS` waits of `POLL_S` (6 of 20 s). Add the last poll
  (60 s) and tail (60 s).
- Open window's capture stop (guest kinds, 300 s): `T_CAPTURE_END` (240 s), then its status poll (60 s).
- S-CORE side's stop: `TRAP_SCORE_S` (120 s).
- World side's end (simulator kinds, 300 s): release and TERM call (60 s), then 3 polls of 60 s and `POLL_S`.
- Each host's fetch (420 s per host): `TRAP_PACK_S` (120 s) to pack and `TRAP_SCP_S` (300 s) to copy.

| Kind | Pre-stop budget | Its parts (step, capture, score, world, fetch) |
|---|---|---|
| p10-1 | 1560 s | 300 + 0 + 120 + 300 + 2 x 420 |
| p10-3 | 1560 s | 300 + 300 + 120 + 0 + 2 x 420 |
| p10-2 with the guest host | 2280 s | 300 + 300 + 120 + 300 + 3 x 420 |
| p10-2 --without-guest-host | 1560 s | 300 + 0 + 120 + 300 + 2 x 420 |
| s1 with the guest host | 2280 s | 300 + 300 + 120 + 300 + 3 x 420 |
| s1 --without-guest-host | 1560 s | 300 + 0 + 120 + 300 + 2 x 420 |

`tests/test_session_dryrun.py` checks these sums against the script's defaults. It also pins a dry run where the capture
stop and S-CORE stop both hit their bounds. Even then, the guest host is still fetched before stopping guests. The cost
watchdog still ends the session at the cap. Each VM's safety net fires at the cap plus the kind's budget plus 10 min
from arming, so it never cuts the phase. At its bounds, the phase costs past the cap about EUR 1.03 in p10-1
(2.37 EUR/h) and EUR 0.33 in p10-3 (0.754 EUR/h). It costs about EUR 1.67 in p10-2 (2.641 EUR/h) and EUR 1.03 in p10-2
without the guest host. That is the phase alone. The worst case past the cap adds the watchdog's 30 s and GPU host stops
until TERMINATED (about 1 to 2 min). It also adds guest stop: up to 2 x (300 + 60) s on the guest host (0.271 EUR/h).
Total worst-case overrun is about EUR 1.1 (p10-1), EUR 0.4 (p10-3), EUR 1.8 (p10-2), and EUR 1.1 (p10-2 without guest
host).

One limit remains open (R5 of the closure check of 7befc3c1). A slot can overrun, reducing the last fetch (the guest
host's). A failed poll's status read (`TRAP_GC_TO_S`, 30 s) and a sleep after the last poll run past their slot's end.
With every call hanging to its bound, the closure check's scaled harness cut the guest host's fetch by about a quarter.
At full scale, that is 110 s of 420 s. With healthy SSH, the overrun is only the last sleep (about 22 s). The phase
still ends at its bound, and a host whose slot is gone is recorded as not fetched.

### The evidence fetch

At session end and in the exit trap, each host packs `~/da-kit/<id>/out` with `host_step.sh pack`. That command prints
the pack's sha256 and byte size (`<sha256> <bytes>`). The session then copies `out.tgz` into `incoming_<id>/<role>/`,
compares the sha256 with the host's and unpacks it.

- **A host reached through IAP** (the simulator host, `SIM_SSH_IAP=1`) is read as ranges. In session 20261120T092051Z,
  the simulator host's pack held two chase videos (305,986,299 B). Its single `gcloud compute scp --tunnel-through-iap`
  ran at about 150-175 KB/s and hit its 1200 s bound at about 208 MB. The session then ended exit 5 by `fetch`. The
  lead then read that file as 37 ranges of 8 MiB over 8 parallel IAP tunnels. It finished in 4 min 57 s (about
  1.03 MB/s) with matching sha256. The session now does the same:
  - The session splits the pack into `FETCH_RANGE_MIB` MiB ranges (default 8) and reads `FETCH_PARALLEL` at a time
    (default 8). Both come from `hosts.env`, must be whole numbers of at least 1, and appear in `session.json`.
  - Each range runs `gcloud compute ssh --tunnel-through-iap --ssh-flag=-T --command "dd if=$HOME/da-kit/<id>/out.tgz
    bs=1M skip=<k> count=<n> status=none"`. `dd` streams to the tunnel, writes nothing on the host, and `-T` stops a
    pty from altering bytes.
  - Each range gets up to 3 tries, each size-checked against the range's exact length (the last range is short). Each
    try is bounded by `FETCH_TRY_BASE_S` (30 s) plus twice the range at its tunnel's share of the planning rate. For 8
    MiB over 8 tunnels, that bound is 165 s (the lead's slowest range took 87 s).
  - The ranges are joined in order, and the joined file's sha256 must equal the host's.
  - Every try writes a row to `<role>/fetch_ranges.tsv`: `range`, `try`, `start_s`, `end_s` (Unix seconds), `bytes`,
    `want`, and `result`. `result` is `ok`, `short`, `rc 124` (try cut at bound), or `size <n>`.
- **The whole fetch is bounded by the pack's size:** `FETCH_BASE_S` (60 s) plus the size at 1 MB/s (`FETCH_PLAN_BPS`,
  near the lead's 1.03 MB/s). The bound never exceeds one host's pre-stop fetch budget (`TRAP_PACK_S` + `TRAP_SCP_S`,
  420 s). In the exit trap, the bound is also cut to the slot time remaining after packing, and `session.log` logs that
  cut. `session.log` gives the bound before the first range (`fetch of <vm> by ranges: out.tgz <bytes> B ..., bound <s>
  s (...)`). Past the bound no new try starts and the fetch fails.
- **A pack over the budget is a fetch owed.** A pack needing over 420 s at that rate (above about 360 MB) is not read
  at all. For reference, S1's 15 chase videos (about 2.2 GB) would need 2260 s, so `s1` excludes them and packs about
  50 MB. The session logs `... needs <s> s ..., more than the bound 420 s ...: not read by the session`. It leaves
  `~/da-kit/<id>/out.tgz` on the host and exits 5 (`ended_by` `fetch`) after fetching the other hosts. `not_fetched`
  names it as "`sim: ~/da-kit/<id>/out.tgz sha256 <sha256> <bytes> B (fetch owed)`", and `fetch.sim` holds the
  `sha256`, `bytes` and `result` `skipped: ...`. If a ranged fetch fails on a `RUNNING` host, completed ranges stay in
  `sim/.ranges` beside a `pack` file (sha256, bytes, range MiB). `not_fetched` names it the same way and appends "`;
  <k> of <n> ranges whole in sim/.ranges`". Then follow "A fetch owed" below.
- **A host reached by direct SSH** (S-CORE or guest host) keeps its single `gcloud compute scp`. That copy is bounded
  at 1200 s (300 s in the exit trap).
- Every failure path reads the VM's state (`lost_check`). This covers a failed pack SSH, missing sha256/size output, a
  range failing 3 tries, or a fetch past its bound. If the host is not `RUNNING`, it is a lost host (`host_lost`, exit
  3, `hosts_lost.<role>.detected_by` `ranges: fetch`), never a failed fetch. On a `RUNNING` host, the fetch fails
  (`fetch from <vm> failed: <the range and its last result>`, exit 5, `ended_by` `fetch`).
- If a signal or the cap hits during ranged reads, the fetch's TERM handler ends every tunnel. As with scp, the fetch
  is not tried again. The one exception is the host watch's TERM for another host's loss. In that case, the trap
  resumes the cut fetch in its slot ("The host watch" above).
- `session.json` `fetch.<role>` records each host's last fetch: `method` (`ranges` or `scp`), `bytes`, `sha256` (the
  host's), `bound_s`, and `result`. `result` is `ok`, `host lost`, `failed: ...`, or `failed or changed ...`. For
  ranged fetches, it also records `ranges`, `tries`, `seconds`, `parallel`, `range_mib`, and `ranges_file`.

### A fetch owed

A pack that the session did not bring home stays on the simulator host's disk. This includes an owed pack
(`not_fetched` "`sim: ~/da-kit/<id>/out.tgz sha256 ... (fetch owed...)`") or a fetch cut by a signal. Fetch it by hand
after the session, before any run whose records it holds is judged, with the G4 alone:

1. Wait until the session's unit is inactive (`systemctl --user is-active da-session-<id>`).
2. If a signal cut the fetch, read the pack's sha256 and bytes on the host first.
   Then pass `FETCH_OWED_SHA` and `FETCH_OWED_BYTES` to the command below.
3. Run `fetch_owed.sh` on the lead host against `incoming_<id>`.
4. Confirm `after: TERMINATED` on the last line, then check `sim/fetch_owed.json` and `sim/fetch_owed_ranges.tsv`.

What `fetch_owed.sh` does:

- It refuses unless the G4 reads `TERMINATED` and no `da-session-*` unit is loaded.
- It starts the G4, retrying every 3 min for up to 1 h on `ZONE_RESOURCE_POOL_EXHAUSTED` or a stockout.
- It reads the pack as ranges over `FETCH_PARALLEL` IAP tunnels using `dd` (writing nothing on the host), with 3
  size-checked tries per range.
- It keeps whole ranges left in `sim/.ranges` when their `pack` file names the same sha256.
- It joins the ranges in order, verifies the sha256 against `fetch.sim.sha256` in `session.json`, unpacks into `sim/`,
  and checks the session id. A fetch cut by a signal has no sha256 in `session.json`, so `FETCH_OWED_SHA` and
  `FETCH_OWED_BYTES` supply it instead.
- Its EXIT trap stops the G4 and reads `TERMINATED` back. `sim/fetch_owed.json` records `result` `ok`, ranges kept and
  read, and seconds.

```bash
SID=THE_SESSION_ID                       # replace: the session whose pack is owed
C=FULL_SHA_OF_THE_COMMIT_UNDER_TEST      # replace: that session's commit (its detached worktree, as above)
bash "$HOME/de4sdv-worktrees/p10-$C/implementation/driver-assistance-bench/session/fetch_owed.sh" \
  ~/.hermes/outputs/inc-driving-002/phase10/sessions/incoming_$SID
```

Cost (G4 at 1.887 EUR/h, about 1.03 MB/s over 8 tunnels): S1's 2.2 GB takes about 37 min (about EUR 1.3). That includes
35 min of ranges plus start and stop. A two-run pack (306 MB) takes about 9 min (about EUR 0.3). This follows
`sessions/incoming_20261120T092051Z/sim-lead-fetch/fetch_g4_ranges.sh`, which read attempt 3's pack the same way.

### Which hand fetch when: `fetch_owed.sh` and `fetch_chase.sh`

Both use the simulator host alone after the session and stop it in their EXIT trap. Each refuses while the host is not
`TERMINATED` or a `da-session-*` unit is active. Therefore, run them one after the other, never together:

- Run `fetch_owed.sh` only when `session.json` `not_fetched` names the simulator host's pack as a fetch owed (above).
  It fetches `out.tgz`, without which no run of the session is judged.
- Run `fetch_chase.sh` after every `p10-2` and `s1` session whose `sim/out/pack_excluded.tsv` lists chase videos: it
  brings the videos the pack leaves out.
- Run `fetch_chase.sh --role score` after every `p10-2` and `s1` session whose `score/out/pack_excluded.tsv` lists
  visualization videos. It uses the S-CORE host alone under the same rules. From the bench folder, run
  `bash session/fetch_chase.sh --role score <incoming dir>` (the `s1` block above runs it in its own unit).
- If both are owed, run `fetch_owed.sh` first. The videos' list (`pack_excluded.tsv`) lives inside the owed pack, so
  `fetch_chase.sh` has nothing to read before it. `session.log` then names both commands in that order (`the simulator
  host's pack is owed ... first ... fetch_owed.sh ..., then ... fetch_chase.sh`).

## Durations and costs

Expected lengths are PLAN's for each probe; prices from `hosts.env` (Spot, europe-west4, disks not counted).

| Kind | Hosts and EUR/h | Expected | Expected cost | Default cap (time at the cap) |
|---|---|---|---|---|
| `p10-1` | G4 1.887 + L4 0.483 | About 45 min estimated from starts, uploads, CARLA start, warm-up, 10 min check, fetch, and stops. Try 4 (SID 20261119T160111Z) took about 23 min and at most EUR 0.89. | about EUR 1.80 | EUR 3.50 (1.5 h), approved by the owner on 2026-11-19 |
| `p10-3` | L4 0.483 + guest host 0.271 | about 3 h | about EUR 2.26 | EUR 3.50 (4.6 h) |
| `p10-2` | G4 1.887 + L4 0.483 + guest host 0.271 | about 1.5 h | about EUR 3.96 | EUR 6.00 (2.3 h) |
| `s1` | G4 1.887 + L4 0.806 (on-demand, D-S1-3) + guest host 0.271 | About 2.0 h: 22 min to first run, plus 14 runs of 5.5-6 min (about 82 min). Add about 7 min for the stop run (42 s cap) and about 6 min for fetch and stops. | about EUR 5.90 (about EUR 5.30 with the L4 on Spot) | EUR 8.00 (2.7 h) |
| `fetch_chase.sh --role score` after `s1` | L4 0.806 (on-demand, as in the `s1` it follows) | about 20 min of ranges for about 1 GB of visualization videos, plus about 4 min of start and stop | about EUR 0.32 | none: bounded as the chase fetch |
| `fetch_chase.sh` after `s1` | G4 1.887 | 37-43 min of ranges for about 2.2 GB at 1.03 MB/s, plus about 4 min of start and stop | EUR 1.3-1.5 | none: bounded by 120 s plus the bytes at 0.5 MB/s, its safety net 15 min after that |

The `s1` figures come from the S1 build plan (section 4), based on 20261120T092051Z. In attempt 3, wrapper-to-first-run
took 22 min (including 5 min of capacity rounds and 5.3 min of calibrate). One 30 s drive cycle took 5.4-5.6 min; an S1
run drives 25-60 s.

Fixed session overheads: each start takes 1-3 min, or more when Spot capacity is short. SSH and kit upload take about
2 min per host. Guest bring-up takes 10-15 min, the fetch 5-7 min, and stops 1-2 min. The simulator host's pack
transfers by ranges through IAP at about 1 MB/s (at most 420 s, the bound). Two runs' chase videos (306 MB) took about
5 min. The pack now excludes every chase video (`pack_excluded.tsv`, fetched later by `fetch_chase.sh`). An `s1` pack
therefore holds no chase video and takes about one minute. The S-CORE host and guest host then transfer by scp (seconds
to a few minutes each, at most 1200 s each). Attempt 3 at the old head fetched for 21.5 min (09:58:29Z to 10:20:03Z).
The fetch runs inside the cap, because the cost watchdog counts every host from start call to now (`cost_now`). The
`session.log` preflight line says: "the cap of <EUR> is <s> s of all of them, the fetch at the end included". If the
cap fires during fetch, the fetch stops and the trap does not retry it. Each kind's cap therefore covers its runs plus
fetch, including `s1`'s 6 min for fetch and stops.

## Entry-point contracts

Each entry is a path relative to the bench folder (`entrypoints.env`, overridable from the environment). The session
runs each entry detached via `remote/host_step.sh start` from the bench folder. It sets `DA_OUT`, `DA_SESSION_ID`, and
`DA_BENCH`. The first argument is the step's output folder; everything the entry writes there is fetched. Exit 0 means
the step succeeded; any other status ends the session (the VMs stop).

| Variable | Host | Arguments | Owner | Contract |
|---|---|---|---|---|
| `ENTRY_SCORE_P10_1` | S-CORE | `<out>`; env `DA_P10_1_CARLA_HOST` (`p10-1`: the simulator host's address, set by the session) | S-CORE build lane | Runs the build check, clip replay, and late subscriber, writing verdicts to `<out>`. Starts after the world's go so its full start finds a ticking world. |
| `ENTRY_SCORE_START` | S-CORE | `<out> <carla_host or none>`; env `DA_CAMERA_CALIBRATION_DIR` and `DA_SPEED_LIMIT` (`p10-2`, `s1`); `DA_B2_BUNDLE` (every S-CORE entry, `--candidate pr427`) | Launch Manager lane | Starts Launch Manager and its processes (identity recorder first). Before the identity record, copies `H.yaml` and `homography_C_matrix.yaml` from `DA_CAMERA_CALIBRATION_DIR` into the candidate working directory. Stages `speed_limit` from `DA_SPEED_LIMIT` and prints one `SCORE_CONFIG` line once up. Then prints `SCORE_PLATFORM` and `SCORE_GPU` JSON lines (`score_platform_record.py`: bundle facts and `nvidia-smi`; unread values are `{"absent": <reason>}`). Returns 0 once running without waiting for a camera image; the world holds tick 1 until the go file. Called once per run with its own `<out>`; someipd offers 0x4df1. |
| `ENTRY_SCORE_INJECT` | S-CORE | `<out>` | warning-app lane | `p10-3`: publishes test warning requests on the candidate's mw::com event; returns when done |
| `ENTRY_SCORE_STOP` | S-CORE | `<out>` (the start's) | Launch Manager lane | Ends processes with SIGTERM (finishing the candidate's `.rrd` and visualization file) and collects their files. In mode full, moves visualization recording to `<out>/score_side/visualization/` and writes `<out>/visualization_recording.json`. The world still ticks meanwhile. |
| `ENTRY_SIM_SETUP` | simulator | `<out>` | this lane: `remote/sim_setup.sh` | Brings CARLA up on port 2000, runs NVENC test, and checks free disk. Verifies `WORLD_MAP` (`world-side/scripts/common.sh`) in `get_available_maps()`, or fails naming the AdditionalMaps pack (`world-side/README.md`, "The maps pack"). |
| `ENTRY_SIM_WARMUP` | simulator | `<out>`; env `DA_ACKERMANN_GAINS` (`default` or `v1`, the session's `--ackermann-gains`) | `../world-side/scripts/warmup.sh` | the survey, the session's road in `world_start.json`, the warm-up pass with every camera (hero role `hero`, moved by pose) |
| `ENTRY_SIM_CALIBRATE` | simulator | `<out> <checkerboard or settings>` (the session's `--camcal`); env `DA_ACKERMANN_GAINS` | `../world-side/scripts/calibrate.sh` | ASM-DRIVING-005 and the camera capture, role `de4sdv_calibration`, no candidate; required for `p10-2` |
| `ENTRY_SIM_RUN` | simulator | `<out> <scenario> <setting>`; env `DA_ACKERMANN_GAINS` | `../world-side/scripts/run_scenario.sh` | Runs one detached scenario with the go/release handshake (`../world-side/README.md`) and writes records to `<out>/simulator/`. Runs `SC-DRIVING-012 20kmh` or `ASM-DRIVING-006 20kmh`, or each `s1_runs.tsv` row (`S1_STOP_SCENARIO S1_STOP_SETTING` for stop). In `p10-1`, runs `P10_1_SCENARIO` `P10_1_SETTING` with `RELEASE_WAIT_S` above the check's bound. |
| `ENTRY_SCORE_PATH_STOP` | S-CORE | `<out>` (the step's own folder, `path_stop_<run>`) | score-side lane: `../score-path/scripts/path_stop.sh` | Runs at go + 12 s in `s1`'s stop run and activates Launch Manager run target `path_stopped`. Prints `{"runTarget":"path_stopped","stopInstantRealNs":<int>,"stopInstantMonoNs":<int>,"rc":<int>}` (shared contract 3). Exits 0 with `rc` 0 when the target is active. |
| `ENTRY_SCORE_DISK` | S-CORE | `<out> <need_bytes> <need_stage_bytes>` | this lane: `../score-path/scripts/disk_check.sh` | First step of `p10-2`; in `s1`, runs before each S-CORE start (`disk_check_<run>`, one run's need in both args). Exits 0 if `<out>` has `<need_bytes>` free (and separate stage has `<need_stage_bytes>`), else 9 ("DISK SPACE SHORT"). Prints one `DISK_CHECK` line, writes `<out>/disk_check.json`, and deletes nothing. |
| `ENTRY_SIM_RECORD` | simulator | `--out <dir>` | this lane: `../recording/chase_recorder.py` | Starts before warm-up and each recorded run, then ends on its own. Writes `<dir>/listening` once it records existing heroes. The session waits (bounded) for that file before starting warm-up or a recorded run's world. |
| `ENTRY_GUEST_UP` | guest | `<out>` | this lane: `remote/guest_up.sh` | Creates both guests fresh (`launch_two_vms.sh down`, `up`) and boots them. Records `getenforce` and runs `setenforce 0` on IVI only when `IVI_PERMISSIVE=1`. Prints one `GUEST_IMAGE <sdv_core\|ivi> serial= product= build_id= fingerprint= vbmeta_digest=` line per guest in tail (`unread` if unanswered). |
| `ENTRY_GUEST_PREPARE` | guest | `<out>` | this lane: `remote/guest_prepare.sh` | Runs the guest build script's `install` (ACLs, APK, IVI reboot) and `verify` unchanged as its second caller. Uses one `B12_DIR` per session (`$AB/b12-session-<id>`), with no `LOGS`, `IDENT`, or `WORK`. Required because fresh guests start empty. |
| `ENTRY_GUEST_APP_RESTART` | guest | `<out> <window>` | this lane: `remote/app_restart.sh` | Runs `am start -S -W -n $APP_COMPONENT` before each window and logs APK sha256 plus both guests' `getenforce`. Exits 1 if either guest's SELinux mode mismatches the session mark. Also exits 1 if the new process logs no final `link=SUBSCRIBED` since the IVI mark within `APP_SUBSCRIBE_WAIT_S`. |
| `ENTRY_GUEST_OFFER_CHECK` | guest | `route\|mark\|neigh <out>`, `unit <out> <mark>`, `receipts <capture> <restart record>` | this lane: `remote/offer_check.sh` | Sets the SD multicast route to `cvd-ebr` (`route`) and flushes both guests' neighbour caches after VXLAN (`neigh`). Marks each guest's own clock before each S-CORE start (`mark`). For `unit`, verifies the IVI app's last link line since mark is `link=SUBSCRIBED` (`link=UNAVAILABLE` counted, never decisive). Fails on any 4df1 broker error in the core log since its mark. Keeps context lines and writes `diag/` on fail (`UNIT_SOURCE=core` uses `UNIT_REGISTERED_RE` and `UNIT_NEGATION_RE`). Counts app-record receipt events since the window's app start (`receipts`). |
| `ENTRY_GUEST_CLOCK` | guest | `set <out>` | this lane: `remote/ivi_clock.sh` | IVI clock set from the guest host's, offset and bound recorded; exit 1 when the offset left is above `CLOCK_MAX_OFFSET_S` (0.1 s) |
| `ENTRY_GUEST_CAPTURE` | guest | `start <out> --max-s <s>`, `stop <out> --wait-cap-s <s>` | this lane: `../recording/display_capture.sh` | the display capture |
| `ENTRY_VXLAN` | guest, S-CORE | `guest-host\|host-half add <peer ip>` | this lane: `remote/cross_vm_guest_bridge.sh` | the VXLAN segment, the S-CORE host at 192.168.98.1 (INC-DRIVING-001's script, unchanged) |

Per-session settings of remote entries: gcloud ssh does not carry the lead host's environment. The session passes
repeatable `--remote-env NAME=VALUE` settings to every step on that name's host as `env NAME=value` before the command.
It logs the names and records the values in `session.json` (`remote_env`). A name off the allow-list, a malformed or a
repeated option is refused (exit 2) before anything starts. Variables exported in the calling shell never reach a step.
The lead's shared terminal has previously exported other workers' `UNIT_WAIT_S` and `ADB`, and `UNIT_WAIT_S=0` would
immediately fail a paid `p10-3` unit check.

Allow-lists (`REMOTE_ENV_guest` and `REMOTE_ENV_score` in `da_session.sh`):

- Guest host (`remote/offer_check.sh`): `UNIT_SOURCE`, `UNIT_REGISTERED_RE`, `UNIT_NEGATION_RE`, `BROKER_ERROR_RE`,
  and `UNIT_WAIT_S`.
- Guest host (guest build script): `B12_DIR`, `VERIFY_WAIT_S`, `ADB_TIMEOUT_S`, and `UP_TIMEOUT_S`.
- Guest host (`remote/ivi_clock.sh` and `remote/app_restart.sh`): `CLOCK_READS`, `CLOCK_MAX_OFFSET_S`, `START_WAIT_S`,
  and `APP_SUBSCRIBE_WAIT_S`.
- S-CORE host: `GATEWAYD_RX_REGEX` and the `DA_P10_1_*` waits of `p10_1_check.sh` (excluding `DA_P10_1_CARLA_HOST`,
  which `p10-1` sets from its simulator host). `DA_B2_BUNDLE` is also on the list, set only by `--candidate pr427` and
  refused via `--remote-env`.

`UNIT_WAIT_S`, `START_WAIT_S`, and `APP_SUBSCRIBE_WAIT_S` must be whole seconds, and the step bounds follow them
(logged as `step bounds:`). The unit gate bound is `UNIT_WAIT_S + 240` s, and app restart is
`START_WAIT_S + APP_SUBSCRIBE_WAIT_S + 300` s. A changed guess after the first `p10-3` (the broker's line, say) is then
a session setting, not a commit. For dry runs, `hosts.env` and `entrypoints.env` names (`ENTRY_*`, `GUEST_STOP_CMD`,
VMs, caps) can still be overridden from the environment. Start every real session from `env -i`, as the command blocks
above do.

`GUEST_STOP_CMD` (default `remote/guest_stop.sh` in the kit) stops the guests. The session then counts `crosvm` on the
guest host itself and never stops the host while one remains.

The app's values come from the app (`APP_PACKAGE`, `APP_COMPONENT`: `../ivi-warning-app/app/AndroidManifest.xml`;
`APP_RECORD_PATHS`: `WarningRecord.java`'s `files/warning.jsonl` under `/data/user/@user@/<package>/`, the IVI's
current user read at the capture). The session passes them to the guest entries; a test checks them against the
manifest and the code.

## Tests

`tests/test_session_dryrun.py` runs the real script with `--dry-run` against `tests/fake_gcloud.py` (a stateful fake
that logs every call). It covers:

- Core flow: full step sequence per kind, start order, 30 s preemption check, reclaimed G4, capacity rounds, quota
  error, failed step, cost cap, and SIGTERM.
- Guest and host safety: guests stopped before their host, host kept running if guests do not stop, and guest host
  safety net. Also IAP on/off and gcloud IPs.
- Calibration and checks: calibration file on S-CORE before every start, foreign fetch, and printing every dry-run
  call.
- Refusals: no owner OK, running VM, another GPU VM, missing or non-executable entry, and no calibrate or prepare
  entry. Also missing pin in `VP_CLONE` and existing session folder.
- More refusals: real gcloud in dry run, dry-run knobs in real session, invalid session id alphabet, and `--remote-env`
  off allow-list.
- Second-review cases: signal or cap during a guest step (step TERM before guest stop), unreachable guest host, and SSH
  loss after a guest step. Also S-CORE stop exit 7 and 8.
- More second-review cases: go clock, bounded trap pre-stop phase and 30 s status reads, safety-net deadline, and the
  README launch lines.
- `p10-1` with simulator host: sequence, port test (each port logged; closed port stops before Launch Manager start),
  and `DA_P10_1_CARLA_HOST` from gcloud only. Also world hold above check bound and EUR 3.50 cap.
- `p10-2` attempt 2 (20261119T203947Z) cases: host watch for unpolled host loss (ends within interval, no SSH to lost
  host). The watch reads only started VMs until trap stops begin.
- More host-loss cases: step failed before or after loss, and host lost before or during final fetch. Also GCP
  preemption time (`compute operations list`, zone offset) and adapter attach (`adapter_attach.py` on real lines).

`tests/test_session_s1.py` covers kind `s1` and `fetch_chase.sh` against fake gcloud:

- `s1`: run list against the model's seven settings, `SEQUENCE`, per-start disk check, short disk before run k, run
  record, and scenario digest.
- More `s1`: stop run's path stop and JSON line, candidate option and staged facts, and packing without chase videos.
- `fetch_chase.sh`: refusing a non-`TERMINATED` host or active session unit, ranged reads, sha256 match and mismatch,
  and capacity rounds.

`tests/test_remote_scripts.py` runs the guest-host scripts and the safety net against fake `cvd`, `adb`, `pgrep`,
`sudo`, and `ip`. The stubs in `tests/stubs/` stand for the S-CORE side's entries (another lane's) and for `make-h` in
dry runs; they never run on a host.

What the dry runs cannot show, and the sessions must verify:

- Real SSH and scp paths (IAP included), their timings, and the gcloud output formats the fake imitates.
- VXLAN between the S-CORE host and guest host, and the CARLA port from S-CORE to simulator across the simulator VPC
  (brief R5, D5).
- The broker's log line for unit registration, S-CORE start returning before the first image, guest-host safety-net
  systemd timer, and real costs.
