#!/usr/bin/env python3
"""Licensed validation, serialization, API round trip and receipts of the PLEML feature models.

This is the runner of the PLE authority job (ADR 0022, the former PLE-S
workflow). Licensed mode loads the reviewed model roots and the pinned
dependencies of the API baseline, among them the exact-pinned PLEML library
(PLEML 1.1.1 as the production Sysand lock installs it, byte-checked against
its release tag), the three PLEML feature models and their configurations,
together with the fixtures (the invalid configuration and the probes),
in one model with the pinned serializer and refuses any error diagnostic. It
serializes every document once with the production export's options,
validates the governed product-line scope exactly as production does, builds
the authority bundle (the PLEML documents, the shared-asset supersets, the
governed scope and the library), imports it into an ephemeral SysML v2 API
and verifies the full-payload readback. It then hands the bundle to the entry
point of the DE4SDV evaluator (ADR 0022, step S2), which writes the
compressed elements and one receipt per feature model, and runs both checks
of the committed receipts: their elements must equal the fresh ones, and
their evaluations must reproduce offline. A separate evaluation adds the
compute probe to the same inputs without joining the receipt components.

Since the authority switch (step S6) the feature models and configurations
are model roots of the export, and the receipts are the configuration
authority's record (ADR 0022, decision 5). Nothing here executes a PLEML
constraint body natively, qualifies anything or claims compliance; every
record says ``qualified: false``.
"""
from __future__ import annotations

import argparse
import importlib
import importlib.metadata
import json
import platform
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Sequence
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from de4sdv.semantic import pleml_configuration, pleml_package, pleml_receipts
from de4sdv.sysml_api import baseline
from de4sdv.sysml_api.baseline import BaselineExportBundle, BaselineManifest, build_export_bundle
from de4sdv.sysml_api.client import ApiClient
from de4sdv.sysml_api.ingestion import import_baseline
from de4sdv.sysml_api.product_line_scope import validate_scope_elements
from de4sdv.sysml_api.repository import element_id
from scripts.run_ple_qualification import PLEML_INPUTS, SERIALIZER_VERSION, digest, git, verified_file
from scripts.run_pleml_configuration_evaluation import write_receipts

PLE = "model-based-product-line-engineering"
#: Top-level PLEML feature models (one receipt per connected family component).
RECEIPT_FEATURE_MODELS = (
    f"{PLE}/feature-models/sdv_product_line.sysml",
    f"{PLE}/feature-models/engineering_execution_environments.sysml",
    f"{PLE}/feature-models/vehicle_execution_environments.sysml",
)
#: Connected System 1 PLEML sub-tree definitions composed by sdv_product_line.sysml (ADR 0029).
SUB_TREE_MODELS = (
    f"{PLE}/feature-models/platform_stack.sysml",
    f"{PLE}/feature-models/vehicle_sensing.sysml",
    f"{PLE}/feature-models/vehicle_capabilities.sysml",
)
#: Every PLEML feature-model document in the authority roots.
FEATURE_MODELS = (*RECEIPT_FEATURE_MODELS, *SUB_TREE_MODELS)
#: The PLEML feature configurations of the served model, one per committed product-model projection.
CONFIGURATIONS = (
    f"{PLE}/feature-configurations/aebs_autoware_linux_lidar_camera.sysml",
    f"{PLE}/feature-configurations/middleware_autoware_aaos_sdv_reference.sysml",
    f"{PLE}/feature-configurations/middleware_autoware_score_reference.sysml",
    f"{PLE}/feature-configurations/closed_loop_driving_autoe2e_score_reference.sysml",
    f"{PLE}/feature-configurations/driver_assistance_visionpilot_score_reference.sysml",
    f"{PLE}/feature-configurations/apollo_qnx_qvm.sysml",
    f"{PLE}/feature-configurations/inc_aebs_009a_jetson.sysml",
    f"{PLE}/feature-configurations/apple_silicon_macos_candidate.sysml",
    f"{PLE}/feature-configurations/nxp_zephyr_vehicle_target_candidate.sysml",
)
#: The authority roots: the feature models and the member configurations.
AUTHORITY_SOURCES = FEATURE_MODELS + CONFIGURATIONS
#: The probes of step S4 (plan section 5), fixture configurations that the
#: receipts evaluate. Ten restate probe selections of the retired PLE-S record,
#: and seven probe the closed world: the four unsupported application-middleware
#: pairs, one hand-picked adapter and the two allowed pairs that no other
#: configuration exercises. Until S7 the parity check compared each with the
#: configurator's verdict on the same selection.
PARITY_PROBES = tuple(f"{PLE}/feature-configurations/fixtures/parity-probes/{name}.sysml" for name in (
    "both_integration_modes_probe",
    "no_integration_mode_probe",
    "autosar_adaptive_acrn_probe",
    "openpilot_no_middleware_probe",
    "radar_only_sensing_probe",
    "lidar_only_sensing_probe",
    "camera_only_sensing_probe",
    "vehicle_target_aebs_off_probe",
    "adaptive_cruise_control_probe",
    "mixed_derived_set_probe",
    "openpilot_android_sdv_pair_probe",
    "openpilot_autosar_adaptive_pair_probe",
    "apollo_android_sdv_pair_probe",
    "apollo_autosar_adaptive_pair_probe",
    "hand_picked_adapter_probe",
    "openpilot_eclipse_score_pair_probe",
    "apollo_no_middleware_pair_probe",
))
#: The invalid configuration and parity probes included in the receipts.
FIXTURES = (f"{PLE}/feature-configurations/fixtures/invalid_score_android.sysml", *PARITY_PROBES)
#: This composition connects two otherwise independent receipt components.
#: Serialize it with the same definitions, but evaluate it outside the receipts.
COMPUTE_PROBE = (
    f"{PLE}/feature-configurations/fixtures/vehicle_compute_probe_model.sysml",
    f"{PLE}/feature-configurations/fixtures/central_linux_zonal_zephyr_probe.sysml",
)
SERIALIZED_FIXTURES = (*FIXTURES, *COMPUTE_PROBE)
#: Reviewed documents the PLEML models reference: the shared-asset supersets
#: their bindings and derivations target, the governed scope their
#: correspondences target, and the kernel definitions of their derivation
#: rules, projection metadata and requirement classifiers. Without the
#: classifiers a stakeholder need can look like a leaf requirement.
REFERENCED_SOURCES = (
    "textual-notation-of-model/packages/architecture/sdv_platform_stack.sysml",
    "textual-notation-of-model/packages/architecture/execution_environments.sysml",
    f"{PLE}/scoping/de4sdv_aebs_product_line_scope.sysml",
    "textual-notation-of-model/packages/methods/de4sdv/de4sdv_product_line_derivation.sysml",
    pleml_configuration.REQUIREMENTS_KERNEL_SOURCE,
)
#: Directory where living shared-asset SysML files reside under ADR 0029.
SHARED_ASSETS_DIR = "textual-notation-of-model/packages/shared-assets"


