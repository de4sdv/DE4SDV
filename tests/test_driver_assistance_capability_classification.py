"""Content pins for the driver-assistance capability classification (phase 3), not semantic validation."""

from pathlib import Path
import re

from driving_sources import ASSISTANCE_FRAMING as FRAMING, original_assistance_framing
from sysml_shapes import braced_body, strip_comments

ROOT = Path(__file__).resolve().parents[1]
DRIVING = ROOT / "textual-notation-of-model/packages/features/driving"
ADAS = ROOT / "textual-notation-of-model/packages/shared-assets/adas-ad"
MODEL = ADAS / "driver_assistance_capability_classification.sysml"
SCOPE = ROOT / "model-based-product-line-engineering/scoping/de4sdv_aebs_product_line_scope.sysml"
PACKAGE = "DE4SDV_DriverAssistanceCapabilityClassification"
CANDIDATE = "visionPilotDrivingStack"
ADMISSION_GAP = "DE4SDV_DriverAssistanceFraming::gapCandidateAdmission"
HMI_GAP = "DE4SDV_DriverAssistanceFraming::gapDriverHmiInProductLine"
DEFERRED_DRIVING_STACK = "DE4SDV_AEBSProductLineScope::deferredVariabilitySet::drivingStackVariability"
GUIDE = ROOT / "docs/guides/driver-assistance-increment.md"

#: The product-line characteristic kinds of the method kernel. Phase 3 records the feature-model delta
#: only (increment-workflow rule 10): a common capability is never a record, and this increment adds
#: exactly one feature candidate, VisionPilot as the vehicle application of a further member.
CHARACTERISTIC_KINDS = (
    "ProductLineCharacteristic", "ProductLineFeatureCandidate", "DeferredProductLineScope",
    "CommonProductLineCapability",
)


def _raw() -> str:
    assert MODEL.is_file(), "phase 3 of INC-DRIVING-002 needs a capability classification model"
    return MODEL.read_text(encoding="utf-8")


def _code() -> str:
    return strip_comments(_raw())


def _flat(text: str) -> str:
    return " ".join(re.sub(r"(?m)^\s*\*\s?", "", text).split())


def _doc(raw: str, declaration: str) -> str:
    return _flat(braced_body(raw, declaration))


def _comment(about: str) -> str:
    match = re.search(rf"\bcomment\s+\w+\s+about\s+{re.escape(about)}\s*/\*(.*?)\*/", _raw(), re.S)
    assert match, f"a comment about {about} must record what phase 3 identified"
    return _flat(match.group(1))


def _item(text: str, marker: str) -> str:
    items = [item for item in text.split(" - ") if marker in item]
    assert len(items) == 1, f"one item of the comment names {marker}"
    return items[0].strip()


def _dependencies(code: str) -> list[tuple[str, str, str]]:
    return re.findall(r"\bdependency\s+(\w+)\s+from\s+(\S+)\s+to\s+([^;]+?)\s*;", code)


def test_the_classification_records_exactly_the_visionpilot_feature_candidate():
    code = _code()
    assert re.search(rf"\bpackage\s+{PACKAGE}\s*\{{", code)
    kinds = "|".join(CHARACTERISTIC_KINDS)
    characteristics = re.findall(rf"\bpart\s+(\w+)\s*:\s*({kinds})\b", code)
    assert characteristics == [(CANDIDATE, "ProductLineFeatureCandidate")]
    assert "CommonProductLineCapability" not in code, "core elements are common by default and get no record"
    assert "DeferredProductLineScope" not in code, "this increment defers no scope of its own"
    assert len(re.findall(r"\bpart\s+\w+\s*:", code)) == 1, "the candidate is the only part of the slice"


def test_the_candidate_states_what_it_distinguishes_reads_and_writes():
    doc = _doc(_raw(), f"part {CANDIDATE} : ProductLineFeatureCandidate")
    assert "VisionPilot" in doc
    assert "distinguishes the camera-only driver-assistance candidate from the Autoware members and from the " \
           "AutoE2E candidate" in doc
    assert "one front-camera image and the vehicle speed" in doc
    assert "At the pinned upstream revision, the ROS 2 build writes steering and acceleration." in doc
    assert "The DE4SDV build adds an S-CORE interface." in doc


