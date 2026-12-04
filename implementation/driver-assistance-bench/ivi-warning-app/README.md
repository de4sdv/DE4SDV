# IVI warning presentation (INC-DRIVING-002, B10)

Status: draft, not yet validated. The app has run on the IVI guest, each time conditional on a permissive IVI. In p10-3
run 2 (SID 20261119T130414Z, 2026-11-19, `410293bb`) its record holds the receipt of 21 of 21 test requests. In p10-2
attempt 3 (SID 20261120T092051Z, 2026-11-20, `39a964a2`) and S1 (SID 20261121T014447Z, 2026-11-21, `508649ba`) its
record holds receipt events in every window.

## The problem

When the candidate's plan warns of a collision, the driver must see the warning on the display and
hear a sound. The model gives the AAOS SDV 0.2 s of wall-clock time from the request to each mode.
This app receives 0.1 s of that budget: from request receipt to the first displayed warning frame and
sound start. The app must also log those three moments so that phase 10 can measure them.

This folder is that app: `CollisionWarningPresentationApplication` of
`driver_assistance_physical_software_realization.sysml`, the end of the mapping
MAP-DRIVING-DA-WARNING-REQUEST (hop 8 of [`../ivi-warning/README.md`](../ivi-warning/README.md)). It
is not the AEBS visualization of the INC-AEBS-010 increment and sends nothing to the candidate.

## What it does

- Through SDV Gateway, it subscribes by name to `de4sdv-driving-warning-request`, published by SDV Core VM's
  SOME/IP broker (`com.android.sdv.someip` / `SomeIpBroker`). Its subject is `org.de4sdv.collisionwarning` /
  `CollisionWarningPresentation`. Every id comes from
  [`../interfaces/service_ids.json`](../interfaces/service_ids.json); the ACLs are those of
  [`../ivi-warning/interop/acl/`](../ivi-warning/interop/acl/). The message arrives typed
  (`de4sdv.driving.v1.CollisionWarningRequest`, REFLECTION at the broker).
- Each message goes through `WarningRequestReducer`. The model says that a request starts with the
  first event that is true after one that is false:

  | Verdict | Message | Effect |
  |---|---|---|
  | `START` | `requested` 1 after 0, or the app's first message | the warning on the display, the sound starts |
  | `HOLD` | `requested` 1 again | nothing shown again |
  | `CLEAR` | `requested` 0 while shown | the warning is taken off, the sound stops |
  | `IDLE` | `requested` 0 while nothing is shown | none |
  | `STALE` | `issue_time_sim_ms` not after the last accepted | refused, no change |
  | `MALFORMED` | `requested` not 0 or 1, or a slot that does not parse | refused, no change |

- On `START`, the subscriber thread calls `AudioTrack.play()` on a prepared static looped beep right after the
  read. The screen change goes to the front of the UI queue.

## The record

