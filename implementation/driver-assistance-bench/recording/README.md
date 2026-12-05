# Bench recording (INC-DRIVING-002)

Status: draft, not yet validated. Beyond the local tests below, the display capture recorded the window of p10-3 run 2
(SID 20261119T130414Z, 2026-11-19, `410293bb`). Both the chase-view recorder and display capture recorded every run
of p10-2 attempt 3 (SID 20261120T092051Z, 2026-11-20, `39a964a2`) and S1 (SID 20261121T014447Z, 2026-11-21,
`508649ba`). The display capture's results are conditional on a permissive IVI. The composition ran on two S1 runs,
`012_42_r1` and `013_30_r1`.

## The problem

The owner wants to see a run: what happens around the car in the simulator, and what the driver's display shows at
the same moment. Both must be real captures, never a rendered stand-in. A viewer must also be able to check that the
two sides belong to the same instant. Three scripts do this: one records the simulator's chase view, one captures the
IVI display with its clock, and one aligns them by clock.

| Script | Host | What it does |
|---|---|---|
| `chase_recorder.py` | simulator host | chase view B (x -10 m, z 5 m, 15 degrees down on the spring arm, own pitch +11.57) at 1920x1080. Records one image per 0.05 s step (20 fps of simulation time). Uses NVENC with libx264 as fallback; writes `chase_view.mp4`, `chase_view.mp4.frames.csv`, and `summary.json` |
| `display_capture.sh` | guest host | `adb screenrecord` of the IVI display in segments, each launch bracketed by two guest-clock reads. Records `screencap -d` per display, clock offset at start and end, `dumpsys media.audio_flinger`, window logcat, app timestamp record, and `capture.json` with sha256 |
| `compose_side_by_side.py` | lead host, after the session | the side-by-side 1920x1080 video with the visualization inset, the two clocks and one caption line; `manifest.json` and `timeline.csv` |

The chase camera stands for no sensor of the vehicle, as the phase 8 model's simulator server says. The candidate's
visualization comes from the DE4SDV visualization recorder on the S-CORE host. That recorder is an observer for the
bench's recording only; it is not the driver's display. The inset is composited after the run by the composer, and its
manifest says so.

## The chase recorder

It is INC-DRIVING-001's recorder v3 with the changes listed in its header: view B, full HD size, and one frame per
step. It adds the NVENC test and fallback, 120 s world wait, and 20 s ffmpeg grace. It also writes a frames CSV
(`video_index, carla_frame, sim_time_s, arrival_unix_s`). It lists the heroes on the server before its encoder
test and attaches to the first new hero. Because of that, a hero appearing during the test encode is still taken. It
exits 0 only if it attached and wrote frames; the session's lap rule reads that.

It judges whether the hero or its camera was deleted on the world's ticks only. `TickLiveness` reads each tick's
snapshot (`world.on_tick`, `snapshot.find(id)`), and an actor counts as deleted only when a tick after its first
appearance lacks it. Why: in a synchronous world that is not ticking, a client's actor list is the state of the last
tick. In p10-2 session 20261119T174606Z, run 1, the world side waited 156 s for the go without ticking. The recorder
spawned its camera (157) in that pause and missed it in `get_actors()`. It ended with 0 frames and "ego or camera
deleted by another client". On the real CARLA 1.0 server a client that connects in such a pause lists
no actor at all until the next tick (`outputs/inc-driving-002/phase10/chase-recorder-fix-20261119/FACTS.md`). The
pause can last up to the session's go limit (380 s). Nothing in the recorder times out in that pause, and `--max-s`
(1800 s) outlasts it with the run. A failed poll of the world's settings (a time-out during a long tick) is a
transient. Only `--poll-errors-max` (6) failed polls in a row end the recording ("the simulator did not answer N polls
in a row"). Its summary adds `liveness`, `gone` (the actor and the tick that lacked it), `ticks_seen`,
`camera_first_frame` and `poll_errors` to the earlier fields.

Run by the session (`--out` only); by hand: `/opt/sim20g4/venv/bin/python chase_recorder.py --out <dir>`.

## The display capture

`display_capture.sh start <dir>` (detached) and `display_capture.sh stop <dir>`. The guest clock is read with
`date +%s.%N` in the same guest shell right before and after the backgrounded `screenrecord`. Its output goes to
`/dev/null` so the call returns at once. `stop` sends SIGINT, so the file is finished. No segment starts after a stop.
When a stop arrives after a segment ended by time limit (detected at the poll), that segment reads `time-limit`.
The capture's `end` still reads `stop`. A recording that reaches its time limit between the poll and the SIGINT
says `time-limit` too. The signal reports whether it reached a live process (`kill -INT ... && echo sent`). The clock
offset to the guest host is measured with `../session/remote/ivi_clock.sh measure`. Cristian's method takes 15 reads;
the shortest round trip gives the offset and a bound of half of it.

### The gap at a segment boundary

`screenrecord` stops at 180 s, so the capture records in segments of 170 s (`SEGMENT_S`). Between two segments the
display is not recorded. A warning shown in that span is missing from the video, so the span is kept small and every
one is reported.

What the span holds now, from segment k's last frame to segment k+1's first frame:

- the end of segment k's file (the muxer's finish after its time limit);
- the detection: within `NEAR_END_S` (2 s) of the time limit, the capture polls every `FAST_POLL_S` (0.2 s) instead of
  every `POLL_S` (1 s). That adds at most 0.2 s plus one adb round trip;
