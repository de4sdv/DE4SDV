"""Living HMI ownership and configured paths. Lexical checks, not SysML validation."""

from collections import Counter
import hashlib
import re

from hmi_sources import CONFIGURED, DESIGN, ROOT, SYSTEM, VERIFICATION, original_framing, sources
from sysml_shapes import braced_body, strip_comments

GAPS = {
    "gapHmiSceneOutput", "gapHmiSceneContent", "gapHmiRendererCollisionWarning",
    "gapHmiRendererIntegration", "gapHmiWarningPresentation", "gapHmiWarningAvailability",
    "gapHmiMemberGuestLayout", "gapHmiStandaloneLinuxDisplay", "gapHmiAAOSIntegratedGuestDisplay",
    "gapHmiDisplayInProductLine", "gapHmiUpstreamContact",
}
PREMISES = {"asmHmiDrivingBenchReuse", "asmHmiRendererWithoutGraphicsCard", "asmHmiSimulationStandsIn"}
PACKAGE = "DE4SDV_HmiDisplaySystem"
GUIDE = ROOT / "docs/guides/hmi-display-increment.md"


def code(path):
    assert path.is_file(), f"missing HMI source: {path.name}"
    return strip_comments(path.read_text(encoding="utf-8"))


def test_system_replaces_the_charter_without_a_baseline_decision():
    assert not (CONFIGURED / "hmi_display_framing.sysml").exists()
    assert not (CONFIGURED / "diagrams/diagram-hmiDisplayFramingView.svg").exists()
    assert "hmiDisplayFramingView" not in (CONFIGURED / "VIEWS.md").read_text(encoding="utf-8")
    assert re.findall(r"(?m)^package (\w+)", code(SYSTEM)) == [PACKAGE]
    assert re.findall(r"\bpart def (\w+)", code(SYSTEM)) == ["HmiDisplaySystem"]
    assert re.findall(r"\bpart (\w+) : HmiDisplaySystem;", code(SYSTEM)) == ["hmiDisplaySystem"]
    for folder in (DESIGN, CONFIGURED, VERIFICATION.parent):
        for path in folder.rglob("*.sysml"):
            assert not re.search(r"HmiDisplayFraming|hmiDisplay(?:Charter|FramingView)\b",
                                 path.read_text(encoding="utf-8")), path
    for path in sources():
        raw = path.read_text(encoding="utf-8")
        assert not re.search(r"HmiDisplayFraming|hmiDisplayFramingView|hmiDisplay(?:Charter|Problem|Question|Boundary)"
                             r"|hmi\w+(?:In|OutOf)Scope\b|\bcharter\b|\b[Pp]hase 0\b", raw), path
        assert not re.search(r"EngineeringIncrement|Increment(?:Charter|BoundaryConcern|Scope|LifecycleDecision)"
                             r"|(?:In|OutOf)ScopeItem|BaselineDecision|<'BL-HMI-", code(path)), path
    assert not re.search(r"(?i)\b(?:phase \d+|this increment|answered by|expectedArtifacts)\b",
                         SYSTEM.read_text(encoding="utf-8"))


def system_doc(declaration):
    body = braced_body(SYSTEM.read_text(encoding="utf-8"), declaration)
    [doc] = re.findall(r"\bdoc\s*/\*(.*?)\*/", body, re.S)
    return " ".join(re.sub(r"(?m)^\s*\*\s?", " ", doc).split())


def guide_section(heading):
    guide = GUIDE.read_text(encoding="utf-8")
    assert guide.count(f"## {heading}\n") == 1
    return guide.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]


def test_bench_reuse_is_an_assumption_not_a_transfer_of_results():
    premise = system_doc("item asmHmiDrivingBenchReuse : IncrementAssumption")
    assert ("We assume that the driver-assistance reference bench, its candidate build and its path for "
            "warning requests into AAOS SDV can support the VisionPilot display.") in premise
    assert "Driving results are not display evidence." in premise


