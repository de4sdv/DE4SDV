#!/usr/bin/env python3
"""Consistency checks for governed program-management Markdown documents.

Verifies without duplicating model semantics that:

- every ``INC-*`` and ``GAP-*`` identifier cited in ``ROADMAP.md`` exists as a
  declared SysML v2 short name in the production model roots;
- every ``ADR NNNN`` cited in ``ROADMAP.md`` or ``GOVERNANCE.md`` resolves to a
  document under ``docs/architecture-decisions/``;
- the four program outcome titles in ``GOVERNANCE.md`` section 2 match the
  numbered outcome headings in ``ROADMAP.md`` in exact order; and
- the production-release table in
  ``configuration-management/baseline-register.md`` is well-formed (40-hex
  commits, ISO dates, unique deploy run IDs, non-decreasing dates).

This check inspects repository Markdown and SysML declarations only. It does
not query GitHub Actions (use ``scripts/sync_baseline_register.py --check``
for live deploy-run parity) and makes no compliance or acceptance claim.
"""

from __future__ import annotations

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]

SYSML_MODEL_ROOTS = (
    Path("textual-notation-of-model"),
    Path("model-based-product-line-engineering/product-models"),
    Path("model-based-product-line-engineering/scoping"),
    Path("model-based-product-line-engineering/feature-models"),
    Path("model-based-product-line-engineering/feature-configurations"),
)
EXCLUDED_PARTS = frozenset({"fixtures", "fixture", "snapshots", "libraries"})

_FENCE_RE = re.compile(r"```.*?```", re.DOTALL)
_SHORT_NAME_RE = re.compile(r"<'((?:INC|GAP)-[A-Z0-9]+-\d+)'>")
_MODEL_REF_RE = re.compile(r"\b((?:INC|GAP)-[A-Z0-9]+-\d+)\b")
_ADR_REF_RE = re.compile(r"\bADR\s+(\d{4})\b")
_HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_RUN_LINK_RE = re.compile(
    r"^\[(\d+)\]\(https://github\.com/de4sdv/DE4SDV/actions/runs/\1\)$"
)


def strip_fenced_blocks(text: str) -> str:
    return _FENCE_RE.sub("", text)


def collect_declared_model_ids(root: Path) -> set[str]:
    """Collect declared ``INC-*`` and ``GAP-*`` short names from production SysML."""
    declared: set[str] = set()
    for rel_root in SYSML_MODEL_ROOTS:
        base = root / rel_root
        if not base.exists():
            continue
        for sysml_file in sorted(base.rglob("*.sysml")):
            rel_parts = sysml_file.relative_to(base).parts
            if any(part in EXCLUDED_PARTS for part in rel_parts):
                continue
            text = sysml_file.read_text(encoding="utf-8")
            declared.update(_SHORT_NAME_RE.findall(text))
    return declared


def collect_adr_numbers(root: Path) -> set[str]:
    adr_dir = root / "docs" / "architecture-decisions"
    if not adr_dir.is_dir():
        return set()
    numbers: set[str] = set()
    for path in adr_dir.glob("[0-9][0-9][0-9][0-9]-*.md"):
        numbers.add(path.name[:4])
    return numbers


def _section_body(text: str, heading_pattern: str) -> str | None:
    lines = text.splitlines()
    start: int | None = None
    for idx, line in enumerate(lines):
        if re.match(heading_pattern, line):
            start = idx + 1
            break
    if start is None:
        return None
    end = len(lines)
    for idx in range(start, len(lines)):
        if lines[idx].startswith("## "):
            end = idx
            break
    return "\n".join(lines[start:end])


def extract_governance_outcomes(governance_text: str) -> list[str]:
    body = _section_body(governance_text, r"^##\s+2\.\s+Project Status\s*$")
    if body is None:
        return []
    outcomes: list[str] = []
    for line in body.splitlines():
        match = re.match(r"^\s*-\s+\*\*([^*]+)\*\*", line)
        if match:
            outcomes.append(match.group(1).strip())
    return outcomes


def extract_roadmap_outcomes(roadmap_text: str) -> list[str]:
    body = _section_body(roadmap_text, r"^##\s+Current outcome goals\s*$")
    if body is None:
        return []
    outcomes: list[str] = []
    for line in body.splitlines():
        match = re.match(r"^###\s+\d+\.\s+(.+?)\s*$", line)
        if match:
            outcomes.append(match.group(1).strip())
    return outcomes