def shared_asset_sources(root: Path = ROOT) -> tuple[str, ...]:
    """Sorted repository-relative paths of living shared-asset SysML files under ``SHARED_ASSETS_DIR``."""
    base = root / SHARED_ASSETS_DIR
    if not base.is_dir():
        return ()
    return tuple(sorted(
        path.relative_to(root).as_posix()
        for path in base.rglob("*.sysml")
        if path.is_file() and not path.is_symlink()
    ))

#: The pinned PLEML library: PLEML 1.1.1 as the production Sysand lock installs it
#: (ADR 0022, decision 1), byte-checked against the committed record of its release
#: tag. ``pleml_package`` is the one place that names it, and the label of the
#: library document in the bundle is its repository path, ``LIBRARY_PATH``.
LIBRARY = {
    "provisioning": "sysand",
    "package": pleml_package.PACKAGE,
    "version": pleml_package.RELEASE.version,
    "tag": pleml_package.RELEASE.tag,
    "tag_commit": pleml_package.RELEASE.tag_commit,
    "label": pleml_package.LIBRARY_PATH.as_posix(),
    "sha256": pleml_package.RELEASE.library.sha256,
    "lock": (pleml_package.PROJECT / "sysand-lock.toml").as_posix(),
}
LIBRARY_PATH = ROOT / pleml_package.LIBRARY_PATH


def authority_effective() -> bool:
    """Whether the PLEML authority is in effect on this revision: the switch (ADR 0022, step S6).

    The value is structural: this revision's selectors read the authority
    sources. The API baseline pins the library, and the export reads every
    authority source. A pull-request head therefore reads true before the
    switch takes governance or deployment effect. A run record states it beside
    ``qualified: false``; it is never a qualification.
    """
    return (pleml_package.LIBRARY_PATH in baseline.PINNED_DEPENDENCIES
            and all(baseline.reviewed_source(source) for source in AUTHORITY_SOURCES))


def verify_library(root: Path = ROOT) -> bytes:
    """The installed library's bytes, refused unless the pinned package is the recorded release.

    The byte check of ``pleml_package`` runs first: the exact pin, the locked
    archive and every file byte-identical to the release tag.
    """
    pleml_package.verify_installed(root)
    path = root / pleml_package.LIBRARY_PATH
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"the PLEML library is not installed as a regular file at {pleml_package.LIBRARY_PATH}")
    data = path.read_bytes()
    if digest(data) != LIBRARY["sha256"]:
        raise ValueError("the PLEML library differs from the pinned bytes")
    return data


