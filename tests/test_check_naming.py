"""Behavioral tests for scripts/check_naming.py — naming/identity checks.

These tests exercise the PUBLIC checker behavior (check_identifier_tokens_in_text
over prepared fixture text, plus the real repository surface via
check_identifier_tokens), not private regex internals. The registry contract
lives in docs/naming/naming-conventions.md; these tests pin that the
documented and executable grammars are identical and that invalid identifiers
cannot silently pass through quoted/project-owned textual artifacts.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import check_naming  # noqa: E402


# ---------------------------------------------------------------------------
# Public seams
# ---------------------------------------------------------------------------


def _yaml_errors(text: str, name: str = "fixture.yaml") -> list[str]:
    return check_naming.check_identifier_tokens_in_text(
        text, display_path=name, suffix=".yaml"
    )


def _md_errors(text: str, name: str = "fixture.md") -> list[str]:
    return check_naming.check_identifier_tokens_in_text(
        text, display_path=name, suffix=".md"
    )


def _sysml_errors(text: str, name: str = "fixture.sysml") -> list[str]:
    return check_naming.check_identifier_tokens_in_text(
        text, display_path=name, suffix=".sysml"
    )


# ---------------------------------------------------------------------------
# Quoted YAML values are governed (the scrubber hole this suite pins shut)
# ---------------------------------------------------------------------------


def test_quoted_yaml_bogus_prefix_is_rejected():
    """requirement_id: "BOGUS-AEBS-001" — quoted values MUST be inspected."""
    errors = _yaml_errors('requirement_id: "BOGUS-AEBS-001"\n')
    assert any("BOGUS" in e for e in errors), errors


def test_quoted_yaml_valid_id_is_accepted():
    assert _yaml_errors('requirement_id: "REQ-AEBS-001"\n') == []


def test_unquoted_yaml_bogus_prefix_is_rejected():
    errors = _yaml_errors("requirement_id: BOGUS-AEBS-001\n")
    assert any("BOGUS" in e for e in errors), errors


def test_invalid_subject_is_rejected():
    errors = _yaml_errors('id: REQ-UNKNOWN-001\n')
    assert any("'UNKNOWN'" in e for e in errors), errors


def test_closed_loop_driving_subject_is_registered():
    """A driving capability has its own identity, not an AEBS or transport ID."""
    text = "occurrence <'INC-DRIVING-001'> closedLoopDrivingIncrement : DrivingIncrement;\n"
    assert _sysml_errors(text) == []


def test_hmi_display_subject_is_registered():
    """The HMI display has its own identity, not a driving, AEBS or transport ID."""
    text = "occurrence <'INC-HMI-001'> hmiDisplayIncrement : HmiDisplayIncrement;\n"
    assert _sysml_errors(text) == []


def test_valid_legacy_subject_mw_is_accepted():
    """MW is a registered subject namespace; E-MW-011 is a grandfathered
    legacy identity and stays valid (stable, provenance-bearing)."""
    assert _yaml_errors("evidence_id: E-MW-011\n") == []


def test_ee_architecture_subject_is_registered():
    """The E/E architecture has its own identity, not a driving, AEBS or middleware ID."""
    text = "occurrence <'INC-EE-001'> eeArchitectureIncrement : EEArchitectureIncrement;\n"
    assert _sysml_errors(text) == []


def test_odd_subject_is_registered():
    """ODD work has its own identity, distinct from AEBS, driving, HMI, middleware and E/E."""
    text = "occurrence <'INC-ODD-001'> oddMonitoringIncrement : ODDMonitoringIncrement;\n"
    assert _sysml_errors(text) == []


def test_grandfathered_legacy_identities_are_closed_sets():
    """Retired grammars accept ONLY the enumerated identities."""
    for identity in sorted(check_naming._GRANDFATHERED_IDENTITIES):
        assert _yaml_errors(f"id: {identity}\n") == [], identity
    # Sibling spellings under the retired grammars are rejected
    # deterministically — grandfathering never licenses new IDs.
    for sibling in ("E-MW-999", "E-AEBS-001", "N-AEBS-015", "N-MW-010", "N-FOO-001",
                    "AC-MW-010-08", "AC-AEBS-S2-009", "AC-AEBS-001"):
        errors = _yaml_errors(f"id: {sibling}\n")
        assert errors, f"{sibling} must be rejected"
        assert any("unregistered" in e for e in errors), (sibling, errors)


def test_new_canonical_need_and_evidence_forms_are_accepted():
    assert _yaml_errors("id: NEED-AEBS-001\n") == []
    assert _yaml_errors("id: EVID-MW-015\n") == []


def test_config_identity_form_is_accepted():
    assert _yaml_errors('configuration: "MW-CONFIG-001"\n') == []
    assert _yaml_errors('configuration: "AEBS-CONFIG-010-001"\n') == []
    assert _yaml_errors('configuration: "HMI-CONFIG-001"\n') == []
    assert _yaml_errors('configuration: "EE-CONFIG-001"\n') == []
    assert _yaml_errors('configuration: "ODD-CONFIG-001"\n') == []
    assert _yaml_errors('configuration: "ZZZ-CONFIG-001"\n') != []


def test_tail_of_longer_id_is_not_matched():
    """AC-MW-010-02 must not surface a standalone MW-010-02 token."""
    assert _yaml_errors("criterion AC-MW-010-02 and baseline BL-MW-010-P12\n") == []


def test_tail_of_de4sdv_prefix_is_not_matched():
    """The all-caps grammar matches `DE4SDV-VSS-EXT` as ONE token (the old
    letter-start grammar could not) — and it is a registered free-form
    prefix, so it is accepted, never misread as a tail like `SDV-…`."""
    text = "source_id: DE4SDV-VSS-EXT"
    tokens = [m.group(0) for m in check_naming._ID_TOKEN.finditer(text)]
    assert tokens == ["DE4SDV-VSS-EXT"]
    assert _yaml_errors(text) == []


# ---------------------------------------------------------------------------
# Artifact-aware preparation (prose/examples outside enforcement)
# ---------------------------------------------------------------------------


def test_sysml_doc_comment_does_not_flag_prose_ids():
    """SysML doc/comment content is not a governed identifier surface."""
    text = (
        "doc /* candidate IDs like BOGUS-AEBS-001 are discussed in prose. */\n"
        "package DE4SDV_X {}\n"
    )
    assert _sysml_errors(text) == []


def test_sysml_quoted_charset_fragment_does_not_false_positive():
    text = 'attribute spec := "[A-Z0-9-]";\n'
    assert _sysml_errors(text) == []


# ---------------------------------------------------------------------------
# SysML short names are identities, not prose (they are scanned)
# ---------------------------------------------------------------------------


def test_sysml_short_name_with_unregistered_subject_is_rejected():
    """`<'INC-TEST-001'>` is the increment's identity: its subject must be registered."""
    errors = _sysml_errors("occurrence <'INC-TEST-001'> incTest : SomeIncrement;\n")
    assert any("'TEST'" in e for e in errors), errors


