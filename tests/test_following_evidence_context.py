"""Source guards for the road encounter and the separate review of a recording."""

from collections import Counter
from pathlib import Path
import re

from sysml_shapes import MODEL_ROOT, braced_body, code_with_offsets

SHARED = MODEL_ROOT / "packages/shared-assets"
ROAD = SHARED / "vehicle/vehicle_following_operational_context.sysml"
REVIEW = SHARED / "verification/aebs_input_review_operational_context.sysml"


def _code(path: Path) -> str:
    assert path.is_file(), f"missing operational model: {path.name}"
    code = code_with_offsets(path.read_text(encoding="utf-8"))
    return " ".join(re.sub(r"\bdoc\b", "", code).split())


def _body(code: str, declaration: str) -> str:
    assert code.count(declaration + " {") == 1, declaration
    return braced_body(code, declaration).strip()


def _members(body: str) -> Counter[str]:
    assert body.endswith(";")
    return Counter(re.sub(r"\s+", "", member) for member in body[:-1].split(";"))


def _story(path: Path, name: str, definition: str, parameters: str, bindings: str) -> None:
    code = _code(path)
    contract = _body(code, f"use case def {definition} :> SYSMODSystemUseCaseBase")
    assert contract.endswith("objective { }")
    assert _members(contract.removesuffix("objective { }").strip()) == _members(
        parameters + "attribute redefines ucMotivation = ; attribute redefines ucTrigger = ; "
        "attribute redefines ucResult = ;"
    )
    assert _members(_body(code, f"use case {name} : {definition}")) == _members(bindings)

    # Locate real declarations in masked code, then read their values at the same offsets.
    raw = path.read_text(encoding="utf-8")
    masked = code_with_offsets(raw)
    [header] = re.finditer(rf"\buse\s+case\s+def\s+{definition}\b", masked)
    start = masked.index("{", header.end()) + 1
    body = braced_body(masked, header[0])
    [objective] = re.finditer(r"\bobjective\s*\{\s*doc\b", body)
    doc = re.match(r"\s*/\*(.*?)\*/", raw[start + objective.end():], re.DOTALL)
    assert doc and doc[1].replace("*", "").strip()
    if path == ROAD:
        [trigger] = re.finditer(r"\bucTrigger\s*=", body)
        value = re.match(r'\s*"([^"]+)"', raw[start + trigger.end():])
        assert value and "application still reports" in " ".join(value[1].split())


def test_following_has_one_lead_car_without_requiring_it_on_every_journey():
    road = _code(ROAD)
    assert _members(_body(road, "part followingContext : SystemContext")) == _members(
        "part vehicle : VehicleSystem :>> systemOfInterest; part driver : Driver[1] :> actors; "
        "part road : RoadEnvironment[1] :> actors; part leadCar : VehicleTarget[1] :> actors;"
    )
    _story(ROAD, "followingStory", "TravelBehindLeadCar",
           "subject vehicle : VehicleSystem; actor driver : Driver; actor road : RoadEnvironment; "
           "actor leadCar : VehicleTarget; attribute leadMotion : LeadCarMotion[1]; "
           "attribute priorEmergencyBrakeRequest : Boolean[1];",
           "subject vehicle = followingContext::vehicle; actor driver = followingContext::driver; "
           "actor road = followingContext::road; actor leadCar = followingContext::leadCar;")
    assert _members(_body(road, "enum def LeadCarMotion")) == _members(
        "staysInPath; continuesAlongLane; movesThenStopsInPath;"
    )
    assert "dependency journeyContext from followingStory to DE4SDV_VehicleOperationalContext::driveInTraffic;" in road
    assert "dependency coordinationQuestion from followingStory to DE4SDV_VehicleSystem::vehicleCommandCoordinationGap;" in road
    assert "DE4SDV_AEBSInputReviewOperationalContext" not in road


def test_protection_and_delay_have_distinct_holders_in_the_road_story():
    road = _code(ROAD)
    for name, holders in (
        ("prematureMotionConcern", "stakeholder roadUser : RoadUser; stakeholder occupant : VehicleOccupant;"),
        ("unnecessaryDelayConcern", "stakeholder occupant : VehicleOccupant;"),
    ):
        concern = _body(road, f"concern {name} : OperationalCapabilityConcern")
        assert _members(concern) == _members("subject vehicle : VehicleSystem;" + holders)
    view = _body(road, "view followingStoryView")
    assert _members(_body(view, "viewpoint selectedEncounter : OperationalStoryViewpoint")) == _members(
        "frame followingStoryConcern; frame prematureMotionConcern; frame unnecessaryDelayConcern;"
    )
    for name in ("followingStory", "followingStory::*", "LeadCarMotion::*", "coordinationQuestion", "journeyContext"):
        assert f"expose {name};" in view


def test_review_binds_the_engineer_and_the_record_not_the_road_participants():
    review = _code(REVIEW)
    assert "part def InputReviewSystem :> System2EngineeringAndAssuranceSystem" in review
    assert _members(_body(review, "part inputReviewContext : SystemContext")) == _members(
        "part reviewSystem : InputReviewSystem :>> systemOfInterest; "
        "part engineer : VerificationEngineer[1] :> actors; item recordSet : EncounterRecords;"
    )
    _story(REVIEW, "inputReviewStory", "ReviewInputAvailability",
           "subject reviewSystem : InputReviewSystem; actor engineer : VerificationEngineer; "
           "ref item records : EncounterRecords; attribute finding : InputAvailabilityFinding[1];",
           "subject reviewSystem = inputReviewContext::reviewSystem; actor engineer = inputReviewContext::engineer; "
           "ref item :>> records = inputReviewContext::recordSet;")
    assert ("dependency encounterUnderReview from inputReviewStory to "
            "DE4SDV_VehicleFollowingOperationalContext::followingStory;") in review


def test_review_distinguishes_uncertain_order_from_no_read_and_invalid_records():
    review = _code(REVIEW)
    assert _members(_body(review, "enum def InputAvailabilityFinding")) == _members(
        "availableAtRead; unavailableAtRead; indeterminate; noRead; invalidEvidence;"
    )
    gap = _body(review, "item recordingDisturbanceGap : IncrementGap")
    assert "attribute :>> disposition = LifecycleDisposition::deferred;" in gap
    view = _body(review, "view inputReviewStoryView")
    assert _members(_body(view, "viewpoint selectedReview : OperationalStoryViewpoint")) == _members(
        "frame inputReviewStoryConcern; frame recordingDisturbanceConcern;"
    )
    for name in ("inputReviewStory", "inputReviewStory::*", "InputAvailabilityFinding::*",
                 "encounterUnderReview", "recordingDisturbanceGap"):
        assert f"expose {name};" in view


def test_each_context_view_frames_its_own_participants():
    for path, context, subject, holder in (
        (ROAD, "followingContext", "vehicle : VehicleSystem", "systemsEngineer : SystemsEngineer"),
        (REVIEW, "inputReviewContext", "reviewSystem : InputReviewSystem", "engineer : VerificationEngineer"),
    ):
        code = _code(path)
        concern = _body(code, f"concern {context}Concern : OperationalContextConcern")
        assert _members(concern) == _members(f"subject {subject}; stakeholder {holder};")
        view = _body(code, f"view {context}View")
        assert f"frame {context}Concern;" in view
        assert f"expose {context};" in view and f"expose {context}::*;" in view
