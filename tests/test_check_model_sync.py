"""Tests for scripts/check_model_sync.py — bidirectional model sync gate."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/check_model_sync.py"
MODEL_DIR = ROOT / "textual-notation-of-model/packages/shared-assets/verification"

# Make scripts importable for unit-level checks.
sys.path.insert(0, str(ROOT))
from scripts import check_model_sync  # noqa: E402


def _run_script() -> subprocess.CompletedProcess[str]:
    """Run check_model_sync.py as a subprocess and return the result."""
    return subprocess.run(
        [sys.executable, str(SCRIPT)],
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )


# ---------------------------------------------------------------------------
# End-to-end: script passes on the current repo
# ---------------------------------------------------------------------------


def test_script_passes_on_clean_repo():
    """The sync gate must pass on the current repository state."""
    result = _run_script()
    assert result.returncode == 0, (
        f"Expected exit 0, got {result.returncode}\n"
        f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
    )
    assert "Model sync check passed." in result.stdout


# ---------------------------------------------------------------------------
# Unit-level: individual check functions return no errors on clean repo
# ---------------------------------------------------------------------------


def test_all_sync_points_pass_on_clean_repo():
    """Each check function must find no errors on the current repo."""
    errors = check_model_sync.run_all_checks()
    assert errors == [], f"Unexpected sync errors:\n{chr(10).join(errors)}"


def test_check_scenario_identities_clean():
    errors: list[str] = []
    check_model_sync.check_scenario_identities(errors)
    assert errors == []


def test_check_yaml_profiles_clean():
    errors: list[str] = []
    check_model_sync.check_yaml_profiles(errors)
    assert errors == []


def test_check_dependency_targets_clean():
    errors: list[str] = []
    check_model_sync.check_dependency_targets(errors)
    assert errors == []


def test_check_verification_usages_clean():
    errors: list[str] = []
    check_model_sync.check_verification_usages(errors)
    assert errors == []


# ---------------------------------------------------------------------------
# Sync point 6: requirement-derivation coverage (ontology R003)
# ---------------------------------------------------------------------------

def test_check_requirement_derivation_coverage_clean():
    errors: list[str] = []
    check_model_sync.check_requirement_derivation_coverage(errors)
    assert errors == []


def _sp6_scenario(
    slice_text: str,
    kernel_text: str,
    tmp_path: Path,
):
    """Run sync point 6 against a synthetic kernel + slice; return errors.

    The kernel file provides the R003 origin groundings; the slice is the
    governed requirements slice under test. Model roots are pointed at the
    temporary directory so resolution covers exactly these two files.
    """
    kernel_path = tmp_path / "kernel.sysml"
    kernel_path.write_text(kernel_text, encoding="utf-8")
    slice_path = tmp_path / "slice.sysml"
    slice_path.write_text(slice_text, encoding="utf-8")

    grounding = {
        "Need": (str(kernel_path), "requirement def StakeholderNeedCandidate"),
        "RegulatoryConstraint": (
            str(kernel_path),
            "requirement def RegulatoryConstraintCandidate",
        ),
        "ArchitectureDecisionRecord": (
            str(kernel_path),
            "part def ArchitectureDecisionRecord",
        ),
    }
    exclusion_grounding = {
        "ProblemStatement": (
            str(kernel_path),
            "requirement def ProblemStatement",
        ),
    }
    errors: list[str] = []
    with mock.patch.object(
        check_model_sync, "_REQUIREMENT_SLICES", (slice_path,)
    ), mock.patch.object(
        check_model_sync, "_R003_MODEL_ROOTS", (tmp_path,)
    ), mock.patch.object(
        check_model_sync,
        "_load_r003_origin_groundings",
        return_value=grounding,
    ), mock.patch.object(
        check_model_sync,
        "_load_r003_exclusion_groundings",
        return_value=exclusion_grounding,
    ):
        check_model_sync.check_requirement_derivation_coverage(errors)
    return errors


_SP6_KERNEL = """package K {
  requirement def StakeholderNeedCandidate { doc /* need grounding */ }
  requirement def RegulatoryConstraintCandidate { doc /* regulatory grounding */ }
  part def ArchitectureDecisionRecord { doc /* ADR grounding */ }
  requirement def ProblemStatement { doc /* kernel problem statement grounding */ }
  requirement def ConcreteNeed :> StakeholderNeedCandidate { doc /* specialization */ }
  requirement def ConcreteReg :> RegulatoryConstraintCandidate { doc /* specialization */ }
  part def ConcreteAdr :> ArchitectureDecisionRecord { doc /* specialization */ }
  requirement def FunctionalRequirementCandidate { doc /* requirement base */ }
  part def DeferredProductLineScope { doc /* unrelated base */ }
}
"""


def _sp6_slice(dep_lines: str, extra_usages: str = "") -> str:
    return f"""package S {{
  private import K::*;
  requirement reqDesignInput : FunctionalRequirementCandidate {{
    doc /* design-input requirement under test */
  }}
  requirement needPeer : ConcreteNeed {{ doc /* peer need usage */ }}
  part adrPeer : ConcreteAdr {{ doc /* peer ADR usage */ }}
  requirement regPeer : ConcreteReg {{ doc /* peer regulatory usage */ }}
  part needFoo : DeferredProductLineScope {{ doc /* named need*, NOT a Need */ }}
  /* Peers carry valid derivations so the only variable is the dependency
   * under test. */
  dependency peerNeedDerivation from regPeer to needPeer;
  dependency peerAdrDerivation from regPeer to adrPeer;
  {extra_usages}
  {dep_lines}
}}
"""


def _sp6_flagged(errors: list[str], usage: str) -> bool:
    return any(f"'{usage}'" in error for error in errors)


# ---------------------------------------------------------------------------
# SP6 round-3 adversarial regressions (review findings: bare homonyms,
# nonexistent qualified targets, visibility population, exclusion grounding)
# ---------------------------------------------------------------------------

def test_r003_bare_target_cannot_borrow_out_of_scope_homonym(tmp_path: Path):
    """A bare target resolves only in the slice's own scope: an unrelated
    same-named usage in another package is ambiguous/absent, never borrowed."""
    slice_text = """package Good {
  private import K::*;
  requirement origin : ConcreteNeed { doc /* Need-typed homonym elsewhere */ }
}
package S {
  private import K::*;
  part origin : DeferredProductLineScope { doc /* local unrelated origin */ }
  requirement reqDesignInput : FunctionalRequirementCandidate { doc /* under test */ }
  dependency d1 from reqDesignInput to origin;
}
"""
    errors = _sp6_scenario(slice_text, _SP6_KERNEL, tmp_path)
    # Either flagged (target unresolved) or ambiguous fail-closed — never a
    # silent pass via the invisible Need homonym.
    assert errors, "bare target borrowed an out-of-scope homonym"
    assert "reqDesignInput" in " ".join(errors), errors


def test_r003_nonexistent_qualified_target_fails(tmp_path: Path):
    """Bad::origin must not match BadExtra::origin by string prefix."""
    slice_text = """package BadExtra {
  private import K::*;
  requirement origin : ConcreteNeed { doc /* near-miss namespace */ }
}
package S {
  private import K::*;
  requirement reqDesignInput : FunctionalRequirementCandidate { doc /* under test */ }
  dependency d1 from reqDesignInput to Bad::origin;
}
"""
    errors = _sp6_scenario(slice_text, _SP6_KERNEL, tmp_path)
    assert _sp6_flagged(errors, "reqDesignInput"), errors


def test_r003_private_visibility_requirement_stays_governed(tmp_path: Path):
    """A visibility-modified requirement usage cannot leave the population."""
    slice_text = """package S {
  private import K::*;
  private requirement reqDesignInput : FunctionalRequirementCandidate { doc /* hidden */ }
}
"""
    errors = _sp6_scenario(slice_text, _SP6_KERNEL, tmp_path)
    assert _sp6_flagged(errors, "reqDesignInput"), errors


def test_r003_problem_statement_homonym_not_excluded(tmp_path: Path):
    """A local ProblemStatement-named type does not gain kernel exclusion."""
    slice_text = """package S {
  private import K::*;
  requirement def ProblemStatement :> FunctionalRequirementCandidate { doc /* homonym */ }
  requirement reqDesignInput : ProblemStatement { doc /* no derivation */ }
}
"""
    errors = _sp6_scenario(slice_text, _SP6_KERNEL, tmp_path)
    # The local homonym is ambiguous against the kernel grounding in the
    # shared file scope, so resolution fails closed; the usage must not be
    # silently excluded.
    assert "reqDesignInput" in " ".join(errors) or any(
        "ambiguous" in error for error in errors
    ), errors


def test_r003_kernel_problem_statement_usage_excluded(tmp_path: Path):
    """A usage typed by the kernel ProblemStatement grounding stays excluded."""
    slice_text = """package S {
  private import K::*;
  requirement framingStatement : ProblemStatement { doc /* no derivation needed */ }
}
"""
    errors = _sp6_scenario(slice_text, _SP6_KERNEL, tmp_path)
    assert errors == [], errors


def test_r003_qualified_specialization_parent_accepted(tmp_path: Path):
    """A specialization of K::StakeholderNeedCandidate grounds its usages."""
    slice_text = """package S {
  private import K::*;
  requirement def ActualNeed :> K::StakeholderNeedCandidate { doc /* qualified parent */ }
  requirement origin : ActualNeed { doc /* valid origin usage */ }
  requirement reqDesignInput : FunctionalRequirementCandidate { doc /* under test */ }
  dependency d1 from reqDesignInput to origin;
}
"""
    errors = _sp6_scenario(slice_text, _SP6_KERNEL, tmp_path)
    assert errors == [], errors


def test_r003_requirement_to_need_passes(tmp_path: Path):
    errors = _sp6_scenario(
        _sp6_slice("dependency d1 from reqDesignInput to needPeer;"),
        _SP6_KERNEL,
        tmp_path,
    )
    assert errors == [], errors


def test_r003_requirement_to_regulatory_constraint_passes(tmp_path: Path):
    errors = _sp6_scenario(
        _sp6_slice("dependency d1 from reqDesignInput to regPeer;"),
        _SP6_KERNEL,
        tmp_path,
    )
    assert errors == [], errors


def test_r003_requirement_to_adr_passes(tmp_path: Path):
    errors = _sp6_scenario(
        _sp6_slice("dependency d1 from reqDesignInput to adrPeer;"),
        _SP6_KERNEL,
        tmp_path,
    )
    assert errors == [], errors


def test_r003_specialization_of_grounding_passes(tmp_path: Path):
    """Targets typed by specializations of the groundings also qualify."""
    slice_text = _sp6_slice(
        "dependency d1 from reqDesignInput to regPeer;",
        extra_usages=(
            "part adrSpecialization : ConcreteAdr { doc /* adr sub */ }\n"
            "  dependency d2 from regPeer to adrSpecialization;"
        ),
    )
    errors = _sp6_scenario(slice_text, _SP6_KERNEL, tmp_path)
    assert errors == [], errors


def test_r003_unrelated_target_fails(tmp_path: Path):
    """A derivation to an unrelated element does not satisfy R003."""
    errors = _sp6_scenario(
        _sp6_slice("dependency d1 from reqDesignInput to needFoo;"),
        _SP6_KERNEL,
        tmp_path,
    )
    assert _sp6_flagged(errors, "reqDesignInput"), errors


def test_r003_need_named_target_with_invalid_type_fails(tmp_path: Path):
    """A target named need* but not typed as Need is rejected (no prefixes)."""
    errors = _sp6_scenario(
        _sp6_slice(
            "dependency d1 from reqDesignInput to needFoo;",
            extra_usages=(
                "part needValidLooking : DeferredProductLineScope "
                "{ doc /* not a Need */ }"
            ),
        ),
        _SP6_KERNEL,
        tmp_path,
    )
    assert _sp6_flagged(errors, "reqDesignInput"), errors


def test_r003_deleted_sole_trace_fails(tmp_path: Path):
    """Deleting the only valid derivation fails the gate."""
    errors = _sp6_scenario(
        _sp6_slice("dependency d1 from reqDesignInput to adrPeerMissing;"),
        _SP6_KERNEL,
        tmp_path,
    )
    assert _sp6_flagged(errors, "reqDesignInput"), errors


def test_r003_retargeted_sole_trace_to_invalid_type_fails(tmp_path: Path):
    """Retargeting the only valid derivation to an invalid type fails."""
    # One valid trace deleted, replaced by a trace to an unrelated target.
    errors = _sp6_scenario(
        _sp6_slice(
            "dependency d1 from reqDesignInput to needFoo;\n"
            "  dependency d2 from needPeer to adrPeer;"
        ),
        _SP6_KERNEL,
        tmp_path,
    )
    assert _sp6_flagged(errors, "reqDesignInput"), errors


def test_r003_existing_aebs_model_passes_unchanged():
    """The committed AEBS/middleware slices satisfy the full R003 contract."""
    errors: list[str] = []
    check_model_sync.check_requirement_derivation_coverage(errors)
    assert errors == [], errors


def test_need_and_problem_statement_usages_are_out_of_scope(tmp_path: Path):
    """Stakeholder-need usages (typed by Need-grounding specializations) and
    the problem statement are not design-input requirements and must not
    require outgoing derivation links."""
    slice_text = """package S {
  private import K::*;
  requirement needSomething : ConcreteNeed {
    doc /* need usage without derivation; excluded semantically */
  }
  requirement framingStatement : ProblemStatement {
    doc /* problem statement without derivation; excluded */
  }
}
"""
    errors = _sp6_scenario(slice_text, _SP6_KERNEL, tmp_path)
    assert errors == [], errors




# ---------------------------------------------------------------------------
# SP6 adversarial: qualified identity, population integrity, semantic
# exclusions (PR #220 review findings R220-1/2/3)
# ---------------------------------------------------------------------------

_SP6_KERNEL_TWO_SCOPES = """package K {
  requirement def StakeholderNeedCandidate { doc /* need grounding */ }
  requirement def RegulatoryConstraintCandidate { doc /* regulatory grounding */ }
  part def ArchitectureDecisionRecord { doc /* ADR grounding */ }
  requirement def ConcreteNeed :> StakeholderNeedCandidate { doc /* specialization */ }
  requirement def ConcreteReg :> RegulatoryConstraintCandidate { doc /* specialization */ }
  part def ConcreteAdr :> ArchitectureDecisionRecord { doc /* specialization */ }
  requirement def FunctionalRequirementCandidate { doc /* requirement base */ }
  part def DeferredProductLineScope { doc /* unrelated base */ }
  requirement def ProblemStatement { doc /* kernel problem statement */ }
}
package Good {
  private import K::*;
  requirement origin : ConcreteNeed { doc /* the VALID Need homonym */ }
}
package Bad {
  private import K::*;
  part origin : DeferredProductLineScope { doc /* the INVALID homonym */ }
}
"""


def test_r003_qualified_invalid_target_does_not_borrow_homonym(tmp_path: Path):
    """Bad::origin (unrelated part) must not borrow Good::origin's Need type."""
    slice_text = """package S {
  private import K::*;
  requirement reqDesignInput : FunctionalRequirementCandidate { doc /* under test */ }
  dependency d1 from reqDesignInput to Bad::origin;
}
"""
    errors = _sp6_scenario(slice_text, _SP6_KERNEL_TWO_SCOPES, tmp_path)
    assert _sp6_flagged(errors, "reqDesignInput"), errors


