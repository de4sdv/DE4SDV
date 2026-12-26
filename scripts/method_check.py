#!/usr/bin/env python3
"""Method check of one revision: every increment the model declares, evaluated offline.

Reads a full-model JSON export of one revision, finds the increments the model
declares (through their charters and short names; none is named here), runs
the evaluation entry point ``scripts/evaluate_increment.py`` once per
increment, and writes:

- ``<output-dir>/method-check.json``: per increment, ``next`` (the first
  check the agent can act on), the gap counts, the phase exits, the declared
  phases without executable checks (reported, never evaluated) and the full
  entry-point report under ``evaluation``;
- ``<output-dir>/<increment id>.json``: each entry-point report;
- ``<output-dir>/method-check.md``: a readable summary, also appended to
  ``--summary`` (for example ``$GITHUB_STEP_SUMMARY``) and printed.

    python scripts/method_check.py --export model-export.json \\
        --revision <40-hex commit> --output-dir method-check \\
        [--summary "$GITHUB_STEP_SUMMARY"] [--artifact method-check-<commit>]

When the licensed export of the revision failed, ``--export-failed
<diagnostics file>`` replaces ``--export``: nothing is evaluated, and the same
three outputs report the failure with the diagnostics the export recorded
(``scripts/export_sysml_api_baseline.py --diagnostics``; a missing file is
reported as such).

The check also runs the export half of the successor parity
(``de4sdv.semantic.successor_parity.export_parity``): the method's reading of
``allocatedTo`` and ``hasValidationScenario`` and the export-snapshot traversal
that the semantic service runs must return the same facts, one per witness,
with no reader problem and no incomplete answer, and every allocation must be
readable and binary. The privileged ingestion runs the same checks and
compares the facts with the imported API revision, so a model it would refuse
for its content fails here, on the pull request, first.

Advisory: gaps never fail the check (owner decision 3: the delivery gate stays
advisory). Exit code 1 only for a technical error: an unreadable or refused
export, a failed export, an export of another revision, increments that
cannot be identified, an entry point that refuses or fails, a method that
cannot be read (an invalid workflow), or a successor parity that fails.
Read-only; no API or network.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Callable, Mapping, NamedTuple, Sequence

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import check_closure_review  # noqa: E402
from de4sdv.semantic import method_evaluator as me  # noqa: E402
from de4sdv.semantic.export_evaluation import (  # noqa: E402
    ExportEvaluationRefused,
    export_view,
    load_export_snapshot,
)
from de4sdv.semantic.increment_discovery import DeclaredIncrement, declared_increments  # noqa: E402
from de4sdv.semantic.increment_evaluation import PHASE_NOT_DECLARED  # noqa: E402
from de4sdv.semantic.living_evaluation import (  # noqa: E402
    RECEIPTS_DIR,
    build_pleml_corpus_context,
    evaluate_domain,
    evaluate_pleml_integrity,
    evaluate_product,
)
from de4sdv.semantic.living_scope import (  # noqa: E402
    FEATURE_MODELS_PREFIX,
    discover_domains,
    discover_products,
)
from de4sdv.semantic.relation_checks import MethodSideInput  # noqa: E402
from de4sdv.semantic.responsibility import Chain, responsibilities  # noqa: E402
from de4sdv.semantic.successor_parity import export_parity  # noqa: E402
from de4sdv.sysml_api.errors import IdentityNotFoundError  # noqa: E402

ENTRY_POINT = ROOT / "scripts" / "evaluate_increment.py"
SCHEMA = "de4sdv-method-check/v1"
RESULT_FILE = "method-check.json"
SUMMARY_FILE = "method-check.md"
ENTRY_POINT_TIMEOUT_SECONDS = 900
POLICY = "advisory: gaps never fail this check; only a technical error does"
CLAIM_BOUNDARY = ("model-content checks of the method declared in the evaluated revision; "
                  "no acceptance, compliance or certification claim")
EXPORT_FAILED = "the licensed export of this revision failed, so no increment was evaluated"

OUTCOME_EVALUATED = "evaluated"
OUTCOME_UNAVAILABLE = "method-unavailable"
OUTCOME_INVALID = "method-invalid"
OUTCOME_REFUSED = "refused"
OUTCOME_ERROR = "error"
#: A charter's increment the method cannot identify (owner decision D14): reported, never evaluated.
OUTCOME_NOT_EVALUATED = "not-evaluated"

#: Subjects shown per gap in the summary; the JSON carries all of them.
FIRST_SUBJECTS = 3
#: Rows per gap table in the summary; the JSON carries all of them.
MAX_ROWS = 25
_FULL_SHA = re.compile(r"\A[0-9a-f]{40}\Z")


class RunnerResult(NamedTuple):
    """What one entry-point process returned."""

    returncode: int
    stdout: str
    stderr: str


Runner = Callable[[Sequence[str]], RunnerResult]


def subprocess_runner(argv: Sequence[str]) -> RunnerResult:
    """Run the entry point in its own process (the production transport)."""
    try:
        completed = subprocess.run(list(argv), cwd=ROOT, capture_output=True, text=True,
                                   timeout=ENTRY_POINT_TIMEOUT_SECONDS, check=False)
    except subprocess.TimeoutExpired:
        return RunnerResult(-1, "", f"timed out after {ENTRY_POINT_TIMEOUT_SECONDS} seconds")
    return RunnerResult(completed.returncode, completed.stdout, completed.stderr)


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------


def check(
    export: Path,
    revision: str,
    output_dir: Path,
    *,
    runner: Runner = subprocess_runner,
    receipts_dir: Path | None = RECEIPTS_DIR,
) -> dict[str, Any]:
    """Evaluate every living domain, product model, and legacy increment the export declares; never raises on model content."""
    started = time.perf_counter()
    output_dir.mkdir(parents=True, exist_ok=True)
    result: dict[str, Any] = {
        "schema": SCHEMA, "revision": revision, "policy": POLICY, "claim_boundary": CLAIM_BOUNDARY,
        "export": {}, "domains": [], "products": [], "pleml_checks": {},
        "increments": [], "not_evaluated": [], "notes": [], "errors": [], "timings": {},
    }
    try:
        snapshot = load_export_snapshot(export)
    except ExportEvaluationRefused as error:
        # The entry point refuses such an export with exit code 2.
        result["errors"].append(f"the export is refused: {error}")
        return result
    except (OSError, ValueError, KeyError, TypeError) as error:
        result["errors"].append(f"the export cannot be read: {error}")
        return result
    result["export"] = {
        "git_commit": snapshot.revision.git_commit, "sha256": snapshot.export_sha256,
        "element_count": len(snapshot.elements), "identity_mode": snapshot.identity_mode,
        "semantic_authority": snapshot.semantic_authority_id,
    }
    if snapshot.revision.git_commit != revision:
        result["errors"].append(
            f"the export is of revision {snapshot.revision.git_commit or '(none)'}, not of {revision}")
        return result
    view = export_view(snapshot)
    try:
        discovery = declared_increments(view)
    except IdentityNotFoundError as error:
        result["errors"].append(f"the declared increments cannot be identified: {error}")
        return result
    result["notes"] = list(discovery.notes)
    result["not_evaluated"] = [
        {"outcome": OUTCOME_NOT_EVALUATED, "usage": dict(item.usage),
         "charters": [dict(charter) for charter in item.charters], "reason": item.reason, "notes": list(item.notes)}
        for item in discovery.not_evaluated]
    result["timings"]["discovery_seconds"] = round(time.perf_counter() - started, 3)
    parity_started = time.perf_counter()
    result["successor_parity"] = _successor_parity(view)
    if not result["successor_parity"].get("passed"):
        result["errors"].append(_parity_failure(result["successor_parity"]))
    result["timings"]["successor_parity_seconds"] = round(time.perf_counter() - parity_started, 3)

    # Continuous ADR 0029 evaluation: living shared-asset domains, product models, and PLEML integrity.
    living_started = time.perf_counter()
    try:
        for dom in discover_domains(view):
            ev = evaluate_domain(view, dom.domain_id, revision=snapshot.revision)
            status_doc = ev.status()
            gaps_doc = ev.gaps()
            next_doc = ev.next_obligation()
            report_name = f"domain-{dom.domain_id}.json"
            (output_dir / report_name).write_text(
                json.dumps({"status": status_doc, "gaps": gaps_doc, "next": next_doc}, indent=2) + "\n",
                encoding="utf-8",
            )
            result["domains"].append({
                "id": dom.domain_id,
                "system_layer": dom.system_layer,
                "report": report_name,
                "readiness": status_doc["readiness"],
                "conformance_verdict": status_doc["conformance_verdict"],
                "active_phases": list(ev.active_phases),
                "advisory": gaps_doc["advisory"],
                "open_gaps": status_doc["domain"].get("open_gaps") or [],
                "counts": status_doc.get("counts") or {},
                "verification_coverage": status_doc.get("verification_coverage") or {},
                "next": next_doc.get("next"),
                "next_reason": str(next_doc.get("reason") or ""),
                "method_side_blockers": status_doc.get("method_side_blockers") or [],
                "evaluation_key": ev.evaluation_key,
            })
        products = discover_products(view)
        has_feature_models = any(
            str(src).replace("\\", "/").lstrip("./").startswith(FEATURE_MODELS_PREFIX)
            for src in view.sources.values()
        )
        pleml_ctx = (
            build_pleml_corpus_context(view, receipts_dir=receipts_dir)
            if (result["domains"] or products or has_feature_models)
            else None
        )
        for prod in products:
            ev = evaluate_product(
                view,
                prod.product_id,
                revision=snapshot.revision,
                receipts_dir=receipts_dir,
                corpus_context=pleml_ctx,
            )
            status_doc = ev.status()
            gaps_doc = ev.gaps()
            next_doc = ev.next_obligation()
            report_name = f"product-{prod.product_id}.json"
            (output_dir / report_name).write_text(
                json.dumps({"status": status_doc, "gaps": gaps_doc, "next": next_doc}, indent=2) + "\n",
                encoding="utf-8",
            )
            pblock = status_doc["product"]
            result["products"].append({
                "id": prod.product_id,
                "report": report_name,
                "configuration_name": pblock.get("configuration_name"),
                "feature_model": pblock.get("feature_model"),
                "binding_mode": pblock.get("binding_mode"),
                "configuration_valid": pblock.get("configuration_valid"),
                "portfolio_admitted": pblock.get("portfolio_admitted"),
                "readiness": status_doc["readiness"],
                "conformance_verdict": status_doc["conformance_verdict"],
                "gates": status_doc.get("gates") or {},
                "counts": status_doc.get("counts") or {},
                "verification_coverage": status_doc.get("verification_coverage") or {},
                "next": next_doc.get("next"),
                "method_side_blockers": status_doc.get("method_side_blockers") or [],
                "evaluation_key": ev.evaluation_key,
            })
        if pleml_ctx is not None:
            result["pleml_checks"] = evaluate_pleml_integrity(
                view, receipts_dir=receipts_dir, corpus_context=pleml_ctx
            )
    except Exception as error:
        result["errors"].append(f"living-model or PLEML evaluation failed: {error}")
    result["timings"]["living_evaluation_seconds"] = round(time.perf_counter() - living_started, 3)

    try:
        result["architecture_review"] = _review_prompts(view)
    except (IdentityNotFoundError, MethodSideInput) as error:
        result["architecture_review"] = {"prompts": [], "unresolved": [str(error)]}
    del snapshot, view  # each entry-point process loads the export itself
    for increment in discovery.increments:
        entry, errors = _evaluate(increment, export, output_dir, runner)
        result["increments"].append(entry)
        result["errors"].extend(errors)
    result["timings"]["total_seconds"] = round(time.perf_counter() - started, 3)
    return result


def _review_prompts(view: Any) -> dict[str, Any]:
    """Group actual rule 12 paths by identity, not by formal ends or display names."""
    def label(path: Chain) -> str:
        return ".".join(view.index.name_of(i) or i for i in path)

    resolved = responsibilities(view)
    unresolved = [f"{label((key,))}: {res.problem or 'unreadable application'}"
                  for key, res in sorted(resolved.items()) if res.problem or res.unreadable]
    prompts = []
    for kind in ("split", "shared"):
        links: dict[Chain, set[Chain]] = defaultdict(set)
        for res in resolved.values():
            for path in res.paths:
                if kind == "split":
                    links[path.source].add(path.target)
                else:
                    links[path.target].add(path.source)
        for endpoint, others in sorted(links.items()):
            if len(others) > 1:
                related = sorted(others, key=lambda ids: (label(ids), ids))
                prompts.append({"kind": kind, "path": label(endpoint), "ids": list(endpoint),
                                "related": [label(ids) for ids in related],
                                "related_ids": [list(ids) for ids in related]})
    return {"prompts": prompts, "unresolved": unresolved}


def _closure_errors(revision: str) -> list[str] | None:
    """Only report the matching commit's records, never local or ignored files."""
    def git(*args: str) -> bytes:
        return subprocess.check_output(["git", *args], cwd=ROOT, stderr=subprocess.PIPE)

    try:
        if git("rev-parse", "HEAD").decode().strip() != revision:
            return None
        register = "configuration-management/baseline-register.md"
        folder = "configuration-management/baselines/"
        entries = git("ls-tree", "-rz", revision, "--", register, folder)
        files: dict[str, str | None] = {}
        for entry in entries.decode().split("\0"):
            if not entry:
                continue
            info, path = entry.split("\t", 1)
            name = path.removeprefix(folder)
            if path != register and not check_closure_review.RECORD.fullmatch(name):
                continue
            mode, _, oid = info.split()
            files[name] = git("cat-file", "blob", oid).decode() if mode.startswith("100") else None
        text = files.pop(register, None)
        if text is None:
            return ["missing regular engineering baseline register"]
        return check_closure_review.check_records(text, files)
    except (OSError, UnicodeError, subprocess.CalledProcessError):
        return None