#: The runner's inputs, each once: since the switch the PLEML pin is in the production
#: lock, which is also one of the qualification runner's PLEML inputs.
EXECUTOR_INPUTS = tuple(dict.fromkeys((
    "scripts/run_ple_authority.py",
    "scripts/run_ple_qualification.py",
    "scripts/export_sysml_api_baseline.py",
    "de4sdv/sysml_api/baseline.py",
    "de4sdv/sysml_api/client.py",
    "de4sdv/sysml_api/ingestion.py",
    "de4sdv/sysml_api/product_line_scope.py",
    "de4sdv/sysml_api/repository.py",
    "sysand-lock.toml",
    *PLEML_INPUTS,
    *AUTHORITY_SOURCES,
    *SERIALIZED_FIXTURES,
)))
#: The shared modules the evaluator imports directly for the kernel binding of ADR 0011 (contract,
#: model contract, binding validation, revision identity). The evaluator's own record of the code it
#: ran, ``EVALUATOR_MODULES``, names the PLEML-owned files only.
EVALUATION_DEPENDENCIES = (
    "de4sdv/semantic/kernel_contract.py",
    "de4sdv/semantic/model_contract.py",
    "de4sdv/semantic/validation.py",
    "de4sdv/sysml_api/revisions.py",
)
#: What a run pins by digest and records: the code the runner and the evaluator import directly.
#: Semantic drift in other shared code is caught by the unlicensed replay, not by this list.
RUN_INPUTS = tuple(dict.fromkeys((*EXECUTOR_INPUTS, *pleml_receipts.EVALUATOR_MODULES, *EVALUATION_DEPENDENCIES)))
RUN_SCHEMA = "de4sdv.ple-authority-run/v1"
#: The export bundle, as the evaluator's entry point reads it.
ELEMENTS = "authority-elements.json"
#: The committed receipts and their compressed elements (the owner's yes of 2026-10-19).
RECEIPTS_DIR = f"{PLE}/feature-models/receipts"
#: The file stem of the compressed elements: ``<name>.elements.json.xz``.
RECEIPTS_NAME = "pleml-feature-models"
API_PROJECT = "DE4SDV isolated PLE authority round trip"
#: The production import's request timeout (scripts/import_sysml_api_baseline.py).
#: The API commits the authority bundle in one request, which outlasts the
#: client's 30-second default (run 39244883381).
API_TIMEOUT_SECONDS = 3600.0

Documents = dict[str, list[dict[str, Any]]]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--licensed", action="store_true",
                        help="fresh serialization with the pinned licensed serializer on the x86_64 runner")
    parser.add_argument("--expected-executor", required=True, help="exact executor SHA")
    parser.add_argument("--api-url", required=True, help="ephemeral loopback SysML v2 API, e.g. http://127.0.0.1:9000")
    parser.add_argument("--out", type=Path, required=True,
                        help="output directory; must not exist and must be outside the repository")
    return parser


def document_label(url: object, library_path: Path = LIBRARY_PATH) -> str:
    """The source label of a serialized document: repository-relative, or the pinned library."""
    parsed = urlparse(str(url))
    candidate = Path(unquote(parsed.path if parsed.scheme == "file" else str(url))).resolve()
    if candidate == library_path.resolve():
        return LIBRARY["label"]
    try:
        return candidate.relative_to(ROOT.resolve()).as_posix()
    except ValueError as exc:
        raise ValueError(f"serializer produced a document outside the reviewed sources: {url}") from exc


def _element_array(serialized: str, label: str) -> list[dict[str, Any]]:
    values = json.loads(serialized)
    if not isinstance(values, list) or not all(isinstance(item, dict) for item in values):
        raise ValueError(f"serializer did not produce an element array for {label}")
    return values


def serialize(out: Path, library_path: Path = LIBRARY_PATH) -> tuple[Documents, BaselineManifest, str]:
    """Load the reviewed roots, the library and the PLEML documents in one model; serialize once.

    Every document is serialized with the production export's options, so the
    governed scope is validated, and the PLEML documents are evaluated, on the
    shapes the served model carries.
    """
    if platform.machine() not in {"x86_64", "AMD64"}:
        raise ValueError("licensed Syside requires the supported x86_64 runner; not executed on this host")
    syside = importlib.import_module("syside")
    version = importlib.metadata.version("syside")
    if version != SERIALIZER_VERSION:
        raise ValueError("installed serializer differs from the reviewed pin")
    from scripts.export_sysml_api_baseline import _serialization_options as production_options

    manifest = BaselineManifest.discover(ROOT)
    pleml = (*AUTHORITY_SOURCES, *SERIALIZED_FIXTURES)
    # Since the switch the export reads the library and the authority sources
    # itself (PINNED_DEPENDENCIES, REVIEWED_ROOTS): each document is loaded
    # once, and the runner adds what the export leaves out, the fixtures.
    production = [source.path for source in manifest.sources]
    paths = [library_path if path == LIBRARY["label"] else ROOT / path for path in production]
    if LIBRARY["label"] not in production:
        paths.append(library_path)
    paths += [ROOT / path for path in pleml if path not in production]
    model, diagnostics = syside.try_load_model(paths)
    (out / "serializer-diagnostics.txt").write_text(str(diagnostics) + "\n")
    if diagnostics.contains_errors(warnings_as_errors=False):
        raise ValueError(
            "the serializer rejected the reviewed roots with the pinned library and the "
            "PLEML documents; see serializer-diagnostics.txt"
        )
    options = production_options()
    documents: Documents = {}
    for document in model.user_docs:
        with document.lock() as locked:
            label = document_label(locked.url, library_path)
            if label in documents:
                raise ValueError(f"serializer repeated a source document: {label}")
            documents[label] = _element_array(syside.json.dumps(locked.root_node, options), label)
    expected = {source.path for source in manifest.sources} | {LIBRARY["label"], *pleml}
    if set(documents) != expected:
        raise ValueError(
            "serializer source coverage mismatch: "
            f"missing={sorted(expected - set(documents))}, unexpected={sorted(set(documents) - expected)}"
        )
    return documents, manifest, version


