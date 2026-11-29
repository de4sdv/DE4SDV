#!/usr/bin/env python3
"""Synchronize or verify the production-release table in baseline-register.md.

Queries successful runs of ``Deploy Public SysML API`` via ``gh api`` from
2026-10-11 onward, extracts the deployed commit SHA, verified privileged run
ID, deploy date, and served semantic authority (``sai-…``) from each run's job
logs, and either verifies parity (``--check``) or updates
``configuration-management/baseline-register.md`` (``--write``).

Already-recorded deploy run IDs are preserved without re-downloading expired
GitHub Actions logs unless ``--verify-all`` is passed.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTER = ROOT / "configuration-management" / "baseline-register.md"
DEFAULT_REPO = "de4sdv/DE4SDV"
DEPLOY_WORKFLOW_FILE = "deploy-public-sysml-api.yml"
MIN_RECORDED_DATE = "2026-10-11"

_RUN_LINK_RE = re.compile(r"^\[(\d+)\]\(https://github\.com/[^)]+/actions/runs/\1\)$")
_PRIV_VERIFIED_RE = re.compile(
    r"Privileged run verified:\s*(\d+)\s+for\s+([0-9a-f]{40})"
)
_DEPLOY_SHA_RE = re.compile(r"DEPLOY_SHA=([0-9a-f]{40})")
_SAI_RE = re.compile(r"(sai-[0-9a-f]{32})")
_DEPLOYED_AT_RE = re.compile(r'"deployed_at_utc":\s*"(\d{4}-\d{2}-\d{2})T')


@dataclass(frozen=True)
class ProductionRelease:
    commit: str
    tag: str
    deployed: str
    deploy_run_id: str
    privileged_run_id: str
    semantic_authority: str
    workflow_head: str = ""

    def format_row(self, repo: str = DEFAULT_REPO) -> str:
        tag_cell = "none" if self.tag == "none" else f"`{self.tag}`"
        auth_cell = (
            self.semantic_authority
            if "`" in self.semantic_authority
            else f"`{self.semantic_authority}`"
        )
        return (
            f"| `{self.commit}` | {tag_cell} | {self.deployed} "
            f"| [{self.deploy_run_id}](https://github.com/{repo}/actions/runs/{self.deploy_run_id}) "
            f"| [{self.privileged_run_id}](https://github.com/{repo}/actions/runs/{self.privileged_run_id}) "
            f"| {auth_cell} |"
        )


def _find_production_table_bounds(lines: list[str]) -> tuple[int, int]:
    """Return ``(header_idx, end_idx)`` for the table under ``## Production releases``."""
    section_start: int | None = None
    for idx, line in enumerate(lines):
        if re.match(r"^##\s+Production releases\s*$", line):
            section_start = idx + 1
            break
    if section_start is None:
        raise ValueError("Missing '## Production releases' section")

    table_start: int | None = None
    for idx in range(section_start, len(lines)):
        if lines[idx].startswith("## "):
            break
        if lines[idx].lstrip().startswith("|"):
            table_start = idx
            break
    if table_start is None:
        raise ValueError("Missing Markdown table under '## Production releases'")

    table_end = table_start
    while table_end < len(lines) and lines[table_end].lstrip().startswith("|"):
        table_end += 1

    if table_end - table_start < 2:
        raise ValueError("Incomplete Markdown table under '## Production releases'")
    return table_start, table_end


def parse_register_table(text: str) -> list[ProductionRelease]:
    """Parse existing production-release rows from ``baseline-register.md``."""
    lines = text.splitlines()
    table_start, table_end = _find_production_table_bounds(lines)
    releases: list[ProductionRelease] = []
    for line in lines[table_start + 2 : table_end]:
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 6:
            raise ValueError(f"Expected 6 columns in row: {line!r}")
        commit = cells[0].strip("`")
        tag = "none" if cells[1] == "none" else cells[1].strip("`")
        deployed = cells[2]
        deploy_match = _RUN_LINK_RE.match(cells[3])
        priv_match = _RUN_LINK_RE.match(cells[4])
        if not deploy_match or not priv_match:
            raise ValueError(f"Invalid GitHub Actions run link in row: {line!r}")
        releases.append(
            ProductionRelease(
                commit=commit,
                tag=tag,
                deployed=deployed,
                deploy_run_id=deploy_match.group(1),
                privileged_run_id=priv_match.group(1),
                semantic_authority=cells[5],
            )
        )
    return releases