_SP6_ORIGIN_PACKAGE = """package Good {
  private import K::*;
  requirement origin : ConcreteNeed { doc /* a valid Need origin */ }
}
"""
_SP6_SLICE_TO_GOOD_ORIGIN = """package S {
  private import K::*;
  requirement reqDesignInput : FunctionalRequirementCandidate { doc /* under test */ }
  dependency d1 from reqDesignInput to Good::origin;
}
"""


@pytest.mark.parametrize("location, resolves", [("origin.sysml", True), ("fixtures/origin.sysml", False)])
def test_r003_never_resolves_an_origin_declared_in_a_fixture(tmp_path: Path, location: str, resolves: bool):
    """The synthetic fixtures of the model roots (the invalid configuration and the
    parity probes) are no production model files: a derivation to an origin only a
    fixture declares stays unresolved, while the same origin in a model file passes."""
    origin = tmp_path / location
    origin.parent.mkdir(parents=True, exist_ok=True)
    origin.write_text(_SP6_ORIGIN_PACKAGE, encoding="utf-8")
    errors = _sp6_scenario(_SP6_SLICE_TO_GOOD_ORIGIN, _SP6_KERNEL, tmp_path)
    assert (errors == []) is resolves, errors
    assert _sp6_flagged(errors, "reqDesignInput") is not resolves, errors


