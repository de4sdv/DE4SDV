"""Capability-agnostic invariants for every SysML verification model.

One parametrized suite over *all* verification models discovered under
``textual-notation-of-model/`` (AEBS, middleware, and any future capability).
Adding a new capability with verification content adds test cases here
automatically — no new per-capability model-shape test file.

What each model must satisfy structurally:

- every ``verification def`` has exactly one ``objective``, a
  collect → process → evaluate data pipeline, a ``verifiedBench`` subject,
  and a deterministic ``verdict`` return;
- every ``verification`` usage binds its subject and carries a
  ``@VerificationMethod`` and its type resolves to a ``verification def``
  in the same file;
- every ``verify`` target is declared somewhere in the file and every usage
  is performed;
- System 1 product requirements (member-product or product-line subject)
  are never verification targets of these System 2 bench cases. A System 2
  design-input requirement binds its subject to a direct bench part or, for
  engineering work, a direct reference to the reviewed increment. It states its success
  criteria in its successCriteria attribute (INCOSE A6; owner decision
  2026-10-10) or is listed in a recorded increment gap. A bare verify/satisfy
  of a requirement, which would bind its subject to the whole bench, is
  rejected (comment-insertion resistant);
- any outcome→verdict mapping stays inside the bounded VerdictKind
  vocabulary {pass, fail, inconclusive, error} and every scenario-identity
  literal referenced is a member of the corresponding enum.
"""

from __future__ import annotations

import re

import pytest

import sysml_shapes
from sysml_shapes import (
    MODEL_ROOT,
    SHORT_NAME,
    bound_requirement_verifications,
    braced_body,
    has_product_claim,
    performed_usages,
    strip_comments,
    verification_code,
    verification_declaration_count,
    verification_definition_bodies,
    verification_defs,
    verification_model_paths,
    verification_usages,
    verify_targets,
)

VERDICT_LITERALS = {"pass", "fail", "inconclusive", "error"}

# Verdicts must flow from these native SysML kinds; anything else is drift.
_VERDICT_KIND_RE = re.compile(r"VerdictKind::(\w+)")


@pytest.fixture(
    params=verification_model_paths(),
    ids=lambda p: f"{p.parent.name}/{p.name}",
)
def model(request) -> tuple[str, str]:
    """Raw source and verification tokens for each model."""
    source = request.param.read_text(encoding="utf-8")
    return source, verification_code(source)


def test_model_discovers_at_least_the_known_verification_models():
    # Guard the discovery itself: if this ever drops below the known set,
    # discovery (not the model) probably regressed.
    paths = verification_model_paths()
    names = {p.name for p in paths}
    assert "aebs_evidence.sysml" in names
    assert "aebs_assurance_inspections.sysml" in names
    assert "aebs_override_verification.sysml" in names
    assert "platform_software_verification.sysml" in names
    assert len(paths) >= 9


def test_discovery_does_not_depend_on_parsing_the_entire_case(tmp_path, monkeypatch):
    monkeypatch.setattr(sysml_shapes, "MODEL_ROOT", tmp_path)
    sources = (
        "verification def <'V'>Check :> Base { objective goal { verify target; } }",
        "verification def Check;",
        "verification <'V'>check : Lib::Check;",
        'doc /* verification def NotACase; */ attribute text = "verification def Other;";',
    )
    for i, source in enumerate(sources):
        (tmp_path / f"example{i}.sysml").write_text(source, encoding="utf-8")
    assert [p.stem for p in verification_model_paths.__wrapped__()] == ["example0", "example1", "example2"]
    assert verification_defs(sources[0]) == ["Check"]


def test_quoted_names_do_not_create_or_conceal_claims():
    assert not has_product_claim("part 'verify reqBrake;';")
    assert has_product_claim("part 'scope//item'; verify reqBrake;")
    assert has_product_claim("part 'scope/*item'; verify reqBrake; /* note */")
    assert has_product_claim('attribute link = "https://example.invalid"; verify reqBrake;')


