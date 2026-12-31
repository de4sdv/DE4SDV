"""INC-DRIVING-001 phase 10, first slice: the verification cases of the closed-loop driving requirements.

Lexical pins on ``closed_loop_driving_verification_evidence.sysml``: one case per requirement, each bound to
the driving software of DRIVING-CONFIG-001, not started; the run-level evidence record with the bench
recording rule; the environment gap; the claims, arguments and counter-claims the assurance view links; and
the owner decisions of 2026-11-06 by their exact phrases. The invariants of every verification model are in
``test_verification_model_invariants.py``; the licensed Syside run validates the model.
"""

from __future__ import annotations

import ast
import json
import re
from collections import Counter
from pathlib import Path

import pytest

from driving_sources import FRAMING, closed_loop_sources

ROOT = Path(__file__).resolve().parents[1]
DRIVING = ROOT / "textual-notation-of-model" / "packages" / "features" / "driving"
SLICE = ROOT / "textual-notation-of-model/packages/shared-assets/verification/closed_loop_driving_verification_evidence.sysml"
ADAS = ROOT / "textual-notation-of-model/packages/shared-assets/adas-ad"
REQUIREMENTS = ADAS / "closed_loop_driving_needs_requirements.sysml"
PHYSICAL = ADAS / "closed_loop_driving_physical_software_realization.sysml"
VARIABILITY = DRIVING / "closed_loop_driving_variability_configuration.sysml"
GUIDE = ROOT / "docs" / "guides" / "closed-loop-driving-increment.md"
WORKFLOW = ROOT / "methodologies" / "sysmod-sysmlv2" / "increment-workflow.md"
DRIVING_FILES = closed_loop_sources()

PACKAGE = "DE4SDV_ClosedLoopDrivingVerificationEvidence"
BENCH_DEF = "ClosedLoopDrivingVerificationBench"
RECORD = "RetainedDrivingRunEvidence"
GAP = "GAP-DRIVING-009"
CASE_COUNT = 35
SDV_RECEIPT = ROOT / "model-based-product-line-engineering/feature-models/receipts/sdv_product_line.receipt.json"

#: requirement number -> (scenario literal, or the literals in the order the usage names them; the bench phrase
#: the case usage must state)
CASE_SCENARIOS = {
    **{n: ("closedLoopRoute", "no guest") for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 13, 15, 16, 17, 30, 31, 32, 33, 34)},
    11: ("closedLoopRoute", "plan injection"), 12: ("closedLoopRoute", "plan injection"),
    14: ("closedLoopRoute", "stop of the S-CORE communication"), 28: ("closedLoopRoute", "stop of the S-CORE communication"),
    18: ("aaosUnavailable", "replayed"), 19: ("aaosUnavailable", "replayed"),
    **{n: ("degradedInputOrPlan", "input faults") for n in (20, 21, 22, 24, 25, 26, 27)},
    # the camera case also runs the closed-loop scenario, without a fault; the stop publication is read in the
    # runs of the cases 23 to 28, which are of both scenarios
    23: (("degradedInputOrPlan", "closedLoopRoute"), "input faults"),
    29: (("degradedInputOrPlan", "closedLoopRoute"), "input faults"),
    35: ("checkpointRefusal", "single byte"),
}
SCENARIO_IDS = {"closedLoopRoute": "SC-DRIVING-001", "degradedInputOrPlan": "SC-DRIVING-003",
                "aaosUnavailable": "SC-DRIVING-004", "checkpointRefusal": "none"}

#: claim -> (the phase 1 concern it answers, the requirement numbers its argument cites)
CLAIMS = {
    "drivenAlongTheRoute": ("drivenAlongTheRouteConcern", {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 33, 34}),
    "checkpointCommandAuthority": ("checkpointCommandAuthorityConcern", {2, 11, 12, 33, 34, 35}),
    "scoreCommandPath": ("scoreCommandPathConcern", {14, 28}),
    "observationFidelity": ("aaosObservationFidelityConcern", {15, 16, 17, 18, 19, 29}),
    "degradedInputBehavior": ("degradedInputBehaviorConcern", {9, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29}),
    "timeDomainHonesty": ("timeDomainHonestyConcern", {1, 13, 30, 31, 32}),
    "reproducibleClosedLoopEvidence": ("reproducibleClosedLoopEvidenceConcern", {2, 33, 34}),
}
#: counter-claim -> the record that keeps it open
COUNTER_CLAIMS = {
    "SimulatedSensorsAndDynamics": ("asmSimulatedSensorsStandForTheVehicles", PHYSICAL),
    "NoRealTimeOnTarget": ("gapClosedLoopPerformance", FRAMING),
    "NoSafetyOrCertification": ("asmEngineeringUse", FRAMING),
    "NoMembership": ("gapProductLineAdmission", FRAMING),
    "CheckpointRightsAndTransfer": ("gapAdoptionAndRights", FRAMING),
    "BoundedFaults": ("gapModelInputAndFeedback", FRAMING),
    "EnvironmentOpenNoVerdict": ("gapDrivingVerificationEnvironmentOpen", SLICE),
}
RECORD_ATTRIBUTES = [
    "configurationIdentity", "receiptSha256", "modelRevision", "checkpointSha256", "autoE2ESourceRevision",
    "configurationSha256", "runRecordIdentity", "scoreFEORevision", "scoreCommunicationVersion",
    "scoreLifecycleVersion", "scoreSOMEIPGatewayCommit", "simulatorBuild", "scenario", "simulationClockSpan",
    "wallClockSpan", "executionEnvironmentIdentity", "contractIdentity", "rawObservationArtifact",
    "benchRecordingArtifact", "independentObserverIdentity", "claimBoundary"]

