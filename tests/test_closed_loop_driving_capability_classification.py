"""Content pins for the closed-loop driving capability classification (phase 3), not semantic validation."""

from pathlib import Path
import re

from sysml_shapes import braced_body, strip_comments

ROOT = Path(__file__).resolve().parents[1]
DRIVING = ROOT / "textual-notation-of-model/packages/features/driving"
FRAMING = DRIVING / "closed_loop_driving_framing.sysml"
ADAS = ROOT / "textual-notation-of-model/packages/shared-assets/adas-ad"
MODEL = ADAS / "closed_loop_driving_capability_classification.sysml"
SCOPE = ROOT / "model-based-product-line-engineering/scoping/de4sdv_aebs_product_line_scope.sysml"
PACKAGE = "DE4SDV_ClosedLoopDrivingCapabilityClassification"
CANDIDATE = "autoE2EDrivingStack"
GAP = "DE4SDV_ClosedLoopDrivingFraming::gapProductLineAdmission"
DEFERRED_DRIVING_STACK = "DE4SDV_AEBSProductLineScope::deferredVariabilitySet::drivingStackVariability"

#: The product-line characteristic kinds of the method kernel. Phase 3 records the feature-model delta
#: only: a common capability is never a record. AutoE2E is a candidate, not an admitted member.
CHARACTERISTIC_KINDS = (
    "ProductLineCharacteristic", "ProductLineFeatureCandidate", "DeferredProductLineScope",
    "CommonProductLineCapability",
)


def _raw() -> str:
    assert MODEL.is_file(), "phase 3 of INC-DRIVING-001 needs a capability classification model"
    return MODEL.read_text(encoding="utf-8")


def _code() -> str:
    return strip_comments(_raw())


def _doc(raw: str, declaration: str) -> str:
    return " ".join(re.sub(r"(?m)^\s*\*\s?", "", braced_body(raw, declaration)).split())


def test_the_classification_records_exactly_the_autoe2e_feature_candidate():
    code = _code()
    assert re.search(rf"\bpackage\s+{PACKAGE}\s*\{{", code)
    kinds = "|".join(CHARACTERISTIC_KINDS)
    characteristics = re.findall(rf"\bpart\s+(\w+)\s*:\s*({kinds})\b", code)
    assert characteristics == [(CANDIDATE, "ProductLineFeatureCandidate")]
    assert "CommonProductLineCapability" not in code, "core elements are common by default and get no record"


def test_the_candidate_needs_cameras_and_leaves_lidar_open():
    doc = _doc(_raw(), f"part {CANDIDATE} : ProductLineFeatureCandidate")
    assert "AutoE2E" in doc and "requires Linux on the main side" in doc
    assert "takes no LiDAR input" in doc
    assert "requires the camera feature" in doc
    assert "leaves LiDAR selectable" in doc
    # Review of 2026-11-02: AutoE2E also needs its ego-motion history. It gets no constraint
    # because the motion sensors are common content with no feature; the doc must say so.
    assert "ego-motion history" in doc
    assert "Ego motion needs no constraint" in doc and "common content" in doc
    assert "The feature model derives the adapter for AutoE2E and Eclipse S-CORE." in doc
    assert "The reference configuration is valid but not admitted." in doc
    assert "The scope defers the driving stack choice. The configuration omits the required Autoware and LiDAR." in doc


