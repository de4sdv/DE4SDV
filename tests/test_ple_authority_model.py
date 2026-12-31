"""Production surface, shape and closed-world checks of the PLEML feature models (ADR 0022).

The PLEML feature models (``feature-models/*.sysml``) and their configurations
(``feature-configurations/**/*.sysml``) are the product-line authority since
the switch (ADR 0022, step S6), and since step S7 the only product-line
source: the YAML catalogues and Bills-of-Features they restated retired. These
checks read the model text: they pin the reviewed shape so that a rename or a
drift fails here before the licensed run, and the closed-world and admission
checks evaluate the stated semantics on that text. The privileged PLE
authority workflow (licensed validation, serialization, API round trip) is the
validator, and the evaluator of step S2 owns the semantics. They pin:

- the production surface: every production selector reads the PLEML
  documents, and the fixtures stay out of the export and the served model;
- the shape of each feature model: one feature ID per feature, no element for
  common content (decision 2), the groups and their multiplicities, the
  Development binding time and the unassigned binding times;
- the agreement check over the twenty application-middleware pairs: exactly
  one derivation rule for each allowed pair and exactly one exclusion for each
  unsupported one;
- the exclusions and the requires constraints of the SDV product line;
- the complement check of the allowed lists of C001 and C003, and of C002's;
- the closed world: on every structurally valid selection, the model's
  groups, constraints and rules give the reviewed table of verdicts (this
  lexical model only; see CLOSED_WORLD);
- one feature binding per shared-asset variant, the correspondences, the
  projection metadata and the configurations' shape;
- the admission of each configuration by the stated reading of the
  correspondences.
"""

from __future__ import annotations

import importlib.util
import itertools
import os
import re
import subprocess
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import pytest
import yaml

from de4sdv.sysml_api.baseline import PINNED_DEPENDENCIES, REVIEWED_ROOTS, BaselineManifest
from projection_sources import committed_projections
from scripts import check_naming, check_repo, run_ple_authority as runner, validate_sysml
from sysml_shapes import code_with_offsets, strip_comments
from tools.sysml_html_viewer.generate import DEFAULT_ROOTS

ROOT = Path(__file__).resolve().parents[1]
_CONFIGURATOR = importlib.util.spec_from_file_location("_ple_authority_configurator", ROOT / "tools/configure_variant.py")
assert _CONFIGURATOR is not None and _CONFIGURATOR.loader is not None
configurator = importlib.util.module_from_spec(_CONFIGURATOR)
_CONFIGURATOR.loader.exec_module(configurator)

PLE = Path("model-based-product-line-engineering")
FEATURE_MODELS_DIR = PLE / "feature-models"
CONFIGURATIONS_DIR = PLE / "feature-configurations"
SCOPE = PLE / "scoping/de4sdv_aebs_product_line_scope.sysml"
PLEML_FILES = (*runner.AUTHORITY_SOURCES, *runner.SERIALIZED_FIXTURES)
PRODUCTION_WORKFLOWS = (
    ".github/workflows/privileged-syside-validation.yml",
    ".github/workflows/method-check.yml",
    ".github/workflows/privileged-full-model-api-ingestion.yml",
    ".github/workflows/deploy-public-sysml-api.yml",
)
SUPERSETS = {"DE4SDV_SDVPlatformStack": Path("textual-notation-of-model/packages/architecture/sdv_platform_stack.sysml"),
             "DE4SDV_ExecutionEnvironments": Path("textual-notation-of-model/packages/architecture/execution_environments.sysml")}


@dataclass(frozen=True)
class Family:
    model: Path
    package: str
    tree: str
    feature_model: str
    #: The governed element the root feature corresponds to, when the whole family is classified.
    root_correspondence: str | None
    #: Composed sub-tree definitions: tree def name -> (package name, file path).
    sub_trees: dict[str, tuple[str, Path]] = field(default_factory=dict)

    @property
    def all_models(self) -> tuple[Path, ...]:
        return (self.model, *(path for _pkg, path in self.sub_trees.values()))


FAMILIES = {
    "sdv": Family(
        FEATURE_MODELS_DIR / "sdv_product_line.sysml",
        "DE4SDV_SDVProductLineFeatureModel",
        "SDVProductLineFeatureTree",
        "SDVProductLineFeatureModel",
        None,
        sub_trees={
            "PlatformStackFeatureTree": (
                "DE4SDV_PlatformStackFeatureModel",
                FEATURE_MODELS_DIR / "platform_stack.sysml",
            ),
            "VehicleSensingFeatureTree": (
                "DE4SDV_VehicleSensingFeatureModel",
                FEATURE_MODELS_DIR / "vehicle_sensing.sysml",
            ),
            "VehicleCapabilitiesFeatureTree": (
                "DE4SDV_VehicleCapabilitiesFeatureModel",
                FEATURE_MODELS_DIR / "vehicle_capabilities.sysml",
            ),
        },
    ),
    "engineering": Family(
        FEATURE_MODELS_DIR / "engineering_execution_environments.sysml",
        "DE4SDV_EngineeringExecutionEnvironmentFeatureModel", "EngineeringExecutionEnvironmentFeatureTree",
        "EngineeringExecutionEnvironmentFeatureModel", "ExcludedSystem2ConcernSet::engineeringExecutionEnvironments"),
    "vehicle": Family(
        FEATURE_MODELS_DIR / "vehicle_execution_environments.sysml",
        "DE4SDV_VehicleTargetExecutionEnvironmentFeatureModel", "VehicleTargetExecutionEnvironmentFeatureTree",
        "VehicleTargetExecutionEnvironmentFeatureModel", "DeferredVariabilitySet::vehicleRuntimeVariability"),
}
#: The projection metadata of each feature model: the package, owner and label of the projections that
#: its configurations generate.
PROJECTIONS = {
    "sdv": ("DE4SDV_SDVPlatformStack", "SDVPlatformStack", "platform-stack"),
    "engineering": ("DE4SDV_ExecutionEnvironments", "EngineeringExecutionEnvironment",
                    "engineering execution-environment"),
    "vehicle": ("DE4SDV_ExecutionEnvironments", "VehicleTargetExecutionEnvironment",
                "vehicle-target execution-environment"),
}
#: The features whose binding time is not decided: four capabilities of the SDV product line. The HMI display
#: binds during Development, as common content of every member (ADR 0026, decision 4).
UNASSIGNED = {
    "sdv": {"F-CAPABILITY-AEBS-PEDESTRIAN-DETECTION", "F-CAPABILITY-AEBS-BICYCLE-DETECTION",
            "F-CAPABILITY-ADAPTIVE-CRUISE-CONTROL", "F-CAPABILITY-LANE-KEEP-ASSIST"},
    "engineering": set(),
    "vehicle": set(),
}
#: The SDV exclusions with a constraint ID: (owner, excluded features). The pair exclusions of Openpilot
#: and Apollo carry no ID; the agreement check covers them.
SDV_EXCLUSIONS = {
    "C001": ("eclipseSCORE", {"android"}),
    "C003": ("autosarAdaptive", {"android"}),
    "C004": ("acrn", {"qnx"}),
    "C005": ("kvm", {"qnx"}),
}
#: The SDV requires constraints of INC-MW-011 phase 9: (owner, required features). Each requires
#: constraint states its rule exactly, so it needs no allowed list and no complement check. C010, the HMI
#: display on the AAOS SDV guest, went with ADR 0026 (decision 3), and its ID is not re-used.
SDV_REQUIRES = {
    "C007": ("noHypervisor", {"noGuestOperatingSystem"}),
    "C008": ("guestAndroidSDV", {"guestAndroid"}),
    "C009": ("androidSDV", {"guestAndroidSDV"}),
    "C011": ("autoware", {"linux"}),
    "C012": ("autoE2E", {"camera"}),
    "C013": ("autoE2E", {"linux"}),
    "C014": ("visionPilot", {"camera"}),
    "C015": ("visionPilot", {"linux"}),
}

#: The correspondences of the SDV features to the governed scope, by feature ID: the
#: retired PLE-S catalogue correspondence restated feature by feature, plus the PLE-S
#: derived-realization bindings (a derived realization corresponds to its admitted
#: alternative) and the common realization of Autoware. C- nodes have none (decision 2).
#: Since INC-MW-011 phase 9 the guest choices carry the split topology of the
#: AAOS-integrated alternative, and Linux corresponds to the common runtime only. Since the
#: scope revision of ADR 0023, Eclipse S-CORE corresponds to S-CORE Integrated and KVM and the
#: guest choices to both integrated alternatives (decision 3); since ADR 0026, the HMI display
#: corresponds to the sixth common content (decision 6).
SCORE_INTEGRATED = "vehiclePlatformIntegrationMode::scoreIntegrated"
AAOS_INTEGRATED = "vehiclePlatformIntegrationMode::aaosIntegrated"
SDV_CORRESPONDENCES = {
    "F-PLATFORM-VEHICLE-APPLICATION": {"DeferredVariabilitySet::drivingStackVariability"},
    "F-PLATFORM-VEHICLE-APPLICATION-AUTOWARE": {"InitialCommonCoreEngineeringContent::autowareApplication"},
    "F-PLATFORM-VEHICLE-APPLICATION-OPENPILOT": {"ReferenceOnlyAlternativeSet::openpilot"},
    "F-PLATFORM-VEHICLE-APPLICATION-APOLLO": {"ReferenceOnlyAlternativeSet::apollo"},
    "F-PLATFORM-VEHICLE-APPLICATION-AUTOE2E": {"DeferredVariabilitySet::drivingStackVariability"},
    "F-PLATFORM-VEHICLE-APPLICATION-VISIONPILOT": {"DeferredVariabilitySet::drivingStackVariability"},
    "F-PLATFORM-MIDDLEWARE-ECLIPSE-SCORE": {SCORE_INTEGRATED},
    "F-PLATFORM-MIDDLEWARE-ANDROID-SDV": {"vehiclePlatformIntegrationMode::aaosIntegrated"},
    "F-PLATFORM-MIDDLEWARE-AUTOSAR-ADAPTIVE": {"ReferenceOnlyAlternativeSet::autosarAdaptive"},
    "F-PLATFORM-MIDDLEWARE-NONE": {"vehiclePlatformIntegrationMode::standalone"},
    "F-PLATFORM-OS-LINUX": {"InitialCommonCoreEngineeringContent::linuxROS2AutowareRuntime"},
    "F-PLATFORM-OS-QNX": {"ReferenceOnlyAlternativeSet::qnxQVM"},
    "F-PLATFORM-HYPERVISOR-QVM": {"ReferenceOnlyAlternativeSet::qnxQVM"},
    "F-PLATFORM-HYPERVISOR-ACRN": {"ReferenceOnlyAlternativeSet::acrn"},
    "F-PLATFORM-HYPERVISOR-KVM": {AAOS_INTEGRATED, SCORE_INTEGRATED},
    "F-PLATFORM-HYPERVISOR-NONE": {"vehiclePlatformIntegrationMode::standalone"},
    "F-PLATFORM-GUEST-OS-ANDROID": {AAOS_INTEGRATED, SCORE_INTEGRATED},
    "F-PLATFORM-GUEST-OS-NONE": {"vehiclePlatformIntegrationMode::standalone"},
    "F-PLATFORM-GUEST-MIDDLEWARE-ANDROID-SDV": {AAOS_INTEGRATED, SCORE_INTEGRATED},
    "F-PLATFORM-GUEST-MIDDLEWARE-NONE": {"vehiclePlatformIntegrationMode::standalone"},
    "F-SENSING-PERCEPTION": {"DeferredVariabilitySet::sensingVariability"},
    "F-SENSING-PERCEPTION-LIDAR": {"InitialCommonCoreEngineeringContent::currentSensingBaseline"},
    "F-SENSING-PERCEPTION-RADAR": {"DeferredVariabilitySet::sensingVariability"},
    "F-SENSING-PERCEPTION-CAMERA": {"InitialCommonCoreEngineeringContent::currentSensingBaseline"},
    "F-CAPABILITY-AEBS-PEDESTRIAN-DETECTION": {"DeferredVariabilitySet::expandedAEBSCapabilityVariability"},
    "F-CAPABILITY-AEBS-BICYCLE-DETECTION": {"DeferredVariabilitySet::expandedAEBSCapabilityVariability"},
    "F-CAPABILITY-HMI-DISPLAY": {"InitialCommonCoreEngineeringContent::driverHMIDisplay"},
}
#: Features with no governed-scope element of their own: the grouping features, the
#: middleware, operating-system, hypervisor and guest groups, two catalogue candidates and
#: main-side Android.
SDV_WITHOUT_CORRESPONDENCE = {
    "F-PLATFORM-STACK", "F-PLATFORM-MIDDLEWARE", "F-PLATFORM-OS", "F-PLATFORM-HYPERVISOR", "F-PLATFORM-GUEST-OS",
    "F-PLATFORM-GUEST-MIDDLEWARE", "F-SENSING", "F-CAPABILITIES", "F-CAPABILITY-ADAPTIVE-CRUISE-CONTROL",
    "F-CAPABILITY-LANE-KEEP-ASSIST", "F-PLATFORM-OS-ANDROID",
}
ALLOWED_LIST = re.compile(r"Allowed operating systems: ([a-zA-Z0-9]+(?:, [a-zA-Z0-9]+)*)\.")
#: The allowed-list rules and where their reviewed list is recorded: the rationale of the
#: exclusion (C001, C003), or the rationale comment of the dropped rule's premise (C002).
ALLOWED_LIST_RULES = {"C001": "C001", "C003": "C003", "C002": "androidSDV"}


# -- a lexical reader of the reviewed shapes --------------------------------------------------


