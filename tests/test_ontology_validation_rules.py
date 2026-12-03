"""Tests for the DE4SDV ontology validation-rule records and enforcement gate (R4)."""

from __future__ import annotations

from pathlib import Path

from scripts import check_ontology_validation_rules as rules_gate

ROOT = Path(__file__).resolve().parents[1]


def test_committed_ontology_validation_rules_pass_gate() -> None:
    records, load_errors = rules_gate.load_validation_rules(ROOT)
    assert load_errors == []
    assert [r.rule_id for r in records] == [f"DE4SDV-ONT-R{i:03d}" for i in range(1, 11)]
    assert rules_gate.run_check_errors(ROOT) == []

    by_id = {r.rule_id: r for r in records}
    # Verified live workflow checks vs honest review and visible none entries.
    assert by_id["DE4SDV-ONT-R003"].enforced_by == "derivesRequirementFromNeed"
    assert by_id["DE4SDV-ONT-R007"].enforced_by == "hasValidationScenario"
    assert by_id["DE4SDV-ONT-R001"].enforced_by == "review"
    assert by_id["DE4SDV-ONT-R002"].enforced_by == "review"
    assert by_id["DE4SDV-ONT-R006"].enforced_by == "review"
    assert by_id["DE4SDV-ONT-R008"].enforced_by == "none"
    assert by_id["DE4SDV-ONT-R009"].enforced_by == "none"
    assert by_id["DE4SDV-ONT-R010"].enforced_by == "none"


def _seed_minimal_repo(tmp_path: Path, rules_text: str, *, workflow_checks: tuple[str, ...] = ("hasValidationScenario",)) -> None:
    rules_path = tmp_path / rules_gate.RULES_FILE
    rules_path.parent.mkdir(parents=True, exist_ok=True)
    rules_path.write_text(rules_text, encoding="utf-8")

    wf_path = tmp_path / rules_gate.WORKFLOW_FILE
    wf_path.parent.mkdir(parents=True, exist_ok=True)
    wf_body = "\n".join(f'  metadata c{i} : MethodCheck about x {{ :>> check = "{c}"; }}' for i, c in enumerate(workflow_checks))
    wf_path.write_text(f"package DE4SDV_IncrementWorkflow {{\n{wf_body}\n}}\n", encoding="utf-8")


def test_gate_allows_none_and_review_and_rejects_unknown_check_id(tmp_path: Path) -> None:
    rules_text = """
package DE4SDV_OntologyValidationRules {
  item def OntologyValidationRule {
    attribute ruleId : String;
    attribute statement : String;
    attribute enforcedBy : String;
  }
  item <'DE4SDV-ONT-R001'> ontologyRuleR001 : OntologyValidationRule {
    attribute :>> ruleId = "DE4SDV-ONT-R001";
    attribute :>> statement = "Rule one.";
    attribute :>> enforcedBy = "none";
  }
  item <'DE4SDV-ONT-R002'> ontologyRuleR002 : OntologyValidationRule {
    attribute :>> ruleId = "DE4SDV-ONT-R002";
    attribute :>> statement = "Rule two.";
    attribute :>> enforcedBy = "review";
  }
  item <'DE4SDV-ONT-R003'> ontologyRuleR003 : OntologyValidationRule {
    attribute :>> ruleId = "DE4SDV-ONT-R003";
    attribute :>> statement = "Rule three.";
    attribute :>> enforcedBy = "nonExistentCheckId";
  }
}
"""
    _seed_minimal_repo(tmp_path, rules_text)
    errors = rules_gate.run_check_errors(tmp_path)
    assert len(errors) == 1
    assert "nonExistentCheckId" in errors[0]


def test_gate_rejects_unresolved_rule_citation_in_docs_or_model(tmp_path: Path) -> None:
    rules_text = """
package DE4SDV_OntologyValidationRules {
  item def OntologyValidationRule {
    attribute ruleId : String;
    attribute statement : String;
    attribute enforcedBy : String;
  }
  item <'DE4SDV-ONT-R001'> ontologyRuleR001 : OntologyValidationRule {
    attribute :>> ruleId = "DE4SDV-ONT-R001";
    attribute :>> statement = "Rule one.";
    attribute :>> enforcedBy = "hasValidationScenario";
  }
}
"""
    _seed_minimal_repo(tmp_path, rules_text)
    doc = tmp_path / "docs" / "sample.md"
    doc.parent.mkdir(parents=True, exist_ok=True)
    doc.write_text("Valid citation R001 and invalid citations R099 and DE4SDV-ONT-R042.\n", encoding="utf-8")

    errors = rules_gate.run_check_errors(tmp_path)
    assert any("R099" in e for e in errors)
    assert any("DE4SDV-ONT-R042" in e for e in errors)
    assert not any("R001" in e for e in errors)