_NOT_CODE = re.compile(r"/\*.*?\*/|//[^\n]*|\"(?:[^\"\\]|\\.)*\"", re.S)


def test_the_ego_motion_history_case_checks_yaw_rate_and_curvature_as_zero():
    # REQ-DRIVING-008 as amended on 2026-11-09 and 2026-11-10: the case works speed and acceleration out of the
    # simulator's recorded poses the source's way, compares like with like and checks that yaw rate and curvature
    # were given as zero.
    text = _docs(SLICE)
    for phrase in ("the poses the simulator records for the commanded vehicle at every step, and the origin of its "
                   "camera rig.",
                   "processData moves those poses to that origin and computes speed and acceleration from the 66 "
                   "poses ending at the plan's step the source's way. It compares the 64 samples, oldest first and "
                   "newest 100 ms before the step, with them within 0.05 m/s and 0.1 m/s². It also checks that yaw "
                   "rate and curvature are 0."):
        assert phrase in text, phrase
    assert "compares speed and acceleration with the simulator's values" not in text
    assert "the speed and acceleration the simulator reports for the commanded vehicle" not in text
    assert "0.01 rad/s" not in text and "0.001 1/m" not in text


def test_the_plan_per_step_case_fails_two_consecutive_steps_without_a_plan_not_one():
    # REQ-DRIVING-001 as amended on 2026-11-09: one step without a plan of its own passes, two in a row fail.
    text = _docs(SLICE)
    assert "a step with two plans, or two consecutive steps without one, gives failObservedBehavior" in text
    assert "a missing or a doubled step gives failObservedBehavior" not in text