def flatten(documents: Documents) -> tuple[list[dict[str, Any]], dict[str, str]]:
    elements: list[dict[str, Any]] = []
    sources: dict[str, str] = {}
    for label, values in documents.items():
        for element in values:
            identifier = element_id(element)
            if not identifier:
                raise ValueError(f"serialized element without identity in {label}")
            if identifier in sources:
                raise ValueError(f"serialized element identity repeated across documents: {identifier}")
            sources[identifier] = label
            elements.append(element)
    return elements, sources


def _authority_role(path: str) -> str:
    if path == LIBRARY["label"]:
        return "pinned-pleml-library"
    if path in FEATURE_MODELS:
        return "pleml-feature-model"
    if path in CONFIGURATIONS:
        return "pleml-feature-configuration"
    if path in SERIALIZED_FIXTURES:
        return "pleml-fixture"
    return "reviewed"


def _repository_bytes(label: str) -> bytes:
    return (ROOT / label).read_bytes()


_REVERSE_SHARED_ASSET_ELEMENT_TYPES = frozenset({
    "RequirementDefinition",
    "RequirementUsage",
    "VerificationCaseDefinition",
    "VerificationCaseUsage",
})
_CONTAINER_DEF_TYPES = frozenset({
    "ActionDefinition",
    "ConnectionDefinition",
    "InterfaceDefinition",
    "ItemDefinition",
    "OccurrenceDefinition",
    "PartDefinition",
    "PortDefinition",
    "RequirementDefinition",
})
_IMPORT_RELATIONSHIP_TYPES = frozenset({"MembershipImport", "NamespaceImport"})
_PROJECTION_METADATA_NAME = "ProductModelProjection"
_PROJECTION_KERNEL_SOURCE = "textual-notation-of-model/packages/methods/de4sdv/de4sdv_product_line_derivation.sysml"


def _iter_referenced_ids(value: object, *, top_level: bool = False) -> Iterable[str]:
    """Yield every serialized SysML ``@id`` reference nested inside ``value``."""
    if isinstance(value, dict):
        if not top_level:
            identifier = element_id(value)
            if identifier:
                yield identifier
        for key, item in value.items():
            if top_level and key in {"@id", "elementId", "id"}:
                continue
            yield from _iter_referenced_ids(item, top_level=False)
    elif isinstance(value, list):
        for item in value:
            yield from _iter_referenced_ids(item, top_level=False)


def _declared_name(elem: dict[str, Any]) -> str:
    return str(elem.get("declaredName") or elem.get("name") or "")


def _projection_roots_from_seeds(
    documents: Documents,
    by_id: dict[str, dict[str, Any]],
    seeds: Sequence[str],
) -> set[tuple[str, str]]:
    """Extract ``(packageName, ownerName)`` pairs from ``@ProductModelProjection`` metadata on seed documents."""
    proj_def_ids = {
        identifier
        for label in seeds
        for elem in documents.get(label, ())
        if (identifier := element_id(elem))
        and elem.get("@type") == "MetadataDefinition"
        and _declared_name(elem) == _PROJECTION_METADATA_NAME
        and (label == _PROJECTION_KERNEL_SOURCE or _PROJECTION_KERNEL_SOURCE not in documents)
    }
    if not proj_def_ids:
        return set()

    pairs: set[tuple[str, str]] = set()
    for label in seeds:
        for elem in documents.get(label, ()):
            if elem.get("@type") != "MetadataUsage":
                continue
            rel_ids = [rid for item in (elem.get("ownedRelationship") or ()) if (rid := element_id(item))]
            typed_as_projection = False
            for rid in rel_ids:
                rel = by_id.get(rid)
                if rel is None or rel.get("@type") != "FeatureTyping":
                    continue
                if element_id(rel.get("type")) in proj_def_ids or element_id(rel.get("general")) in proj_def_ids:
                    typed_as_projection = True
                    break
            if not typed_as_projection:
                continue

            fields: dict[str, str] = {}
            for rid in rel_ids:
                rel = by_id.get(rid)
                if rel is None or rel.get("@type") not in {"FeatureMembership", "OwningMembership"}:
                    continue
                member_id = element_id(rel.get("memberElement"))
                if member_id is None:
                    owned = rel.get("ownedRelatedElement") or ()
                    member_id = element_id(owned[0]) if owned else None
                member = by_id.get(member_id) if member_id else None
                if member is None:
                    continue

                field_name = _declared_name(member) or str(rel.get("memberName") or "")
                literal_val: str | None = None
                for crel_ref in member.get("ownedRelationship") or ():
                    crel = by_id.get(element_id(crel_ref) or "")
                    if crel is None:
                        continue
                    ctype = crel.get("@type")
                    if ctype == "Redefinition":
                        redef = by_id.get(element_id(crel.get("redefinedFeature")) or "")
                        if redef is not None and _declared_name(redef):
                            field_name = _declared_name(redef)
                    elif ctype == "FeatureValue":
                        val_id = element_id(crel.get("memberElement"))
                        if val_id is None:
                            owned_vals = crel.get("ownedRelatedElement") or ()
                            val_id = element_id(owned_vals[0]) if owned_vals else None
                        val_elem = by_id.get(val_id) if val_id else None
                        if val_elem is not None and isinstance(val_elem.get("value"), str):
                            literal_val = val_elem["value"]
                if field_name and literal_val is not None:
                    fields[field_name] = literal_val

            pkg_name = fields.get("packageName")
            owner_name = fields.get("ownerName")
            if pkg_name and owner_name:
                pairs.add((pkg_name, owner_name))
    return pairs


