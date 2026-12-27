# Query the public model via MCP

The DE4SDV full SysML baseline is deployed as a read-only API at
**[sysml-api.de4sdv.org](https://sysml-api.de4sdv.org)**. The repository ships
a small MCP (Model Context Protocol) server for MCP-capable AI agents. It runs
revision-bound, provenance-preserving semantic queries against that deployment.
An agent can resolve an element, walk its neighbors, trace a path between
elements, or ask which verification cases cover a requirement.

This guide walks through connecting an agent to the **public** deployment.
For the design and why the contract is this strict, see
[ADR 0012](../architecture-decisions/0012-expose-revision-bound-semantic-reads-through-mcp.md)
and [ADR 0013](../architecture-decisions/0013-deploy-experimental-readonly-public-sysml-api.md).

## What is deployed

- API base URL: `https://sysml-api.de4sdv.org`
- Read-only: GET/HEAD/OPTIONS only; all write methods are rejected.
- One exact Git revision of the reviewed baseline (over 120k elements;
  `deployment-status.json` publishes the exact count in `baseline.served_model`).
- A machine-readable status document at
  [`/deployment-status.json`](https://sysml-api.de4sdv.org/deployment-status.json).
  It publishes the deployed Git SHA, the SysML Project/Commit UUIDs, and the
  semantic-authority identity (`baseline.semantic_authority`, `sai-…`). It also
  publishes the served model (`baseline.served_model`: the validated export's
  digest, element count, and content digest). It also publishes the identity of
  the export documents the binding records (`baseline.export_documents`).

Project/Commit UUIDs are specific to each deployment (the importer generates
them fresh); element UUIDs are stable across deployments. Never reuse a binding
from a previous deployment or a CI run. CI ingestion runs use ephemeral UUIDs
that do not exist in the public deployment.

## Prerequisites

- Python 3.11+ with the `mcp` package (`pip install -r requirements-mcp.txt`
  from the repository root installs the pinned version).
- A clone of this repository at the **deployed Git SHA** (the
  `baseline.git_commit` field in `deployment-status.json`). The server
  recomputes the semantic-authority identity from the model layers in the
  repository. Therefore, the checkout must match the exact revision the
  deployment was built from. A detached worktree is the cleanest way to pin one:

  ```bash
  git clone https://github.com/de4sdv/DE4SDV.git
  cd DE4SDV
  git checkout <DEPLOYED_SHA>          # from deployment-status.json
  ```

## Step 1 — Get the deployment binding

The server needs the deployment's own revision binding
(`de4sdv.revision-binding/v2`), exactly as the deploy wrote it. It carries the
ingestion-validated kernel bindings (ADR 0011) and the served-model record
that the server checks the API listing against. It cannot be rebuilt from
`deployment-status.json`, which does not publish the kernel bindings. Public
distribution of the binding file is not set up yet: maintainers copy it from
the host (`/srv/de4sdv/artifacts/current/de4sdv-full-model-binding.json`),
and others request it from the maintainers.

Check that the binding is the deployment's:

```bash
python - <<'EOF'
import json, urllib.request
s = json.load(urllib.request.urlopen(
    'https://sysml-api.de4sdv.org/deployment-status.json'))["baseline"]
b = json.load(open("public-model-binding.json"))
assert b["git_commit"] == s["git_commit"]
assert (b["sysml_project_id"], b["sysml_commit_id"]) == (s["sysml_project_id"], s["sysml_commit_id"])
assert b["semantic_authority"]["id"] == s["semantic_authority"]["id"]
assert b["served_model"] == s["served_model"]
print("binding matches the deployment at Git", s["git_commit"][:12])
EOF
```

## Step 2 — Launch the server and verify

The server starts only when all three startup checks pass:

- the checkout is at the expected Git SHA with a clean tree;
- the binding belongs to that revision; and
- the semantic-authority identity recomputed from the checkout equals the
  binding's.

The server then answers only from a corpus whose content is the validated export
the binding records. That is deliberate: an agent cannot reason over a stale or
mismatched model and present the results as current. There is no authority
selector and no bundle.

```bash
python scripts/semantic_mcp_server.py \
  --api-url https://sysml-api.de4sdv.org \
  --binding public-model-binding.json \
  --expected-git-revision <DEPLOYED_SHA>
```

Equivalent environment variables (`DE4SDV_SYSML_API_URL`,
`DE4SDV_REVISION_BINDING`, `DE4SDV_EXPECTED_GIT_SHA`) are available for stdio
clients that pass configuration through the environment.

## Step 3 — Register with your MCP client

Any MCP-capable client can launch the same command. For example, with Hermes:

```bash
hermes mcp add de4sdv-semantic \
  --command python3 \
  --connect-timeout 60 \
  --env DE4SDV_SYSML_API_URL=https://sysml-api.de4sdv.org \
    DE4SDV_REVISION_BINDING=/absolute/path/to/public-model-binding.json \
    DE4SDV_EXPECTED_GIT_SHA=<DEPLOYED_SHA> \
  --args /path/to/DE4SDV/scripts/semantic_mcp_server.py --api-timeout 600
```

Notes for the `hermes mcp add` syntax: pass all environment variables in a
single `--env` flag as space-separated `KEY=VALUE` pairs. Repeated `--env`
flags overwrite each other. The enable prompt reads from stdin.

## The first load is slow; restarts are fast

The first semantic query on a machine retrieves the full model (paginated
from the API) into an in-process cache. Over the public internet this takes
several minutes. The server then saves an identity-bound snapshot of that
revision's elements in `DE4SDV_SEMANTIC_SNAPSHOT_DIR` (default
`~/.cache/de4sdv/semantic-snapshots`). Later server starts for the same revision
load that snapshot locally instead. A snapshot is used only for the exact
revision, binding, semantic authority, and API endpoint it was written for. It
is also used only when its content is the validated export the binding records.
Anything else loads from the API. Every query after the load runs against memory.

`model_status` reports whether the runtime can make a current-baseline claim.
It returns `current_baseline: true` only when all three conditions hold:

- the binding is synchronized with the expected Git SHA;
- the scope is full-model; and
- the semantic-authority identity matches.

Every result carries the complete Git/API/semantic-authority provenance tuple —
treat anything less as a gap, not a fact.

## The tools

| Tool | Answers |
| --- | --- |
| `model_status` | Can this runtime claim the current baseline? |
| `resolve_element` | Exact API identity for a UUID, short name, qualified name or unique bare name, fail-closed on ambiguity |
| `inspect_element` | One element without dumping the model: qualified name, keyword, owning package, documentation; for a definition its supertypes, features and enumerated values |
| `semantic_neighbors` | Ontology-mapped neighbors of an element |
| `impact` | Revision-bound requirement impact with strengths and gaps |
| `trace` | Bounded path between two elements, ontology-mapped edges only |
| `verification_coverage` | Case links for a requirement and its related evidence contracts, plus gaps |
| `domain_status` | Living `shared-assets/` domain readiness, per-phase status, assumptions, open gaps, and verification coverage ([ADR 0029](../architecture-decisions/0029-adopt-living-shared-assets-and-full-pleml-mbple.md)) |
| `product_status` | Product-model configuration validity, governed admission, PLEML binding parity, and System 2 isolation ([ADR 0029](../architecture-decisions/0029-adopt-living-shared-assets-and-full-pleml-mbple.md)) |
| `next_obligation`, `method_gaps` | Actionable blocking gates and advisory notes for one living `domain`, configured `product`, or legacy transition `increment`; see [drive an increment with the method tools](drive-an-increment-with-the-method-tools.md) |
| `increment_status` | Per-phase readiness and verdicts for one legacy transition `increment` (pass `increment`, optional `phase`) |
| `phase_contract` | Workflow steps, declared inputs/outputs, and executable gates for the bound revision (optional `phase`, optional legacy `increment`); never a verdict |

All tools are read-only and deterministic; results carry exact element and
relationship UUIDs and provenance URIs of the form
`sysml://<project>/<commit>/<element>`.

## Read the source of a verification link

`verification_coverage` lists cases for the requirement and for relevant evidence contracts.
Check `semantic_status` and the revision before interpreting the result.
Then compare the `source` of each `verifiedBy` edge in `verification_edges` with `requirement.element_id`.
Only a match links the case directly to that requirement.

For example, the nominal AEBS bench checks `evidenceContractWarningLead`.
The contract relates to `REQ-AEBS-002` through `hasRelevantEvidenceContract`.
The case can appear in the coverage report even though its objective checks the contract, not the product requirement.
Neither the case list nor `status` alone answers the direct-link question.
A link does not establish execution, a passing verdict or acceptance.

## Name an element, describe a definition

A tool that takes an identifier accepts an element UUID, a declared short name
(`REQ-DRIVING-001`), a unique bare name, or a qualified name. For example,
`DE4SDV_IncrementGovernance::EngineeringIncrement` is the qualified-name form
that `phase_contract` and the Method Check print. A qualified name is computed
from the model's ownership (the package, then each owning element). It is
matched segment by segment and never falls back to a bare name. A name that matches no
element is refused with the revision searched. A name that matches several is
refused with the candidates. A bare name can match several elements
(`Stakeholder` does); use the qualified name then.

Only element names along ownership resolve. SysML also reaches a member through
a short name, an alias, an inherited feature, or an import. However, a qualified
name that takes such a path is refused. That refusal gives the canonical
qualified name to use instead. For example,
`DE4SDV_IncrementWorkflow::IncrementCharter::increment` is refused because
`IncrementCharter` inherits `increment`. The refusal names
`DE4SDV_IncrementWorkflow::IncrementTraceObligations::increment`, where it is
declared. When the name reaches several elements, it is ambiguous there. The
refusal lists every canonical name:
`DE4SDV_RequirementsKernel::RequirementCandidate::priority` names both
`RequirementsManagement::NeedsRequirementsAttributes::priority` and
`SYSMOD::ExtendedConcern::priority`. The refusal explanation follows one import
level (the imported namespace's own members, not what it imports) and
inheritance through authored specializations only. Past that boundary, the
refusal says only which prefix resolved. A name that isn't a basic name, or is a
SysML reserved word, is quoted (`'end'`). A declared name that contains `::`
must be quoted as one segment.

`inspect_element` gives an element's qualified name, its `keyword`, its owning
package, and its documentation. The `keyword` is the SysML v2 keyword that
declares the element (such as `part def`, `attribute`, `ref part`, `ref`, or
`subject`). `ref part`, `ref item`, `ref occurrence`, and `ref action` mark a
usage that isn't composite. By contrast, a directed usage or an end is
referential anyway and keeps its plain keyword. For a definition,
`element.definition` adds:

- `supertypes`, nearest first. Every entry has `element_id`, `qualified_name`,
  `sysml_type`, `relationship_id` (the specialization), `direct` and
  `outside_export`. A supertype outside the export, such as a library type, has
  `outside_export: true` and `null` for `element_id`, `qualified_name` and
  `sysml_type`.
- Its owned features and the features it inherits, each with
  `inherited_from`. A feature that an owned or inherited feature redefines is
  not inherited.
- An enumeration's enumerated values (its literals).

A feature gives `name`, `keyword`, `type`, and `multiplicity` (`[lower, upper]`,
`null` when none is declared), and when present `direction`, `end`, `redefines`,
and `value`. `type` is the declared type as a qualified name, `null` when none
is declared; a redefinition keeps the type of the feature in `redefines`. A
declared type outside the export, such as the library type `String`, is reported
in `type_outside_export`, not dropped. In that case, the export's external
references record its target, and this API revision keeps only the typing
relationship.

For example, over an export of the model,
`inspect_element("DE4SDV_MethodProcess::MethodPhase")` answers (abridged):

```json
{
  "resolution_level": "qualified-name-match",
  "element": {
    "sysml_type": "EnumerationDefinition",
    "qualified_name": "DE4SDV_MethodProcess::MethodPhase",
    "keyword": "enum def",
    "owning_package": {"qualified_name": "DE4SDV_MethodProcess"},
    "documentation": ["Method phases of the DE4SDV workflow. Living shared-asset domains run Phases 1 to 10 plus View Publication (reusing phase11_baseline); unmigrated legacy slices also use phase0_incrementFraming and baseline closure."],
    "definition": {
      "supertypes": [],
      "owned_features": [],
      "inherited_features": [],
      "enumerated_values": [
        {"name": "phase0_incrementFraming",
         "qualified_name": "DE4SDV_MethodProcess::MethodPhase::phase0_incrementFraming"},
        "… 11 more"
      ]
    }
  },
  "gaps": []
}
```

and two owned features of `DE4SDV_IncrementWorkflow::IncrementCharter` read:

```json
[
  {"name": "expectedArtifacts", "keyword": "attribute", "sysml_type": "AttributeUsage",
   "type": null, "multiplicity": [1, "*"],
   "type_outside_export": "typed by an element outside this export; the export's external references record its target, and this API revision keeps only the typing relationship 6a85847b-…"},
  {"name": "workflow", "keyword": "action", "sysml_type": "ActionUsage",
   "type": "DE4SDV_IncrementWorkflow::IncrementWorkflow", "multiplicity": null}
]
```

## After a new deployment

Each deployment generates fresh Project/Commit UUIDs and may advance the Git
SHA. When `deployment-status.json` changes, get the new deployment binding
(Step 1), update `DE4SDV_EXPECTED_GIT_SHA`, and re-checkout the repository at
the new deployed SHA. The server refuses to start on a stale binding by design.

## Browsing without an agent

Prefer a browser? The interactive API reference is at
`https://sysml-api.de4sdv.org/docs/`, the human-readable model viewer at
[viewer.de4sdv.org](https://viewer.de4sdv.org) (see the
[model viewer guide](model-viewer.md)), and the deployment status document at
[`https://sysml-api.de4sdv.org/deployment-status.json`](https://sysml-api.de4sdv.org/deployment-status.json).