def test_display_owns_both_warning_modes_and_the_request_deadline():
    contract = system_doc("part def HmiDisplaySystem")
    assert ("The display uses the newest warning request event received at the SDV Core VM. "
            "It shows and sounds the collision warning while, and only while, that event is current and requests a warning.") in contract
    assert ("Each mode starts less than 0.1 s of wall-clock time after the request start reaches the display. "
            "Each mode ends less than 0.1 s of wall-clock time after the request stops asking.") in contract
    assert "the candidate requests it" not in contract


def test_warning_availability_tracks_received_events_not_output_health():
    contract = system_doc("part def HmiDisplaySystem")
    assert ("A current negative request ends the warning without indicating unavailability. "
            "An outdated request stops asking even if the candidate still requests a warning upstream.") in contract
    assert ("The display indicates unavailability only while the request is outdated, including before the first "
            "current event. It follows each change in availability in less than 0.1 s of wall-clock time.") in contract
    assert "Request age cannot detect a separate renderer or sound output failure" in contract


def test_display_warning_budget_includes_transport_in_the_system_and_guide():
    gap = system_doc("item gapHmiWarningPresentation : IncrementGap")
    questions = guide_section("Open display questions")
    [entry] = [row for row in questions.split("\n- **") if "`gapHmiWarningPresentation`" in row]
    for text in (gap, " ".join(entry.split())):
        assert ("REQ-HMI-005 limits the whole display path. Timing starts when the request start reaches "
                "the display at the SDV Core VM. The first warning frame and the sound must each start "
                "less than 0.1 s of wall-clock time later.") in text
        assert ("The display allocates 0.05 s to internal transport to the renderer and 0.05 s to drawing "
                "and starting the sound. Neither share has been measured.") in text
        assert "It allots 0.2 s from the warning request to each mode." in text
        assert "did not select for it on 2026-11-17 (ALT-DRIVING-HARWARNING-001)" in text
        assert "gives the renderer 0.1 s" not in text and "gives it 0.1 s" not in text


def test_probe_permission_is_not_limited_to_paid_cloud_runs():
    limits = " ".join(guide_section("Next obligation and execution limits").split())
    assert ("Before each further bench probe, present its cost and obtain separate authorization from the "
            "owner. This applies even without a paid cloud run.") in limits
    assert ("Test the target host before relying on this setup for architecture or verification. "
            "Demonstrate that the renderer draws without a graphics card while the SDV Core, IVI and "
            "SDV Media VMs run together.") in limits


def test_assurance_distinguishes_the_goal_from_possible_verdicts():
    concern = system_doc("concern hmiDisplayVerdictConcern : ArgumentationAssuranceConcern")
    assert "seek a pass or a fail for each applicable requirement and scenario when the evidence supports it." in concern
    assert "Missing or partial evidence is inconclusive. Unreadable evidence gives an error." in concern
    assert "VC-HMI-009 inspects the realization without a run." in concern
    assert "Presentation checks compare what the display shows with what its sources give and when." in concern
    assert ("VC-HMI-010 checks the identity record before the first frame and independent hashes of the named files."
            in concern)
    assert "VC-HMI-010 also checks a change to one part of the display outside the runs." in concern
    assert "A fail stays a recorded result." in concern


def test_common_scope_is_not_a_member_realization_decision():
    gap = system_doc("item gapHmiDisplayInProductLine : IncrementGap")
    assert ("Product-line classification leaves the common content and the choice of renderer for that content "
            "open (hmiDisplayContentScopeDecisions). Scope changes follow ADR 0014.") in gap
    assert ("The standalone Linux display (gapHmiStandaloneLinuxDisplay) and the AAOS guest display "
            "(gapHmiAAOSIntegratedGuestDisplay) are separate member realization questions") in gap
    assert "The VisionPilot configuration settles neither scope nor member realization." in gap