def test_the_candidate_needs_the_camera_and_linux_and_leaves_lidar_selectable():
    doc = _doc(_raw(), f"part {CANDIDATE} : ProductLineFeatureCandidate")
    assert "The feature model requires the camera and leaves LiDAR and radar selectable." in doc
    assert "The feature model also requires Linux on the main side" in doc
    assert "its live camera source uses V4L2, a Linux interface." in doc
    assert "ROS 2 is a build option, which its upstream simulator path uses." in doc
    for wrong in ("requires LiDAR", "requires the LiDAR", "LiDAR is required", "requires ROS 2", "needs neither ROS 2",
                  "build option only"):
        assert wrong not in doc, wrong


def test_the_adapter_and_selected_functions_do_not_imply_admission_or_coverage():
    doc = _doc(_raw(), f"part {CANDIDATE} : ProductLineFeatureCandidate")
    assert "The feature model derives the adapter for VisionPilot and Eclipse S-CORE." in doc
    assert "speed-following and a lane-keeping function" in doc
    assert "The reference configuration selects adaptive cruise control and lane-keep assist." in doc
    assert "Both lie outside the governed scope." in doc
    assert "The scope defers the driving stack choice. The configuration omits the required Autoware and LiDAR." in doc
    assert "The driver-assistance cases judge neither function." in doc
    assert "VisionPilot raises lane-departure warnings as well, which no case judges either." in doc
    assert ("Its documentation also describes a lane-departure avoidance, an intelligent speed assistance, and a "
            "hands-free highway mode. All three come with the application, and no case judges them either.") in doc
    assert "Acceptance waits for the member decision." in doc
    assert "The reference configuration is valid but not admitted." in doc


def test_the_candidate_traces_to_the_deferred_driving_stack_variability_and_the_admission_gap():
    dependencies = _dependencies(_code())
    assert sorted(dependencies) == sorted([
        ("visionPilotCandidateOfDeferredDrivingStackVariability", CANDIDATE, DEFERRED_DRIVING_STACK),
        ("visionPilotCandidateAnswersCandidateAdmissionGap", CANDIDATE, ADMISSION_GAP),
    ]), "two dependencies, each from the candidate, each to an element that the model holds"
    scope = strip_comments(SCOPE.read_text(encoding="utf-8"))
    assert re.search(r"\bpackage\s+DE4SDV_AEBSProductLineScope\s*\{", scope)
    assert re.search(r"\bpart\s+deferredVariabilitySet\s*:\s*DeferredVariabilitySet\s*;", scope)
    deferred = braced_body(scope, "part def DeferredVariabilitySet")
    assert re.search(r"\bpart\s+drivingStackVariability\s*:\s*DeferredCurrentScopeVariability\s*;", deferred)
    framing = strip_comments(FRAMING.read_text(encoding="utf-8"))
    assert re.search(r"\bpackage\s+DE4SDV_DriverAssistanceFraming\s*\{", framing)
    for gap in ("gapCandidateAdmission", "gapDriverHmiInProductLine", "gapNoSeparateEmergencyFunction"):
        assert re.search(rf"\bitem\s+{gap}\s*:\s*IncrementGap\b", framing), gap


def test_no_dependency_points_to_an_element_the_model_does_not_hold():
    # Neither the integration mode nor the common display replaces the candidate's two trace targets.
    for _name, _source, target in _dependencies(_code()):
        assert target in (DEFERRED_DRIVING_STACK, ADMISSION_GAP), target


