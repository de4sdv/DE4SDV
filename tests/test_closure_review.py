"""A new engineering closure needs an upward review, not a promotion."""

from contextlib import ExitStack
from unittest.mock import patch

import pytest

from de4sdv.semantic import model_projection_coverage
from scripts import check_repo
from test_retired_semantic_authority import _passing_gate_mocks

TABLE = """| Baseline ID | ASELCM system | Scope | Version/tag | Date | Change reference | Evidence |
|---|---|---|---|---|---|---|
"""
ROW = "| BL-DEMO-001 | System 1 | INC-DEMO-001 ([record](baselines/bl-demo-001.md)) | v | date | PR | bench |"
HEADER = """# BL-DEMO-001: Control

- **Baseline ID:** `BL-DEMO-001`
- **Increment:** `INC-DEMO-001`
"""
REVIEW = """
## Upward architecture review

| Scope | Path | Decision | Rationale | Stop reason |
| --- | --- | --- | --- | --- |
| braking | controller > vehicle | retain | Only the controller requests braking | No other requester |
"""


@pytest.fixture
def closure(tmp_path):
    cm = tmp_path / "configuration-management"
    (cm / "baselines").mkdir(parents=True)
    (cm / "baseline-register.md").write_text(TABLE + ROW + "\n")
    record = cm / "baselines/bl-demo-001.md"
    record.write_text(HEADER + REVIEW)
    return record


@pytest.fixture(autouse=True)
def only_closure_gate(tmp_path, monkeypatch):
    monkeypatch.setattr(check_repo, "__file__", str(tmp_path / "scripts/check_repo.py"))
    monkeypatch.setattr(check_repo, "REQUIRED_FILES", [])
    with ExitStack() as stack:
        for control in _passing_gate_mocks():
            stack.enter_context(control)
        for gate in (model_projection_coverage, check_repo.check_public_hygiene,
                     check_repo.check_ontology_validation_rules):
            stack.enter_context(patch.object(gate, "run_check_errors", return_value=[]))
        yield


@pytest.mark.parametrize("decision", ["retain", "share", "coordinate", "defer GAP-DEMO-001"])
def test_owner_can_retain_or_change_a_responsibility_or_track_a_gap(closure, decision):
    closure.write_text(HEADER + REVIEW.replace("retain", decision))
    assert check_repo.main() == 0


@pytest.mark.parametrize(("review", "reason"), [
    ("", "one upward"), (REVIEW * 2, "one upward"), ("```md\n" + REVIEW + "```\n", "one upward"),
    ("<!--" + REVIEW + "-->", "one upward"), (REVIEW.replace("retain", "auto"), "decision"),
    (REVIEW.replace("retain", "defer"), "decision"), (REVIEW.replace("No other requester", ""), "stop reason"),
    (REVIEW.replace("Only the controller requests braking", "TBD"), "rationale"),
    (REVIEW.replace("braking | controller", " | controller"), "scope"),
    (REVIEW.replace("braking | controller", "&nbsp; | controller"), "scope"),
    (REVIEW.replace("No other requester", "&#8203;"), "stop reason"),
    (REVIEW.replace("Only the controller requests braking", "<br>"), "rationale"),
    (REVIEW.replace("Only the controller requests braking", "**TBD**"), "rationale"),
    (REVIEW.replace("Only the controller requests braking", "TBD."), "rationale"),
    (REVIEW.replace("No other requester", "TODO:"), "stop reason"),
    (REVIEW.replace(" | No other requester", r" \| AEBS"), "five cells"),
    (REVIEW.replace("\n| braking", "\n\n| braking"), "decision row"),
    (REVIEW.replace("> vehicle", "&gt;"), "path"),
    (REVIEW + "| braking | controller > *vehicle* | share | Two requesters | Same interface |\n", "path"),
    (REVIEW + "| braking | controller &gt; vehicle | share | Two requesters | Same interface |\n", "duplicate"),
    (REVIEW.replace("controller > vehicle", "controller > controller"), "path"),
    (REVIEW.replace("| Path | Decision", "| Decision | Path"), "columns"),
    (REVIEW.replace("retain", "defer GAP-DEMO-001junk"), "decision"),
    (REVIEW.replace("> vehicle", ">"), "path"), (REVIEW.rsplit("\n| braking", 1)[0], "decision row"),
    (REVIEW + "| braking | controller > vehicle | share | Two requesters | Same interface |\n", "duplicate"),
])
def test_incomplete_or_contradictory_review_cannot_close(capsys, closure, review, reason):
    closure.write_text(HEADER + review)
    assert check_repo.main() == 1
    errors = capsys.readouterr().out.splitlines()
    assert any("bl-demo-001.md" in e and reason in e for e in errors), errors