def test_sysml_short_name_with_unregistered_prefix_is_rejected():
    errors = _sysml_errors("requirement <'BOGUS-AEBS-001'>reqBogus : SomeRequirement;\n")
    assert any("'BOGUS-'" in e for e in errors), errors


def test_sysml_short_names_with_registered_identities_are_accepted():
    text = (
        "occurrence <'INC-AEBS-010'> incAEBS010 : VisualizationIncrement;\n"
        "verification <'VC-AEBS-009D-01'>overrideVerification : SomeVerification;\n"
        "requirement < 'REQ-MW-001' > reqMiddleware : SomeRequirement;\n"
        "requirement <'EC-009D-01'>evidenceContract : SomeContract;\n"
    )
    assert _sysml_errors(text) == []


def test_sysml_short_names_follow_the_grandfathered_sets():
    assert _sysml_errors("requirement <'N-AEBS-001'> needLegacy : SomeNeed;\n") == []
    errors = _sysml_errors("requirement <'N-AEBS-015'> needSibling : SomeNeed;\n")
    assert any("unregistered" in e for e in errors), errors


def test_reserved_example_subject_serves_method_tests():
    """EXAMPLE is reserved for method tests and throwaway increments (decision
    D12), so they never edit the subject registry."""
    assert "EXAMPLE" in check_naming.REGISTERED_SUBJECTS
    assert _sysml_errors("occurrence <'INC-EXAMPLE-001'> incExample : SomeIncrement;\n") == []
    assert _yaml_errors("requirement_id: REQ-EXAMPLE-001\n") == []


def test_sysml_short_name_shapes_in_prose_or_strings_are_not_scanned():
    text = (
        "doc /* the form <'BOGUS-AEBS-001'> is prose here */\n"
        "// <'BOGUS-AEBS-002'> in a note\n"
        "attribute example = \"<'BOGUS-AEBS-003'>\";\n"
    )
    assert _sysml_errors(text) == []


def test_real_model_short_names_are_on_the_scanned_surface():
    """Use a real short name from the shared driving requirements, then plant a bad subject."""
    requirements = ROOT / "textual-notation-of-model/packages/shared-assets/adas-ad/closed_loop_driving_needs_requirements.sysml"
    text = requirements.read_text(encoding="utf-8")
    prepared = check_naming._prepare_text_for_suffix(text, suffix=".sysml")
    assert "REQ-DRIVING-001" in [m.group(0) for m in check_naming._ID_TOKEN.finditer(prepared)]
    assert _sysml_errors(text, name="requirements.sysml") == []
    planted = text.replace("<'REQ-DRIVING-001'>", "<'REQ-TEST-001'>", 1)
    assert planted != text
    errors = _sysml_errors(planted, name="requirements.sysml")
    assert errors == ["unregistered identifier subject 'TEST' in requirements.sysml"], errors


