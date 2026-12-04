"""Kernel-vocabulary projection: the governed projection and API profile of the
kernel identities that no other generated layer provides.

It reads ``de4sdv/semantic/contract-data/kernel-vocabulary-admission.yaml`` and
writes ``kernel-vocabulary-projection.json`` and ``kernel-vocabulary-profile.json``
next to it. The admitted rows are every retained identity of the ontology
identity register that no other source provides (the frozen records and the
class-definition and native-grounding pairs), the ontology-mapped classes that
are not register rows (the successor classes and the trace-obligation
declaration), the new successor predicates
(``hasValidationScenario``, ``hasRegulatorySource``), the merged retired name
``validatesFitnessForUse`` and the classes and vocabulary-only relationships a
method pull request admitted after the authored ontology's deletion (accounting
``method-admitted``; their rows say that no authored-ontology comparison exists
for them). It is a separate pair from
``class-definition-projection.json`` / ``class-definition-profile.json``,
written by the same generator, ``scripts/generate_definition_projection.py``.

Every admitted row is backed by a model-resident home that the generator
locates and reads itself, fail-closed:

* ``owned-doc`` / ``named-doc`` — a definition declaration (``<kind> def``) or
  a package, and ONE directly owned Documentation (anonymous or named, selected
  by name + index). The model is the documentation authority; no copied
  reviewed definition is required or used as a second text-parity oracle.
* ``vocabulary-role`` — a directly owned named comment
  ``comment <Name> about <targets> /* ... */`` of the owning package; every
  ``about`` target must be a live definition or named documentation of the
  same file. These rows have no authored definition text; the comment body is
  the model-owned vocabulary role and claim boundary.
* ``retirement-record`` — a directly owned ``RetiredRelationRecord`` usage
  of the trace-vocabulary package whose ``predicate`` equals the identity
  (retired names).

Successor rows additionally carry every directly owned
``TraceRelationRecord`` usage whose ``predicate`` equals the identity (set
equality with the manifest, fail-closed) plus the typed ends of each carrier
``connection def``. The ``hasRelevantEvidenceContract`` row carries the
owner-adopted type-lineage range discriminator: the kernel
``requirement def EvidenceContract`` and the exact specialization closure pins,
each verified to specialize ``EvidenceContract`` with a direct import of the
owning kernel package.

Contract fields the model does not structurally carry (relationship
domain/range of vocabulary-only predicates, kernel mapping kind of
native/external classes, serializer mechanics of the runtime-mapped
predicates) are reviewed admission-manifest fields: the manifest is their
authority. They were proven equal to the authored ontology
before its deletion. That comparison is archived at the ``release-2026-10-11``
tag (``PARITY_EVIDENCE``), and every generated row labels these fields with it
(``contract_source``); nothing is inferred from names.

The governance fields (``gates``, ``forward_obligations`` and the optional
``discharged_obligations``) are shape-checked and never projected. A
discharged obligation names the exact-SHA privileged ingestion run that
produced its evidence and the cited artifact keys with their values. The
generator checks that form only; it never reads the artifact.

Successful status citations must be literal true and each file must name the
run's commit in a revision field. These checks do not authenticate evidence;
review of the exact run and retained bytes remains necessary.

Boundaries: generation reads ONLY the admission manifest, the governed model
files named by it and the accepted external-reference profile (for the
external-reference echo). No semantic-authority inventory, no identity
register and no authored ontology is read here. No runtime module imports this machinery.
Rows claim no traversal proof and no API element identity; a retired name
answers no fact and never translates an old signature into a broader
successor contract.

Construction uses current admitted sources, including uncommitted edits,
without a Git source-revision binding. The live gate requires exact regenerated
bytes for both artifacts; missing and stale outputs fail closed. Frozen
historical evidence retains its separate revision-bound contract unchanged.

Read-only and offline; never imported by the runtime.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

ADMISSION_PATH = "de4sdv/semantic/contract-data/kernel-vocabulary-admission.yaml"
PROJECTION_PATH = "de4sdv/semantic/contract-data/kernel-vocabulary-projection.json"
PROFILE_PATH = "de4sdv/semantic/contract-data/kernel-vocabulary-profile.json"
MODULE_PATH = "de4sdv/semantic/kernel_vocabulary_projection.py"
GENERATOR_PATH = "scripts/generate_definition_projection.py"
AUTHORITY_INVENTORY_PATH = "de4sdv/semantic/authority_inventory.py"
NATIVE_GROUNDING_MODULE_PATH = "de4sdv/semantic/native_grounding_projection.py"
EXTERNAL_REFERENCE_PROFILE_PATH = "de4sdv/semantic/contract-data/external-reference-profile.yaml"

ADMISSION_SCHEMA = "de4sdv.o4-definition-admission-batch2/v1"
PROJECTION_SCHEMA = "de4sdv.o4-definition-batch2-projection/v1"
PROFILE_SCHEMA = "de4sdv.o4-definition-batch2-profile/v1"
SUCCESSOR_CONTRACT = "de4sdv.relationship-successor/v2"

WARNING = (
    "no traversal proof, no API element identity, no authority retirement; the "
    "runtime reads this artifact to build the kernel contract; retired names "
    "answer no fact (retired; use the successor)"
)
#: The pre-deletion comparison that proved the manifest-held contract fields
#: equal to the deleted authored ontology, archived at the release tag.
PARITY_EVIDENCE = (
    "https://github.com/de4sdv/DE4SDV/blob/release-2026-10-11/"
    "docs/method-conformance/o4/closure/contract-equivalence.json"
)

SEMANTIC_KINDS = frozenset({"class", "relationship"})
ADMISSION_CLASSES = {
    "definition": "class",
    "relationship-vocabulary": "relationship",
    "relationship-runtime": "relationship",
    "external-reference": None,  # class or relationship
    "successor": "relationship",
    "retired-name": "relationship",
}
BOUNDARIES = frozenset(
    {
        "none",
        "native-grounding",
        "external-content",
        "ple-no-configurator-authority",
        "historical-redesign",
    }
)
HOME_FORMS = frozenset({"owned-doc", "named-doc", "vocabulary-role", "retirement-record"})
ACCOUNTING = frozenset({"retained", "unregistered", "merged", "w6-successor", "method-admitted"})
#: A class or a vocabulary-only relationship admitted by a method pull request
#: after the authored ontology was deleted: no register row and no
#: authored-ontology comparison exist for it.
METHOD_ADMITTED = "method-admitted"
#: The admission classes a method-admitted row may have: a class definition, or
#: a vocabulary-only relationship (no mechanics, no traversal).
METHOD_ADMISSIONS = frozenset({("class", "definition"), ("relationship", "relationship-vocabulary")})
#: The label of a manifest-held field of a method-admitted row.
METHOD_ADMITTED_SOURCE = ("admitted by a method pull request after the authored ontology's "
                          "deletion: no authored-ontology comparison exists")
SUPPORT = {
    "definition": "vocabulary-only",
    "relationship-vocabulary": "vocabulary-only",
    "relationship-runtime": "runtime-mapped-candidate",
    "external-reference": "external",
    "successor": "runtime-mapped-candidate",
    "retired-name": "retired",
}

#: Declaration keyword -> representation class / API metaclass.
REPRESENTATION_CLASSES = {
    "part": "part-definition",
    "requirement": "requirement-definition",
    "item": "item-definition",
    "occurrence": "occurrence-definition",
    "constraint": "constraint-definition",
    "allocation": "allocation-definition",
    "enum": "enumeration-definition",
    "action": "action-definition",
    "connection": "connection-definition",
    "metadata": "metadata-definition",
    "concern": "concern-definition",
}
API_METACLASSES = {
    "part": "PartDefinition",
    "requirement": "RequirementDefinition",
    "item": "ItemDefinition",
    "occurrence": "OccurrenceDefinition",
    "constraint": "ConstraintDefinition",
    "allocation": "AllocationDefinition",
    "enum": "EnumerationDefinition",
    "action": "ActionDefinition",
    "connection": "ConnectionDefinition",
    "metadata": "MetadataDefinition",
    "concern": "ConcernDefinition",
}
FORM_REPRESENTATION = {
    "package-doc": ("package-owned-definition-documentation", "Documentation"),
    "vocabulary-role": ("vocabulary-role-comment", "Comment"),
    "retirement-record": ("successor-retirement-record", "ItemUsage"),
}
WITNESS_FORMS = {
    "owned-doc": "ownedRelationship -> OwningMembership -> Documentation (anonymous, owner-selected index)",
    "named-doc": "ownedRelationship -> OwningMembership -> Documentation (named, owner-selected index)",
    "vocabulary-role": "ownedRelationship -> OwningMembership -> Comment (named, annotating the about targets)",
    "retirement-record": "ownedRelationship -> FeatureMembership -> ItemUsage : RetiredRelationRecord",
}
SUCCESSOR_RECORD_FIELDS = (
    "predicate",
    "carrier",
    "mechanism",
    "strength",
    "sourceClass",
    "targetClass",
    "sourceUsage",
    "targetUsage",
    "inverse",
)
RETIREMENT_RECORD_FIELDS = ("predicate", "reason")
VERSION_RECORD_FIELDS = ("version", "supersedes")
SUCCESSOR_FILE = "textual-notation-of-model/packages/methods/de4sdv/de4sdv_trace_vocabulary.sysml"
SUCCESSOR_PACKAGE = "DE4SDV_TraceVocabulary"
SUCCESSOR_RECORDS_FILE = "textual-notation-of-model/packages/methods/de4sdv/de4sdv_trace_contract_data.sysml"
SUCCESSOR_RECORDS_PACKAGE = "DE4SDV_TraceContractData"
RECORD_ENUM_VALUES = {
    "mechanism": {
        "TraceRelationMechanism::nativeAllocation": "native-allocation",
        "TraceRelationMechanism::typedConnection": "typed-connection",
    },
    "strength": {
        "TraceRelationStrength::responsibilityAllocation": "allocation",
        "TraceRelationStrength::validationPlanning": "validation-planning",
        "TraceRelationStrength::sourceProvenance": "source-provenance",
    },
    "sourceUsage": {
        "TraceEndpointUsageKind::RequirementUsage": "RequirementUsage",
        "TraceEndpointUsageKind::ActionUsage": "ActionUsage",
        "TraceEndpointUsageKind::PartUsage": "PartUsage",
        "TraceEndpointUsageKind::ItemUsage": "ItemUsage",
        "TraceEndpointUsageKind::OccurrenceUsage": "OccurrenceUsage",
    },
    "targetUsage": {
        "TraceEndpointUsageKind::RequirementUsage": "RequirementUsage",
        "TraceEndpointUsageKind::ActionUsage": "ActionUsage",
        "TraceEndpointUsageKind::PartUsage": "PartUsage",
        "TraceEndpointUsageKind::ItemUsage": "ItemUsage",
        "TraceEndpointUsageKind::OccurrenceUsage": "OccurrenceUsage",
    },
}

_COMMON_KEYS = frozenset(
    {"identity", "semantic_kind", "admission_class", "register", "boundary", "home",
     "gates", "forward_obligations"}
)
#: Optional on every row: the forward obligations an exact-SHA privileged run discharged.
DISCHARGED_OBLIGATIONS = "discharged_obligations"
#: The run that discharges a forward obligation: the privileged ingestion at the exact Git commit, whose
#: upload names the artifact by that commit.
PRIVILEGED_INGESTION_WORKFLOW = ".github/workflows/privileged-full-model-api-ingestion.yml"
PRIVILEGED_INGESTION_ARTIFACT = "full-model-api-ingestion-{git_commit}"
_DISCHARGE_KEYS = frozenset({"obligation", "run", "git_commit", "workflow", "artifact", "evidence"})
_EVIDENCE_KEYS = frozenset({"file", "sha256", "values"})
_EVIDENCE_FILE = re.compile(r"de4sdv-[a-z0-9-]+\.json")
_EVIDENCE_KEY = re.compile(r"[A-Za-z0-9_]+(?:\.[A-Za-z0-9_-]+)*")
_CLASS_KEYS = frozenset({"grounding", "external_reference"})
_RELATIONSHIP_KEYS = frozenset(
    {"relation", "mechanics", "carrier", "range_discriminator", "successor",
     "retired", "external_reference"}
)
_HOME_KEYS = {
    "owned-doc": {"form", "file", "owner", "index"},
    "named-doc": {"form", "file", "owner", "name", "index"},
    "vocabulary-role": {"form", "file", "owner", "name", "about", "about_imports"},
    "retirement-record": {"form", "file", "owner", "name"},
}
_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_DEF_OWNER = re.compile(r"^(?P<kind>[a-z]+) def (?P<name>[A-Za-z_][A-Za-z0-9_]*)$")
_PACKAGE_OWNER = re.compile(r"^package (?P<name>[A-Za-z_][A-Za-z0-9_]*)$")


class KernelVocabularyError(ValueError):
    """The admission document or a model home violates the governed contract."""


# ---------------------------------------------------------------------------
# Bounded lexical machinery (comment/quote-inert; not a SysML parser)
# ---------------------------------------------------------------------------


class _Source:
    """One model file: original text, a structure mask and its comment spans.

    The mask blanks comment interiors and both quoted-token forms (double
    quoted strings and single-quoted unrestricted names) with spaces, keeping
    offsets and newlines, so braces, semicolons or keywords inside comments or
    quoted tokens can never move a declaration boundary or supply code.
    """

    def __init__(self, relative: str, text: str) -> None:
        self.relative = relative
        self.text = text
        out: list[str] = []
        self.comments: list[tuple[int, int, str]] = []
        index = 0
        length = len(text)
        while index < length:
            if text.startswith("/*", index):
                end = text.find("*/", index + 2)
                if end == -1:
                    raise KernelVocabularyError(f"{relative}: unterminated comment")
                self.comments.append((index, end + 2, text[index + 2:end]))
                out.append("".join("\n" if c == "\n" else " " for c in text[index:end + 2]))
                index = end + 2
                continue
            if text.startswith("//", index):
                end = text.find("\n", index)
                end = length if end == -1 else end
                out.append(" " * (end - index))
                index = end
                continue
            char = text[index]
            if char in ('"', "'"):
                start = index
                index += 1
                while index < length:
                    if text[index] == "\\":
                        index += 2
                    elif text[index] == char:
                        index += 1
                        break
                    else:
                        index += 1
                else:
                    raise KernelVocabularyError(f"{relative}: unterminated quoted token")
                out.append(char + " " * (index - start - 2) + char)
                continue
            out.append(char)
            index += 1
        self.mask = "".join(out)
        depth = 0
        self.depth: list[int] = []
        for char in self.mask:
            self.depth.append(depth)
            depth += (char == "{") - (char == "}")
        if depth != 0:
            raise KernelVocabularyError(f"{relative}: unbalanced braces")

    # -- blocks ------------------------------------------------------------
    def _braced(self, header_end: int, label: str) -> tuple[int, int]:
        index = header_end
        while index < len(self.mask) and self.mask[index] not in "{;":
            index += 1
        if index >= len(self.mask) or self.mask[index] == ";":
            raise KernelVocabularyError(f"{self.relative}: {label} has no owned body")
        open_index = index
        target = self.depth[open_index]
        for close in range(open_index + 1, len(self.mask)):
            if self.mask[close] == "}" and self.depth[close] == target + 1:
                return open_index, close
        raise KernelVocabularyError(f"{self.relative}: {label} body is unterminated")

    def _unique(self, pattern: str, label: str, span: tuple[int, int] | None = None,
                direct: bool = False) -> re.Match[str]:
        start, end = span if span else (0, len(self.mask))
        base = self.depth[start] + 1 if span else 0
        matches = [
            match for match in re.finditer(pattern, self.mask[start:end])
            if not direct or self.depth[start + match.start()] == base
        ]
        if not matches:
            raise KernelVocabularyError(f"{self.relative}: {label} not found")
        if len(matches) > 1:
            raise KernelVocabularyError(f"{self.relative}: {label} is ambiguous ({len(matches)} live matches)")
        return matches[0]

    def owner_block(self, owner: str) -> tuple[int, int]:
        """Exactly one live ``package X`` or ``<kind> def X`` block."""
        package = _PACKAGE_OWNER.match(owner)
        if package:
            pattern = r"\bpackage\s+" + re.escape(package["name"]) + r"(?=\s*\{)"
        else:
            definition = _DEF_OWNER.match(owner)
            if not definition:
                raise KernelVocabularyError(f"{self.relative}: unsupported owner form {owner!r}")
            pattern = (r"(?m)^[ \t]*(?:(?:public|private|protected)\s+)?(?:abstract\s+)?"
                       + re.escape(definition["kind"]) + r"\s+def\s+"
                       + re.escape(definition["name"]) + r"\b")
        match = self._unique(pattern, owner)
        return self._braced(match.end(), owner)

    def defines(self, name: str) -> bool:
        return re.search(r"\bdef\s+" + re.escape(name) + r"\b", self.mask) is not None

    def names_documentation(self, name: str) -> bool:
        return re.search(r"\bdoc\s+" + re.escape(name) + r"\b", self.mask) is not None

    # -- annotations ---------------------------------------------------------
    def direct_annotations(self, block: tuple[int, int]) -> list[dict[str, Any]]:
        """Documentation and named comments at the block body's direct depth."""
        open_index, close = block
        base = self.depth[open_index] + 1
        found: list[dict[str, Any]] = []
        previous_end = open_index + 1
        for start, end, body in self.comments:
            if start <= open_index or end > close:
                continue
            if self.depth[start] != base:
                previous_end = max(previous_end, end)
                continue
            segment = self.mask[previous_end:start]
            cut = max(segment.rfind(";"), segment.rfind("{"), segment.rfind("}"))
            prefix = " ".join(segment[cut + 1:].split())
            previous_end = end
            doc = re.fullmatch(r"(?:(?:public|private|protected)\s+)?doc(?:\s+([A-Za-z_]\w*))?", prefix)
            if doc:
                found.append({"kind": "doc", "name": doc[1], "about": None, "body": body})
                continue
            comment = re.fullmatch(
                r"(?:(?:public|private|protected)\s+)?comment\s+(?!about\b)([A-Za-z_]\w*)"
                r"(?:\s+about\s+(.+))?",
                prefix,
            )
            if comment:
                about = [item.strip() for item in comment[2].split(",")] if comment[2] else []
                found.append({"kind": "comment", "name": comment[1], "about": about, "body": body})
        return found

    # -- records -------------------------------------------------------------
    def direct_record_usages(self, block: tuple[int, int], record_type: str) -> dict[str, tuple[int, int]]:
        open_index, close = block
        base = self.depth[open_index] + 1
        usages: dict[str, tuple[int, int]] = {}
        pattern = r"\b(?:item|part)\s+([A-Za-z_]\w*)\s*:\s*" + re.escape(record_type) + r"\s*(?=\{)"
        for match in re.finditer(pattern, self.mask[open_index:close]):
            position = open_index + match.start()
            if self.depth[position] != base:
                continue
            name = match[1]
            if name in usages:
                raise KernelVocabularyError(f"{self.relative}: duplicate record usage {name!r}")
            usages[name] = self._braced(open_index + match.end(), f"record {name}")
        return usages

    def record_fields(self, block: tuple[int, int], fields: tuple[str, ...], label: str) -> dict[str, str]:
        open_index, close = block
        base = self.depth[open_index] + 1
        values: dict[str, str] = {}
        for match in re.finditer(r"\battribute\s*:>>\s*([A-Za-z_]\w*)\s*=\s*", self.mask[open_index:close]):
            position = open_index + match.start()
            if self.depth[position] != base:
                continue
            key = match[1]
            value_start = open_index + match.end()
            if self.text[value_start:value_start + 1] == '"':
                value_end = value_start + 1
                while self.text[value_end] != '"':
                    value_end += 2 if self.text[value_end] == "\\" else 1
                rest = self.mask[value_end + 1:close].lstrip()
                if not rest.startswith(";"):
                    raise KernelVocabularyError(f"{self.relative}: {label}.{key} is not a single literal")
                val = self.text[value_start + 1:value_end]
            else:
                enum_match = re.match(r"([A-Za-z_]\w*::[A-Za-z_]\w*)\s*;", self.mask[value_start:close])
                allowed = RECORD_ENUM_VALUES.get(key)
                if not enum_match or not allowed or enum_match.group(1) not in allowed:
                    raise KernelVocabularyError(f"{self.relative}: {label}.{key} is not a String or allowed enum literal")
                val = allowed[enum_match.group(1)]
            if key in values:
                raise KernelVocabularyError(f"{self.relative}: {label}.{key} is assigned twice")
            values[key] = val
        if set(values) != set(fields):
            raise KernelVocabularyError(
                f"{self.relative}: {label} fields {sorted(values)} != {sorted(fields)}"
            )
        return values

    def carrier_ends(self, declaration: str) -> list[dict[str, str]]:
        block = self.owner_block(declaration)
        open_index, close = block
        base = self.depth[open_index] + 1
        ends = []
        for match in re.finditer(r"\bend\s+([A-Za-z_]\w*)\s*:\s*([A-Za-z_][\w:]*)\s*;", self.mask[open_index:close]):
            if self.depth[open_index + match.start()] == base:
                ends.append({"name": match[1], "type": match[2]})
        if len(ends) != 2:
            raise KernelVocabularyError(f"{self.relative}: {declaration} must own exactly two typed ends")
        return ends

    def specializes(self, declaration: str, target: str) -> bool:
        definition = _DEF_OWNER.match(declaration)
        if not definition:
            return False
        pattern = (r"(?m)^[ \t]*(?:(?:public|private|protected)\s+)?(?:abstract\s+)?"
                   + re.escape(definition["kind"]) + r"\s+def\s+"
                   + re.escape(definition["name"]) + r"\b")
        match = self._unique(pattern, declaration)
        header_end = match.end()
        while header_end < len(self.mask) and self.mask[header_end] not in "{;":
            header_end += 1
        header = self.mask[match.end():header_end]
        special = re.match(r"\s*(?::>|\bspecializes\b)\s*(.+)$", header, re.S)
        if not special:
            return False
        names = {item.strip().split("::")[-1] for item in special[1].split(",")}
        return target in names