- the next launch: one adb round trip. Its first guest clock read is also segment k's end read (`guest_end_s`), so
  no extra round trip is spent on that read;
- the encoder start of segment k+1 (about 0.2 s in INC-DRIVING-001, not yet measured on this guest).

So the expected span is about 0.2 s + 2 round trips + the encoder start + the file's finish, roughly 0.5 s on a local
adb link. Before background pulls, the boundary also held segment k's pull (about 170 MB, 17 s at 10 MB/s). That
older boundary also included a separate clock read and up to 1 s of poll (up to 18.5 s). The pull now runs in the
background while segment k+1 records (`pulls.jsonl`).

What the capture does around the recording of the cluster display:

- **The end of a segment.** The alive poll asks the guest `kill -0 <pid> && echo alive || echo ended <guest clock>`
  and reads adb's whole answer. A segment ends only on the guest's own `ended`. An empty or other answer (adb's
  `error: closed`, a time-out) is polled again. Once `ALIVE_UNKNOWN_S` (15 s) passes after the first unanswered poll,
  the capture ends with `end: error`. That timeout triggers at the end of the failing poll (at most `ALIVE_UNKNOWN_S`
  plus `POLL_TIMEOUT_S`). The capture then sends the recording SIGINT and polls up to 5 more times. It pulls the file
  only if the guest reports it ended (`no-answer` segment); otherwise it keeps it on the guest. The app's records and
  `capture.json` are still written, and the capture exits 1. The session records the error, reads the window's
  receipts and goes on (session/README.md, "The display capture of a window").
- **A recording that ends early.** Suppose the guest sees a recording end over `EARLY_S` (2 s) before its time limit
  without a stop (full `/data`, lost display, or encoder failure). The capture labels that segment `ended-early`. The
  second early end stops the capture with `end: error` instead of relaunching.
- **The pulls.** At most `MAX_PULLS` (2) pulls run at a time. A segment whose pull cannot start yet waits its turn and
  is still pulled before the end. A pull writes `seg_<k>.mp4.part` and renames it to `seg_<k>.mp4` only when it matches
  the guest's size. Its sha256 is taken then, so the end never re-reads a whole recording. The guest file is removed once
  the pull is complete. A failed or cut pull keeps the guest file and keeps the partial file as `seg_<k>.mp4.partial`.
  It names the guest file (`pull_failures`, `guest_dir_kept`) and says so in `capture.done`. The capture still exits 0,
  so the session still reads the app's records.