def test_r003_qualified_valid_adr_target_passes(tmp_path: Path):
    """A qualified valid origin usage (K::ArchitectureDecisionRecord typed)
    satisfies R003 — the reverse failure of the homonym case."""
    slice_text = """package S {
  private import K::*;
  requirement reqDesignInput : FunctionalRequirementCandidate { doc /* under test */ }
  part adrOrigin : ArchitectureDecisionRecord { doc /* valid origin usage */ }
  dependency d1 from reqDesignInput to adrOrigin;
}
"""
    errors = _sp6_scenario(slice_text, _SP6_KERNEL_TWO_SCOPES, tmp_path)
    assert errors == [], errors


def test_r003_qualified_type_requirement_stays_governed(tmp_path: Path):
    """A requirement with a qualified type and no derivation must FAIL — the
    qualified form may not silently leave the governed population."""
    slice_text = """package S {
  private import K::*;
  requirement reqDesignInput : K::FunctionalRequirementCandidate { doc /* qualified type */ }
}
"""
    errors = _sp6_scenario(slice_text, _SP6_KERNEL_TWO_SCOPES, tmp_path)
    assert _sp6_flagged(errors, "reqDesignInput"), errors


def test_r003_semicolon_form_requirement_stays_governed(tmp_path: Path):
    """A semicolon-terminated requirement usage stays governed."""
    slice_text = """package S {
  private import K::*;
  requirement reqDesignInput : FunctionalRequirementCandidate;
}
"""
    errors = _sp6_scenario(slice_text, _SP6_KERNEL_TWO_SCOPES, tmp_path)
    assert _sp6_flagged(errors, "reqDesignInput"), errors