def _matching_projection_candidate_docs(
    documents: Documents,
    by_id: dict[str, dict[str, Any]],
    candidate_set: set[str],
    projection_pairs: set[tuple[str, str]],
) -> set[str]:
    """Candidate shared-asset docs declaring a ``(Package, container definition)`` named by ``@ProductModelProjection``."""
    if not projection_pairs:
        return set()
    matched: set[str] = set()
    for cand in sorted(candidate_set):
        for elem in documents.get(cand, ()):
            if elem.get("@type") not in {"Package", "LibraryPackage"}:
                continue
            pkg_name = _declared_name(elem)
            if not pkg_name:
                continue
            for rel_ref in elem.get("ownedRelationship") or ():
                rel = by_id.get(element_id(rel_ref) or "")
                if rel is None or rel.get("@type") not in {"OwningMembership", "FeatureMembership"}:
                    continue
                member_id = element_id(rel.get("memberElement"))
                if member_id is None:
                    owned = rel.get("ownedRelatedElement") or ()
                    member_id = element_id(owned[0]) if owned else None
                member = by_id.get(member_id) if member_id else None
                if member is None or member.get("@type") not in _CONTAINER_DEF_TYPES:
                    continue
                if (pkg_name, _declared_name(member)) in projection_pairs:
                    matched.add(cand)
                    break
    return matched


def _reverse_requirement_or_vc_target_docs(
    documents: Documents,
    by_id: dict[str, dict[str, Any]],
    elem_to_doc: dict[str, str],
    cand: str,
) -> set[str]:
    """External docs referenced inside the owned subtrees of Requirement/VerificationCase elements in ``cand``.

    Walks only owned subtrees of ``Requirement*`` and ``VerificationCase*``
    declarations (ignoring top-level ``NamespaceImport``/``MembershipImport``
    and unrelated package members) so bare package imports never pull unrelated
    verification or requirement files into the authority bundle.
    """
    elements = documents.get(cand, ())
    roots = [
        identifier
        for elem in elements
        if (identifier := element_id(elem))
        and str(elem.get("@type") or "") in _REVERSE_SHARED_ASSET_ELEMENT_TYPES
    ]
    if not roots:
        return set()

    visited: set[str] = set()
    stack = list(roots)
    targets: set[str] = set()
    while stack:
        current_id = stack.pop()
        if current_id in visited:
            continue
        visited.add(current_id)
        elem = by_id.get(current_id)
        if elem is None or elem_to_doc.get(current_id) != cand:
            continue
        if str(elem.get("@type") or "") in _IMPORT_RELATIONSHIP_TYPES:
            continue
        for ref_id in _iter_referenced_ids(elem, top_level=True):
            target_doc = elem_to_doc.get(ref_id)
            if target_doc and target_doc != cand:
                targets.add(target_doc)
        for child_key in ("ownedRelationship", "ownedRelatedElement"):
            for child_ref in elem.get(child_key) or ():
                child_id = element_id(child_ref)
                if child_id and child_id not in visited and elem_to_doc.get(child_id) == cand:
                    stack.append(child_id)
        member_id = element_id(elem.get("memberElement"))
        if (
            member_id
            and member_id not in visited
            and elem_to_doc.get(member_id) == cand
            and str(elem.get("@type") or "") not in _IMPORT_RELATIONSHIP_TYPES
        ):
            stack.append(member_id)
    return targets