def _raw(path: Path | str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def _code(path: Path | str) -> str:
    """Comment-stripped source; the ``doc`` keyword of a stripped doc comment goes with it."""
    return re.sub(r"\bdoc\b\s*", "", strip_comments(_raw(path)))


def _braced(text: str, opening: int) -> tuple[str, int]:
    """The body of the brace at ``opening`` and the index after its closing brace."""
    assert text[opening] == "{"
    depth = 0
    for index in range(opening, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return text[opening + 1:index], index + 1
    raise AssertionError("unbalanced braces")


_FEATURE = re.compile(
    r"#(?P<kw>featureTree|feature) (?P<unassigned>#UnassignedBindingTime )?occurrence <'(?P<id>[^']+)'> "
    r"(?P<name>\w+)\[(?P<mult>[^\]]+)\]"
    r"(?: : (?P<sub_tree>\w+))?(?: :> (?P<parent>\w+))?(?P<default> default null)?\s*(?P<end>[;{])"
)
_CONSTRAINT = re.compile(
    r"assert constraint (?:<'(?P<id>[^']+)'> )?(?P<name>\w+) :> (?P<kind>xorFeatures|requiresFeatures|impliesFeatures)"
    r"\s*\{\s*in occurrence constrainedFeatures = new FeatureOperand\(that, (?P<operand>\([^()]*\)|[\w:]+)\);\s*\}"
)
_DEPENDENCY = re.compile(
    r"(?:#(?P<metadata>\w+) )?dependency (?:<'(?P<short>[^']+)'> )?(?P<name>\w+)\s+from (?P<client>[\w:]+)"
    r"\s+to (?P<suppliers>[\w:]+(?:\s*,\s*[\w:]+)*);"
)


@dataclass
class Feature:
    id: str
    name: str
    multiplicity: str
    parent: str | None
    default_null: bool
    unassigned: bool
    path: tuple[str, ...]
    constraints: list[dict] = field(default_factory=list)
    tree_def: str = ""
    source: Path | None = None
    composed_sub_tree: str | None = None


@dataclass(frozen=True)
class Dependency:
    metadata: str | None
    short: str | None
    name: str
    client: str
    suppliers: tuple[str, ...]


def _written_operands(text: str) -> tuple[tuple[str, ...], ...]:
    """The operands as written: each a name, or a qualified name split at ``::``."""
    return tuple(tuple(segment.strip() for segment in part.strip().split("::")) for part in text.strip("()").split(","))


def _operands(text: str) -> tuple[str, ...]:
    """The names of the operands; feature names are unique within a tree (``_by_name``)."""
    return tuple(written[-1] for written in _written_operands(text))


def _without_nested_features(text: str) -> str:
    parts, position = [], 0
    while (match := _FEATURE.search(text, position)) is not None:
        parts.append(text[position:match.start()])
        position = match.end() if match["end"] == ";" else _braced(text, match.end() - 1)[1]
    parts.append(text[position:])
    return "".join(parts)


def _features(
    body: str,
    path: tuple[str, ...] = (),
    *,
    family: Family | None = None,
    tree_def: str = "",
    source: Path | None = None,
) -> list[Feature]:
    found, position = [], 0
    while (match := _FEATURE.search(body, position)) is not None:
        inner, position = ("", match.end()) if match["end"] == ";" else _braced(body, match.end() - 1)
        own = _without_nested_features(inner)
        constraints = [{"id": c["id"], "name": c["name"], "kind": c["kind"], "operands": _operands(c["operand"]),
                        "written": _written_operands(c["operand"])}
                       for c in _CONSTRAINT.finditer(own)]
        assert own.count("assert constraint") == len(constraints), f"an unreviewed constraint form in {match['name']}"
        sub_tree = match["sub_tree"]
        if match["kw"] == "featureTree":
            assert sub_tree and family and sub_tree in family.sub_trees, f"unknown composed sub-tree {sub_tree!r}"
        feature = Feature(
            match["id"], match["name"], match["mult"], match["parent"], bool(match["default"]),
            bool(match["unassigned"]), (*path, match["name"]), constraints,
            tree_def=tree_def, source=source, composed_sub_tree=sub_tree,
        )
        found.append(feature)
        if sub_tree and family:
            _sub_pkg, sub_path = family.sub_trees[sub_tree]
            sub_code = _code(sub_path)
            sub_match = re.search(rf"#featureTree occurrence def <'(?P<id>[^']+)'> {sub_tree}\s*\{{", sub_code)
            assert sub_match, sub_tree
            sub_body, _sub_end = _braced(sub_code, sub_match.end() - 1)
            sub_parsed = _features(sub_body, feature.path, family=family, tree_def=sub_tree, source=sub_path)
            expected_sub = sub_body.count("#feature ") + len(re.findall(r"#featureTree occurrence <'F-", sub_body))
            assert expected_sub == len(sub_parsed), f"an unreviewed feature form in {sub_tree}"
            found.extend(sub_parsed)
        else:
            found.extend(_features(inner, feature.path, family=family, tree_def=tree_def, source=source))
    return found


def _tree(family: Family) -> tuple[str, list[Feature]]:
    code = _code(family.model)
    match = re.search(rf"#featureTree occurrence def <'(?P<id>[^']+)'> {family.tree}\s*\{{", code)
    assert match, family.tree
    body, _end = _braced(code, match.end() - 1)
    parsed = _features(body, family=family, tree_def=family.tree, source=family.model)
    direct_count = sum(1 for item in parsed if item.source == family.model)
    expected_direct = body.count("#feature ") + len(re.findall(r"#featureTree occurrence <'F-", body))
    assert expected_direct == direct_count, "an unreviewed feature form"
    return match["id"], parsed


def _tree_ids(family: Family) -> set[str]:
    ids: set[str] = set()
    for path in family.all_models:
        ids.update(re.findall(r"#featureTree occurrence def <'([^']+)'>", _code(path)))
    return ids


def _family_raw(family: Family) -> str:
    return "\n".join(_raw(path) for path in family.all_models)


def _family_code(family: Family) -> str:
    return "\n".join(_code(path) for path in family.all_models)


def _dependencies(path: Path | str) -> list[Dependency]:
    code = _code(path)
    found = [Dependency(m["metadata"], m["short"], m["name"], m["client"],
                        tuple(part.strip() for part in m["suppliers"].split(",")))
             for m in _DEPENDENCY.finditer(code)]
    assert len(found) == len(re.findall(r"\bdependency\b", code)), "an unreviewed dependency form"
    return found


def _by_id(features: list[Feature]) -> dict[str, Feature]:
    index = {feature.id: feature for feature in features}
    assert len(index) == len(features), "a catalogue ID is the short name of more than one feature"
    return index


def _by_name(features: list[Feature]) -> dict[str, Feature]:
    index = {feature.name: feature for feature in features}
    assert len(index) == len(features), "feature names repeat within a tree"
    return index


def _qualified(family: Family, feature: Feature) -> str:
    return "::".join((family.tree, *feature.path))


def _variants(superset: Path, owner: str, variation: str) -> set[str]:
    code = _code(superset)
    owner_match = re.search(rf"\bpart def {owner}\b[^{{;]*\{{", code)
    assert owner_match, owner
    body, _end = _braced(code, owner_match.end() - 1)
    variation_match = re.search(rf"\bvariation part {variation}\b[^{{;]*\{{", body)
    assert variation_match, variation
    inner, _end = _braced(body, variation_match.end() - 1)
    # A variant is a part, or a reference part such as the AAOS SDV partner of middleware.
    return set(re.findall(r"\bvariant (?:ref )?part (\w+)", inner))


def _owned_metadata(body: str, metadata: str) -> list[dict[str, str]]:
    """The ``@<metadata> { name = "value"; }`` blocks that ``body`` owns directly, as attribute maps.

    Kernel metadata sits in the body of the element it annotates; a block
    nested in a member of that element annotates the member instead.
    """
    found = []
    for match in re.finditer(rf"@{metadata}\s*\{{", body):
        prefix = body[:match.start()]
        if prefix.count("{") != prefix.count("}"):
            continue
        inner, _end = _braced(body, match.end() - 1)
        found.append(dict(re.findall(r'(\w+) = "([^"]*)";', inner)))
    return found


#: Metadata applied from outside the annotated element: ``@M about X`` or ``metadata m : M about X``.
_METADATA_ABOUT = re.compile(r"(?:@\s*[\w:]+|\bmetadata\s+(?:\w+\s*)?:\s*[\w:]+)\s+about\b")


# -- the production surface (the switch, ADR 0022 step S6) ------------------------------------


def _glob(pattern: str) -> re.Pattern[str]:
    parts, index = [], 0
    while index < len(pattern):
        if pattern.startswith("**/", index):
            parts.append("(?:.*/)?")
            index += 3
        elif pattern.startswith("**", index):
            parts.append(".*")
            index += 2
        elif pattern[index] == "*":
            parts.append("[^/]*")
            index += 1
        else:
            parts.append(re.escape(pattern[index]))
            index += 1
    return re.compile("".join(parts) + r"\Z")


def _governed_deploy_paths() -> tuple[str, ...]:
    from deployment.ask_viewer.entrypoint import _GOVERNED_MODEL_PATHS

    return _GOVERNED_MODEL_PATHS


@pytest.fixture(scope="module")
def production_selection() -> dict[str, frozenset[str]]:
    """The repository-relative model files each production selector reads.

    The repository check and the R003 check of the model sync read the same
    roots; their fixture exclusion is tested on synthetic trees
    (``tests/test_check_repo.py``, ``tests/test_check_model_sync.py``).
    """
    from tools.sysml_html_viewer.model_parse import model_paths

    governed = subprocess.run(["git", "ls-files", "-z", "--", *_governed_deploy_paths()], cwd=ROOT,
                              capture_output=True, text=True, check=True).stdout.split("\0")
    return {
        "export (API baseline)": frozenset(source.path for source in BaselineManifest.discover(ROOT).sources
                                           if source.authority == "reviewed"),
        "licensed validation (validate_sysml)": frozenset(
            path.relative_to(ROOT).as_posix() for model_path in validate_sysml.MODEL_PATHS
            for path in validate_sysml.model_files(ROOT, model_path)),
        "naming (declarations)": frozenset(path.relative_to(ROOT).as_posix()
                                           for path in check_naming.iter_declaration_model_files()),
        "viewer": frozenset(path.relative_to(ROOT).as_posix() for path in model_paths(ROOT, DEFAULT_ROOTS)),
        "drift gate of the served model": frozenset(path for path in governed if path),
    }


@pytest.mark.parametrize("path", runner.AUTHORITY_SOURCES)
def test_every_authority_source_is_a_model_file_of_every_production_selector(
        path: str, production_selection: dict[str, frozenset[str]]) -> None:
    """Since the switch the feature models and the member configurations are model
    files of every production selector: the export, the licensed validation, the
    naming checks, the viewer and the drift gate of the served model."""
    model = Path(path)
    assert (ROOT / model).is_file(), path
    for roots in (REVIEWED_ROOTS, validate_sysml.MODEL_PATHS, check_repo.SYSML_MODEL_PATHS):
        assert any(model.is_relative_to(root) for root in roots), roots
    assert any((ROOT / model).is_relative_to(root) for root in check_naming.SYSML_MODEL_ROOTS)
    for selector, files in production_selection.items():
        assert path in files, selector
    assert not check_naming._is_exempt_sysml(ROOT / model)


@pytest.mark.parametrize("path", runner.SERIALIZED_FIXTURES)
def test_no_fixture_is_a_model_file_of_a_production_selector(
        path: str, production_selection: dict[str, frozenset[str]]) -> None:
    """The invalid configuration and the probes are fixtures: the PLE
    authority job validates, serializes and evaluates them, and no production
    selector reads them; the export (#405 R14), the licensed validation, the
    repository and naming checks, the viewer and the drift gate leave them out
    (#411 R5)."""
    from scripts import list_view_folders

    assert (ROOT / path).is_file(), path
    for selector, files in production_selection.items():
        assert path not in files, selector
    assert check_naming._is_exempt_sysml(ROOT / path)
    assert not any(path.startswith(folder + "/") for folder in list_view_folders.view_folders())
    assert not configurator.served_configuration({"source": path})


@pytest.mark.parametrize("path", runner.CONFIGURATIONS)
def test_the_configurator_projects_every_member_configuration(path: str) -> None:
    assert configurator.served_configuration({"source": path})


def test_the_licensed_validation_leaves_out_the_fixtures() -> None:
    """The check, the diagrams and the grid views of the licensed validation exclude
    the fixtures, as the wrapper does; the PLE authority job validates them."""
    steps = yaml.safe_load(_raw(".github/workflows/privileged-syside-validation.yml"))["jobs"]["syside-validation"]["steps"]
    commands = {}
    for step in steps:
        run = " ".join(re.sub(r"\\\n\s*", " ", step.get("run") or "").split())
        for command in ("syside check", "syside viz view", "syside table export"):
            if command in run:
                commands[command] = run
    assert sorted(commands) == ["syside check", "syside table export", "syside viz view"]
    for command, run in commands.items():
        assert '--exclude "**/fixtures/**"' in run, command
    assert validate_sysml.check_command("syside")[-2:] == ["--exclude", "**/fixtures/**"]


def test_the_pinned_library_is_the_one_pleml_dependency_of_the_api_baseline() -> None:
    from de4sdv.semantic import pleml_package

    pins = [dependency for dependency in PINNED_DEPENDENCIES if "pleml" in dependency.as_posix().lower()]
    assert pins == [pleml_package.LIBRARY_PATH]


@pytest.mark.parametrize("workflow", PRODUCTION_WORKFLOWS)
def test_production_workflows_trigger_on_the_pleml_files_and_read_them_through_their_roots(workflow: str) -> None:
    """A pull request that changes a PLEML file gets the licensed validation and the
    method check; no production workflow names a PLEML file, it reads the roots."""
    text = _raw(workflow)
    filters = (yaml.safe_load(text)[True].get("pull_request") or {}).get("paths") or []
    for path in PLEML_FILES:
        assert path not in text, (workflow, path)
        if filters:
            assert any(_glob(pattern).match(path) for pattern in filters), (workflow, path)


def test_the_runner_lists_every_pleml_file_and_only_those() -> None:
    present = {path.relative_to(ROOT).as_posix()
               for directory in (FEATURE_MODELS_DIR, CONFIGURATIONS_DIR)
               for path in (ROOT / directory).rglob("*.sysml")}
    assert present == set(PLEML_FILES)
    assert len(PLEML_FILES) == len(set(PLEML_FILES))
    assert set(runner.RECEIPT_FEATURE_MODELS) == {family.model.as_posix() for family in FAMILIES.values()}
    assert set(runner.FEATURE_MODELS) == {path.as_posix() for family in FAMILIES.values() for path in family.all_models}
    assert all("/fixtures/" in path for path in runner.SERIALIZED_FIXTURES)
    assert not any("/fixtures/" in path for path in runner.AUTHORITY_SOURCES)


def _tracked_models(root: Path = ROOT) -> list[str]:
    entries = subprocess.check_output(
        ["git", "ls-files", "--stage", "-z", "--", "*.sysml", "*.kerml"], cwd=root
    )
    paths = []
    for entry in filter(None, entries.split(b"\0")):
        metadata, raw_path = entry.split(b"\t", 1)
        mode, _, stage = metadata.split()
        path = os.fsdecode(raw_path)
        assert mode in {b"100644", b"100755"} and stage == b"0", f"expected regular Git file: {path}"
        paths.append(path)
    return paths


def test_import_inventory_includes_tracked_sysml_and_kerml(tmp_path: Path, monkeypatch) -> None:
    for key in list(os.environ):
        if key.startswith("GIT_"):
            monkeypatch.delenv(key)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    products = tmp_path / PLE / "product-models"
    products.mkdir(parents=True)
    models = ["product.sysml", "extra.kerml"]
    if os.name == "posix":
        models.extend(["probe\r.kerml", "probe\n.kerml"])
    for name in (*models, "notes.md", "untracked.sysml"):
        (products / name).write_text("private import PLEML::FCFGB;", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "--", *models, "notes.md"], cwd=products, check=True)
    assert set(_tracked_models(tmp_path)) == {
        (PLE / "product-models" / name).as_posix() for name in models
    }


def test_every_pleml_file_declares_one_unique_package() -> None:
    declaration = re.compile(r"^\s*(?:library\s+)?package\s+(\w+)\b", re.MULTILINE)
    owners: dict[str, list[str]] = {}
    for path in {*_tracked_models(), *PLEML_FILES}:
        for name in declaration.findall(strip_comments(_raw(path))):
            owners.setdefault(name, []).append(path)
    for path in PLEML_FILES:
        names = declaration.findall(strip_comments(_raw(path)))
        assert len(names) == 1, path
        assert owners[names[0]] == [path], names[0]


def test_only_authority_documents_and_generated_projections_import_pleml() -> None:
    """Authority documents import the library. Each unified projection imports only FCFGB."""
    products = committed_projections()
    assert products and sorted(products) == sorted(runner.CONFIGURATIONS)
    projected = {p.relative_to(ROOT).as_posix(): document for document, p in products.items()}
    tracked = set(_tracked_models())
    assert set(projected) <= tracked and set(projected).isdisjoint(PLEML_FILES)
    assert set(PLEML_FILES) <= tracked
    for path in sorted(tracked):
        code = code_with_offsets(_raw(path), keep_identifiers=True)
        imports = re.findall(r"\bimport\b\s*(?:all\b\s*)?(?:\bPLEML\b|'PLEML')", code)
        if path in PLEML_FILES:
            assert len(imports) == 1 and re.search(r"\bprivate\s+import\s+PLEML::\*;", code), path
        elif path in projected:
            # A header alone cannot grant an import to a wrapper or another configuration.
            [name] = _owned_metadata(_configuration_body(projected[path]), "ProductModelProjectionName")
            package = f"DE4SDV_{name['partDefinitionName']}ProductModel"
            assert len(imports) == 1 and re.match(
                rf"\s*package\s+{re.escape(package)}\s*\{{\s*private\s+import\s+PLEML::FCFGB;", code
            ), path
        else:
            assert not imports, path


def test_the_pleml_files_are_the_model_files_of_the_import_roots() -> None:
    """The confinement of step S1: the import roots of the package record hold exactly
    the files the authority job validates, the fixture included."""
    from de4sdv.semantic import pleml_package

    under = {path.relative_to(ROOT).as_posix() for root in pleml_package.IMPORT_ROOTS
             for path in (ROOT / root).rglob("*.sysml")}
    assert under == set(PLEML_FILES)
    assert not any(path.startswith("model-based-product-line-engineering/pleml-scope-alignment/")
                   for path in pleml_package.IMPORT_EXEMPTIONS), "S3 retired the PLE-S model and its exemption"


@pytest.mark.parametrize("path", PLEML_FILES)
def test_the_pleml_files_follow_the_naming_rules(path: str) -> None:
    text = _raw(path)
    assert check_naming.check_declaration_names_in_text(text, path) == []
    assert check_naming.check_identifier_tokens_in_text(text, path, ".sysml") == []




# -- the shape of the feature models ---------------------------------------------------------------


def test_the_yaml_product_line_layer_is_retired() -> None:
    """Since S7 no YAML catalogue and no Bill-of-Features exists; the evidence records are YAML."""
    assert not list((ROOT / FEATURE_MODELS_DIR).rglob("*.yaml"))
    assert {path.parent.relative_to(ROOT).as_posix() for path in (ROOT / CONFIGURATIONS_DIR).rglob("*.yaml")} <= {
        (CONFIGURATIONS_DIR / "evidence").as_posix()}


@pytest.mark.parametrize("name", FAMILIES)
def test_every_feature_has_one_feature_id_and_common_content_has_no_element(name: str) -> None:
    """Each feature carries one F- ID and every tree a PL- ID. A C- ID names a constraint only: common
    capabilities have no feature and no element (ADR 0022, decision 2)."""
    family = FAMILIES[name]
    tree_id, features = _tree(family)
    tree_ids = _tree_ids(family)
    assert tree_id in tree_ids and all(identifier.startswith("PL-") for identifier in tree_ids)
    _by_name(features)
    index = _by_id(features)
    assert all(identifier.startswith("F-") for identifier in index), sorted(index)
    constraint_ids = {constraint["id"] for feature in features for constraint in feature.constraints
                      if constraint["id"]}
    derivations = {dependency.short for dependency in _dependencies(family.model)
                   if dependency.metadata == "DerivedVariation"}
    assert all(identifier.startswith("D-") for identifier in derivations)
    assert set(re.findall(r"<'([^']+)'>", _family_code(family))) == {*tree_ids, *index, *constraint_ids, *derivations}
    assert all(identifier.startswith("C") for identifier in constraint_ids)


@pytest.mark.parametrize("name", FAMILIES)
def test_the_groups_and_multiplicities_keep_the_reviewed_shape(name: str) -> None:
    """A group member is a [0..1] feature with default null that subsets its group and is its sibling.
    A group is [1] (exactly one member) or [1..*] (at least one). Any other feature is a [1] grouping
    feature or a [0..1] optional feature with default null."""
    features = _tree(FAMILIES[name])[1]
    by_name = _by_name(features)
    groups = {feature.parent for feature in features if feature.parent}
    for feature in features:
        if feature.parent is not None:
            assert (feature.multiplicity, feature.default_null) == ("0..1", True), feature.id
            assert feature.path[:-1] == by_name[feature.parent].path[:-1], feature.id
        elif feature.name in groups:
            assert (feature.multiplicity, feature.default_null) in {("1", False), ("1..*", False)}, feature.id
        else:
            assert (feature.multiplicity, feature.default_null) in {("1", False), ("0..1", True)}, feature.id
    assert all(by_name[group].parent is None for group in groups), "a group member is no group"


def test_pedestrian_and_bicycle_detection_move_under_capabilities() -> None:
    index = _by_id(_tree(FAMILIES["sdv"])[1])
    for identifier in ("F-CAPABILITY-AEBS-PEDESTRIAN-DETECTION", "F-CAPABILITY-AEBS-BICYCLE-DETECTION"):
        assert index[identifier].path[:-1] == ("capabilities",)


@pytest.mark.parametrize("name", FAMILIES)
def test_every_feature_keeps_the_development_binding_time_and_no_implies_exists(name: str) -> None:
    code = _family_code(FAMILIES[name])
    for forbidden in ("bindingTime", "LifeCycleKind", "impliesFeatures", "ImpliesConstraint", "#featureConfiguration"):
        assert forbidden not in code, forbidden


@pytest.mark.parametrize("name", FAMILIES)
def test_unassigned_binding_time_marks_exactly_the_reviewed_features(name: str) -> None:
    family = FAMILIES[name]
    features = _tree(family)[1]
    assert {feature.id for feature in features if feature.unassigned} == UNASSIGNED[name]
    # A feature that a binding, a derived variation or a rule names has a decided binding time.
    named = {supplier for dependency in _dependencies(family.model) if dependency.metadata
             for supplier in dependency.suppliers}
    assert not any(_qualified(family, feature) in named for feature in features if feature.unassigned)


# -- constraints, the agreement check and the complement check ---------------------------------------


def _exclusions(by_name: dict[str, Feature]) -> list[tuple[Feature, dict]]:
    return [(feature, constraint) for feature in by_name.values() for constraint in feature.constraints
            if constraint["kind"] == "xorFeatures"]



def test_the_sdv_exclusions_are_the_reviewed_constraints() -> None:
    """C001, C003, C004 and C005 are exclusions, each owned by one choice and excluding choices of another
    group; C002 and C006 are dropped rules with no constraint (below). The four pair exclusions of Openpilot,
    Apollo, AutoE2E and VisionPilot carry no ID. Every SDV constraint is an exclusion or one of the reviewed
    requires constraints; no implies constraint exists."""
    by_name = _by_name(_tree(FAMILIES["sdv"])[1])
    identified = {constraint["id"]: (owner.name, set(constraint["operands"]))
                  for owner, constraint in _exclusions(by_name) if constraint["id"]}
    assert identified == SDV_EXCLUSIONS
    for identifier, (owner, excluded) in identified.items():
        group = by_name[owner].parent
        assert group and all(by_name[name].parent not in (None, group) for name in excluded), identifier
    kinds = Counter(constraint["kind"] for feature in by_name.values() for constraint in feature.constraints)
    assert kinds == {"xorFeatures": len(SDV_EXCLUSIONS) + 4, "requiresFeatures": len(SDV_REQUIRES)}, kinds


def test_the_sdv_requires_constraints_are_the_reviewed_constraints() -> None:
    """C007 to C009 and C011 (INC-MW-011 phase 9), C012, C013 (INC-DRIVING-001 phase 9) and C014, C015
    (INC-DRIVING-002 phase 9) are requires constraints, each with its constraint ID, owned by one choice of a group
    and requiring one choice of another group: the guest side, its hypervisor, the AAOS SDV partner, Autoware's
    Linux, AutoE2E's camera and Linux, and VisionPilot's camera and Linux. C010, the HMI display's, went with ADR
    0026 (decision 3)."""
    by_name = _by_name(_tree(FAMILIES["sdv"])[1])
    identified = {constraint["id"]: (owner.name, set(constraint["operands"]))
                  for owner in by_name.values() for constraint in owner.constraints
                  if constraint["kind"] == "requiresFeatures"}
    assert identified == SDV_REQUIRES
    for identifier, (owner, required) in identified.items():
        [operand] = required
        assert by_name[operand].parent not in (None, by_name[owner].parent), identifier
        assert by_name[owner].parent, identifier


def test_every_constraint_operand_names_a_feature_its_owner_can_see() -> None:
    """A same-tree operand resolves in its owner's enclosing namespace, and a cross-tree operand
    qualifies through an explicitly imported sibling feature tree definition (ADR 0029)."""
    for name, family in FAMILIES.items():
        by_name = _by_name(_tree(family)[1])
        for owner in by_name.values():
            for constraint in owner.constraints:
                for written, operand in zip(constraint["written"], constraint["operands"]):
                    target = by_name[operand]
                    if target.tree_def == owner.tree_def:
                        path = target.path
                        assert path[-len(written):] == written, (name, constraint["name"], written)
                        scope = path[:-len(written)]
                        assert owner.path[:len(scope)] == scope, (name, constraint["name"], written)
                    else:
                        assert target.tree_def in family.sub_trees, (name, constraint["name"], written)
                        assert written == (target.tree_def, target.name), (name, constraint["name"], written)
                        target_pkg, _target_path = family.sub_trees[target.tree_def]
                        assert owner.source is not None
                        assert f"private import {target_pkg}::{target.tree_def};" in _code(owner.source), (
                            name, constraint["name"], written
                        )
    hmi_display = _by_name(_tree(FAMILIES["sdv"])[1])["hmiDisplay"]
    assert hmi_display.constraints == []


def test_sdv_product_line_composes_connected_system1_sub_trees_without_empty_trees() -> None:
    """ADR 0029 decision D5: SDVProductLineFeatureTree composes the platform-stack, sensing, and
    stakeholder-capability sub-trees, cross-tree constraints link PlatformStackFeatureTree to
    VehicleSensingFeatureTree, and no empty common-core subsystem tree exists."""
    family = FAMILIES["sdv"]
    features = _tree(family)[1]
    by_name = _by_name(features)
    composed = {f.name: f.composed_sub_tree for f in features if f.composed_sub_tree}
    assert composed == {
        "platformStack": "PlatformStackFeatureTree",
        "sensingBoundary": "VehicleSensingFeatureTree",
        "capabilities": "VehicleCapabilitiesFeatureTree",
    }
    for sub_def in family.sub_trees:
        owned = [f for f in features if f.tree_def == sub_def]
        assert owned, f"empty sub-tree {sub_def}"
    cross_tree = {
        constraint["id"]: (owner.tree_def, constraint["written"])
        for owner in features
        for constraint in owner.constraints
        for operand in constraint["operands"]
        if by_name[operand].tree_def != owner.tree_def
    }
    assert cross_tree == {
        "C012": ("PlatformStackFeatureTree", (("VehicleSensingFeatureTree", "camera"),)),
        "C014": ("PlatformStackFeatureTree", (("VehicleSensingFeatureTree", "camera"),)),
    }


def test_system2_engineering_tree_stays_strictly_isolated_from_system1() -> None:
    """ADR 0029 decision D5: System 2 engineering execution environments never link to System 1 trees."""
    eng = FAMILIES["engineering"]
    eng_code = _code(eng.model)
    system1_packages = {
        FAMILIES["sdv"].package,
        FAMILIES["vehicle"].package,
        *(pkg for pkg, _path in FAMILIES["sdv"].sub_trees.values()),
    }
    system1_trees = {FAMILIES["sdv"].tree, FAMILIES["vehicle"].tree, *FAMILIES["sdv"].sub_trees}
    for token in (*system1_packages, *system1_trees):
        assert token not in eng_code, f"System 2 tree references System 1 {token}"
    for name in ("sdv", "vehicle"):
        s1_code = _family_code(FAMILIES[name])
        assert eng.package not in s1_code and eng.tree not in s1_code, name


#: The interface usages of SDVPlatformStack after the W1 re-wiring of INC-MW-011 phase 9: (first end,
#: second end). S-CORE and AUTOSAR Adaptive connect to the main-side OS through their variants, the guest
#: middleware to the guest OS, and only the guest OS to the guest port of the hypervisor.
SUPERSET_WIRING = {
    "applicationMiddlewareBoundary": ("vehicleApplication.middlewarePort", "applicationMiddlewareAdapter.applicationPort"),
    "adapterMiddlewareBoundary": ("applicationMiddlewareAdapter.middlewarePort", "middleware.applicationPort"),
    "eclipseSCOREOSBoundary": ("middleware::eclipseSCORE.osPort", "osPlatform.middlewarePort"),
    "autosarAdaptiveOSBoundary": ("middleware::autosarAdaptive.osPort", "osPlatform.middlewarePort"),
    "guestMiddlewareOSBoundary": ("guestMiddleware.osPort", "guestOSPlatform.middlewarePort"),
    "guestOSHypervisorBoundary": ("guestOSPlatform.hypervisorPort", "hypervisor.guestPort"),
    "hypervisorHardwareBoundary": ("hypervisor.hypervisorPort", "hardware.hypervisorPort"),
}


def test_the_superset_wiring_says_where_each_layer_runs() -> None:
    """W1: no projection says that AAOS SDV runs on the main side, or that the main side is a KVM guest. The
    projections inherit the interfaces of SDVPlatformStack, so the superset may connect the middleware that
    the vehicle application integrates with to the main-side OS only through the variants that run there,
    and only the guest OS to the guest port. The AAOS SDV partner refers to the guest's AAOS SDV, so a
    product model holds one AAOS SDV instance."""
    code = _code(SUPERSETS["DE4SDV_SDVPlatformStack"])
    owner = re.search(r"\bpart def SDVPlatformStack\b[^{;]*\{", code)
    assert owner
    body, _end = _braced(code, owner.end() - 1)
    wiring = {match[1]: (match[2], match[3]) for match in re.finditer(
        r"\binterface (\w+) : \w+\s+connect ([\w:.]+) to ([\w:.]+);", body)}
    assert len(wiring) == len(re.findall(r"\binterface\b", body)), "an unreviewed interface form"
    assert wiring == SUPERSET_WIRING
    ends = [end for pair in wiring.values() for end in pair]
    assert "osPlatform.hypervisorPort" not in ends, "the main-side OS is not connected to the guest port"
    assert not any(end.startswith("middleware.") and other.startswith("osPlatform.")
                   for end, other in wiring.values()), "the partner middleware has no unconditional main-side OS"
    middleware = re.search(r"\bvariation part middleware\b[^{;]*\{", body)
    assert middleware
    variants, _end = _braced(body, middleware.end() - 1)
    assert re.findall(r"\bvariant ref part (\w+) : (\w+) references ([\w:]+);", variants) == [
        ("androidSDV", "AndroidSDVMiddleware", "guestMiddleware::androidSDV")]
    for variation, expected in (("guestOSPlatform", {"android", "none"}), ("guestMiddleware", {"androidSDV", "none"})):
        assert _variants(SUPERSETS["DE4SDV_SDVPlatformStack"], "SDVPlatformStack", variation) == expected


_STACK = "DE4SDV_SDVPlatformStack::SDVPlatformStack"
_ADAPTER = "applicationMiddlewareAdapter"
_GUEST_ROLES = {
    "cockpitDisplayEndpoint": ("vehicleApplication", "visionPilot", "visionPilotAAOS"),
    "guestDeliveryEndpoint": ("middleware", "eclipseSCORE", "scoreToAAOS"),
}


def test_the_derived_variations_and_their_rules_target_the_superset_and_no_binding() -> None:
    family = FAMILIES["sdv"]
    dependencies = _dependencies(family.model)
    source = f"{family.tree}::platformStack"
    expected = {
        _ADAPTER: ("D-ASSET-APPLICATION-MIDDLEWARE-ADAPTER", "vehicleApplication", "middleware"),
        "cockpitDisplayEndpoint": ("D-ASSET-COCKPIT-DISPLAY-ENDPOINT", "vehicleApplication", "guestMiddleware"),
        "guestDeliveryEndpoint": ("D-ASSET-GUEST-DELIVERY-ENDPOINT", "middleware", "guestMiddleware"),
    }
    derived = [d for d in dependencies if d.metadata == "DerivedVariation"]
    assert Counter((d.short, d.client, tuple(sorted(d.suppliers))) for d in derived) == Counter(
        (short, f"{_STACK}::{role}", tuple(sorted((f"{source}::{left}", f"{source}::{right}"))))
        for role, (short, left, right) in expected.items())
    rules = [dependency for dependency in dependencies if dependency.metadata == "DerivationRule"]
    assert rules and not any(rule.short for rule in rules)
    assert {rule.client.rsplit("::", 1)[0] for rule in rules} == {d.client for d in derived}
    for role in expected:
        variants = _variants(SUPERSETS["DE4SDV_SDVPlatformStack"], "SDVPlatformStack", role)
        assert {rule.client.rsplit("::", 1)[1] for rule in _rules(family, role)} == variants
        assert not any(d.client.startswith(f"{_STACK}::{role}") for d in dependencies
                       if d.metadata == "FeatureBinding")


@pytest.mark.parametrize("role", _GUEST_ROLES)
def test_the_guest_endpoint_refers_to_the_selected_guest_only(role: str) -> None:
    """The two roles share an existing AAOS SDV; neither adds a second middleware."""
    _, _, endpoint = _GUEST_ROLES[role]
    code = _code(SUPERSETS["DE4SDV_SDVPlatformStack"])
    [owner] = re.finditer(r"\bpart def SDVPlatformStack\s*\{", code)
    body, _ = _braced(code, owner.end() - 1)
    matches = list(re.finditer(rf"\bvariation part {role}\s*:\s*MiddlewareLayer\s*\{{", body))
    assert len(matches) == 1, role
    assert body[:matches[0].start()].count("{") == body[:matches[0].start()].count("}")
    variants, _ = _braced(body, matches[0].end() - 1)
    assert " ".join(variants.split()) == (
        f"variant ref part {endpoint} : AndroidSDVMiddleware references guestMiddleware::androidSDV; "
        "variant part none[0];")


@pytest.mark.parametrize("role", _GUEST_ROLES)
def test_each_guest_pair_derives_exactly_the_intended_endpoint(role: str) -> None:
    family = FAMILIES["sdv"]
    group, trigger, endpoint = _GUEST_ROLES[role]
    features = _tree(family)[1]
    left = [f for f in features if f.parent == group]
    right = [f for f in features if f.parent == "guestMiddleware"]
    assert len(left) == (5 if group == "vehicleApplication" else 4) and len(right) == 2
    assert trigger in {f.name for f in left} and {f.name for f in right} == {"guestAndroidSDV", "noGuestMiddleware"}
    expected = Counter()
    for first, guest in itertools.product(left, right):
        variant = endpoint if first.name == trigger and guest.name == "guestAndroidSDV" else "none"
        premises = tuple(sorted((_qualified(family, first), _qualified(family, guest))))
        expected[premises, f"{_STACK}::{role}::{variant}"] += 1
    assert Counter((tuple(sorted(r.suppliers)), r.client) for r in _rules(family, role)) == expected


def test_the_agreement_check_covers_all_twenty_pairs_exactly_once() -> None:
    family = FAMILIES["sdv"]
    by_name = _by_name(_tree(family)[1])
    applications = {_qualified(family, feature) for feature in by_name.values() if feature.parent == "vehicleApplication"}
    middlewares = {_qualified(family, feature) for feature in by_name.values() if feature.parent == "middleware"}
    rules = _rules(family, _ADAPTER)
    covered: dict[tuple[str, str], list[str]] = {}
    for rule in rules:
        assert len(rule.suppliers) == 2, rule.name
        application, middleware = rule.suppliers
        assert application in applications and middleware in middlewares, rule.name
        covered.setdefault((application, middleware), []).append(f"rule {rule.name}")
    exclusion_owners = 0
    for owner, constraint in _exclusions(by_name):
        if _qualified(family, owner) not in applications:
            continue
        exclusion_owners += 1
        assert constraint["id"] is None, constraint["name"]
        for name in constraint["operands"]:
            assert _qualified(family, by_name[name]) in middlewares, name
            covered.setdefault((_qualified(family, owner), _qualified(family, by_name[name])),
                               []).append(f"exclusion {constraint['name']}")
    every = {(application, middleware) for application in applications for middleware in middlewares}
    assert len(every) == 20 and set(covered) == every
    assert all(len(statements) == 1 for statements in covered.values()), covered
    assert sum(1 for statements in covered.values() if statements[0].startswith("rule")) == len(rules) == 10
    assert exclusion_owners == 4


def _rationale(raw: str, owner: str) -> str:
    """The doc of the exclusion with short name ``owner``, or the comment about the feature ``owner``."""
    for pattern in (rf"assert constraint <'{owner}'> \w+ :> xorFeatures \{{\s*doc /\*(.*?)\*/",
                    rf"comment about [\w:]+::{owner}\s*/\*(.*?)\*/"):
        if (match := re.search(pattern, raw, re.DOTALL)) is not None:
            return " ".join(line.strip().lstrip("*").strip() for line in match[1].splitlines()).strip()
    raise AssertionError(f"no rationale for {owner}")


def complement_violations(options: set[str], allowed: dict[str, set[str]], exclusions: dict[str, set[str]]) -> list[str]:
    """The complement check: each rule's exclusion set equals its allowed list's complement.

    ``options`` are the operating-system features, ``allowed`` maps a rule to its
    reviewed allowed list and ``exclusions`` to the operating systems its premise
    excludes. A new option outside a list makes the check fail.
    """
    violations = []
    for rule, names in sorted(allowed.items()):
        if not names <= options:
            violations.append(f"{rule}: the allowed list names unknown options {sorted(names - options)}")
        complement = options - names
        if exclusions.get(rule, set()) != complement:
            violations.append(f"{rule}: excludes {sorted(exclusions.get(rule, set()))}, complement is {sorted(complement)}")
    return violations




def _complement_inputs():
    """The main-side operating-system options, the reviewed allowed list of each rule as its rationale
    records it, and the operating systems the rule's premise excludes. The guest operating systems are
    another group: C007 and C008 state their rules exactly, so they need no allowed list."""
    by_name = _by_name(_tree(FAMILIES["sdv"])[1])
    raw = _family_raw(FAMILIES["sdv"])
    options = {feature.name for feature in by_name.values() if feature.parent == "operatingSystem"}
    allowed: dict[str, set[str]] = {}
    exclusions: dict[str, set[str]] = {}
    for rule, where in ALLOWED_LIST_RULES.items():
        lists = ALLOWED_LIST.findall(_rationale(raw, where))
        assert len(lists) == 1, rule
        allowed[rule] = {name.strip() for name in lists[0].split(",")}
        if where == rule:
            [premise] = [owner for owner, constraint in _exclusions(by_name) if constraint["id"] == rule]
        else:
            premise = by_name[where]
        exclusions[rule] = {name for constraint in premise.constraints if constraint["kind"] == "xorFeatures"
                            for name in constraint["operands"] if name in options}
    return options, allowed, exclusions


def test_each_exclusion_set_is_the_complement_of_its_reviewed_allowed_list() -> None:
    options, allowed, exclusions = _complement_inputs()
    assert options == {"linux", "android", "qnx"}
    assert sorted(allowed) == ["C001", "C002", "C003"]
    assert complement_violations(options, allowed, exclusions) == []
    assert exclusions["C002"] == set(), "the dropped rule owns no exclusion of an operating system"
    # Since INC-MW-011 phase 9 the AAOS SDV partner runs in the guest (C009), and the rationale says so.
    rationale = _rationale(_raw(FAMILIES["sdv"].model), "androidSDV")
    assert "runs in the guest (C009)" in rationale and "main side" in rationale


def test_the_complement_check_fails_when_an_operating_system_option_is_added() -> None:
    options, allowed, exclusions = _complement_inputs()
    violations = complement_violations(options | {"automotiveGradeLinux"}, allowed, exclusions)
    assert [violation.split(":")[0] for violation in violations] == ["C001", "C002", "C003"]
def test_the_dropped_rules_keep_their_rationale_in_the_model() -> None:
    raw = _raw(FAMILIES["sdv"].model)
    assert "Dropped rule C002" in _rationale(raw, "androidSDV")
    assert "Dropped rule C006" in _rationale(raw, "pedestrianDetection")
    assert "Removed rule C010" in _rationale(raw, "hmiDisplay")


def test_the_hmi_display_comment_states_its_common_content() -> None:
    """ADR 0026: every member selects the display, it corresponds to the common content, but the VisionPilot
    display is not a universal realization. C010 is gone, and its ID is not re-used."""
    rationale = _rationale(_raw(FAMILIES["sdv"].model), "hmiDisplay")
    for phrase in ("Every member configuration selects it", "corresponds to the common content driverHMIDisplay",
                   "The VisionPilot display does not resolve the common selection", "Removed rule C010",
                   "its ID is not re-used"):
        assert phrase in rationale, phrase
    for stale in ("distinguishes no governed member", "no governed-scope element",
                  "not in the governed scope"):
        assert stale not in rationale, stale
    assert not re.search(r"<'C010'>", _code(FAMILIES["sdv"].model))



@pytest.mark.parametrize("name", ["engineering", "vehicle"])
def test_the_environment_constraints_are_requires_constraints_between_choices(name: str) -> None:
    """Each constraint of an execution-environment family is a requires constraint with the family's
    C-ENG- or C-VEHICLE- ID, owned by a choice and requiring one choice of another group."""
    features = _tree(FAMILIES[name])[1]
    by_name = _by_name(features)
    prefix = {"engineering": "C-ENG-", "vehicle": "C-VEHICLE-"}[name]
    constraints = [(feature, constraint) for feature in features for constraint in feature.constraints]
    assert constraints and len({constraint["id"] for _owner, constraint in constraints}) == len(constraints)
    for owner, constraint in constraints:
        assert constraint["kind"] == "requiresFeatures" and constraint["id"].startswith(prefix), constraint
        [operand] = constraint["operands"]
        assert owner.parent and by_name[operand].parent not in (None, owner.parent), constraint["id"]


# -- the closed world, evaluated ------------------------------------------------------------------


def _structural_selections(features: list[Feature]) -> list[set[str]]:
    """Every structurally valid selection of a feature model, as the names of the selected features.

    One member per [1] group, a non-empty subset of the members of a [1..*] group, and both states of
    each optional feature outside a group; every feature with a lower bound of one is selected.
    Structurally invalid selections are outside the enumeration: an exclusion presumes the
    exactly-one structure of its group.
    """
    groups: dict[str, list[str]] = {}
    for feature in features:
        if feature.parent:
            groups.setdefault(feature.parent, []).append(feature.name)
    axes = []
    for feature in features:
        if feature.name in groups:
            names = groups[feature.name]
            axes.append([{name} for name in names] if feature.multiplicity == "1" else
                        [set(subset) for size in range(1, len(names) + 1)
                         for subset in itertools.combinations(names, size)])
        elif feature.parent is None and feature.multiplicity == "0..1":
            axes.append([set(), {feature.name}])
    selected = {feature.name for feature in features if not feature.multiplicity.startswith("0")}
    return [selected.union(*choice) for choice in itertools.product(*axes)]


def _model_verdict(features: list[Feature], rules: list[Dependency], selected: set[str]) -> tuple[bool, frozenset, bool, str | None]:
    """(valid, constraint IDs, pair exclusion, derived variant) by the model's own semantics.

    A ``[1]`` group needs exactly one selected member and a ``[1..*]`` group
    at least one. An exclusion of a selected owner fails when it selects an
    excluded feature, a requires constraint when it misses a required one;
    an exclusion without an ID is a pair exclusion. A valid configuration
    then derives one variant per derived variation. Report the adapter in the
    verdict table and check the two guest roles separately for each pair.
    """
    by_name = _by_name(features)
    reasons: set[str] = set()
    for group in {feature.parent for feature in features if feature.parent}:
        count = sum(feature.name in selected for feature in features if feature.parent == group)
        lower, _, upper = by_name[group].multiplicity.partition("..")
        if count < int(lower) or (upper != "*" and count > int(upper or lower)):
            reasons.add(f"group {group}")
    for feature in features:
        if feature.name in selected:
            for constraint in feature.constraints:
                operands = set(constraint["operands"])
                if (constraint["kind"] == "xorFeatures" and operands & selected
                        or constraint["kind"] == "requiresFeatures" and not operands <= selected):
                    reasons.add(constraint["id"] or f"pair {feature.name}")
    variant = None
    if rules and not reasons:
        for role in (_ADAPTER, *_GUEST_ROLES):
            matching = [rule for rule in rules if rule.client.rsplit("::", 1)[0] == f"{_STACK}::{role}"
                        and all(premise.rsplit("::", 1)[1] in selected for premise in rule.suppliers)]
            if len(matching) != 1:
                reasons.add("no rule" if not matching else "several rules")
            elif role == _ADAPTER:
                variant = matching[0].client.rsplit("::", 1)[1]
    ids = frozenset(reason for reason in reasons if " " not in reason and reason != "no rule")
    return not reasons, ids, any(reason.startswith("pair ") for reason in reasons), variant



#: The verdicts of the closed world on every structurally valid selection, (valid, constraint IDs, pair
#: exclusion, derived adapter) -> count: a reviewed table. Until S7 a test compared each selection with the
#: configurator's verdict on the YAML catalogue. The SDV table changed with the two-sided tree of INC-MW-011
#: phase 9, and the test computes it with the lexical model above, over the model text only. On 2026-10-22,
#: in the phase-9 review, a one-off run of the DE4SDV evaluator over a hand-built synthetic mirror of the
#: tree (revision 1fb1250f) agreed with it selection by selection. That run is not in the repository, and CI
#: does not repeat it. Since ADR 0026 removed C010 (decision 3), the display is free in every selection, and of
#: the 215,040 SDV selections 26,976 are valid, in 162 buckets: 218 valid platform and display selections of
#: the three earlier applications, each with the 112 choices of the sensors and the four other capabilities,
#: which no constraint names, and 20 valid AutoE2E platform and display selections (Linux, C013; Eclipse
#: S-CORE, the one pair with a rule), each with the 4 sensor choices that keep the camera (C012) and the 16
#: choices of the four other capabilities. VisionPilot adds the same 20 x 4 x 16 = 1,280 valid selections
#: (C014, C015 and its one rule with Eclipse S-CORE). With C010 (INC-DRIVING-002 phase 9) the figures were
#: 17,680 valid selections in 268 buckets, 143 and 13 platform and display selections.
CLOSED_WORLD = {
    "sdv": {
        (False, ('C001', 'C007'), False, None): 896,
        (False, ('C001', 'C007', 'C011'), False, None): 448,
        (False, ('C001', 'C007', 'C012', 'C013'), False, None): 192,
        (False, ('C001', 'C007', 'C013'), False, None): 256,
        (False, ('C001', 'C007', 'C014', 'C015'), False, None): 192,
        (False, ('C001', 'C007', 'C015'), False, None): 256,
        (False, ('C001', 'C008'), False, None): 1792,
        (False, ('C001', 'C008', 'C011'), False, None): 896,
        (False, ('C001', 'C008', 'C012', 'C013'), False, None): 384,
        (False, ('C001', 'C008', 'C013'), False, None): 512,
        (False, ('C001', 'C008', 'C014', 'C015'), False, None): 384,
        (False, ('C001', 'C008', 'C015'), False, None): 512,
        (False, ('C001', 'C011'), False, None): 2240,
        (False, ('C001', 'C012', 'C013'), False, None): 960,
        (False, ('C001', 'C013'), False, None): 1280,
        (False, ('C001', 'C014', 'C015'), False, None): 960,
        (False, ('C001', 'C015'), False, None): 1280,
        (False, ('C001',), False, None): 4480,
        (False, ('C003', 'C007'), True, None): 896,
        (False, ('C003', 'C007', 'C011'), False, None): 448,
        (False, ('C003', 'C007', 'C012', 'C013'), True, None): 192,
        (False, ('C003', 'C007', 'C013'), True, None): 256,
        (False, ('C003', 'C007', 'C014', 'C015'), True, None): 192,
        (False, ('C003', 'C007', 'C015'), True, None): 256,
        (False, ('C003', 'C008'), True, None): 1792,
        (False, ('C003', 'C008', 'C011'), False, None): 896,
        (False, ('C003', 'C008', 'C012', 'C013'), True, None): 384,
        (False, ('C003', 'C008', 'C013'), True, None): 512,
        (False, ('C003', 'C008', 'C014', 'C015'), True, None): 384,
        (False, ('C003', 'C008', 'C015'), True, None): 512,
        (False, ('C003', 'C011'), False, None): 2240,
        (False, ('C003', 'C012', 'C013'), True, None): 960,
        (False, ('C003', 'C013'), True, None): 1280,
        (False, ('C003', 'C014', 'C015'), True, None): 960,
        (False, ('C003', 'C015'), True, None): 1280,
        (False, ('C003',), True, None): 4480,
        (False, ('C004', 'C008'), False, None): 896,
        (False, ('C004', 'C008'), True, None): 896,
        (False, ('C004', 'C008', 'C011'), False, None): 896,
        (False, ('C004', 'C008', 'C012', 'C013'), False, None): 96,
        (False, ('C004', 'C008', 'C012', 'C013'), True, None): 288,
        (False, ('C004', 'C008', 'C013'), False, None): 128,
        (False, ('C004', 'C008', 'C013'), True, None): 384,
        (False, ('C004', 'C008', 'C014', 'C015'), False, None): 96,
        (False, ('C004', 'C008', 'C014', 'C015'), True, None): 288,
        (False, ('C004', 'C008', 'C015'), False, None): 128,
        (False, ('C004', 'C008', 'C015'), True, None): 384,
        (False, ('C004', 'C009'), True, None): 896,
        (False, ('C004', 'C009', 'C011'), False, None): 448,
        (False, ('C004', 'C009', 'C012', 'C013'), True, None): 192,
        (False, ('C004', 'C009', 'C013'), True, None): 256,
        (False, ('C004', 'C009', 'C014', 'C015'), True, None): 192,
        (False, ('C004', 'C009', 'C015'), True, None): 256,
        (False, ('C004', 'C011'), False, None): 2240,
        (False, ('C004', 'C012', 'C013'), False, None): 288,
        (False, ('C004', 'C012', 'C013'), True, None): 672,
        (False, ('C004', 'C013'), False, None): 384,
        (False, ('C004', 'C013'), True, None): 896,
        (False, ('C004', 'C014', 'C015'), False, None): 288,
        (False, ('C004', 'C014', 'C015'), True, None): 672,
        (False, ('C004', 'C015'), False, None): 384,
        (False, ('C004', 'C015'), True, None): 896,
        (False, ('C004',), False, None): 2688,
        (False, ('C004',), True, None): 1792,
        (False, ('C005', 'C008'), False, None): 896,
        (False, ('C005', 'C008'), True, None): 896,
        (False, ('C005', 'C008', 'C011'), False, None): 896,
        (False, ('C005', 'C008', 'C012', 'C013'), False, None): 96,
        (False, ('C005', 'C008', 'C012', 'C013'), True, None): 288,
        (False, ('C005', 'C008', 'C013'), False, None): 128,
        (False, ('C005', 'C008', 'C013'), True, None): 384,
        (False, ('C005', 'C008', 'C014', 'C015'), False, None): 96,
        (False, ('C005', 'C008', 'C014', 'C015'), True, None): 288,
        (False, ('C005', 'C008', 'C015'), False, None): 128,
        (False, ('C005', 'C008', 'C015'), True, None): 384,
        (False, ('C005', 'C009'), True, None): 896,
        (False, ('C005', 'C009', 'C011'), False, None): 448,
        (False, ('C005', 'C009', 'C012', 'C013'), True, None): 192,
        (False, ('C005', 'C009', 'C013'), True, None): 256,
        (False, ('C005', 'C009', 'C014', 'C015'), True, None): 192,
        (False, ('C005', 'C009', 'C015'), True, None): 256,
        (False, ('C005', 'C011'), False, None): 2240,
        (False, ('C005', 'C012', 'C013'), False, None): 288,
        (False, ('C005', 'C012', 'C013'), True, None): 672,
        (False, ('C005', 'C013'), False, None): 384,
        (False, ('C005', 'C013'), True, None): 896,
        (False, ('C005', 'C014', 'C015'), False, None): 288,
        (False, ('C005', 'C014', 'C015'), True, None): 672,
        (False, ('C005', 'C015'), False, None): 384,
        (False, ('C005', 'C015'), True, None): 896,
        (False, ('C005',), False, None): 2688,
        (False, ('C005',), True, None): 1792,
        (False, ('C007', 'C009'), False, None): 224,
        (False, ('C007', 'C009'), True, None): 1600,
        (False, ('C007', 'C009', 'C011'), False, None): 448,
        (False, ('C007', 'C009', 'C012'), True, None): 96,
        (False, ('C007', 'C009', 'C012', 'C013'), True, None): 192,
        (False, ('C007', 'C009', 'C013'), True, None): 256,
        (False, ('C007', 'C009', 'C014'), True, None): 96,
        (False, ('C007', 'C009', 'C014', 'C015'), True, None): 192,
        (False, ('C007', 'C009', 'C015'), True, None): 256,
        (False, ('C007', 'C011'), False, None): 2240,
        (False, ('C007', 'C012'), False, None): 192,
        (False, ('C007', 'C012'), True, None): 480,
        (False, ('C007', 'C012', 'C013'), False, None): 192,
        (False, ('C007', 'C012', 'C013'), True, None): 768,
        (False, ('C007', 'C013'), False, None): 256,
        (False, ('C007', 'C013'), True, None): 1024,
        (False, ('C007', 'C014'), False, None): 192,
        (False, ('C007', 'C014'), True, None): 480,
        (False, ('C007', 'C014', 'C015'), False, None): 192,
        (False, ('C007', 'C014', 'C015'), True, None): 768,
        (False, ('C007', 'C015'), False, None): 256,
        (False, ('C007', 'C015'), True, None): 1024,
        (False, ('C007',), False, None): 6560,
        (False, ('C007',), True, None): 4416,
        (False, ('C008', 'C011'), False, None): 3584,
        (False, ('C008', 'C012'), False, None): 384,
        (False, ('C008', 'C012'), True, None): 1152,
        (False, ('C008', 'C012', 'C013'), False, None): 192,
        (False, ('C008', 'C012', 'C013'), True, None): 1344,
        (False, ('C008', 'C013'), False, None): 256,
        (False, ('C008', 'C013'), True, None): 1792,
        (False, ('C008', 'C014'), False, None): 384,
        (False, ('C008', 'C014'), True, None): 1152,
        (False, ('C008', 'C014', 'C015'), False, None): 192,
        (False, ('C008', 'C014', 'C015'), True, None): 1344,
        (False, ('C008', 'C015'), False, None): 256,
        (False, ('C008', 'C015'), True, None): 1792,
        (False, ('C008',), False, None): 11776,
        (False, ('C008',), True, None): 10240,
        (False, ('C009', 'C011'), False, None): 2240,
        (False, ('C009', 'C012'), True, None): 672,
        (False, ('C009', 'C012', 'C013'), True, None): 960,
        (False, ('C009', 'C013'), True, None): 1280,
        (False, ('C009', 'C014'), True, None): 672,
        (False, ('C009', 'C014', 'C015'), True, None): 960,
        (False, ('C009', 'C015'), True, None): 1280,
        (False, ('C009',), False, None): 1568,
        (False, ('C009',), True, None): 9408,
        (False, ('C011',), False, None): 5824,
        (False, ('C012', 'C013'), False, None): 384,
        (False, ('C012', 'C013'), True, None): 2112,
        (False, ('C012',), False, None): 960,
        (False, ('C012',), True, None): 2208,
        (False, ('C013',), False, None): 512,
        (False, ('C013',), True, None): 2816,
        (False, ('C014', 'C015'), False, None): 384,
        (False, ('C014', 'C015'), True, None): 2112,
        (False, ('C014',), False, None): 960,
        (False, ('C014',), True, None): 2208,
        (False, ('C015',), False, None): 512,
        (False, ('C015',), True, None): 2816,
        (False, (), True, None): 15296,
        (True, (), False, 'apolloToSCORE'): 3136,
        (True, (), False, 'autoE2EToSCORE'): 1280,
        (True, (), False, 'autowareToAAOSSDV'): 672,
        (True, (), False, 'autowareToAUTOSAR'): 2240,
        (True, (), False, 'autowareToSCORE'): 2240,
        (True, (), False, 'none'): 12992,
        (True, (), False, 'openpilotToSCORE'): 3136,
        (True, (), False, 'visionPilotToSCORE'): 1280,
    },
    "engineering": {
        (False, ('C-ENG-AOSP-HOST-REQUIRES-LINUX-X86-64', 'C-ENG-AOSP-HOST-REQUIRES-NESTED-KVM'), False, None): 4,
        (False, ('C-ENG-AOSP-HOST-REQUIRES-LINUX-X86-64',), False, None): 2,
        (False, ('C-ENG-AOSP-HOST-REQUIRES-NESTED-KVM',), False, None): 2,
        (False, ('C-ENG-APPLE-REQUIRES-MACOS', 'C-ENG-APPLE-REQUIRES-VIRTUAL-LINUX-OCI'), False, None): 4,
        (False, ('C-ENG-APPLE-REQUIRES-MACOS',), False, None): 2,
        (False, ('C-ENG-APPLE-REQUIRES-VIRTUAL-LINUX-OCI',), False, None): 2,
        (False, ('C-ENG-JETSON-REQUIRES-NATIVE-OCI', 'C-ENG-JETSON-REQUIRES-TEGRA-LINUX'), False, None): 4,
        (False, ('C-ENG-JETSON-REQUIRES-NATIVE-OCI',), False, None): 2,
        (False, ('C-ENG-JETSON-REQUIRES-TEGRA-LINUX',), False, None): 2,
        (True, (), False, None): 3,
    },
    "vehicle": {
        (False, ('C-VEHICLE-NATIVE-ZEPHYR-REQUIRES-NXP', 'C-VEHICLE-NO-COMPUTE-REQUIRES-NO-OS', 'C-VEHICLE-NO-COMPUTE-REQUIRES-NO-RUNTIME', 'C-VEHICLE-ZEPHYR-REQUIRES-NXP'), False, None): 1,
        (False, ('C-VEHICLE-NATIVE-ZEPHYR-REQUIRES-NXP', 'C-VEHICLE-NO-COMPUTE-REQUIRES-NO-RUNTIME'), False, None): 1,
        (False, ('C-VEHICLE-NO-COMPUTE-REQUIRES-NO-OS', 'C-VEHICLE-ZEPHYR-REQUIRES-NXP'), False, None): 1,
        (False, ('C-VEHICLE-NXP-REQUIRES-NATIVE-ZEPHYR', 'C-VEHICLE-NXP-REQUIRES-ZEPHYR'), False, None): 1,
        (False, ('C-VEHICLE-NXP-REQUIRES-NATIVE-ZEPHYR',), False, None): 1,
        (False, ('C-VEHICLE-NXP-REQUIRES-ZEPHYR',), False, None): 1,
        (True, (), False, None): 2,
    },
}
#: Cross-platform mixes and partial resolutions of the environment configurations: (configuration,
#: replaced choice, replacing choice, the requires constraints that reject the mix).
ENVIRONMENT_MIXES = [
    ("apple_silicon_macos_candidate", "macOSAppleSilicon", "ubuntu2204Tegra", {"C-ENG-APPLE-REQUIRES-MACOS"}),
    ("apple_silicon_macos_candidate", "virtualizedLinuxArm64OCIOnMacOS", "nativeLinuxArm64OCI",
     {"C-ENG-APPLE-REQUIRES-VIRTUAL-LINUX-OCI"}),
    ("inc_aebs_009a_jetson", "ubuntu2204Tegra", "macOSAppleSilicon", {"C-ENG-JETSON-REQUIRES-TEGRA-LINUX"}),
    ("inc_aebs_009a_jetson", "nativeLinuxArm64OCI", "virtualizedLinuxArm64OCIOnMacOS",
     {"C-ENG-JETSON-REQUIRES-NATIVE-OCI"}),
    ("nxp_zephyr_vehicle_target_candidate", "zephyr", "noConcreteOperatingSystem", {"C-VEHICLE-NXP-REQUIRES-ZEPHYR"}),
    ("nxp_zephyr_vehicle_target_candidate", "nativeZephyr", "noConcreteExecutionRuntime",
     {"C-VEHICLE-NXP-REQUIRES-NATIVE-ZEPHYR"}),
    ("nxp_zephyr_vehicle_target_candidate", "nxpVehicleCompute", "noConcreteComputeNode",
     {"C-VEHICLE-NATIVE-ZEPHYR-REQUIRES-NXP", "C-VEHICLE-NO-COMPUTE-REQUIRES-NO-OS",
      "C-VEHICLE-NO-COMPUTE-REQUIRES-NO-RUNTIME", "C-VEHICLE-ZEPHYR-REQUIRES-NXP"}),
]


def _rules(family: Family, role: str | None = None) -> list[Dependency]:
    return [d for d in _dependencies(family.model) if d.metadata == "DerivationRule"
            and (role is None or d.client.rsplit("::", 1)[0] == f"{_STACK}::{role}")]


@pytest.mark.parametrize("name", FAMILIES)
def test_the_closed_world_keeps_its_verdicts_on_every_structurally_valid_selection(name: str) -> None:
    """The agreement and complement checks, evaluated: the model's groups, constraints and rules decide
    every structurally valid selection as the reviewed table records it (see CLOSED_WORLD)."""
    family = FAMILIES[name]
    features = _tree(family)[1]
    rules = _rules(family)
    histogram: Counter = Counter()
    for selected in _structural_selections(features):
        valid, ids, pair, variant = _model_verdict(features, rules, selected)
        histogram[(valid, tuple(sorted(ids)), pair, variant)] += 1
    assert sum(histogram.values()) == {"sdv": 215040, "engineering": 27, "vehicle": 8}[name]
    assert dict(histogram) == CLOSED_WORLD[name]


def test_the_feature_model_document_quotes_the_closed_world_and_the_pair_coverage() -> None:
    """The figures of the closed world in docs/product-line-engineering/pleml-feature-models.md are the reviewed
    table's: structurally valid selections, valid ones and verdict classes per family, and the pair coverage of the
    agreement check. INC-DRIVING-001 left them at their earlier values, because nothing compared them."""
    doc = (ROOT / "docs" / "product-line-engineering" / "pleml-feature-models.md").read_text(encoding="utf-8")
    for name, label in (("sdv", "SDV product line"), ("engineering", "Engineering execution environments"),
                        ("vehicle", "Vehicle-target execution environments")):
        table = CLOSED_WORLD[name]
        row = f"| {label} | {sum(table.values()):,} | {sum(v for k, v in table.items() if k[0]):,} | {len(table)} |"
        assert row in doc, row
    flat = " ".join(doc.split())
    assert ("The ten adapter rules and the exclusions of Openpilot, Apollo, AutoE2E and VisionPilot cover all "
            "twenty application-middleware pairs, each exactly once") in flat
    for row in (
        "| `cockpitDisplayEndpoint::visionPilotAAOS` | `visionPilot` and `guestAndroidSDV` | This display and its ten requirements |",
        "| `guestDeliveryEndpoint::scoreToAAOS` | `eclipseSCORE` and `guestAndroidSDV` | REQ-DRIVING-042, REQ-DRIVING-043 and REQ-ODD-009 |",
    ):
        assert doc.splitlines().count(row) == 1
    assert "twelve application-middleware pairs" not in flat and "all eight derivation rules" not in flat


def test_the_closed_world_check_catches_a_dropped_exclusion() -> None:
    family = FAMILIES["sdv"]
    features = _tree(family)[1]
    weakened = [Feature(**{**feature.__dict__, "constraints": [c for c in feature.constraints if c["id"] != "C001"]})
                for feature in features]
    _family, selected = _configuration_selection(runner.FIXTURES[0])
    # The invalid fixture runs Autoware on main-side Android, so C011 rejects it too.
    assert _model_verdict(features, _rules(family), selected) == (False, frozenset({"C001", "C011"}), False, None)
    assert _model_verdict(weakened, _rules(family), selected) == (False, frozenset({"C011"}), False, None)


@pytest.mark.parametrize("stem, replaced, replacing, rejecting", ENVIRONMENT_MIXES,
                         ids=[f"{stem}-{replacing}" for stem, _old, replacing, _ids in ENVIRONMENT_MIXES])
def test_the_requires_constraints_reject_a_cross_platform_mix(stem: str, replaced: str, replacing: str,
                                                              rejecting: set[str]) -> None:
    family, selected = _configuration_selection(f"{CONFIGURATIONS_DIR.as_posix()}/{stem}.sysml")
    features = _tree(family)[1]
    assert _model_verdict(features, [], selected) == (True, frozenset(), False, None)
    assert replaced in selected
    assert _model_verdict(features, [], selected - {replaced} | {replacing}) == (
        False, frozenset(rejecting), False, None)


# -- bindings, correspondences and projection metadata -------------------------------------------------


def test_only_exact_package_level_bindings_are_exempt_from_the_domain_scan(tmp_path: Path) -> None:
    from sysml_shapes import without_bindings

    path = tmp_path / "sample.sysml"
    expected = {"select": ("FeatureBinding", "Sample::unit", "Choices::enabled")}
    link = "#FeatureBinding dependency select from Sample::unit to Choices::enabled;"
    extra = "dependency extra from Sample::unit to Choices::other;"
    path.write_text(f"package Sample {{ {link} {extra} }}", encoding="utf-8")
    assert extra in without_bindings(path, expected)
    for wrong in (f"/* {link} */", f'attribute note = "{link}";', f"part local {{ {link} }}",
                  f"{link} {link}", link.replace("enabled", "disabled"), link.replace("unit", "other")):
        path.write_text(f"package Sample {{ {wrong} }}", encoding="utf-8")
        with pytest.raises(AssertionError):
            without_bindings(path, expected)


def test_dependency_ends_keep_quoted_names_and_anonymous_links() -> None:
    from sysml_shapes import dependency_ends

    sample = """
        dependency copy from other, 'Contracts' :: 'alert' to Stack::hardware,
            'Stack'::adapter::'to';
        dependency 'REQ-EXAMPLE-001' to Choices::enabled;
        dependency trace from alert to Stack::hardware;
        // dependency ignored from alert to Choices::enabled;
        attribute note = "dependency ignored from alert to Choices::enabled;";
    """
    pairs = dependency_ends(sample)
    assert len(pairs) == 6
    assert (("Contracts", "alert"), ("Stack", "adapter", "to")) in pairs
    assert (("REQ-EXAMPLE-001",), ("Choices", "enabled")) in pairs
    assert (("alert",), ("Stack", "hardware")) in pairs


def test_dependency_ends_follow_local_aliases_without_equating_namesakes() -> None:
    from sysml_shapes import dependency_ends

    sample = """
        private alias named for 'Contracts'::alert;
        private alias path for 'Stack'::adapter;
        dependency named to path::route;
        dependency peer from Other::named to Other::route;
    """
    assert dependency_ends(sample) == [
        (("Contracts", "alert"), ("Stack", "adapter", "route")),
        (("Other", "named"), ("Other", "route")),
    ]


def test_dependency_ends_follow_short_and_long_aliases_on_both_ends() -> None:
    from sysml_shapes import dependency_ends

    sample = """
        private alias <A> named for Contracts::alert;
        private alias <'VP-ROUTE'> 'long route'
            for Stack::adapter;
        private alias <'ONLY'> for 'VP-ROUTE'::route;
        dependency copy from A to 'VP-ROUTE'::route;
        dependency named to 'long route'::route;
        dependency A to 'ONLY';
        dependency Other::A to Other::'VP-ROUTE';
    """
    pair = (("Contracts", "alert"), ("Stack", "adapter", "route"))
    assert dependency_ends(sample) == [pair, pair, pair, (("Other", "A"), ("Other", "VP-ROUTE"))]


def test_dependency_ends_resolve_aliases_in_their_declaring_package() -> None:
    from sysml_shapes import dependency_ends

    sample = """
        package A {
            alias <'ID'> itemAlias for Contracts::first;
            alias route for Choices::group;
            package Nested { dependency A::'ID' to route::enabled; }
        }
        package B {
            alias itemAlias for Contracts::second;
            dependency itemAlias to A::route::enabled;
            dependency A::itemAlias to Other::route;
        }
    """
    assert dependency_ends(sample) == [
        (("Contracts", "first"), ("Choices", "group", "enabled")),
        (("Contracts", "second"), ("Choices", "group", "enabled")),
        (("Contracts", "first"), ("Other", "route")),
    ]


@pytest.mark.parametrize("supplier", [
    "DE4SDV_SDVProductLineFeatureModel::'PL-DE4SDV'::platformStack::visionPilot",
    "SDVProductLineFeatureTree::'F-PLATFORM-STACK'::'F-PLATFORM-VEHICLE-APPLICATION-VISIONPILOT'",
    "DE4SDV_PlatformStackFeatureModel::'PL-PLATFORM-STACK'::visionPilot",
    "Extra::route::visionPilot",
], ids=["tree", "group", "subtree", "alias"])
def test_duplicate_selection_cannot_hide_behind_another_spelling(monkeypatch, supplier: str) -> None:
    original = _raw
    target = ROOT / "textual-notation-of-model/packages/architecture/sdv_platform_stack.sysml"
    client = "DE4SDV_DriverAssistanceSystem::candidateDriverAssistanceSystem"
    extra = f"""package Extra {{
        alias candidate for {client};
        alias route for DE4SDV_SDVProductLineFeatureModel::SDVProductLineFeatureTree::platformStack;
        dependency duplicate from {'Extra::candidate' if supplier.startswith('Extra::') else client} to {supplier};
    }}"""
    monkeypatch.setitem(globals(), "_raw", lambda p: original(p) + (extra if ROOT / p == target else ""))
    with pytest.raises(AssertionError, match="candidateDriverAssistanceSystem"):
        test_shared_assets_do_not_restate_the_driving_monitor_or_display_selection()


@pytest.mark.parametrize(("client", "supplier"), [
    ("ClosedLoopDrivingSoftwareRealization", "DE4SDV_SDVPlatformStack::AutoE2EStack"),
    ("ClosedLoopDrivingSoftwareRealization", "AutoE2EToSCOREAdapter"),
    ("ClosedLoopDrivingSoftwareRealization::drivingAgent", f"{_STACK}::{_ADAPTER}::autoE2EToSCORE"),
    ("configuredProduct::drivingSoftware", f"{_STACK}::{_ADAPTER}::autoE2EToSCORE"),
    ("'DRIVING-CONFIG-001'::drivingSoftware::drivingAgent", "vehicleApplication::autoE2E"),
], ids=["stack-type", "adapter-type", "realization-program", "adapter-variant", "application-variant"])
def test_closed_loop_software_cannot_repeat_a_stack_selection(monkeypatch, client: str, supplier: str) -> None:
    original = _raw
    packages = ROOT / "textual-notation-of-model/packages"
    if client.split("::")[0] == "ClosedLoopDrivingSoftwareRealization":
        target = packages / "shared-assets/adas-ad/closed_loop_driving_physical_software_realization.sysml"
    else:
        target = packages / "features/driving/closed_loop_driving_variability_configuration.sysml"
    source, end, _ = original(target).rpartition("}")
    assert end
    extra = f"dependency duplicate from {client} to {supplier};"
    monkeypatch.setitem(globals(), "_raw", lambda p: source + extra + end if ROOT / p == target else original(p))
    with pytest.raises(AssertionError, match="Duplicate selection:"):
        test_shared_assets_do_not_restate_the_driving_monitor_or_display_selection()


def test_shared_assets_do_not_restate_the_driving_monitor_or_display_selection() -> None:
    from sysml_shapes import dependency_ends, member_references

    family = FAMILIES["sdv"]
    links = _dependencies(family.model)
    tree_id, features = _tree(family)
    # Each component can use either spelling, in both the composed path
    # and the defining tree. Keep the parent path when looking up a short ID.
    spellings = {f.path: (f.name, f.id) for f in features}
    tree_names = {family.tree: (family.tree, tree_id)}
    for name, (_, path) in family.sub_trees.items():
        [short] = re.findall(rf"#featureTree occurrence def <'([^']+)'> {name}\b", _code(path))
        tree_names[name] = (name, short)
    selections = set()
    for feature in features:
        parts = [spellings[feature.path[:n]] for n in range(1, len(feature.path) + 1)]
        selections.update(itertools.product([family.package], tree_names[family.tree], *parts))
        if feature.tree_def in family.sub_trees:
            package, _ = family.sub_trees[feature.tree_def]
            selections.update(itertools.product([package], tree_names[feature.tree_def], *parts[1:]))
    selections.update(tuple(d.client.split("::")) for d in links if d.client.startswith(f"{_STACK}::")
                      and d.metadata in {"FeatureBinding", "DerivationRule"})
    suppliers = {path[i:] for path in selections for i in range(len(path))}
    assert ("visionPilot",) in suppliers and (_ADAPTER, "visionPilotToSCORE") in suppliers
    # A link to the type of a platform variant repeats the selection just
    # as a link to the variant usage does. Layer-level traces remain legal.
    package, _, _ = PROJECTIONS["sdv"]
    variant_types = set(re.findall(r"\bvariant (?:ref )?part \w+\s*:\s*(\w+)", _code(SUPERSETS[package])))
    assert {"AutoE2EStack", "AutoE2EToSCOREAdapter"} <= variant_types
    suppliers |= member_references(package, variant_types)

    clients = member_references("DE4SDV_DriverAssistanceSystem", {"candidateDriverAssistanceSystem"})
    clients |= member_references("DE4SDV_ClosedLoopDrivingSystem", {"candidateDrivingSystem"})
    clients |= member_references("DE4SDV_ClosedLoopDrivingPhysicalSoftwareRealization",
                                {"ClosedLoopDrivingSoftwareRealization"})
    clients |= member_references("DE4SDV_ODDMonitoringSystem", {"oddComplianceMonitorSystem"})
    clients |= member_references("DE4SDV_HmiDisplaySystem", {"hmiDisplaySystem"})
    shared = ROOT / "textual-notation-of-model/packages/shared-assets"
    for stem in ("adas-ad/closed_loop_driving", "adas-ad/driver_assistance",
                 "adas-ad/odd_monitoring", "hmi/hmi_display"):
        requirements = _code(shared / f"{stem}_needs_requirements.sysml")
        [owner] = re.findall(r"\bpackage\s+(\w+)\s*\{", requirements)
        rows = re.findall(r"\brequirement\s+<'(REQ-[^']+)'>\s+(\w+)\s*:", requirements)
        assert rows, stem
        clients |= member_references(owner, {key for row in rows for key in row})

    # The next test checks the exact central links. Ordinary architecture and gap
    # traces are legal. A second selection counts even outside the client file.
    allowed = Counter((tuple(d.client.split("::")), tuple(s.split("::")))
                      for d in links if d.metadata in {"FeatureBinding", "DerivedVariantBinding"}
                      and tuple(d.client.split("::")) in clients for s in d.suppliers)
    assert sum(allowed.values()) == 12
    for path in sorted(p for root in REVIEWED_ROOTS for p in (ROOT / root).rglob("*.sysml")):
        for client, supplier in dependency_ends(_raw(path)):
            # A program can be reached through the realization type or the
            # configured role. Neither route may select the stack again.
            software = {"drivingSoftware", "ClosedLoopDrivingSoftwareRealization"}
            if client not in clients and software.isdisjoint(client):
                continue
            if path == ROOT / family.model and allowed[client, supplier]:
                allowed[client, supplier] -= 1
                continue
            if supplier in suppliers:
                raise AssertionError(f"Duplicate selection: {client} to {supplier} in {path}")
    assert not +allowed


def test_the_display_and_driving_bindings_keep_their_distinct_premises() -> None:
    """The two guest routes constrain different subjects. Neither is the common display."""
    group = "SDVProductLineFeatureTree::platformStack"
    driving = "DE4SDV_DriverAssistanceNeedsRequirements"
    monitor = "DE4SDV_ODDMonitoringNeedsRequirements"
    delivery = f"{_STACK}::guestDeliveryEndpoint::scoreToAAOS"
    cockpit = f"{_STACK}::cockpitDisplayEndpoint::visionPilotAAOS"
    direct = {
        "DE4SDV_ClosedLoopDrivingSystem::candidateDrivingSystem": f"{group}::autoE2E",
        "DE4SDV_ClosedLoopDrivingNeedsRequirements::reqPlansAndCommandsOverSCORE": f"{group}::eclipseSCORE",
        "DE4SDV_DriverAssistanceSystem::candidateDriverAssistanceSystem": f"{group}::visionPilot",
        "DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem": f"{group}::visionPilot",
        f"{driving}::reqDrivingCommandOverSCORE": f"{group}::eclipseSCORE",
        f"{driving}::reqDetectableDrivingCommand": f"{group}::eclipseSCORE",
        f"{driving}::reqWithholdWarningRequest": f"{group}::guestAndroidSDV",
    }
    pairs = {
        "DE4SDV_ClosedLoopDrivingPhysicalSoftwareRealization::ClosedLoopDrivingSoftwareRealization":
            f"{_STACK}::{_ADAPTER}::autoE2EToSCORE",
        "DE4SDV_HmiDisplaySystem::hmiDisplaySystem": cockpit,
        f"{driving}::reqWarningRequestBeforeEmergencyBraking": delivery,
        f"{driving}::reqWarningRequestOverSCORE": delivery,
        f"{monitor}::reqExchangeODDMonitorOutputsOverEclipseSCORE": delivery,
    }
    expected = Counter((kind, client, (supplier,))
                       for kind, links in (("FeatureBinding", direct), ("DerivedVariantBinding", pairs))
                       for client, supplier in links.items())
    links = [d for d in _dependencies(FAMILIES["sdv"].model)
             if d.metadata == "DerivedVariantBinding"
             or (d.metadata == "FeatureBinding" and not d.client.startswith(f"{_STACK}::"))]
    assert Counter((d.metadata, d.client, d.suppliers) for d in links) == expected
    assert len({d.name for d in links}) == len(links) and not any(d.short for d in links)


@pytest.mark.parametrize("name", FAMILIES)
def test_one_binding_per_shared_asset_variant_with_the_asset_as_client(name: str) -> None:
    """Every variant of a bound variation is bound exactly once, by a choice of one group, and the
    choices of a group are bound to one variation or none."""
    family = FAMILIES[name]
    package, owner, _label = PROJECTIONS[name]
    features = _tree(family)[1]
    # Non-variant targets can share a feature. Check those exact links separately.
    bindings = [d for d in _dependencies(family.model) if d.metadata == "FeatureBinding"
                and (name != "sdv" or d.client.startswith(f"{package}::{owner}::"))]
    assert bindings and all(len(binding.suppliers) == 1 and binding.short is None for binding in bindings)
    assert len({binding.client for binding in bindings}) == len(bindings), "a variant is bound more than once"
    assert len({binding.suppliers[0] for binding in bindings}) == len(bindings), "a feature binds two variants"
    variation_of: dict[str, str] = {}
    bound: dict[str, set[str]] = {}
    for binding in bindings:
        assert binding.client.startswith(f"{package}::{owner}::"), binding.name
        variation, variant = binding.client.removeprefix(f"{package}::{owner}::").split("::")
        bound.setdefault(variation, set()).add(variant)
        variation_of[binding.suppliers[0]] = variation
    for variation, variants in bound.items():
        assert variants == _variants(SUPERSETS[package], owner, variation), variation
    choices = {_qualified(family, feature): feature.parent for feature in features if feature.parent}
    assert set(variation_of) <= set(choices), "a binding names a feature that is no group member"
    for group in set(choices.values()):
        members = [path for path, parent in choices.items() if parent == group]
        assert len({variation_of.get(path) for path in members}) == 1, group


@pytest.mark.parametrize("name", FAMILIES)
def test_the_feature_model_carries_its_projection_block(name: str) -> None:
    family = FAMILIES[name]
    package, owner, label = PROJECTIONS[name]
    code = _code(family.model)
    [match] = re.finditer(rf"#featureModel occurrence def {family.feature_model}\s*\{{", code)
    body, _end = _braced(code, match.end() - 1)
    assert _owned_metadata(body, "ProductModelProjection") == [{"packageName": package, "ownerName": owner,
                                                                "label": label}]
    assert len(re.findall(r"@ProductModelProjection\b", code)) == 1, "the projection is owned by the feature model only"
    assert re.search(rf"\bpart def {owner}\b", _code(SUPERSETS[package])), owner
@pytest.mark.parametrize("path", PLEML_FILES)
def test_kernel_metadata_sits_in_the_body_of_the_element_it_annotates(path: str) -> None:
    """The evaluator reads only the metadata an element owns, the prefix ``#M`` or a body ``@M``,
    so metadata applied from outside with ``about`` is refused here before the licensed run."""
    assert not _METADATA_ABOUT.findall(_code(path))


@pytest.mark.parametrize("text", [
    "@ProductModelProjection about M { label = \"x\"; }",
    "@DE4SDV_ProductLineDerivation::ProductModelProjectionName about c { partDefinitionName = \"X\"; }",
    "metadata name : ProductModelProjectionName about c { partDefinitionName = \"X\"; }",
    "metadata : UnassignedBindingTime about f;",
])
def test_the_about_guard_refuses_metadata_applied_from_outside(text: str) -> None:
    assert _METADATA_ABOUT.findall(text)
    assert not _METADATA_ABOUT.findall("comment about f /* a comment is no metadata */")


def _governed_elements() -> set[str]:
    code = _code(SCOPE)
    elements = set()
    for owner in ("InitialCommonCoreEngineeringContent", "ReferenceOnlyAlternativeSet", "DeferredVariabilitySet",
                  "ExcludedSystem2ConcernSet"):
        match = re.search(rf"\bpart def {owner}\b[^{{;]*\{{", code)
        assert match, owner
        body, _end = _braced(code, match.end() - 1)
        elements.update(f"{owner}::{part}" for part in re.findall(r"\bpart (\w+) :", body))
    match = re.search(r"\bvariation part vehiclePlatformIntegrationMode\s*\{", code)
    assert match
    body, _end = _braced(code, match.end() - 1)
    elements.update(f"vehiclePlatformIntegrationMode::{variant}" for variant in re.findall(r"\bvariant part (\w+)", body))
    return elements


def test_the_sdv_correspondences_restate_the_governed_scope_feature_by_feature() -> None:
    family = FAMILIES["sdv"]
    features = _tree(family)[1]
    by_path = {_qualified(family, feature): feature for feature in features}
    found: dict[str, set[str]] = {}
    for dependency in _dependencies(family.model):
        if dependency.metadata:
            continue
        [supplier] = dependency.suppliers
        assert supplier.startswith("DE4SDV_AEBSProductLineScope::"), supplier
        assert dependency.client in by_path, f"{dependency.client} is not a feature"
        found.setdefault(by_path[dependency.client].id, set()).add(supplier.removeprefix("DE4SDV_AEBSProductLineScope::"))
    assert found == SDV_CORRESPONDENCES
    assert set(_by_id(features)) == set(SDV_CORRESPONDENCES) | SDV_WITHOUT_CORRESPONDENCE
    governed = _governed_elements()
    for targets in SDV_CORRESPONDENCES.values():
        assert targets <= governed, targets - governed


def test_the_features_without_a_governed_element_say_so() -> None:
    match = re.search(r"comment about ([\w:,\s]+?)\s*/\*(.*?)\*/", _raw(FAMILIES["sdv"].model), re.DOTALL)
    assert match and "adaptiveCruiseControl" in match[1] and "laneKeepAssist" in match[1]
    assert "no governed-scope" in " ".join(match[2].split())


@pytest.mark.parametrize("name", ["engineering", "vehicle"])
def test_an_environment_family_corresponds_as_a_whole(name: str) -> None:
    family = FAMILIES[name]
    plain = [d for d in _dependencies(family.model) if not d.metadata]
    assert [(d.client, d.suppliers) for d in plain] == [
        (family.tree, (f"DE4SDV_AEBSProductLineScope::{family.root_correspondence}",))]
    assert family.root_correspondence in _governed_elements()



# -- the configurations ---------------------------------------------------------------------------


_CONFIGURATION = re.compile(r"#featureConfiguration occurrence (\w+) : (\w+) :> featureConfigurations\s*\{")
_REDEFINITION = re.compile(r"#feature occurrence :>> (\w+)\[([^\]]+)\](?: = \(([^)]*)\))?\s*([;{])")


def _redefinitions(body: str, path: tuple[str, ...] = ()) -> dict[tuple[str, ...], tuple[str, tuple[str, ...]]]:
    found, position = {}, 0
    while (match := _REDEFINITION.search(body, position)) is not None:
        inner, position = ("", match.end()) if match[4] == ";" else _braced(body, match.end() - 1)
        key = (*path, match[1])
        assert key not in found, key
        found[key] = (match[2], _operands(match[3]) if match[3] else ())
        found.update(_redefinitions(inner, key))
    return found



def _configuration_family(path: str | Path) -> Family:
    """The family whose tree the configuration of ``path`` is typed by."""
    [match] = list(_CONFIGURATION.finditer(_code(path)))
    [family] = [family for family in FAMILIES.values() if family.tree == match[2]]
    return family


def _configuration_body(path: str | Path) -> str:
    code = _code(path)
    [match] = list(_CONFIGURATION.finditer(code))
    return _braced(code, match.end() - 1)[0]


def _configuration_selection(path: str | Path) -> tuple[Family, set[str]]:
    """The family and the names of the features a configuration redefines with multiplicity other than 0."""
    return _configuration_family(path), {key[-1] for key, (multiplicity, _operands)
                                         in _redefinitions(_configuration_body(path)).items() if multiplicity != "0"}


CONFIGURATION_FILES = (*runner.CONFIGURATIONS, *runner.FIXTURES)


@pytest.mark.parametrize("path", CONFIGURATION_FILES, ids=lambda path: Path(path).stem)
def test_each_configuration_specializes_its_family_tree_and_names_its_projection(path: str) -> None:
    family = _configuration_family(path)
    code = _code(path)
    assert f"private import {family.package}::{family.tree};" in code
    [name] = _owned_metadata(_configuration_body(path), "ProductModelProjectionName")
    assert set(name) == {"partDefinitionName"} and re.fullmatch(r"[A-Z]\w*", name["partDefinitionName"])
    assert len(re.findall(r"@ProductModelProjectionName\b", code)) == 1, "the name is owned by the configuration only"


@pytest.mark.parametrize("path", CONFIGURATION_FILES, ids=lambda path: Path(path).stem)
def test_each_configuration_redefines_features_of_its_tree_only(path: str) -> None:
    """A redefinition names a feature at its own path in the tree. A group redefinition lists members
    of that group only, and each listed member is redefined [1]."""
    features = _tree(_configuration_family(path))[1]
    by_path = {feature.path: feature for feature in features}
    by_name = _by_name(features)
    redefinitions = _redefinitions(_configuration_body(path))
    assert redefinitions, path
    for key, (_multiplicity, operands) in redefinitions.items():
        assert key in by_path, (path, key)
        for operand in operands:
            assert by_name[operand].parent == key[-1], (path, key, operand)
            assert redefinitions.get((*key[:-1], operand)) == ("1", ()), (path, operand)


def test_compute_probe_composes_existing_system1_choices_without_allocating_a_node() -> None:
    """The two OS groups have the same local name. Compare complete paths, never leaf names."""
    model = CONFIGURATIONS_DIR / "fixtures/vehicle_compute_probe_model.sysml"
    config = CONFIGURATIONS_DIR / "fixtures/central_linux_zonal_zephyr_probe.sysml"
    assert {model.as_posix(), config.as_posix()} <= set(PLEML_FILES)
    assert (model.as_posix(), config.as_posix()) == runner.COMPUTE_PROBE
    code = _code(model)
    expected = {
        "centralCompute": "PlatformStackFeatureTree",
        "zonalCompute": FAMILIES["vehicle"].tree,
        "sensingBoundary": "VehicleSensingFeatureTree",
        "capabilities": "VehicleCapabilitiesFeatureTree",
    }
    roots = list(_FEATURE.finditer(code))
    assert len(roots) == len(expected)
    assert {m["name"]: m["sub_tree"] for m in roots} == expected
    assert all(m["kw"] == "featureTree" and m["mult"] == "1" for m in roots)
    [feature_model] = re.finditer(r"#featureModel occurrence def VehicleComputeProbeModel\s*\{", code)
    body, _ = _braced(code, feature_model.end() - 1)
    assert _owned_metadata(body, "ProductModelProjection") == [
        {"packageName": package, "ownerName": owner, "label": label}
        for package, owner, label in (PROJECTIONS["sdv"], PROJECTIONS["vehicle"])]
    assert "ProductModelProjectionName" not in _code(config)
    assert not re.search(r"\b(?:dependency|allocate|allocation|part|bind)\b", code + _code(config))
    [declaration] = _CONFIGURATION.finditer(_code(config))
    assert declaration.groups() == ("centralLinuxZonalZephyrProbe", "VehicleComputeProbeTree")
    combined = _configuration_body(config)
    actual = _redefinitions(combined)
    assert len(actual) == combined.count(":>>")
    expected_settings = {}
    for path, setting in _redefinitions(_configuration_body(
            CONFIGURATIONS_DIR / "middleware_autoware_score_reference.sysml")).items():
        key = ("centralCompute", *path[1:]) if path[0] == "platformStack" else path
        expected_settings[key] = setting
    expected_settings[("zonalCompute",)] = ("1", ())
    for path, setting in _redefinitions(_configuration_body(
            CONFIGURATIONS_DIR / "nxp_zephyr_vehicle_target_candidate.sysml")).items():
        expected_settings[("zonalCompute", *path)] = setting
    assert actual == expected_settings
    assert actual["centralCompute", "operatingSystem"] == ("1", ("linux",))
    assert actual["zonalCompute", "environment", "operatingSystem"] == ("1", ("zephyr",))


def test_only_the_invalid_configuration_and_parity_probes_are_receipt_fixtures() -> None:
    assert runner.FIXTURES == (f"{CONFIGURATIONS_DIR.as_posix()}/fixtures/invalid_score_android.sysml",
                               *runner.PARITY_PROBES)
    assert len(runner.PARITY_PROBES) == len(set(runner.PARITY_PROBES)) == 17
    assert all(path.startswith(f"{CONFIGURATIONS_DIR.as_posix()}/fixtures/parity-probes/")
               for path in runner.PARITY_PROBES)
    _family, selected = _configuration_selection(runner.FIXTURES[0])
    assert {"eclipseSCORE", "android"} <= selected


# -- admission by the stated reading of the correspondences ----------------------------------------------


#: The class of a governed element, by the set or variation that owns it in the governed scope.
GOVERNED_CLASSES = {
    "InitialCommonCoreEngineeringContent": "common", "ReferenceOnlyAlternativeSet": "reference-only",
    "DeferredVariabilitySet": "deferred", "ExcludedSystem2ConcernSet": "excluded",
    "vehiclePlatformIntegrationMode": "admitted-alternative",
}
ADMISSIBLE = {"admitted-alternative", "common"}
#: The representation differences: a common element whose choice shares a slot with the realization of an
#: alternative that takes the slot otherwise. PLE-S recorded one, the common Linux runtime under the
#: AAOS-integrated alternative. None is left since INC-MW-011 phase 9: the AAOS-integrated member runs
#: Autoware on Linux on the main side and its Android in the guest, so no member needs an exemption.
REPRESENTATION_DIFFERENCES: set[tuple[str, str]] = set()
#: The governed members of ADR 0014 and ADR 0023 and the alternative each realizes.
GOVERNED_MEMBERS = {"aebs_autoware_linux_lidar_camera": "vehiclePlatformIntegrationMode::standalone",
                    "middleware_autoware_aaos_sdv_reference": AAOS_INTEGRATED,
                    "middleware_autoware_score_reference": SCORE_INTEGRATED}


def _classes(elements: set[str]) -> set[str]:
    return {GOVERNED_CLASSES[element.split("::")[0]] for element in elements}


def admission(features: list[Feature], correspondences: dict[str, set[str]], family_elements: set[str],
              selected: set[str]) -> tuple[str | None, list[str]]:
    """(the realized admitted alternative, the blocking reasons) by the reading the model states.

    ``correspondences`` maps a feature to the governed elements it corresponds
    to, and ``family_elements`` holds the family-level ones. Only selected
    choices and leaves block: a grouping feature carries no admission, and a
    group feature's correspondence never blocks. A shared realization is read
    by intersection (ADR 0023, decision 4): the realized alternative is the
    one that the family and every chosen feature with an alternative
    correspondence have in common, and the count in the text is that of all
    their alternatives.
    """
    groups = {feature.parent for feature in features if feature.parent}
    owners = {feature.path[-2] for feature in features if len(feature.path) > 1}
    choices = {feature.name: feature for feature in features if feature.name not in groups | owners}
    chosen = selected & set(choices)
    blocking = []
    if family_elements and not _classes(family_elements) & ADMISSIBLE:
        blocking.append(f"the family is {', '.join(sorted(_classes(family_elements)))}")
    for name in sorted(chosen):
        kinds = _classes(correspondences.get(name, set()))
        if not kinds & ADMISSIBLE:
            blocking.append(f"{name}: {', '.join(sorted(kinds)) or 'not in the governed scope'}")
    alternatives = [{element for element in elements if _classes({element}) == {"admitted-alternative"}}
                    for elements in (family_elements, *(correspondences.get(name, set()) for name in sorted(chosen)))]
    alternatives = [found for found in alternatives if found]
    realized = set().union(*alternatives)
    shared = set.intersection(*alternatives) if alternatives else set()
    if len(shared) != 1:
        return None, [*blocking, f"realizes {len(realized)} admitted alternatives"]
    [alternative] = shared
    realizations = {name for name in choices if alternative in correspondences.get(name, set())}
    slots = {choices[name].parent for name in realizations}
    for slot in sorted(slots):
        if not any(choices[name].parent == slot for name in realizations & chosen):
            blocking.append(f"a derived realization of {alternative} is missing in {slot}")
    for name in sorted(set(choices) - chosen):
        for element in sorted(correspondences.get(name, set())):
            if _classes({element}) != {"common"}:
                continue
            slot = choices[name].parent
            exempt = (element, slot) in REPRESENTATION_DIFFERENCES and slot in slots and name not in realizations
            if not exempt:
                blocking.append(f"{element} is not represented: {name} is not selected")
    return alternative, blocking


def _correspondences(family: Family) -> tuple[dict[str, set[str]], set[str]]:
    features, family_elements = {}, set()
    for dependency in _dependencies(family.model):
        if dependency.metadata:
            continue
        [target] = dependency.suppliers
        element = target.removeprefix("DE4SDV_AEBSProductLineScope::")
        if dependency.client == family.tree:
            family_elements.add(element)
        else:
            features.setdefault(dependency.client.rsplit("::", 1)[1], set()).add(element)
    return features, family_elements



@pytest.mark.parametrize("path", runner.CONFIGURATIONS, ids=lambda path: Path(path).stem)
def test_admission_admits_exactly_the_governed_members(path: str) -> None:
    """Review R2: read as PLE-S read it, admission admits the standalone and the
    AAOS-integrated member of ADR 0014 and the S-CORE-integrated member of ADR 0023
    and nothing else: the reference examples and both execution-environment
    families are not admitted."""
    family, selected = _configuration_selection(path)
    correspondences, family_elements = _correspondences(family)
    alternative, blocking = admission(_tree(family)[1], correspondences, family_elements, selected)
    stem = Path(path).stem
    if stem in GOVERNED_MEMBERS:
        assert (alternative, blocking) == (GOVERNED_MEMBERS[stem], [])
    else:
        assert blocking, stem


def test_admission_blocks_only_on_selected_choices_and_leaves() -> None:
    family = FAMILIES["sdv"]
    features = _tree(family)[1]
    correspondences, family_elements = _correspondences(family)
    _family, standalone = _configuration_selection(CONFIGURATIONS_DIR / "aebs_autoware_linux_lidar_camera.sysml")
    # A deferred group correspondence and the uncorresponded grouping features never block.
    assert _classes(correspondences["vehicleApplication"]) == {"deferred"} and "vehicleApplication" in standalone
    assert {"platformStack", "middleware"} <= standalone - set(correspondences)
    assert admission(features, correspondences, family_elements, standalone) == (
        "vehiclePlatformIntegrationMode::standalone", [])
    # A selected leaf without a correspondence blocks, and so does a partly represented common asset.
    assert admission(features, correspondences, family_elements, standalone | {"adaptiveCruiseControl"})[1] == [
        "adaptiveCruiseControl: not in the governed scope"]
    assert admission(features, correspondences, family_elements, standalone - {"camera"})[1] == [
        "InitialCommonCoreEngineeringContent::currentSensingBaseline is not represented: camera is not selected"]
    # No shared alternative, or a missing derived realization, rejects: the Android guest corresponds to both
    # integrated alternatives, the other choices to standalone (ADR 0023, decision 3).
    assert admission(features, correspondences, family_elements,
                     standalone - {"noGuestOperatingSystem"} | {"guestAndroid"})[1] == [
        "realizes 3 admitted alternatives"]
    _family, integrated = _configuration_selection(CONFIGURATIONS_DIR / "middleware_autoware_aaos_sdv_reference.sysml")
    assert admission(features, correspondences, family_elements, integrated) == (
        "vehiclePlatformIntegrationMode::aaosIntegrated", [])
    assert admission(features, correspondences, family_elements, integrated - {"kvm"})[1] == [
        "a derived realization of vehiclePlatformIntegrationMode::aaosIntegrated is missing in hypervisor"]
    # Main-side Android has no governed element (INC-MW-011 phase 9), and Linux represents the common runtime
    # in every member, so no exemption covers its absence.
    assert admission(features, correspondences, family_elements, standalone - {"linux"} | {"android"})[1] == [
        "android: not in the governed scope",
        "InitialCommonCoreEngineeringContent::linuxROS2AutowareRuntime is not represented: linux is not selected"]
    # The HMI display represents the sixth common content (ADR 0026), so a member without it is not admitted.
    assert admission(features, correspondences, family_elements, integrated - {"hmiDisplay"})[1] == [
        "InitialCommonCoreEngineeringContent::driverHMIDisplay is not represented: hmiDisplay is not selected"]
    _family, score = _configuration_selection(CONFIGURATIONS_DIR / "middleware_autoware_score_reference.sysml")
    assert admission(features, correspondences, family_elements, score) == (SCORE_INTEGRATED, [])
    # Eclipse S-CORE with the standalone guest side shares no alternative with it.
    assert admission(features, correspondences, family_elements,
                     standalone - {"noMiddleware"} | {"eclipseSCORE"})[1] == ["realizes 2 admitted alternatives"]


def test_admission_reads_a_shared_realization_by_intersection() -> None:
    """ADR 0023 decision 4 on a synthetic tree: ``sharedHypervisor`` corresponds to two admitted
    alternatives, and the middleware choice narrows it to one."""
    def feature(name: str, parent: str | None, path: tuple[str, ...] = ("stack",)) -> Feature:
        return Feature(name, name, "[0..1]" if parent else "[1]", parent, False, False, (*path, name))

    features = [feature("stack", None, ()), feature("middleware", None), feature("hypervisor", None),
                feature("scoreMiddleware", "middleware"), feature("aaosMiddleware", "middleware"),
                feature("noMiddleware", "middleware"), feature("sharedHypervisor", "hypervisor")]
    aaos, score = "vehiclePlatformIntegrationMode::aaosIntegrated", "vehiclePlatformIntegrationMode::scoreIntegrated"
    correspondences = {"sharedHypervisor": {aaos, score}, "scoreMiddleware": {score}, "aaosMiddleware": {aaos},
                       "noMiddleware": {"vehiclePlatformIntegrationMode::standalone"}}
    assert admission(features, correspondences, set(), {"scoreMiddleware", "sharedHypervisor"}) == (score, [])
    assert admission(features, correspondences, set(), {"aaosMiddleware", "sharedHypervisor"}) == (aaos, [])
    assert admission(features, correspondences, set(), {"sharedHypervisor"}) == (
        None, ["realizes 2 admitted alternatives"])
    assert admission(features, correspondences, set(), {"noMiddleware", "sharedHypervisor"}) == (
        None, ["realizes 3 admitted alternatives"])
    # The family's own alternative takes part in the intersection, as it does in the evaluator.
    assert admission(features, correspondences, {score}, {"scoreMiddleware", "sharedHypervisor"}) == (score, [])
    assert admission(features, correspondences, {score}, {"aaosMiddleware", "sharedHypervisor"}) == (
        None, ["realizes 2 admitted alternatives"])


#: The member configurations and the one probe that select the display (ADR 0026, Consequences).
DISPLAY_SELECTIONS = (*(f"{stem}.sysml" for stem in GOVERNED_MEMBERS),
                      "fixtures/parity-probes/vehicle_target_aebs_off_probe.sysml")


def _flat_comments(path: Path | str) -> str:
    """The text of a file with comment leaders removed and whitespace collapsed."""
    return " ".join(re.sub(r"(?m)^\s*\*\s?", "", _raw(path)).split())


@pytest.mark.parametrize("name", DISPLAY_SELECTIONS)
def test_every_member_configuration_and_the_aebs_off_probe_select_the_hmi_display(name: str) -> None:
    """ADR 0026 decision 5: every member configuration selects the display; the AEBS-off probe selects it too,
    so it still probes only the common vehicle-target AEBS switched off."""
    _family, selected = _configuration_selection(CONFIGURATIONS_DIR / name)
    assert "hmiDisplay" in selected


def test_the_aaos_integrated_configuration_drops_no_display_and_keeps_its_retained_records() -> None:
    """ADR 0026, Consequences: MW-CONFIG-001 drops "no HMI display", and a configuration-management note says
    that the INC-MW-010 records stay retained against the earlier content and are not edited."""
    flat = _flat_comments(CONFIGURATIONS_DIR / "middleware_autoware_aaos_sdv_reference.sysml")
    assert "no HMI display" not in flat
    for phrase in ("The INC-MW-010 records stay retained against the earlier content and are not edited.",
                   "On 2026-11-13 the HMI display became common content of every member (ADR 0026)"):
        assert phrase in flat, phrase


def test_the_aebs_off_probe_says_why_it_selects_the_display() -> None:
    flat = _flat_comments(CONFIGURATIONS_DIR / DISPLAY_SELECTIONS[-1])
    assert "so it still probes only the common vehicle-target AEBS switched off" in flat


def test_no_model_text_of_the_bundle_names_the_removed_rule_as_in_force() -> None:
    """The platform stack named C010 for the display; ADR 0026 removed it (decision 3)."""
    assert "C010" not in _raw(SUPERSETS["DE4SDV_SDVPlatformStack"])
    assert "selects the hmiDisplay capability, common content of every member" in _flat_comments(
        SUPERSETS["DE4SDV_SDVPlatformStack"])


_COUNT_WORDS = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
                "eleven": 11, "twelve": 12}