def _successor_parity(view: Any) -> dict[str, Any]:
    """The export-side successor parity, or why it cannot be computed (a failure either way)."""
    try:
        return export_parity(view)
    except (IdentityNotFoundError, MethodSideInput) as error:
        return {"passed": False, "relations": {}, "error": str(error)}


def _parity_failures(parity: Mapping[str, Any]) -> list[str]:
    """Each failed check of the export-side parity, then up to three details naming the elements."""
    records = dict(parity.get("relations") or {})
    if parity.get("allocation_end_closure"):
        records["allocation-end closure"] = parity["allocation_end_closure"]
    failed, details = [], []
    for name, record in records.items():
        failed += [f"{name}: {check}" for check, ok in (record.get("checks") or {}).items() if not ok]
        if not record.get("passed", True):
            details += [f"{name}: {detail}" for detail in record.get("details") or record.get("unreadable_reasons") or ()]
    return (failed + details[:3]) or [str(parity.get("error") or "the parity could not be computed")]


def _parity_failure(parity: Mapping[str, Any]) -> str:
    return ("the successor parity fails on this export (the semantic service would not answer the "
            "method's facts): " + "; ".join(_parity_failures(parity)))


def export_failure(diagnostics: Path, revision: str) -> dict[str, Any]:
    """The result for a revision whose licensed export failed: nothing is evaluated."""
    try:
        text = diagnostics.read_text(encoding="utf-8")
    except (OSError, ValueError):
        text = ""  # the export job failed before the export recorded anything
    return {
        "schema": SCHEMA, "revision": revision, "policy": POLICY, "claim_boundary": CLAIM_BOUNDARY,
        "export": {}, "domains": [], "products": [], "pleml_checks": {},
        "increments": [], "not_evaluated": [], "notes": [], "errors": [EXPORT_FAILED],
        "export_diagnostics": [line.rstrip() for line in text.splitlines() if line.strip()],
        "timings": {},
    }


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def _tail(text: str, lines: int = 20) -> str:
    return " | ".join(line for line in text.strip().splitlines()[-lines:] if line.strip())


