"""Kernel definition homes: source/typing checks, not licensed Syside evidence."""
from pathlib import Path
import re

import pytest


from de4sdv.semantic.authority_inventory import declaration_block, normalize_text
from model_contract_fixtures import (model_contract,
                                     owned_definition_documentation)

ROOT = Path(__file__).resolve().parents[1]
KERNEL = "textual-notation-of-model/packages/methods/de4sdv/"
REQUIREMENTS_KERNEL = KERNEL + "de4sdv_requirements_kernel.sysml"
MIDDLEWARE = "textual-notation-of-model/packages/shared-assets/verification/platform_software_verification.sysml"
AEBS = "textual-notation-of-model/packages/shared-assets/verification/"
# D4 population (owner decision 2026-10-06): exactly these eight AEBS definitions.
AEBS_EVIDENCE_CONTRACTS = {
    AEBS + "aebs_override_verification.sysml": "OverrideEvidenceContract",
    AEBS + "aebs_degraded_input_verification.sysml": "DegradedInputEvidenceContract",
    AEBS + "aebs_bicycle_verification.sysml": "BicycleEvidenceContract",
    AEBS + "aebs_evidence.sysml": "NominalEvidenceContractRequirement",
    AEBS + "aebs_regulatory_criterion_verification.sysml": "RegulatoryCriterionEvidenceContract",
    AEBS + "aebs_non_activation_verification.sysml": "NonActivationEvidenceContract",
    AEBS + "aebs_pedestrian_verification.sysml": "PedestrianEvidenceContract",
    AEBS + "aebs_partial_intervention_verification.sysml": "PartialInterventionEvidenceContract",
}


def test_acceptance_criterion_has_kernel_home_and_middleware_specialization():
    text = (ROOT / REQUIREMENTS_KERNEL).read_text()
    block, bodyless = declaration_block(text, "requirement def AcceptanceCriterion")
    assert block and not bodyless, "D2 requires a kernel requirement definition"
    assert model_contract().classes["AcceptanceCriterion"]["kernel"] == {
        "file": REQUIREMENTS_KERNEL, "declaration": "requirement def AcceptanceCriterion"
    }
    # This cleanup retires copied-definition equality, not ownership or requirement typing.
    assert owned_definition_documentation(text, "requirement def AcceptanceCriterion").strip()
    assert "de4sdv.acceptance.maintainer-decision.v1" in block
    middleware = re.sub(r"/\*.*?\*/|//[^\n]*", "", (ROOT / MIDDLEWARE).read_text(), flags=re.S)
    header = re.search(r"requirement\s+def\s+MiddlewareAcceptanceCriterion\s*:>\s*([^;{]+)", middleware)
    assert header and "AcceptanceCriterion" in {s.strip() for s in header[1].split(",")}


def test_evidence_contract_is_a_planning_requirement_and_slices_are_typed():
    text = (ROOT / REQUIREMENTS_KERNEL).read_text()
    block, bodyless = declaration_block(text, "requirement def EvidenceContract")
    assert block and not bodyless, "D4 requires a kernel requirement definition"
    assert model_contract().classes["EvidenceContract"]["kernel"] == {
        "file": REQUIREMENTS_KERNEL, "declaration": "requirement def EvidenceContract"
    }
    # This cleanup retires copied-definition equality, not ownership or requirement typing.
    assert owned_definition_documentation(text, "requirement def EvidenceContract").strip()
    for path, declaration in AEBS_EVIDENCE_CONTRACTS.items():
        source = re.sub(r"/\*.*?\*/|//[^\n]*", "", (ROOT / path).read_text(), flags=re.S)
        header = re.search(r"requirement\s+def\s+" + declaration + r"\s*:>\s*([^;{]+)", source)
        assert header and "EvidenceContract" in {s.strip() for s in header[1].split(",")}, declaration
        # Direct import of the owning kernel member (accepted form), no name borrowing.
        assert re.search(r"private\s+import\s+DE4SDV_RequirementsKernel::(?:EvidenceContract|\*)\s*;", source), path
    # Owner decision 2026-10-06: the middleware acceptance criterion is an
    # AcceptanceCriterion only, never an evidence contract.
    source = re.sub(r"/\*.*?\*/|//[^\n]*", "", (ROOT / MIDDLEWARE).read_text(), flags=re.S)
    header = re.search(r"requirement\s+def\s+MiddlewareAcceptanceCriterion\s*:>\s*([^;{]+)", source)
    assert header and "EvidenceContract" not in {s.strip() for s in header[1].split(",")}
    assert "AcceptanceCriterion" in {s.strip() for s in header[1].split(",")}
    # Claims/arguments/counterclaims do not become evidence contracts by name.
    for declaration in ("MiddlewareClaim", "MiddlewareAssuranceArgument", "MiddlewareCounterClaim"):
        header = re.search(r"item\s+def\s+" + declaration + r"\s*:>\s*([^;{]+)", source)
        assert header and "EvidenceContract" not in {s.strip() for s in header[1].split(",")}