def test_r003_short_named_requirement_stays_governed_and_derives_from_short_named_need(tmp_path: Path):
    """Short-named SysML v2 requirements (requirement <'ID'> name : Type) must be
    checked by SP6, failing when un-derived and passing when linked to a short-named need."""
    unlinked = """package S {
  private import K::*;
  requirement <'REQ-SHORT-01'> reqShortNamed : FunctionalRequirementCandidate { doc /* missing link */ }
}
"""
    errors = _sp6_scenario(unlinked, _SP6_KERNEL_TWO_SCOPES, tmp_path)
    assert _sp6_flagged(errors, "reqShortNamed"), errors

    linked = """package S {
  private import K::*;
  requirement <'NEED-SHORT-01'> needShortNamed : StakeholderNeedCandidate { doc /* origin need */ }
  requirement <'REQ-SHORT-01'> reqShortNamed : FunctionalRequirementCandidate { doc /* derived */ }
  connection reqShortNamedDerived : DerivesFromNeed
    connect needShortNamed to reqShortNamed;
}
"""
    assert _sp6_scenario(linked, _SP6_KERNEL_TWO_SCOPES, tmp_path) == []


def test_r003_unrelated_problem_statement_suffix_not_excluded(tmp_path: Path):
    """FakeProblemStatement specializes a design-input requirement, not the
    kernel ProblemStatement; the suffix alone must NOT exclude it."""
    kernel_text = _SP6_KERNEL_TWO_SCOPES + """package Impostor {
  private import K::*;
  requirement def FakeProblemStatement :> FunctionalRequirementCandidate { doc /* suffix trick */ }
}
"""
    slice_text = """package S {
  private import K::*;
  private import Impostor::*;
  requirement reqDesignInput : FakeProblemStatement { doc /* no derivation */ }
}
"""
    errors = _sp6_scenario(slice_text, kernel_text, tmp_path)
    assert _sp6_flagged(errors, "reqDesignInput"), errors


