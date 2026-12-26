"""Machine verification of baseline records, provenance SHAs, and issue templates (ADR 0029)."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINES_DIR = ROOT / "configuration-management" / "baselines"
BASELINE_REGISTER = ROOT / "configuration-management" / "baseline-register.md"
ADR_0029 = ROOT / "docs" / "architecture-decisions" / "0029-adopt-living-shared-assets-and-full-pleml-mbple.md"
ISSUE_TEMPLATES = ROOT / ".github" / "ISSUE_TEMPLATE"

PRE_REFACTOR_ANCHOR = "1ff71fdc"

# Backticked repo paths without wildcards that must exist on disk (or at 1ff71fdc for original SysML records).
_REPO_PATH_RE = re.compile(
    r"`((?:implementation|textual-notation-of-model|configuration-management|docs|"
    r"model-based-product-line-engineering)/[^`\s*]+)`"
)
# Short or full Git SHAs in backticks (7-40 lowercase hex chars, containing at least one digit and one a-f
# or preceded by commit/merged/tested/tree/baseline/base).
_SHA_WITH_CONTEXT_RE = re.compile(
    r"(?P<ctx>[^\n`]{0,40})`(?P<sha>[0-9a-f]{7,40})`"
)
_EXEMPT_SHA_CONTEXT = re.compile(r"(?:pre-squash|upstream|tree|VisionPilot|workflow revision)", re.IGNORECASE)


def _git_object_exists(spec: str) -> bool:
    result = subprocess.run(
        ["git", "-C", str(ROOT), "cat-file", "-e", spec],
        capture_output=True, check=False,
    )
    return result.returncode == 0


def _git_commit_is_ancestor_of_head(sha: str) -> bool:
    result = subprocess.run(
        ["git", "-C", str(ROOT), "merge-base", "--is-ancestor", sha, "HEAD"],
        capture_output=True, check=False,
    )
    return result.returncode == 0


def _looks_like_sha(sha: str, context: str) -> bool:
    if len(sha) == 40:
        return True
    if not (any(ch.isdigit() for ch in sha) and any(ch in "abcdef" for ch in sha)):
        return False
    return bool(re.search(r"\b(?:commit|merged|tested|base|anchor|bench|PR #\d+)\b", context, re.IGNORECASE))


def test_baseline_records_cite_reachable_git_shas_unless_qualified() -> None:
    """Every commit SHA cited in baseline records and register must be reachable from HEAD unless qualified."""
    records = [*sorted(BASELINES_DIR.glob("*.md")), BASELINE_REGISTER]
    assert len(records) > 1, "expected baseline records under configuration-management/baselines/"
    unreachable: list[str] = []
    for path in records:
        text = path.read_text(encoding="utf-8")
        for match in _SHA_WITH_CONTEXT_RE.finditer(text):
            sha = match.group("sha")
            ctx = match.group("ctx")
            if not _looks_like_sha(sha, ctx):
                continue
            if _EXEMPT_SHA_CONTEXT.search(ctx):
                continue
            if not _git_commit_is_ancestor_of_head(sha):
                unreachable.append(f"{path.relative_to(ROOT)}: `{sha}` (context: {ctx.strip()!r})")
    assert unreachable == [], f"Unreachable unqualified SHAs in baseline records: {unreachable}"


def test_baseline_records_cite_existing_repository_paths() -> None:
    """Every concrete repository path cited in baseline records must exist on disk (or at 1ff71fdc for archived SysML)."""
    missing: list[str] = []
    for path in sorted(BASELINES_DIR.glob("*.md")):
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            is_archived_sysml = "Original SysML record" in line
            for match in _REPO_PATH_RE.finditer(line):
                rel = match.group(1).rstrip("/")
                target = ROOT / rel
                if target.exists():
                    continue
                if is_archived_sysml and _git_object_exists(f"{PRE_REFACTOR_ANCHOR}:{rel}"):
                    continue
                missing.append(f"{path.relative_to(ROOT)}:{lineno}: `{rel}`")
    assert missing == [], f"Missing repository paths in baseline records: {missing}"


def test_adr_0029_status_records_both_proposal_and_acceptance_prs() -> None:
    """ADR 0029 must distinguish PR #663 (proposed) from PR #664 (accepted)."""
    text = ADR_0029.read_text(encoding="utf-8")
    assert "PR #663 (`6dde03d6`)" in text
    assert "PR #664" in text and "`995761b1`" in text
    assert "Accepted on 2026-12-07 via PR #663" not in text