def test_first_look_limitations_cite_the_live_counterclaims():
    readme = ROOT / "implementation/hmi-display-bench/scene-drawing-app/README.md"
    limits = readme.read_text(encoding="utf-8").split("It verifies nothing.", 1)[-1].split("## Tests", 1)[0]
    for clause, name in (("not for a candidate output", "hmiCounterClaimSceneFromAStandIn"),
                         ("whatever a frame shows", "hmiCounterClaimDrawingToleranceUnset")):
        assert f"{clause} (`hmi_verification.sysml, {name}`)." in " ".join(limits.split())
        assert f"item {name} : HmiDisplayCounterClaim" in code(VERIFICATION)


def test_overview_points_to_reference_configurations_without_an_odd_charter():
    overview = (ROOT / "textual-notation-of-model/README.md").read_text(encoding="utf-8")
    text = " ".join(overview.split())
    assert "Reference configurations remain in [`packages/features/`](packages/features/)." in text
    assert "odd charter" not in text.lower()


def test_unresolved_gaps_and_assumptions_have_one_owner_and_are_visible():
    old = strip_comments(original_framing())
    assert set(re.findall(r"\bitem (\w+) : IncrementGap\b", old)) == GAPS
    assert set(re.findall(r"\bitem (\w+) : IncrementAssumption\b", old)) == PREMISES
    for name in sorted(GAPS | PREMISES):
        owner = SYSTEM if name in GAPS or name == "asmHmiDrivingBenchReuse" else VERIFICATION
        assert [p for p in sources() if re.search(rf"\bitem (?:<'[^']+'> )?{name}\b", code(p))] == [owner]
        kind = "IncrementGap" if name in GAPS else "IncrementAssumption"
        body = braced_body(code(owner), f"item {name} : {kind}")
        expected = "doc attribute :>> disposition = LifecycleDisposition::deferred;" if name in GAPS else "doc"
        assert body.split() == expected.split(), name
        view = braced_body(code(VERIFICATION), "view hmiDisplayAssuranceView")
        assert len(re.findall(rf"\bexpose (?:{PACKAGE}::)?{name};", view)) == 1, name
    assert "part hmiDisplayVerificationEnvironment : System2EngineeringAndAssuranceSystem" in code(VERIFICATION)
    assert "hmiDisplayVerificationEnvironment" not in code(SYSTEM)
    assert "comment phase8RendererReadinessOpen about asmHmiRendererWithoutGraphicsCard" in code(VERIFICATION)
    assert "probe D6" not in SYSTEM.read_text(encoding="utf-8")


def test_stakeholder_questions_keep_their_types_holders_and_answering_views():
    def concerns(text):
        return {name: (kind, re.findall(r"stakeholder (\w+) : (\w+);", braced_body(text, f"concern {name} : {kind}")))
                for name, kind in re.findall(r"\bconcern (\w+) : (\w+)", text)}

    expected = concerns(strip_comments(original_framing()))
    del expected["hmiDisplayBoundary"]
    assert len(expected) == 9 and concerns(code(SYSTEM)) == expected
    frames = {
        "OperationalStory": ("OperationalStory", ["hmiDriverSupervisionConcern"]),
        "SystemProcess": ("SystemProcess", ["hmiDisplayInputsConcern", "hmiWarningSequenceConcern",
                                             "hmiAndroidOutageConcern"]),
        "StateTable": ("SystemState", ["hmiContentCurrencyConcern"]),
        "PhysicalLogicalMapping": ("PhysicalLogicalMapping", ["hmiRendererAllocationConcern"]),
        "RendererPath": ("PhysicalInternalExchange", ["hmiRendererPathConcern"]),
        "Needs": ("StakeholderRequirementDefinition", ["hmiContentVarianceConcern"]),
        "Requirements": ("SystemRequirementDefinition", ["hmiDisplayVerdictConcern"]),
        "Assurance": ("ArgumentationAssurance", ["hmiDisplayVerdictConcern"]),
    }
    assert set(expected) == {n for _, names in frames.values() for n in names}
    for suffix, (kind, names) in frames.items():
        name = f"view hmiDisplay{suffix}View"
        [owner] = [p for p in sources() if name in code(p)]
        text = code(owner)
        body = braced_body(text, name)
        [vp] = re.findall(rf"viewpoint \w+ : {kind}Viewpoint", body)
        framed = re.findall(r"\bframe (\w+);", braced_body(body, vp))
        assert [n for n in framed if n in expected] == names
        for concern in names:
            assert f"private import {PACKAGE}::{concern};" in text


