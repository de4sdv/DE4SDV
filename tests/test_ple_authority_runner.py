"""The PLE authority runner (scripts/run_ple_authority.py) without a licence.

The serializer and API service are test doubles. The classifier test runs
the evaluator on synthetic inputs. None of this is licensed evidence. The tests pin
what the runner refuses before it touches an input, how it labels and
serializes the documents, what the authority bundle holds, the loopback-only
API round trip, the library byte check, and the receipts written through the
evaluator's entry point (ADR 0022, step S2) with both checks of the committed
ones: the comparison of their elements and their offline replay.
"""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest

from de4sdv.semantic import pleml_configuration as evaluator
from de4sdv.sysml_api.baseline import BaselineManifest, BaselineSource
from scripts import run_ple_authority as runner
from tests.pleml_graph_fixtures import PlemlGraph, ref, synthetic_contract

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "scripts/run_ple_authority.py"


def _tracked(path: str) -> bool:
    return subprocess.run(["git", "ls-files", "--error-unmatch", path], cwd=ROOT, capture_output=True).returncode == 0


def test_every_executor_input_exists_and_the_pleml_files_are_inputs() -> None:
    for path in runner.EXECUTOR_INPUTS:
        assert (ROOT / path).is_file(), path
    assert set(runner.AUTHORITY_SOURCES) | set(runner.FIXTURES) <= set(runner.EXECUTOR_INPUTS)
    assert len(runner.EXECUTOR_INPUTS) == len(set(runner.EXECUTOR_INPUTS))
    assert "scripts/run_ple_authority.py" in runner.EXECUTOR_INPUTS


def test_the_library_is_the_fenced_sysand_package_of_its_record() -> None:
    """One source names the library: the package record of step S1 (#404). Its repository
    path is the label of the library document in the bundle."""
    from de4sdv.semantic import pleml_package
    from scripts.run_ple_qualification import PLEML_INPUTS

    assert runner.LIBRARY == {
        "provisioning": "sysand", "package": pleml_package.PACKAGE, "version": pleml_package.RELEASE.version,
        "tag": pleml_package.RELEASE.tag, "tag_commit": pleml_package.RELEASE.tag_commit,
        "label": pleml_package.LIBRARY_PATH.as_posix(), "sha256": pleml_package.RELEASE.library.sha256,
        "lock": (pleml_package.PROJECT / "sysand-lock.toml").as_posix(),
    }
    assert (runner.LIBRARY["version"], runner.LIBRARY["tag"]) == ("1.1.1", "v1.1.1")
    assert runner.LIBRARY_PATH == ROOT / pleml_package.LIBRARY_PATH
    assert set(PLEML_INPUTS) <= set(runner.EXECUTOR_INPUTS)


def test_the_library_is_refused_unless_the_fenced_package_is_its_record(tmp_path, monkeypatch) -> None:
    from de4sdv.semantic import pleml_package

    # The byte check runs first: an unreadable or missing project is refused.
    with pytest.raises(pleml_package.PackageError, match="not readable"):
        runner.verify_library(tmp_path)
    monkeypatch.setattr(runner.pleml_package, "verify_installed", lambda root: {"byte_identical_to_tag": True})
    library = tmp_path / pleml_package.LIBRARY_PATH
    library.parent.mkdir(parents=True)
    library.write_bytes(b"library package PLEML {}\n")
    with pytest.raises(ValueError, match="differs from the pinned bytes"):
        runner.verify_library(tmp_path)
    monkeypatch.setitem(runner.LIBRARY, "sha256", runner.digest(library.read_bytes()))
    assert runner.verify_library(tmp_path) == library.read_bytes()
    library.unlink()
    library.symlink_to(tmp_path / "elsewhere.sysml")
    with pytest.raises(ValueError, match="regular file"):
        runner.verify_library(tmp_path)


def test_documents_are_labelled_by_repository_path_or_as_the_library(tmp_path) -> None:
    assert runner.document_label(f"file://{runner.LIBRARY_PATH}") == runner.LIBRARY["label"]
    library = tmp_path / "PLEML.sysml"
    assert runner.document_label(f"file://{library}", library) == runner.LIBRARY["label"]
    model = ROOT / runner.FEATURE_MODELS[0]
    assert runner.document_label(f"file://{model}", library) == runner.FEATURE_MODELS[0]
    with pytest.raises(ValueError, match="outside the reviewed sources"):
        runner.document_label("file:///elsewhere/x.sysml", library)


# -- serialization with a fake serializer ----------------------------------------------------------


class _Document:
    def __init__(self, url: str) -> None:
        self.url, self.root_node = url, url

    @contextmanager
    def lock(self):
        yield self


class _Options:
    def __init__(self, name: str) -> None:
        self.name = name

    def with_options(self, **kwargs):
        return _Options(self.name + "+" + "+".join(sorted(key for key, value in kwargs.items() if value)))


def _fake_serializer(monkeypatch, urls: list[str], *, errors: bool = False, loaded: list | None = None) -> list:
    calls: list = []

    class Diagnostics:
        def contains_errors(self, **kwargs):
            return errors

        def __str__(self):
            return "diagnostics"

    def load(paths):
        if loaded is not None:
            loaded.extend(paths)
        return SimpleNamespace(user_docs=[_Document(url) for url in urls]), Diagnostics()

    def dumps(node, options):
        calls.append((node, options.name))
        return json.dumps([{"@id": f"{node}#id", "@type": "Package"}])

    fake = SimpleNamespace(try_load_model=load, json=SimpleNamespace(dumps=dumps),
                           SerializationOptions=SimpleNamespace(minimal=lambda: _Options("minimal")))
    real_import = runner.importlib.import_module
    monkeypatch.setattr(runner.importlib, "import_module", lambda name: fake if name == "syside" else real_import(name))
    monkeypatch.setattr(runner.importlib.metadata, "version", lambda name: runner.SERIALIZER_VERSION)
    monkeypatch.setattr(platform, "machine", lambda: "x86_64")
    import scripts.export_sysml_api_baseline as export

    monkeypatch.setattr(export, "_serialization_options", lambda: _Options("minimal").with_options(include_implied=True))
    return calls