def _phase_checks(phase: Mapping[str, Any]) -> dict[str, int]:
    """How many of a phase's checks pass, of how many, and how many do not apply."""
    labels = list((phase.get("gates") or {}).values())
    return {"pass": labels.count(me.VERDICT_PASS), "total": len(labels),
            "not_applicable": labels.count(me.VERDICT_NOT_APPLICABLE)}


def _evaluate(increment: DeclaredIncrement, export: Path, output_dir: Path,
              runner: Runner) -> tuple[dict[str, Any], list[str]]:
    identifier = increment.increment_id
    report_path = output_dir / f"{identifier}.json"
    argv = [sys.executable, str(ENTRY_POINT), "--export", str(export), "--increment", identifier,
            "--query", "all", "--output", str(report_path)]
    entry: dict[str, Any] = {
        "id": identifier, "outcome": OUTCOME_ERROR, "usage": dict(increment.usage),
        "charters": [dict(charter) for charter in increment.charters], "report": report_path.name,
        "next": None, "next_reason": "", "counts": {}, "phase_exits": {}, "phase_checks": {},
        "phases_without_checks": [], "diagnostics": [], "exit_code": None, "evaluation": None,
    }
    report_path.unlink(missing_ok=True)  # never read a report an earlier run left behind
    run = runner(argv)
    entry["exit_code"] = run.returncode
    report = _read_json(report_path)
    if run.returncode != 0 or report is None or report.get("status") == "refused":
        # Exit code 2 is the entry point's refusal (identity, kernel validation
        # or input); like any other failure it is a technical error, never a pass.
        refused = run.returncode == 2 or (report is not None and report.get("status") == "refused")
        if refused and report is not None and report.get("reason"):
            detail = str(report["reason"])
        else:
            detail = _tail(run.stderr) or _tail(run.stdout) or "no report was written"
        entry["outcome"] = OUTCOME_REFUSED if refused else OUTCOME_ERROR
        entry["diagnostics"] = [detail]
        verb = "refused the evaluation" if refused else "failed"
        return entry, [f"{identifier}: the evaluation entry point {verb} (exit code {run.returncode}): {detail}"]

    entry["evaluation"] = report
    status = report.get("status") or {}
    next_block = report.get("next") or {}
    resolution = list(((status.get("increment") or {}).get("diagnostics")) or [])
    available = status.get("executable_contract_available") is not False
    # An invalid workflow is an evaluation ERROR without an executable method;
    # a gate error under a readable method is model feedback, reported in the gaps.
    if me.INVALID_CONTRACT in (status.get("reason_codes") or []) or (
            not available and status.get("evaluation_state") == me.STATE_ERROR):
        problems = list((status.get("method") or {}).get("problems") or [])
        entry["outcome"] = OUTCOME_INVALID
        entry["diagnostics"] = [*(status.get("diagnostics") or []), *problems]
        return entry, [f"{identifier}: the method cannot be read: {'; '.join(entry['diagnostics'])}"]
    if not available:
        entry["outcome"] = OUTCOME_UNAVAILABLE
        entry["diagnostics"] = [*(status.get("diagnostics") or []), *resolution]
        entry["next_reason"] = str(next_block.get("reason") or "")
        return entry, []
    gaps = report.get("gaps") or {}
    entry["outcome"] = OUTCOME_EVALUATED
    entry["next"] = next_block.get("next")
    entry["next_reason"] = str(next_block.get("reason") or "")
    entry["counts"] = {
        "blocking": len(gaps.get("blocking") or []),
        "blocking_by_kind": dict(gaps.get("counts") or {}),
        "advisory": len(gaps.get("advisory") or []),
        "method_side_blockers": len(next_block.get("method_side_blockers") or []),
    }
    # A declared phase without executable checks is reported apart: it has no evaluated exit.
    phases = list(status.get("phases") or [])
    evaluated = [phase for phase in phases if phase.get("executable_checks") != 0]
    entry["phase_exits"] = {phase["phase"]: phase.get("phase_exit") for phase in evaluated}
    entry["phase_checks"] = {phase["phase"]: _phase_checks(phase) for phase in evaluated}
    entry["phases_without_checks"] = [
        {"phase": phase["phase"], "step": str(phase.get("step") or ""),
         "outputs": [str(output.get("parameter") or "") for output in phase.get("outputs") or []]}
        for phase in phases if phase.get("executable_checks") == 0]
    entry["diagnostics"] = [*(status.get("diagnostics") or []), *resolution]
    return entry, []


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------