def test_live_guide_covers_the_framed_questions_without_deciding_content_or_verdicts():
    section = guide_section("Concerns (Phase 1)")
    intro, *items = section.split("\n- **")
    names = re.findall(r"\bconcern (\w+) :", code(SYSTEM))
    assert len(names) == 9
    assert [item.split("`", 2)[1] for item in items] == names
    assert "The views frame all nine stakeholder questions." in " ".join(intro.split())
    by_name = dict(zip(names, (" ".join(item.split()) for item in items)))
    variance = by_name["hmiContentVarianceConcern"]
    assert "`hmiDisplayNeedsView`" in variance and "common content is still an open question" in variance
    verdict = by_name["hmiDisplayVerdictConcern"]
    assert "`hmiDisplayRequirementsView`" in verdict and "`hmiDisplayAssuranceView`" in verdict
    assert "A recording of a display that looks right is no verdict." in verdict
    assert verdict.endswith("Neither view establishes a verdict.")


def test_needs_and_requirements_target_the_living_usage_independently_of_case_coverage():
    text = code(DESIGN / "hmi_display_needs_requirements.sysml")
    found = re.findall(r"requirement <'((?:NEED|REQ)-HMI-\d+)'> (\w+)", text)
    assert Counter(short for short, _ in found) == Counter(
        f"{kind}-HMI-{n:03d}" for kind, stop in (("NEED", 7), ("REQ", 11)) for n in range(1, stop))
    for short, usage in found:
        body = braced_body(text, f"requirement <'{short}'> {usage}")
        assert re.findall(r"\bsubject hmiDisplay :> ([\w:]+);", body) == [PACKAGE + "::hmiDisplaySystem"], short


def test_configured_case_path_keeps_the_same_realization_and_stack_bindings():
    bench = " ".join(braced_body(code(VERIFICATION), "part def HmiDisplayVerificationBench").split())
    assert "ref part system1ConfiguredProduct :> DE4SDV_HmiDisplayVariabilityConfiguration::configuredProduct;" in bench
    assert f"ref part displayRealization :> {PACKAGE}::hmiDisplaySystem = system1ConfiguredProduct.displayRealization;" in bench
    config = code(CONFIGURED / "hmi_display_variability_configuration.sysml")
    assert "part <'HMI-CONFIG-001'> configuredProduct : HmiDisplayVisionPilotSCOREConfiguredProduct" in config
    product = braced_body(config, "part def HmiDisplayVisionPilotSCOREConfiguredProduct")
    assert "part displayRealization : HmiDisplaySoftwareRealization;" in product
    assert "bind displayRealization.centralComputer.os = platformStack.osPlatform;" in product
    assert "bind displayRealization.centralComputer.hypervisor = platformStack.hypervisor;" in product
    assert f"part def HmiDisplaySoftwareRealization :> {PACKAGE}::HmiDisplaySystem" in code(
        DESIGN / "hmi_display_physical_software_realization.sysml")