def test_markdown_fenced_example_is_exempt():
    """Fenced code blocks are illustrative examples, not governed IDs."""
    text = "Example:\n\n```yaml\nrequirement_id: \"BOGUS-AEBS-001\"\n```\n"
    assert _md_errors(text) == []


def test_markdown_inline_identifier_is_governed():
    errors = _md_errors("Trace `REQ-UNKNOWN-001` to its need.\n")
    assert any("'UNKNOWN'" in e for e in errors), errors


def test_markdown_prose_technical_tokens_do_not_false_positive():
    text = (
        "Hash: SHA-256 and SHA-1 are algorithms.\n"
        "Range: A-Z charset. See #L743-L754.\n"
        "Prose: SERVER-IPv4 and AI-Ready stay out by grammar.\n"
    )
    assert _md_errors(text) == []


def test_external_project_names_do_not_false_positive():
    assert _md_errors("Use S-CORE and SAF-SysMLV2 and COVESA-VSS-VEHICLE-SPEED.\n") == []


# ---------------------------------------------------------------------------
# Whole-repository surface (observable behavior on the real tree)
# ---------------------------------------------------------------------------


def test_repository_governed_surface_passes():
    """The governed surface must be clean as committed (no known stales)."""
    assert check_naming.check_identifier_tokens() == []


def test_broadened_surface_actually_scans_ple_and_implementation():
    """Product-line records and implementation text files are inside the surface."""
    scanned = [str(p) for p in check_naming._iter_governed_text_files()]
    joined = "\n".join(scanned)
    assert (
        "model-based-product-line-engineering/feature-configurations/evidence/"
        "inc-aebs-009a-jetson.yaml" in joined
    )
    assert "implementation/aaos-sdv-reference-interop-bench/README.md" in joined
    assert "approach/framework/ontology/README.md" in joined


def test_retained_evidence_and_adrs_are_excluded():
    scanned = [str(p) for p in check_naming._iter_governed_text_files()]
    joined = "\n".join(scanned)
    assert "implementation/aaos-sdv-reference-interop-bench/evidence/" not in joined
    assert "docs/architecture-decisions/" not in joined
    assert "docs/plans/2026-07-27-aebs-009c-009i.md" not in joined
    assert "compliance/safety/hazard-analysis-template.md" not in joined


def test_python_is_not_token_scanned():
    scanned = [str(p) for p in check_naming._iter_governed_text_files()]
    assert not any(p.endswith(".py") for p in scanned)


# ---------------------------------------------------------------------------
# Filename + diagram checks (regression guards)
# ---------------------------------------------------------------------------


def test_project_sysml_filenames_are_lower_snake_case():
    errors = check_naming.check_sysml_filenames()
    assert not errors, "\n".join(errors)


def test_no_canonical_concern_filename_embeds_increment_numbers():
    """The 010 visualization slices are migrated (M11/M12 executed)."""
    errors = check_naming.check_sysml_filenames()
    assert not any("aebs_010" in e for e in errors), errors


def test_no_stale_diagram_names():
    errors = check_naming.check_view_diagram_names()
    assert not errors, "\n".join(errors)


def test_registry_coverage_matches_convention_doc():
    """Every checker prefix and subject must appear in the conventions doc."""
    doc = (ROOT / "docs/naming/naming-conventions.md").read_text()
    for prefix in check_naming.STRICT_PREFIXES | check_naming.FREE_FORM_PREFIXES:
        assert f"`{prefix}`" in doc, f"prefix {prefix} missing from conventions doc"
    for subject in check_naming.REGISTERED_SUBJECTS:
        assert f"`{subject}`" in doc, f"subject {subject} missing from conventions doc"


def test_subject_registry_grammar_is_consistent():
    """R152 is a rest segment of SRC-UNECE-R152, not a subject."""
    assert "UNECE" in check_naming.REGISTERED_SUBJECTS
    assert "R152" not in check_naming.REGISTERED_SUBJECTS
    assert "R152" not in check_naming.STRICT_PREFIXES | check_naming.FREE_FORM_PREFIXES
    prepared = check_naming._prepare_text_for_suffix("SRC-UNECE-R152", suffix=".yaml")
    tokens = [m.group(0) for m in check_naming._ID_TOKEN.finditer(prepared)]
    assert "SRC-UNECE-R152" in tokens


def test_sha_names_are_documented_non_governed():
    assert "SHA-256" in check_naming._EXTERNAL_ID_NAMES
    assert "SHA-1" in check_naming._EXTERNAL_ID_NAMES


