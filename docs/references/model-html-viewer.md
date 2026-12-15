# Static HTML model viewer

The DE4SDV systems model is browsable as a static, read-only HTML site. It
gives the click-through experience of a desktop modeling tool's project browser
without any tool or license. Packages sit on the left, and elements with
rendered views sit on the right.

Purpose: make the model understandable to humans and reviewers. A reviewer
opens the viewer, expands the feature tree, and clicks a view. They see the
SysIDE-rendered diagram with its viewpoint, concern, expose targets, and
source location, without tool installation or model checkout.
Diagram element labels are hover-enriched. Resting the pointer on a diagram
element shows its kind, `doc` comment, and exact source location. Clicking
jumps to the element's declaration line in the source view. The navigation
tree on the left is resizable (drag the divider; the width is remembered).
Below the diagrams, each file page shows the highlighted `.sysml` source with
numbered lines. Reviewers check the ground truth directly next to the rendered
views. Tree entries for elements jump to their declaration lines. Identifiers
in the source that resolve to model elements are references themselves.
Hovering an imported type shows its kind, doc, and defining file. Clicking
jumps to the definition in the same file or in its declaring package. Diagrams
can be expanded full screen with the button in their toolbar (Esc returns).

## Comparing branches and pull requests

The viewer is not tied to one checkout. The generator can build several
revisions of the repository at once. Every page then carries a **Revision**
picker in the header to switch between them:

```bash
# working tree + main + the branches behind two open PRs
python -m tools.sysml_html_viewer.generate --repo . --out build/model-viewer \
    --refs main,feat/sysml-api-challenge-harness,spike/syside-modeler-view-automation

# or simply: every local branch
python -m tools.sysml_html_viewer.generate --repo . --out build/model-viewer \
    --refs auto
```

Each revision becomes a complete site under `refs/<name>/`, materialized from
git without checking out or modifying anything. The tree, diagrams, tooltips,
and source references all reflect that branch or PR. PR branches that only
exist on the remote resolve via `origin/<name>`. When `gh` can map a branch to
an open pull request, the picker labels it (`PR #99: feat(...)`). Branches and
PRs that were **not** built appear in the picker as disabled entries. Their
tooltip shows the exact regenerate command (`--refs <name>`), so the picker
never silently hides a revision. Reviewing a PR therefore needs no local
checkout. Run `gh pr checkout <number>` once, regenerate with `--refs`, and
switch between the working tree and the PR in the header.

## When to use

- Reviewing a feature or increment (middleware, AEBS): start at the
  feature's increment-framing file and click through its views.
- Orienting new contributors: the tree shows the whole validated model —
  `textual-notation-of-model` (packages, imported libraries such as
  `libraries/covesa-vss-sysmlv2`, snapshots) and the PLE product models.
- Linking to a specific element or view: every page and section has a
  stable URL (`.../platform_software_logical_architecture.sysml.html#view-platformSoftwareLogicalStructureView`).

## Regenerate after model changes

The viewer is a derived artifact. After any merged change that touches
`.sysml` files or the committed diagram SVGs, regenerate:

```bash
python -m tools.sysml_html_viewer.generate --repo . --out build/model-viewer
```

The generator is deterministic: regenerating at the same model head
produces byte-identical output. Output lives in `build/model-viewer`
(gitignored). Diagram SVGs are inlined from the model tree (working-tree
builds) or from the ref's git contents (ref builds). Output can never drift
from what the privileged validation workflow rendered.

## Serve

```bash
python -m http.server 8000
# open http://localhost:8000/build/model-viewer/
```

The site also works directly from `file://` (open `build/model-viewer/index.html`).

For review sessions where any branch or PR must be selectable, run the
viewer server instead:

```bash
python -m tools.sysml_html_viewer.serve --repo . --port 8787
# open http://127.0.0.1:8787/
```

The server upgrades the Revision picker to every branch and open PR of the
repository. Picking a revision that is not built yet generates it on demand in
a few seconds and caches it. No static regeneration is needed between reviews.
It also regenerates the working-tree site automatically whenever a `.sysml`
file under the model roots changes. Editing the model and refreshing the
browser is the complete workflow.

## Publishing for collaborators

The published viewer shows committed content only (never a local working
tree). The production host at <https://viewer.de4sdv.org> is served from
`deployment/` via
[`.github/workflows/deploy-public-ask-viewer.yml`](../../.github/workflows/deploy-public-ask-viewer.yml).
It runs behind Caddy with the bounded Ask window (see
[ADR 0016](../architecture-decisions/0016-publish-bounded-public-ask-viewer.md)).

A separate workflow,
[`.github/workflows/deploy-viewer.yml`](../../.github/workflows/deploy-viewer.yml),
publishes the static site to the native GitHub Pages URL. It serves as a
browse-only engineering mirror and emergency GET fallback. On every push to
`main` (plus manual runs), it builds the pushed branch with `--public --no-prs`,
runs repository gates, and deploys. It builds no other revision because Pages
refuses uncompressed artifacts over 10 GiB. Building one sub-site per branch
and open PR passed that limit. Everything is prebuilt without a server; other
revisions open in the local server.

## Implementation

- Generator: `tools/sysml_html_viewer/` (stdlib only)
- Tests: `tests/test_sysml_html_viewer.py` (synthetic fixture, view-inventory
  parity with `scripts/generate_view_index.py`, link-resolution and
  determinism checks)
- Tool README: `tools/sysml_html_viewer/README.md`

The viewer parses the authoritative `.sysml` textual notation and links
the committed SysIDE diagram artifacts. It never invents model content and
never re-renders diagrams.