def clean_body(body: str) -> str:
    """Cosmetic only: drop leading comment-continuation stars, collapse spaces."""
    lines = [re.sub(r"^\s*\*\s?", "", line) for line in body.splitlines()]
    return " ".join(" ".join(lines).split())


# ---------------------------------------------------------------------------
# Manifest
# ---------------------------------------------------------------------------


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise KernelVocabularyError(message)


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def _validate_home(identity: str, home: Any) -> None:
    _require(isinstance(home, dict), f"{identity}: home must be a mapping")
    form = home.get("form")
    _require(form in HOME_FORMS, f"{identity}: home.form must be one of {sorted(HOME_FORMS)}")
    _require(set(home) == _HOME_KEYS[form],
             f"{identity}: home keys {sorted(home)} != {sorted(_HOME_KEYS[form])}")
    _require(_nonempty(home["file"]) and ".." not in Path(home["file"]).parts
             and home["file"].startswith("textual-notation-of-model/"),
             f"{identity}: home.file must be a governed model path")
    owner = home["owner"]
    _require(isinstance(owner, str) and (_DEF_OWNER.match(owner) or _PACKAGE_OWNER.match(owner)),
             f"{identity}: home.owner must be 'package X' or '<kind> def X'")
    if form in ("named-doc", "vocabulary-role", "retirement-record"):
        _require(isinstance(home["name"], str) and _IDENT.match(home["name"]) is not None,
                 f"{identity}: home.name must be an identifier")
    if form in ("owned-doc", "named-doc"):
        _require(isinstance(home["index"], int) and not isinstance(home["index"], bool)
                 and home["index"] >= 0, f"{identity}: home.index must be a non-negative integer")
    if form == "vocabulary-role":
        _require(_PACKAGE_OWNER.match(owner) is not None,
                 f"{identity}: a vocabulary-role comment must be package-owned")
        _require(home["name"].endswith("VocabularyRole"),
                 f"{identity}: vocabulary-role names end in VocabularyRole")
        about = home["about"]
        _require(isinstance(about, list) and about and all(isinstance(a, str) and _IDENT.match(a) for a in about)
                 and len(set(about)) == len(about), f"{identity}: home.about must list unique identifiers")
        imports = home["about_imports"]
        _require(isinstance(imports, dict) and set(imports) <= set(about) and all(
            _nonempty(path) and path.startswith("textual-notation-of-model/") and ".." not in Path(path).parts
            for path in imports.values()),
            f"{identity}: home.about_imports maps about targets to their defining governed model file")
    if form == "retirement-record":
        _require(
            (home["file"] == SUCCESSOR_RECORDS_FILE and owner == f"package {SUCCESSOR_RECORDS_PACKAGE}")
            or (home["file"] == SUCCESSOR_FILE and owner == f"package {SUCCESSOR_PACKAGE}"),
            f"{identity}: retirement records live in {SUCCESSOR_RECORDS_PACKAGE}",
        )