def test_a_release_designation_that_an_upstream_record_cites_is_non_governed():
    """A specification's release designation, R with a two-digit year and month, reaches no scan in an upstream
    record's text or link; the same characters after a governed prefix's hyphen stay one governed token, and so do a
    longer form, a thirteenth month, another letter and the form outside Markdown."""
    text = "release R99-01 of [the source](https://example.org/standards/R99-01/source.pdf)"
    assert [m.group(0) for m in check_naming._ID_TOKEN.finditer(text)] == ["R99-01", "R99-01"]
    prepared = check_naming._prepare_text_for_suffix(text, suffix=".md")
    assert [m.group(0) for m in check_naming._ID_TOKEN.finditer(prepared)] == []
    governed = check_naming._prepare_text_for_suffix("REQ-R99-01", suffix=".md")
    assert [m.group(0) for m in check_naming._ID_TOKEN.finditer(governed)] == ["REQ-R99-01"]
    for token in ("R99-011", "R99-01-EE", "R99-13", "S99-01"):
        prepared = check_naming._prepare_text_for_suffix(token, suffix=".md")
        assert [m.group(0) for m in check_naming._ID_TOKEN.finditer(prepared)] == [token]
    assert check_naming.check_identifier_tokens_in_text("part <'R99-01'> x;", "x.sysml", ".sysml")


def test_a_release_designation_occurs_only_in_an_upstream_record_and_the_tests_that_pin_it():
    """The release designation that the scan strips is met only in an upstream record and this file's synthetic example."""
    import subprocess as sp

    pattern = r"(^|[^A-Za-z0-9-])R[0-9]{2}-[0-9]{2}([^A-Za-z0-9-]|$)"
    listed = sp.run(["git", "grep", "-lE", pattern], cwd=check_naming.ROOT, capture_output=True,
                    text=True).stdout.split()
    assert [path for path in listed if not path.endswith("/upstream.md")] == [
        "tests/test_check_naming.py"], listed


def _ignored_runtime_fixture(tmp_path: Path):
    """Create an isolated git repository mirroring the bench ignore rules.

    Returns the fixture repo path. Contains:
    - an ignored runtime workspace path with an ID-shaped upstream token
      (simulates the vendored Autoware checkout),
    - a tracked file under the same workspace directory tree (proves tracked
      files stay governed even below an ignorable directory name),
    - a tracked file elsewhere with the same token (control: governed).
    """
    import subprocess as sp

    repo = tmp_path / "fixture-repo"
    repo.mkdir()
    def git(*args, check=True):
        return sp.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=check)
    git("init", "-q")
    git("config", "user.name", "fixture")
    git("config", "user.email", "fixture@example.org")
    (repo / ".gitignore").write_text(
        "implementation/aebs-bench/workspace/*\n"
        "!implementation/aebs-bench/workspace/tracked.sysml\n",
        encoding="utf-8",
    )
    ignored_dir = repo / "implementation/aebs-bench/workspace/src/upstream/config"
    ignored_dir.mkdir(parents=True)
    (ignored_dir / "vendor.param.yaml").write_text(
        "channel: LIDAR-01\n", encoding="utf-8"
    )
    tracked_in_workspace = repo / "implementation/aebs-bench/workspace/tracked.sysml"
    tracked_in_workspace.write_text("part def TrackedInWorkspace\n", encoding="utf-8")
    governed = repo / "implementation"
    governed.mkdir(exist_ok=True)
    (governed / "governed.param.yaml").write_text(
        "subject: REQ-FIXTURE-001\n", encoding="utf-8"
    )
    git("add", "-A")
    git("commit", "-q", "-m", "fixture")
    return repo


def _probe_fixture(repo: Path, relative: str) -> bool:
    import subprocess as sp

    return (
        sp.run(
            ["git", "check-ignore", "-q", relative],
            cwd=repo,
            capture_output=True,
        ).returncode
        == 0
    )


def test_ignored_runtime_path_excluded_and_tracked_path_governed(tmp_path: Path):
    """Deterministic proof of both sides of the runtime-workspace rule.

    Uses an isolated git fixture, so clean CI proves the contract without a
    built developer workspace:
    - a git-ignored untracked runtime path is outside the governed surface;
    - a tracked file under the same ignorable directory stays governed;
    - the ignore decision comes from git, not from a directory-name blanket.
    """
    repo = _ignored_runtime_fixture(tmp_path)

    ignored_file = repo / "implementation/aebs-bench/workspace/src/upstream/config/vendor.param.yaml"
    tracked_file = repo / "implementation/aebs-bench/workspace/tracked.sysml"

    # Git classifies: ignored path ignored; tracked path (negated) not ignored.
    assert _probe_fixture(repo, "implementation/aebs-bench/workspace/src/upstream/config/vendor.param.yaml")
    assert not _probe_fixture(repo, "implementation/aebs-bench/workspace/tracked.sysml")

    # Production seam honors both classifications.
    assert check_naming._is_ignored_runtime_path(ignored_file, repository=repo)
    assert not check_naming._is_ignored_runtime_path(tracked_file, repository=repo)