def _code(text: Any, *, cell: bool = False) -> str:
    value = " ".join(str(text).split()).replace("`", "'")
    if cell:
        value = value.replace("|", "\\|")
    return f"`{value}`"


def _plain(text: Any, *, cell: bool = False) -> str:
    value = " ".join(str(text).split())
    value = value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    if cell:
        value = value.replace("|", "\\|")
    return value


def _subject_label(subject: Mapping[str, Any], *, qualified: bool) -> str:
    keys = ("qualified_name", "name") if qualified else ("name", "qualified_name")
    for key in (*keys, "element_id"):
        if subject.get(key):
            return str(subject[key])
    return ""


def _split_subjects(records: Sequence[Mapping[str, Any]]) -> tuple[list[Mapping[str, Any]], list[str]]:
    """Element subjects, and the findings of records that name no element.

    A population-policy result (too many or no subjects) is reported as one
    record without an element; its diagnostics are the finding.
    """
    subjects = [r for r in records if _subject_label(r, qualified=False)]
    findings: list[str] = []
    for record in records:
        if record in subjects:
            continue
        for diagnostic in record.get("diagnostics") or []:
            if diagnostic not in findings:
                findings.append(str(diagnostic))
    return subjects, findings


def _first_subjects(subjects: Sequence[Mapping[str, Any]], *, qualified: bool, cell: bool) -> str:
    shown = ", ".join(_code(_subject_label(s, qualified=qualified), cell=cell) for s in subjects[:FIRST_SUBJECTS])
    more = len(subjects) - FIRST_SUBJECTS
    return f"{shown} (+{more} more)" if more > 0 else shown