def _validate_gates(identity: str, row: dict[str, Any]) -> None:
    gates = row["gates"]
    _require(isinstance(gates, list), f"{identity}: gates must be a list")
    seen = set()
    for gate in gates:
        _require(isinstance(gate, dict) and set(gate) == {"gate", "resolved_by"},
                 f"{identity}: each gate carries exactly gate and resolved_by")
        _require(isinstance(gate["gate"], str) and re.fullmatch(r"decision-\d+|row-blocker", gate["gate"]) is not None,
                 f"{identity}: gate must be decision-N or row-blocker")
        _require(gate["gate"] not in seen, f"{identity}: duplicate gate {gate['gate']}")
        seen.add(gate["gate"])
        refs = gate["resolved_by"]
        # A record archived at a release tag is cited as <tag>:<path>#fragment:
        # the format check accepts an optional release-YYYY-MM-DD: prefix. The
        # repository test (tests/test_kernel_vocabulary_projection.py) pins the
        # tag to release-2026-10-11 and resolves every citation there.
        _require(isinstance(refs, list) and refs and all(
            isinstance(ref, str) and re.fullmatch(
                r"(?:release-\d{4}-\d{2}-\d{2}:)?docs/[A-Za-z0-9_./-]+\.(?:md|yaml)#[A-Za-z0-9_.-]+", ref)
            and ".." not in ref for ref in refs), f"{identity}: resolved_by must list docs/ record fragments")
    obligations = row["forward_obligations"]
    _require(isinstance(obligations, list) and all(_nonempty(item) for item in obligations),
             f"{identity}: forward_obligations must list non-empty strings")
    _validate_discharges(identity, row)