def test_tracked_file_under_workspace_area_remains_governed(tmp_path: Path):
    """A tracked file below an ignorable workspace directory keeps ID checks."""
    repo = _ignored_runtime_fixture(tmp_path)
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        # Simulate the governed scan by scanning a copy of the tracked file
        # content through the public behavioral seam.
        tracked = repo / "implementation/aebs-bench/workspace/tracked.sysml"
        tracked.write_text(
            "part def TrackedInWorkspace {\n"
            "  doc /* REQ-FIXTURE-001 anchor; BAD-TOK lives in code below */\n"
            "}\n"
            "part untrackedStyle : BAD-TOK;\n",
            encoding="utf-8",
        )
        errors = check_naming.check_identifier_tokens_in_text(
            tracked.read_text(encoding="utf-8"),
            display_path="implementation/aebs-bench/workspace/tracked.sysml",
            suffix=".sysml",
        )
    assert any("BAD-" in error for error in errors), errors


def test_real_bench_workspace_ignored_when_present(tmp_path: Path):
    """Behavioral probe follows git on the real bench workspace, if present.

    Skipped on clean checkouts without a built workspace; the deterministic
    fixture tests above already cover both classifications there.
    """
    candidate = (
        ROOT
        / "implementation/aebs-autoware-executable-bench/workspace/install/setup.bash"
    )
    if not candidate.exists():
        import pytest

        pytest.skip(
            "no built bench workspace in this checkout; the isolated fixture "
            "tests cover the ignored/tracked classifications deterministically"
        )
    expected = _probe_fixture(ROOT, str(candidate.relative_to(ROOT)))
    assert check_naming._is_ignored_runtime_path(candidate) is expected


def _force_tracked_under_ignored_fixture(tmp_path: Path) -> Path:
    """Fixture repo where a bad-ID file is tracked WITHOUT a gitignore negation.

    Gitignore says `implementation/aebs-bench/workspace/*`; the file is added
    with `git add -f`, so it is tracked while still matching the ignore rule.
    This is the case a directory-name blanket exemption would silently skip.
    """
    import subprocess as sp

    repo = tmp_path / "aggregate-fixture"
    repo.mkdir()
    def git(*args, check=True):
        return sp.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=check)
    git("init", "-q")
    git("config", "user.name", "fixture")
    git("config", "user.email", "fixture@example.org")
    (repo / ".gitignore").write_text(
        "implementation/aebs-bench/workspace/*\n", encoding="utf-8"
    )
    nested = repo / "implementation/aebs-bench/workspace/build"
    nested.mkdir(parents=True)
    (nested / "tracked_bad.sysml").write_text(
        "part def TrackedUnderIgnored {\n"
        "  part brokenStyle : BAD-TOK;\n"
        "}\n",
        encoding="utf-8",
    )
    governed = repo / "implementation"
    governed.mkdir(exist_ok=True)
    (governed / "governed.param.yaml").write_text(
        "subject: REQ-FIXTURE-001\n", encoding="utf-8"
    )
    git("add", "implementation/governed.param.yaml")
    git("add", "-f", "implementation/aebs-bench/workspace/build/tracked_bad.sysml")
    git("add", ".gitignore")
    git("commit", "-q", "-m", "fixture")
    return repo


def test_aggregate_scanner_governs_tracked_file_under_ignored_dir(
    tmp_path: Path,
):
    """The full governed scan still checks a tracked file under an ignored dir.

    End-to-end seam: the path matches a gitignore rule (so a directory-name
    blanket exemption would drop it), yet git tracks it, so its invalid
    identifier must reach `check_identifier_tokens()` results. The ignore
    match is proven with `git check-ignore --no-index`, because a tracked
    path is by definition not ignored in index mode.
    """
    import subprocess as sp

    repo = _force_tracked_under_ignored_fixture(tmp_path)
    relative = "implementation/aebs-bench/workspace/build/tracked_bad.sysml"
    # Preconditions: matches the gitignore rule in no-index mode, yet tracked.
    assert (
        sp.run(
            ["git", "check-ignore", "--no-index", "-q", relative],
            cwd=repo,
            capture_output=True,
        ).returncode
        == 0
    )
    assert (
        sp.run(
            ["git", "ls-files", "--", relative],
            cwd=repo,
            capture_output=True,
            text=True,
        ).stdout.strip()
    )

    original_root = check_naming.ROOT
    try:
        check_naming.ROOT = repo
        errors = check_naming.check_identifier_tokens()
    finally:
        check_naming.ROOT = original_root
    assert any(
        "tracked_bad.sysml" in error and "BAD-" in error for error in errors
    ), errors