def _manifest(monkeypatch, paths: list[str]) -> BaselineManifest:
    manifest = BaselineManifest(tuple(BaselineSource(path=p, authority="reviewed", sha256="0" * 64, size=1) for p in paths))
    monkeypatch.setattr(runner.BaselineManifest, "discover", classmethod(lambda cls, root: manifest))
    return manifest


PLEML = [*runner.AUTHORITY_SOURCES, *runner.FIXTURES]
SERIALIZED = [*PLEML, *runner.COMPUTE_PROBE]


def test_serialize_loads_everything_together_and_serializes_once_with_the_production_options(monkeypatch, tmp_path) -> None:
    library = tmp_path / "PLEML.sysml"
    production = [*runner.REFERENCED_SOURCES, "textual-notation-of-model/packages/other.sysml"]
    urls = [f"file://{ROOT / path}" for path in production + SERIALIZED] + [f"file://{library}"]
    loaded: list = []
    calls = _fake_serializer(monkeypatch, urls, loaded=loaded)
    manifest = _manifest(monkeypatch, production)
    documents, returned, version = runner.serialize(tmp_path, library)
    assert returned is manifest and version == runner.SERIALIZER_VERSION
    assert set(documents) == set(production) | set(SERIALIZED) | {runner.LIBRARY["label"]}
    assert loaded == [ROOT / p for p in production] + [library] + [ROOT / p for p in SERIALIZED]
    assert {name for _node, name in calls} == {"minimal+include_implied"}
    assert len(calls) == len(urls), "every document is serialized exactly once"
    assert (tmp_path / "serializer-diagnostics.txt").read_text() == "diagnostics\n"


def test_serialize_loads_each_document_once_when_the_export_reads_the_library_and_the_authority_sources(
        monkeypatch, tmp_path) -> None:
    """Since the switch the manifest of the export holds the pinned library and the authority
    sources (PINNED_DEPENDENCIES, REVIEWED_ROOTS): the runner loads each document once and adds
    what the export leaves out, the fixtures."""
    production = [*runner.REFERENCED_SOURCES, *runner.AUTHORITY_SOURCES, runner.LIBRARY["label"]]
    urls = [f"file://{ROOT / path}" for path in production + list(runner.SERIALIZED_FIXTURES)]
    loaded: list = []
    calls = _fake_serializer(monkeypatch, urls, loaded=loaded)
    _manifest(monkeypatch, production)
    documents, _manifest_returned, _version = runner.serialize(tmp_path)
    assert loaded == [ROOT / path for path in production] + [ROOT / path for path in runner.SERIALIZED_FIXTURES]
    assert len(loaded) == len(set(loaded)), "no document is loaded twice"
    assert set(documents) == set(production) | set(runner.SERIALIZED_FIXTURES)
    assert len(calls) == len(urls)


def test_serialize_refuses_errors_a_missing_document_and_a_repeated_one(monkeypatch, tmp_path) -> None:
    library = tmp_path / "PLEML.sysml"
    production = list(runner.REFERENCED_SOURCES)
    every = [f"file://{ROOT / path}" for path in production + SERIALIZED] + [f"file://{library}"]
    _manifest(monkeypatch, production)
    _fake_serializer(monkeypatch, every, errors=True)
    with pytest.raises(ValueError, match="rejected"):
        runner.serialize(tmp_path, library)
    _fake_serializer(monkeypatch, every[1:])
    with pytest.raises(ValueError, match="coverage mismatch"):
        runner.serialize(tmp_path, library)
    _fake_serializer(monkeypatch, [*every, every[0]])
    with pytest.raises(ValueError, match="repeated a source document"):
        runner.serialize(tmp_path, library)