def _validate_discharges(identity: str, row: dict[str, Any]) -> None:
    """The form of a discharged forward obligation: the obligation's text, the exact-SHA privileged
    ingestion run that produced its evidence (run id, Git commit, workflow, artifact), and each artifact
    file it cites (sha256) with the values the run reported under the cited keys. Every cited file records
    the run's commit. The artifact itself is not read here: it expires."""
    if DISCHARGED_OBLIGATIONS not in row:
        return
    records = row[DISCHARGED_OBLIGATIONS]
    _require(isinstance(records, list) and bool(records), f"{identity}: discharged_obligations must be a non-empty list")
    seen: set[str] = set()
    for record in records:
        _require(isinstance(record, dict) and set(record) == _DISCHARGE_KEYS,
                 f"{identity}: each discharged obligation carries exactly {', '.join(sorted(_DISCHARGE_KEYS))}")
        obligation = record["obligation"]
        _require(_nonempty(obligation) and obligation not in seen,
                 f"{identity}: discharged obligations must be unique non-empty strings")
        seen.add(obligation)
        _require(obligation not in row["forward_obligations"],
                 f"{identity}: an obligation is open or discharged, never both")
        run = record["run"]
        _require(isinstance(run, int) and not isinstance(run, bool) and run > 0,
                 f"{identity}: a discharge names the run id of the privileged ingestion")
        commit = record["git_commit"]
        _require(isinstance(commit, str) and re.fullmatch(r"[0-9a-f]{40}", commit) is not None,
                 f"{identity}: a discharge names the full 40-hex Git commit of its run")
        _require(record["workflow"] == PRIVILEGED_INGESTION_WORKFLOW,
                 f"{identity}: a discharge cites a run of {PRIVILEGED_INGESTION_WORKFLOW}")
        _require(record["artifact"] == PRIVILEGED_INGESTION_ARTIFACT.format(git_commit=commit),
                 f"{identity}: a discharge cites the artifact of its run's commit")
        evidence = record["evidence"]
        _require(isinstance(evidence, list) and bool(evidence), f"{identity}: a discharge cites its evidence")
        for item in evidence:
            _require(isinstance(item, dict) and set(item) == _EVIDENCE_KEYS
                     and isinstance(item["file"], str) and _EVIDENCE_FILE.fullmatch(item["file"]) is not None
                     and isinstance(item["sha256"], str) and re.fullmatch(r"[0-9a-f]{64}", item["sha256"]) is not None,
                     f"{identity}: each cited evidence file carries file, sha256 and values")
            values = item["values"]
            if isinstance(values, dict):
                for key, value in values.items():
                    if isinstance(key, str) and key.rsplit(".", 1)[-1] in {"passed", "closed"}:
                        _require(value is True, f"{identity}: cited evidence status must be literal true: {key}")
            _require(isinstance(values, dict) and bool(values) and all(
                isinstance(key, str) and _EVIDENCE_KEY.fullmatch(key) is not None
                and isinstance(value, (bool, int, str)) for key, value in values.items()),
                f"{identity}: cited evidence values map dotted keys to scalar values")
            revisions = [values[key] for key in ("git_commit", "git_revision") if key in values]
            _require(bool(revisions) and all(value == commit for value in revisions),
                     f"{identity}: each cited evidence file records the run's Git commit")
            _require(any(key.rsplit(".", 1)[-1] in {"passed", "closed"} for key in values),
                     f"{identity}: each cited evidence file cites a passed or closed result")