def test_bench_binding_does_not_resolve_on_a_longer_name_or_nested_part():
    case = _SYNTHETIC_CASE % "elsewhere"
    for code in (
        "part def BenchExtra { part elsewhere : Unit; }" + case,
        case.replace("part unitUnderTest : Unit;", "part container : Unit { part elsewhere : Unit; }"),
    ):
        assert _bound_verification_violations(code, {"reqA": _facts(True)}, set()) == [
            ("syntheticObjective", "reqA", "bench part 'elsewhere' is not declared in the bench definition")
        ]


def test_short_named_case_and_objective_use_the_same_bench_as_plain_cases():
    code = _SYNTHETIC_CASE.replace("def SyntheticVerification", "def <'VC-DEF'>SyntheticVerification")
    code = code.replace("objective syntheticObjective", "objective <'VC-OBJ'>syntheticObjective")
    assert verification_defs(code) == ["SyntheticVerification"]
    assert bound_requirement_verifications(code % "unitUnderTest") == [
        ("syntheticObjective", "reqA", "unit", "unitUnderTest", "Bench")
    ]


def test_every_verification_def_has_single_objective(model):
    _, code = model
    for definition, body in verification_definition_bodies(code):
        assert len(re.findall(r"\bobjective\b", body)) == 1, definition


def test_every_verification_def_runs_the_collect_process_evaluate_pipeline(model):
    _, code = model
    for definition, body in verification_definition_bodies(code):
        assert "action collectData" in body, definition
        assert "action processData" in body, definition
        assert "action evaluateData" in body, definition
        assert "return verdict : VerdictKind = evaluateData.verdict;" in body, (
            definition
        )
        assert re.search(r"\bsubject\s+verifiedBench\s*:\s*\S", body), definition


def test_every_verification_usage_binds_subject_and_verification_method(model):
    _, code = model
    usage_re = re.compile(rf"\bverification\s+{SHORT_NAME}\w+\s*:\s*\w+\s*\{{")
    for match in usage_re.finditer(code):
        body = braced_body(code, match.group(0).rstrip("{").strip())
        assert "subject verifiedBench :>" in body, match.group(0)
        assert "@VerificationMethod{" in body, match.group(0)


def test_every_verification_usage_type_resolves_to_a_local_def(model):
    _, code = model
    defs = verification_defs(code)
    usages = verification_usages(code)
    assert len(defs) + len(usages) == verification_declaration_count(code), "unsupported case declaration"
    assert usages, "model declares verification content but no usages"
    for usage, definition in usages:
        assert definition in defs, (usage, definition)


def test_every_verify_target_is_declared_in_the_model(model):
    _, code = model
    targets = verify_targets(code)
    # Subject-bound requirement verifications count too: since success
    # criteria are requirement attributes, a case may verify only requirements.
    bound = [requirement for _o, requirement, _s, _p, _b in bound_requirement_verifications(code)]
    assert targets or bound, "a verification model must verify something"
    for target in targets:
        declared = re.search(
            rf"\b(?:requirement|part|attribute|item|action|port|enum|verification)"
            rf"\s+(?:def\s+)?{SHORT_NAME}{re.escape(target)}\b",
            code,
        )
        assert declared, target
    if bound:
        declared_tree = _declared_requirement_usages()
        for requirement in bound:
            assert requirement in declared_tree, requirement


def test_every_verification_usage_is_performed(model):
    _, code = model
    assert set(verification_usages_names(code)) == set(performed_usages(code))


def verification_usages_names(code: str) -> list[str]:
    return [usage for usage, _ in verification_usages(code)]


def test_no_verify_or_satisfy_relationship_claims_a_product_requirement(model):
    source, _ = model
    assert not has_product_claim(source)


# requirement [<short name>] <usage> : <Type> {; a short name such as
# <'REQ-MW-010'> is the requirement's registered ID.
_REQUIREMENT_USAGE_RE = re.compile(
    r"\brequirement\s+(?:<(?:'(?P<quoted>[^']*)'|(?P<basic>\w+))>\s*)?(?P<name>\w+)\s*:\s*(?P<type>\w+)\s*\{"
)
_SUCCESS_CRITERIA_RE = re.compile(r'\battribute\s*:>>\s*successCriteria\s*=\s*"[^"]+"\s*;')
_REQUIREMENT_ID_RE = re.compile(r"\bREQ-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d{3}\b")
_GAP_PART_RE = re.compile(r"\b(?:item|part)\s+(?:<'[^']*'>\s*)?\w+\s*:\s*IncrementGap\s*\{")


