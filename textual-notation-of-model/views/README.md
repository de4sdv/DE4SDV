# Model views

This directory holds two manual SysON spike export placeholders (`status:
syson-spike-exported` in `manifest.json`). Automated SysON and SysML v2 API
view sync is not connected yet (`../sync/last-synced-commit.json`).

Privileged validation renders package-level model views into
`../packages/**/diagrams/` and indexes them in `../packages/**/VIEWS.md`. The planned
sync pipeline in ADR 0005 would update images and manifests here through a draft
pull request.

## Pilot views

- [`system-context`](system-context/) — context view for the ASELCM System 1,
  System 2, and System 3 framing.
- [`lifecycle-engineering-system`](lifecycle-engineering-system/) — focused view
  of DE4SDV as the System 2 life-cycle engineering and assurance system.

## Generated artifact rule

Files named `*.svg`, `*.png`, and `manifest.json` in each view directory are
publication artifacts. Do not hand-edit them except during an explicitly marked
bootstrap placeholder step.

Current files use manual SysON UI exports. The intended automated steady-state
update path is:

```text
SysON diagram SVG export or view renderer
  -> SVG/PNG + manifest
  -> GitHub draft pull request
```

## View definition rule

`view.yaml` captures DE4SDV viewpoint intent: purpose, source model slice,
expected renderer, and Markdown embedding targets. These files are reviewable
project assets and may be edited through normal pull requests.