def test_r003_true_problem_statement_specialization_excluded(tmp_path: Path):
    """A usage typed by a true ProblemStatement specialization is framing
    vocabulary and stays out of the design-input population."""
    kernel_text = _SP6_KERNEL_TWO_SCOPES + """package Framing {
  private import K::*;
  requirement def ReviewFramingStatement :> ProblemStatement { doc /* true specialization */ }
}
"""
    slice_text = """package S {
  private import K::*;
  private import Framing::*;
  requirement framingStatement : ReviewFramingStatement { doc /* no derivation needed */ }
}
"""
    errors = _sp6_scenario(slice_text, kernel_text, tmp_path)
    assert errors == [], errors


# ---------------------------------------------------------------------------
# Deliberate breakage: scenario identity is detected
# ---------------------------------------------------------------------------


def test_broken_scenario_identity_detected():
    """Adding a bogus enum member to a SysML ScenarioIdentity must be caught."""
    sysml_file = MODEL_DIR / "aebs_override_verification.sysml"
    original = sysml_file.read_text(encoding="utf-8")

    # Inject a bogus member right after the opening brace of the enum.
    broken = original.replace(
        "enum def OverrideScenarioIdentity {",
        "enum def OverrideScenarioIdentity {\n    bogusNonExistentScenario;",
        1,
    )
    assert broken != original, "test setup: replacement did not alter the file"

    errors: list[str] = []
    with mock.patch.object(check_model_sync, "_read", side_effect=lambda p: broken if p == sysml_file else _read_original(p)):
        check_model_sync.check_scenario_identities(errors)

    assert errors, "Expected at least one error for broken scenario identity"
    assert any("SP1" in e for e in errors)