def _authoring_block(authoring: Mapping[str, Any]) -> list[str]:
    """The imports and declarations of a remedy as a SysML block to copy, inside the list item."""
    body = [str(line) for line in (*(authoring.get("imports") or ()), *(authoring.get("declarations") or ()))]
    if not body:
        return []
    return ["", "  ```sysml", *(f"  {line.replace('```', chr(39) * 3)}" for line in body), "  ```", ""]


def _gap_table(gaps: Sequence[Mapping[str, Any]]) -> list[str]:
    lines = ["| Check | Phase | Kind | Subjects | First subjects |", "| --- | --- | --- | ---: | --- |"]
    for gap in gaps[:MAX_ROWS]:
        subjects, findings = _split_subjects(list(gap.get("subjects") or []))
        findings += [str(item) for item in (gap.get("diagnostics") or gap.get("missing") or [])]
        first = (_first_subjects(subjects, qualified=False, cell=True) if subjects
                 else _plain("; ".join(findings) or "-", cell=True))
        lines.append(f"| {_code(gap.get('gate'), cell=True)} | {_plain(gap.get('phase'), cell=True)} | "
                     f"{_plain(gap.get('kind'), cell=True)} | {len(subjects)} | {first} |")
    if len(gaps) > MAX_ROWS:
        lines.append(f"\n{len(gaps) - MAX_ROWS} more in the JSON.")
    return lines


def _overview_row(entry: Mapping[str, Any]) -> str:
    outcome = str(entry.get("outcome") or "").replace("-", " ")
    step = entry.get("next")
    counts = entry.get("counts") or {}
    if entry.get("outcome") == OUTCOME_EVALUATED:
        next_text = f"{_code(step.get('gate'), cell=True)} ({_plain(step.get('stage'), cell=True)})" if step else "none"
        blocking, advisory = str(counts.get("blocking", 0)), str(counts.get("advisory", 0))
    else:
        next_text, blocking, advisory = "none", "-", "-"
    return f"| {_code(entry.get('id'), cell=True)} | {_plain(outcome, cell=True)} | {next_text} | {blocking} | {advisory} |"


def _increment_section(entry: Mapping[str, Any]) -> list[str]:
    lines = [f"### {_code(entry.get('id'))}", ""]
    usage = (entry.get("usage") or {}).get("qualified_name")
    charters = [c.get("qualified_name") for c in entry.get("charters") or [] if c.get("qualified_name")]
    header = f"Increment {_code(usage)}" if usage else "Increment usage not resolved"
    header += f"; charter {', '.join(_code(c) for c in charters)}" if charters else "; no charter"
    lines += [header, ""]
    outcome = entry.get("outcome")
    diagnostics = list(entry.get("diagnostics") or [])
    if outcome != OUTCOME_EVALUATED:
        code = entry.get("exit_code")
        label = {
            OUTCOME_UNAVAILABLE: "Method unavailable",
            OUTCOME_INVALID: "Method invalid (technical error)",
            OUTCOME_REFUSED: f"Refused by the evaluation entry point (exit code {code}, technical error)",
            OUTCOME_ERROR: f"Evaluation failed (exit code {code}, technical error)",
        }.get(str(outcome), str(outcome))
        lines.append(f"**{label}:** {_plain('; '.join(diagnostics) or 'no diagnostic')}")
        return lines + [""]

    step = entry.get("next")
    if step:
        lines.append(f"**Next:** {_code(step.get('gate'))} in {_plain(step.get('stage'))} ({_plain(step.get('kind'))})")
        if step.get("what_to_author"):
            lines.append(f"- What to author: {_code(step['what_to_author'])}")
            lines += _authoring_block(step.get("authoring") or {})
        where = step.get("where") or {}
        places = []
        if (where.get("increment_package") or {}).get("qualified_name"):
            places.append(f"increment package {_code(where['increment_package']['qualified_name'])}")
        if where.get("packages"):
            places.append(f"packages {', '.join(_code(p) for p in where['packages'])}")
        if places:
            lines.append(f"- Where: {'; '.join(places)}")
        subjects, findings = _split_subjects(list(step.get("subjects") or []))
        if subjects:
            lines.append(f"- Subjects ({len(subjects)}): {_first_subjects(subjects, qualified=True, cell=False)}")
        if findings:
            lines.append(f"- Finding: {_plain('; '.join(findings))}")
    else:
        lines.append(f"**Next:** none. {_plain(entry.get('next_reason') or '')}".rstrip())
    # A declared phase the walk passed with nothing to evaluate, before `next`: name it with its review
    # prompt, so the reader sees what review still owes before the next gate. Advisory, as in the answer.
    vacuous = [item for item in (((entry.get("evaluation") or {}).get("next") or {}).get("vacuous_phases") or [])
               if item.get("phase")]
    if vacuous:
        named = ", ".join(f"{_plain(item['phase'])} ({_plain(item.get('prompt') or '')})" for item in vacuous)
        lines += ["", f"**Passed with nothing to evaluate:** {named}. Review answers this; no gate does."]
    lines.append("")

    evaluation = entry.get("evaluation") or {}
    blocking = list((evaluation.get("gaps") or {}).get("blocking") or [])
    by_kind = (entry.get("counts") or {}).get("blocking_by_kind") or {}
    kinds = ", ".join(f"{kind}: {count}" for kind, count in sorted(by_kind.items()))
    lines.append(f"**Blocking gaps: {len(blocking)}**" + (f" ({kinds})" if kinds else ""))
    if blocking:
        lines += [""] + _gap_table(blocking)
    lines.append("")
    method_side = list((evaluation.get("next") or {}).get("method_side_blockers") or [])
    if method_side:
        lines.append("**Method-side blockers** (need a method or kernel change, not authoring): "
                     + ", ".join(_code(item.get("gate")) for item in method_side))
        lines.append("")
    exits = entry.get("phase_exits") or {}
    if exits:
        checks = entry.get("phase_checks") or {}
        # The checks of a phase the charter does not declare are not applicable. The summary says "not
        # declared" for it, never READY; the report keeps its exit as the evaluation states it.
        undeclared = {str(phase.get("phase")) for phase in (evaluation.get("status") or {}).get("phases") or []
                      if phase.get("applicability") == PHASE_NOT_DECLARED}
        vacuous = {str(phase.get("phase")): int(phase.get("evaluated") or 0)
                   for phase in (evaluation.get("status") or {}).get("phases") or [] if phase.get("vacuous")}

        def tally(phase: str) -> str:
            count = checks.get(phase)
            if not count:
                return ""
            text = f"{count['pass']}/{count['total']} pass"
            if count.get("not_applicable"):
                text += f", {count['not_applicable']} not applicable"
            return f" ({text})"

        def shown(phase: str, exit_: Any) -> str:
            if phase in undeclared:
                return f"{_plain(phase)} {PHASE_NOT_DECLARED}"
            if phase in vacuous:
                # Every blocking check is not applicable; any evaluated check is advisory.
                evaluated = vacuous[phase]
                detail = (f"{evaluated} advisory check{'s' if evaluated > 1 else ''} evaluated" if evaluated
                          else "nothing to evaluate")
                return f"{_plain(phase)} {_plain(exit_)} (vacuous, {detail})"
            return f"{_plain(phase)} {_plain(exit_)}{tally(phase)}"

        lines.append("**Phase exits:** " + ", ".join(shown(p, r) for p, r in exits.items()))
        lines.append("")
    unchecked = list(entry.get("phases_without_checks") or [])
    if unchecked:
        shown = ", ".join(f"{_plain(item.get('phase'))} ({_plain(item.get('step'))}: "
                          f"{_plain(', '.join(item.get('outputs') or []) or 'no outputs')})" for item in unchecked)
        lines.append("**Declared phases without executable checks at this revision** (reported, never evaluated; "
                     f"the counts above say nothing about them): {shown}")
        lines.append("")
    if diagnostics:
        lines.append("Resolution notes: " + _plain("; ".join(diagnostics)))
        lines.append("")
    advisory = list((evaluation.get("gaps") or {}).get("advisory") or [])
    if advisory:
        lines += [f"<details><summary>Advisory notes: {len(advisory)}</summary>", ""] + _gap_table(advisory)
        lines += ["", "</details>", ""]
    return lines