def test_the_scope_decisions_the_admission_gap_asks_for_are_named_against_it():
    text = _comment(ADMISSION_GAP)
    for phrase in ("This classification admits nothing", "ADR 0014", "a new planned member",
                   "Autoware as the driving application and LiDAR would cease to be common",
                   "driving-stack and sensing variability leave deferral", "AutoE2E",
                   "Vehicle-Target AEBS and the independence of the protected emergency command path stay common.",
                   "ADR 0023 decision 5 keeps them common to the three members it accepts",
                   "gapNoSeparateEmergencyFunction"):
        assert phrase in text, phrase
    for wrong in ("stay common;", "become variable", "makes them variable", "needs no new one", "needs neither ROS 2",
                  "three accepted members"):
        assert wrong not in text, wrong
    runtime = _item(text, "Linux and ROS 2 runtime of Autoware")
    assert "the candidate runs on Linux and does not use the Autoware runtime" in runtime
    assert "ROS 2 is a build option of the candidate, which its upstream simulator path uses" in runtime, \
        "the upstream simulator path runs over ROS 2, so the slice does not say the candidate needs none"
    assert "At the pinned revision only that build carries steering and acceleration to a vehicle: its CAN " \
        "interface is a placeholder." in runtime
    assert "Linux remains necessary." in runtime
    assert "The scope decision must retain, narrow or reclassify the common Autoware runtime." in runtime
    assert "Whether the vehicle needs Autoware and ROS 2 for emergency braking is open." in runtime
    assert re.search(r"\bis open\.$", runtime), "the emergency-braking runtime is open"
    assert "The candidate has no independent protected emergency command path." in text
    integration = _item(text, "The integration mode")
    for phrase in ("The VisionPilot reference configuration is valid but not admitted.",
                   "ADR 0023 added S-CORE Integrated for Autoware.",
                   "adaptive cruise control and lane-keep assist lie outside the governed scope",
                   "read by intersection (ADR 0023 decision 4)",
                   "Each integration-mode alternative characterizes exactly one planned member (ADR 0023 decision 2)"):
        assert phrase in integration, phrase
    for obsolete in ("no configuration", "reference-only today", "once its scope pull request takes effect"):
        assert obsolete not in integration
    assert re.search(r"\bis open\.$", integration), \
        "whether the candidate shares the S-CORE-integrated alternative or needs its own is stated as open"


def test_the_display_and_the_sound_are_classified_against_the_hmi_gap():
    text = _comment(HMI_GAP)
    display = _item(text, "The display:")
    for phrase in ("The display: no feature candidate.",
                   "ADR 0026, accepted, gives every member a display, so it tells no member apart.",
                   "The feature model already holds it as hmiDisplay, optional only so that configurations which are "
                   "not members can leave it out (ADR 0026 decision 6).",
                   "The governed scope includes driverHMIDisplay as common content.",
                   "The application's own visualization is not the member's display."):
        assert phrase in display, phrase
    for wrong in ("Under neither reading", "on the model as it stands", "requires the AAOS SDV guest"):
        assert wrong not in display, f"the display is stated once, by layer, not as two readings: {wrong}"
    assert "no member differs by one, so the sound is no feature candidate" in text
    sound = _item(text, "The sound:")
    assert re.search(r"Whether the acoustic warning becomes common content of the driver warning is open\b",
                     sound), "the sound's place in the common content is stated as open"


def test_the_header_gives_each_unrecorded_item_its_reason():
    header = _flat(_raw().split("package ", 1)[0])
    for phrase in ("VisionPilot", "common by default and get no record",
                   "Camera-only sensing adds no record: the feature model already makes LiDAR optional.",
                   "display", "sound",
                   "The speed-following and lane-keeping functions get none: the feature model already holds them as "
                   "the optional features adaptiveCruiseControl and laneKeepAssist",
                   "The lane-departure warning and avoidance, the intelligent speed assistance and the hands-free "
                   "mode get none: they come with the application, and no driver-assistance case judges them.",
                   "Eclipse S-CORE gets none: the feature model already holds it as a middleware alternative",
                   "The middleware adapter gets none: it is a derived realization"):
        assert phrase in header, phrase


