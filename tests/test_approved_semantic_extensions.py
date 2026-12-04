"""Approved extensions are accounted model vocabulary, never closure claims.

O4 Wave C2: the authored ontology and the O1 inventory generator are gone.
Mappings are read from the model-built kernel contract, the documentation
observation from the generated definition-batch-2 projection row, and the
kernel accounting from the model-projection coverage gate.
"""
import json
from pathlib import Path
import re

import pytest

from de4sdv.semantic.model_contract import FROZEN_RECORD_IDENTITIES as MIGRATED_IDENTITIES
from model_contract_fixtures import model_contract

ROOT = Path(__file__).resolve().parents[1]
KERNEL_VOCABULARY_PROJECTION = "de4sdv/semantic/contract-data/kernel-vocabulary-projection.json"
TRACE_RECORDS = ("IncrementTraceObligations",)
TRACE_MODEL = "textual-notation-of-model/packages/methods/de4sdv/de4sdv_increment_workflow.sysml"
RELATIONSHIP_MODEL = "textual-notation-of-model/packages/methods/de4sdv/de4sdv_trace_vocabulary.sysml"
RECORDS_MODEL = "textual-notation-of-model/packages/methods/de4sdv/de4sdv_trace_contract_data.sysml"
RELATIONSHIP_EXTENSIONS = {
    "ArchitectureLayerAnchor": "metadata def ArchitectureLayerAnchor",
    "LogicalArchitecture": "metadata def LogicalArchitecture",
    "PhysicalRealization": "metadata def PhysicalRealization",
    "PhysicalEERealization": "metadata def PhysicalEERealization",
    "PhysicalSoftwareRealization": "metadata def PhysicalSoftwareRealization",
    "ValidationPlanningScenario": "occurrence def ValidationPlanningScenario",
    "RegulatorySource": "item def ControlledRegulatorySource",
    "ValidationPlanningAssociation": "connection def ValidationPlanningAssociation",
    "RegulatorySourceAssociation": "connection def RegulatorySourceAssociation",
}
EXTENSIONS = TRACE_RECORDS + tuple(RELATIONSHIP_EXTENSIONS)


def _observation(identity):
    rows = {r["identity"]: r for r in json.loads((ROOT / KERNEL_VOCABULARY_PROJECTION).read_text())["rows"]}
    definition = rows[identity]["definition"]
    assert isinstance(definition["documentation"], str) and definition["documentation"].strip(), identity
    return definition["documentation_observation"]


def test_historical_ontology_review_population_is_not_silently_expanded():
    review = json.loads((ROOT / "de4sdv/semantic/contract-data/ontology-review.json").read_text())
    rows = review["rows"]
    assert len(rows) == len({r["identity"] for r in rows}) == 93
    assert set(EXTENSIONS).isdisjoint(r["identity"] for r in rows)
    assert {r["identity"] for r in rows if r["o3_protected"]} == set(MIGRATED_IDENTITIES)