def test_the_candidate_traces_to_the_deferred_driving_stack_variability_and_the_admission_gap():
    code = _code()
    traces = re.findall(r"\bdependency\s+(\w+)\s+from\s+(\S+)\s+to\s+([^;]+?)\s*;", code)
    assert sorted(traces) == sorted([
        ("autoE2ECandidateOfDeferredDrivingStackVariability", CANDIDATE, DEFERRED_DRIVING_STACK),
        ("autoE2ECandidateAnswersProductLineAdmissionGap", CANDIDATE, GAP),
    ])
    scope = strip_comments(SCOPE.read_text(encoding="utf-8"))
    assert re.search(r"\bpart\s+deferredVariabilitySet\s*:\s*DeferredVariabilitySet\s*;", scope)
    deferred = braced_body(scope, "part def DeferredVariabilitySet")
    assert re.search(r"\bpart\s+drivingStackVariability\s*:\s*DeferredCurrentScopeVariability\s*;", deferred)
    assert re.search(r"\bitem\s+gapProductLineAdmission\s*:\s*IncrementGap\b",
                     strip_comments(FRAMING.read_text(encoding="utf-8")))


def test_the_owner_scope_decisions_the_gap_asks_for_are_recorded_against_it():
    # gapProductLineAdmission asks phase 3 to identify the owner scope decisions; a comment about the
    # gap records them for the member decision without rewriting the accepted phase 0 text.
    match = re.search(rf"\bcomment\s+\w+\s+about\s+{re.escape(GAP)}\s*/\*(.*?)\*/", _raw(), re.S)
    assert match, "a comment about the admission gap must state the identified owner scope decisions"
    text = " ".join(re.sub(r"(?m)^\s*\*\s?", "", match.group(1)).split())
    for decision in ("Autoware", "LiDAR", "Vehicle-Target AEBS", "Eclipse S-CORE", "ADR 0014"):
        assert decision in text, decision
    assert "ADR 0023 added S-CORE Integrated for Autoware." in text
    assert "That decision did not admit AutoE2E." in text
    assert "Autoware as the driving application and LiDAR would cease to be common" in text
    assert "The application choice does not rule out Autoware and ROS 2 for emergency braking." in text
    assert "Vehicle-Target AEBS and the independence of the protected emergency command path stay common." in text
    assert "reference-only today" not in text


def test_guide_distinguishes_the_integration_mode_from_admission():
    guide = (ROOT / "docs/guides/closed-loop-driving-increment.md").read_text(encoding="utf-8")
    section = " ".join(guide.split("## Capability classification (Phase 3)")[1].split("\n## ")[0].split())
    assert "#closedloopdrivingclassificationview)" in section
    assert f"[SysML classification](../../{MODEL.relative_to(ROOT).as_posix()})" in section
    assert "The AutoE2E reference configuration is valid but not admitted." in section
    assert "Eclipse S-CORE still has to be admitted" not in section


def test_a_view_frames_the_classification_concern_and_exposes_the_candidate():
    code = _code()
    concerns = re.findall(r"\bconcern\s+(\w+)\s*:\s*ProductLineCapabilityClassificationConcern\b", code)
    assert len(concerns) == 1
    concern = braced_body(code, f"concern {concerns[0]} : ProductLineCapabilityClassificationConcern")
    assert re.search(r"\bsubject\s*;", concern)
    assert set(re.findall(r"\bstakeholder\s+\w+\s*:\s*(\w+)\s*;", concern)) == {"ProductLineEngineer", "SystemsEngineer"}
    views = re.findall(r"\bview\s+(\w+)\s*:\s*TVD::TableView\b", code)
    assert len(views) == 1
    view = braced_body(code, f"view {views[0]} : TVD::TableView")
    assert re.search(rf"\bviewpoint\s+\w+\s*:\s*ProductLineClassificationViewpoint\s*\{{\s*frame\s+{concerns[0]}\s*;", view)
    assert re.findall(r"\bexpose\s+([^;]+);", view) == [CANDIDATE]


def test_the_charter_names_the_classification_package():
    charter = braced_body(strip_comments(FRAMING.read_text(encoding="utf-8")),
                          "item closedLoopDrivingCharter : IncrementCharter")
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter, re.S)
    assert artifacts and PACKAGE in re.findall(r'"([^"]+)"', artifacts.group(1)), \
        "the charter's expected artifacts must name the package that now holds phase 3 content"