# Subject types of System 1 product requirements and needs.
_SYSTEM1_SUBJECT_TYPES = {"ProductLineMemberProduct", "SDVProductLine"}
_SUBJECT_TYPE_RE = re.compile(r"\bsubject\s+(\w+)\s*:\s*(\w+)\s*;")


def _declared_requirement_usages() -> dict[str, dict]:
    """Requirement usages of the model tree: subject types, whether the usage
    states successCriteria, and the requirement IDs its short name or doc names."""
    usages: dict[str, dict] = {}
    for path in sorted(MODEL_ROOT.rglob("*.sysml")):
        raw = path.read_text(encoding="utf-8")
        code = strip_comments(raw)
        for match in _REQUIREMENT_USAGE_RE.finditer(code):
            body = braced_body(code[match.start():], match.group(0).rstrip("{").strip())
            facts = usages.setdefault(match["name"], {"subjects": set(), "criteria": False, "ids": set()})
            bindings = _SUBJECT_TYPE_RE.findall(body)
            facts.setdefault("bindings", set()).update(bindings)
            facts["subjects"].update(kind for _, kind in bindings)
            facts["criteria"] = facts["criteria"] or bool(_SUCCESS_CRITERIA_RE.search(body))
            short_name = match["quoted"] or match["basic"] or ""
            if _REQUIREMENT_ID_RE.fullmatch(short_name):
                facts["ids"].add(short_name)
        for match in _REQUIREMENT_USAGE_RE.finditer(raw):
            doc = re.match(r"\s*doc\s*/\*(.*?)\*/", raw[match.end():], re.DOTALL)
            if doc and match["name"] in usages:
                usages[match["name"]]["ids"].update(_REQUIREMENT_ID_RE.findall(doc.group(1).split(".")[0]))
    return usages


def _gap_listed_requirement_ids() -> set[str]:
    """Requirement IDs named in the docs of recorded increment gaps."""
    listed: set[str] = set()
    for path in sorted(MODEL_ROOT.rglob("*.sysml")):
        raw = path.read_text(encoding="utf-8")
        for match in _GAP_PART_RE.finditer(raw):
            listed.update(_REQUIREMENT_ID_RE.findall(braced_body(raw[match.start():], match.group(0).rstrip("{").strip())))
    return listed


def _bench_members(code: str, bench_type: str) -> dict[str, list[tuple[str, str]]]:
    """Index direct members only. Keep duplicates so a name cannot hide another type."""
    if not bench_type:
        return {}
    header = re.search(rf"\bpart\s+def\s+{SHORT_NAME}{re.escape(bench_type)}\s*\{{", code)
    if not header:
        return {}
    body = braced_body(code, header[0][:-1])
    members: dict[str, list[tuple[str, str]]] = {}
    depth = 0
    # Discover names before checking types. Multiplicity and subsetting must
    # not hide a direct part or a second member with the same name.
    pattern = rf"[{{}}]|\b(part|ref\s+occurrence|occurrence)\s+{SHORT_NAME}(\w+)\b"
    for token in re.finditer(pattern, body):
        if token[0] == "{":
            depth += 1
        elif token[0] == "}":
            depth -= 1
        elif depth == 0:
            kind = " ".join(token[1].split())
            tail = body[token.end():].lstrip()
            typed = re.match(r":\s*(\w+(?:::\w+)*)(?:\s*\[\s*1\s*\])?\s*(?=[;={])", tail)
            if kind == "part" and not tail.startswith(":"):
                kind = "untyped part"
            members.setdefault(token[2], []).append((kind, typed[1] if typed else ""))
    return members