def test_evaluation_scope_has_no_unused_exclusion_record_definition():
    path = KERNEL + "de4sdv_method_conformance.sysml"
    text = (ROOT / path).read_text()
    block, _ = declaration_block(text, "item def MethodEvaluationScope")
    active = re.sub(r"/\*.*?\*/|//[^\n]*", "", block, flags=re.S)
    assert "MethodEvaluationExclusion" not in active
    assert "item def MethodEvaluationExclusion" not in text
    assert path not in model_contract().exclusions
    # Existing Python value representation remains compatible; no consumer rewiring.
    from de4sdv.semantic.method_contract import MethodEvaluationScope
    scope = MethodEvaluationScope("INC-SYNTHETIC", frozenset(), frozenset(), frozenset(), {}, {"excluded-id": "outside this slice"})
    assert scope.exclusions == {"excluded-id": "outside this slice"}


def _disjoint_pairs(active):
    """Checked-constraint disjointness pairs: ``part def A`` asserting
    ``not (that istype B)`` in its own body."""
    pairs = []
    for match in re.finditer(r"\bpart\s+def\s+(\w+)[^;{]*\{", active):
        depth, end = 1, match.end()
        while depth and end < len(active):
            depth += {"{": 1, "}": -1}.get(active[end], 0)
            end += 1
        body = active[match.end():end - 1]
        for other in re.findall(
            r"\bassert\s+constraint\s+\w+\s*\{\s*not\s*\(\s*that\s+istype\s+(\w+)\s*\)\s*\}", body
        ):
            pairs.append((match[1], other))
    return pairs


MODEL_ROOTS = (
    "textual-notation-of-model",
    "model-based-product-line-engineering/product-models",
    "model-based-product-line-engineering/scoping",
    "model-based-product-line-engineering/feature-models",
    "model-based-product-line-engineering/feature-configurations",
)
_TYPING_END = re.compile(r":>>?|::>|\bsubsets\b|\bredefines\b|\breferences\b|\bdefault\b|:=")
_PART_USAGE = re.compile(
    r"\bpart\s+(?!def\b)(?:(?::>>|\bredefines\b)\s*)?(\w+)?\s*(?:\[[^\]]*\]\s*)?"
    r"(?::(?![>:])|\bdefined\s+by\b)\s*([^;{=]+)"
)


def _active(text):
    """Source text without comments; documentation bodies are comments too."""
    return re.sub(r"/\*.*?\*/|//[^\n]*", "", text, flags=re.S)


def _type_names(declared):
    """Short type names from a typing or specialization list.

    Qualified names, multiplicities, ``ordered``/``nonunique`` and anything
    after the typing list (subsetting, redefinition, values) are removed.
    """
    names = set()
    for item in _TYPING_END.split(declared, maxsplit=1)[0].split(","):
        item = re.sub(r"\[[^\]]*\]|\bordered\b|\bnonunique\b", "", item).strip()
        if item:
            names.add(item.split("::")[-1].strip())
    return names


def _part_def_parents(active):
    parents = {}
    for match in re.finditer(r"\bpart\s+def\s+(\w+)\s*(?::>|\bspecializes\b)\s*([^;{]+)", active):
        parents.setdefault(match[1], set()).update(_type_names(match[2]))
    return parents


def _typed_part_usages(active, parents):
    """(usage name, transitive type closure) for each typed part usage."""
    for usage in _PART_USAGE.finditer(active):
        types = _type_names(usage[2])
        pending = list(types)
        while pending:
            for parent in parents.get(pending.pop(), set()) - types:
                types.add(parent)
                pending.append(parent)
        yield usage[1] or "<anonymous>", types