def _validate_row(row: Any) -> str:
    _require(isinstance(row, dict), "admitted rows must be mappings")
    identity = row.get("identity")
    _require(isinstance(identity, str) and _IDENT.match(identity) is not None, "admitted row missing identity")
    kind = row.get("semantic_kind")
    _require(kind in SEMANTIC_KINDS, f"{identity}: semantic_kind must be class or relationship")
    admission = row.get("admission_class")
    _require(admission in ADMISSION_CLASSES, f"{identity}: unknown admission_class {admission!r}")
    expected_kind = ADMISSION_CLASSES[admission]
    _require(expected_kind in (None, kind), f"{identity}: admission_class {admission} requires {expected_kind}")
    allowed = _COMMON_KEYS | {DISCHARGED_OBLIGATIONS} | (_CLASS_KEYS if kind == "class" else _RELATIONSHIP_KEYS)
    extra = set(row) - allowed
    _require(not extra, f"{identity}: unknown keys {sorted(extra)}")
    missing = _COMMON_KEYS - set(row)
    _require(not missing, f"{identity}: missing keys {sorted(missing)}")
    register = row["register"]
    _require(isinstance(register, dict) and set(register) == {"wave", "accounting"}
             and register["accounting"] in ACCOUNTING
             and (register["wave"] is None or re.fullmatch(r"W[2-6]|closure", str(register["wave"]))),
             f"{identity}: register must carry wave and accounting")
    _require((register["wave"] is None) == (register["accounting"] != "retained"),
             f"{identity}: only retained rows carry a register wave")
    _require(register["accounting"] != METHOD_ADMITTED or (kind, admission) in METHOD_ADMISSIONS,
             f"{identity}: a method-admitted row is a class definition or a vocabulary-only relationship")
    _require(row["boundary"] in BOUNDARIES, f"{identity}: unknown boundary")
    _validate_home(identity, row["home"])
    form = row["home"]["form"]
    _validate_gates(identity, row)
    if kind == "class":
        _require(form in ("owned-doc", "named-doc"), f"{identity}: classes need a definition documentation home")
        grounding = row.get("grounding")
        _require(isinstance(grounding, dict) and set(grounding) == {"kernel_mapping", "sub_class_of", "disjoint_with"},
                 f"{identity}: grounding carries kernel_mapping, sub_class_of and disjoint_with")
        mapping = grounding["kernel_mapping"]
        _require(isinstance(mapping, dict) and (
            (set(mapping) == {"file", "declaration"} and all(_nonempty(mapping[k]) for k in mapping)
             and _DEF_OWNER.match(mapping["declaration"]) is not None)
            or (set(mapping) == {"native"} and _nonempty(mapping["native"]))
            or (set(mapping) == {"external"} and _nonempty(mapping["external"]))),
            f"{identity}: kernel_mapping must be exactly file+declaration, native or external")
        _require(grounding["sub_class_of"] is None or _IDENT.match(str(grounding["sub_class_of"])) is not None,
                 f"{identity}: sub_class_of must be an identity or null")
        disjoint = grounding["disjoint_with"]
        _require(isinstance(disjoint, list) and all(_IDENT.match(str(x)) for x in disjoint),
                 f"{identity}: disjoint_with must list identities")
    else:
        if admission != "successor":
            relation = row.get("relation")
            _require(isinstance(relation, dict) and set(relation) == {"domain", "range", "semantic_strength"}
                     and _IDENT.match(str(relation["domain"])) and _IDENT.match(str(relation["range"]))
                     and (relation["semantic_strength"] is None or _nonempty(relation["semantic_strength"])),
                     f"{identity}: relation carries domain, range and semantic_strength")
        else:
            _require("relation" not in row, f"{identity}: successor end pairs come from the model records")
    has = {key: key in row for key in ("mechanics", "range_discriminator", "successor", "retired", "external_reference", "carrier")}
    _require(has["successor"] == (admission == "successor"), f"{identity}: successor block iff admission_class successor")
    _require(has["retired"] == (admission == "retired-name"), f"{identity}: retired block iff retired-name")
    _require(form == "retirement-record" if admission == "retired-name" else form != "retirement-record",
             f"{identity}: retired names (and only they) are homed by a retirement record")
    if admission == "relationship-runtime":
        _require(has["mechanics"], f"{identity}: runtime-mapped rows carry serializer mechanics")
    if has["mechanics"]:
        mechanics = row["mechanics"]
        _require(admission in ("relationship-runtime", "external-reference") and isinstance(mechanics, dict)
                 and _nonempty(mechanics.get("strategy")) and "semantic_strength" not in mechanics,
                 f"{identity}: mechanics need a strategy and no semantic_strength")
    if has["range_discriminator"]:
        disc = row["range_discriminator"]
        _require(isinstance(disc, dict) and set(disc) == {"kind", "lineage", "closure"} and disc["kind"] == "type-lineage",
                 f"{identity}: range_discriminator carries kind type-lineage, lineage and closure")
        for pin in [disc["lineage"], *disc["closure"]]:
            _require(isinstance(pin, dict) and set(pin) == {"file", "declaration"}
                     and _nonempty(pin["file"]) and _DEF_OWNER.match(str(pin["declaration"])) is not None,
                     f"{identity}: discriminator pins carry file and declaration")
        _require(len({(p["file"], p["declaration"]) for p in disc["closure"]}) == len(disc["closure"]) > 0,
                 f"{identity}: discriminator closure pins must be non-empty and unique")
    if has["external_reference"]:
        ref = row["external_reference"]
        _require(admission == "external-reference" and isinstance(ref, dict) and set(ref) == {"accepted_ref"}
                 and _nonempty(ref["accepted_ref"]), f"{identity}: external_reference carries accepted_ref")
    if admission == "external-reference":
        _require(row["boundary"] == "external-content", f"{identity}: external references keep the external-content boundary")
    if has["carrier"]:
        carrier = row["carrier"]
        _require(isinstance(carrier, dict) and set(carrier) == {"file", "declaration"}
                 and _nonempty(carrier["file"]) and str(carrier["declaration"]).startswith("connection def "),
                 f"{identity}: carrier carries file and a connection def declaration")
    if has["successor"]:
        successor = row["successor"]
        _require(isinstance(successor, dict) and set(successor) == {"records"}
                 and isinstance(successor["records"], list) and successor["records"]
                 and all(isinstance(r, str) and _IDENT.match(r) for r in successor["records"])
                 and len(set(successor["records"])) == len(successor["records"]),
                 f"{identity}: successor.records must list unique record usage names")
    if has["retired"]:
        retired = row["retired"]
        _require(isinstance(retired, dict)
                 and set(retired) in ({"successor", "successor_carrier", "direction"},
                                      {"successor", "successor_record", "direction"})
                 and _IDENT.match(str(retired["successor"]))
                 and _IDENT.match(str(retired.get("successor_carrier") or retired.get("successor_record") or ""))
                 and retired["direction"] in ("forward", "inverse"),
                 f"{identity}: retired carries successor, successor_carrier or successor_record, and direction")
    if row["boundary"] == "ple-no-configurator-authority":
        _require(admission in ("definition", "relationship-vocabulary"),
                 f"{identity}: PLE configuration rows stay vocabulary-only")
    return identity