- **The guest's space.** The guest holds the active segment and every unpulled segment: two while pulls keep up (170 MB
  in 170 s, ~1 MB/s), more when slower. `df -k /data` is read at the start and again in every launch's own guest shell,
  after the second clock read (adding no bracket time). The capture warns when less than two segments' bound is free,
  and keeps each reading (`guest_data_free_kb`, start and per segment). At the start it compares free space with what
  `--max-s` can need (`guest_space` in `capture.json`): up to `ceil(max_s / SEGMENT_S)` segments of `BIT_RATE / 8 *
  SEGMENT_S` bytes. With background pulls, the guest holds the active segment and up to `MAX_PULLS` in pull while pulls
  keep up (3 segments, ~500 MB). If none were pulled, it would hold all segments (at p10-2 `--max-s` of 2995 s, 18
  segments, ~3 GB). When free space fits fewer than all (`fits <n> of the <m> segments`), the capture warns and relies
  on pulls during recording. The IVI guest's `/data` size is not in the guest-build records.
- **Every adb call is bounded** with `timeout --foreground`. The alive poll uses `POLL_TIMEOUT_S` (5 s), and each segment
  pull uses `PULL_TIMEOUT_S` (600 s). Other calls use `ADB_TIMEOUT_S` (10 s), and clock measurement uses
  `CLOCK_TIMEOUT_S` (30 s). After the last recording ended, the app's records are pulled first, before the end stills,
  the audio dump, the logcat and the clock.
- `capture.json` and `capture.done` are written, and the guest's folder removed, only after every pull ended.
  `capture.done` comes after `capture.json`. When `capture.json` cannot be written, the capture ends with `end: error`,
  and `capture.done` says so.
- **The clock reads of a launch** carry marks (`b=`, `pid=`, `a=`) and are taken only as numbers. Because of that, a
  stray line in the guest shell's answer (a linker warning) shifts nothing; non-numeric reads become null in JSON.

How to read the numbers: `capture.json` has one `boundaries` entry per boundary, on the guest clock:

- `unrecorded_min_s`: k+1's `guest_before_s` minus k's `guest_end_s`. Since the launch's first read is the end read,
  it is 0 for every segment but the last: the clock reads give no lower bound;