def _bound_verification_violations(code: str, declared: dict[str, dict], gap_ids: set[str]) -> list[tuple[str, str, str]]:
    """Subject-bound requirement verifications that break the success-criteria/bench rule."""
    violations = []
    for objective, requirement, subject, part, bench_type in bound_requirement_verifications(code):
        facts = declared.get(requirement)
        if facts is None:
            violations.append((objective, requirement, "target is not a declared design-input requirement"))
            continue
        members = _bench_members(code, bench_type).get(part, [])
        if "EngineeringIncrement" in facts["subjects"]:
            if (members != [("ref occurrence", "EngineeringIncrement")]
                    or facts.get("bindings") != {(subject, "EngineeringIncrement")}):
                violations.append((objective, requirement, "subject does not bind the reviewed increment"))
        elif len(members) != 1 or members[0][0] != "part":
            violations.append((objective, requirement, f"bench part {part!r} is not declared in the bench definition"))
        if facts["subjects"] & _SYSTEM1_SUBJECT_TYPES:
            violations.append((objective, requirement, "target is a System 1 product requirement"))
        if not facts["criteria"] and not (facts["ids"] and facts["ids"] <= gap_ids):
            violations.append((objective, requirement, "target states no successCriteria and no recorded gap lists it"))
    return violations


def test_bound_requirement_verification_states_success_criteria_on_a_bench_part(model):
    _, code = model
    if bound_requirement_verifications(code):
        assert not _bound_verification_violations(code, _declared_requirement_usages(), _gap_listed_requirement_ids())


_SYNTHETIC_CASE = """
  part def Bench { part unitUnderTest : Unit; }
  verification def SyntheticVerification {
    subject verifiedBench : Bench;
    objective syntheticObjective {
      verify reqA { subject unit = verifiedBench.%s; }
    }
  }
"""


def _facts(criteria: bool, subjects: set[str] | None = None) -> dict:
    return {"subjects": subjects or set(), "criteria": criteria, "ids": {"REQ-SYN-S2-001"}}


def test_short_named_usages_and_requirements_are_read():
    """A short name must not hide a usage from the subject or criteria checks."""
    code = """
      requirement <'REQ-SYN-001'> reqA : RequirementCandidate { attribute :>> successCriteria = "Met when x."; }
      requirement reqB : RequirementCandidate { }
      verification def SyntheticVerification { subject verifiedBench : Bench; }
      verification <'VC-SYN-001'> syntheticVerification : SyntheticVerification { subject verifiedBench :> bench; }
      verification <VC_SYN_002> otherVerification : SyntheticVerification { subject verifiedBench :> bench; }
      verification plainVerification : SyntheticVerification { subject verifiedBench :> bench; }
    """
    assert verification_usages(code) == [
        ("syntheticVerification", "SyntheticVerification"), ("otherVerification", "SyntheticVerification"),
        ("plainVerification", "SyntheticVerification")]
    found = [(m["quoted"] or m["basic"], m["name"], m["type"]) for m in _REQUIREMENT_USAGE_RE.finditer(code)]
    assert found == [("REQ-SYN-001", "reqA", "RequirementCandidate"), (None, "reqB", "RequirementCandidate")]


def test_reviewed_work_requires_a_direct_increment_reference_and_matching_subject():
    reference = "ref occurrence unitUnderTest : EngineeringIncrement = records.work;"
    case = (_SYNTHETIC_CASE % "unitUnderTest").replace("part unitUnderTest : Unit;", reference)
    case = case.replace("subject unit =", "subject increment =")
    facts = {"reqA": dict(_facts(True, {"EngineeringIncrement"}), bindings={("increment", "EngineeringIncrement")})}
    assert not _bound_verification_violations(case, facts, set())
    for wrong in (
        case.replace("subject increment =", "subject vehicle ="),
        case.replace("EngineeringIncrement", "ProductLineMemberProduct"),
        case.replace(": EngineeringIncrement", ":> EngineeringIncrement"),
        case.replace("ref occurrence", "occurrence"),
        case.replace(reference, "part inner { " + reference + " }"),
        case.replace(reference, "") + reference,
        case.replace(reference, reference + " ref occurrence unitUnderTest : Other;"),
        case.replace(reference, reference + " ref occurrence unitUnderTest : Other[1];"),
    ):
        assert _bound_verification_violations(wrong, facts, set()), wrong
    for wrong_type in ("ProductLineMemberProduct", "Other"):
        other = dict(_facts(True, {wrong_type}), bindings={("increment", wrong_type)})
        assert _bound_verification_violations(case, {"reqA": other}, set())