def load_admission(path: Path) -> dict[str, Any]:
    """Load and shape-lock the governed batch-2 admission document."""
    import yaml

    if not path.is_file():
        raise KernelVocabularyError(f"batch-2 admission document missing: {path}")
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    _require(isinstance(document, dict), f"batch-2 admission document malformed: {path}")
    _require(document.get("schema") == ADMISSION_SCHEMA,
             f"batch-2 admission schema must be {ADMISSION_SCHEMA}: {document.get('schema')!r}")
    _require(_nonempty(document.get("status")), "batch-2 admission status is required")
    admitted = document.get("admitted")
    _require(isinstance(admitted, list) and bool(admitted), "batch-2 admitted rows are required (non-empty list)")
    seen: set[str] = set()
    for row in admitted:
        identity = _validate_row(row)
        _require(identity not in seen, f"{identity}: duplicate admitted identity")
        seen.add(identity)
    exceptions = document.get("exceptions")
    _require(isinstance(exceptions, list), "batch-2 exceptions must be a list (owner-visible, may be empty)")
    for entry in exceptions:
        _require(isinstance(entry, dict) and set(entry) == {"identity", "accounting", "reason"}
                 and _IDENT.match(str(entry["identity"])) and _nonempty(entry["reason"])
                 and entry["accounting"] in ("retained", "unregistered", "merged", "removed"),
                 "each exception carries identity, accounting and a non-empty reason")
        _require(entry["identity"] not in seen, f"{entry['identity']}: an exception cannot also be admitted")
    return document


def load_document(root: Path) -> dict[str, Any]:
    return load_admission(root / ADMISSION_PATH)


# ---------------------------------------------------------------------------
# Generation
# ---------------------------------------------------------------------------


class _Model:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.files: dict[str, _Source] = {}
        self.used: set[str] = set()

    def source(self, relative: str) -> _Source:
        if relative not in self.files:
            path = self.root / relative
            if ".." in Path(relative).parts or not path.is_file():
                raise KernelVocabularyError(f"governed model file missing: {relative}")
            self.files[relative] = _Source(relative, path.read_text(encoding="utf-8"))
        return self.files[relative]


def _successor_records(model: _Model) -> dict[str, Any]:
    if (model.root / SUCCESSOR_RECORDS_FILE).is_file():
        records_file = SUCCESSOR_RECORDS_FILE
        source = model.source(SUCCESSOR_RECORDS_FILE)
        package = source.owner_block(f"package {SUCCESSOR_RECORDS_PACKAGE}")
    else:
        records_file = SUCCESSOR_FILE
        source = model.source(SUCCESSOR_FILE)
        package = source.owner_block(f"package {SUCCESSOR_PACKAGE}")
    relations = {
        name: source.record_fields(span, SUCCESSOR_RECORD_FIELDS, name)
        for name, span in source.direct_record_usages(package, "TraceRelationRecord").items()
    }
    retirements = {
        name: source.record_fields(span, RETIREMENT_RECORD_FIELDS, name)
        for name, span in source.direct_record_usages(package, "RetiredRelationRecord").items()
    }
    versions = [
        source.record_fields(span, VERSION_RECORD_FIELDS, name)
        for name, span in source.direct_record_usages(package, "TraceVocabularyVersionRecord").items()
    ]
    _require(len(versions) == 1, f"{records_file}: exactly one TraceVocabularyVersionRecord usage is required")
    _require(versions[0]["version"] == SUCCESSOR_CONTRACT,
             f"{records_file}: successor version must be {SUCCESSOR_CONTRACT}")
    return {"relations": relations, "retirements": retirements, "version": versions[0]}


def _definition_text(model: _Model, row: dict[str, Any]) -> tuple[dict[str, Any], str]:
    identity = row["identity"]
    home = row["home"]
    source = model.source(home["file"])
    block = source.owner_block(home["owner"])
    annotations = source.direct_annotations(block)
    form = home["form"]
    if form in ("owned-doc", "named-doc"):
        name = home.get("name")
        docs = [a for a in annotations if a["kind"] == "doc" and a["name"] == (name if form == "named-doc" else None)]
        _require(len(docs) > home["index"],
                 f"{identity}: {home['owner']} owns no {'named ' + name if name else 'anonymous'} documentation at index {home['index']}")
        body = clean_body(docs[home["index"]]["body"])
        _require(bool(body), f"{identity}: {home['owner']} owns empty documentation")
        witness = {"source_file": home["file"], "owner": home["owner"], "form": form,
                   "documentation_name": name, "documentation_index": home["index"]}
        return {"documentation": body, "documentation_witness": witness,
                "documentation_observation": "model-owned-documentation"}, form
    if form == "vocabulary-role":
        comments = [a for a in annotations if a["kind"] == "comment" and a["name"] == home["name"]]
        _require(len(comments) == 1, f"{identity}: {home['owner']} must own exactly one comment {home['name']}")
        comment = comments[0]
        _require(comment["about"] == home["about"],
                 f"{identity}: {home['name']} annotates {comment['about']} not {home['about']}")
        for target in comment["about"]:
            other = home["about_imports"].get(target)
            if other is None:
                _require(source.defines(target) or source.names_documentation(target),
                         f"{identity}: about target {target} is not a definition or named documentation of {home['file']}")
                continue
            # Cross-file target: defined in the named file's single top-level
            # package, which the home file imports directly (wildcard or exact).
            defining = model.source(other)
            model.used.add(other)
            _require(defining.defines(target), f"{identity}: about target {target} is not defined in {other}")
            packages = [m[1] for m in re.finditer(r"\bpackage\s+([A-Za-z_]\w*)(?=\s*\{)", defining.mask)
                        if defining.depth[m.start()] == 0]
            _require(len(packages) == 1, f"{identity}: {other} must own exactly one top-level package")
            _require(re.search(r"\bimport\s+" + re.escape(packages[0]) + r"::(?:" + re.escape(target) + r"|\*)\s*;",
                               source.mask) is not None,
                     f"{identity}: {home['file']} does not import {packages[0]} for about target {target}")
        body = clean_body(comment["body"])
        _require(bool(body), f"{identity}: {home['name']} has an empty body")
        witness = {"source_file": home["file"], "owner": home["owner"], "form": form,
                   "comment_name": home["name"], "about": list(home["about"]),
                   "about_imports": dict(sorted(home["about_imports"].items()))}
        return {"documentation": body, "documentation_witness": witness,
                "documentation_observation": "model-owned-vocabulary-role"}, form
    raise KernelVocabularyError(f"{identity}: unsupported text home {form}")


def _representation(row: dict[str, Any]) -> tuple[str, str]:
    home = row["home"]
    if row["home"]["form"] in ("vocabulary-role", "retirement-record"):
        return FORM_REPRESENTATION[home["form"]]
    owner = home["owner"]
    definition = _DEF_OWNER.match(owner)
    if definition:
        keyword = definition["kind"]
        _require(keyword in REPRESENTATION_CLASSES, f"{row['identity']}: unsupported declaration kind {keyword!r}")
        return REPRESENTATION_CLASSES[keyword], API_METACLASSES[keyword]
    return FORM_REPRESENTATION["package-doc"]