def _usage_label(entry: Mapping[str, Any]) -> str:
    usage = entry.get("usage") or {}
    return str(usage.get("name") or usage.get("qualified_name") or usage.get("element_id") or "")


def _not_evaluated_section(entry: Mapping[str, Any]) -> list[str]:
    """A charter's increment the method cannot identify: its usage, charters and why it is not evaluated."""
    usage = (entry.get("usage") or {}).get("qualified_name") or _usage_label(entry)
    charters = [c.get("qualified_name") for c in entry.get("charters") or [] if c.get("qualified_name")]
    header = f"Increment usage {_code(usage)}"
    header += f"; charter {', '.join(_code(c) for c in charters)}" if charters else "; no charter"
    return [f"### {_code(_usage_label(entry))} (not evaluated)", "", header, "",
            f"**Not evaluated:** {_plain(entry.get('reason') or 'no reason recorded')}", ""]


def _export_diagnostics_section(diagnostics: Sequence[str]) -> list[str]:
    """What the failed export recorded, verbatim in a text block (bounded)."""
    if not diagnostics:
        return ["**Export diagnostics:** none recorded; see the export job log.", ""]
    shown = [line.replace("```", "'''") for line in diagnostics[:MAX_ROWS]]
    lines = ["**Export diagnostics:**", "", "```text", *shown, "```", ""]
    if len(diagnostics) > MAX_ROWS:
        lines += [f"{len(diagnostics) - MAX_ROWS} more in the JSON.", ""]
    return lines + ["Nothing was evaluated. Fix what the diagnostics name and push again.", ""]


