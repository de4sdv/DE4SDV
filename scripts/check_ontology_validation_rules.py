#!/usr/bin/env python3
"""Gate for model-resident DE4SDV ontology validation rules (DE4SDV-ONT-R001..R010).

Reads ``OntologyValidationRule`` item records from
``textual-notation-of-model/packages/methods/de4sdv/de4sdv_ontology_validation_rules.sysml``
and fails closed when:
1. any rule record lacks a valid ``ruleId``, non-empty ``statement``, or ``enforcedBy``;
2. any ``enforcedBy`` value is neither ``"review"``, ``"none"``, nor a live check
   identifier declared in ``de4sdv_increment_workflow.sysml``;
3. any cited ``DE4SDV-ONT-R###`` or standalone ``R0##`` rule identifier in governed
   model, script, or documentation paths does not resolve to a declared rule record.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import sys

RULES_FILE = "textual-notation-of-model/packages/methods/de4sdv/de4sdv_ontology_validation_rules.sysml"
WORKFLOW_FILE = "textual-notation-of-model/packages/methods/de4sdv/de4sdv_increment_workflow.sysml"
SPECIAL_ENFORCEMENT = frozenset({"review", "none"})

CITATION_SCAN_PATHS = (
    "textual-notation-of-model",
    "scripts",
    "docs",
    "approach",
    "methodologies",
    "AGENTS.md",
)
CITATION_EXTENSIONS = frozenset({".sysml", ".py", ".md", ".yaml", ".yml"})
EXCLUDED_PARTS = frozenset({"__pycache__", ".sysand", "diagrams"})

_RULE_ID_RE = re.compile(r"^DE4SDV-ONT-R\d{3}$")
_ITEM_HEADER_RE = re.compile(
    r"\bitem\s+<'([^']+)'>\s+([A-Za-z_][A-Za-z0-9_]*)\s*:\s*OntologyValidationRule\s*\{"
)
_STRING_ATTR_RE = re.compile(
    r'\battribute\s+:>>\s*(ruleId|statement|enforcedBy)\s*=\s*"((?:[^"\\]|\\.)*)"\s*;'
)
_WORKFLOW_CHECK_RE = re.compile(r':>>\s*check\s*=\s*"([^"]+)"\s*;')
_LONG_CITATION_RE = re.compile(r"\b(DE4SDV-ONT-R\d{3})\b")
_SHORT_CITATION_RE = re.compile(r"(?<![A-Za-z0-9_-])R(0\d{2})(?![A-Za-z0-9_-])")


@dataclass(frozen=True)
class ValidationRuleRecord:
    short_name: str
    usage_name: str
    rule_id: str
    statement: str
    enforced_by: str


def _strip_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


def _extract_brace_block(text: str, open_brace_index: int) -> str | None:
    depth = 0
    in_string = False
    escaped = False
    for index in range(open_brace_index, len(text)):
        ch = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[open_brace_index + 1 : index]
    return None


def load_validation_rules(root: Path) -> tuple[list[ValidationRuleRecord], list[str]]:
    """Parse ``OntologyValidationRule`` item records from the kernel rules file."""
    rules_path = root / RULES_FILE
    if not rules_path.exists():
        return [], [f"missing ontology validation rules file: {RULES_FILE}"]

    raw = rules_path.read_text(encoding="utf-8")
    code = _strip_comments(raw)
    errors: list[str] = []

    if re.search(r"\bconstraint\s+ontologyRule", code):
        errors.append(f"{RULES_FILE}: legacy empty constraint stubs are forbidden; use OntologyValidationRule item records")

    records: list[ValidationRuleRecord] = []
    seen_ids: set[str] = set()
    for match in _ITEM_HEADER_RE.finditer(code):
        short_name, usage_name = match.group(1), match.group(2)
        block = _extract_brace_block(code, match.end() - 1)
        if block is None:
            errors.append(f"{RULES_FILE}: unclosed item block for {usage_name}")
            continue
        attrs = {m.group(1): m.group(2).strip() for m in _STRING_ATTR_RE.finditer(block)}
        rule_id = attrs.get("ruleId", "")
        statement = attrs.get("statement", "")
        enforced_by = attrs.get("enforcedBy", "")

        if not _RULE_ID_RE.fullmatch(rule_id):
            errors.append(f"{RULES_FILE}: {usage_name} has invalid ruleId {rule_id!r}")
        elif rule_id != short_name:
            errors.append(f"{RULES_FILE}: {usage_name} short name {short_name!r} does not match ruleId {rule_id!r}")
        elif rule_id in seen_ids:
            errors.append(f"{RULES_FILE}: duplicate ruleId {rule_id!r}")
        else:
            seen_ids.add(rule_id)

        if not statement:
            errors.append(f"{RULES_FILE}: {usage_name} ({rule_id or short_name}) has an empty statement")
        if not enforced_by:
            errors.append(f"{RULES_FILE}: {usage_name} ({rule_id or short_name}) has an empty enforcedBy")

        records.append(ValidationRuleRecord(short_name, usage_name, rule_id, statement, enforced_by))

    if not records:
        errors.append(f"{RULES_FILE}: declares no OntologyValidationRule item records")

    return records, errors


def load_workflow_check_ids(root: Path) -> tuple[frozenset[str], list[str]]:
    """Collect every live check identifier declared in ``de4sdv_increment_workflow.sysml``."""
    workflow_path = root / WORKFLOW_FILE
    if not workflow_path.exists():
        return frozenset(), [f"missing increment workflow file: {WORKFLOW_FILE}"]
    code = _strip_comments(workflow_path.read_text(encoding="utf-8"))
    found = frozenset(match.group(1).strip() for match in _WORKFLOW_CHECK_RE.finditer(code))
    if not found:
        return frozenset(), [f"{WORKFLOW_FILE}: declares no MethodCheck identifiers"]
    return found, []


def _iter_citation_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for rel in CITATION_SCAN_PATHS:
        target = root / rel
        if not target.exists():
            continue
        if target.is_file():
            files.append(target)
            continue
        for path in sorted(target.rglob("*")):
            if not path.is_file():
                continue
            if path.suffix not in CITATION_EXTENSIONS:
                continue
            if any(part in EXCLUDED_PARTS for part in path.relative_to(root).parts):
                continue
            files.append(path)
    return files


def run_check_errors(root: Path | None = None) -> list[str]:
    """Verify validation rule records, workflow check references, and repository citations."""
    repo_root = root or Path(__file__).resolve().parents[1]
    records, errors = load_validation_rules(repo_root)
    workflow_checks, wf_errors = load_workflow_check_ids(repo_root)
    errors.extend(wf_errors)

    declared_ids = {record.rule_id for record in records if _RULE_ID_RE.fullmatch(record.rule_id)}

    if workflow_checks:
        for record in records:
            if not record.enforced_by:
                continue
            if record.enforced_by in SPECIAL_ENFORCEMENT:
                continue
            if record.enforced_by not in workflow_checks:
                errors.append(
                    f"{RULES_FILE}: {record.rule_id or record.usage_name} names unknown check "
                    f"{record.enforced_by!r} (must be a check id in {WORKFLOW_FILE}, 'review', or 'none')"
                )

    for path in _iter_citation_files(repo_root):
        rel = path.relative_to(repo_root).as_posix()
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            for match in _LONG_CITATION_RE.finditer(line):
                cited = match.group(1)
                if cited not in declared_ids:
                    errors.append(f"{rel}:{lineno}: cited rule {cited} is not declared in {RULES_FILE}")
            for match in _SHORT_CITATION_RE.finditer(line):
                cited = f"DE4SDV-ONT-R{match.group(1)}"
                if cited not in declared_ids:
                    errors.append(
                        f"{rel}:{lineno}: cited rule R{match.group(1)} ({cited}) is not declared in {RULES_FILE}"
                    )

    return errors


def main() -> int:
    errors = run_check_errors()
    if errors:
        print("Ontology validation rules check failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print("Ontology validation rules check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