def _end_pair(model: _Model, record_name: str, record: dict[str, str]) -> dict[str, Any]:
    if record["mechanism"] == "native-allocation" and not record["carrier"]:
        carrier_record: dict[str, Any] | None = None
    else:
        source = model.source(SUCCESSOR_FILE)
        carrier = f"connection def {record['carrier']}"
        ends = source.carrier_ends(carrier)
        carrier_record = {"source_file": SUCCESSOR_FILE, "declaration": carrier, "ends": ends}
    return {
        "record": record_name,
        "carrier": carrier_record,
        "mechanism": record["mechanism"],
        "semantic_strength": record["strength"],
        "source_class": record["sourceClass"],
        "target_class": record["targetClass"],
        "source_usage": record["sourceUsage"],
        "target_usage": record["targetUsage"],
        "inverse_navigation": record["inverse"] or None,
    }


def _external_profile(root: Path) -> dict[str, dict[str, Any]]:
    import yaml

    path = root / EXTERNAL_REFERENCE_PROFILE_PATH
    _require(path.is_file(), f"external-reference profile missing: {EXTERNAL_REFERENCE_PROFILE_PATH}")
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    entries = document.get("profile_entries") if isinstance(document, dict) else None
    _require(isinstance(entries, list), "external-reference profile has no profile_entries")
    return {str(entry.get("identity")): entry for entry in entries if isinstance(entry, dict)}


def _row_outputs(root: Path, model: _Model, row: dict[str, Any], successors: dict[str, Any],
                 external: dict[str, dict[str, Any]], inputs: set[str]) -> tuple[dict[str, Any], dict[str, Any]]:
    identity = row["identity"]
    admission = row["admission_class"]
    home = row["home"]
    inputs.add(home["file"])
    representation_class, metaclass = _representation(row)
    projection: dict[str, Any] = {
        "identity": identity,
        "semantic_kind": row["semantic_kind"],
        "admission_class": admission,
        "register_wave": row["register"]["wave"],
        "accounting": row["register"]["accounting"],
        "boundary": row["boundary"],
    }
    profile: dict[str, Any] = {
        "profile_identity": f"{PROFILE_SCHEMA}#{identity}",
        "for_concept": identity,
        "representation_class": representation_class,
        "binding_contract_echo": {"source_file": home["file"], "owner": home["owner"], "api_metaclass": metaclass},
        "witness_forms": [WITNESS_FORMS[home["form"]]],
    }
    if home["form"] == "retirement-record":
        retirement = successors["retirements"].get(home["name"])
        _require(retirement is not None, f"{identity}: retirement record {home['name']} not found")
        _require(retirement["predicate"] == identity,
                 f"{identity}: retirement record {home['name']} retires {retirement['predicate']}")
        projection["definition"] = {
            "documentation": retirement["reason"],
            "documentation_witness": {"source_file": home["file"], "owner": home["owner"],
                                      "form": "retirement-record", "record": home["name"]},
            "documentation_observation": "model-owned-retirement-record",
        }
    else:
        projection["definition"], _ = _definition_text(model, row)
    if row["semantic_kind"] == "class":
        grounding = row["grounding"]
        mapping = grounding["kernel_mapping"]
        if "file" in mapping:
            source = model.source(mapping["file"])
            source.owner_block(mapping["declaration"])
            inputs.add(mapping["file"])
            ground: dict[str, Any] = {"kernel_binding_contract": {"source_file": mapping["file"],
                                                                  "declaration": mapping["declaration"]}}
        elif "native" in mapping:
            ground = {"kernel_native": mapping["native"]}
        else:
            ground = {"kernel_external": mapping["external"]}
        ground["ontology_relations"] = {"sub_class_of": grounding["sub_class_of"],
                                        "disjoint_with": list(grounding["disjoint_with"])}
        ground["contract_source"] = (
            "kernel mapping kind and ontology relations: reviewed admission-manifest "
            "fields (manifest-held: the model does not carry them structurally, so the "
            "reviewed manifest is their authority); file mappings are resolved in the "
            "model by this generator; "
            + (METHOD_ADMITTED_SOURCE if row["register"]["accounting"] == METHOD_ADMITTED else
               "authored-ontology parity proven before its deletion: " + PARITY_EVIDENCE)
        )
        projection["grounding"] = ground
    if admission == "successor":
        names = row["successor"]["records"]
        matching = sorted(name for name, record in successors["relations"].items() if record["predicate"] == identity)
        _require(matching == sorted(names),
                 f"{identity}: model successor records {matching} != manifest {sorted(names)}")
        pairs = [_end_pair(model, name, successors["relations"][name]) for name in names]
        inverses = sorted({pair["inverse_navigation"] for pair in pairs if pair["inverse_navigation"]})
        projection["successor"] = {
            "contract": SUCCESSOR_CONTRACT,
            "version_supersedes": successors["version"]["supersedes"],
            "end_pairs": pairs,
            "inverse_navigation": inverses,
            "contract_source": "model successor relation records and carrier ends (generator-extracted)",
        }
        profile["successor_mechanics"] = [
            {"record": pair["record"], "mechanism": pair["mechanism"],
             "carrier": pair["carrier"]["declaration"] if pair["carrier"] else None,
             "source_usage": pair["source_usage"], "target_usage": pair["target_usage"]}
            for pair in pairs
        ]
    elif row["semantic_kind"] == "relationship":
        relation = row["relation"]
        projection["relation"] = {
            "domain": {"ontology_class": relation["domain"]},
            "range": {"ontology_class": relation["range"]},
            "canonical_direction": f"{relation['domain']} -> {relation['range']}",
            "semantic_strength": relation["semantic_strength"],
            "contract_source": (
                "domain/range/strength: reviewed admission-manifest fields "
                "(manifest-held, model-witnessed declaration: the model carries no "
                "structural domain/range, so the reviewed manifest is their authority); "
                + (METHOD_ADMITTED_SOURCE if row["register"]["accounting"] == METHOD_ADMITTED else
                   "authored-ontology parity proven before its deletion: " + PARITY_EVIDENCE)
            ),
        }
    if "carrier" in row:
        carrier = row["carrier"]
        source = model.source(carrier["file"])
        inputs.add(carrier["file"])
        projection["carrier"] = {"source_file": carrier["file"], "declaration": carrier["declaration"],
                                 "ends": source.carrier_ends(carrier["declaration"])}
    if "range_discriminator" in row:
        disc = row["range_discriminator"]
        lineage = disc["lineage"]
        lineage_source = model.source(lineage["file"])
        lineage_source.owner_block(lineage["declaration"])
        pkg_match = re.search(r"\bpackage\s+([A-Za-z][A-Za-z0-9_]*)\b", lineage_source.mask)
        _require(pkg_match is not None, f"{identity}: could not determine owning package for {lineage['file']}")
        owning_pkg = pkg_match.group(1)  # type: ignore[union-attr]
        inputs.add(lineage["file"])
        target = _DEF_OWNER.match(lineage["declaration"])["name"]  # type: ignore[index]
        for pin in disc["closure"]:
            source = model.source(pin["file"])
            inputs.add(pin["file"])
            _require(source.specializes(pin["declaration"], target),
                     f"{identity}: closure pin {pin['declaration']} does not specialize {target}")
            _require(re.search(r"\bimport\s+" + re.escape(owning_pkg) + r"::(?:" + re.escape(target) + r"|\*)\s*;",
                               source.mask) is not None,
                     f"{identity}: {pin['file']} does not import the owning kernel package {owning_pkg}")
        projection["relation"]["range"]["discriminator"] = {
            "kind": "type-lineage",
            "lineage": {"source_file": lineage["file"], "declaration": lineage["declaration"]},
            "closure": [{"source_file": p["file"], "declaration": p["declaration"]} for p in disc["closure"]],
            "rule": (
                "a target is in range iff its definition is in the specialization "
                "closure of the kernel lineage declaration, resolved through the "
                "governed kernel mapping; never by name, prefix or membership heuristic"
            ),
        }
    if "mechanics" in row:
        profile["serializer_mechanics"] = dict(row["mechanics"])
        profile["mechanics_source"] = (
            "reviewed admission-manifest field (representation mechanics, manifest-held: "
            "the model does not carry them, so the reviewed manifest is their authority); "
            "authored-ontology parity proven before its deletion: " + PARITY_EVIDENCE
        )
    if admission == "retired-name":
        retired = row["retired"]
        relations = successors["relations"]
        if "successor_record" in retired:
            rec_name = retired["successor_record"]
            rec = relations.get(rec_name)
            pairs = [rec] if rec is not None and rec["predicate"] == retired["successor"] else []
            _require(len(pairs) == 1,
                     f"{identity}: successor {retired['successor']} has no unique record {rec_name}")
            ref_key, ref_val = "successor_record", rec_name
            profile_ref = {"record": rec_name}
        else:
            pairs = [r for r in relations.values() if r["predicate"] == retired["successor"]
                     and r["carrier"] == retired["successor_carrier"]]
            _require(len(pairs) == 1,
                     f"{identity}: successor {retired['successor']} has no unique record over {retired['successor_carrier']}")
            ref_key, ref_val = "successor_carrier", retired["successor_carrier"]
            profile_ref = {"carrier": retired["successor_carrier"]}
        navigation = retired["successor"]
        if retired["direction"] == "inverse":
            _require(bool(pairs[0]["inverse"]), f"{identity}: an inverse retired name needs a successor inverse navigation")
            navigation = pairs[0]["inverse"]
        projection["retired"] = {
            "successor": retired["successor"],
            "successor_navigation": navigation,
            ref_key: ref_val,
            "direction": retired["direction"],
            "refusal": f"retired; use {navigation}",
            "retirement_record": row["home"]["name"],
            "rule": (
                "retired name (owner decision D4): no fact is answered under this name; "
                "the model retirement record is kept as history; query the successor"
            ),
        }
        profile["retired_resolution"] = {"successor": retired["successor"], "navigation": navigation,
                                         **profile_ref}
    if "external_reference" in row:
        entry = external.get(identity)
        _require(entry is not None, f"{identity}: not an entry of the accepted external-reference profile")
        _require(entry.get("accepted_ref") == row["external_reference"]["accepted_ref"],
                 f"{identity}: accepted_ref differs from the accepted external-reference profile")
        inputs.add(EXTERNAL_REFERENCE_PROFILE_PATH)
        profile["external_reference"] = {
            "profile": EXTERNAL_REFERENCE_PROFILE_PATH,
            "accepted_ref": entry["accepted_ref"],
            "representation_class": entry.get("representation_class"),
        }
    if row["boundary"] == "ple-no-configurator-authority":
        # True before and after the switch of ADR 0022: the YAML catalogue is the
        # configuration authority until the switch, the PLEML feature models from it.
        profile["configurator_authority"] = "none (configuration authority follows ADR 0022)"
    projection["support"] = SUPPORT[admission]
    projection["traversal"] = False
    projection["api_identity"] = "unclaimed"
    return projection, profile