def test_bound_requirement_verification_rule_rejects_violations():
    stated = {"reqA": _facts(True)}
    assert not _bound_verification_violations(_SYNTHETIC_CASE % "unitUnderTest", stated, set())
    explicit = (_SYNTHETIC_CASE % "unitUnderTest").replace("Unit;", "Unit[1];")
    assert not _bound_verification_violations(explicit, stated, set())
    unstated = {"reqA": _facts(False)}
    assert [v[2] for v in _bound_verification_violations(_SYNTHETIC_CASE % "unitUnderTest", unstated, set())] == [
        "target states no successCriteria and no recorded gap lists it"]
    assert not _bound_verification_violations(_SYNTHETIC_CASE % "unitUnderTest", unstated, {"REQ-SYN-S2-001"})
    unknown_part = _bound_verification_violations(_SYNTHETIC_CASE % "elsewhere", stated, set())
    assert [v[2] for v in unknown_part] == ["bench part 'elsewhere' is not declared in the bench definition"]
    outside_bench = _bound_verification_violations(
        (_SYNTHETIC_CASE % "evidenceRecord") + "\n  part evidenceRecord : Record;\n", stated, set())
    assert [v[2] for v in outside_bench] == ["bench part 'evidenceRecord' is not declared in the bench definition"]
    undeclared = _bound_verification_violations(_SYNTHETIC_CASE % "unitUnderTest", {}, set())
    assert [v[2] for v in undeclared] == ["target is not a declared design-input requirement"]
    product = _bound_verification_violations(
        _SYNTHETIC_CASE % "unitUnderTest", {"reqA": _facts(True, {"ProductLineMemberProduct"})}, set())
    assert [v[2] for v in product] == ["target is a System 1 product requirement"]
    assert has_product_claim("objective o { verify reqA; }")


@pytest.mark.parametrize("claim", [
    "verify Product::reqBrake;",
    "verify 'Product' :: 'reqBrake';",
    "verify 'REQ-SYN-001';",
    "verify /* one */ /* two */ reqBrake;",
    "verify // intervening note\n reqBrake;",
    "verify requirement brake : ProductRequirement;",
    "verify reqBrake :>> inheritedObligation;",
    "verify reqBrake { subject vehicle = someOtherVehicle; }",
    "verify renamedProductTarget;",
    "satisfy Product::reqBrake by actuator;",
])
def test_unsupported_claim_cannot_hide_beside_a_valid_contract(claim):
    source = _CONTRACT_EXAMPLE.replace("verify criterion;", f"verify criterion; {claim}")
    assert has_product_claim(source)


_CONTRACT_EXAMPLE = """
  private import DE4SDV_RequirementsKernel::EvidenceContract;
  requirement def BenchCriterion :> EvidenceContract;
  requirement criterion : BenchCriterion { subject bench : Bench; }
  objective bounded { verify criterion; }
"""


@pytest.mark.parametrize("replacement", ["", "Root::Products::*", "Root::Products::**"])
def test_unresolved_or_wildcard_base_cannot_prove_kernel_ownership(replacement):
    statement = "private import DE4SDV_RequirementsKernel::EvidenceContract;"
    bench = _CONTRACT_EXAMPLE.replace(statement, f"private import {replacement};" if replacement else "")
    source = f"""
      package Root {{
        package Products {{ requirement def EvidenceContract :> ProductRequirement; }}
        package Bench {{ {bench} }}
      }}
    """
    assert has_product_claim(source)