def test_a_view_frames_the_classification_concern_and_exposes_only_the_candidate():
    code = _code()
    concerns = re.findall(r"\bconcern\s+(\w+)\s*:\s*ProductLineCapabilityClassificationConcern\b", code)
    assert concerns == ["driverAssistanceClassificationConcern"]
    concern = braced_body(code, f"concern {concerns[0]} : ProductLineCapabilityClassificationConcern")
    assert re.search(r"\bsubject\s*;", concern)
    assert set(re.findall(r"\bstakeholder\s+\w+\s*:\s*(\w+)\s*;", concern)) == {"ProductLineEngineer", "SystemsEngineer"}
    views = re.findall(r"\bview\s+(\w+)\s*:\s*TVD::TableView\b", code)
    assert views == ["driverAssistanceClassificationView"]
    view = braced_body(code, f"view {views[0]} : TVD::TableView")
    assert re.search(rf"\bviewpoint\s+\w+\s*:\s*ProductLineClassificationViewpoint\s*\{{\s*frame\s+{concerns[0]}\s*;",
                     view)
    assert re.findall(r"\bexpose\s+([^;]+);", code) == [CANDIDATE]
    assert re.search(r"\bfilter\s+@\s*SysML::PartUsage\s*;", view)
    assert re.search(r"\battribute\s*:>>\s*includeReferenceElements\s*=\s*true\s*;", view), \
        "the table includes the candidate's reference elements, as the other table views of the increments do"
    assert re.findall(r"\bview\s+(\w+)\s*:>\s*columnViews\b", view) == ["ID", "Classification", "Rationale"]


def test_the_original_charter_names_the_classification_package():
    charter = braced_body(strip_comments(original_assistance_framing()),
                          "item driverAssistanceCharter : IncrementCharter")
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter, re.S)
    assert artifacts and PACKAGE in re.findall(r'"([^"]+)"', artifacts.group(1)), \
        "the charter's expected artifacts must name the package that now holds phase 3 content"


def test_the_slice_carries_no_external_clause_or_claim_wording():
    flat = _flat(_raw())
    for word in ("compliance", "complian", "approv", "certif", "type approval", "owner decided",
                 "owner direction"):
        assert word not in flat, word
    assert not re.search(r"(?i)\b(?:paragraph|clause|annex)\s+\d", flat)


def test_the_guide_states_the_classification_and_admits_nothing():
    section = re.search(r"(?ms)^## Capability classification \(Phase 3\)\n(.*?)(?=^## )", GUIDE.read_text(encoding="utf-8"))
    assert section, "the guide has a Phase 3 section"
    flat = " ".join(section.group(1).split())
    for phrase in ("`visionPilotDrivingStack`", "Three items are open.", "This classification admits nothing.",
                   "#driverassistanceclassificationview)",
                   "The VisionPilot reference configuration is valid. The scope does not admit it.",
                   "only that build carries steering and acceleration to a vehicle",
                   "Should the scope retain, narrow or reclassify the common Autoware runtime?",
                   "The candidate has no independent protected emergency command path.",
                   "How a member would meet both obligations remains open.",
                   "characterizes exactly one planned member",
                   "The feature model keeps `hmiDisplay` optional only so that configurations which are not members "
                   "can leave it out.",
                   "The application's lane-departure warning and avoidance, intelligent speed assistance, and "
                   "hands-free mode get no record of their own either. They come with the application, and no case "
                   "judges them."):
        assert phrase in flat, phrase
    for wrong in ("admits the candidate", "needs no new", "needs neither ROS 2",
                  "no configuration of the candidate exists", "once its scope pull request takes effect"):
        assert wrong not in flat, wrong


def test_the_upstream_record_holds_the_vehicle_interface_reading_at_the_pin():
    # The runtime item rests on the vehicle interface implementations at the inspected commit; the folder's one
    # upstream record holds that reading with its date and its link at the pin.
    record = " ".join((DRIVING / "upstream.md").read_text(encoding="utf-8").split())
    section = record.split("## VisionPilot", 1)[1].split("## Questions requiring upstream engagement", 1)[0]
    assert "Read for the classification of INC-DRIVING-002 on 2026-11-14, at the same commit:" in section
    assert ("vision_pilot/tree/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/modules/sensing/vehicle_interface/"
            "src") in section
    for phrase in ("the CAN implementation is a placeholder that reads a speed of zero and writes nothing. The "
                   "application pairs this CAN implementation with its live camera source.",
                   "The file implementation writes nothing either.",
                   "Only the build with the ROS 2 interface carries the steering and the acceleration to a vehicle."):
        assert phrase in section, phrase