def check_baseline_register_table(register_path: Path) -> list[str]:
    errors: list[str] = []
    if not register_path.is_file():
        return [f"missing baseline register: {register_path.as_posix()}"]
    text = register_path.read_text(encoding="utf-8")
    body = _section_body(text, r"^##\s+Production releases\s*$")
    if body is None:
        return ["configuration-management/baseline-register.md: missing '## Production releases' section"]

    table_lines = [
        line.strip()
        for line in body.splitlines()
        if line.strip().startswith("|")
    ]
    if len(table_lines) < 3:
        return ["configuration-management/baseline-register.md: production-release table has no data rows"]

    seen_deploy_runs: set[str] = set()
    prev_date = ""
    for row_index, line in enumerate(table_lines[2:], start=1):
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) != 6:
            errors.append(
                f"baseline-register.md production row {row_index}: expected 6 columns, found {len(cells)}"
            )
            continue
        commit_cell, _tag_cell, deployed, deploy_run, priv_run, authority = cells
        commit = commit_cell.strip("`")
        if not _HEX40_RE.match(commit):
            errors.append(
                f"baseline-register.md production row {row_index}: commit {commit_cell!r} is not a 40-hex SHA"
            )
        if not _ISO_DATE_RE.match(deployed):
            errors.append(
                f"baseline-register.md production row {row_index}: deployed date {deployed!r} is not YYYY-MM-DD"
            )
        elif prev_date and deployed < prev_date:
            errors.append(
                f"baseline-register.md production row {row_index}: date {deployed} precedes previous row {prev_date}"
            )
        else:
            prev_date = deployed

        deploy_match = _RUN_LINK_RE.match(deploy_run)
        if not deploy_match:
            errors.append(
                f"baseline-register.md production row {row_index}: invalid deploy run link {deploy_run!r}"
            )
        else:
            run_id = deploy_match.group(1)
            if run_id in seen_deploy_runs:
                errors.append(
                    f"baseline-register.md production row {row_index}: duplicate deploy run id {run_id}"
                )
            seen_deploy_runs.add(run_id)

        if not _RUN_LINK_RE.match(priv_run):
            errors.append(
                f"baseline-register.md production row {row_index}: invalid privileged run link {priv_run!r}"
            )

        if "sai-" not in authority:
            errors.append(
                f"baseline-register.md production row {row_index}: semantic authority {authority!r} names no sai- identity"
            )

    return errors


def run_check_errors(root: Path | None = None) -> list[str]:
    base = ROOT if root is None else Path(root)
    errors: list[str] = []

    roadmap_path = base / "ROADMAP.md"
    governance_path = base / "GOVERNANCE.md"
    register_path = base / "configuration-management" / "baseline-register.md"

    if not roadmap_path.is_file():
        errors.append("missing ROADMAP.md")
        return errors
    if not governance_path.is_file():
        errors.append("missing GOVERNANCE.md")
        return errors

    roadmap_text = roadmap_path.read_text(encoding="utf-8")
    governance_text = governance_path.read_text(encoding="utf-8")

    # 1. Model ID references in ROADMAP.md must resolve to declared SysML short names.
    declared_ids = collect_declared_model_ids(base)
    referenced_ids = sorted(set(_MODEL_REF_RE.findall(strip_fenced_blocks(roadmap_text))))
    for ident in referenced_ids:
        if ident not in declared_ids:
            errors.append(
                f"ROADMAP.md references {ident}, which is not declared as <'{ident}'> in production SysML models"
            )

    # 2. ADR references in ROADMAP.md and GOVERNANCE.md must resolve to files.
    known_adrs = collect_adr_numbers(base)
    for rel_name, doc_text in (("ROADMAP.md", roadmap_text), ("GOVERNANCE.md", governance_text)):
        for adr_num in sorted(set(_ADR_REF_RE.findall(strip_fenced_blocks(doc_text)))):
            if adr_num not in known_adrs:
                errors.append(
                    f"{rel_name} references ADR {adr_num}, but docs/architecture-decisions/{adr_num}-*.md does not exist"
                )

    # 3. Outcome goal titles in GOVERNANCE.md §2 and ROADMAP.md must match exactly.
    gov_outcomes = extract_governance_outcomes(governance_text)
    road_outcomes = extract_roadmap_outcomes(roadmap_text)
    if not gov_outcomes:
        errors.append("GOVERNANCE.md section 2 lists no bold program outcome goals")
    if not road_outcomes:
        errors.append("ROADMAP.md '## Current outcome goals' lists no numbered outcome headings")
    if gov_outcomes and road_outcomes and gov_outcomes != road_outcomes:
        errors.append(
            f"program outcome drift between GOVERNANCE.md ({gov_outcomes}) and ROADMAP.md ({road_outcomes})"
        )

    # 4. Production-release table in baseline-register.md is structurally valid.
    errors.extend(check_baseline_register_table(register_path))

    return errors


def main() -> int:
    errors = run_check_errors()
    if errors:
        print("Program governance link check failed:")
        for err in errors:
            print(f"- {err}")
        return 1
    print("Program governance link check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