def test_live_guide_points_to_the_system_and_all_open_questions():
    guide = GUIDE.read_text(encoding="utf-8")
    assert f"](../../{SYSTEM.relative_to(ROOT).as_posix()})" in guide
    assert "hmi_display_framing.sysml" not in guide and "incrementHasBaselineDecision" not in guide
    assert "baseline/pre-mbple-consolidation-2026-12" in guide
    questions = guide_section("Open display questions")
    assert "The model defers these eleven gaps to follow-up work." in " ".join(questions.split())
    entries = re.findall(r"(?ms)^- \*\*[^\n]+?\*\*\s+\(`(gapHmi\w+)`\)\.\s+(.*?)(?=^- |\n\n|\Z)", questions)
    assert len(entries) == len(re.findall(r"(?m)^- ", questions)) == len(GAPS)
    assert Counter(re.findall(r"`(gapHmi\w+)`", questions)) == Counter(GAPS)
    # Match the explanation to its own gap, not just the list of identifiers.
    anchors = {
        "gapHmiSceneOutput": "only inside its own visualization",
        "gapHmiSceneContent": "not a type of object",
        "gapHmiRendererCollisionWarning": "speed but no collision warning",
        "gapHmiRendererIntegration": "target VM path, composition, heartbeat or audio",
        "gapHmiWarningPresentation": "Neither share has been measured",
        "gapHmiWarningAvailability": "no indication that its warning is unavailable",
        "gapHmiMemberGuestLayout": "adds a third VM",
        "gapHmiStandaloneLinuxDisplay": "no AAOS SDV guest",
        "gapHmiAAOSIntegratedGuestDisplay": "headless SDV Core boundary",
        "gapHmiDisplayInProductLine": "common content of every planned member",
        "gapHmiUpstreamContact": "not yet involved",
    }
    assert anchors.keys() == GAPS
    for name, body in entries:
        assert anchors[name] in " ".join(body.split()), name
        model = system_doc(f"item {name} : IncrementGap")
        if name == "gapHmiRendererIntegration":
            assert "not observed together on the target bench" in model and "sound output" in model
        else:
            assert anchors[name] in model, name
    assert "No case has started." in guide


def test_configuration_criteria_and_case_bodies_stay_bound_to_the_same_control():
    from hmi_sources import before_move

    config = CONFIGURED / "hmi_display_variability_configuration.sysml"
    # A new serialization changes the receipt, not the configured display.
    receipt = ROOT / "model-based-product-line-engineering/feature-models/receipts/sdv_product_line.receipt.json"
    digest = hashlib.sha256(receipt.read_bytes()).hexdigest()
    expected, count = re.subn(r'(?<=attribute receiptSha256 : ScalarValues::String = ")[0-9a-f]{64}(?=";)',
                              digest, before_move(config))
    # Only the file header and the product definition's doc changed with
    # the display binding. The variability tests pin both texts in order.
    def migration_body(text: str) -> str:
        body, replaced = re.subn(r"/\*.*?\*/", "/**/", text, count=2, flags=re.S)
        assert replaced == 2
        return body

    # The generated projection moved into its product package. Only this
    # exact import may join the historical configuration body.
    package = "package DE4SDV_HmiDisplayVariabilityConfiguration {"
    projection = "DriverAssistanceVisionPilotSCOREReference"
    assert expected.count(package) == 1
    expected = expected.replace(package, f"{package}\n  private import DE4SDV_{projection}ProductModel::{projection};")
    assert count == 1 and migration_body(config.read_text(encoding="utf-8")) == migration_body(expected)
    terms = DESIGN / "hmi_display_needs_requirements.sysml"
    criteria = re.compile(r'attribute :>> successCriteria = "[^"\n]*";')
    original = criteria.findall(before_move(terms))
    assert len(original) == 10 and criteria.findall(terms.read_text(encoding="utf-8")) == original
    previous = before_move(VERIFICATION)
    current = VERIFICATION.read_text(encoding="utf-8")
    for first, following in (
        ("enum def HmiDisplayScenarioIdentity", "part def HmiDisplayVerificationBench"),
        ("verification def ShowTheSceneAsGivenVerification", "part hmiDisplayVerificationSystem {"),
    ):
        def segment(text):
            assert text.count(first) == text.count(following) == 1
            return text[text.index(first):text.index(following)]

        expected = segment(previous)
        assert expected and segment(current) == expected
