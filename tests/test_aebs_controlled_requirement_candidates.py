"""AEBS needs/requirements controlled-artifact alignment tests.

Since the pilot-YAML deduplication refactor, the YAML is the framing/index
control artifact (need/requirement/gap ID indexes, V&V planning, quality
findings) while the SysML slice is the statement source of truth and the
Markdown renders the reviewer baseline. These tests assert the alignment
across all three artifacts, including the requirement re-parenting and
controlled-terminology decisions recorded as quality findings.
"""

import re
import unittest

import yaml

from sysml_shapes import braced_body, code_with_offsets

ROOT = Path = __import__("pathlib").Path(__file__).parents[1]
YAML_PATH = ROOT / "methodologies/sysmod-sysmlv2/pilots/aebs-needs-requirements.yaml"
MARKDOWN_PATH = ROOT / "methodologies/sysmod-sysmlv2/pilots/aebs-needs-requirements.md"
MODEL_PATHS = (
    ROOT / "textual-notation-of-model/packages/shared-assets/adas-ad/aebs_needs_requirements.sysml",
    ROOT / "textual-notation-of-model/packages/shared-assets/verification/aebs_assurance_needs_requirements.sysml",
)

EXPECTED_SYSTEM1_MEMBER_NEEDS = {"N-AEBS-008", "N-AEBS-014"}
EXPECTED_SYSTEM1_REQUIREMENTS = {
    "REQ-AEBS-001",
    "REQ-AEBS-002",
    "REQ-AEBS-003",
    "REQ-AEBS-004",
    "REQ-AEBS-005",
    "REQ-AEBS-008",
    "REQ-AEBS-009",
    "REQ-AEBS-010",
    "REQ-AEBS-011",
    "REQ-AEBS-012",
    "REQ-AEBS-013",
    "REQ-AEBS-014",
    "REQ-AEBS-015",
}

_FORBIDDEN_CLAIM = re.compile(
    r"\b(?:compliant|certified|homologated|type[- ]approved)\b", re.IGNORECASE
)
_REQUIRED = re.compile(r"\brequire\b")
_CONSTRAINT_BLOCK = re.compile(r"\s+constraint\b\s*([^;{}]*?)\s*\{([^{}]*)\}")
_ENGLISH = re.compile(r'\s*language\s+"English"\s*/\*(?:(?!\*/).)*\*/\s*', re.S)
_DERIVATION_RE = re.compile(
    r"connection\s+(?P<dep>\w+)\s*:\s*DerivesFromNeed\s+connect\s+(?P<to>need\w+)\s+to\s+(?P<from>req\w+);"
)
_DEPENDENCY_RE = re.compile(r"\bdependency\s+(?:<[^>]*>\s*)?(?:(?!from\b)('\w*'|\w+)\s+)?([^;]*)")
_WRONG_PARENT = re.compile(
    r"\bfrom\s+(?:\w+\s*::\s*)*reqResistFalse(?:Reaction|BrakingCommand)\s+to\s+"
    r"(?:\w+\s*::\s*)*needCommonAEBSCapability\b"
)


def _load_yaml():
    return yaml.safe_load(YAML_PATH.read_text(encoding="utf-8"))


def _load_model():
    return "\n".join(path.read_text(encoding="utf-8") for path in MODEL_PATHS)


def _model_derivations(model):
    return {
        m.group("dep"): (m.group("from"), m.group("to"))
        for m in _DERIVATION_RE.finditer(model)
    }


class TestControlArtifactsAlign(unittest.TestCase):
    def test_yaml_indexes_list_every_controlled_id(self):
        data = _load_yaml()
        model = _load_model()
        for need_id in data["need_ids"]:
            self.assertIn(need_id, model)
        for req_id in data["requirement_ids"]:
            self.assertIn(req_id, model)
        for gap_id in data["gap_ids"]:
            self.assertIn(gap_id, model)

    def test_markdown_renders_every_controlled_id(self):
        data = _load_yaml()
        markdown = MARKDOWN_PATH.read_text(encoding="utf-8")
        for record_id in data["need_ids"] + data["requirement_ids"]:
            self.assertIn(f"`{record_id}`", markdown)

    def test_markdown_member_set_row_lists_new_need(self):
        data = _load_yaml()
        markdown = MARKDOWN_PATH.read_text(encoding="utf-8")
        self.assertIn("N-AEBS-014", data["need_ids"])
        member_row = re.search(r"`SET-AEBS-S1-MEMBER-NEEDS`.*?\n", markdown)
        assert member_row is not None
        self.assertIn("N-AEBS-014", member_row.group(0))

    def test_model_keeps_system_partition_packages(self):
        model = _load_model()
        self.assertIn("package DE4SDV_AEBSNeedsRequirements {", model)
        self.assertIn("package DE4SDV_AEBSAssuranceNeedsRequirements {", model)

    def test_new_member_need_is_registered_as_member_set_member(self):
        data = _load_yaml()
        self.assertIn("N-AEBS-014", data["need_ids"])