def referenced_shared_asset_sources(
    documents: Documents,
    *,
    seed_labels: Sequence[str] | None = None,
    shared_candidates: Sequence[str] | None = None,
) -> tuple[str, ...]:
    """Shared-asset files transitively reached from the authority bundle seeds.

    Starts from ``seed_labels`` and any ``shared_candidates`` document naming a
    ``(Package, container definition)`` targeted by ``@ProductModelProjection``
    metadata on a seed document. Walks serialized ``@id`` references forward
    into ``shared_candidates``, then adds any candidate whose ``Requirement*``
    or ``VerificationCase*`` owned subtrees reference an already-included
    shared-asset file, continuing forward from newly added files. Reverse
    closure targets only included ``shared_candidates`` (not static
    ``REFERENCED_SOURCES``) until remaining supersets move under
    ``SHARED_ASSETS_DIR``. Unreferenced files under ``SHARED_ASSETS_DIR`` stay
    outside the authority bundle until a feature model binds or projects them.
    """
    seeds = (
        tuple(seed_labels)
        if seed_labels is not None
        else (LIBRARY["label"], *AUTHORITY_SOURCES, *FIXTURES, *REFERENCED_SOURCES)
    )
    candidates = (
        tuple(shared_candidates)
        if shared_candidates is not None
        else tuple(path for path in shared_asset_sources() if path in documents)
    )
    candidate_set = {path for path in candidates if path in documents}
    if not candidate_set:
        return ()

    by_id: dict[str, dict[str, Any]] = {}
    elem_to_doc: dict[str, str] = {}
    for label, elements in documents.items():
        for elem in elements:
            identifier = element_id(elem)
            if identifier:
                by_id[identifier] = elem
                elem_to_doc[identifier] = label

    def _doc_target_docs(doc_label: str) -> set[str]:
        targets: set[str] = set()
        for elem in documents.get(doc_label, ()):
            for ref_id in _iter_referenced_ids(elem, top_level=True):
                target_doc = elem_to_doc.get(ref_id)
                if target_doc and target_doc != doc_label:
                    targets.add(target_doc)
        return targets

    present_seeds = [label for label in seeds if label in documents]
    included: set[str] = set(present_seeds)
    included_shared: set[str] = set()
    queue: list[str] = list(present_seeds)

    projection_pairs = _projection_roots_from_seeds(documents, by_id, present_seeds)
    for matched_doc in sorted(_matching_projection_candidate_docs(documents, by_id, candidate_set, projection_pairs)):
        if matched_doc not in included:
            included.add(matched_doc)
            included_shared.add(matched_doc)
            queue.append(matched_doc)

    while True:
        while queue:
            current = queue.pop(0)
            for target_doc in _doc_target_docs(current):
                if target_doc in candidate_set and target_doc not in included:
                    included.add(target_doc)
                    included_shared.add(target_doc)
                    queue.append(target_doc)

        if not included_shared:
            break

        added_reverse = False
        for cand in sorted(candidate_set - included):
            if _reverse_requirement_or_vc_target_docs(documents, by_id, elem_to_doc, cand) & included_shared:
                included.add(cand)
                included_shared.add(cand)
                queue.append(cand)
                added_reverse = True
        if not added_reverse:
            break

    return tuple(sorted(included_shared))


def authority_bundle(documents: Documents, executor: str, library_bytes: bytes,
                     read=_repository_bytes, *, compute_probe: bool = False) -> BaselineExportBundle:
    """The authority documents as one export bundle, with their source manifest.

    References that leave the bundle (the kernel and standard library) are
    pruned and recorded by the production bundle builder; nothing is
    reconstructed from text.
    """
    fixtures = SERIALIZED_FIXTURES if compute_probe else FIXTURES
    seeds = (LIBRARY["label"], *AUTHORITY_SOURCES, *fixtures, *REFERENCED_SOURCES)
    dynamic_shared = referenced_shared_asset_sources(documents, seed_labels=seeds)
    labels = tuple(dict.fromkeys((*seeds, *dynamic_shared)))
    missing = [label for label in labels if label not in documents]
    if missing:
        raise ValueError(f"authority documents missing from the serialization: {missing}")
    bundle = build_export_bundle(git_commit=executor, source_documents={label: documents[label] for label in labels})
    manifest = []
    for label in labels:
        data = library_bytes if label == LIBRARY["label"] else read(label)
        manifest.append({"path": label, "authority": _authority_role(label), "sha256": digest(data), "size": len(data)})
    raw = bundle.to_dict()
    raw["source_manifest"] = manifest
    return BaselineExportBundle.from_dict(raw)


def round_trip(bundle: BaselineExportBundle, api_url: str) -> dict[str, Any]:
    """Import the bundle into the ephemeral API and verify the full-payload readback.

    ``import_baseline`` is the production import: it refuses a readback whose
    element identities, internal references or element payloads differ.
    """
    if re.fullmatch(r"http://127\.0\.0\.1:[0-9]{1,5}", api_url) is None or not 1 <= int(api_url.rsplit(":", 1)[1]) <= 65535:
        raise ValueError("the round trip may write only to an ephemeral loopback API")
    imported = import_baseline(ApiClient(api_url, timeout=API_TIMEOUT_SECONDS), bundle, project_name=API_PROJECT)
    return {
        "verified": True,
        "check": "full-payload readback: element identities, internal references and element payloads",
        "project_id": imported.project_id,
        "commit_id": imported.commit_id,
        "element_count": imported.element_count,
        "internal_reference_count": imported.internal_reference_count,
        "content_sha256": imported.content_sha256,
        "external_reference_count": len(bundle.external_references),
    }