def test_the_product_line_documents_count_the_committed_configurations() -> None:
    """The counts that the feature-model document and the configurations README state follow the committed
    configurations and the closed world: the configurations, the SDV configurations, the SDV configurations that
    select the HMI display, and the split of the valid SDV selections. Nothing compared them before, and three of
    them went stale."""
    doc = " ".join((ROOT / "docs" / "product-line-engineering" / "pleml-feature-models.md").read_text(
        encoding="utf-8").split())
    readme = " ".join((ROOT / CONFIGURATIONS_DIR / "README.md").read_text(encoding="utf-8").split())
    texts = {path.name: path.read_text(encoding="utf-8") for path in sorted((ROOT / CONFIGURATIONS_DIR).glob("*.sysml"))}
    sdv = [name for name, text in texts.items() if "SDVProductLineFeatureTree" in text]
    display = [name for name in sdv if re.search(r"\bhmiDisplay\[1\]", texts[name])]

    def count(pattern: str, text: str) -> int:
        match = re.search(pattern, text)
        assert match, pattern
        word = match.group(1)
        return int(word) if word.isdigit() else _COUNT_WORDS[word]

    assert count(r"of the (\w+) configurations above, the fixture aside", readme) == len(texts)
    assert count(r"the fixture aside, the (\w+) reference members are admitted", readme) == len(GOVERNED_MEMBERS)
    assert count(r"the (\w+) SDV configurations, plus the invalid fixture", doc) == len(sdv)
    assert count(r"\| SDV product line \((\d+) configurations\) \| none \|", doc) == len(sdv)
    # The HMI display corresponds to common content (ADR 0026), so it leaves the table of features that
    # distinguish no member yet (ADR 0023, follow-up work), and every member configuration selects it.
    assert count(r"of the (\w+) SDV configurations, \w+ select the HMI display", doc) == len(sdv)
    assert count(r"of the \w+ SDV configurations, (\w+) select the HMI display", doc) == len(display)
    assert {f"{stem}.sysml" for stem in GOVERNED_MEMBERS} <= set(display)
    raw_doc = (ROOT / "docs" / "product-line-engineering" / "pleml-feature-models.md").read_text(encoding="utf-8")
    [row] = re.findall(r"\| SDV product line \(\d+ configurations\) \|[^\n]*", raw_doc)
    assert "HMI display" not in row, row
    split = re.search(
        r"The ([\d,]+) valid SDV selections break down into two groups: "
        r"- Autoware, Openpilot, and Apollo have (\d+) valid platform and display selections in total\. "
        r"Each pairs with the (\d+) choices of the sensors and the four other capabilities, which no constraint names\. "
        r"- AutoE2E and VisionPilot each have (\d+) valid platform and display selections "
        r"\(Linux; Eclipse S-CORE, the one pair with a rule\)\. "
        r"Each pairs with the (\w+) sensor choices that keep the camera and the (\d+) choices of the four other capabilities\.",
        doc)
    assert split, "the split of the valid SDV selections"
    total, shared, choices, own, sensors, capabilities = split.groups()
    valid = sum(number for verdict, number in CLOSED_WORLD["sdv"].items() if verdict[0])
    assert int(total.replace(",", "")) == valid
    assert int(shared) * int(choices) + 2 * int(own) * _COUNT_WORDS[sensors] * int(capabilities) == valid