# ---------------------------------------------------------------------------
# Living shared-assets architecture naming rules (naming-conventions.md §8)
# ---------------------------------------------------------------------------


def _arch_errors(text: str, name: str = "shared-assets/vehicle/fixture.sysml") -> list[str]:
    return check_naming.check_shared_assets_architecture_names_in_text(text, display_path=name)


def test_shared_assets_reject_work_package_names_even_without_a_charter():
    path = "shared-assets/brakes/brake_framing.sysml"
    errors = _arch_errors("package DE4SDV_BrakeSystem {}", path)
    assert len(errors) == 1 and path in errors[0] and "ADR 0029" in errors[0]
    for name in ("DE4SDV_BrakeFraming", "'Brake Framing'"):
        errors = _arch_errors(f"package <B> /* old name */ {name} {{}}")
        assert len(errors) == 1 and name in errors[0], errors
    assert _arch_errors("package/* boundary */BrakeFraming {}")


def test_renaming_a_charter_does_not_make_it_a_shared_system():
    for declaration, marker in (
        ("item plan : Governance::IncrementCharter;", "IncrementCharter"),
        ("item boundary : IncrementScope;", "IncrementScope"),
        ("attribute :>> expectedArtifacts = ();", "expectedArtifacts"),
        ("item decision : IncrementBaselineDecision;", "IncrementBaselineDecision"),
        ("occurrence def BrakeWork :> EngineeringIncrement;", "EngineeringIncrement"),
        ("occurrence <'INC-TEST-001'> work : Governance::EngineeringIncrement;", "EngineeringIncrement"),
    ):
        errors = _arch_errors(f"package BrakeSystem {{ {declaration} }}")
        assert len(errors) == 1 and marker in errors[0], errors


def test_shared_assets_reject_an_increment_even_without_a_long_name():
    for declaration in (
        "occurrence <'INC-TEST-001'> : Governance::EngineeringIncrement;",
        "occurrence : EngineeringIncrement;",
        "occurrence def <W> :> EngineeringIncrement;",
        "occurrence defined by Governance::EngineeringIncrement;",
        "occurrence 'brake work' : 'Work Items'::EngineeringIncrement;",
    ):
        errors = _arch_errors(f"package BrakeSystem {{ {declaration} }}")
        assert len(errors) == 1 and "EngineeringIncrement" in errors[0], declaration
    assert not _arch_errors("ref occurrence <W> : Governance::EngineeringIncrement;")


def test_shared_systems_reject_scope_items_and_decisions_without_a_charter():
    for kind in ("InScopeItem", "IncrementLifecycleDecision", "ProblemStatement"):
        errors = _arch_errors(f"package BrakeSystem {{ item record : {kind}; }}")
        assert len(errors) == 1 and kind in errors[0], errors
    errors = _arch_errors("package BrakeSystem { occurrence def <W> Work :> Governance::EngineeringIncrement; }")
    assert len(errors) == 1 and "EngineeringIncrement" in errors[0], errors


def test_verification_can_describe_test_scope_but_not_own_the_charter():
    root = "shared-assets/verification/"
    path = root + "brake_checks.sysml"
    scenarios = root + "aebs_visualization_operational_context.sysml"
    assert not _arch_errors("item scenarioRestoration : InScopeItem;", scenarios)
    assert _arch_errors("item scenarioRestoration : InScopeItem;", path)
    assert _arch_errors("item plannedWork : InScopeItem;", scenarios)
    assert _arch_errors("item approval : IncrementLifecycleDecision;", path)
    assert _arch_errors("item plan : IncrementCharter;", path)
    assert _arch_errors("package BrakeFraming {}", path)


def test_shared_assets_keep_concern_framing_and_baseline_provenance():
    assert not _arch_errors('''
        // package OriginalFraming { item c : IncrementCharter; }
        package BrakeSystem {
            doc /* IncrementBaselineDecision at baseline/BL-EXAMPLE. */
            attribute source = "expectedArtifacts in brake_framing.sysml";
            item premise : IncrementAssumption;
            item limit : IncrementGap;
            concern delay : TimingConcern;
            view timing { viewpoint timingViewpoint { frame delay; } }
            ref occurrence workUnderReview : EngineeringIncrement;
        }
    ''')