class TestRequirementParentage(unittest.TestCase):
    def test_false_reaction_candidates_reparented_to_trustworthy_need(self):
        self._assert_false_reaction_parents(_load_model())

    def test_native_parent_does_not_excuse_a_retired_dependency(self):
        for name, source, target in (
            ("req008DerivedFromNeed001", "reqResistFalseReaction", "needCommonAEBSCapability"),
            ("req012DerivedFromNeed001", "reqResistFalseBrakingCommand", "needCommonAEBSCapability"),
            ("req008DerivedFromNeed001", "reqResistFalseReaction", "needTrustworthyInterventionDecisions"),
            ("renamedTrace", "reqResistFalseReaction", "needCommonAEBSCapability"),
            ("'req008DerivedFromNeed001'", "reqResistFalseReaction", "needTrustworthyInterventionDecisions"),
            ("'renamedTrace'", "'reqResistFalseReaction'", "'needCommonAEBSCapability'"),
        ):
            trace = f"dependency {name} from {source} to {target};"
            with self.subTest(trace=trace):
                self._assert_false_reaction_parents(_load_model() + "\n// " + trace)
                with self.assertRaisesRegex(AssertionError, name.strip("'")):
                    self._assert_false_reaction_parents(_load_model() + "\n" + trace)

    def _assert_false_reaction_parents(self, model):
        code = code_with_offsets(model, keep_identifiers=True)
        # A retired dependency can coexist with the correct native connection.
        for name, ends in _DEPENDENCY_RE.findall(code):
            name = name.strip("'")
            self.assertNotIn(name, {"req008DerivedFromNeed001", "req012DerivedFromNeed001"})
            self.assertNotRegex(ends.replace("'", ""), _WRONG_PARENT, name)

        deps = _model_derivations(code)
        self.assertIn("reqResistFalseReactionDerivedFromTrustworthyInterventionDecisions", deps)
        self.assertIn("reqResistFalseBrakingCommandDerivedFromTrustworthyInterventionDecisions", deps)
        self.assertNotIn("req008DerivedFromNeed001", deps)
        self.assertNotIn("req012DerivedFromNeed001", deps)
        self.assertEqual(
            deps["reqResistFalseReactionDerivedFromTrustworthyInterventionDecisions"][1],
            "needTrustworthyInterventionDecisions",
        )
        self.assertEqual(
            deps["reqResistFalseBrakingCommandDerivedFromTrustworthyInterventionDecisions"][1],
            "needTrustworthyInterventionDecisions",
        )

    def test_markdown_trace_matrix_matches_reparenting(self):
        markdown = MARKDOWN_PATH.read_text(encoding="utf-8")
        row_001 = re.search(r"^\| `N-AEBS-001` \| System 1 \|.*$", markdown, re.M)
        assert row_001 is not None
        row_001 = row_001.group(0)
        self.assertNotIn("REQ-AEBS-008", row_001)
        self.assertNotIn("REQ-AEBS-012", row_001)
        row_014 = re.search(r"^\| `N-AEBS-014` \| System 1 \|.*$", markdown, re.M)
        assert row_014 is not None
        row_014 = row_014.group(0)
        self.assertIn("REQ-AEBS-008", row_014)
        self.assertIn("REQ-AEBS-012", row_014)

    def test_degraded_candidates_keep_member_need_parent(self):
        deps = _model_derivations(_load_model())
        self.assertEqual(deps["reqDerivedFromNeedBoundedDegradation"][1],
                         "needBoundedDegradationAndAvailability")
        self.assertEqual(deps["reqIndicateDegradedUnavailableStatusDerivedFromBoundedDegradationAndAvailability"][1],
                         "needBoundedDegradationAndAvailability")