def _disjoint_typing_violations(*texts):
    """Bounded static probe of checked disjointness + part typing/lineage.

    Disjoint pairs and specialization chains are collected across all given
    sources, so a chain declared in one file is resolved for usages in
    another. Typing through subsetting or redefinition of another usage is
    not followed. This is not a SysML compiler or a production query-time
    source parser.
    """
    actives = [_active(text) for text in texts]
    joined = "\n".join(actives)
    pairs = _disjoint_pairs(joined)
    parents = _part_def_parents(joined)
    violations = []
    for active in actives:
        for name, types in _typed_part_usages(active, parents):
            for a, b in pairs:
                entry = (name, *sorted((a, b)))
                if {a, b} <= types and entry not in violations:
                    violations.append(entry)
    return violations


def _usages_typed_by(type_name, *texts):
    joined = "\n".join(_active(text) for text in texts)
    parents = _part_def_parents(joined)
    return [name for name, types in _typed_part_usages(joined, parents) if type_name in types]


def _model_texts():
    """Every .sysml file in the roots that licensed validation checks, without their fixtures."""
    texts = []
    for root in MODEL_ROOTS:
        files = [path for path in sorted((ROOT / root).rglob("*.sysml"))
                 if "fixtures" not in path.relative_to(ROOT / root).parts]
        assert files, f"no .sysml files under {root}"
        texts.extend(path.read_text(encoding="utf-8") for path in files)
    return texts


def test_common_capability_feature_disjointness_is_checked_on_both_definitions():
    """Owner decision 7 fallback: licensed Syside rejected the standalone KerML
    ``disjoining`` in a SysML package, so the axiom is a checked constraint."""
    source = (ROOT / (KERNEL + "de4sdv_product_line.sysml")).read_text()
    active = re.sub(r"/\*.*?\*/|//[^\n]*", "", source, flags=re.S)
    assert "disjoining" not in active
    assert set(_disjoint_pairs(active)) == {
        ("CommonProductLineCapability", "ProductLineFeatureCandidate"),
        ("ProductLineFeatureCandidate", "CommonProductLineCapability"),
    }, "Decision 7 requires the symmetric checked constraint"
    assert _disjoint_typing_violations(source) == []
    prefix, suffix = source.rsplit("}", 1)
    # Keep the synthetic members in the actual declaring package, so this
    # negative does not depend on unresolved root-level short-name typing.
    def with_members(members):
        return prefix + "\n" + members + "\n}" + suffix

    negative = with_members("part impossible : CommonProductLineCapability, ProductLineFeatureCandidate;")
    expected = [("impossible", "CommonProductLineCapability", "ProductLineFeatureCandidate")]
    assert _disjoint_typing_violations(negative) == expected
    assert _disjoint_typing_violations(with_members("/* part impossible : CommonProductLineCapability, ProductLineFeatureCandidate; */")) == []
    unchecked = negative.replace("assert constraint notAFeatureCandidate", "/* x */ constraint notAFeatureCandidate")
    unchecked = unchecked.replace("assert constraint notACommonCapability", "/* x */ constraint notACommonCapability")
    assert _disjoint_typing_violations(unchecked) == []
    inherited = with_members("part def Common :> CommonProductLineCapability;"
                             "\npart def Feature :> ProductLineFeatureCandidate;"
                             "\npart impossible : Common, Feature;")
    assert _disjoint_typing_violations(inherited) == expected
    assert _disjoint_typing_violations(with_members("part valid : CommonProductLineCapability;")) == []


