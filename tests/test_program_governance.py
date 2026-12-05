"""Tests for program-governance alignment, link checks, and release-register sync."""

from __future__ import annotations

import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import check_program_links  # noqa: E402
from scripts import check_repo  # noqa: E402
from scripts import sync_baseline_register  # noqa: E402


def _seed_minimal_repo(tmp: Path) -> None:
    (tmp / "textual-notation-of-model" / "packages" / "features" / "demo").mkdir(parents=True)
    (tmp / "textual-notation-of-model" / "packages" / "features" / "demo" / "demo.sysml").write_text(
        "package Demo {\n"
        "  occurrence <'INC-DEMO-001'> demoInc;\n"
        "  part <'GAP-DEMO-001'> demoGap;\n"
        "}\n",
        encoding="utf-8",
    )
    (tmp / "docs" / "architecture-decisions").mkdir(parents=True)
    (tmp / "docs" / "architecture-decisions" / "0017-demo.md").write_text("# ADR 0017\n", encoding="utf-8")
    (tmp / "configuration-management").mkdir(parents=True)
    (tmp / "configuration-management" / "baseline-register.md").write_text(
        "# Baseline Register\n\n"
        "## Production releases\n\n"
        "| Commit | Tag | Deployed | Deploy run | Privileged run | Served semantic authority |\n"
        "|---|---|---|---|---|---|\n"
        "| `063c4fb1f2763a366874118f3b78d9841e0d11b4` | `release-2026-10-11` | 2026-10-11 "
        "| [38127860329](https://github.com/de4sdv/DE4SDV/actions/runs/38127860329) "
        "| [38095581274](https://github.com/de4sdv/DE4SDV/actions/runs/38095581274) "
        "| `sai-aebefd563fa3f1bd99aebff5a4119eae` |\n",
        encoding="utf-8",
    )
    (tmp / "GOVERNANCE.md").write_text(
        "# Governance\n\n"
        "## 2. Project Status\n\n"
        "- **Outcome Alpha** — first\n"
        "- **Outcome Beta** — second\n\n"
        "## 10. Program\n\n"
        "References ADR 0017.\n",
        encoding="utf-8",
    )
    (tmp / "ROADMAP.md").write_text(
        "# Roadmap\n\n"
        "## Current outcome goals\n\n"
        "### 1. Outcome Alpha\n\n"
        "Tracks `INC-DEMO-001` and `GAP-DEMO-001` (`ADR 0017`).\n\n"
        "### 2. Outcome Beta\n\n"
        "Second outcome.\n",
        encoding="utf-8",
    )