def test_only_local_contracts_or_explicitly_bound_requirements_are_recognized():
    assert not has_product_claim(_CONTRACT_EXAMPLE)
    assert not has_product_claim(_SYNTHETIC_CASE % "unitUnderTest")
    assert has_product_claim(_CONTRACT_EXAMPLE.replace(":> EvidenceContract", ":> RequirementCandidate"))
    assert has_product_claim(_CONTRACT_EXAMPLE.replace("requirement criterion", "requirement other"))
    assert has_product_claim(_CONTRACT_EXAMPLE.replace("verify criterion;", 'verify reqA;'))
    assert not has_product_claim('doc /* verify reqA; */ attribute text = "verify reqA;";')


@pytest.mark.parametrize("other", [
    "requirement reqBrake : ProductRequirement {}",
    "requirement def C :> ProductRequirement; requirement reqBrake : C {}",
    "requirement reqBrake : C {}",  # C belongs only to the sibling package.
    "",  # Neither the target nor its type is visible.
])
def test_a_sibling_contract_cannot_authorize_a_bare_verification(other):
    source = f"""
      package Root {{
        private import DE4SDV_RequirementsKernel::EvidenceContract;
        package Bench {{ requirement def C :> EvidenceContract; requirement reqBrake : C {{}} }}
        package Product {{ {other} verification def V {{ objective o {{ verify reqBrake; }} }} }}
      }}
    """
    assert has_product_claim(source)


@pytest.mark.parametrize("shadow", [
    "requirement <'REQ-001'> criterion : ProductRequirement;",
    "private import Product::criterion;",
    "private import Product::*;",
    "alias criterion for Product::reqBrake;",
    "requirement def 'BenchCriterion' :> ProductRequirement; requirement criterion : BenchCriterion {}",
    "requirement def BenchCriterion :> ProductRequirement; requirement criterion : BenchCriterion {}",
])
def test_nearer_product_declarations_shadow_outer_contracts(shadow):
    assert has_product_claim(_CONTRACT_EXAMPLE + f"package Product {{ {shadow} objective o {{ verify criterion; }} }}")


@pytest.mark.parametrize("conflict", [
    "requirement criterion : ProductRequirement {}",
    "requirement def BenchCriterion :> ProductRequirement;",
    "requirement def EvidenceContract :> ProductRequirement;",
])
def test_ambiguous_or_redefined_contracts_fail_closed(conflict):
    assert has_product_claim(_CONTRACT_EXAMPLE + conflict)


def test_local_contract_is_visible_to_its_own_case_regardless_of_declaration_order():
    source = """
      package Product { requirement reqBrake : ProductRequirement {} }
      package Bench {
        private import DE4SDV_RequirementsKernel::EvidenceContract;
        verification def V { objective o { verify reqBrake; } }
        requirement <'EC-001'>reqBrake : C {}
        requirement def C :> EvidenceContract;
      }
    """
    assert not has_product_claim(source)


def test_no_satisfy_relationships_anywhere(model):
    # Verification models prove claims via native verify relationships;
    # satisfy belongs to product/configuration models, not evidence models.
    _, code = model
    assert not re.search(r"\bsatisfy\b", code)


def test_verdict_vocabulary_is_bounded(model):
    _, code = model
    found = set(_VERDICT_KIND_RE.findall(code))
    unexpected = found - VERDICT_LITERALS
    assert not unexpected, sorted(unexpected)


def test_outcome_to_verdict_mapping_is_total_and_native(model):
    _, code = model
    for increment in re.findall(r"\bcalc def Map(\d{3}[A-Z0-9]*)OutcomeToVerdict", code):
        body = braced_body(code, f"calc def Map{increment}OutcomeToVerdict")
        assert f"in outcome : EvidenceOutcome{increment}" in body, increment
        assert "VerdictKind::" in body, increment


def test_scenario_identity_literals_are_enum_members(model):
    _, code = model
    for increment in re.findall(r"\benum def ScenarioIdentity(\d{3}[A-Z0-9]*)", code):
        enum_body = braced_body(code, f"enum def ScenarioIdentity{increment}")
        members = set(re.findall(r"(\w+)\s*;", enum_body))
        referenced = set(
            re.findall(rf"ScenarioIdentity{increment}::(\w+)", code)
        )
        assert members, increment
        assert referenced <= members, (
            increment,
            sorted(referenced - members),
        )