def _read_original(path: Path) -> str:
    """Helper: read the real file content from disk."""
    return path.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Deliberate breakage: dependency target is detected
# ---------------------------------------------------------------------------


def test_broken_dependency_target_detected():
    """A dependency pointing to a non-existent requirement must be caught."""
    sysml_file = MODEL_DIR / "aebs_override_verification.sysml"
    original = sysml_file.read_text(encoding="utf-8")

    # Replace the existing dependency target with a bogus one.
    broken = original.replace(
        "to reqAllowDriverOverride;",
        "to reqNonExistentBogusRequirement;",
        1,
    )
    assert broken != original, "test setup: replacement did not alter the file"

    errors: list[str] = []
    with mock.patch.object(check_model_sync, "_read", side_effect=lambda p: broken if p == sysml_file else _read_original(p)):
        check_model_sync.check_dependency_targets(errors)

    assert errors, "Expected at least one error for broken dependency target"
    assert any("reqNonExistentBogusRequirement" in e for e in errors)


# ---------------------------------------------------------------------------
# Helper function unit tests
# ---------------------------------------------------------------------------


def test_camel_to_snake():
    assert check_model_sync._camel_to_snake("freshFalseControl") == "fresh_false_control"
    assert check_model_sync._camel_to_snake("clearPath") == "clear_path"
    assert check_model_sync._camel_to_snake("staleInput") == "stale_input"
    assert check_model_sync._camel_to_snake("futureStampedOverride") == "future_stamped_override"


def test_names_correspond_exact():
    assert check_model_sync._names_correspond("stale_input", "stale_input")


def test_names_correspond_prefix():
    assert check_model_sync._names_correspond("stale_override", "stale")
    assert check_model_sync._names_correspond("stale", "stale_override")


def test_names_correspond_shared_first_word():
    assert check_model_sync._names_correspond(
        "fresh_true_override", "fresh_true_conscious_override"
    )


def test_names_correspond_no_match():
    assert not check_model_sync._names_correspond("bicycle", "pedestrian")
    assert not check_model_sync._names_correspond("stale_input", "malformed")


def test_check_member_correspondence_exact():
    assert check_model_sync._check_member_correspondence(
        ["a", "b"], ["a", "b"]
    ) is None


def test_check_member_correspondence_count_mismatch():
    result = check_model_sync._check_member_correspondence(["a", "b"], ["a"])
    assert result is not None
    assert "count" in result


def test_check_member_correspondence_no_match():
    result = check_model_sync._check_member_correspondence(
        ["apple", "banana"], ["cherry", "date"]
    )
    assert result is not None
    assert "apple" in result


# ---------------------------------------------------------------------------
# ADR 0028: sync point 6 reads the R003 groundings from the model-built contract
# ---------------------------------------------------------------------------

_REQ_KERNEL = "textual-notation-of-model/packages/methods/de4sdv/de4sdv_requirements_kernel.sysml"
_GOV_KERNEL = "textual-notation-of-model/packages/methods/de4sdv/de4sdv_increment_governance.sysml"