def render_summary(result: Mapping[str, Any], *, artifact: str | None = None, run_id: str | None = None,
                   repository: str | None = None) -> str:
    """The readable summary of one method-check result (deterministic)."""
    revision = str(result.get("revision") or "")
    export = result.get("export") or {}
    increments = list(result.get("increments") or [])
    not_evaluated = list(result.get("not_evaluated") or [])
    domains = list(result.get("domains") or [])
    products = list(result.get("products") or [])
    pleml_checks = result.get("pleml_checks") or {}
    lines = ["## Method check", "",
             "Advisory: gaps never fail this check; only a technical error does. Model-content checks of the "
             "method declared in the evaluated revision; no acceptance, compliance or certification claim.", ""]
    failed_export = "export_diagnostics" in result
    facts = [f"Revision {_code(revision[:12])}"]
    if export.get("sha256"):
        facts.append(f"export sha256 {_code(str(export['sha256'])[:12])}")
    if export.get("element_count") is not None:
        facts.append(f"{export['element_count']} elements")
    if failed_export:
        facts.append("the licensed export failed")
    else:
        if domains:
            facts.append(f"{len(domains)} living domain{'s' if len(domains) != 1 else ''}")
        if products:
            facts.append(f"{len(products)} product model{'s' if len(products) != 1 else ''}")
        facts.append(f"{len(increments)} increment{'s' if len(increments) != 1 else ''}")
        if not_evaluated:
            facts.append(f"{len(not_evaluated)} not evaluated")
    lines += [", ".join(facts), ""]
    parity = result.get("successor_parity")
    if parity:
        counts = ", ".join(f"{name} {record.get('facts', 0)} facts"
                           for name, record in (parity.get("relations") or {}).items())
        if parity.get("passed"):
            lines += [f"Successor parity on the export: passed ({counts}).", ""]
        else:
            lines += [f"Successor parity on the export: failed ({'; '.join(_parity_failures(parity))}).", ""]
        lines += [f"- {note}" for note in parity.get("notes") or ()]
        if parity.get("notes"):
            lines.append("")

    errors = list(result.get("errors") or [])
    if errors:
        lines.append(f"**Technical error{'s' if len(errors) != 1 else ''}** (the check fails):")
        lines += [f"- {_plain(error)}" for error in errors] + [""]
    if failed_export:
        lines += _export_diagnostics_section([str(line) for line in result.get("export_diagnostics") or []])

    review = result.get("architecture_review")
    if review:
        lines += ["### Upward architecture review", "",
                  "Review before closure, even without prompts. These are contextual assignments only, "
                  "not conflicts, product selections or instructions to move responsibility.", ""]
        for row in review["prompts"][:MAX_ROWS]:
            kind = "Split function" if row["kind"] == "split" else "Shared part"
            lines.append(f"- {kind} {_code(row['path'])}: " + ", ".join(map(_code, row["related"])))
        if len(review["prompts"]) > MAX_ROWS:
            lines.append(f"- All {len(review['prompts'])} prompts are in {RESULT_FILE}.")
        if review["unresolved"]:
            lines.append(f"- Incomplete: {len(review['unresolved'])} unresolved inputs. See {RESULT_FILE}.")
        lines.append("")
        issues = result.get("closure_errors")
        if issues is None:
            lines += ["External closure records: not checked. Run `python scripts/check_repo.py` on the revision.", ""]
        elif issues:
            lines += ["External closure records: **incomplete**.", ""]
            lines += [f"- {_code(error)}" for error in issues[:MAX_ROWS]] + [""]
        else:
            lines += ["External closure records: no format errors. This does not establish review coverage.", ""]

    if domains:
        lines += [
            "### Living shared-asset domains", "",
            "| Domain | Layer | Readiness | Phases | Blocking | Advisory | Open gaps | Requirements linked to cases |",
            "| --- | --- | --- | ---: | ---: | ---: | ---: | --- |",
        ]
        for dom in domains:
            cnt = dom.get("counts") or {}
            vc = dom.get("verification_coverage") or {}
            linked = vc.get("requirements_linked_to_cases", vc.get("requirements_verified", 0))
            vtext = f"{linked}/{vc.get('requirements_total', 0)}"
            lines.append(
                f"| {_code(dom.get('id'), cell=True)} | {_plain(dom.get('system_layer'), cell=True)} | "
                f"{_plain(dom.get('readiness'), cell=True)} | {len(dom.get('active_phases') or ())} | "
                f"{cnt.get('blocking', 0)} | {cnt.get('advisory', 0)} | {cnt.get('open_gaps', 0)} | {vtext} |"
            )
        lines.append("")
        lines += ["Case links do not establish execution, a passing result or acceptance. "
                  "Readiness covers required checks only. Advisory counts include unavailable inputs.", ""]
        for dom in domains:
            gaps = [g.get("name") or g.get("element_id") for g in dom.get("open_gaps") or ()]
            if gaps:
                lines.append(f"- {_code(dom['id'])}: open gaps ({len(gaps)}): {', '.join(_code(g) for g in gaps)}")
            for note in dom.get("advisory", ()):
                state = note.get("conformance_verdict") or note["evaluation_state"]
                unknown = sum(s.get("status") == "indeterminate" for s in note["subjects"])
                lines.append(
                    f"- {_code(dom['id'])}: {_code(note['gate'])} {_plain(state)} "
                    f"({len(note['subjects'])} open subjects, {unknown} indeterminate). "
                    f"{_plain((note['diagnostics'] or [''])[0])}"
                )
            if dom.get("readiness") == "BLOCKED":
                nxt = dom.get("next") or {}
                if nxt:
                    diag = (nxt.get("diagnostics") or [""])[0]
                    lines.append(
                        f"- Blocked domain {_code(dom.get('id'))}: next {_code(nxt.get('gate'))} "
                        f"({nxt.get('stage')}): {_plain(diag)}"
                    )
                for blocker in dom.get("method_side_blockers") or ():
                    diag = (blocker.get("diagnostics") or [""])[0]
                    lines.append(
                        f"- Blocked domain {_code(dom.get('id'))} (method-side): {_code(blocker.get('gate'))}: {_plain(diag)}"
                    )
        if any(dom.get("readiness") == "BLOCKED" or dom.get("advisory") or dom.get("open_gaps") for dom in domains):
            lines.append("")

    if products:
        lines += [
            "### Product models", "",
            "Phase 9 checks configuration bindings and receipt parity. Legacy projections and composites "
            "do not establish living requirement or case applicability. Admission is separate.", "",
            "| Product | Configuration | Binding | Valid | Admitted | Receipt reqs / cases | Readiness | Blocking |",
            "| --- | --- | --- | --- | --- | ---: | --- | ---: |",
        ]
        for prod in products:
            cnt = prod.get("counts") or {}
            inventory = prod.get("verification_coverage") or {}
            lines.append(
                f"| {_code(prod.get('id'), cell=True)} | {_code(prod.get('configuration_name') or '-', cell=True)} | "
                f"{_plain(prod.get('binding_mode') or '-', cell=True)} | "
                f"{_plain(prod.get('configuration_valid') if prod.get('configuration_valid') is not None else '-', cell=True)} | "
                f"{_plain(prod.get('portfolio_admitted') if prod.get('portfolio_admitted') is not None else '-', cell=True)} | "
                f"{inventory.get('active_requirements_total', '-')} / {inventory.get('active_verification_cases_total', '-')} | "
                f"{_plain(prod.get('readiness'), cell=True)} | {cnt.get('blocking', 0)} |"
            )
        lines.append("")
        for prod in products:
            if prod.get("readiness") == "BLOCKED":
                nxt = prod.get("next") or {}
                if nxt:
                    diag = (nxt.get("diagnostics") or [""])[0]
                    lines.append(
                        f"- Blocked product {_code(prod.get('id'))}: next {_code(nxt.get('gate'))}: {_plain(diag)}"
                    )
                for blocker in prod.get("method_side_blockers") or ():
                    diag = (blocker.get("diagnostics") or [""])[0]
                    lines.append(
                        f"- Blocked product {_code(prod.get('id'))} (method-side): {_code(blocker.get('gate'))}: {_plain(diag)}"
                    )
        if any(prod.get("readiness") == "BLOCKED" for prod in products):
            lines.append("")

    if pleml_checks and pleml_checks.get("gates"):
        gates_summary = ", ".join(
            f"{name}: {g.get('conformance_verdict') or g.get('evaluation_state')}"
            for name, g in (pleml_checks.get("gates") or {}).items()
        )
        lines += [f"**PLEML integrity checks:** {_plain(gates_summary)}.", ""]
        for name, g in (pleml_checks.get("gates") or {}).items():
            if g.get("conformance_verdict") != me.VERDICT_PASS:
                diag = (g.get("diagnostics") or [""])[0]
                if diag:
                    lines.append(f"- PLEML check {_code(name)}: {_plain(diag)}")
        if any(g.get("conformance_verdict") != me.VERDICT_PASS for g in (pleml_checks.get("gates") or {}).values()):
            lines.append("")

    if increments or not_evaluated:
        lines += ["| Increment | Outcome | Next | Blocking | Advisory |", "| --- | --- | --- | ---: | ---: |"]
        lines += [_overview_row(entry) for entry in increments]
        # Nothing was evaluated, so Next is "-": "none" would claim no check is open.
        lines += [f"| {_code(_usage_label(entry), cell=True)} | not evaluated | - | - | - |"
                  for entry in not_evaluated] + [""]
        for entry in increments:
            lines += _increment_section(entry)
        for entry in not_evaluated:
            lines += _not_evaluated_section(entry)
    elif not errors and not domains and not products:
        lines += ["The model declares no increment: no charter references an increment usage and no "
                  "increment usage carries an increment identifier.", ""]

    # A note a not-evaluated increment stands for is already shown in its section.
    shown = {str(note) for entry in not_evaluated for note in entry.get("notes") or []}
    notes = [note for note in result.get("notes") or [] if str(note) not in shown]
    if notes:
        lines.append("**Notes**")
        lines += [f"- {_plain(note)}" for note in notes[:MAX_ROWS]]
        if len(notes) > MAX_ROWS:
            lines.append(f"- {len(notes) - MAX_ROWS} more in the JSON.")
        lines.append("")
    if artifact:
        hint = f"Full JSON: artifact {_code(artifact)}"
        if run_id:
            command = f"gh run download {run_id}" + (f" -R {repository}" if repository else "") + f" -n {artifact}"
            hint += f" ({_code(command)})"
        lines += [hint + ".", ""]
    return "\n".join(lines).rstrip() + "\n"


# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------


def _full_commit(value: str) -> str:
    if not _FULL_SHA.fullmatch(value):
        raise argparse.ArgumentTypeError(f"{value!r} is not a full 40-character lowercase commit id")
    return value


def main(argv: Sequence[str] | None = None, *, runner: Runner = subprocess_runner) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--export", type=Path, help="full-model JSON export of the revision")
    source.add_argument("--export-failed", type=Path, metavar="DIAGNOSTICS",
                        help="the licensed export of the revision failed: report the diagnostics it "
                             "recorded in this file (which may be missing); nothing is evaluated")
    parser.add_argument("--revision", type=_full_commit, required=True,
                        help="the full commit id the export must be of")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--summary", type=Path, help="Markdown file the summary is appended to")
    parser.add_argument("--artifact", help="name of the artifact that carries the output directory")
    args = parser.parse_args(argv)

    if args.export_failed is not None:
        result = export_failure(args.export_failed, args.revision)
    else:
        result = check(args.export, args.revision, args.output_dir, runner=runner)
        if "architecture_review" in result:
            result["closure_errors"] = _closure_errors(args.revision)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / RESULT_FILE).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    summary = render_summary(result, artifact=args.artifact, run_id=os.environ.get("GITHUB_RUN_ID"),
                             repository=os.environ.get("GITHUB_REPOSITORY"))
    (args.output_dir / SUMMARY_FILE).write_text(summary, encoding="utf-8")
    if args.summary is not None:
        with args.summary.open("a", encoding="utf-8") as handle:
            handle.write(summary)
    print(summary)
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