def evaluate(bundle: BaselineExportBundle, executor: str, out: Path) -> dict[str, Any]:
    """Write the receipts through the evaluator's entry point and run both checks of the committed ones.

    The entry point of the S2 evaluator writes ``<name>.elements.json.xz`` and
    one receipt per feature model to ``out/receipts``, with the run's
    provenance beside the elements. The committed receipts must then hold
    twice: their elements equal the fresh ones (``compare_with_committed``, the
    authenticity of the committed elements), and their evaluations reproduce
    from those elements (``replay_committed``). A failure of
    the entry point or of either check fails the run. A code-identity
    difference is an advisory, never a failure.
    """
    result = write_receipts(bundle, out / "receipts", serializer={
        "name": "syside", "version": SERIALIZER_VERSION, "options": "production export",
        "executor_revision": executor}, name=RECEIPTS_NAME, source_root=ROOT)
    committed = ROOT / RECEIPTS_DIR
    comparison = pleml_receipts.compare_with_committed(result["receipts"], committed)
    replay = pleml_receipts.replay_committed(committed, ROOT)
    advisories = sorted({
        advisory
        for path in committed.glob("*.receipt.json")
        for loaded in (json.loads(path.read_text(encoding="utf-8")),)
        for advisory in (
            *pleml_receipts.evaluator_advisories(loaded),
            *pleml_receipts.source_advisories(loaded, ROOT),
        )
    })
    failures = [*result["failures"], *comparison, *replay]
    return {
        "status": "failed" if failures else "evaluated",
        "elements": result["elements"].name,
        "receipts": sorted(path.name for path in result["receipts"]),
        "committed": RECEIPTS_DIR,
        "comparison": comparison,
        "replay": replay,
        "advisories": advisories,
        "failures": failures,
    }


def check_compute_probe(evaluation: dict[str, Any]) -> dict[str, Any]:
    """Check the trial against both standalone decisions from the same serialization."""
    models = evaluation["feature_models"]

    def control(stem: str) -> tuple[dict, dict]:
        source = f"{PLE}/feature-configurations/{stem}.sysml"
        matches = [(m, c) for m in models for c in m["configurations"] if c["source"] == source]
        if len(matches) != 1:
            raise ValueError(f"compute probe needs exactly one control from {source}")
        return matches[0]

    stack, central = control("middleware_autoware_score_reference")
    target, zone = control("nxp_zephyr_vehicle_target_candidate")
    trials = [model for model in models if model["tree"]["source"] == COMPUTE_PROBE[0]]
    if len(trials) != 1 or len(trials[0]["configurations"]) != 1:
        raise ValueError("compute probe needs exactly one trial model with one configuration")
    trial = trials[0]
    decision = trial["configurations"][0]
    failures = list(trial["integrity_errors"])
    if (decision["source"] != COMPUTE_PROBE[1] or decision["configuration"] != "centralLinuxZonalZephyrProbe"
            or decision["projection_name"] is not None):
        failures.append("expected the test configuration without a product name")
    if (not central["valid"] or not central["admission"]["admitted"] or not zone["valid"]
            or zone["admission"]["admitted"] is not False):
        failures.append("expected an admitted central reference and a valid, non-admitted target")

    expected = ["zonalCompute"]
    for path in central["selected"]:
        root, dot, rest = path.partition(".")
        expected.append(f"centralCompute{dot}{rest}" if root == "platformStack" else path)
    expected.extend(f"zonalCompute.{path}" for path in zone["selected"])
    if sorted(decision["selected"]) != sorted(expected):
        failures.append("the combined selections differ from the two controls")

    # A standalone target has no projection_owner field. In the combined tree
    # each variant must resolve to the owner declared by its own model.
    def variant(row: dict, owner: str | None) -> tuple:
        return (owner, row["variation"], row["variant"], row["variant_id"],
                row.get("binding"), row.get("derivation"), row.get("rule"))

    variants = Counter()
    for model, config in ((stack, central), (target, zone)):
        projection = model["projection"]
        owner = f"{projection['package']}::{projection['owner']}"
        variants.update(variant(row, owner) for row in config["derived_variants"])
    if Counter(variant(row, row.get("projection_owner")) for row in decision["derived_variants"]) != variants:
        failures.append("the combined variants, owners or derivation rules differ from the two controls")

    admission = decision["admission"]
    if (decision["valid"] is not True or admission["evaluated"] is not True or admission["admitted"] is not False
            or admission["alternative"] != "scoreIntegrated" or central["admission"]["alternative"] != "scoreIntegrated"):
        failures.append("expected a valid but non-admitted combination with the S-CORE alternative")
    family = [row for row in trial["correspondences"] if row.get("family_path") == "zonalCompute"]
    # A correspondence alone does not prove that the evaluator applied it.
    # Only the target's scope blockers should survive the combination: the
    # central stack supplies the alternative that the target lacks on its own.
    prefix = "selects content the governed scope does not admit: "
    blockers = [item for reason in zone["admission"]["reasons"] if reason.startswith(prefix)
                for item in reason.removeprefix(prefix).split(" | ")]
    expected_blockers = Counter(
        item.replace("the feature family:", "zonalCompute family:", 1)
        if item.startswith("the feature family:") else f"zonalCompute.{item}" for item in blockers)
    reasons = admission["reasons"]
    if ([(r["family_id"], r["classification"], r["governed"]) for r in family]
            != [(target["tree"]["element_id"], "deferred", "vehicleRuntimeVariability")]
            or expected_blockers["zonalCompute family: deferred vehicleRuntimeVariability"] != 1
            or len(reasons) != 1 or not reasons[0].startswith(prefix)
            or Counter(reasons[0].removeprefix(prefix).split(" | ")) != expected_blockers):
        failures.append("expected only the deferred vehicle runtime family and its target scope blockers")
    return {"sources": list(COMPUTE_PROBE), "decision": decision, "family": family, "failures": failures}