def test_no_model_usage_is_typed_as_both_common_capability_and_feature_candidate():
    """Decision 7 across every model root the licensed check validates.

    Licensed Syside accepts the checked constraints; whether it evaluates them
    against usages is not established, so this probe guards the whole model.
    """
    kernel = (ROOT / (KERNEL + "de4sdv_product_line.sysml")).read_text()
    texts = _model_texts()
    assert len(texts) >= 50, "model scan unexpectedly small"
    # Non-vacuity: real product-line usages are classified on both sides,
    # through specialization chains declared in other files.
    common = _usages_typed_by("CommonProductLineCapability", *texts)
    features = _usages_typed_by("ProductLineFeatureCandidate", *texts)
    # The scope owns vehicle-target AEBS once. Retired framing and problem
    # statements must not supply extra common capabilities to this check.
    assert sorted(common) == sorted([
        "vehicleTargetAEBS", "autowareApplication", "linuxROS2AutowareRuntime",
        "currentSensingBaseline", "protectedEmergencyCommandPathIndependence", "driverHMIDisplay",
    ])
    assert sorted(features) == sorted([
        "autoE2EDrivingStack", "visionPilotDrivingStack", "hmiGuestExecutionDomain",
        "standalone", "aaosIntegrated", "scoreIntegrated",
    ])
    assert _disjoint_typing_violations(*texts) == []
    # A dual-typed usage in another file, reached through specializations
    # declared in yet another file, is still reported.
    chain = "package Chain { part def Shared :> CommonProductLineCapability; part def Choice :> ProductLineFeatureCandidate; }"
    usage = "package Use { part bad : Chain::Shared, Chain::Choice[1]; }"
    assert _disjoint_typing_violations(kernel, chain, usage) == [
        ("bad", "CommonProductLineCapability", "ProductLineFeatureCandidate")
    ]
    # Redefining and anonymous typed usages are covered as well.
    assert _disjoint_typing_violations(
        kernel, chain, "package Use { part :>> slot : Shared, Choice; part : Shared, Choice; }"
    ) == [
        ("slot", "CommonProductLineCapability", "ProductLineFeatureCandidate"),
        ("<anonymous>", "CommonProductLineCapability", "ProductLineFeatureCandidate"),
    ]
    # Subsetting after the typing list is not mistaken for a second type.
    assert _disjoint_typing_violations(
        kernel, chain, "package Use { part ok : Shared :> Choice; }"
    ) == []