def test_a_later_review_supersedes_named_statements_and_keeps_the_rows_as_reviewed():
    """A later review is a ``superseding_reviews`` entry: it names the revision it
    reviewed, existing rows and the statements of them it supersedes. Everything
    else equals the integrated review archived at the release tag."""
    import subprocess

    review = json.loads((ROOT / "de4sdv/semantic/contract-data/ontology-review.json").read_text())
    archived = json.loads(subprocess.run(
        ["git", "show", "release-2026-10-11:docs/method-conformance/o4/ontology-review/integrated-review.json"],
        cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    assert {key: value for key, value in review.items() if key != "superseding_reviews"} == archived
    rows = {row["identity"]: row for row in review["rows"]}
    entries = review["superseding_reviews"]
    assert entries and len({entry["id"] for entry in entries}) == len(entries)
    for entry in entries:
        assert re.fullmatch(r"[0-9a-f]{40}", entry["reviewed_revision"]), entry["id"]
        assert entry["findings"], entry["id"]
        for finding in entry["findings"]:
            assert finding["statement"].strip() and finding["supersedes"], finding["identity"]
            for path in finding["supersedes"]:
                node = rows[finding["identity"]]
                for part in re.split(r"[.\[\]]+", path.rstrip("]")):
                    node = node[int(part)] if part.isdigit() else node[part]
    # The signal-mapping usage review (finding R9 of the #400 review) covers the cluster.
    signal = next(entry for entry in entries if entry["id"] == "signal-mapping-usage")
    assert {finding["identity"] for finding in signal["findings"]} == {
        "SystemToSoftwareSignalMappingCandidate", "LogicalToSoftwareSignalMappingRecord", "SignalMappingDisposition"}


def test_every_new_record_is_reviewed_and_model_mapped_without_waiving_coverage():
    """Every extension has a model-built mapping and a generated row, and
    coverage stays exact."""
    from de4sdv.semantic import model_projection_coverage as coverage
    contract = model_contract()
    for identity in EXTENSIONS:
        assert identity in contract.classes, identity
        assert _observation(identity) == "model-owned-documentation", identity
    report = coverage.build_report(ROOT)
    assert report["residual"] == [] and report["residual_declarations"] == []
    assert report["duplicates"] == [] and report["kernel_accounting_errors"] == []
    assert set(EXTENSIONS) <= {n for n, v in report["identities"].items() if v["status"] == "projected"}


@pytest.mark.parametrize("identity,declaration", RELATIONSHIP_EXTENSIONS.items())
def test_relationship_extension_is_ingestable_but_not_promoted(identity, declaration):
    contract = model_contract()
    assert identity in contract.classes
    assert contract.classes[identity]["kernel"] == {
        "file": RELATIONSHIP_MODEL, "declaration": declaration}
    assert _observation(identity) == "model-owned-documentation"
    assert identity not in MIGRATED_IDENTITIES


@pytest.mark.parametrize("identity,owner", [
    ("ValidationScenario", "ValidationPlanningScenario"),
])
def test_successor_endpoint_class_borrows_its_extension_pin(identity, owner):
    """Replaces the predecessor-native-mapping check: the model successor pins
    ValidationScenario to its unique extension specialization, while Function,
    LogicalElement and PhysicalElement resolve structurally via native ActionUsage
    and root-only ArchitectureLayerAnchor metadata."""
    contract = model_contract()
    assert contract.classes[identity]["kernel"] == contract.classes[owner]["kernel"]
    assert contract.lineage_pinned[identity] == owner


def test_all_successor_pins_can_route_from_real_ingestion_class_names():
    """Synthetic binding metadata proves wiring, not licensed ingestion/readback."""
    from types import SimpleNamespace
    from de4sdv.sysml_api.revisions import KernelElementBinding
    from de4sdv.semantic.trace_vocabulary_traversal import route_successor_bindings
    from model_contract_fixtures import model_facade

    contract = model_contract()
    profile = model_facade().profile
    pins = {**profile["classes"], **profile["carriers"]}
    bindings = []
    for pin in pins.values():
        # One ingestion binding per pin, under its owning (non-borrowed) class.
        matches = [name for name, row in contract.classes.items()
                   if row.get("kernel") == pin and name not in contract.lineage_pinned]
        assert len(matches) == 1, pin
        name = matches[0]
        bindings.append(KernelElementBinding(name, "synthetic-fixture-" + name,
            pin["file"], pin["declaration"]))
    supplied = SimpleNamespace(kernel_bindings=tuple(bindings))
    original = supplied.kernel_bindings
    index, routes = route_successor_bindings(profile, supplied)
    assert supplied.kernel_bindings == original
    assert {row.ontology_class for row in index.bindings} == set(pins)
    assert {row["profile_class"] for row in routes} == set(pins)
    actual = {row["profile_class"]: row["ingestion_class"] for row in routes}
    assert actual == {
        "Need": "Need", "Requirement": "Requirement",
        "ValidationScenario": "ValidationPlanningScenario", "RegulatorySource": "RegulatorySource",
        "hasValidationScenario": "ValidationPlanningAssociation",
        "hasRegulatorySource": "RegulatorySourceAssociation",
    }


@pytest.mark.parametrize("identity", TRACE_RECORDS)
def test_trace_extension_has_exact_model_mapping_without_runtime_admission(identity):
    contract = model_contract()
    assert contract.classes[identity]["kernel"] == {
        "file": TRACE_MODEL, "declaration": f"item def {identity}"}
    assert _observation(identity) == "model-owned-documentation"
    assert identity not in MIGRATED_IDENTITIES


@pytest.mark.parametrize("identity", ("TraceLink", "RequiredTraceChain"))
def test_historical_trace_identity_is_retained_but_not_a_successor_witness(identity):
    contract = model_contract()
    mapping = contract.classes[identity]["kernel"]
    assert set(mapping) == {"external"}
    assert "Historical pre-Topic-5" in mapping["external"]


def test_merged_trace_shell_is_refused_with_its_register_disposition():
    """O4 Wave C2 (owner decision D5): IncrementTraceabilityShell is refused."""
    from de4sdv.semantic.kernel_contract import RetiredIdentityError
    contract = model_contract()
    assert "IncrementTraceabilityShell" not in contract.classes
    with pytest.raises(RetiredIdentityError, match="merged into RequiredTraceChain"):
        contract.mapping("IncrementTraceabilityShell")


def test_reusable_stakeholder_roles_are_not_authority_grants():
    from de4sdv.semantic import model_projection_coverage as coverage
    prefix = "textual-notation-of-model/packages/methods/de4sdv/"
    text = (ROOT / prefix / "de4sdv_stakeholders.sysml").read_text()
    code = re.sub(r"/\*.*?\*/|//[^\n]*", " ", text, flags=re.S)
    roles = {
        "SafetyExpert", "SecurityExpert", "SystemArchitect", "SoftwareDeveloper",
        "HardwareDeveloper", "Maintainer", "Supplier", "ProjectManager",
        "RoadUser", "VehicleOccupant", "SystemsEngineer", "ProductLineEngineer",
        "ComplianceEngineer", "VerificationEngineer", "OpenSourceReviewer",
    }
    declarations = re.findall(r"\bpart def (\w+)\s*:>\s*Stakeholder\b", code)
    assert set(declarations) == roles
    assert len(declarations) == len(roles)
    assert not re.search(r"\bindividual\s+(?:part|item)\s+def\b", code)
    report = coverage.build_report(ROOT)
    assert not report["kernel_accounting_errors"]
    assert not report["residual_declarations"]


def test_the_retired_increment_stakeholder_relation_is_refused_and_unused():
    """HasStakeholder is retired: an increment's stakeholders are the native
    stakeholder members of its problem statement (incrementHasStakeholder
    reads them). The vocabulary-only relation, its carrier, its vocabulary
    role and its framing usages are gone from every model root, and the
    contract refuses the name with its register disposition."""
    from de4sdv.semantic.kernel_contract import RetiredIdentityError
    contract = model_contract()
    assert "hasStakeholder" not in contract.relationships
    assert "register disposition REMOVE" in contract.refused["hasStakeholder"]
    with pytest.raises(RetiredIdentityError, match="register disposition REMOVE"):
        contract.relationship_mapping("hasStakeholder")
    model_files = [path for root in ("textual-notation-of-model", "model-based-product-line-engineering")
                   for path in sorted((ROOT / root).rglob("*.sysml"))]
    assert len(model_files) > 50, "the scan must see the model files"
    for path in model_files:
        code = re.sub(r"/\*.*?\*/|//[^\n]*", " ", path.read_text(encoding="utf-8"), flags=re.S)
        assert not re.search(r"\b(?:HasStakeholder|hasStakeholderVocabularyRole)\b", code), path


def test_saf_adaptation_notices_are_bounded():
    kernel = ROOT / "textual-notation-of-model/packages/methods/de4sdv"
    roles = (kernel / "de4sdv_stakeholders.sysml").read_text()
    assert "c57bd42db60a00c51168f6aba8e2229ba0165b6c" in roles
    assert "not forbidden" in roles
    assert "locally adapted" in roles


def test_eight_adapted_and_seven_local_roles_remain_reusable():
    text = (ROOT / "textual-notation-of-model/packages/methods/de4sdv/de4sdv_stakeholders.sysml").read_text()
    local, adapted = text.split("// ─── Eight locally adapted GfSE SAF roles", 1)
    assert set(re.findall(r"part def (\w+) :> Stakeholder", local)) == {
        "RoadUser", "VehicleOccupant", "SystemsEngineer", "ProductLineEngineer",
        "ComplianceEngineer", "VerificationEngineer", "OpenSourceReviewer"}
    assert set(re.findall(r"part def (\w+) :> Stakeholder", adapted)) == {
        "SafetyExpert", "SecurityExpert", "SystemArchitect", "SoftwareDeveloper",
        "HardwareDeveloper", "Maintainer", "Supplier", "ProjectManager"}
    code = re.sub(r"/\*.*?\*/|//[^\n]*", " ", text, flags=re.S)
    assert not re.search(r"\bindividual\s+(?:part|item)\s+def", code)


def _constructor_record(name, kind, **values):
    """Small synthetic construction input, never a real-model fixture."""
    fields = "\n".join(
        f"    attribute :>> {key} = {value if '::' in value else json.dumps(value)};"
        for key, value in values.items()
    )
    return f"  item {name} : {kind} {{\n{fields}\n  }}\n"


@pytest.fixture
def successor_constructor_parts():
    return {
        "source": "  part def LeftRoot {}\n",
        "target": "  part def RightRoot {}\n",
        "carrier": ("  connection def SyntheticCarrier {\n"
                    "    end source : LeftRoot;\n    end target : RightRoot;\n  }\n"),
        "version": _constructor_record("version", "TraceVocabularyVersionRecord",
            version="synthetic/v1", supersedes="synthetic/previous"),
        "source_record": _class_pin("Left", RELATIONSHIP_MODEL, "part def LeftRoot"),
        "target_record": _class_pin("Right", RELATIONSHIP_MODEL, "part def RightRoot"),
        "relation": _constructor_record("relationship", "TraceRelationRecord",
            predicate="syntheticRelation", carrier="SyntheticCarrier",
            mechanism="TraceRelationMechanism::typedConnection",
            strength="TraceRelationStrength::validationPlanning", sourceClass="Left", targetClass="Right",
            sourceUsage="TraceEndpointUsageKind::PartUsage", targetUsage="TraceEndpointUsageKind::PartUsage",
            inverse=""),
    }


class _ClassPin(str):
    """Synthetic class pin: renders as no model text at all.

    Class identities are projection-layer class mappings, never records inside
    the model; the constructor passes these pins as ``class_pins``.
    """

    def __new__(cls, identity, file, declaration):
        pin = super().__new__(cls, "")
        pin.identity, pin.file, pin.declaration = identity, file, declaration
        return pin


def _class_pin(identity, file, declaration):
    return _ClassPin(identity, file, declaration)


_PINS_KEY = "__class_pins__"


def _constructor_model(parts, *extra_pins):
    """Synthetic model text plus the ontology pins carried by its parts."""
    pins = [part for part in (*parts.values(), *extra_pins) if isinstance(part, _ClassPin)]
    return _SourcedModel("package DE4SDV_TraceVocabulary {\n" + "".join(parts.values()) + "}\n",
                         pins)


class _SourcedModel(str):
    """Model text that remembers its synthetic ontology pins across str edits."""

    def __new__(cls, text, pins):
        model = super().__new__(cls, text)
        model.pins = list(pins)
        return model

    def replace(self, *args):
        return _SourcedModel(str.replace(self, *args), self.pins)

    def __add__(self, other):
        return _SourcedModel(str(self) + str(other), self.pins)

    def with_pins(self, *pins):
        return _SourcedModel(str(self), self.pins + list(pins))


def _synthetic_constructor(monkeypatch, sources, reads=None):
    """Overlay synthetic sources and extract the trace contract from them.

    ``reads`` (a list), when given, collects the overlaid sources the
    constructor read, so a test can see which pin files it consulted.
    """
    from de4sdv.semantic import trace_vocabulary_contract as construction
    original_text, original_bytes = Path.read_text, Path.read_bytes
    pins = {pin.identity: {"file": pin.file, "declaration": pin.declaration}
            for pin in getattr(sources[RELATIONSHIP_MODEL], "pins", [])}
    sources = {path: str(text) for path, text in sources.items()}
    if RECORDS_MODEL not in sources and RELATIONSHIP_MODEL in sources:
        sources[RECORDS_MODEL] = sources[RELATIONSHIP_MODEL].replace(
            "package DE4SDV_TraceVocabulary", "package DE4SDV_TraceContractData", 1)
    overlays = {ROOT / path: text for path, text in sources.items()}

    def read_text(path, *args, **kwargs):
        if path in overlays and reads is not None:
            reads.append(Path(path).relative_to(ROOT).as_posix())
        return overlays[path] if path in overlays else original_text(path, *args, **kwargs)

    def read_bytes(path, *args, **kwargs):
        return overlays[path].encode() if path in overlays else original_bytes(path, *args, **kwargs)

    with monkeypatch.context() as scoped:
        scoped.setattr(Path, "read_text", read_text)
        scoped.setattr(Path, "read_bytes", read_bytes)
        return construction.extract_contract(ROOT, class_pins=pins)


@pytest.mark.parametrize("fragment", ["version", "carrier", "source", "target"])
def test_successor_constructor_rejects_foreign_owner(monkeypatch, successor_constructor_parts, fragment):
    parts = successor_constructor_parts
    baseline = _synthetic_constructor(monkeypatch, {RELATIONSHIP_MODEL: _constructor_model(parts)})
    assert baseline["schema"] == "synthetic/v1"
    assert baseline["carriers"]["syntheticRelation"]["declaration"] == "connection def SyntheticCarrier"
    parts[fragment] = "  part def ForeignOwner {\n" + parts[fragment] + "  }\n"
    with pytest.raises(ValueError):
        _synthetic_constructor(monkeypatch, {RELATIONSHIP_MODEL: _constructor_model(parts)})


def test_successor_constructor_package_prefix_is_not_governed_identity(monkeypatch, successor_constructor_parts):
    parts = {"version": successor_constructor_parts["version"]}
    model = _constructor_model(parts)
    assert _synthetic_constructor(monkeypatch, {RELATIONSHIP_MODEL: model})["schema"] == "synthetic/v1"
    model = model.replace("package DE4SDV_TraceVocabulary {",
                          "package DE4SDV_TraceVocabulary::Foreign {")
    with pytest.raises(ValueError, match="missing governed successor package"):
        _synthetic_constructor(monkeypatch, {RELATIONSHIP_MODEL: model})


@pytest.fixture
def successor_qualified_sources(successor_constructor_parts):
    parts = successor_constructor_parts
    parts["source"] = parts["target"] = ""
    parts["source_record"] = _class_pin("Left", "pins/source.sysml", "part def SourceRoot")
    parts["target_record"] = _class_pin("Right", "pins/target.sysml", "part def TargetRoot")
    parts["carrier"] = ("  connection def SyntheticCarrier {\n"
        "    end source : CanonicalSource::SourceRoot;\n"
        "    end target : CanonicalTarget::TargetRoot;\n  }\n")
    return {
        RELATIONSHIP_MODEL: _constructor_model(parts),
        "pins/source.sysml": "package CanonicalSource {\n  part def SourceRoot {}\n}\n",
        "pins/target.sysml": "package CanonicalTarget {\n  part def TargetRoot {}\n}\n",
        "pins/foreign.sysml": "package Foreign {\n  part def TargetRoot {}\n}\n",
    }


@pytest.mark.parametrize("target_type", ["Foreign::TargetRoot", "Missing::TargetRoot"])
def test_successor_constructor_rejects_foreign_qualified_pin(monkeypatch, successor_qualified_sources, target_type):
    sources = successor_qualified_sources
    reads = []
    baseline = _synthetic_constructor(monkeypatch, sources, reads)
    assert baseline["classes"]["Right"] == {
        "file": "pins/target.sysml", "declaration": "part def TargetRoot"}
    assert "pins/foreign.sysml" not in reads
    sources[RELATIONSHIP_MODEL] = sources[RELATIONSHIP_MODEL].replace(
        "CanonicalTarget::TargetRoot", target_type)
    with pytest.raises(ValueError, match="carrier endpoint pin mismatch"):
        _synthetic_constructor(monkeypatch, sources)


@pytest.mark.parametrize("fragment", ["version", "carrier"])
def test_successor_constructor_refuses_live_duplicate_outside_package(monkeypatch, successor_constructor_parts, fragment):
    parts = successor_constructor_parts
    model = _constructor_model(parts) + "package Foreign {\n" + parts[fragment] + "}\n"
    with pytest.raises(ValueError, match="ambiguous live declaration"):
        _synthetic_constructor(monkeypatch, {RELATIONSHIP_MODEL: model})


@pytest.mark.parametrize("mode", ["no_import", "comment_import", "nested_import", "local_shadow"])
def test_successor_constructor_bare_type_requires_canonical_scope(monkeypatch, successor_qualified_sources, mode):
    sources = successor_qualified_sources
    model = sources[RELATIONSHIP_MODEL].replace("CanonicalTarget::TargetRoot", "TargetRoot")
    imported = model.replace("{\n", "{\n  private import CanonicalTarget::*;\n", 1)
    assert _synthetic_constructor(monkeypatch, {**sources, RELATIONSHIP_MODEL: imported})["classes"]["Right"]["file"] == "pins/target.sysml"
    if mode == "comment_import":
        model = model.replace("{\n", "{\n  /* private import CanonicalTarget::*; */\n", 1)
    elif mode == "nested_import":
        model = model.replace("{\n", "{\n  part def ForeignOwner { private import CanonicalTarget::*; }\n", 1)
    elif mode == "local_shadow":
        model = imported.replace("{\n", "{\n  part def TargetRoot {}\n", 1)
    sources[RELATIONSHIP_MODEL] = model
    with pytest.raises(ValueError, match="carrier endpoint pin mismatch"):
        _synthetic_constructor(monkeypatch, sources)


def test_successor_constructor_refuses_competing_known_imported_homonym(monkeypatch, successor_qualified_sources):
    """R4-adj: two known pinned homonyms in direct import scope make a bare end ambiguous."""
    sources = successor_qualified_sources
    foreign_pin = _class_pin("ForeignRight", "pins/foreign.sysml", "part def TargetRoot")
    competing = sources[RELATIONSHIP_MODEL].replace(
        "{\n", "{\n  private import CanonicalTarget::*;\n  private import Foreign::*;\n", 1
    ).with_pins(foreign_pin)
    # Both pinned definitions are known and imported; the qualified spelling still admits.
    reads = []
    qualified = _synthetic_constructor(monkeypatch, {**sources, RELATIONSHIP_MODEL: competing}, reads)
    assert qualified["classes"]["Right"] == {
        "file": "pins/target.sysml", "declaration": "part def TargetRoot"}
    # The competing pin is known (its file is read) but is not a profile endpoint class.
    assert "ForeignRight" not in qualified["classes"]
    assert "pins/foreign.sysml" in reads
    # The supported bare spelling cannot uniquely identify the canonical pin: refuse it.
    bare = competing.replace("CanonicalTarget::TargetRoot", "TargetRoot")
    with pytest.raises(ValueError, match="carrier endpoint pin mismatch"):
        _synthetic_constructor(monkeypatch, {**sources, RELATIONSHIP_MODEL: bare})


def test_successor_constructor_bare_type_uniqueness_is_bounded_to_known_imports(
        monkeypatch, successor_qualified_sources):
    """R4-adj boundary: only known pins visible by direct import can compete."""
    sources = successor_qualified_sources
    foreign_pin = _class_pin("ForeignRight", "pins/foreign.sysml", "part def TargetRoot")
    # The competing pin is known but its package is not imported: the bare end stays canonical.
    model = sources[RELATIONSHIP_MODEL].replace(
        "{\n", "{\n  private import CanonicalTarget::*;\n", 1).with_pins(foreign_pin)
    model = model.replace("CanonicalTarget::TargetRoot", "TargetRoot")
    assert _synthetic_constructor(monkeypatch, {**sources, RELATIONSHIP_MODEL: model})["classes"]["Right"] == {
        "file": "pins/target.sysml", "declaration": "part def TargetRoot"}
    # The competing package is imported but no competing pin is known: bounded, no resolver.
    model = sources[RELATIONSHIP_MODEL].replace(
        "{\n", "{\n  private import CanonicalTarget::*;\n  private import Foreign::*;\n", 1)
    model = model.replace("CanonicalTarget::TargetRoot", "TargetRoot")
    assert _synthetic_constructor(monkeypatch, {**sources, RELATIONSHIP_MODEL: model})["classes"]["Right"] == {
        "file": "pins/target.sysml", "declaration": "part def TargetRoot"}


@pytest.mark.parametrize("qualified", [True, False])
def test_successor_constructor_known_qualified_identity_cannot_choose_between_files(
        monkeypatch, successor_qualified_sources, qualified):
    sources = successor_qualified_sources
    sources["pins/foreign.sysml"] = sources["pins/target.sysml"]
    competing_pin = _class_pin("ForeignRight", "pins/foreign.sysml", "part def TargetRoot")
    model = sources[RELATIONSHIP_MODEL].replace(
        "{\n", "{\n  private import CanonicalTarget::*;\n", 1).with_pins(competing_pin)
    if not qualified:
        model = model.replace("CanonicalTarget::TargetRoot", "TargetRoot")
    with pytest.raises(ValueError, match="carrier endpoint pin mismatch"):
        _synthetic_constructor(monkeypatch, {**sources, RELATIONSHIP_MODEL: model})


def test_successor_constructor_local_bare_identity_cannot_choose_between_files(
        monkeypatch, successor_constructor_parts):
    competing_pin = _class_pin("ForeignLeft", "pins/foreign.sysml", "part def LeftRoot")
    model = _constructor_model(successor_constructor_parts, competing_pin)
    sources = {RELATIONSHIP_MODEL: model,
               "pins/foreign.sysml": "package DE4SDV_TraceVocabulary {\n  part def LeftRoot {}\n}"}
    with pytest.raises(ValueError, match="carrier endpoint pin mismatch"):
        _synthetic_constructor(monkeypatch, sources)