def test_living_shared_assets_architecture_naming_accepts_canonical_forms_and_english_words():
    """Canonical anchor suffixes, technology-neutral logical roots, English words with ee/os
    substrings, and transitional VehiclePhysicalSystem parts all pass with zero findings."""
    text = """
    package DE4SDV_VehicleNetworkFixture {
      #LogicalArchitecture
      part def VehicleNetworkLogicalSystem :> VehicleNetworkFunctionalBoundary {
        part vehicleSpeedMonitor : VehicleSpeedSensor;
        part steeringPoseEstimator : SteeringPoseUnit;
        part closedLoopLossGuard : CrossHostObserver;
      }

      #LogicalArchitecture
      part def SteeringPoseLogicalArchitecture {
        part speedController : VehicleSpeedController;
      }

      #PhysicalEERealization
      part def VehicleNetworkEERealization {
        part zonalController : CentralComputeNode;
      }

      #PhysicalSoftwareRealization
      part def VehicleNetworkSoftwareRealization {
        part transportDaemon : TransportRuntime;
      }

      part def VehicleLogicalSystem {
        doc /* Mentions EE, Physical, PlatformStack, ExecutionEnvironment in prose only. */
        part vehicleNetwork : VehicleNetworkLogicalSystem;
        part vehicleSpeed : VehicleSpeedLogicalSystem;
        part closedLoopSteering : SteeringPoseLogicalArchitecture;
      }

      part def VehiclePhysicalSystem {
        doc /* Mentions PhysicalSystem in prose only. */
        part platformStack : SDVPlatformStack;
        part sensingAssembly : VehicleSensingAssembly;
        part vehicleComputeTarget : VehicleTargetExecutionEnvironment;
        part vehicleNetworkEERealization : VehicleNetworkEERealization;
        part vehicleNetworkSoftwareRealization : VehicleNetworkSoftwareRealization;
      }
    }
    """
    assert _arch_errors(text) == []


def test_living_shared_assets_architecture_naming_rejects_bad_ee_and_sw_anchor_suffixes():
    """#PhysicalEERealization must end with EERealization; #PhysicalSoftwareRealization
    must end with SoftwareRealization."""
    bad_ee = """
    package DE4SDV_BadEE {
      #PhysicalEERealization part def EEVehicleNetworkPhysicalSystem {}
      #DE4SDV_ArchitectureLayerAnchors::PhysicalEERealization
      abstract part def VehicleNetworkPhysical {}
    }
    """
    ee_errors = _arch_errors(bad_ee)
    assert len(ee_errors) == 2, ee_errors
    assert any("EEVehicleNetworkPhysicalSystem" in e and "EERealization" in e for e in ee_errors)
    assert any("VehicleNetworkPhysical" in e and "EERealization" in e for e in ee_errors)

    bad_sw = """
    package DE4SDV_BadSW {
      #PhysicalSoftwareRealization part def VehicleNetworkSoftwareSystem {}
      #PhysicalSoftwareRealization part def VehicleNetworkPhysical {}
    }
    """
    sw_errors = _arch_errors(bad_sw)
    assert len(sw_errors) == 2, sw_errors
    assert any("VehicleNetworkSoftwareSystem" in e and "SoftwareRealization" in e for e in sw_errors)
    assert any("VehicleNetworkPhysical" in e and "SoftwareRealization" in e for e in sw_errors)


def test_living_shared_assets_architecture_naming_rejects_non_neutral_logical_roots_and_bases():
    """#LogicalArchitecture roots require LogicalSystem/LogicalArchitecture suffix and must
    avoid EE/Physical/Software/Hardware/OS/Middleware/SCORE/AAOS in both name and :> base."""
    bad_logical = """
    package DE4SDV_BadLogical {
      #LogicalArchitecture part def VehicleNetworkSystem {}
      #LogicalArchitecture part def EEVehicleNetworkLogicalSystem {}
      #LogicalArchitecture part def VehicleOSLogicalSystem {}
      #LogicalArchitecture part def AAOSMiddlewareLogicalArchitecture {}
      #LogicalArchitecture part def SCOREHardwareLogicalSystem {}
      #LogicalArchitecture part def VehicleNetworkLogicalSystem :> DE4SDV_Old::EEVehicleNetworkSystem {}
      #LogicalArchitecture part def VehicleControlLogicalArchitecture :> PhysicalSoftwareBase {}
    }
    """
    errors = _arch_errors(bad_logical)
    assert any("VehicleNetworkSystem" in e and "LogicalSystem" in e for e in errors), errors
    assert any("EEVehicleNetworkLogicalSystem" in e and "ee" in e for e in errors), errors
    assert any("VehicleOSLogicalSystem" in e and "os" in e for e in errors), errors
    assert any("AAOSMiddlewareLogicalArchitecture" in e and "aaos" in e and "middleware" in e for e in errors), errors
    assert any("SCOREHardwareLogicalSystem" in e and "score" in e and "hardware" in e for e in errors), errors
    assert any("EEVehicleNetworkSystem" in e and "specializes" in e and "ee" in e for e in errors), errors
    assert any("PhysicalSoftwareBase" in e and "physical" in e and "software" in e for e in errors), errors