def _direct_documentation(block):
    """Return directly owned named/anonymous Documentation, not nested text."""
    depth = -1
    docs = []
    for token in re.finditer(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"|[{}]', block, re.S):
        value = token[0]
        if value == "{":
            depth += 1
        elif value == "}":
            depth -= 1
        elif value.startswith("/*") and depth == 0:
            prefix = re.search(r"\bdoc(?:\s+(\w+))?\s*$", block[:token.start()])
            if prefix:
                docs.append((prefix[1], value[2:-2]))
    return docs


def _braced_block(text, start):
    """Return text[start:] up to the brace that closes text[start] == "{"."""
    assert text[start] == "{"
    depth = 0
    for token in re.finditer(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"|[{}]', text[start:], re.S):
        if token[0] == "{":
            depth += 1
        elif token[0] == "}":
            depth -= 1
            if depth == 0:
                return text[start:start + token.end()]
    raise AssertionError("unbalanced braces")


def test_braced_block_stops_at_the_matching_brace():
    text = 'package P { part p { doc /* } */ } } doc late /* after */'
    assert _braced_block(text, text.index("{")) == 'package P { part p { doc /* } */ } }'[10:]
    assert _direct_documentation(_braced_block(text, text.index("{"))) == []


def test_no_documentation_name_shadows_a_model_or_library_name():
    """Licensed Syside run 37411981652: ``doc VerificationMethod`` shadowed the
    library metadata for every importer. Kernel Documentation names must be
    unique ``ontologyDefinition`` or ``<Term>OntologyDefinition`` forms."""
    contract = model_contract()
    vocabulary = set(contract.classes) | set(contract.relationships) | set(contract.refused)
    declared = set()
    for path in sorted((ROOT / KERNEL).glob("*.sysml")):
        active = re.sub(r"/\*.*?\*/|//[^\n]*", " ", path.read_text(), flags=re.S)
        declared |= set(re.findall(r"\bdef\s+(\w+)", active))
    named_docs = named_comments = 0
    for path in sorted((ROOT / KERNEL).glob("*.sysml")):
        text = _blank_comment_bodies(path.read_text())
        for name in re.findall(r"\bdoc\s+(\w+)\s*/\*", text):
            named_docs += 1
            assert name == "ontologyDefinition" or name.endswith("OntologyDefinition"), (path.name, name)
        # Named comments are package members too (re-exported by wildcard
        # imports), with or without an ``about`` clause, so they must not reuse
        # a predicate, class or definition name.
        for name in re.findall(r"\bcomment\s+(?!about\b)(\w+)\b(?=\s*(?:about\b|/\*|;))", text):
            named_comments += 1
            assert name.endswith("VocabularyRole"), (path.name, name)
            assert name not in vocabulary | declared, (path.name, name)
    assert named_docs >= 36 and named_comments >= 2, "the scan must see the kernel's named docs and comments"


def _blank_comment_bodies(text):
    """Keep ``/*``/``*/`` tokens but drop comment interiors and line comments,
    so prose inside comments is never scanned as declarations."""
    return re.sub(r"/\*.*?\*/", "/**/", re.sub(r"//[^\n]*", "", text), flags=re.S)


def test_definition_owned_ontology_docs_are_private_and_package_homes_are_named():
    """Definition-owned exact docs are private so specializations do not
    inherit them; package-owned homes link to their concept only by the
    ``<Term>OntologyDefinition`` name, and every such name is an identity of
    the model-built kernel contract."""
    public = []
    total = 0
    for path in sorted((ROOT / KERNEL).glob("*.sysml")):
        for match in re.finditer(r"(?m)^[ \t]*((?:\w+\s+)*)doc\s+ontologyDefinition\b", path.read_text()):
            total += 1
            if "private" not in match[1].split():
                public.append(path.name)
    assert total == 11 and public == [], public
    # Model -> contract: no orphan <Term>OntologyDefinition carrier.
    terms = set()
    for path in sorted((ROOT / KERNEL).glob("*.sysml")):
        terms |= set(re.findall(r"\bdoc\s+(\w+)OntologyDefinition\s*/\*", _blank_comment_bodies(path.read_text())))
    contract = model_contract()
    identities = set(contract.classes) | set(contract.relationships) | set(contract.refused)
    assert terms and terms <= identities, sorted(terms - identities)


def test_kernel_evidence_contract_specializations_are_exactly_the_claimed_population():
    """D4 (owner decision 2026-10-06): the kernel type is specialized by
    exactly the eight AEBS evidence-contract definitions; the middleware
    acceptance criterion is not an evidence contract. Any other
    specialization must update the D4 wording, ADR 0020 and this pin."""
    supers = {}
    for root in ("textual-notation-of-model", "model-based-product-line-engineering/product-models"):
        for path in sorted((ROOT / root).rglob("*.sysml")):
            source = re.sub(r"/\*.*?\*/|//[^\n]*", " ", path.read_text(), flags=re.S)
            for name, parents in re.findall(
                r"requirement\s+def\s+(\w+)\s*(?::>|\bspecializes\b)\s*([^;{]+)", source
            ):
                supers.setdefault(name, set()).update(
                    s.strip().split("::")[-1] for s in parents.split(",") if s.strip()
                )
    # Transitive specialization closure of the kernel EvidenceContract.
    found, frontier = set(), {"EvidenceContract"}
    while frontier:
        frontier = {name for name, parents in supers.items() if parents & frontier} - found
        found |= frontier
    assert found == set(AEBS_EVIDENCE_CONTRACTS.values()), found
    # Every member is declared exactly once, in its AEBS slice.
    for path, declaration in AEBS_EVIDENCE_CONTRACTS.items():
        owners = [p for p in (ROOT / "textual-notation-of-model").rglob("*.sysml")
                  if re.search(r"requirement\s+def\s+" + declaration + r"\b",
                               re.sub(r"/\*.*?\*/|//[^\n]*", " ", p.read_text(), flags=re.S))]
        assert [p.relative_to(ROOT).as_posix() for p in owners] == [path], declaration


# Usages typed by each closure member, per owning slice. The pin covers the
# usage population, not only the definition closure (R2/K5).
AEBS_EVIDENCE_CONTRACT_USAGES = {
    "OverrideEvidenceContract": 3, "DegradedInputEvidenceContract": 4, "BicycleEvidenceContract": 3,
    "NominalEvidenceContractRequirement": 5, "RegulatoryCriterionEvidenceContract": 6,
    "NonActivationEvidenceContract": 3, "PedestrianEvidenceContract": 3, "PartialInterventionEvidenceContract": 3,
}


def test_evidence_contract_usage_population_is_exactly_the_slice_usages():
    """Every reference to EvidenceContract or a closure member, in every model
    root, is one of: its definition header, the kernel specialization, the
    direct kernel import, the discriminator comment, or a requirement usage
    typed by a closure member inside that member's own slice. A usage typed
    directly by EvidenceContract, a usage elsewhere, or a feature subsetting
    or redefining a contract usage fails."""
    closure = {"EvidenceContract"} | set(AEBS_EVIDENCE_CONTRACTS.values())
    home = {name: path for path, name in AEBS_EVIDENCE_CONTRACTS.items()}
    token = re.compile(r"(?<![\w'])(?:[\w]+::)*(" + "|".join(sorted(closure)) + r")\b")
    usage = re.compile(r"\brequirement\s+(?:<'[^']*'>\s*)?(\w+)\s*:\s*(\w+)\s*\{")
    counts, usage_names = {}, set()
    for root in ("textual-notation-of-model", "model-based-product-line-engineering"):
        for path in sorted((ROOT / root).rglob("*.sysml")):
            rel = path.relative_to(ROOT).as_posix()
            source = re.sub(r"/\*.*?\*/|//[^\n]*", " ", path.read_text(), flags=re.S)
            allowed = set()
            for match in usage.finditer(source):
                if match[2] in closure:
                    assert match[2] != "EvidenceContract", (rel, match[1], "usage typed directly by the kernel type")
                    assert home[match[2]] == rel, (rel, match[1], "closure usage outside its slice")
                    counts[match[2]] = counts.get(match[2], 0) + 1
                    usage_names.add(match[1])
                    allowed.add(match.start(2))
            for match in re.finditer(r"\brequirement\s+def\s+(\w+)(?:\s*:>\s*([\w:]+))?", source):
                if match[1] in closure:
                    allowed.add(match.start(1))
                    if match[2]:
                        allowed.add(match.start(2) + len(match[2]) - len(match[2].split("::")[-1]))
            for match in re.finditer(r"\bprivate\s+import\s+DE4SDV_RequirementsKernel::(EvidenceContract)\s*;", source):
                allowed.add(match.start(1))
            if rel == REQUIREMENTS_KERNEL:
                for match in re.finditer(r"\bcomment\s+hasRelevantEvidenceContractVocabularyRole\s+about\s+(EvidenceContract)\b", source):
                    allowed.add(match.start(1))
            for match in token.finditer(source):
                assert match.start(1) in allowed, (rel, source[max(0, match.start() - 60):match.end() + 10])
    assert counts == AEBS_EVIDENCE_CONTRACT_USAGES, counts
    assert len(usage_names) == 28 and sum(counts.values()) == 30
    # No feature anywhere subsets or redefines a contract usage.
    reuse = re.compile(r"(?::>>?|\bsubsets\b|\bredefines\b|\breferences\b|::>)\s*(?:[\w]+(?:::|\.))*(" +
                       "|".join(sorted(usage_names)) + r")\b")
    for root in ("textual-notation-of-model", "model-based-product-line-engineering"):
        for path in sorted((ROOT / root).rglob("*.sysml")):
            source = re.sub(r"/\*.*?\*/|//[^\n]*", " ", path.read_text(), flags=re.S)
            assert not reuse.search(source), (path.name, reuse.search(source)[0])


def test_has_relevant_evidence_contract_discriminator_is_model_resident_vocabulary():
    """hasRelevantEvidenceContract is discriminated by EvidenceContract type
    lineage, stated in the kernel as vocabulary; the runtime mapping is not
    changed by this documentation."""
    text = (ROOT / REQUIREMENTS_KERNEL).read_text()
    match = re.search(
        r"comment\s+hasRelevantEvidenceContractVocabularyRole\s+about\s+EvidenceContract\s*/\*(.*?)\*/", text, re.S)
    assert match, "discriminator vocabulary role must annotate the kernel EvidenceContract"
    body = normalize_text(match[1].replace("*", " "))
    for phrase in ("specialization closure", "governed kernel mapping", "never by a name",
                   "AcceptanceCriterion typing", "Vocabulary only", "existing dependency mapping"):
        assert normalize_text(phrase) in body, phrase
    assert model_contract().relationship_mapping("hasRelevantEvidenceContract").strategy == "dependency"


def test_named_docs_do_not_borrow_nested_or_comment_only_homes():
    assert _direct_documentation('{ doc D /* exact */ part p { doc D /* wrong */ } }') == [("D", " exact ")]
    assert _direct_documentation('{ /* doc D / * fake * / */ doc D /* exact */ }') == [("D", " exact ")]
    assert _direct_documentation('{ doc /* outer */ part p; doc D /* second */ }') == [(None, " outer "), ("D", " second ")]


def test_architecture_umbrellas_document_native_kinds_without_parallel_taxonomy():
    text = (ROOT / REQUIREMENTS_KERNEL).read_text()
    docs = dict(_direct_documentation(text[text.index("package DE4SDV_RequirementsKernel"):]))
    for name in ("ArchitectureElement", "Function", "LogicalElement", "PhysicalElement"):
        # Documentation names must not equal any model/library name: licensed
        # Syside resolves a same-named Documentation before an imported type.
        doc_name = name + "OntologyDefinition"
        assert doc_name in docs and name not in docs, name
        assert not re.search(r"\bdef\s+" + name + r"\b", re.sub(r"/\*.*?\*/|//[^\n]*", "", text, flags=re.S))
        annotation = re.search(r"comment\s+about\s+" + doc_name + r"\s*/\*(.*?)\*/", text, re.S)
        assert annotation, name
        expected = ("ActionDefinition", "ActionUsage") if name == "Function" else ("PartDefinition", "PartUsage")
        for native_kind in expected:
            assert native_kind in annotation[1], (name, native_kind)


def test_canonical_architecture_remains_non_queryable_documentation_only():
    text = (ROOT / (KERNEL + "de4sdv_product_line.sysml")).read_text()
    annotation = re.search(r"comment\s+about\s+instantiatesCanonicalArchitectureOntologyDefinition\s*/\*(.*?)\*/", text, re.S)
    assert annotation and "not queryable; no product-to-canonical reachability claimed" in " ".join(annotation[1].split())
    contract = model_contract()
    assert "sysml_mapping" not in contract.relationships["instantiatesCanonicalArchitecture"]
    with pytest.raises(KeyError, match="no SysML mapping"):
        contract.relationship_mapping("instantiatesCanonicalArchitecture")


@pytest.mark.parametrize("body", [
    "", "doc /*   */", "part nested { doc /* borrowed */ }",
    "/* doc / * commented out * / */",
])
def test_owned_definition_documentation_refuses_empty_or_borrowed_bodies(body):
    with pytest.raises(ValueError, match="empty current model-owned documentation"):
        owned_definition_documentation("part def Synthetic { " + body + " }", "part def Synthetic")


@pytest.mark.parametrize("source", [
    "part def Other { doc /* wrong owner */ }",
    "part def Synthetic; part def Other { doc /* wrong sibling */ }",
])
def test_owned_definition_documentation_refuses_missing_or_bodyless_homes(source):
    with pytest.raises(ValueError, match="missing current definition home"):
        owned_definition_documentation(source, "part def Synthetic")


def test_owned_definition_documentation_accepts_current_wording_without_a_prose_oracle():
    for wording in ("Synthetic initial meaning.", "Synthetic edited meaning."):
        source = "part def Synthetic { doc /* " + wording + " */ }"
        assert owned_definition_documentation(source, "part def Synthetic").strip() == wording


def test_current_definition_uses_current_model_docs_without_frozen_or_output_fallback(tmp_path, monkeypatch):
    import model_contract_fixtures as fixtures

    model = tmp_path / "synthetic.sysml"
    row = {"identity": "Synthetic", "declaration": {
        "file": model.name, "declaration": "part def Synthetic",
    }}
    monkeypatch.setattr(fixtures, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(fixtures, "admission_row", lambda identity: row)

    def forbidden(*args, **kwargs):
        raise AssertionError("a current fixture must not consult frozen prose or generated output")

    monkeypatch.setattr(fixtures, "model_contract", forbidden)
    for wording in ("Synthetic current meaning.", "Synthetic changed meaning."):
        model.write_text("part def Synthetic { doc /* " + wording + " */ }", encoding="utf-8")
        assert fixtures.current_definition("Synthetic").strip() == wording
    # No fallback when the model ceases to supply immediately owned meaning.
    model.write_text("part def Synthetic { part nested { doc /* borrowed */ } }", encoding="utf-8")
    with pytest.raises(ValueError, match="empty current model-owned documentation"):
        fixtures.current_definition("Synthetic")
    model.unlink()
    with pytest.raises(FileNotFoundError):
        fixtures.current_definition("Synthetic")