def test_match_records_to_register_in_both_directions(capsys, closure):
    def refusal(reason):
        assert check_repo.main() == 1
        assert reason in capsys.readouterr().out

    register = closure.parents[1] / "baseline-register.md"
    register.write_text(TABLE + ROW.replace("INC-DEMO-001", "INC-DEMO-002"))
    refusal("INC-DEMO-002")
    register.write_text(TABLE + ROW.replace("bl-demo-001.md", "another.md"))
    refusal("baselines/bl-demo-001.md")
    register.write_text(TABLE + ROW + "\n" + ROW)
    refusal("duplicate")
    register.write_text(TABLE)
    refusal("unregistered")
    register.write_text(TABLE + ROW)
    closure.unlink()
    refusal("missing")


@pytest.mark.parametrize("first", ["| **BL-DEMO-002**", "BL-DEMO-002", "| [BL-DEMO-002](example)"])
def test_register_cannot_hide_a_closure_with_formatting(closure, first, capsys):
    register = closure.parents[1] / "baseline-register.md"
    register.write_text(TABLE + ROW + f"\n{first} | System 1 | INC-DEMO-002 | v | date | PR | bench |\n")
    assert check_repo.main() == 1
    assert "invalid engineering baseline row" in capsys.readouterr().out


def test_require_the_engineering_table_even_when_an_isolated_row_matches(closure):
    (closure.parents[1] / "baseline-register.md").write_text(ROW)
    assert check_repo.main() == 1


def test_sidecars_and_production_releases_are_not_engineering_records(closure):
    closure.with_suffix(".sha256").write_text("checksum")
    register = closure.parents[1] / "baseline-register.md"
    register.write_text(TABLE + ROW + "\n\n## Production releases\n\n| Release | Commit |\n|---|---|\n| v1 | abc |\n")
    assert check_repo.main() == 0


@pytest.mark.parametrize("constraint", [
    "Latency < 20 ms and coverage > 99%", "Latency stays below 2 * T_cycle",
    "t_response<t_budget, margin>0", "t_response<t_budget (margin>0)",
    "The former TBD now has a fixed threshold",
])
def test_plain_text_timing_constraints_are_not_tags(closure, constraint):
    closure.write_text(HEADER + REVIEW.replace("No other requester", constraint))
    assert check_repo.main() == 0


def test_later_engineering_sections_cannot_bypass_the_register(closure):
    register = closure.parents[1] / "baseline-register.md"
    register.write_text(TABLE + ROW + "\n\n## Production releases\n\nv1\n\n## Engineering baselines\n\n"
                        + TABLE + ROW.replace("001", "002"))
    assert check_repo.main() == 1


def test_production_trace_can_cite_an_engineering_baseline(closure):
    register = closure.parents[1] / "baseline-register.md"
    register.write_text(TABLE + ROW + "\n\n## Production releases\n\n"
                        "| Source baseline | Release |\n|---|---|\n| BL-DEMO-001 | v1 |\n")
    assert check_repo.main() == 0


def test_reordered_second_register_is_not_ignored(closure):
    register = closure.parents[1] / "baseline-register.md"
    extra = TABLE.replace("Baseline ID | ASELCM system", "ASELCM system | Baseline ID")
    second = ROW.replace("001", "002").replace("BL-DEMO-002 | System 1", "System 1 | BL-DEMO-002")
    register.write_text(TABLE + ROW + "\n\n## Engineering baselines\n\n" + extra + second)
    assert check_repo.main() == 1