def test_baseline_register_uses_consistent_dates_and_anchor_tag() -> None:
    """Baseline register dates and SHAs stay consistent with individual baseline records."""
    text = BASELINE_REGISTER.read_text(encoding="utf-8")
    assert "BL-DRIVING-001-P11" in text and "| 2026-11-13 |" in text
    assert "merged `3f9f4f30`, pre-squash `508649ba`" in text
    # Only the migrated baselines use this anchor. New closures have their own tags.
    historical = {"BL-MW-010-P12", "BL-MW-011-P12", "BL-DRIVING-001-P11", "BL-DRIVING-002-P11",
                  "BL-EE-001-P11", "BL-EE-002-P11", "BL-ODD-001-P11"}
    anchored = [line.split("|")[1].strip() for line in text.splitlines()
                if line.startswith("| BL-") and "baseline/pre-mbple-consolidation-2026-12" in line]
    assert sorted(anchored) == sorted(historical)


def test_github_issue_templates_have_no_stale_paths_or_sysml_v1_terms() -> None:
    """No GitHub issue template may reference non-existent model/ or specs/ roots or SysML v1 ::block::."""
    violations: list[str] = []
    stale_patterns = (
        (re.compile(r"(?<![A-Za-z0-9_-])model/"), "non-existent root `model/`"),
        (re.compile(r"(?<![A-Za-z0-9_-])specs/"), "non-existent root `specs/`"),
        (re.compile(r"::block::", re.IGNORECASE), "SysML v1 `block` keyword"),
    )
    for path in sorted(ISSUE_TEMPLATES.glob("*.yml")):
        text = path.read_text(encoding="utf-8")
        for lineno, line in enumerate(text.splitlines(), start=1):
            for pattern, label in stale_patterns:
                if pattern.search(line):
                    violations.append(f"{path.relative_to(ROOT)}:{lineno}: {label}")
    assert violations == [], f"Stale paths or SysML v1 terms in issue templates: {violations}"


_INTERNAL_STAGE_JARGON_RE = re.compile(r"\bstage\s+[0-9][a-z]?\b", re.IGNORECASE)


def test_contributor_docs_contain_no_internal_rollout_stage_jargon() -> None:
    """Contributor-facing docs and templates must not expose internal migration-plan stage numbers (Stage 0..5)."""
    targets = [
        ROOT / "README.md",
        ROOT / "CONTRIBUTING.md",
        ROOT / "AGENTS.md",
        *sorted((ROOT / "docs/getting-started").rglob("*.md")),
        *sorted((ROOT / "docs/naming").rglob("*.md")),
        *sorted((ROOT / "docs/product-line-engineering").rglob("*.md")),
        *sorted((ROOT / "model-based-product-line-engineering").rglob("README.md")),
        *sorted((ROOT / "configuration-management").rglob("*.md")),
        *sorted(ISSUE_TEMPLATES.glob("*.yml")),
    ]
    violations: list[str] = []
    for path in targets:
        if not path.is_file():
            continue
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            match = _INTERNAL_STAGE_JARGON_RE.search(line)
            if match:
                violations.append(f"{path.relative_to(ROOT)}:{lineno}: {match.group(0)!r}")
    assert violations == [], (
        "Internal rollout stage numbers belong in docs/plans/ or ADRs, not contributor docs: "
        f"{violations}"
    )