def build_outputs(root: Path, document: dict[str, Any]) -> dict[str, Any]:
    model = _Model(root)
    successors = _successor_records(model)
    external = _external_profile(root) if any("external_reference" in r for r in document["admitted"]) else {}
    inputs: set[str] = {SUCCESSOR_FILE}
    if (root / SUCCESSOR_RECORDS_FILE).is_file():
        inputs.add(SUCCESSOR_RECORDS_FILE)
    # (cross-file about targets are added to model.used while rows are built)
    projection_rows = []
    profile_entries = []
    for row in document["admitted"]:
        projection, profile = _row_outputs(root, model, row, successors, external, inputs)
        projection_rows.append(projection)
        profile_entries.append(profile)
    inputs |= model.used
    projection_rows.sort(key=lambda item: item["identity"])
    profile_entries.sort(key=lambda item: item["for_concept"])
    exceptions = sorted(
        ({"identity": e["identity"], "accounting": e["accounting"], "reason": e["reason"]}
         for e in document["exceptions"]), key=lambda e: e["identity"])
    return {
        "admitted": sorted(row["identity"] for row in document["admitted"]),
        "projection_rows": projection_rows,
        "profile_entries": profile_entries,
        "exceptions": exceptions,
        "model_inputs": sorted(inputs),
    }


def collect_bound_inputs(root: Path, outputs: dict[str, Any]) -> dict[str, str]:
    """Legacy diagnostic input inventory; live construction emits no digest binding."""
    from de4sdv.semantic.authority_inventory import file_digest

    paths = {ADMISSION_PATH, MODULE_PATH, GENERATOR_PATH,
             AUTHORITY_INVENTORY_PATH, NATIVE_GROUNDING_MODULE_PATH, *outputs["model_inputs"]}
    bound: dict[str, str] = {}
    for relative in sorted(paths):
        _require((root / relative).is_file(), f"bound input missing: {relative}")
        bound[relative] = file_digest(root, relative)
    return bound


def build_artifact_pair(root: Path) -> dict[str, Any]:
    """Build the live pair from current admitted model sources, without Git pins."""
    document = load_document(root)
    outputs = build_outputs(root, document)
    projection = {
        "schema": PROJECTION_SCHEMA,
        "status": "admitted",
        "warning": WARNING,
        "scope": {
            "admission": "kernel-vocabulary admission (kernel-vocabulary-admission.yaml)",
            "admitted": outputs["admitted"],
            "exceptions": outputs["exceptions"],
            "note": (
                "no frozen O3 identity and no identity of another generated layer "
                "is admitted; exceptions are owner-visible and never silently fall back"
            ),
        },
        "rows": outputs["projection_rows"],
    }
    profile = {
        "schema": PROFILE_SCHEMA,
        "status": "admitted",
        "warning": WARNING,
        "entries": outputs["profile_entries"],
    }
    return {"projection": projection, "profile": profile}


def run_check_errors(root: Path) -> list[str]:
    """Require the live pair to equal deterministic regeneration byte-for-byte.

    Current admitted sources are validated even when artifacts are missing.
    Uncommitted model edits are allowed; missing or stale outputs are not.
    """
    from de4sdv.semantic.native_grounding_projection import canonical_json

    try:
        artifacts = build_artifact_pair(root)
    except KernelVocabularyError as exc:
        return [f"{ADMISSION_PATH}: {exc}"]
    errors: list[str] = []
    for key, relative in (("projection", PROJECTION_PATH), ("profile", PROFILE_PATH)):
        path = root / relative
        if not path.is_file():
            errors.append(
                f"{relative}: batch-2 definition artifact missing; run "
                "scripts/generate_definition_projection.py (regenerate and commit "
                "with the current sources)"
            )
        elif canonical_json(artifacts[key]).encode("utf-8") != path.read_bytes():
            errors.append(
                f"{relative}: committed {key} differs from regeneration from "
                "current inputs; run scripts/generate_definition_projection.py "
                "and commit the output with the source change "
                "(docs/guides/generated-semantic-assets.md)"
            )
    return errors
