"""Behavioral and exclusion tests for scripts/check_prose_clarity.py."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import check_prose_clarity as cpc  # noqa: E402


def test_sentence_limit_accepts_25_words_and_flags_26_words() -> None:
    ok_25 = " ".join(f"word{i}" for i in range(1, 26)) + "."
    bad_26 = " ".join(f"word{i}" for i in range(1, 27)) + "."
    assert cpc.check_text(ok_25, path="docs/example.md", suffix=".md") == []
    findings = cpc.check_text(bad_26, path="docs/example.md", suffix=".md")
    assert len(findings) == 1
    assert findings[0].kind == "sentence"
    assert findings[0].word_count == 26
    assert findings[0].limit == 25


def test_numbered_step_limit_accepts_20_words_and_flags_21_words() -> None:
    ok_step = "1. " + " ".join(f"step{i}" for i in range(1, 21)) + "."
    bad_step = "1. " + " ".join(f"step{i}" for i in range(1, 22)) + "."
    assert cpc.check_text(ok_step, path="docs/guide.md", suffix=".md") == []
    findings = cpc.check_text(bad_step, path="docs/guide.md", suffix=".md")
    assert len(findings) == 1
    assert findings[0].kind == "step"
    assert findings[0].word_count == 21
    assert findings[0].limit == 20


def test_abbreviations_versions_urls_and_code_blocks_do_not_cause_false_positives() -> None:
    md = """# Title