def _write_elements(bundle: BaselineExportBundle, out: Path) -> dict[str, str]:
    """The export bundle, the input of the evaluator's entry point; it compresses the elements itself."""
    text = json.dumps(bundle.to_dict(), indent=2, sort_keys=True) + "\n"
    (out / ELEMENTS).write_text(text, encoding="utf-8")
    return {"json_sha256": digest(text.encode("utf-8"))}


def run(args: argparse.Namespace) -> tuple[dict[str, Any], int]:
    out: Path = args.out
    if out.exists():
        raise ValueError("refusing to overwrite an existing output directory")
    if out.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError("output must be outside the repository")
    if not args.licensed:
        raise ValueError("only --licensed is supported; the offline replay is the evaluator's (ADR 0022, step S2)")
    executor = git(ROOT, "rev-parse", "HEAD")
    if re.fullmatch(r"[0-9a-f]{40}", args.expected_executor) is None or args.expected_executor != executor:
        raise ValueError("licensed mode requires the exact executor SHA")
    if git(ROOT, "status", "--porcelain"):
        raise ValueError("the executor checkout is not clean")
    library_bytes = verify_library()
    executor_inputs = {relative: verified_file(ROOT, executor, relative) for relative in RUN_INPUTS}

    out.mkdir(parents=True)
    record: dict[str, Any] = {
        "schema": RUN_SCHEMA,
        "mode": "licensed-serialization",
        "executor_revision": executor,
        "executor_source_dirty": False,
        "executor_inputs": executor_inputs,
        "library": {**LIBRARY, "sha256": digest(library_bytes)},
        "authority_sources": list(AUTHORITY_SOURCES),
        "fixtures": list(FIXTURES),
        "referenced_sources": list(REFERENCED_SOURCES),
        "qualified": False,
        "native_expression_executed": False,
        "authority_effective": authority_effective(),
    }
    documents, manifest, version = serialize(out)
    production = {label: values for label, values in documents.items()
                  if label in {source.path for source in manifest.sources}}
    scope = validate_scope_elements(*flatten(production))
    (out / "governed-scope-validation.json").write_text(json.dumps(scope, indent=2, sort_keys=True) + "\n")
    bundle = authority_bundle(documents, executor, library_bytes)
    record.update(
        referenced_shared_assets=[
            entry["path"] for entry in bundle.source_manifest
            if entry["path"].startswith(f"{SHARED_ASSETS_DIR}/")
        ],
        serializer_version=version, elements=_write_elements(bundle, out),
        element_count=len(bundle.elements), external_reference_count=len(bundle.external_references),
    )
    record["api_round_trip"] = round_trip(bundle, args.api_url)

    record["evaluation"] = evaluate(bundle, executor, out)
    trial = authority_bundle(documents, executor, library_bytes, compute_probe=True)
    payload = pleml_receipts.payload_from_bundle(trial, serializer={
        "name": "syside", "version": version, "options": "production export"})
    record["compute_probe"] = check_compute_probe(pleml_receipts.evaluate_payload(payload))
    code = 1 if record["evaluation"]["failures"] or record["compute_probe"]["failures"] else 0

    # The executor checkout, its inputs and the library did not move mid-run.
    if git(ROOT, "rev-parse", "HEAD") != executor or git(ROOT, "status", "--porcelain"):
        raise ValueError("executor checkout moved during execution")
    if verify_library() != library_bytes:
        raise ValueError("the PLEML library moved during execution")
    for relative, expected in executor_inputs.items():
        if verified_file(ROOT, executor, relative) != expected:
            raise ValueError("executing source moved during execution")
    (out / "authority-run.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    return record, code


def main() -> int:
    args = build_parser().parse_args()
    try:
        record, code = run(args)
    except (ValueError, RuntimeError, OSError, ImportError, KeyError) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    evaluation = record["evaluation"]
    print(json.dumps({
        "run": str(args.out / "authority-run.json"),
        "elements": record["element_count"],
        "api_round_trip_verified": record["api_round_trip"]["verified"],
        "evaluation": evaluation["status"],
        "compute_probe": "failed" if record["compute_probe"]["failures"] else "passed",
        "receipts": evaluation["receipts"],
        "qualified": False,
    }))
    for failure in evaluation["failures"]:
        print(f"failed: {failure}", file=sys.stderr)
    for failure in record["compute_probe"]["failures"]:
        print(f"failed: compute probe: {failure}", file=sys.stderr)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