def parse_deploy_log(
    log_text: str,
    *,
    deploy_run_id: str,
    workflow_head: str,
    fallback_date: str,
    tag: str = "none",
) -> ProductionRelease:
    """Extract a ``ProductionRelease`` record from a deploy job log."""
    priv_match = _PRIV_VERIFIED_RE.search(log_text)
    if not priv_match:
        raise ValueError(
            f"Deploy run {deploy_run_id}: log missing 'Privileged run verified: <id> for <sha>'"
        )
    priv_run_id, commit = priv_match.group(1), priv_match.group(2)

    deploy_sha_match = _DEPLOY_SHA_RE.search(log_text)
    if deploy_sha_match and deploy_sha_match.group(1) != commit:
        raise ValueError(
            f"Deploy run {deploy_run_id}: DEPLOY_SHA {deploy_sha_match.group(1)} != verified {commit}"
        )

    sai_match = _SAI_RE.search(log_text)
    if not sai_match:
        raise ValueError(f"Deploy run {deploy_run_id}: log missing sai- semantic authority")

    date_match = _DEPLOYED_AT_RE.search(log_text)
    deployed = date_match.group(1) if date_match else fallback_date

    return ProductionRelease(
        commit=commit,
        tag=tag,
        deployed=deployed,
        deploy_run_id=deploy_run_id,
        privileged_run_id=priv_run_id,
        semantic_authority=sai_match.group(1),
        workflow_head=workflow_head,
    )


def diff_releases(
    existing: list[ProductionRelease],
    fetched: list[ProductionRelease],
) -> list[str]:
    """Compare existing register rows against fetched successful deploy runs."""
    by_run = {rel.deploy_run_id: rel for rel in existing}
    errors: list[str] = []
    for rel in sorted(fetched, key=lambda r: (r.deployed, int(r.deploy_run_id))):
        current = by_run.get(rel.deploy_run_id)
        if current is None:
            errors.append(
                f"missing production release: run {rel.deploy_run_id} ({rel.deployed}, commit {rel.commit[:8]})"
            )
            continue
        if current.commit != rel.commit:
            errors.append(
                f"deploy run {rel.deploy_run_id}: commit mismatch (register {current.commit} != log {rel.commit})"
            )
        if current.privileged_run_id != rel.privileged_run_id:
            errors.append(
                f"deploy run {rel.deploy_run_id}: privileged run mismatch "
                f"(register {current.privileged_run_id} != log {rel.privileged_run_id})"
            )
        if rel.semantic_authority not in current.semantic_authority:
            errors.append(
                f"deploy run {rel.deploy_run_id}: semantic authority mismatch "
                f"(register {current.semantic_authority!r} does not contain {rel.semantic_authority!r})"
            )
    return errors


def merge_releases(
    existing: list[ProductionRelease],
    fetched: list[ProductionRelease],
) -> list[ProductionRelease]:
    """Merge newly fetched deploys into existing register rows in chronological order."""
    merged = {rel.deploy_run_id: rel for rel in existing}
    for rel in fetched:
        if rel.deploy_run_id not in merged:
            merged[rel.deploy_run_id] = rel
    return sorted(merged.values(), key=lambda r: (r.deployed, int(r.deploy_run_id)))


def update_register_text(
    text: str,
    releases: list[ProductionRelease],
    *,
    repo: str = DEFAULT_REPO,
) -> str:
    """Replace only the production-release Markdown table inside ``baseline-register.md``."""
    lines = text.splitlines()
    table_start, table_end = _find_production_table_bounds(lines)
    header = lines[table_start : table_start + 2]
    body = [rel.format_row(repo=repo) for rel in releases]
    updated = [*lines[:table_start], *header, *body, *lines[table_end:]]
    return "\n".join(updated) + "\n"


def _gh_api_json(endpoint: str) -> dict:
    output = subprocess.check_output(["gh", "api", endpoint], text=True)
    return json.loads(output)