Run `python scripts/check_repo.py` with ASAM OpenODD 1.0.0 and SysIDE 0.10.3.
See [the long documentation link label](https://github.com/de4sdv/DE4SDV/blob/main/docs/guides/odd-monitoring-increment.md) for details (e.g. Shakeri et al. 2024).

- [x] **Local validation (with Syside access).** Validate changed `.sysml` files with `python scripts/validate_sysml.py` before pushing.

```python
# Code fences hold arbitrary long lines that are not prose sentences at all and must never trigger warnings here.
x = "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty twentyone twentytwo twentythree twentyfour twentyfive twentysix"
```

| Column A | Column B |
| --- | --- |
| Short table cell sentence with five words. | Another short cell sentence. |
"""
    assert cpc.check_text(md, path="docs/example.md", suffix=".md") == []


def test_sysml_bulleted_doc_comment_splits_items_without_gluing() -> None:
    sysml = """package DE4SDV_Bulleted {
  part sample {
    doc /*
     * Short overview sentence.
     * - First bullet item with six words
     * - Second bullet item with six words
     * - Third bullet item with six words
     * - Fourth bullet item with six words
     * - Fifth bullet item with six words
     */
  }
}
"""
    assert cpc.check_text(sysml, path="textual-notation-of-model/packages/features/odd/sample.sysml", suffix=".sysml") == []


def test_sysml_checks_doc_comments_but_excludes_require_constraint_and_ontology_def() -> None:
    long_28 = " ".join(f"term{i}" for i in range(1, 29)) + "."
    sysml = f"""package DE4SDV_Sample {{
  part samplePart {{
    private doc ontologyDefinition /* {long_28} */
    doc /* Short part doc sentence. */
  }}
  requirement sampleReq {{
    require constraint {{
      doc /* {long_28} */
    }}
  }}
  part longDocPart {{
    doc /* {long_28} */
  }}
}}
"""
    findings = cpc.check_text(sysml, path="textual-notation-of-model/packages/features/odd/sample.sysml", suffix=".sysml")
    assert len(findings) == 1
    assert findings[0].line == 12
    assert findings[0].word_count == 28


def test_diff_scoping_ignores_untouched_legacy_paragraphs() -> None:
    long_legacy = " ".join(f"legacy{i}" for i in range(1, 35)) + "."
    doc = f"{long_legacy}\n\nShort new paragraph added in this change.\n"
    # Only line 3 changed -> line 1 legacy paragraph must not be reported.
    assert cpc.check_text(doc, path="docs/guide.md", suffix=".md", changed_lines={3}) == []
    # Touching line 1 -> legacy paragraph IS now in scope and flagged.
    findings = cpc.check_text(doc, path="docs/guide.md", suffix=".md", changed_lines={1})
    assert len(findings) == 1
    assert findings[0].line == 1


def test_policy_exclusions_match_agents_md() -> None:
    for excluded in (
        "docs/architecture-decisions/0021-make-model-elements-earn-their-place.md",
        "docs/method-evaluation/conformance-baseline.md",
        "textual-notation-of-model/packages/features/odd/VIEWS.md",
        "textual-notation-of-model/packages/features/odd/diagrams/diagram-oddProductModelAssemblyView.svg",
        "textual-notation-of-model/libraries/covesa-vss-sysmlv2/README.md",
        "textual-notation-of-model/snapshots/de4sdv-context-spike.sysml",
        "implementation/driver-assistance-bench/evidence/s1-20261121T014447Z/README.md",
        "model-based-product-line-engineering/feature-configurations/fixtures/README.md",
        "textual-notation-of-model/packages/shared-assets/verification/driver_assistance_verification_evidence.sysml",
        "scripts/check_prose_clarity.py",
    ):
        assert cpc.is_excluded_path(excluded), excluded

    for included in (
        "textual-notation-of-model/packages/features/driving/driver_assistance_verification_evidence.sysml",
        "AGENTS.md",
        "CONTRIBUTING.md",
        "docs/guides/odd-monitoring-increment.md",
        "textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_system.sysml",
        "textual-notation-of-model/packages/features/odd/upstream.md",
    ):
        assert not cpc.is_excluded_path(included), included


def test_bibliographic_citation_lead_is_not_penalized_while_prose_after_it_is_checked() -> None:
    ok_bib = (
        "- Magnus Gyllenhammar, Rolf Johansson, Fredrik Warg, DeJiu Chen, Hans-Martin Heyn, "
        "Martin Sanfridson, Jan Söderberg, Anders Thorsén and Stig Ursing (2020), "
        "*Towards an Operational Design Domain That Supports the Safety Argumentation of an Automated Driving System*, "
        "ERTS 2020 / [HAL hal-02456077](https://hal.science/hal-02456077). "
        "Informs: declaring an observability source per operating condition."
    )
    assert cpc.check_text(ok_bib, path="textual-notation-of-model/packages/features/odd/upstream.md", suffix=".md") == []

    bad_prose = " ".join(f"extra{i}" for i in range(1, 28)) + "."
    bad_bib = ok_bib.replace("Informs: declaring an observability source per operating condition.", f"Informs: {bad_prose}")
    findings = cpc.check_text(bad_bib, path="textual-notation-of-model/packages/features/odd/upstream.md", suffix=".md")
    assert len(findings) == 1
    assert findings[0].word_count == 28


def test_cli_pr_body_env_blocking_and_advisory_modes(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    bad_body = "## Summary\n\n" + " ".join(f"word{i}" for i in range(1, 29)) + ".\n"
    monkeypatch.setenv("TEST_PR_BODY", bad_body)
    monkeypatch.setenv("GITHUB_ACTIONS", "true")

    rc_blocking = cpc.main(["--base", "", "--pr-body-env", "TEST_PR_BODY"])
    assert rc_blocking == 1
    out = capsys.readouterr().out
    assert "<pr-body>:3: sentence has 28 words (limit 25)" in out

    rc_advisory = cpc.main(["--base", "", "--pr-body-env", "TEST_PR_BODY", "--advisory"])
    assert rc_advisory == 0
    out_adv = capsys.readouterr().out
    assert "::warning title=Prose clarity (PR body)::" in out_adv


def test_parse_changed_lines_tracks_only_added_hunks() -> None:
    diff = """diff --git a/docs/a.md b/docs/a.md
--- a/docs/a.md
+++ b/docs/a.md
@@ -4,2 +4,0 @@
-deleted one
-deleted two
@@ -10,0 +10,3 @@
+line ten
+line eleven
+line twelve
@@ -20 +23 @@
-old twenty
+new twentythree
"""
    assert cpc.parse_changed_lines(diff) == {"docs/a.md": {10, 11, 12, 23}}


def test_odd_monitor_boundary_and_guides_pass_prose_clarity_cleanly() -> None:
    """The monitor and its sources retain the clarity rule after charter retirement."""
    targets = {
        "textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_system.sysml": None,
        "docs/guides/odd-monitoring-increment.md": None,
        "textual-notation-of-model/packages/features/odd/upstream.md": None,
    }
    assert cpc.check_paths(ROOT, targets) == []


def test_ci_workflow_runs_advisory_prose_clarity_on_pull_requests() -> None:
    ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "python scripts/check_prose_clarity.py" in ci
    assert "--advisory" in ci
    assert "--pr-body-env PR_BODY" in ci
    assert "github.event_name == 'pull_request'" in ci