- `unrecorded_max_s` is null in `capture.json`. The capture reads no frame times, since probing every segment would make
  its end grow with the recording. `not_filled_here` and `unrecorded_max_where` say where it is computed:
  `compose_side_by_side.py` on the composing host. The composer computes it from packet times (no decode,
  `--probe-timeout-s` per file) into `manifest.json` `display.boundaries`. Segment k's first frame comes after its
  `guest_before_s`, and segment k+1's last frame comes before its `guest_end_s`. So (k+1's `guest_end_s` minus its
  packet span) minus (k's `guest_before_s` plus its packet span) bounds the span from above. A display that did not
  change near either end makes the bound larger, never smaller. Quote this figure as the gap at a boundary.

The composer lists every held display frame at a segment boundary in `manifest.json` (`display.held_spans`, kind
`segment boundary`), with its output frames and bounds. A boundary whose frame times overlap is included. Over those
frames, the IVI clock line reads "IVI display not recorded since ... (segment boundary)". An unpulled segment is left
out of the composition. The composer lists it as kind `segment not pulled`, from its launch to its end read.
`display.gap_free` is false when a boundary falls in the output or a segment was not pulled, and null otherwise. Holds
of at least `--held-span-min-s` (0.5 s) within a segment are listed too. Those holds come from an unchanged display or
an encoder stall, which frame times cannot tell apart. Never call a video gap-free.

The stop: `stop` waits `--wait-s` (60 s) for the capture's tail. That wait counts from the stop or from the last pull
progress (a finished pull, or a `.part` file that grew). It adds the bytes still to pull at `PULL_BPS` (10 MB/s, an
assumption because no sustained adb pull rate is recorded). So a growing pull is waited for up to the hard cap,
`--wait-cap-s` (95 s from the stop). When the cap is reached, the stop exits 1 and names the guest files still to pull.
Those files stay on the guest until they are pulled.

The cap fits the session's step bound. The session gives the stop `T_CAPTURE_END` (240 s), counted from before rstep's
start SSH call. It passes the cap left after the SSH calls and the poll:

```text
T_CAPTURE_END                                                240 s
- rstep's start SSH call (its time-out)                       60 s
- the stop's own last poll and exit                            2 s
- one status poll's SSH call that read "running" (time-out)   60 s
- POLL_S                                                      20 s
= --wait-cap-s                                                98 s
```

The session also passes `--max-s` from the longest window that ends well (2995 s for p10-2, 1460 s for p10-3;
session/README.md). The default of 95 s and 900 s hold only for a capture run by hand.

What the cap allows a 900 s capture: at a stop, the stopped segment (up to 170 MB at 8 Mbit/s) is still to pull. The
preceding segment must also be pulled when the stop occurs within one pull's time of a boundary. The tail's other
calls take a few seconds. So the stop ends within its cap when the sustained pull rate exceeds ~2 MB/s (one full
segment pending) or ~4 MB/s (two). Below that, the session's window close fails.

### Recovering a segment kept on the guest

A segment whose pull failed or was cut, or a `no-answer` segment, stays on the IVI guest. `capture.json`
(`pull_failures`, `guest_dir_kept`) and `capture.done` name it, as `/data/local/tmp/da_capture/seg_<k>.mp4`. Its
expected size is `guest_bytes` in `pulls.jsonl` (null for a `no-answer` segment: then compare with `stat` on the guest
before the pull). A part pulled so far is `seg_<k>.mp4.partial` beside it. Both files sit in
`~/da-kit/<session id>/out/capture_<w>/` on the guest host. They enter the session's evidence when the fetch runs after
the capture ends.

Deadline: the file stays on the guests' `/data` only until the next p10-2 or p10-3 session runs `guest_up.sh`.
(`launch_two_vms.sh down` removes the groups and their `/data`.) Recover it before that session:

1. Start the guest host, with the owner's OK.
2. Resume the IVI group (its name is in `cvd fleet`), with the settings of
   `implementation/score-broker-path-bench/scripts/bench_env.sh`: `cvd --group_name=<group> start --daemon
   --resume=true`. Never run `launch_two_vms.sh` or `guest_up.sh` before the pull: they re-create the guests.
3. Pull it: `adb -s 0.0.0.0:6522 pull /data/local/tmp/da_capture/seg_<k>.mp4 seg_<k>.mp4` (`IVI_ADB`).
4. Check size against `guest_bytes`; record sha256 (`sha256sum seg_<k>.mp4`), date, and session id beside the session's
   evidence.
5. Stop the guests (`cvd stop`, no crosvm left), then the host.

Each window of `p10-3 run 2`, `p10-2 attempt 3`, and `S1` recorded only one segment, so multi-segment guest behavior is
unobserved. A real multi-segment run on the IVI guest must still measure the adb round trip and encoder start (giving
real `unrecorded_max_s`). It must also show whether background pulls drop recording frames (comparing composer holds with
`pulls.jsonl`), the real pull rate, and `/data` free space. `p10-3`'s single short window shows none of these, because
it has no boundary.

Sound (brief R8): no route is known to capture the Cuttlefish guest's audio on the host, so no audio is recorded. The
capture keeps the audio route state and the app's own timestamp record (`APP_RECORD_PATHS`). Without that record, the
sound start is unmeasured, and the capture reports it so.

## The composition

```bash
R=<incoming_id>   # the session's evidence folder
python3 compose_side_by_side.py \
  --chase $R/sim/out/rec_run/chase_view.mp4 \
  --display-capture $R/guest/out/capture \
  --inset $R/score/out/score/<visualization video> \
  --out $R/video --caption "SC-DRIVING-012 at 20 km/h. Left: CARLA chase view, VisionPilot's visualization inset placed after the run. Right: the IVI display."
```

How each side is placed (all on UTC; details in the script's header):

- a chase frame at the real time of its tick: `--tick-times` from the world side when given, else its arrival at
  the recorder. Over a simulator stall, the last frame is held. With `--tick-times`, only frames inside the tick-time
  span are placed. The recorder keeps receiving frames after the world side's last tick (S1: 6 on `012_42_r1`, 18 on
  `013_30_r1`) at steps with no tick. Because of that, frames before the first tick and after the last are omitted and
  listed in `manifest.json` (`chase.left_out_outside_tick_span`, count and simulation times). A frame inside the span
  without a tick is refused.
- a display frame at t0 + pts on the IVI clock, where t0 is the post-launch guest clock read plus
  `--display-t0-correction-s`, shifted by the measured offset. Until `t0` correction is read from the app's displayed
  clock (INC-DRIVING-001's `ivi_t0_frames.py` method), the display may lead by up to 0.2 s.
- an inset frame: the newest visualization frame whose capture simulation time is at or before the chase frame's.
  The visualization recorder's `frames.csv` must carry that time (`--inset-time-column`, default `sim_time_s`); the
  composer refuses an inset without it.

On screen: the caption line, "simulation time <s>" under the chase view and "IVI clock <UTC>" under the display.
The raw files are only read: their sha256 are taken before and after and must be equal; the manifest lists them with
every offset used.

## Tests

- `tests/test_chase_recorder.py`: checks the spring-arm pitch rule against `math.atan2`, encoder choice, and recording
  with fake CARLA (`tests/fake_carla/`) and real ffmpeg. Verifies spawn pose and mount, ffprobe frame count, frames
  CSV, 20 fps label, named fallback, late-answering simulator, and non-answering simulator. Also tests world side's
  fake CARLA as a pausing synchronous world (`tests/paused_world.py`: 0.05 s, target, hero, 10 ticks, pause, run).
  That pause is no deletion (every run tick is recorded, hero taken by role). Verifies camera or hero deletion ends
  recording at that tick, while transient poll errors do not. Also verifies consecutive failed polls end recording,
  the default cap outlasts go wait, and `TickLiveness` works on stub snapshots.
- `tests/test_fake_world_last_tick.py`: checks the world side's fake with `actor_list_at_last_tick`. An actor spawned
  after the last tick is listed (by any client, including the spawning one) only after the next tick.
- `tests/test_display_capture.py`: uses a fake adb whose guest clock runs 0.25 s ahead. Verifies single-shell brackets,
  segments ended by time limit or SIGINT stop, and stops right after a time limit (at poll or during pull). Covers
  stills per display, file sha256s, measured offset within bound, and clock set bringing offset within bound. The test
  orders events via the fake (`FAKE_LIMIT_DIR`, `FAKE_HOLD_POLL`, `FAKE_HOLD_PULL`, `FAKE_HOLD_INT`), never by sleep.
  It also reruns the bracket with every adb call 0.25 s slower (`FAKE_CALL_DELAY_S`), as on a loaded host. Covers
  boundary cases: segment 2 starts during held pull 1; failed pull (`FAKE_PULL_FAIL`, half file) reports, keeps guest
  file, and leaves no final name. A SIGINT finding the recording ended says `time-limit`. Stop waits for a 6 s pull
  (`FAKE_PULL_DELAY_S`) and a growing 8 s pull (`FAKE_PULL_GROW`), gives up at cap, and names the guest file. Fast
  poll finds the end with `POLL_S` at 8 s. With last segment's pull held past stop, `capture.json` and `capture.done`
  follow with that file's sha256. With pull 1 held, segment 3 starts and stop reaches it. An adb
  writing after `alive` (`FAKE_ALIVE_TAIL_S`) does not end a live recording. One failed poll (`FAKE_POLL_FAIL`) ends
  nothing; unanswered polls end the capture as an error that still writes records. Recordings dying at once
  (`FAKE_DEAD_FROM`) are labeled `ended-early`, and the second ends the capture. With every pull held, only two run. A
  hung tail call (`FAKE_HANG`) costs neither app records nor stop. A 30 s ffprobe costs stop nothing, and no capture
  line runs ffprobe. Static checks verify every adb call has a bound and the stop's cap fits `T_CAPTURE_END`.
- `tests/test_compose_side_by_side.py`: tests flat-level synthetic ffmpeg videos. Verifies every output frame shows the
  computed source frame (including chase stalls), manifest digests, and refusals. Covers 1 s segment-boundary holds
  listed with output frames, not called gap-free, and IVI clock saying display not recorded; one segment makes no
  gap-free claim. Checks boundary upper bound from packet times against test probe and hung packet probes cut at bound.
  Also verifies overlapping frame times are listed and unpulled segments are omitted and listed.

In `p10-2 attempt 3` and `S1`, NVENC and the 20 Hz rules ran with view B on the G4. What remains unmeasured on the real
guests: screenrecord frame rate, `t0` from the app's clock, real adb clock bound, and any sound route (`p10-3`).