class TestProgramGovernanceLinks(unittest.TestCase):
    def test_real_repository_passes_program_link_check(self) -> None:
        self.assertEqual(check_program_links.run_check_errors(ROOT), [])

    def test_governance_defines_program_and_chief_se_coordination(self) -> None:
        text = (ROOT / "GOVERNANCE.md").read_text(encoding="utf-8")
        self.assertIn("## 10. Program and Systems-Engineering Coordination", text)
        self.assertIn("Program Owner", text)
        self.assertIn("Chief Systems Engineer", text)
        self.assertIn("composite decisions", text)
        self.assertIn("Program Gates", text)

    def test_minimal_synthetic_repo_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _seed_minimal_repo(tmp)
            self.assertEqual(check_program_links.run_check_errors(tmp), [])

    def test_catches_undeclared_increment_and_gap_in_roadmap(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _seed_minimal_repo(tmp)
            roadmap = tmp / "ROADMAP.md"
            roadmap.write_text(
                roadmap.read_text(encoding="utf-8") + "\nMentions `INC-FAKE-999` and `GAP-FAKE-888`.\n",
                encoding="utf-8",
            )
            errors = check_program_links.run_check_errors(tmp)
            self.assertTrue(any("INC-FAKE-999" in e for e in errors), errors)
            self.assertTrue(any("GAP-FAKE-888" in e for e in errors), errors)

    def test_ignores_ids_inside_fenced_code_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _seed_minimal_repo(tmp)
            roadmap = tmp / "ROADMAP.md"
            roadmap.write_text(
                roadmap.read_text(encoding="utf-8") + "\n```text\nINC-EXAMPLE-999 ADR 9999\n```\n",
                encoding="utf-8",
            )
            self.assertEqual(check_program_links.run_check_errors(tmp), [])

    def test_catches_missing_adr_in_roadmap_and_governance(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _seed_minimal_repo(tmp)
            gov = tmp / "GOVERNANCE.md"
            gov.write_text(gov.read_text(encoding="utf-8") + "\nSee ADR 0024.\n", encoding="utf-8")
            errors = check_program_links.run_check_errors(tmp)
            self.assertTrue(any("ADR 0024" in e for e in errors), errors)

    def test_catches_outcome_drift_between_governance_and_roadmap(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _seed_minimal_repo(tmp)
            roadmap = tmp / "ROADMAP.md"
            roadmap.write_text(
                roadmap.read_text(encoding="utf-8").replace("### 2. Outcome Beta", "### 2. Outcome Gamma"),
                encoding="utf-8",
            )
            errors = check_program_links.run_check_errors(tmp)
            self.assertTrue(any("outcome drift" in e for e in errors), errors)

    def test_catches_duplicate_or_out_of_order_baseline_register_rows(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _seed_minimal_repo(tmp)
            reg = tmp / "configuration-management" / "baseline-register.md"
            reg.write_text(
                reg.read_text(encoding="utf-8")
                + "| `8c1699f81c584e77fd38e56875ca6f4ce35c865e` | none | 2026-10-09 "
                "| [38127860329](https://github.com/de4sdv/DE4SDV/actions/runs/38127860329) "
                "| [38695759373](https://github.com/de4sdv/DE4SDV/actions/runs/38695759373) "
                "| `sai-7dc1c4830b792757ffe7d9d260fe2ef2` |\n",
                encoding="utf-8",
            )
            errors = check_program_links.run_check_errors(tmp)
            self.assertTrue(any("precedes previous row" in e for e in errors), errors)
            self.assertTrue(any("duplicate deploy run id" in e for e in errors), errors)

    def test_check_repo_invokes_program_links_gate_and_fails_on_sentinel(self) -> None:
        sys.path.insert(0, str(ROOT / "tests"))
        from test_retired_semantic_authority import _passing_gate_mocks
        from de4sdv.semantic import model_projection_coverage

        sentinel = mock.patch.object(
            check_repo.check_program_links,
            "run_check_errors",
            return_value=["sentinel program link error"],
        )
        buf = io.StringIO()
        with contextlib.ExitStack() as stack, contextlib.redirect_stdout(buf):
            for patch in (
                *_passing_gate_mocks(),
                mock.patch.object(model_projection_coverage, "run_check_errors", return_value=[]),
                sentinel,
            ):
                stack.enter_context(patch)
            rc = check_repo.main()
        self.assertEqual(rc, 1)
        self.assertIn(
            "Repository check failed. Program governance link errors:\n- sentinel program link error",
            buf.getvalue(),
        )

    def test_check_repo_runs_real_program_links_gate_and_passes(self) -> None:
        sys.path.insert(0, str(ROOT / "tests"))
        from test_retired_semantic_authority import _passing_gate_mocks
        from de4sdv.semantic import model_projection_coverage

        calls: list[Path | None] = []
        original = check_program_links.run_check_errors

        def spy(root: Path | None = None) -> list[str]:
            calls.append(root)
            return original(root)

        with contextlib.ExitStack() as stack:
            for patch in (
                *_passing_gate_mocks(),
                mock.patch.object(model_projection_coverage, "run_check_errors", return_value=[]),
                mock.patch.object(check_repo.check_program_links, "run_check_errors", side_effect=spy),
            ):
                stack.enter_context(patch)
            rc = check_repo.main()
        self.assertEqual(rc, 0)
        self.assertEqual(calls, [ROOT])


class TestSyncBaselineRegister(unittest.TestCase):
    def test_parses_real_baseline_register_rows(self) -> None:
        text = (ROOT / "configuration-management" / "baseline-register.md").read_text(encoding="utf-8")
        releases = sync_baseline_register.parse_register_table(text)
        self.assertGreaterEqual(len(releases), 16)
        self.assertEqual(releases[0].deploy_run_id, "38127860329")
        self.assertEqual(releases[0].tag, "release-2026-10-11")
        by_run = {rel.deploy_run_id: rel for rel in releases}
        self.assertEqual(by_run["45529611079"].commit, "65061b20d8f7b113f024326b4101296aee91f4bd")
        self.assertEqual(by_run["46316027821"].commit, "6179b239a596eee2483088467866dfe3d7240692")
        self.assertGreaterEqual(releases[-1].deployed, "2026-11-30")
        for baseline_id in (
            "BL-MW-010-P12",
            "BL-MW-011-P12",
            "BL-DRIVING-001-P11",
            "BL-DRIVING-002-P11",
            "BL-EE-001-P11",
        ):
            self.assertIn(baseline_id, text)

    def test_v010_program_gate_record_preserves_clean_campaign_registry_scan(self) -> None:
        from de4sdv.semantic import method_pilot as mp

        gate_doc = ROOT / "docs" / "acceptance-decisions" / "DEC-REL-001-v0.1.0-program-gate.md"
        release_notes = ROOT / "configuration-management" / "releases" / "v0.1.0.md"
        self.assertTrue(gate_doc.is_file())
        self.assertTrue(release_notes.is_file())
        gate_text = gate_doc.read_text(encoding="utf-8")
        self.assertIn("## 1. Program Owner Evaluation", gate_text)
        self.assertIn("## 2. Chief Systems Engineer Evaluation", gate_text)
        self.assertIn("Conditional Go", gate_text)
        scan = mp.scan_acceptance_registry(mp.DirectoryFileSource(ROOT))
        self.assertEqual(scan.state, "scanned-clean")
        self.assertEqual(scan.decisions, ())

    def test_parse_deploy_log_extracts_exact_fields(self) -> None:
        log = (
            "DEPLOY_SHA=65061b20d8f7b113f024326b4101296aee91f4bd\n"
            "Privileged run verified: 45477400395 for 65061b20d8f7b113f024326b4101296aee91f4bd\n"
            '"semantic_authority": {"id": "sai-e12c578a8ea75d448942f9a2ab661bd2"}\n'
            '"deployed_at_utc": "2026-11-25T07:07:27Z"\n'
        )
        rel = sync_baseline_register.parse_deploy_log(
            log,
            deploy_run_id="45529611079",
            workflow_head="76fa69057ce50000000000000000000000000000",
            fallback_date="2026-11-24",
        )
        self.assertEqual(rel.commit, "65061b20d8f7b113f024326b4101296aee91f4bd")
        self.assertEqual(rel.privileged_run_id, "45477400395")
        self.assertEqual(rel.semantic_authority, "sai-e12c578a8ea75d448942f9a2ab661bd2")
        self.assertEqual(rel.deployed, "2026-11-25")

    def test_parse_deploy_log_fails_closed_on_sha_mismatch(self) -> None:
        log = (
            "DEPLOY_SHA=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\n"
            "Privileged run verified: 45477400395 for 65061b20d8f7b113f024326b4101296aee91f4bd\n"
            "sai-e12c578a8ea75d448942f9a2ab661bd2\n"
        )
        with self.assertRaises(ValueError):
            sync_baseline_register.parse_deploy_log(
                log,
                deploy_run_id="45529611079",
                workflow_head="76fa6905",
                fallback_date="2026-11-25",
            )

    def test_diff_and_merge_preserve_existing_rows_and_append_missing(self) -> None:
        original = (ROOT / "configuration-management" / "baseline-register.md").read_text(encoding="utf-8")
        existing = sync_baseline_register.parse_register_table(original)
        new_rel = sync_baseline_register.ProductionRelease(
            commit="4d7d951f00000000000000000000000000000000",
            tag="none",
            deployed="2026-11-29",
            deploy_run_id="46000000000",
            privileged_run_id="45999999999",
            semantic_authority="sai-e12c578a8ea75d448942f9a2ab661bd2",
        )
        errors = sync_baseline_register.diff_releases(existing, [new_rel])
        self.assertEqual(len(errors), 1)
        self.assertIn("46000000000", errors[0])

        merged = sync_baseline_register.merge_releases(existing, [new_rel])
        self.assertEqual(len(merged), len(existing) + 1)
        updated = sync_baseline_register.update_register_text(original, merged)
        self.assertIn("BL-MW-010-P12", updated)
        self.assertIn("mab-32da05b896fee9d5a47874e7f305f741", updated)
        self.assertIn("46000000000", updated)
        self.assertIn("earlier deploys, from 2026-09-02 to 2026-10-08", updated)
        self.assertEqual(
            len(sync_baseline_register.parse_register_table(updated)),
            len(existing) + 1,
        )


if __name__ == "__main__":
    unittest.main()