def test_living_shared_assets_vehicle_logical_system_rejects_physical_and_platform_parts():
    """Composed parts inside VehicleLogicalSystem must reject EE, Physical, Software,
    Hardware, OS, Middleware, SCORE, AAOS, PlatformStack, and ExecutionEnvironment."""
    bad_vls = """
    package DE4SDV_VehicleSystem {
      part def VehicleLogicalSystem {
        part validNested : ValidLogicalSubsystem {
          attribute speed = 1;
        }
        part eeNetwork : VehicleNetworkLogicalSystem;
        part platformStack : DE4SDV_SDVPlatformStack::SDVPlatformStack;
        part computeTarget : VehicleTargetExecutionEnvironment;
        part softwareNode : AAOSMiddlewareUnit;
        part hardwareBus : SCOREPhysicalBus;
        part redefPart :>> baseSlot : HardwareExecutionEnvironment;
        ref part externalRef : EERefAllowedByRefOnly;
      }
    }
    """
    errors = _arch_errors(bad_vls)
    assert any("'eeNetwork'" in e and "ee" in e for e in errors), errors
    assert any("'platformStack'" in e and "platform+stack" in e for e in errors), errors
    assert any("'SDVPlatformStack'" in e and "platform+stack" in e for e in errors), errors
    assert any("'VehicleTargetExecutionEnvironment'" in e and "execution+environment" in e for e in errors), errors
    assert any("'softwareNode'" in e and "software" in e for e in errors), errors
    assert any("'AAOSMiddlewareUnit'" in e and "aaos" in e and "middleware" in e for e in errors), errors
    assert any("'hardwareBus'" in e and "hardware" in e for e in errors), errors
    assert any("'SCOREPhysicalBus'" in e and "score" in e and "physical" in e for e in errors), errors
    assert any("'HardwareExecutionEnvironment'" in e and "hardware" in e and "execution+environment" in e for e in errors), errors
    assert not any("externalRef" in e for e in errors), errors
    assert not any("validNested" in e for e in errors), errors


def test_living_shared_assets_vehicle_physical_system_rejects_bare_physical_parts():
    """Composed parts inside VehiclePhysicalSystem must reject bare *Physical/*PhysicalSystem
    part names or types (requiring explicit *EERealization/*SoftwareRealization naming)."""
    bad_vps = """
    package DE4SDV_VehicleSystem {
      part def VehiclePhysicalSystem {
        part platformStack : SDVPlatformStack;
        part vehicleNetworkSoftwareRealization : VehicleNetworkSoftwareRealization;
        part vehicleNetworkPhysical : VehicleNetworkPhysicalSystem;
        part legacyBus : EEVehicleNetworkPhysical;
      }
    }
    """
    errors = _arch_errors(bad_vps)
    assert any("'vehicleNetworkPhysical'" in e for e in errors), errors
    assert any("'VehicleNetworkPhysicalSystem'" in e for e in errors), errors
    assert any("'EEVehicleNetworkPhysical'" in e for e in errors), errors
    assert not any("platformStack" in e for e in errors), errors
    assert not any("vehicleNetworkSoftwareRealization" in e for e in errors), errors


def test_living_shared_assets_architecture_naming_passes_on_real_repo_and_ignores_features(tmp_path: Path):
    """Real living shared-assets/ tree passes cleanly, and unmigrated packages/features/ is not flagged."""
    assert check_naming.check_living_shared_assets_architecture_names() == []

    # Prove scope isolation: a violating file under packages/features/ is ignored by the
    # living shared-assets checker, while the same violation under packages/shared-assets/ fails.
    features_bad = tmp_path / "textual-notation-of-model/packages/features/legacy/legacy.sysml"
    features_bad.parent.mkdir(parents=True)
    features_bad.write_text("#PhysicalEERealization part def LegacyPhysical {}\n", encoding="utf-8")

    shared_dir = tmp_path / "textual-notation-of-model/packages/shared-assets/sample"
    shared_dir.mkdir(parents=True)
    shared_ok = shared_dir / "sample_ok.sysml"
    shared_ok.write_text("#PhysicalEERealization part def SampleEERealization {}\n", encoding="utf-8")

    orig_root = check_naming.ROOT
    orig_shared = check_naming.LIVING_SHARED_ASSETS_ROOT
    try:
        check_naming.ROOT = tmp_path
        check_naming.LIVING_SHARED_ASSETS_ROOT = tmp_path / "textual-notation-of-model/packages/shared-assets"
        assert check_naming.check_living_shared_assets_architecture_names() == []

        shared_bad = shared_dir / "sample_bad.sysml"
        shared_bad.write_text("#PhysicalEERealization part def SamplePhysicalSystem {}\n", encoding="utf-8")
        errs = check_naming.check_living_shared_assets_architecture_names()
        assert len(errs) == 1 and "SamplePhysicalSystem" in errs[0], errs
    finally:
        check_naming.ROOT = orig_root
        check_naming.LIVING_SHARED_ASSETS_ROOT = orig_shared