One JSONL line per event in `files/warning.jsonl` of the app, and the same line in logcat under
`DE4SDV_COLLISION_WARNING`. Every line has `t_mono_ns` (the IVI VM's `CLOCK_MONOTONIC`) and
`t_real_ns` (the IVI VM's real time, millisecond granularity). The file is appended to, never
truncated. Each activity start adds a `lifecycle` `start` line with its `pid`, so a recreated activity
or restart never cuts earlier window lines. One writer thread (`RecordWriter`) writes the lines. The
times are taken before hand-over, and no file write sits on the UI thread or in front of `play()`.

| Event | When | Use in the phase 10 probe |
|---|---|---|
| `receipt` | every message read, stamped at the read: `seq`, `requested`, `issue_time_sim_ms`, `verdict`, `request` | the end of the path share; `t_real_ns` against the publisher's send, with the clock bound |
| `display_drawn` | the first `onDraw` with the warning of a request | upper bound of the app's draw |
| `display_committed` | the frame-commit callback of that frame (submitted to the swap chain) | `since_receipt_ns` is the app's own display figure |
| `sound_play_called` | just before `AudioTrack.play()` | |
| `sound_head_moved` | the first 2 ms poll with the playback head past frame 0 | |
| `sound_timestamp` | the first `AudioTrack.getTimestamp()` past frame 0 and not before this request's `play()`: `presented_mono_ns`, `start_estimate_mono_ns` | the app's own sound figure, if the platform answers |
| `display_cleared`, `sound_stopped` | the request ended | |
| `lifecycle`, `status`, `error`, `drop`, `sound_*` | start, link, configuration, counts every 5 s, failures | |

Differences on one clock (`since_receipt_ns`) are safe to quote. The app computes no cross-host
latency. The guest clock free-runs, so the session sets it immediately before each window.

Two bounds of the receipt time go with the path-share evidence (R9, publisher send against `receipt`).
First, `t_real_ns` uses `currentTimeMillis` (1 ms resolution), so it can read up to 1 ms early.
Second, if gateway notification does not wake the subscriber first, a read can trail arrival by up to
the 10 ms `POLL_PERIOD_MS`. The path share measured to `receipt` is therefore an upper bound by up to
about 10 ms. Its `t_real_ns` also carries the 1 ms resolution on top of the clock bound.

## Build and install

[`scripts/stage_ivi_warning_app.sh`](scripts/stage_ivi_warning_app.sh) `check | stage | build |
install | start | verify | pull | unstage`. `build` copies `app/`, `contract/Android.bp`, the
[`../ivi-warning/contract/`](../ivi-warning/contract/) proto, and tree Gateway Java client sources to
`samples/de4sdv_collision_warning/`. It then builds `De4sdvCollisionWarningPresentation` and
`De4sdvCollisionWarningPresentationTests` for `sdv_ivi_cf-cp2a-userdebug` only. Another variant makes
the build system delete the IVI images. `install` pushes the subject grant, the broker object policy and
the APK into `/vendor/priv-app`, then reboots the IVI VM. Every push checks exit status and matches guest
copy sha256 against host file. After reboot, the guest APK's sha256 must match the built APK's. The
broker object policy follows the lead's decision 3 for B10 and B12. First, the script asks the guest
whether the file exists (`present` or `absent`; any other answer, failed read, or incomplete read stops
install). Next, it saves the guest's original as `object-policy.guest.<sha256>.textproto` in the run
directory without overwriting it. It appends our blocks only when neither our ACL name nor our `include`
line appears in the file. If both appear, it leaves the file unchanged; if only one appears, it refuses.
It reads the file back after the push, logging `object_policy_sha256_before`, `object_policy_sha256_after`,
and every appended line (also written to the identity file). Every adb call is bounded by
`ADB_TIMEOUT_S` (120 s). [`../guest-build/`](../guest-build/) runs these steps on the guest host.

Restart the app before each window (`start`, `am start -S`): issue times restart with every run,
and the reducer refuses times that are not newer.

## Tests

`tests/` runs in the `driver-assistance-bench (INC-DRIVING-002)` suite of
`tools/run_bench_unit_tests.py`:

- `test_app_jvm.py`: runs the 30 JVM tests of `app/tests/` using the host JDK and a JUnit stand-in. They
  cover edge, repeat, clear, stale, malformed, record format and writer, one mark per request, tone, and
  screen text. It also compiles every app source against compile-only Android, Gateway client, and protobuf
  stubs (`tests/jvm/stubs/`). Without a JDK (`DE4SDV_JDK`, `JAVA_HOME` or `javac` on `PATH`) these skip.
- `test_app_jvm.py` also runs `MainActivity` against recording stand-ins (`tests/jvm/harness/ActivityHarness.java`).
  The subscription requests no last-message fetch, a first `true` posts the UI update before `play()`, and
  `false` clears it without sound. The record appends a `start` line carrying the pid.
- `test_app_build_files.py`: the manifest package, the modules and their split, the proto module,
  and the ids in the code against `service_ids.json` and the ACLs.
- `test_stage_install.py`: runs `install` and `stage` against a fake adb (`tests/fakes/adb`), testing failed and
  corrupt pushes, APK sha256 checks, and wedged adb. It covers object-policy merge (install, merge, idempotent
  rerun, kept original, logged digests/blocks, failed read, unclear answer, partial merge) and the Gateway
  client source gate.

## Deviations and choices

- The model says when a request starts, not when the presentation ends. The app ends it with the
  request (`CLEAR` on `requested` 0). A lead or owner decision can change that.
- Before its first message the app holds no request, as after a false event, so a first `true`
  shows the warning.
- The subscription does not fetch the publication's last message: after the restart before a
  window it could be the `true` of an earlier run. The next plan's event follows within one
  simulation step.
- Staleness is judged by issue time only without an IVI clock age check. The warning stays shown if the stream
  stops while active.
- The sound: a 2000 Hz beep, 150 ms on and 100 ms off, `USAGE_ALARM`, transient focus requested
  after `play()`. The form of the sound is the bench's choice.

## What the local tests cannot show (and guest verification status)

Completed guest runs (`p10-3 run 2`, `p10-2 attempt 3`, and `S1`) used `--permissive-ivi`. Enforcing-IVI
target-runtime verification (`GAP-DRIVING-014`) and these checks remain open:

- that the app installs under `/vendor/priv-app` and `initComms` and discovery succeed. Enforcing SELinux mode
  remains open (completed runs needed a permissive IVI for the gateway lookup);
- that it subscribes once the broker publishes the unit, and reads each injected request;
- the times of the display and the sound against the receipt, and whether `getTimestamp()` answers
  for a static track on the Cuttlefish IVI. If the sound is not observable, report it as unmeasured;
- that the screen shows the warning on the display a recording captures.