def _code(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    return _NOT_CODE.sub(lambda match: '""' if match.group().startswith('"') else " ", text)


def _body(text: str, header: str) -> str:
    matches = list(re.finditer(header, text))
    assert len(matches) == 1, f"expected one {header!r}, found {len(matches)}"
    start = matches[0].end() - 1
    assert text[start] == "{", f"{header!r} does not end with an opening brace"
    depth = 0
    for end in range(start, len(text)):
        depth += {"{": 1, "}": -1}.get(text[end], 0)
        if depth == 0:
            return text[start : end + 1]
    raise AssertionError(f"{header!r} has an unbalanced body")


def _docs(path: Path) -> str:
    return " ".join(re.sub(r"^\s*\*\s?", "", path.read_text(encoding="utf-8"), flags=re.M).split())


def _requirements() -> dict[int, str]:
    """Requirement number -> usage name, from the phase 5 package."""
    found = re.findall(r"requirement <'REQ-DRIVING-(\d{3})'> (\w+) : \w*RequirementCandidate \{", _code(REQUIREMENTS))
    assert len(found) == CASE_COUNT
    return {int(number): name for number, name in found}


def _usages() -> dict[int, tuple[str, str, str]]:
    """Case number -> (usage name, definition name, raw usage body with its doc)."""
    raw = SLICE.read_text(encoding="utf-8")
    out = {}
    for match in re.finditer(r"verification <'VC-DRIVING-(\d{3})'> (\w+) : (\w+) \{", raw):
        out[int(match[1])] = (match[2], match[3], _body(raw[match.start():], re.escape(match[0])))
    return out


def _definitions() -> dict[str, str]:
    code = _code(SLICE)
    return {m[1]: _body(code[m.start():], re.escape(m[0])) for m in re.finditer(r"\bverification def (\w+) \{", code)}


def _scenario_sentence(doc: str) -> str:
    """What a case usage says of its scenarios: the text between 'Not started.' and 'Bench:'."""
    assert doc.count("Not started. ") == 1 and doc.count(" Bench: ") == 1, doc[:120]
    return doc.split("Not started. ", 1)[1].split(" Bench: ", 1)[0]


# -- the cases ------------------------------------------------------------------------------------


def test_closed_loop_cases_have_one_assurance_owner_and_keep_their_baseline() -> None:
    packages = ROOT / "textual-notation-of-model/packages"
    owner = packages / "shared-assets/verification/closed_loop_driving_verification_evidence.sysml"
    assert list(packages.rglob(owner.name)) == [owner]
    assert SLICE == owner and owner in DRIVING_FILES
    assert [path for path in DRIVING_FILES if path.parent == owner.parent] == [owner]
    header = owner.read_text(encoding="utf-8").split("package DE4SDV_", 1)[0]
    assert "baseline/pre-mbple-consolidation-2026-12" in header
    assert "configuration-management/baselines/bl-driving-001-p11.md" in header
    assert "BL-DRIVING-001-P11" in header and "NotStarted" in header
    for path in (packages / "shared-assets/adas-ad").glob("*.sysml"):
        assert PACKAGE not in _code(path), path


def test_each_requirement_of_the_increment_is_verified_by_exactly_one_case() -> None:
    """Thirty-five requirements, thirty-five cases, each objective verifying one requirement with its subject
    bound to the driving software of the bench (owner decision 1 of 2026-11-06: one case per requirement)."""
    requirements = _requirements()
    usages = _usages()
    definitions = _definitions()
    assert sorted(usages) == list(range(1, CASE_COUNT + 1))
    verified = {}
    for number, (usage, definition, _) in usages.items():
        body = definitions[definition]
        assert len(re.findall(r"\bobjective \w+ \{", body)) == 1, usage
        objective = _body(body, r"\bobjective \w+ \{")
        (target,) = re.findall(r"\bverify (\w+) \{ subject drivingSystem = verifiedBench\.drivingSoftware; \}", objective)
        assert len(re.findall(r"\bverify\b", objective)) == 1, usage
        verified[number] = target
    assert verified == requirements, "every case verifies the requirement of its number and nothing else"
    assert len(set(verified.values())) == CASE_COUNT


def test_auto_e2e_receipt_selects_the_closed_loop_requirements_and_their_cases() -> None:
    """Check both case forms against the source, not just the size of the inventory."""
    [model] = json.loads(SDV_RECEIPT.read_text(encoding="utf-8"))["evaluation"]["feature_models"]
    rows = model["configurations"]
    [reference] = [row for row in rows if row["configuration"] == "closedLoopDrivingAutoE2ESCOREReference"]
    assert reference["valid"] and not reference["admission"]["admitted"]
    assert "platformStack.autoE2E" in reference["selected"]
    requirements, usages = _requirements(), _usages()
    assert set(requirements) == set(usages) == set(range(1, CASE_COUNT + 1))
    targets = Counter(("RequirementUsage", f"REQ-DRIVING-{n:03}", name,
                       "direct+subject" if n == 14 else "subject") for n, name in requirements.items())
    cases = Counter()
    for number, (usage, definition, _) in usages.items():
        target = (requirements[number],)
        cases["VerificationCaseDefinition", None, definition, target] += 1
        cases["VerificationCaseUsage", f"VC-DRIVING-{number:03}", usage, target] += 1
    source = REQUIREMENTS.relative_to(ROOT).as_posix()
    verification = SLICE.relative_to(ROOT).as_posix()
    system = (ADAS / "closed_loop_driving_system.sysml").relative_to(ROOT).as_posix()
    subject = [(system, "PartUsage", "candidateDrivingSystem", "direct", "closedLoopDrivingSubjectBinding")]
    for row in rows:
        selected = row["valid"] and "platformStack.autoE2E" in row["selected"]
        for inventory, included in (("active_elements", selected),
                                    ("inactive_elements", row["valid"] and not selected)):
            members = [(e["source"], e["kind"], e["name"], e["binding_mode"], e["binding"])
                       for e in row[inventory]
                       if e["source"] == system or e["name"] == "candidateDrivingSystem"]
            assert members == (subject if included else []), (row["configuration"], inventory)
        actual = Counter((r["kind"], r["short_name"], r["name"], r["binding_mode"])
                         for r in row["active_requirements"] if r["source"] == source)
        verified = Counter((c["kind"], c["short_name"], c["name"], tuple(c["verified_requirements"]))
                           for c in row["active_verification_cases"] if c["source"] == verification)
        if row is reference:
            assert len(row["active_requirements"]) == CASE_COUNT
            assert len(row["active_verification_cases"]) == 2 * CASE_COUNT
        assert actual == (targets if selected else Counter()), row["configuration"]
        assert verified == (cases if selected else Counter()), row["configuration"]


def test_auto_e2e_software_follows_the_derived_adapter() -> None:
    source = PHYSICAL.relative_to(ROOT).as_posix()
    [model] = json.loads(SDV_RECEIPT.read_text(encoding="utf-8"))["evaluation"]["feature_models"]
    for row in model["configurations"]:
        adapters = [v["variant"] for v in row["derived_variants"]
                    if v["variation"] == "applicationMiddlewareAdapter"]
        selected = row["valid"] and "autoE2EToSCORE" in adapters
        software = [(e["kind"], e["name"], e["binding_mode"]) for e in row["active_elements"]
                    if e["source"] == source]
        expected = [("PartDefinition", "ClosedLoopDrivingSoftwareRealization", "derived-variant")]
        assert software == (expected if selected else []), row["configuration"]


def test_visionpilot_retains_the_other_driving_monitor_and_display_cases() -> None:
    [model] = json.loads(SDV_RECEIPT.read_text(encoding="utf-8"))["evaluation"]["feature_models"]
    [row] = [r for r in model["configurations"] if r["configuration"] == "driverAssistanceVisionPilotSCOREReference"]
    assert row["valid"] and not row["admission"]["admitted"]
    assert "platformStack.visionPilot" in row["selected"]
    groups = {"DRIVING": range(36, 45), "ODD": range(1, 14), "HMI": range(1, 11)}
    expected = Counter(f"REQ-{group}-{i:03}" for group, numbers in groups.items() for i in numbers)
    assert Counter(r["short_name"] for r in row["active_requirements"]) == expected
    # A definition has no short name. Pair it with its own objective, not
    # just the set of targets of all the definitions in the receipt.
    cases = Counter()
    targets = {r["short_name"].replace("REQ-", "VC-"): r["name"] for r in row["active_requirements"]}
    for filename in ("driver_assistance_verification_evidence.sysml", "odd_monitoring_verification_evidence.sysml",
                     "hmi_verification.sysml"):
        path = SLICE.with_name(filename)
        source = path.relative_to(ROOT).as_posix()
        code = _code(path)
        for key, usage, definition in re.findall(r"\bverification\s+<'(VC-[-\w]+)'>\s+(\w+)\s*:\s*(\w+)\s*\{", code):
            body = _body(code, rf"\bverification\s+def\s+{re.escape(definition)}\s*\{{")
            [target] = re.findall(r"\bverify\s+(\w+)\s*\{", body)
            assert target == targets.pop(key), key
            cases["VerificationCaseDefinition", None, definition, source, (target,)] += 1
            cases["VerificationCaseUsage", key, usage, source, (target,)] += 1
    assert not targets
    assert Counter((c["kind"], c["short_name"], c["name"], c["source"], tuple(c["verified_requirements"]))
                   for c in row["active_verification_cases"]) == cases


def test_the_case_ids_are_unique_in_the_model() -> None:
    ids = []
    for path in sorted((ROOT / "textual-notation-of-model").rglob("*.sysml")):
        ids += re.findall(r"<'(VC-[A-Z0-9-]+)'>", path.read_text(encoding="utf-8"))
    assert len(set(ids)) == len(ids), "a verification-case id is declared once in the model"
    # the cases of this increment are the ones its own packages declare: another increment of the driving folder
    # takes the next numbers of the same series
    driving = [i for path in DRIVING_FILES
               for i in re.findall(r"<'(VC-DRIVING-[A-Z0-9-]+)'>", path.read_text(encoding="utf-8"))]
    assert len(driving) == CASE_COUNT


def test_no_case_has_started_and_each_states_its_scenario_and_bench() -> None:
    """Each usage doc opens with Not started, names its scenario by SC identity and enum literal, and names the
    bench feature that distinguishes its run; every requirement keeps NotStarted."""
    for number, (usage, _, body) in _usages().items():
        doc = " ".join(re.sub(r"^\s*\*\s?", "", body, flags=re.M).split())
        literals, bench = CASE_SCENARIOS[number]
        literals = (literals,) if isinstance(literals, str) else literals
        opening = "doc /* Not started. Scenario: " if len(literals) == 1 else "doc /* Not started. Scenarios: "
        assert opening in doc, usage
        sentence = _scenario_sentence(doc)
        assert tuple(re.findall(r"DrivingScenarioIdentity::(\w+)", sentence)) == literals, usage
        for literal in literals:
            assert SCENARIO_IDS[literal] in sentence, usage
        assert bench in doc, (usage, bench)
        assert "@VerificationMethod{ kind = (test, analyze); }" in body, usage
        assert "subject verifiedBench :> closedLoopDrivingVerificationBench;" in body, usage
    assert REQUIREMENTS.read_text(encoding="utf-8").count("verificationStatus = VVStatus::NotStarted") == CASE_COUNT


def test_a_case_usage_names_every_scenario_its_definition_runs() -> None:
    """A definition says in which runs it collects, and its usage names the scenarios of those runs. A definition
    that reads the runs of other cases takes their scenarios."""
    raw = SLICE.read_text(encoding="utf-8")
    collects = {name: " ".join(re.sub(r"^\s*\*\s?", "", doc, flags=re.M).split())
                for name, doc in re.findall(r"\bverification def (\w+) \{\s*doc /\*(.*?)\*/", raw, re.S)}
    assert len(collects) == CASE_COUNT
    named = {number: set(re.findall(r"SC-DRIVING-\d{3}", _scenario_sentence(
                 " ".join(re.sub(r"^\s*\*\s?", "", body, flags=re.M).split()))))
             for number, (_, _, body) in _usages().items()}
    for number, (usage, definition, _) in _usages().items():
        runs = set(re.findall(r"SC-DRIVING-\d{3}", collects[definition]))
        for first, last in re.findall(r"VC-DRIVING-(\d{3})(?: to VC-DRIVING-(\d{3}))?", collects[definition]):
            for other in range(int(first), int(last or first) + 1):
                runs |= named[other]
        assert runs <= named[number], (usage, sorted(runs - named[number]))


def _evaluator_scenarios() -> dict[int, set[str]]:
    """Case number -> the scenarios in which the bench's evaluators judge it: the table SCENARIO_CASES of the
    evaluators, read from their source without importing them."""
    source = (ROOT / "implementation/closed-loop-driving-bench/case-evaluators/cases.py").read_text(encoding="utf-8")
    (table,) = [node.value for node in ast.parse(source).body if isinstance(node, ast.Assign)
                and [getattr(target, "id", None) for target in node.targets] == ["SCENARIO_CASES"]]
    cases_of = eval(compile(ast.Expression(table), "SCENARIO_CASES", "eval"), {"__builtins__": {}, "range": range})
    judged: dict[int, set[str]] = {}
    for scenario, cases in cases_of.items():
        for case in cases:
            judged.setdefault(int(case.rsplit("-", 1)[1]), set()).add(scenario)
    return judged


def test_the_evaluators_judge_each_case_in_the_scenarios_its_usage_names() -> None:
    """The bench's evaluators keep a table of the cases of each scenario. The table is held to the scenario
    sentence of each case usage, so the model and the evaluators cannot name different runs for a case."""
    judged = _evaluator_scenarios()
    assert sorted(judged) == list(range(1, CASE_COUNT + 1))
    for number, (usage, _, body) in _usages().items():
        doc = " ".join(re.sub(r"^\s*\*\s?", "", body, flags=re.M).split())
        named = set(re.findall(r"DrivingScenarioIdentity::(\w+)", _scenario_sentence(doc)))
        assert judged[number] == named, (usage, sorted(judged[number]), sorted(named))


def test_each_case_collects_by_test_and_analyzes_against_the_requirement() -> None:
    """All thirty-five requirements state the method test; each case collects by test and processes and
    evaluates by analysis, from the run record to the increment's own outcome and the standard verdict."""
    assert _code(REQUIREMENTS).count('verificationMethod = ""') == CASE_COUNT
    assert REQUIREMENTS.read_text(encoding="utf-8").count('verificationMethod = "test"') == CASE_COUNT
    for name, body in _definitions().items():
        assert re.search(r"action collectData \{\s*@VerificationMethod\{ kind = test; \}\s*out item retainedEvidence : "
                         rf"{RECORD};", body), name
        assert re.search(r"action processData \{\s*@VerificationMethod\{ kind = analyze; \}\s*in item retainedEvidence : "
                         rf"{RECORD} = collectData\.retainedEvidence;\s*out evaluatedOutcome : DrivingEvidenceOutcome;", body), name
        assert "out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);" in body, name
        assert "return verdict : VerdictKind = evaluateData.verdict;" in body, name
        assert re.search(r"\bsubject verifiedBench : ClosedLoopDrivingVerificationBench;", body), name


def test_shared_verification_owns_the_environment_outside_the_driving_function() -> None:
    header = r"\bpart closedLoopVerificationEnvironment : System2EngineeringAndAssuranceSystem \{"
    assert _body(_code(SLICE), header).split() == ["{", "doc", "}"]
    doc = _body(_docs(SLICE), header)
    assert "CARLA sensor rendering and vehicle dynamics" in doc
    assert "not vehicle features or contents of the candidate System 1 driving-function boundary" in doc
    assert "without declaring a production driver-HMI capability" in doc
    assert "closedLoopVerificationEnvironment" not in _code(FRAMING)
    assert "The shared verification package owns `closedLoopVerificationEnvironment`." in _docs(GUIDE)


def test_every_case_is_performed_by_the_verification_system_once() -> None:
    system = _body(_code(SLICE), r"\bpart closedLoopDrivingVerificationSystem \{")
    performed = re.findall(r"\bperform (\w+);", system)
    assert sorted(performed) == sorted(usage for usage, _, _ in _usages().values())
    assert len(performed) == len(set(performed)) == CASE_COUNT
    assert re.findall(r"\bperform (\w+);", _code(SLICE)) == performed
    code = " ".join(_code(SLICE).split())
    assert ("dependency verificationSystemIsTheClosedLoopVerificationEnvironment from closedLoopDrivingVerificationSystem "
            "to closedLoopVerificationEnvironment;") in code
    assert ("dependency environmentGapOnVerificationSystem from gapDrivingVerificationEnvironmentOpen "
            "to closedLoopDrivingVerificationSystem;") in code


# -- the vocabulary, the record and the bench -------------------------------------------------------


def test_the_outcome_vocabulary_is_the_increments_own_with_the_six_shared_literals() -> None:
    """Owner decision 2 of 2026-11-06: an own enum and verdict map, the literals of INC-MW-010's, total mapping."""
    code = _code(SLICE)
    literals = re.findall(r"(\w+);", _body(code, r"\benum def DrivingEvidenceOutcome \{"))
    assert literals == ["passBoundedVerification", "passBoundedValidation", "failObservedBehavior",
                        "inconclusiveMissingEvidence", "blockedTargetRuntime", "errorEvidence"]
    calc = " ".join(_body(code, r"\bcalc def MapDrivingEvidenceOutcomeToVerdict \{").split())
    assert "in outcome : DrivingEvidenceOutcome;" in calc
    for literal, verdict in [("passBoundedVerification", "pass"), ("passBoundedValidation", "pass"),
                             ("failObservedBehavior", "fail"), ("errorEvidence", "error")]:
        assert f"outcome == DrivingEvidenceOutcome::{literal}? VerdictKind::{verdict}" in calc, literal
    assert calc.rstrip("} ").endswith("else VerdictKind::inconclusive;")
    assert "MiddlewareEvidenceOutcome" not in code and "DE4SDV_MiddlewareVerificationEvidence" not in code
    scenarios = re.findall(r"(\w+);", _body(code, r"\benum def DrivingScenarioIdentity \{"))
    assert scenarios == ["closedLoopRoute", "degradedInputOrPlan", "aaosUnavailable", "checkpointRefusal"]
    assert set(re.findall(r"DrivingScenarioIdentity::(\w+)", SLICE.read_text(encoding="utf-8"))) == set(scenarios)


def test_the_run_record_binds_the_identities_and_the_bench_recording() -> None:
    """Owner decision 4: one record per run. The recording rule of 2026-11-09, which supersedes the single capture
    of 2026-11-06: separate real-time recordings per host, each showing its clocks, never retimed."""
    code = _code(SLICE)
    attributes = re.findall(r"\battribute (\w+) : ", _body(code, rf"\bitem def {RECORD} \{{"))
    assert attributes == RECORD_ATTRIBUTES
    assert "attribute scenario : DrivingScenarioIdentity;" in code
    docs = _docs(SLICE)
    for phrase in ["separate real-time recordings, one per host, taken while the run runs",
                   "the simulator's chase view of the vehicle, rendered and encoded by the simulator host's hardware "
                   "video encoder (NVENC) after one warm-up lap",
                   "the display of the IVI VM with the observer application, recorded on the guest",
                   "the terminal sessions of the bench, recorded as terminal sessions",
                   "Each recording shows its clocks",
                   "A public cut may place them side by side, aligned by the clocks the run record names. Nothing is "
                   "retimed and nothing is rendered after the run (owner decision of 2026-11-09, which supersedes the "
                   "single capture of 2026-11-06).",
                   "the public cut of the increment comes from these recordings and from nothing else",
                   "A missing or partial record gives inconclusive, never pass. The baseline accepts no run record."]:
        assert phrase in docs, phrase
    assert "It is not composed from separate recordings" not in docs, "superseded on 2026-11-09"


def test_the_bench_refers_to_the_driving_software_of_driving_config_001() -> None:
    code = " ".join(_code(SLICE).split())
    bench = _body(code, rf"\bpart def {BENCH_DEF} \{{")
    assert "ref part system1ConfiguredProduct :> DE4SDV_ClosedLoopDrivingVariabilityConfiguration::configuredProduct;" in bench
    assert ("ref part drivingSoftware :> DE4SDV_ClosedLoopDrivingSystem::candidateDrivingSystem = "
            "system1ConfiguredProduct.drivingSoftware;") in bench
    assert "ref part" in bench and not re.search(r"(?<!ref )\bpart \w+ :", bench[1:]), "the bench owns no System 1 part"
    assert f"part closedLoopDrivingVerificationBench : {BENCH_DEF};" in code
    assert re.search(r"\bpart <'DRIVING-CONFIG-001'> configuredProduct : ", _code(VARIABILITY))


@pytest.mark.parametrize("header", [
    r"\bpart closedLoopDrivingVerificationSystem \{",
    r"\bitem counterClaimEnvironmentOpenNoVerdict : ClosedLoopDrivingCounterClaim \{",
])
def test_environment_gap_is_record_identity_not_bench_design(header: str) -> None:
    body = _body(_docs(SLICE), header)
    assert "capture are not fixed" not in body and "capture GAP-DRIVING-009 leaves open" not in body
    assert "GAP-DRIVING-009" in body and "identity in the evidence record" in body


def test_pass_outcomes_do_not_give_verification_cases_a_validation_result() -> None:
    guide = GUIDE.read_text(encoding="utf-8").split("## Verification and evidence (Phase 10)")[1].split("\n## ")[0]
    text = " ".join(guide.split())
    assert "Only the bounded-verification outcome maps to pass" not in text
    assert "`passBoundedVerification` and `passBoundedValidation` both map to `pass`" in text
    assert "None of these cases performs validation" in text


def test_the_environment_gap_is_deferred_and_names_the_probes_and_the_capture() -> None:
    raw = SLICE.read_text(encoding="utf-8")
    gap = _body(raw, rf"\bitem <'{GAP}'> gapDrivingVerificationEnvironmentOpen : IncrementGap \{{")
    assert "attribute :>> disposition = LifecycleDisposition::deferred;" in gap
    doc = " ".join(re.sub(r"^\s*\*\s?", "", gap, flags=re.M).split())
    for phrase in ["the probes the owner authorized on 2026-11-06", "were read from 2026-11-07 to 2026-11-09",
                   "three hosts", "the bench network", "the VXLAN segment", "GAP-DRIVING-007",
                   "separate real-time recordings per host", "the environment's identity",
                   "The three hosts ran together on 2026-11-10 (GAP-DRIVING-007)",
                   "no accepted evidence record identifies the hosts, their images and the clocks of the recordings",
                   "BL-DRIVING-001-P11 defers that identity"]:
        assert phrase in doc, phrase
    for phrase in ["the three hosts have not yet run together", "The next slice adds", "Deferred to that slice"]:
        assert phrase not in doc, phrase
    assert "side by side and both clocks visible" not in doc and "nothing of phase 10 is built before they are read" not in doc
    head = " ".join(raw[:raw.index("package ")].split())
    assert "stay open until then" not in head and "fixed by the readiness probes" in head
    ids = sorted(set(re.findall(r"GAP-DRIVING-\d{3}", "".join(p.read_text(encoding="utf-8") for p in DRIVING_FILES))))
    # GAP-DRIVING-009 took the next free number; GAP-DRIVING-010 (the history-mask decision of 2026-11-09),
    # GAP-DRIVING-011 (the route decision of 2026-11-10), GAP-DRIVING-012 (the lane decision of 2026-11-10) and
    # GAP-DRIVING-013 (the deadline decision of 2026-11-10) are the newest since. Numbers are taken in order and never
    # reused.
    assert GAP in ids and max(ids) == "GAP-DRIVING-013", "the next free gap number"


# -- the assurance structure ----------------------------------------------------------------------


def test_each_claim_answers_one_phase_1_concern_and_its_argument_cites_the_right_cases() -> None:
    """Owner decision 3: claims now, one per answered concern; counter-claims are the framing's non-claims."""
    code = _code(SLICE)
    raw = SLICE.read_text(encoding="utf-8")
    usages = {n: u for n, (u, _, _) in _usages().items()}
    framing = _code(FRAMING)
    for stem, (concern, numbers) in CLAIMS.items():
        claim = _body(raw, rf"\bitem {stem}Claim : ClosedLoopDrivingClaim \{{")
        assert f"Answers {concern}." in " ".join(re.sub(r"^\s*\*\s?", "", claim, flags=re.M).split()), stem
        assert re.search(rf"\bconcern {concern} : \w+Concern \{{", framing), concern
        assert "ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;" in claim and "comment /*" in claim
        text = " ".join(re.sub(r"^\s*\*\s?", "", claim, flags=re.M).split())
        assert "This claim remains open. The baseline accepts no runtime evidence." in text, stem
        assert "no case has started" not in text, stem
        cites = re.search(rf"dependency {stem}ArgumentCitesCases\s+from {stem}Argument\s+to ([^;]+);", code)
        assert cites, stem
        assert set(re.findall(r"\w+", cites[1])) == {usages[n] for n in numbers}, stem
        assert re.search(rf"dependency claimSupportedBy{stem[0].upper() + stem[1:]}Argument\s+from {stem}Argument to {stem}Claim;", code)
        assert re.search(rf"\bitem {stem}Argument : ClosedLoopDrivingArgument \{{", code)
    assert set(re.findall(r"\bitem (\w+)Claim : ClosedLoopDrivingClaim \{", code)) == set(CLAIMS)
    assert {n for _, numbers in CLAIMS.values() for n in numbers} == set(range(1, CASE_COUNT + 1)), "every case is cited"
    for stem, (target, home) in COUNTER_CLAIMS.items():
        assert re.search(rf"\bitem counterClaim{stem} : ClosedLoopDrivingCounterClaim \{{", code), stem
        assert re.search(rf"dependency counterClaim{stem}BoundTo\s+from counterClaim{stem} to {target};", code), stem
        assert re.search(rf"\b(?:part|item) (<'[A-Z0-9-]+'> )?{target} : \w+ \{{", _code(home)), (stem, target)
        if home is not SLICE:
            assert re.search(rf"\bprivate import \w+::{target};", code), target
    assert set(re.findall(r"\bitem counterClaim(\w+) : ClosedLoopDrivingCounterClaim \{", code)) == set(COUNTER_CLAIMS)
    for definition, kind in [("ClosedLoopDrivingClaim", "AssuranceClaim"), ("ClosedLoopDrivingArgument", "AssuranceArgument"),
                             ("ClosedLoopDrivingCounterClaim", "AssuranceCounterClaim")]:
        assert f"item def {definition} :> {kind};" in code
    assert not re.search(r"\bsatisfy\b", code)


def test_the_assurance_view_frames_the_two_phase_1_assurance_concerns_and_links_everything() -> None:
    code = _code(SLICE)
    view = _body(code, r"\bview closedLoopDrivingAssuranceView \{")
    viewpoint = " ".join(_body(view, r"\bviewpoint selectedAssuranceViewpoint : ArgumentationAssuranceViewpoint \{").split())
    assert viewpoint == ("{ frame drivingArgumentationAssuranceConcern; frame timeDomainHonestyConcern; "
                         "frame reproducibleClosedLoopEvidenceConcern; }")
    assert re.search(r"\bconcern (timeDomainHonestyConcern|reproducibleClosedLoopEvidenceConcern) : ArgumentationAssuranceConcern \{",
                     _code(FRAMING))
    exposed = re.findall(r"\bexpose ([\w:]+);", view)
    usages = [u for u, _, _ in _usages().values()]
    for name in ([f"{s}Claim" for s in CLAIMS] + [f"{s}Argument" for s in CLAIMS] + [f"counterClaim{s}" for s in COUNTER_CLAIMS]
                 + usages + [RECORD, BENCH_DEF, "gapDrivingVerificationEnvironmentOpen"]
                 + ["closedLoopVerificationEnvironment", "closedLoopDrivingVerificationSystem",
                    "verificationSystemIsTheClosedLoopVerificationEnvironment", "environmentGapOnVerificationSystem"]
                 + [f"claimSupportedBy{s[0].upper() + s[1:]}Argument" for s in CLAIMS] + [f"{s}ArgumentCitesCases" for s in CLAIMS]
                 + [f"counterClaim{s}BoundTo" for s in COUNTER_CLAIMS]
                 + [target for target, _ in COUNTER_CLAIMS.values()]):
        assert name in exposed, name
    assert len(exposed) == len(set(exposed))
    assert "render asTreeDiagram;" in view and "attribute maxCompartmentEntries = 0;" in view
    concern = _body(code, r"\bconcern drivingArgumentationAssuranceConcern : ArgumentationAssuranceConcern \{")
    assert re.findall(r"\bstakeholder \w+ : (\w+);", concern) == ["SystemsEngineer", "VerificationEngineer", "OpenSourceReviewer"]
    scope = _body(SLICE.read_text(encoding="utf-8"), r"\bconcern drivingArgumentationAssuranceConcern : ArgumentationAssuranceConcern \{")
    question = " ".join(re.sub(r"^\s*\*\s?", "", scope, flags=re.M).split())
    assert ("Systems engineers, verification engineers and open-source reviewers need to distinguish "
            "closed-loop driving from a trajectory preview.") in question
    assert "They must distinguish the proposal from what was realized, tested or accepted." in question


def test_the_views_per_phase_list_names_the_assurance_viewpoint_for_phase_10() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    phase10 = re.search(r"- \*\*Phase 10\*\*.*?(?=\n- \*\*(?:View publication|Phase 11)\*\*)", text, re.DOTALL)
    assert phase10 is not None
    assert "`ArgumentationAssuranceViewpoint`" in phase10.group(0)
    assert "`VerificationCaseDefinitionViewpoint` (DE4SDV)" in phase10.group(0)


def test_no_safety_claim_is_bound_to_the_engineering_use_assumption() -> None:
    code = " ".join(_code(SLICE).split())
    assert "from counterClaimNoSafetyOrCertification to asmEngineeringUse;" in code
    assert "roadDeploymentOutOfScope" not in code
    assert "private import DE4SDV_ClosedLoopDrivingSystem::asmEngineeringUse;" in code
    assert "expose asmEngineeringUse;" in code
    raw = SLICE.read_text(encoding="utf-8")
    claim = _body(raw, r"\bitem counterClaimNoSafetyOrCertification : ClosedLoopDrivingCounterClaim \{")
    assert "roadDeploymentOutOfScope, existingAEBSBehaviorOutOfScope" in claim
    assert "No safety, cybersecurity, compliance, certification" in claim


def test_verification_owns_the_cases_and_the_bench() -> None:
    assert SLICE.parent == FRAMING.parent.parent / "verification"
    assert re.search(rf"\bpackage {PACKAGE}\s*\{{", _code(SLICE))


def test_the_guide_describes_the_first_phase_10_slice() -> None:
    guide = GUIDE.read_text(encoding="utf-8")
    assert "## Verification and evidence (Phase 10)" in guide
    section = guide.split("## Verification and evidence (Phase 10)")[1].split("\n## ")[0]
    for text in ["VC-DRIVING-001", "VC-DRIVING-035", "DRIVING-CONFIG-001", "One case per requirement", "Not started",
                 GAP, "bench recording", "both clocks", "2026-11-06", "counter-claims", "ArgumentationAssuranceViewpoint",
                 "probes"]:
        assert text in section, text
    assert "tests/test_closed_loop_driving_verification_evidence.py" in guide
    assert "closed_loop_driving_verification_evidence.sysml" in guide
    assert "The next work is **Phase 10**" not in guide
    flat = " ".join(section.split())
    assert "The three hosts ran together on 2026-11-10" in flat and "no accepted evidence record" in flat
    assert "Draft verdicts do not change these statuses." in flat
    assert "the three hosts have not run together" not in flat