def _git_release_tag(root: Path, commit: str) -> str:
    try:
        out = subprocess.check_output(
            ["git", "-C", str(root), "tag", "--points-at", commit],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except subprocess.CalledProcessError:
        return "none"
    tags = [t for t in out.splitlines() if t.startswith("release-")]
    return tags[0] if tags else "none"


def fetch_deploy_releases(
    *,
    repo: str,
    root: Path,
    known_run_ids: set[str],
    limit: int = 50,
    verify_all: bool = False,
) -> list[ProductionRelease]:
    """Fetch successful ``Deploy Public SysML API`` runs from GitHub Actions."""
    payload = _gh_api_json(
        f"repos/{repo}/actions/workflows/{DEPLOY_WORKFLOW_FILE}/runs?status=success&per_page={limit}"
    )
    runs = payload.get("workflow_runs", [])
    fetched: list[ProductionRelease] = []

    for run in runs:
        created = str(run.get("created_at", ""))[:10]
        if created < MIN_RECORDED_DATE:
            continue
        run_id = str(run["id"])
        if not verify_all and run_id in known_run_ids:
            continue
        jobs = _gh_api_json(f"repos/{repo}/actions/runs/{run_id}/jobs").get("jobs", [])
        combined_logs: list[str] = []
        for job in jobs:
            try:
                log_chunk = subprocess.check_output(
                    ["gh", "api", f"repos/{repo}/actions/jobs/{job['id']}/logs"],
                    text=True,
                    stderr=subprocess.DEVNULL,
                )
                combined_logs.append(log_chunk)
            except subprocess.CalledProcessError:
                continue
        if not combined_logs:
            raise RuntimeError(
                f"Deploy run {run_id} ({created}): unable to download job logs (may be expired)"
            )
        combined = "\n".join(combined_logs)
        fallback_date = str(run.get("updated_at") or run.get("created_at") or "")[:10]
        prelim = parse_deploy_log(
            combined,
            deploy_run_id=run_id,
            workflow_head=str(run.get("head_sha", "")),
            fallback_date=fallback_date,
        )
        tag = _git_release_tag(root, prelim.commit)
        fetched.append(
            ProductionRelease(
                commit=prelim.commit,
                tag=tag,
                deployed=prelim.deployed,
                deploy_run_id=prelim.deploy_run_id,
                privileged_run_id=prelim.privileged_run_id,
                semantic_authority=prelim.semantic_authority,
                workflow_head=prelim.workflow_head,
            )
        )
    return fetched


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check or update configuration-management/baseline-register.md from GitHub Actions deploy runs."
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--check",
        action="store_true",
        help="Fail non-zero if any successful production deploy is missing or mismatched.",
    )
    mode.add_argument(
        "--write",
        action="store_true",
        help="Update baseline-register.md in place with any missing successful deploys.",
    )
    parser.add_argument("--repo", default=DEFAULT_REPO, help="GitHub repository (owner/name).")
    parser.add_argument(
        "--register",
        type=Path,
        default=DEFAULT_REGISTER,
        help="Path to baseline-register.md.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=50,
        help="Maximum number of successful deploy workflow runs to inspect.",
    )
    parser.add_argument(
        "--verify-all",
        action="store_true",
        help="Re-download and verify logs for already-recorded deploy runs too (fails if old logs expired).",
    )
    args = parser.parse_args(argv)

    original = args.register.read_text(encoding="utf-8")
    existing = parse_register_table(original)
    known_ids = {rel.deploy_run_id for rel in existing}

    fetched = fetch_deploy_releases(
        repo=args.repo,
        root=ROOT,
        known_run_ids=known_ids,
        limit=args.limit,
        verify_all=args.verify_all,
    )

    if args.check:
        errors = diff_releases(existing, fetched)
        if errors:
            print("Baseline register is out of sync with successful production deploys:")
            for err in errors:
                print(f"- {err}")
            return 1
        print(
            f"Baseline register matches GitHub Actions ({len(existing)} recorded production releases)."
        )
        return 0

    merged = merge_releases(existing, fetched)
    updated = update_register_text(original, merged, repo=args.repo)
    if updated == original:
        print("Baseline register is already up to date.")
        return 0
    args.register.write_text(updated, encoding="utf-8")
    print(f"Updated {args.register} ({len(existing)} -> {len(merged)} production releases).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
