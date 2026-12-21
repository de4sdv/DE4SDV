# Trace vocabulary: supplied-API consumer (draft)

The successor exposes actual responsibility, validation-planning and source-provenance
relationships without turning them into satisfaction, execution, deployment or compliance.
It was introduced as an explicitly selected **non-production** sidecar; since O4 Wave C2
it is part of the model-authority runtime (the only semantic authority).

## Model-backed scope

System 1 functions are plain leaf actions performed or owned by the system of
interest. Logical elements are leaf composite parts beneath a
`#LogicalArchitecture` root (ADR 0028). Seven native requirement-to-function
allocations target the **same** `DE4SDV_AEBSLogicalArchitecture::functionalFlow`
occurrence that the ten function-to-logical allocations use. Existing
specification dependencies stay weaker specification/change-impact facts; no duplicate
relevance link is required for an allocation. A path is individual witnessed edges,
not an inferred/transitive allocation or a mandatory architecture chain.

Follow `ValidationPlanningAssociation` from `needCommonAEBSCapability` to
`commonCapabilityValidationPlan` in the [vehicle requirements](../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_needs_requirements.sysml).
The `ValidationPlanningScenario` records the review question and planned output for `VAL-AEBS-001`.
It records no execution, result or verdict.
The existing controlled R152 identity is modeled as `ControlledRegulatorySource`
and associated with pedestrian/bicycle response requirements. Identity, revision and
location are taken from `aebs-regulatory-source.yaml`, not invented applicability.
No obligation, satisfaction condition, certification or homologation is established.

Native logical-to-physical allocations are visible only when their actual endpoints
sit beneath validated `#LogicalArchitecture` and concrete `#PhysicalEERealization`
or `#PhysicalSoftwareRealization` roots.
Existing source-available/partial allocations, missing owners and blocked branches
retain their separate meanings; typing cannot upgrade their coverage. System 2
simulator/evidence assets and item-schema mappings are not physical responsibility
owners in this profile. Licensed validation/serialization and exact API readback
remain required for every authored model claim.

## Exact-pin ingestion and routing

The model-built kernel contract retains the predecessor native `Function`, `LogicalElement`,
`PhysicalElement` and `ValidationScenario` categories. `ValidationScenario` stays
lineage-pinned (`ValidationPlanningScenario`). `LogicalElement` and
`PhysicalElement` bind root-only layer anchor metadata definitions
(`LogicalArchitecture`, `PhysicalRealization`). `Function` resolves structurally
from system-performed actions (`de4sdv.relationship-successor/v2`).
Two typed association definitions are separately mapped for
ingestion. Construction-only records and native-allocation end-pair descriptors
remain reasoned kernel exclusions; they are not extra predicates or native facts.
Normal licensed ingestion validates those mappings using serializer source-document
provenance and persists `kernel_bindings` with source file, declaration and API UUID.

At successor construction, each pinned profile slot reads from the model-built
contract's kernel mapping. Each slot uses its own `file` and `declaration`, or
its unique file-mapped specialization or anchor pin (for example,
`LogicalArchitecture`, `PhysicalRealization`, or `ValidationPlanningScenario`).
The SysML model carries no file-path records.
`route_successor_bindings` then matches each profile slot's
**exact file + declaration** against those already validated tuples. The matching
UUID is installed in a successor-only binding index under the slot (e.g. `Function`).
This is not UUID discovery by name, a source-text runtime parser, or rewriting the
original revision binding. Ambiguous or contradictory pins refuse construction;
missing pins produce incomplete query status, never guessed identities. Results echo
`binding_routes` including the ingestion class and exact routed UUID. The predecessor
index and all global authority selectors remain unchanged.

Discrimination requires every reachable typing/specialization branch to be
represented; one grounded branch cannot hide another dangling branch. An external
leaf needs a URI on its exact reference, not on unrelated data. Graph, flat and
inlined `referencedFeature` shapes are normalized together, with their API/property
witness retained; conflicting targets refuse rather than becoming absence.
Every supplied reference member must first have an interpretable identity. A
missing or blank endpoint, typing or specialization identity is incomplete
evidence, not a member that may be discarded before cardinality or lineage checks.

`trace_vocabulary_contract.py` extracts and verifies the records at build time
and `scripts/generate_trace_vocabulary_contract.py` writes them to
`de4sdv/semantic/contract-data/trace-vocabulary-contract.json`; `check_repo.py`
refuses a stale file. The runtime reads that file via
`model_contract.load_trace_contract` (called by the deployed runtime's startup
check and facade) and never parses SysML text (ADR 0011). It checks the file's
shape and verifies that its `id` is the digest of its meaning. It also verifies
that its class pins equal those of the projection layers. The live relationship
service cannot import the source-reading extractor; queries consume the
generated profile and API binding only. The repository layering guard enforces
this split. Extraction masks comments and both quoted-token forms together;
comment markers inside a literal remain literal content. Required record fields
are checked before use. These bounded lexical checks do not replace licensed
SysML validation. Declaration location and owned-body matching run through that
same scan. A commented or quoted duplicate therefore cannot move a record
boundary. A duplicated live declaration refuses instead of silently supplying
the first match.
Records and carriers must themselves belong directly to their governed packages;
correct fields inside a foreign owner's block do not establish authority. Carrier
end qualifications must identify the pinned declaration in its exact source file
and owning namespace. A same-named foreign or unresolved type cannot satisfy a pin.
Bare cross-file end names also require a uniquely visible known pinned identity;
competing directly imported homonyms require canonical qualification, not a guess.
If known pins repeat the same qualified declaration in distinct files, even the
qualified spelling cannot choose a file and construction refuses.

## Runnable CLI and MCP

O4 Wave C2 retired the separate non-production sidecar CLI
(`scripts/relationship_successor.py`) together with its `legacy` and
`o3+definitions` predecessors. The model-authority runtime serves the successor
relations as default predicates. It refuses the retired names (`realizedBy`,
`deployedTo`, `validatedBy`, `validatesFitnessForUse`, `constrainedBy`) as
`retired; use <successor>`. Query them through the semantic MCP server
(`scripts/semantic_mcp_server.py --api-url URL --binding BINDING
--expected-git-revision SHA`) or the impact CLI
(`scripts/query_model_impact.py --backend api`), both read-only. See
`docs/references/model-authority-runtime.md`.

## Evidence boundary

`tests/test_trace_vocabulary_supplied_api.py` reads a local **synthetic**
supplied HTTP API through the read-only service and calls the MCP
`semantic_neighbors` tool in-process on that same service. It starts no
subprocess and does no stdio handshake. It proves exact-pin routing over HTTP
and confirms that the MCP tool answers from the same read-only service. It does
not prove licensed model closure or a production current-baseline observation.
Model wiring tests are lexical.
Request maintainer-run privileged Syside validation and API ingestion/readback at
the reviewed exact head before promoting the model slice beyond draft. Parent owns
aggregate generation, frozen O3/projection/profile preservation proofs and W6.