def test_serialize_refuses_another_host_or_serializer(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(platform, "machine", lambda: "aarch64")
    with pytest.raises(ValueError, match="x86_64"):
        runner.serialize(tmp_path, tmp_path / "PLEML.sysml")
    _fake_serializer(monkeypatch, [])
    monkeypatch.setattr(runner.importlib.metadata, "version", lambda name: "0.0.0")
    with pytest.raises(ValueError, match="differs from the reviewed pin"):
        runner.serialize(tmp_path, tmp_path / "PLEML.sysml")


# -- the authority bundle and the round trip ---------------------------------------------------------


def _documents() -> dict:
    labels = [runner.LIBRARY["label"], *PLEML, *runner.REFERENCED_SOURCES, "textual-notation-of-model/x.sysml"]
    return {label: [{"@id": f"{label}#{n}", "@type": "Namespace",
                     "ownedRelationship": [{"@id": "outside-the-bundle"}]} for n in range(2)] for label in labels}


def test_authority_keeps_needs_out_of_active_requirements(monkeypatch: pytest.MonkeyPatch) -> None:
    """The evaluator needs the classifier, not just its pruned identifier."""
    assets = f"{runner.SHARED_ASSETS_DIR}/example/obligations.sysml"
    checks = f"{runner.SHARED_ASSETS_DIR}/verification/checks.sysml"
    monkeypatch.setattr(runner, "shared_asset_sources", lambda: (assets, checks))
    graph = PlemlGraph(model=runner.FEATURE_MODELS[0], library=runner.LIBRARY["label"], assets=assets)
    model = graph.feature_model("ExampleModel")
    tree = graph.tree(model, "tree")
    feature = graph.feature(tree, "monitor", (0, 1))
    for name, count in (("included", 1), ("excluded", 0)):
        graph.setting(graph.configuration(model, name, tree), feature, (count, count))

    system = graph.shared_assets()
    graph.binding(system, feature)
    kernel = evaluator.REQUIREMENTS_KERNEL_SOURCE
    package = graph.element("Package", kernel, declaredName="SyntheticClassifiers")

    def obligation(name: str, classifier: str) -> tuple[str, str]:
        definition = graph.own(package, "OwningMembership", "RequirementDefinition",
                               member_name=classifier, declaredName=classifier)
        usage = graph.own(graph.asset_package, "OwningMembership", "RequirementUsage",
                          member_name=name, declaredName=name, declaredShortName=f"REQ-{name}")
        graph.typed(usage, definition)
        graph.subject(usage, "subjectSystem", system)
        return usage, definition

    need, need_type = obligation("driverNeed", "StakeholderNeedCandidate")
    requirement, requirement_type = obligation("reportStatus", "FunctionalRequirementCandidate")

    # No case has its own subject. The verified usage alone controls discovery and activation.
    def direct_case(owner: str, name: str) -> str:
        case = graph.own(owner, "OwningMembership", "VerificationCaseDefinition", declaredName=name)
        objective = graph.own(case, "ObjectiveMembership", "RequirementUsage")
        graph.relate(objective, "RequirementVerificationMembership", verifiedRequirement=ref(requirement))
        return case

    local = direct_case(graph.asset_package, "LocalCheck")
    check_package = graph.element("Package", checks, declaredName="Checks")
    separate = direct_case(check_package, "SeparateCheck")
    wrapped = graph.verification_case(graph.asset_package, "WrappedCheck", [requirement])
    check = graph.own(check_package, "OwningMembership", "VerificationCaseUsage", declaredName="checkStatus")
    graph.typed(check, separate)
    documents = _documents()
    for element in graph.elements:
        documents.setdefault(graph.sources[element["@id"]], []).append(element)
    bundle = runner.authority_bundle(documents, "a" * 40, b"library", read=lambda path: b"source")
    elements = list(bundle.elements.values())
    bindings = evaluator.kernel_bindings(synthetic_contract(), elements, bundle.element_sources)
    report = evaluator.evaluate(elements, bundle.element_sources, model_sources=[graph.model],
                                library_source=graph.library, kernel_bindings=bindings,
                                external_references=bundle.external_references)
    [result] = report["feature_models"]
    assert not result["integrity_errors"]
    rows = result["configurations"]
    assert len(rows) == 2 and all(row["valid"] for row in rows)
    assert bundle.element_sources[need] == bundle.element_sources[requirement] == assets
    assert {row["configuration"]: [req["element_id"] for req in row["active_requirements"]]
            for row in rows} == {"included": [requirement], "excluded": []}
    assert [row["authority"] for row in bundle.source_manifest if row["path"] == kernel] == ["reviewed"]
    retained = evaluator._Graph(elements, bundle.element_sources, bundle.external_references)
    for usage, definition in ((need, need_type), (requirement, requirement_type)):
        assert retained.generals(usage, "FeatureTyping") == [definition]
        assert retained.kind(definition) == "RequirementDefinition"
        assert retained.sources[definition] == kernel
    cases = {local, separate, wrapped, check}
    assert bundle.element_sources[separate] == checks
    assert {row["configuration"]: {case["element_id"] for case in row["active_verification_cases"]}
            for row in rows} == {"included": cases, "excluded": set()}
    for case in cases:
        assert retained.verified_requirements(case) == [requirement]


def test_the_authority_bundle_holds_exactly_the_authority_documents() -> None:
    read: list[str] = []
    bundle = runner.authority_bundle(_documents(), "a" * 40, b"library", read=lambda label: read.append(label) or b"source")
    assert sorted(read) == sorted([*PLEML, *runner.REFERENCED_SOURCES]), "only the library comes from outside"
    sources = set(bundle.element_sources.values())
    assert sources == {runner.LIBRARY["label"], *PLEML, *runner.REFERENCED_SOURCES}
    assert "textual-notation-of-model/x.sysml" not in sources
    roles = {entry["path"]: entry["authority"] for entry in bundle.source_manifest}
    assert roles[runner.LIBRARY["label"]] == "pinned-pleml-library"
    assert {roles[path] for path in runner.FEATURE_MODELS} == {"pleml-feature-model"}
    assert {roles[path] for path in runner.CONFIGURATIONS} == {"pleml-feature-configuration"}
    assert {roles[path] for path in runner.FIXTURES} == {"pleml-fixture"}
    assert {roles[path] for path in runner.REFERENCED_SOURCES} == {"reviewed"}
    assert next(e for e in bundle.source_manifest if e["path"] == runner.LIBRARY["label"])["sha256"] == runner.digest(b"library")
    # References that leave the bundle are pruned and recorded, never reconstructed.
    assert bundle.external_references and all(r["target_id"] == "outside-the-bundle" for r in bundle.external_references)
    documents = _documents()
    documents.pop(runner.FEATURE_MODELS[0])
    with pytest.raises(ValueError, match="missing from the serialization"):
        runner.authority_bundle(documents, "a" * 40, b"library", read=lambda label: b"source")


def test_authority_bundle_excludes_unreferenced_shared_assets(monkeypatch) -> None:
    """Unreferenced files under packages/shared-assets/ stay out of the receipt bundle."""
    unreferenced = f"{runner.SHARED_ASSETS_DIR}/vehicle/vehicle_system.sysml"
    documents = _documents()
    documents[unreferenced] = [{"@id": "veh#0", "@type": "Package"}]
    monkeypatch.setattr(runner, "shared_asset_sources", lambda root=runner.ROOT: (unreferenced,))
    read: list[str] = []
    bundle = runner.authority_bundle(documents, "a" * 40, b"library", read=lambda label: read.append(label) or b"source")
    assert unreferenced not in read
    assert unreferenced not in set(bundle.element_sources.values())


def test_compute_probe_is_serialized_but_connects_only_the_trial_bundle() -> None:
    probe = {f"{runner.PLE}/feature-configurations/fixtures/{stem}.sysml" for stem in (
        "vehicle_compute_probe_model", "central_linux_zonal_zephyr_probe")}
    assert probe <= set(runner.EXECUTOR_INPUTS)
    assert probe.isdisjoint(PLEML)
    docs = _documents()
    docs.update({path: [{"@id": path, "@type": "Package"}] for path in probe})
    normal = runner.authority_bundle(docs, "a" * 40, b"library", read=lambda _: b"source")
    trial = runner.authority_bundle(docs, "a" * 40, b"library", read=lambda _: b"source", compute_probe=True)
    assert probe.isdisjoint(normal.element_sources.values())
    assert set(trial.element_sources.values()) == set(normal.element_sources.values()) | probe
    assert {row["path"] for row in trial.source_manifest if row["authority"] == "pleml-fixture"} == (
        set(runner.FIXTURES) | probe)
    docs.pop(runner.COMPUTE_PROBE[1])
    with pytest.raises(ValueError, match="missing from the serialization"):
        runner.authority_bundle(docs, "a" * 40, b"library", read=lambda _: b"source", compute_probe=True)


def test_authority_bundle_includes_referenced_shared_assets_and_verifiers(monkeypatch) -> None:
    """Feature-model references pull in shared-asset targets, transitive dependencies, and verifiers."""
    domain_req = f"{runner.SHARED_ASSETS_DIR}/ee-vehicle-network/ee_requirements.sysml"
    vehicle_root = f"{runner.SHARED_ASSETS_DIR}/vehicle/vehicle_system.sysml"
    verifier = f"{runner.SHARED_ASSETS_DIR}/verification/ee_verification.sysml"
    verifier_helper = f"{runner.SHARED_ASSETS_DIR}/verification/ee_testbench.sysml"
    unrelated = f"{runner.SHARED_ASSETS_DIR}/adas-ad/vehicle_sensing_boundary.sysml"

    documents = _documents()
    # Feature model binds directly to domain_req.
    documents[runner.FEATURE_MODELS[0]].append({
        "@id": "fm#binding",
        "@type": "Dependency",
        "client": [{"@id": "ee-req#0"}],
        "supplier": [{"@id": f"{runner.FEATURE_MODELS[0]}#0"}],
    })
    # domain_req references vehicle_root (forward transitive dependency).
    documents[domain_req] = [
        {"@id": "ee-req#0", "@type": "RequirementUsage", "subject": {"@id": "veh-root#0"}},
    ]
    documents[vehicle_root] = [
        {"@id": "veh-root#0", "@type": "PartDefinition"},
    ]
    # verifier verifies domain_req (reverse closure via ownedRelationship) and depends on verifier_helper (forward closure).
    documents[verifier] = [
        {"@id": "vc#0", "@type": "VerificationCaseUsage", "ownedRelationship": [{"@id": "vc#sub"}, {"@id": "vc#tb"}]},
        {"@id": "vc#sub", "@type": "ReferenceSubsetting", "referencedFeature": {"@id": "ee-req#0"}},
        {"@id": "vc#tb", "@type": "FeatureTyping", "type": {"@id": "tb#0"}},
    ]
    documents[verifier_helper] = [
        {"@id": "tb#0", "@type": "PartDefinition"},
    ]
    # unrelated has no path from seeds or included shared assets.
    documents[unrelated] = [
        {"@id": "sens#0", "@type": "PartDefinition"},
    ]
    candidates = (domain_req, vehicle_root, verifier, verifier_helper, unrelated)
    monkeypatch.setattr(runner, "shared_asset_sources", lambda root=runner.ROOT: candidates)

    read: list[str] = []
    bundle = runner.authority_bundle(documents, "a" * 40, b"library", read=lambda label: read.append(label) or b"source")
    included_sources = set(bundle.element_sources.values())
    assert {domain_req, vehicle_root, verifier, verifier_helper} <= included_sources
    assert unrelated not in included_sources
    assert unrelated not in read


def test_authority_bundle_resolves_product_model_projection_roots_and_requirements(monkeypatch) -> None:
    """@ProductModelProjection string literals pull in the named root package and its requirements."""
    vehicle_sys = f"{runner.SHARED_ASSETS_DIR}/vehicle/vehicle_system.sysml"
    vehicle_req = f"{runner.SHARED_ASSETS_DIR}/vehicle/vehicle_requirements.sysml"
    sensing = f"{runner.SHARED_ASSETS_DIR}/adas-ad/vehicle_sensing_boundary.sysml"
    unrelated = f"{runner.SHARED_ASSETS_DIR}/other/unused.sysml"

    documents = _documents()
    kernel = "textual-notation-of-model/packages/methods/de4sdv/de4sdv_product_line_derivation.sysml"
    documents[kernel].extend([
        {"@id": "pmp#def", "@type": "MetadataDefinition", "declaredName": "ProductModelProjection"},
        {"@id": "pmp#attr_pkg", "@type": "AttributeUsage", "declaredName": "packageName"},
        {"@id": "pmp#attr_owner", "@type": "AttributeUsage", "declaredName": "ownerName"},
    ])
    documents[runner.FEATURE_MODELS[0]].extend([
        {
            "@id": "fm#pmp",
            "@type": "MetadataUsage",
            "ownedRelationship": [{"@id": "fm#pmp_ft"}, {"@id": "fm#pmp_m1"}, {"@id": "fm#pmp_m2"}],
        },
        {"@id": "fm#pmp_ft", "@type": "FeatureTyping", "type": {"@id": "pmp#def"}},
        {"@id": "fm#pmp_m1", "@type": "FeatureMembership", "memberElement": {"@id": "fm#pmp_f1"}},
        {"@id": "fm#pmp_f1", "@type": "ReferenceUsage", "ownedRelationship": [{"@id": "fm#pmp_r1"}, {"@id": "fm#pmp_v1"}]},
        {"@id": "fm#pmp_r1", "@type": "Redefinition", "redefinedFeature": {"@id": "pmp#attr_pkg"}},
        {"@id": "fm#pmp_v1", "@type": "FeatureValue", "memberElement": {"@id": "fm#pmp_lit1"}},
        {"@id": "fm#pmp_lit1", "@type": "LiteralString", "value": "DE4SDV_VehicleSystem"},
        {"@id": "fm#pmp_m2", "@type": "FeatureMembership", "memberElement": {"@id": "fm#pmp_f2"}},
        {"@id": "fm#pmp_f2", "@type": "ReferenceUsage", "ownedRelationship": [{"@id": "fm#pmp_r2"}, {"@id": "fm#pmp_v2"}]},
        {"@id": "fm#pmp_r2", "@type": "Redefinition", "redefinedFeature": {"@id": "pmp#attr_owner"}},
        {"@id": "fm#pmp_v2", "@type": "FeatureValue", "memberElement": {"@id": "fm#pmp_lit2"}},
        {"@id": "fm#pmp_lit2", "@type": "LiteralString", "value": "VehiclePhysicalSystem"},
    ])
    # vehicle_sys composes sensing; no @id reference points to vehicle_sys from feature_models.
    documents[vehicle_sys] = [
        {"@id": "veh#pkg", "@type": "Package", "declaredName": "DE4SDV_VehicleSystem",
         "ownedRelationship": [{"@id": "veh#om"}]},
        {"@id": "veh#om", "@type": "OwningMembership", "memberElement": {"@id": "veh#def"}},
        {"@id": "veh#def", "@type": "PartDefinition", "declaredName": "VehiclePhysicalSystem",
         "ownedRelationship": [{"@id": "veh#fm_sens"}]},
        {"@id": "veh#fm_sens", "@type": "FeatureMembership", "memberElement": {"@id": "veh#sens_part"}},
        {"@id": "veh#sens_part", "@type": "PartUsage", "type": [{"@id": "sens#def"}]},
    ]
    documents[sensing] = [
        {"@id": "sens#def", "@type": "PartDefinition", "declaredName": "VehicleSensingAssembly"},
    ]
    # vehicle_req targets VehiclePhysicalSystem via SubjectMembership -> ReferenceUsage -> FeatureTyping.
    documents[vehicle_req] = [
        {"@id": "vreq#def", "@type": "RequirementDefinition", "declaredName": "VehicleRequirements",
         "ownedRelationship": [{"@id": "vreq#sm"}]},
        {"@id": "vreq#sm", "@type": "SubjectMembership", "memberElement": {"@id": "vreq#subj"}},
        {"@id": "vreq#subj", "@type": "ReferenceUsage", "ownedRelationship": [{"@id": "vreq#ft"}]},
        {"@id": "vreq#ft", "@type": "FeatureTyping", "type": {"@id": "veh#def"}},
    ]
    documents[unrelated] = [
        {"@id": "unrel#pkg", "@type": "Package", "declaredName": "DE4SDV_Unrelated"},
    ]

    candidates = (vehicle_sys, vehicle_req, sensing, unrelated)
    monkeypatch.setattr(runner, "shared_asset_sources", lambda root=runner.ROOT: candidates)

    bundle = runner.authority_bundle(documents, "a" * 40, b"library", read=lambda label: b"source")
    included_sources = set(bundle.element_sources.values())
    assert {vehicle_sys, vehicle_req, sensing} <= included_sources
    assert unrelated not in included_sources


def test_authority_bundle_excludes_unrelated_vc_with_bare_namespace_import(monkeypatch) -> None:
    """A VerificationCase file with only a package NamespaceImport into an included asset stays excluded."""
    included_asset = f"{runner.SHARED_ASSETS_DIR}/adas-ad/vehicle_sensing_boundary.sysml"
    bare_import_vc = f"{runner.SHARED_ASSETS_DIR}/verification/unrelated_vc.sysml"

    documents = _documents()
    documents[runner.FEATURE_MODELS[0]].append({
        "@id": "fm#bind_sens",
        "@type": "Dependency",
        "client": [{"@id": "sens#asm"}],
        "supplier": [{"@id": f"{runner.FEATURE_MODELS[0]}#0"}],
    })
    documents[included_asset] = [
        {"@id": "sens#pkg", "@type": "Package", "declaredName": "DE4SDV_VehicleSensingBoundary"},
        {"@id": "sens#asm", "@type": "PartDefinition", "declaredName": "VehicleSensingAssembly"},
    ]
    documents[bare_import_vc] = [
        {"@id": "uvc#pkg", "@type": "Package", "ownedRelationship": [{"@id": "uvc#imp"}, {"@id": "uvc#om"}]},
        {"@id": "uvc#imp", "@type": "NamespaceImport", "importedNamespace": {"@id": "sens#pkg"}},
        {"@id": "uvc#om", "@type": "OwningMembership", "memberElement": {"@id": "uvc#vc"}},
        {"@id": "uvc#vc", "@type": "VerificationCaseUsage", "declaredName": "unrelatedCase"},
    ]
    monkeypatch.setattr(runner, "shared_asset_sources", lambda root=runner.ROOT: (included_asset, bare_import_vc))

    bundle = runner.authority_bundle(documents, "a" * 40, b"library", read=lambda label: b"source")
    included_sources = set(bundle.element_sources.values())
    assert included_asset in included_sources
    assert bare_import_vc not in included_sources


@pytest.mark.parametrize("url", ["http://localhost:9000", "https://127.0.0.1:9000", "http://10.0.0.1:9000",
                                 "http://127.0.0.1:0", "http://127.0.0.1:99999", "http://127.0.0.1"])
def test_the_round_trip_writes_only_to_an_ephemeral_loopback_api(url) -> None:
    with pytest.raises(ValueError, match="loopback"):
        runner.round_trip(SimpleNamespace(), url)


def test_the_round_trip_records_the_verified_production_import(monkeypatch) -> None:
    seen = {}

    def fake_import(client, bundle, *, project_name):
        seen.update(base_url=client.base_url, timeout=client.timeout, project_name=project_name)
        return SimpleNamespace(project_id="p", commit_id="c", element_count=4, internal_reference_count=2,
                               content_sha256="sha256:" + "0" * 64)

    monkeypatch.setattr(runner, "import_baseline", fake_import)
    record = runner.round_trip(SimpleNamespace(external_references=(1, 2)), "http://127.0.0.1:9000")
    assert seen == {"base_url": "http://127.0.0.1:9000", "timeout": runner.API_TIMEOUT_SECONDS,
                    "project_name": runner.API_PROJECT}
    assert record["verified"] is True and record["element_count"] == 4 and record["external_reference_count"] == 2
    assert "full-payload" in record["check"]


def test_the_round_trip_timeout_is_the_production_imports() -> None:
    """The API commits the bundle in one request, which outlasts the client's
    30-second default (run 39244883381), so the round trip uses the request
    timeout of the production import."""
    import re

    source = (ROOT / "scripts/import_sysml_api_baseline.py").read_text(encoding="utf-8")
    [timeout] = re.findall(r"^DEFAULT_API_TIMEOUT_SECONDS = ([0-9.]+)$", source, flags=re.MULTILINE)
    assert "ApiClient(api_url, timeout=api_timeout_seconds," in source
    # 600 s was refused by production at 122,423 elements (2026-11-07); both
    # paths follow the importer's default, which is sized for that import.
    assert runner.API_TIMEOUT_SECONDS == float(timeout) >= 3600.0


def test_the_bundle_is_written_plain_as_the_entry_points_input(tmp_path) -> None:
    """The evaluator's entry point compresses the elements itself: the runner keeps no second format."""
    from de4sdv.sysml_api.baseline import build_export_bundle

    bundle = build_export_bundle(git_commit="a" * 40, source_documents={"x.sysml": [{"@id": "e", "@type": "Package"}]})
    digests = runner._write_elements(bundle, tmp_path)
    text = (tmp_path / runner.ELEMENTS).read_bytes()
    assert json.loads(text) == bundle.to_dict()
    assert digests == {"json_sha256": runner.digest(text)}
    assert sorted(path.name for path in tmp_path.iterdir()) == [runner.ELEMENTS]


# -- the run ------------------------------------------------------------------------------------------


def _cli(*arguments: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-B", str(RUNNER), *arguments], cwd=cwd, capture_output=True, text=True)


@pytest.mark.parametrize("arguments, message", [
    (["--licensed", "--expected-executor", "a" * 40,
      "--api-url", "http://127.0.0.1:9000", "--out", str(ROOT / "inside")], "outside the repository"),
    (["--expected-executor", "a" * 40,
      "--api-url", "http://127.0.0.1:9000", "--out", "{tmp}/out"], "only --licensed"),
    (["--licensed", "--expected-executor", "a" * 40,
      "--api-url", "http://127.0.0.1:9000", "--out", "{tmp}/out"], "exact executor SHA"),
])
def test_the_runner_refuses_before_touching_any_input(tmp_path, arguments, message) -> None:
    result = _cli(*(argument.replace("{tmp}", str(tmp_path)) for argument in arguments), cwd=tmp_path)
    assert result.returncode == 2, result.stdout
    assert message in result.stderr
    assert not (tmp_path / "out").exists() and not (ROOT / "inside").exists()


def test_an_existing_output_directory_is_refused(tmp_path) -> None:
    (tmp_path / "out").mkdir()
    result = _cli("--licensed", "--expected-executor", "a" * 40,
                  "--api-url", "http://127.0.0.1:9000", "--out", str(tmp_path / "out"), cwd=tmp_path)
    assert result.returncode == 2 and "existing output directory" in result.stderr


def _trial_models() -> list[dict]:
    """Minimal evaluator double: the target has no projection path until composition."""
    host = {"package": "Platform", "owner": "Stack"}
    target = {"package": "Vehicle", "owner": "Runtime"}
    central = {"source": f"{runner.PLE}/feature-configurations/middleware_autoware_score_reference.sysml",
               "valid": True, "admission": {"admitted": True, "alternative": "scoreIntegrated"},
               "selected": ["platformStack", "platformStack.linux", "sensingBoundary"],
               "derived_variants": [{"variant_id": "adapter", "variant": "autowareToSCORE", "rule": "derive",
                                     "derivation": "adapterDerivation",
                                     "variation": "applicationMiddlewareAdapter", "projection_owner": "Platform::Stack"}]}
    zone = {"source": f"{runner.PLE}/feature-configurations/nxp_zephyr_vehicle_target_candidate.sysml",
            "valid": True, "selected": ["environment", "environment.zephyr"],
            "admission": {"admitted": False,
                          "reasons": ["selects content the governed scope does not admit: "
                                      "the feature family: deferred vehicleRuntimeVariability | "
                                      "environment.zephyr: not in the governed scope",
                                      "realizes no admitted alternative"]},
            "derived_variants": [{"variant_id": "os", "variation": "operatingSystem", "variant": "zephyr",
                                  "binding": "bindOS"}]}
    probe = {"source": runner.COMPUTE_PROBE[1], "configuration": "centralLinuxZonalZephyrProbe", "valid": True,
             "projection_name": None, "selected": ["centralCompute", "centralCompute.linux", "sensingBoundary",
                                                  "zonalCompute", "zonalCompute.environment", "zonalCompute.environment.zephyr"],
             "admission": {"evaluated": True, "admitted": False, "alternative": "scoreIntegrated",
                           "reasons": ["selects content the governed scope does not admit: "
                                       "zonalCompute family: deferred vehicleRuntimeVariability | "
                                       "zonalCompute.environment.zephyr: not in the governed scope"]},
             "derived_variants": [dict(central["derived_variants"][0]),
                                  dict(zone["derived_variants"][0], projection_owner="Vehicle::Runtime")]}
    return [{"tree": {"source": runner.FEATURE_MODELS[0]}, "projection": host, "configurations": [central]},
            {"tree": {"source": runner.FEATURE_MODELS[2], "element_id": "family"}, "projection": target,
             "configurations": [zone]},
            {"tree": {"source": runner.COMPUTE_PROBE[0]}, "integrity_errors": [], "configurations": [probe],
             "correspondences": [{"family_path": "zonalCompute", "family_id": "family", "classification": "deferred",
                                  "governed": "vehicleRuntimeVariability"}]}]


def _stub_run(monkeypatch, tmp_path, executor: str = "b" * 40, *, models=None) -> tuple[dict, argparse.Namespace]:
    monkeypatch.setattr(runner, "verify_library", lambda root=None: b"library")
    monkeypatch.setattr(runner, "git", lambda root, *args: executor if args[0] == "rev-parse" else "")
    monkeypatch.setattr(runner, "verified_file", lambda root, revision, relative: "0" * 64)
    documents = _documents()
    manifest = BaselineManifest(tuple(BaselineSource(path=p, authority="reviewed", sha256="0" * 64, size=1)
                                      for p in [*runner.REFERENCED_SOURCES, "textual-notation-of-model/x.sysml"]))
    monkeypatch.setattr(runner, "serialize", lambda out: (documents, manifest, runner.SERIALIZER_VERSION))
    scoped = {}
    monkeypatch.setattr(runner, "validate_scope_elements",
                        lambda elements, sources: scoped.update(sources=set(sources.values())) or {"schema": "scope"})
    documents.update({path: [{"@id": path, "@type": "Package"}] for path in runner.COMPUTE_PROBE})

    def payload(bundle, *, serializer):
        assert set(runner.COMPUTE_PROBE) <= set(bundle.element_sources.values())
        return {"models": _trial_models() if models is None else models}

    monkeypatch.setattr(runner.pleml_receipts, "payload_from_bundle", payload)
    monkeypatch.setattr(runner.pleml_receipts, "evaluate_payload", lambda data: {"feature_models": data["models"]})
    monkeypatch.setattr(runner, "round_trip", lambda bundle, url: {"verified": True})
    args = runner.build_parser().parse_args(["--licensed", "--expected-executor", executor,
                                             "--api-url", "http://127.0.0.1:9000", "--out", str(tmp_path / "out")])
    return scoped, args


def _stub_evaluator(monkeypatch, calls: dict, failures: list[str], comparison: list[str], replay: list[str]) -> None:
    def write_receipts(bundle, out, *, serializer, name, source_root=None):
        assert set(runner.COMPUTE_PROBE).isdisjoint(bundle.element_sources.values())
        calls["write"] = {"serializer": serializer, "name": name, "out": out, "source_root": source_root}
        out.mkdir(parents=True)
        (out / f"{name}.elements.json.xz").write_bytes(b"elements")
        (out / "sdv_product_line.receipt.json").write_text("{}")
        return {"elements": out / f"{name}.elements.json.xz", "receipts": [out / "sdv_product_line.receipt.json"],
                "failures": list(failures)}

    monkeypatch.setattr(runner, "write_receipts", write_receipts)
    monkeypatch.setattr(runner.pleml_receipts, "compare_with_committed",
                        lambda fresh, committed: calls.update(compare=(list(fresh), committed)) or list(comparison))
    monkeypatch.setattr(runner.pleml_receipts, "replay_committed",
                        lambda committed, root: calls.update(replay=(committed, root)) or list(replay))


@pytest.mark.parametrize("failures, comparison, replay, status, expected_code", [
    ([], [], [], "evaluated", 0),
    (["SDVProductLineFeatureModel: an integrity error"], [], [], "failed", 1),
    ([], ["sdv_product_line.receipt.json: the committed elements differ from the fresh serialization"], [],
     "failed", 1),
    ([], [], ["sdv_product_line.receipt.json: the committed evaluation does not reproduce"], "failed", 1),
])
def test_a_run_writes_the_receipts_and_runs_both_checks_of_the_committed_ones(
        monkeypatch, tmp_path, failures, comparison, replay, status, expected_code) -> None:
    """The comparison catches elements that are not this serialization's; the replay catches a receipt
    whose evaluation does not reproduce from genuine elements. Either fails the run."""
    calls: dict = {}
    _stub_evaluator(monkeypatch, calls, failures, comparison, replay)
    scoped, args = _stub_run(monkeypatch, tmp_path)
    record, code = runner.run(args)
    assert code == expected_code
    assert calls["write"] == {"serializer": {"name": "syside", "version": runner.SERIALIZER_VERSION,
                                             "options": "production export", "executor_revision": "b" * 40},
                              "name": runner.RECEIPTS_NAME, "out": tmp_path / "out/receipts",
                              "source_root": runner.ROOT}
    committed = ROOT / runner.RECEIPTS_DIR
    assert calls["compare"] == ([tmp_path / "out/receipts/sdv_product_line.receipt.json"], committed)
    assert calls["replay"] == (committed, ROOT)
    evaluation = record["evaluation"]
    assert {key: evaluation[key] for key in ("status", "elements", "receipts", "committed", "comparison", "replay",
                                             "failures")} == {
        "status": status, "elements": f"{runner.RECEIPTS_NAME}.elements.json.xz",
        "receipts": ["sdv_product_line.receipt.json"], "committed": runner.RECEIPTS_DIR,
        "comparison": comparison, "replay": replay, "failures": failures + comparison + replay}
    assert record["api_round_trip"] == {"verified": True}
    assert record["referenced_shared_assets"] == []
    assert record["qualified"] is False and record["native_expression_executed"] is False
    assert record["authority_effective"] is True and record["executor_revision"] == "b" * 40
    # The governed scope is validated on the production documents only.
    assert scoped["sources"] == {*runner.REFERENCED_SOURCES, "textual-notation-of-model/x.sysml"}
    assert json.loads((tmp_path / "out/authority-run.json").read_text()) == record


@pytest.mark.parametrize("change", [
    None, "invalid", "admitted", "reason", "wrong_path", "central_blocked", "family", "selection", "owner",
    "adapter", "derivation", "missing_variant", "product_name", "integrity", "not_evaluated", "alternative",
])
def test_compute_probe_checks_the_combined_decision_even_when_receipts_pass(monkeypatch, tmp_path, change):
    models = _trial_models()
    model = models[-1]
    decision = model["configurations"][0]
    if change == "invalid":
        decision["valid"] = False
    elif change == "admitted":
        decision["admission"]["admitted"] = True
    elif change == "reason":
        decision["admission"]["reasons"] = ["other: not in the governed scope"]
    elif change == "wrong_path":
        reasons = decision["admission"]["reasons"]
        reasons[0] = reasons[0].replace("zonalCompute family", "network.zonalCompute family")
    elif change == "central_blocked":
        decision["admission"]["reasons"][0] += " | centralCompute.linux: not in the governed scope"
    elif change == "family":
        model["correspondences"][0]["family_id"] = "wrong"
    elif change == "selection":
        decision["selected"][-1] = "centralCompute.zephyr"
    elif change == "owner":
        decision["derived_variants"][1]["projection_owner"] = "Platform::Stack"
    elif change == "adapter":
        decision["derived_variants"][0]["variant_id"] = "wrong"
    elif change == "derivation":
        decision["derived_variants"][0]["derivation"] = "anotherDerivation"
    elif change == "missing_variant":
        decision["derived_variants"].pop()
    elif change == "product_name":
        decision["projection_name"] = "NotAProbe"
    elif change == "integrity":
        model["integrity_errors"] = ["unexpected error"]
    elif change == "not_evaluated":
        decision["admission"]["evaluated"] = False
    elif change == "alternative":
        decision["admission"]["alternative"] = None
    _stub_evaluator(monkeypatch, {}, [], [], [])
    _scope, args = _stub_run(monkeypatch, tmp_path, models=models)
    record, code = runner.run(args)
    assert record["evaluation"]["failures"] == []
    assert code == (0 if change is None else 1)
    assert "compute_probe" in record
    assert bool(record["compute_probe"]["failures"]) == (change is not None)
    assert record["compute_probe"]["decision"] == decision


def test_the_authority_is_effective_exactly_from_the_switch(monkeypatch) -> None:
    """The switch (ADR 0022, step S6): the API baseline pins the library and the export
    reads every authority source. Without either, a run states the authority not in effect."""
    from de4sdv.sysml_api import baseline

    assert runner.authority_effective() is True
    fenced = tuple(root for root in baseline.REVIEWED_ROOTS if "feature-" not in root.as_posix())
    monkeypatch.setattr(baseline, "REVIEWED_ROOTS", fenced)
    assert runner.authority_effective() is False
    monkeypatch.undo()
    unpinned = tuple(path for path in baseline.PINNED_DEPENDENCIES if "pleml" not in path.as_posix())
    monkeypatch.setattr(baseline, "PINNED_DEPENDENCIES", unpinned)
    assert runner.authority_effective() is False


def test_a_code_identity_difference_is_recorded_as_an_advisory_and_never_fails_the_run(monkeypatch, tmp_path) -> None:
    calls: dict = {}
    _stub_evaluator(monkeypatch, calls, [], [], [])
    monkeypatch.setattr(runner.pleml_receipts, "evaluator_advisories",
                        lambda receipt: ["evaluated by another revision of de4sdv/semantic/validation.py"])
    monkeypatch.setattr(runner.pleml_receipts, "source_advisories", lambda receipt, root: [])
    _scoped, args = _stub_run(monkeypatch, tmp_path)
    record, code = runner.run(args)
    assert code == 0 and record["evaluation"]["status"] == "evaluated"
    assert record["evaluation"]["advisories"] == ["evaluated by another revision of de4sdv/semantic/validation.py"]


def test_the_code_that_decides_the_receipts_is_pinned_like_the_runners_inputs() -> None:
    """The code that decides the receipts must not move during a run either: the PLEML-owned modules
    the evaluator records, and the production modules of the kernel binding it reads."""
    assert set(runner.RUN_INPUTS) == (set(runner.EXECUTOR_INPUTS) | set(runner.pleml_receipts.EVALUATOR_MODULES)
                                      | set(runner.EVALUATION_DEPENDENCIES))
    assert len(runner.RUN_INPUTS) == len(set(runner.RUN_INPUTS))
    for path in runner.RUN_INPUTS:
        assert (ROOT / path).is_file(), path
    assert "scripts/run_pleml_configuration_evaluation.py" in runner.RUN_INPUTS
    # The evaluator's direct imports of shared code are pinned: none is left outside the run inputs.
    import re

    imported = set()
    for module in runner.pleml_receipts.EVALUATOR_MODULES:
        for name in re.findall(r"^\s*from (de4sdv(?:\.\w+)+) import", (ROOT / module).read_text(encoding="utf-8"),
                               re.MULTILINE):
            imported.add(name.replace(".", "/") + ".py")
    imported |= {"de4sdv/semantic/validation.py", "de4sdv/semantic/model_contract.py"}  # imported by relative name
    shared = {path for path in imported if (ROOT / path).is_file()}
    assert shared <= set(runner.RUN_INPUTS), sorted(shared - set(runner.RUN_INPUTS))
