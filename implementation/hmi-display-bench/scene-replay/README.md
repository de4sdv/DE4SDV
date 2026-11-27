# Replay of the candidate's recorded perception (INC-HMI-001, slice 10b)

Status: draft, not yet validated. Step one of three: the format check.

## The problem

The first look draws scenes on a test host. Besides the scripted stand-in,
a second scene source is to come from the driving candidate's own Rerun
recordings of the driver-assistance increment's bench runs of 2026-11-19
(owner decision of 2026-11-27). Before any scene is made from them, it has
to be known what the recordings hold: which timelines, which entities,
which values. Nothing may be read into them that they do not give.

This folder holds, for now, `rerun_format_check.py`: it prints what a
recording holds, read with Rerun's own reader, and computes nothing of its
own beyond counts and ranges.

## Model elements

The model files named here lie in
`textual-notation-of-model/packages/features/hmi/`.

- gapHmiSceneContent (`hmi_display_framing.sysml:312-327`): what the
  candidate's scene gives, and that the panel's own estimates stay out.
- hmiSimulatorTruthOutOfScope (`hmi_display_framing.sysml:194-200`): no
  simulator record and no estimate of the display's own.
- hmiCandidateChangeOutOfScope (`hmi_display_framing.sysml:234-240`): the
  candidate and its files are only read.
- The scene's time is the capture time of the camera image of its result
  pass, in simulation time
  (`hmi_display_needs_requirements.sysml:393-395`).

## Use

Rerun's reader is a test-side tool (owner decision of 2026-11-27). It is
installed only in a venv of its own on the test host, never in the CI venv:

```bash
<rerun venv>/bin/python \
  implementation/hmi-display-bench/scene-replay/rerun_format_check.py \
  <file.rrd> [<file.rrd> ...]
```

It reads only the files named and prints one JSON report: the reader's
version; per file its size and SHA-256, the recording stores, every
timeline with its type and range, every entity with its archetypes,
components, rows and the number of `frame` values that have it, the first
three rows of each scalar entity, the range of the fused closest object's
distance, the detection labels and the number of frames with a detection.

## Tests

`tests/test_replay_format_check.py` makes a tiny recording with the same
SDK, with the entity paths and archetypes of the candidate's logger
(`tests/replay_testkit_recording.py`), and checks the report on it. The
tests run the reader through the interpreter that `DE4SDV_RERUN_PYTHON`
names and skip without it, so the CI suite skips them.

## What it is not

The check reads a recording of the candidate. It is not the translation of
the candidate's scene into `DisplaySceneMessage`, which the realization
leaves open
(`hmi_display_physical_software_realization.sysml:91-94`), and no output of
the candidate at its boundary
(`hmi_display_framing.sysml:292-311`). It meets no requirement, runs no
verification case and gives no verdict or evidence
(`hmi_display_verification_evidence.sysml:1166-1172`).