def test_r003_groundings_come_from_the_model_contract():
    origins = check_model_sync._load_r003_origin_groundings()
    exclusions = check_model_sync._load_r003_exclusion_groundings()
    assert origins == {
        "Need": (_REQ_KERNEL, "requirement def StakeholderNeedCandidate"),
        "RegulatoryConstraint": (_REQ_KERNEL, "requirement def RegulatoryConstraintCandidate"),
        "ArchitectureDecisionRecord": (_GOV_KERNEL, "item def ArchitectureDecisionRecord"),
    }
    assert exclusions == {"ProblemStatement": (_REQ_KERNEL, "requirement def ProblemStatement")}


def test_sync_point_6_does_not_read_the_authored_ontology():
    """SP6 reads the model-built kernel contract; the authored ontology and
    retired de4sdv_ontology_validation_rules.sysml stub file are both gone."""
    errors: list[str] = []
    check_model_sync.check_requirement_derivation_coverage(errors)
    assert errors == []
    source = Path(check_model_sync.__file__).read_text(encoding="utf-8")
    assert not hasattr(check_model_sync, "ONTOLOGY_YAML")
    assert "de4sdv-basic-ontology" not in source
    assert "de4sdv_ontology_validation_rules.sysml" not in source


def _tampered_contract(mutate):
    from types import SimpleNamespace
    from de4sdv.semantic.model_contract import build_model_contract

    real = build_model_contract(ROOT)
    mappings = dict(real.class_mappings)
    mutate(mappings)
    return SimpleNamespace(class_mappings=mappings)


@pytest.mark.parametrize(
    "mutate, needle",
    [
        (lambda m: m.pop("Need"), "origin groundings"),
        (
            lambda m: m.__setitem__(
                "RegulatoryConstraint",
                type(m["RegulatoryConstraint"])(_REQ_KERNEL, "action def RegulatoryConstraintCandidate"),
            ),
            None,
        ),
        (lambda m: m.pop("ProblemStatement"), "exclusion groundings"),
        (lambda m: m.__setitem__("Need", object()), "file-mapped kernel pin"),
        (
            lambda m: m.__setitem__(
                "ArchitectureDecisionRecord",
                type(m["ArchitectureDecisionRecord"])("/abs/de4sdv_increment_governance.sysml", "item def ArchitectureDecisionRecord"),
            ),
            "repository-relative",
        ),
    ],
)
def test_r003_contract_grounding_drift_fails_closed(mutate, needle):
    """Any drift in the model-built R003 contract pins is an [SP6] error, never a pass."""
    fake = _tampered_contract(mutate)
    errors: list[str] = []
    with mock.patch("de4sdv.semantic.model_contract.build_model_contract", return_value=fake):
        check_model_sync.check_requirement_derivation_coverage(errors)
    assert errors, "contract grounding drift must fail closed"
    assert all(error.startswith("[SP6]") for error in errors), errors
    if needle:
        assert any(needle in error for error in errors), errors


def test_sp3_short_named_requirements_include_product_and_assurance_targets():
    sample = """
      requirement <'REQ-X-1'>reqFirst : FunctionalRequirementCandidate {}
      requirement <'N-X-2'> needSecond : StakeholderNeedCandidate {}
      requirement reqPlain : RequirementCandidate {}
      // requirement <'N-X-3'> needComment : StakeholderNeedCandidate {}
    """
    assert check_model_sync._extract_requirement_names(sample) == {"reqFirst", "needSecond", "reqPlain"}
    for path, target in ((MODEL_DIR.parent / "adas-ad/aebs_needs_requirements.sysml", "reqCommandEmergencyBraking"),
                         (MODEL_DIR / "aebs_assurance_needs_requirements.sysml", "needVisibleRegulatoryAssumptions")):
        assert path in check_model_sync._REQUIREMENT_SLICES
        original_read = check_model_sync._read

        def without_target(source):
            value = original_read(source)
            return value.replace(target, "removedUsage") if source == path else value

        with mock.patch.object(check_model_sync, "_read", side_effect=without_target):
            errors = []
            check_model_sync.check_dependency_targets(errors)
        assert errors and all("[SP3]" in error and target in error for error in errors), errors