class TestStatementQualityGate(unittest.TestCase):
    STATEMENTS = {
        "REQ-AEBS-001": "shall realize the common AEBS capability by detecting imminent forward collision risk",
        "REQ-AEBS-002": "shall realize the common AEBS capability by providing a collision warning",
        "REQ-AEBS-003": "shall realize the common AEBS capability by commanding emergency braking",
        "REQ-AEBS-008": "shall not issue an AEBS collision warning",
        "REQ-AEBS-012": "shall not command AEBS emergency braking",
        "REQ-AEBS-010": "pedestrian target",
        "REQ-AEBS-011": "bicycle target",
    }

    def test_controlled_statements_present_in_model(self):
        model = _load_model()
        for record_id, fragment in self.STATEMENTS.items():
            block = re.search(
                rf"requirement <'{re.escape(record_id)}'> [^{{]+\{{[^}}]*require constraint statement [^}}]+\}}", model, re.S
            )
            assert block is not None, record_id
            self.assertIn(fragment, block.group(0), record_id)

    def test_no_compliance_claim_in_any_normative_statement(self):
        self._assert_normative_statements(_load_model())

    def test_extra_documented_constraint_cannot_hide_a_compliance_claim(self):
        extra = "require constraint extra { doc /* The product is certified. */ }"
        model = _load_model().replace("require constraint statement", extra + "\n    require constraint statement", 1)
        with self.assertRaisesRegex(AssertionError, "compliance wording"):
            self._assert_normative_statements(model)

    def test_unexpected_required_constraints_are_not_ignored(self):
        for extra in (
            'require constraint extra { language "English" /* Another obligation. */ }',
            "require /* note */ constraint extra { true }",
            "require constraint extra;",
        ):
            with self.subTest(extra=extra), self.assertRaises(AssertionError):
                self._assert_normative_statements(_load_model() + extra)

    def test_required_reference_cannot_hide_a_second_obligation(self):
        extra = "constraint extra { doc /* The product is certified. */ true } require extra;"
        model = _load_model().replace("require constraint statement", extra + "\n    require constraint statement", 1)
        with self.assertRaisesRegex(AssertionError, "unsupported required constraint"):
            self._assert_normative_statements(model)

    def test_extra_constraint_cannot_replace_another_records_statement(self):
        model = _load_model()
        lines = [line for line in model.splitlines() if "require constraint statement" in line]
        moved = model.replace(lines[1], "", 1).replace(lines[0], lines[0] + "\n" + lines[1], 1)
        with self.assertRaises(AssertionError):
            self._assert_normative_statements(moved)

    def test_only_live_constraints_count_as_normative(self):
        self._assert_normative_statements(_load_model() + '\n// require constraint extra { doc /* certified */ }')

    def _assert_normative_statements(self, model):
        # Inventory live headers independently of the expected English form.
        # Read the raw body first so even legacy doc text gets the wording check.
        code = code_with_offsets(model)
        required = list(_REQUIRED.finditer(code))
        for header in required:
            block = _CONSTRAINT_BLOCK.match(code, header.end())
            assert block is not None, f"unsupported required constraint at {header.start()}"
            statement = model[block.start(2):block.end(2)]
            self.assertIsNone(
                _FORBIDDEN_CLAIM.search(statement),
                f"compliance wording in: {statement[:80]}",
            )
            self.assertEqual(block[1], "statement")
            self.assertIsNotNone(_ENGLISH.fullmatch(statement), statement[:80])
        self.assertEqual(len(required), 25)
        owners = re.findall(r"\brequirement\s+<[^>]+>\s*\w+\s*:\s*\w+", code)
        self.assertEqual(len(owners), 25)
        for owner in owners:
            self.assertEqual(len(_REQUIRED.findall(braced_body(code, owner))), 1, owner)

    def test_operating_condition_terminology_is_controlled(self):
        model = _load_model()
        self.assertNotIn("selected operating conditions", model)
        self.assertNotIn("controlled applicable operating conditions", model)

    def test_every_requirement_records_its_need_parent(self):
        deps = _model_derivations(_load_model())
        self.assertEqual(len(deps), 17)
        self.assertEqual(len({source for source, _ in deps.values()}), 16)
        self.assertEqual(len({target for _, target in deps.values()}), 9)


if __name__ == "__main__":
    unittest.main()
