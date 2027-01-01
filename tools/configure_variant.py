#!/usr/bin/env python3
"""
DE4SDV variant configurator: the product-model projection writer.

The PLEML feature models and feature configurations are the product-line
authority (ADR 0022). The DE4SDV evaluator
(de4sdv/semantic/pleml_configuration.py) decides each configuration, and the
licensed authority job records its verdicts, derived variants and admission
in the committed receipts (feature-models/receipts/). The configurator replays
one receipt offline and writes the SysML v2 product-model projection of one
valid configuration with its writer. It decides nothing itself.

How the components of a product-line factory map to the repository:

  Feature model             → feature-models/*.sysml (PLEML)
  Feature configuration     → feature-configurations/*.sysml (PLEML)
  Evaluation and receipts   → de4sdv/semantic/pleml_configuration.py,
                              feature-models/receipts/
  Configurator (this script) → tools/configure_variant.py
  Product asset instance    → product-models/*.sysml (generated projection)

The shared asset superset (150% model) lives under
textual-notation-of-model/packages/architecture/ as native SysML v2
variation/variant notation. Each feature model's projection metadata
identifies its package and owning part definition.

Usage:
  python tools/configure_variant.py \\
    --receipt model-based-product-line-engineering/feature-models/receipts/sdv_product_line.receipt.json \\
    --configuration aebsAutowareLinuxLidarCamera --output <output>.sysml

  # Check a configuration without generating (offline replay, no licence):
  python tools/configure_variant.py --receipt ... --configuration ... --check-only

The configuration is named by its declared name, its projection name or its
source document. Variation and variant identity come from the receipt, and
the selections outside the projection are labelled by their PLEML feature
paths. The committed projections are this writer's output.

The configurator projects only a configuration of the served model, whose
document the export reads (``de4sdv/sysml_api/baseline.py``). The receipts
also evaluate the fixtures under ``feature-configurations/fixtures/``, the
invalid configuration and the probes: the configurator refuses to project
one (exit 2), and ``--check-only`` reports its verdict. A new configuration
needs licensed serialization first: the authority job writes its receipt.

Exit codes:
  0 — configuration valid (and optionally generated)
  1 — configuration invalid in its receipt
  2 — input or read error, or a receipt that does not hold
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import NoReturn


REPO_ROOT = Path(__file__).resolve().parents[1]


# ──────────────────────────────────────────────────────────────
# Provenance helpers
# ──────────────────────────────────────────────────────────────

def sysml_comment_text(value):
    """Escape data embedded in SysML block comments."""
    text = str(value)
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "?", text)
    return text.replace("/*", "/ *").replace("*/", "* /")


def file_sha256(path):
    """Return a content hash suitable for derived-artifact provenance."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def provenance_path(path):
    """Render repository inputs consistently regardless of caller directory."""
    resolved = Path(path).resolve()
    repo_root = Path(__file__).resolve().parent.parent
    try:
        return resolved.relative_to(repo_root).as_posix()
    except ValueError:
        return str(resolved)


def shared_asset_baseline(path):
    """Return a history-independent content identity for a shared asset."""
    resolved = Path(path).resolve()
    repo_root = Path(__file__).resolve().parent.parent
    try:
        relative = resolved.relative_to(repo_root).as_posix()
    except ValueError:
        return f"external:{resolved} (content hash authoritative)"

    try:
        blob_id = subprocess.check_output(
            ["git", "-C", str(repo_root), "hash-object", "--stdin"],
            input=resolved.read_bytes(),
            stderr=subprocess.DEVNULL,
        ).decode().strip()
    except (OSError, subprocess.CalledProcessError):
        return f"content-only:{relative} (SHA-256 authoritative)"

    return f"git-blob:{blob_id}:{relative} (content-addressed)"


# ──────────────────────────────────────────────────────────────
# The writer
# ──────────────────────────────────────────────────────────────

def render_projection(name, description, projection, redefinitions,
                      derived_ids_by_part, capability_annotations, provenance,
                      source):
    """The writer: render one derived product-model projection.

    ``provenance`` holds the header lines below the title, and ``source``
    names what decided the selection in the derivation-source line of the
    doc.
    """
    package_name = projection["package"]
    owner_name = projection["owner"]
    projection_label = projection["label"]
    desc_clean = ""
    if description:
        desc_clean = sysml_comment_text(description.strip()).replace(
            "\n", "\n   * "
        )

    lines = [
        "/*",
        f" * Derived {sysml_comment_text(projection_label)} product-model projection — DO NOT EDIT.",
        *(f" * {line}" for line in provenance),
        " */",
        "",
        f"private import {package_name}::{owner_name};",
        "",
        f"part def {name} :> {owner_name} {{",
        "  doc /*",
        f"   * Derived {sysml_comment_text(projection_label)} projection from {sysml_comment_text(source)}.",
    ]

    if desc_clean:
        lines.append(f"   * {desc_clean}")
    lines.append("   *")
    lines.append("   * Variant selections:")
    for part_name, variant_name in redefinitions:
        derivation_suffix = ""
        if part_name in derived_ids_by_part:
            derivation_suffix = (
                " (derived by "
                f"{sysml_comment_text(derived_ids_by_part[part_name])})"
            )
        lines.append(
            f"   *   {sysml_comment_text(part_name)} = "
            f"{sysml_comment_text(variant_name)}{derivation_suffix}"
        )

    if capability_annotations:
        lines.append("   *")
        lines.append("   * Feature selections outside this projection (not resolved in SysML):")
        for path, status in capability_annotations:
            lines.append(
                f"   *   {sysml_comment_text(path)} = "
                f"{sysml_comment_text(status)}"
            )

    lines.append("   */")
    lines.append("")

    # Emit spec-correct variant selection. Per OMG SysML v2 §7.6.7 and the
    # reference implementation (Systems-Modeling/SysML-v2-Release,
    # examples/Variability Examples/VehicleVariabilityModel.sysml, "100% Model"),
    # a configured product selects a variant by subsetting the inherited
    # variation-point feature and assigning the variant via the
    # variation::variant qualified path:
    #
    #     part :>> vehicleApplication = vehicleApplication::autoware;
    #
    # `redefines <variantName>` is incorrect: variants are nested subset usages
    # of the variation, not features of the owning definition, so they cannot be
    # redefinition targets. See ADR 0006 for the full rationale.
    for part_name, variant_name in redefinitions:
        lines.append(f"  part :>> {part_name} = {part_name}::{variant_name};")

    lines.append("}")
    return "\n".join(lines)


#: SysML v2 usage keyword by serialized element metatype.
SYSML_USAGE_KEYWORDS = {
    "PartUsage": "part",
    "RequirementUsage": "requirement",
    "ActionUsage": "action",
    "PerformActionUsage": "perform action",
    "OccurrenceUsage": "occurrence",
    "PortUsage": "port",
    "ItemUsage": "item",
    "AttributeUsage": "attribute",
}
#: SysML v2 definition keyword by serialized container metatype.
SYSML_DEF_KEYWORDS = {
    "PartDefinition": "part def",
    "RequirementDefinition": "requirement def",
    "ActionDefinition": "action def",
    "OccurrenceDefinition": "occurrence def",
    "ItemDefinition": "item def",
    "PortDefinition": "port def",
}
_IDENTIFIER_RE = re.compile(r"^[A-Za-z_]\w*$")


def _sysml_string_literal(value):
    """Escape a Python string for embedding inside a double-quoted SysML v2 string literal."""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "?", str(value))
    return cleaned.replace("\\", "\\\\").replace('"', '\\"')


def _validate_identifier(value, what):
    if not isinstance(value, str) or not _IDENTIFIER_RE.fullmatch(value):
        raise ValueError(f"{what} must be a valid unquoted SysML identifier, got {value!r}")
    return value


def _render_redefinition_tree(entries, indent="    "):
    """Render flat and nested variant/optional redefinitions as valid SysML v2 lines.

    Each entry is ``(path_tuple, kind_keyword, leaf_statement, ancestor_kinds)``
    where ``path_tuple`` names the member chain from the root (e.g.
    ``("subsystem", "impl")``), ``kind_keyword`` is the SysML keyword for the
    leaf, and ``leaf_statement`` is either ``" = <var>::<variant>;"`` or
    ``"[1];"`` / ``"[0];"``.

    When a path has BOTH an optional multiplicity resolution (``[1];`` / ``[0];``)
    and nested child redefinitions:
    - ``[1];`` merges into the enclosing block (``part :>> subsystem[1] { ... }``)
      to avoid duplicate SysML member shadowing;
    - ``[0];`` emits only ``part :>> subsystem[0];`` and suppresses nested child
      redefinitions inside the deselected container.
    """
    node_children = {}  # tuple prefix -> ordered list of child path tuples
    leaves = {}  # tuple prefix -> list of (path_tuple, keyword, name, suffix)
    container_kind = {}  # tuple prefix -> keyword for enclosing usage
    container_mult = {}  # tuple prefix -> "[1]" or "[0]" when an optional container also has children

    def ensure(prefix):
        node_children.setdefault(prefix, [])
        leaves.setdefault(prefix, [])

    ensure(())
    for path_tuple, leaf_kw, suffix, ancestor_kinds in entries:
        for depth in range(len(path_tuple) - 1):
            parent = path_tuple[:depth]
            child = path_tuple[: depth + 1]
            ensure(parent)
            ensure(child)
            if child not in node_children[parent]:
                node_children[parent].append(child)
            # A sibling or the enclosing selection can still supply an omitted kind.
            if depth < len(ancestor_kinds):
                container_kind.setdefault(child, ancestor_kinds[depth])
        parent = path_tuple[:-1]
        ensure(parent)
        leaves[parent].append((path_tuple, leaf_kw, path_tuple[-1], suffix))

    # Merge any optional [1]/[0] leaf whose exact path also owns nested child redefinitions.
    merged_paths = set()
    for parent, leaf_list in leaves.items():
        for path_tuple, leaf_kw, _leaf_name, suffix in leaf_list:
            if path_tuple in node_children and suffix in {"[1];", "[0];"}:
                container_mult[path_tuple] = suffix[:-1]  # "[1]" or "[0]"
                container_kind[path_tuple] = leaf_kw
                merged_paths.add(path_tuple)

    lines = []

    def emit(prefix, depth):
        pad = indent + ("  " * depth)
        for path_tuple, leaf_kw, leaf_name, suffix in leaves.get(prefix, ()):
            if path_tuple in merged_paths:
                continue
            _validate_identifier(leaf_name, "redefined member name")
            lines.append(f"{pad}{leaf_kw} :>> {leaf_name}{suffix}")
        for child in node_children.get(prefix, ()):
            child_name = child[-1]
            _validate_identifier(child_name, "nested member name")
            child_kw = container_kind.get(child, "part")
            mult = container_mult.get(child, "")
            if mult == "[0]":
                lines.append(f"{pad}{child_kw} :>> {child_name}[0];")
                continue
            lines.append(f"{pad}{child_kw} :>> {child_name}{mult} {{")
            emit(child, depth + 1)
            lines.append(f"{pad}}}")

    emit((), 0)
    return lines


def _expected_redefinitions(owner, variants, optionals):
    """Build the allowed statements by path before the writer reads any leaf.

    This checks the small output language of the writer, not arbitrary SysML.
    A container may occur only on a path to a selection. A disabled container
    hides its descendants. No other member, even another :>>, is permitted.
    """
    def refuse(detail) -> NoReturn:
        raise ValueError(f"OnlyRedefinedFeatures: {owner}: {detail}")

    selections = {}
    ancestors = set()
    ancestor_kinds = {}
    for path, keyword, _, kinds in (*variants, *optionals):
        if not path or path in selections:
            refuse(f"empty or duplicate selection path {path!r}")
        if keyword not in SYSML_USAGE_KEYWORDS.values():
            refuse(f"unknown member keyword at {path!r}")
        for depth, name in enumerate(path):
            _validate_identifier(name, "member path segment")
            if depth < len(path) - 1:
                parent = path[:depth + 1]
                ancestors.add(parent)
                if depth >= len(kinds):
                    continue
                kind = kinds[depth]
                if kind not in SYSML_USAGE_KEYWORDS.values():
                    refuse(f"unknown ancestor keyword at {parent!r}")
                if ancestor_kinds.setdefault(parent, kind) != kind:
                    refuse(f"conflicting member types at {parent!r}")
        selections[path] = keyword

    disabled = {path for path, _, mult, _ in optionals if str(mult) == "0"}
    expected = {}
    for path, kind, variant, _ in variants:
        if path in ancestors:
            refuse(f"variant also used as a container at {path!r}")
        expected[path] = f"{kind} :>> {path[-1]} = {path[-1]}::{variant};"
    for path, kind, mult, _ in optionals:
        if str(mult) not in {"0", "1"}:
            refuse(f"invalid optional multiplicity at {path!r}")
        suffix = " {" if path in ancestors and path not in disabled else ";"
        expected[path] = f"{kind} :>> {path[-1]}[{mult}]{suffix}"
    for path in ancestors:
        kind = ancestor_kinds.get(path, selections.get(path, "part"))
        if path in selections and selections[path] != kind:
            refuse(f"inconsistent container type at {path!r}")
        expected.setdefault(path, f"{kind} :>> {path[-1]} {{")
    for path in list(expected):
        if any(path[:i] in disabled for i in range(1, len(path))):
            del expected[path]
    return expected


def _check_only_redefined_features(owner, expected, lines):
    """Consume exactly one generated statement per expected path in this root."""
    prefix = ()
    for line in lines:
        statement = line.strip()
        if statement == "}" and prefix:
            prefix = prefix[:-1]
            continue
        match = re.match(r"(perform action|\w+) :>> (\w+)", statement)
        if not match or match[1] not in SYSML_USAGE_KEYWORDS.values():
            raise ValueError(f"OnlyRedefinedFeatures: {owner}: unexpected member under {prefix!r}: {statement!r}")
        path = (*prefix, match[2])
        if expected.pop(path, None) != statement:
            raise ValueError(f"OnlyRedefinedFeatures: {owner}: unexpected redefinition at {path!r}: {statement!r}")
        if statement.endswith("{"):
            prefix = path
    if prefix or expected:
        raise ValueError(f"OnlyRedefinedFeatures: {owner}: unclosed path {prefix!r} or missing members {sorted(expected)}")


def _validate_root_kinds(projections, root_kinds):
    """Never infer a part from missing or unsupported definition metadata."""
    for projection in projections:
        key = f"{projection['package']}::{projection['owner']}"
        kind = root_kinds.get(key) if root_kinds else None
        if not isinstance(kind, str) or kind not in SYSML_DEF_KEYWORDS:
            raise ValueError(f"projection root {key} has no supported definition type")


def _projection_symbols(name, projections, root_kinds, req_count):
    """Reserve every local definition before choosing imports or superclass names."""
    packages_by_owner = {}
    for proj in projections:
        package = _validate_identifier(proj["package"], "projection package")
        owner = _validate_identifier(proj["owner"], "projection owner")
        if package == f"DE4SDV_{name}ProductModel":
            raise ValueError(f"projection name collision: {package}")
        packages_by_owner.setdefault(owner, []).append(package)

    non_req_count = len(projections) - req_count
    definitions = {}
    reserved = {"FCFGB"}
    for index, proj in enumerate(projections):
        package, owner = proj["package"], proj["owner"]
        key = f"{package}::{owner}"
        kind = root_kinds[key]
        suffix = f"{package}_{owner}" if len(packages_by_owner[owner]) > 1 else owner
        if kind == "RequirementDefinition":
            if req_count > 1:
                local = f"{name}_{suffix}"
            else:
                local = f"{name}Requirements" if non_req_count else name
        elif index == 0 and kind == "PartDefinition":
            # Member products import the first declared part by its projection name.
            local = name
        else:
            local = f"{name}_{suffix}" if non_req_count > 1 else name
        if local in reserved:
            raise ValueError(f"projection name collision: {local}")
        reserved.add(local)
        definitions[key] = local

    # Importing A::B binds B, not A. Only a package we actually import can
    # force another root to use a qualified name. Visit each such root once.
    qualified = {owner for owner, packages in packages_by_owner.items()
                 if len(packages) > 1 or owner in reserved}
    pending = list(qualified)
    while pending:
        for package in packages_by_owner[pending.pop()]:
            if package in reserved:
                raise ValueError(f"projection name collision: {package}")
            if package in packages_by_owner and package not in qualified:
                qualified.add(package)
                pending.append(package)

    # A local declaration or imported member can hide the source package
    # in a direct import. Start those paths in the global namespace.
    hidden = reserved | (packages_by_owner.keys() - qualified)

    def member(package, owner):
        prefix = "$::" if package in hidden else ""
        return f"{prefix}{package}::{owner}"

    imports = {member("PLEML", "FCFGB"): None}
    roots = {}
    for proj in projections:
        package, owner = proj["package"], proj["owner"]
        key = f"{package}::{owner}"
        target = package if owner in qualified else member(package, owner)
        imports[target] = None
        roots[key] = (definitions[key], key if owner in qualified else owner)
    return list(imports), roots


def render_pleml_product_model(
    name,
    configuration_name,
    feature_model_name,
    description,
    projections,
    root_kinds,
    variant_entries_by_owner,
    optional_entries_by_owner,
    derived_ids_by_variation,
    capability_annotations,
    active_requirements,
    active_verification_cases,
    admission,
    provenance,
    source,
):
    """Render a unified read-only ``@PLEML::FCFGB`` SysML v2 product model.

    Emits a package carrying ``@PLEML::FCFGB`` (via ``private import
    PLEML::FCFGB;``), requirement-layer and architecture-layer specializations
    (``:>``), flat and nested ``:>>`` variant bindings across ``part`` /
    ``requirement`` / ``action`` variations, and ``[1]`` / ``[0]`` optional
    resolutions.
    """
    _validate_identifier(name, "product model name")
    pkg_name = f"DE4SDV_{name}ProductModel"
    desc_clean = ""
    if description:
        desc_clean = sysml_comment_text(description.strip()).replace("\n", "\n     * ")

    lines = [
        "/*",
        " * Derived unified PLEML product model — DO NOT EDIT.",
        *(f" * {line}" for line in provenance),
        " */",
        "",
        f"package {pkg_name} {{",
    ]
    # Imports, owner checks and root emission must see the same projections.
    projections = tuple(projections)
    _validate_root_kinds(projections, root_kinds)

    # Order requirement roots before architecture/part roots while keeping declared order within each group.
    ordered_projections = sorted(
        enumerate(projections),
        key=lambda pair: (0 if root_kinds.get(f"{pair[1]['package']}::{pair[1]['owner']}") == "RequirementDefinition" else 1, pair[0]),
    )
    req_count = sum(
        1 for _, p in ordered_projections
        if root_kinds.get(f"{p['package']}::{p['owner']}") == "RequirementDefinition"
    )
    non_req_count = len(ordered_projections) - req_count

    # Fail closed if any variant or optional entry targets an undeclared projection owner.
    declared_owners = {f"{p['package']}::{p['owner']}" for _, p in ordered_projections}
    if len(declared_owners) != len(ordered_projections):
        raise ValueError("OnlyRedefinedFeatures: duplicate projection root")
    extra_owners = sorted((set(variant_entries_by_owner) | set(optional_entries_by_owner)) - declared_owners)
    if extra_owners:
        raise ValueError(f"projection entries target undeclared owners: {extra_owners}")

    imports, roots = _projection_symbols(name, projections, root_kinds, req_count)
    lines.extend(f"  private import {target};" for target in imports)
    lines.extend([
        "",
        "  @FCFGB {",
        f'    featureConfiguration = "{_sysml_string_literal(configuration_name)}";',
    ])
    if feature_model_name:
        lines.append(f'    featureModel = "{_sysml_string_literal(feature_model_name)}";')
    lines.append("  }")

    vc_doc_emitted = False

    for index, (_, proj) in enumerate(ordered_projections):
        owner_key = f"{proj['package']}::{proj['owner']}"
        root_kind = root_kinds[owner_key]
        is_req_root = root_kind == "RequirementDefinition"
        def_kw = SYSML_DEF_KEYWORDS[root_kind]
        def_name, super_ref = roots[owner_key]

        # Snapshot selections before either validation or documentation consumes them.
        variant_entries = tuple(variant_entries_by_owner.get(owner_key, ()))
        optional_entries = tuple(optional_entries_by_owner.get(owner_key, ()))
        expected = _expected_redefinitions(owner_key, variant_entries, optional_entries)
        lines.extend(["", f"  {def_kw} {def_name} :> {super_ref} {{"])
        lines.append("    doc /*")
        lines.append(
            f"     * Derived {sysml_comment_text(proj['label'])} product model from "
            f"{sysml_comment_text(source)}."
        )
        if desc_clean:
            lines.append(f"     * {desc_clean}")
        if isinstance(admission, dict) and admission.get("evaluated"):
            admitted = admission.get("admitted") is True
            alt = admission.get("alternative")
            status_line = f"admitted ({alt})" if admitted and alt else ("admitted" if admitted else "not admitted")
            lines.append(f"     * Governed scope admission: {sysml_comment_text(status_line)}.")
        if variant_entries:
            lines.append("     *")
            lines.append("     * Variant selections:")
            for path_tuple, _kw, variant_name, _anc in variant_entries:
                var_path = ".".join(path_tuple)
                derivation_id = derived_ids_by_variation.get((owner_key, var_path)) or derived_ids_by_variation.get(path_tuple[-1])
                suffix = f" (derived by {sysml_comment_text(derivation_id)})" if derivation_id else ""
                lines.append(
                    f"     * - {sysml_comment_text(var_path)} = {sysml_comment_text(variant_name)}{suffix}"
                )
        if optional_entries:
            lines.append("     *")
            lines.append("     * Optional element resolutions:")
            for path_tuple, _kw, mult, _anc in optional_entries:
                lines.append(f"     * - {sysml_comment_text('.'.join(path_tuple))} = [{mult}]")
        is_last = index == len(ordered_projections) - 1
        # Requirement roots sort first. Without one, the primary projection owns the report.
        if active_requirements and index == 0:
            lines.append("     *")
            lines.append(f"     * Active requirements ({len(active_requirements)}):")
            for req in active_requirements:
                label = req.get("short_name") or req.get("name") or req.get("element_id")
                lines.append(
                    f"     * - {sysml_comment_text(label)} ({sysml_comment_text(req.get('binding_mode', 'core'))})"
                )
        if active_verification_cases and not vc_doc_emitted and ((not is_req_root) or (non_req_count == 0 and is_last)):
            vc_doc_emitted = True
            lines.append("     *")
            lines.append(f"     * Active verification cases ({len(active_verification_cases)}):")
            for vc in active_verification_cases:
                label = vc.get("short_name") or vc.get("name") or vc.get("element_id")
                lines.append(f"     * - {sysml_comment_text(label)}")
        if is_last and capability_annotations:
            lines.append("     *")
            lines.append("     * Feature selections outside this projection (not resolved in SysML):")
            for path, status in capability_annotations:
                lines.append(f"     * - {sysml_comment_text(path)} = {sysml_comment_text(status)}")
        lines.append("     */")

        tree_entries = []
        for path_tuple, kw, variant_name, anc in variant_entries:
            _validate_identifier(variant_name, "variant name")
            tree_entries.append((path_tuple, kw, f" = {path_tuple[-1]}::{variant_name};", anc))
        for path_tuple, kw, mult, anc in optional_entries:
            tree_entries.append((path_tuple, kw, f"[{mult}];", anc))
        members = tuple(_render_redefinition_tree(tree_entries, indent="    "))
        _check_only_redefined_features(owner_key, expected, members)
        if members:
            lines.append("")
            lines.extend(members)
        lines.append("  }")

    lines.append("}")
    return "\n".join(lines)


# ──────────────────────────────────────────────────────────────
# Receipts (ADR 0022)
# ──────────────────────────────────────────────────────────────

#: The evaluated states in which a feature is selected.
RECEIPT_SELECTED_STATES = {"enabled", "implied"}
#: What decided the selection, as the derivation-source line of a receipt projection names it.
RECEIPT_SOURCE = "PLEML configuration receipt"


def receipt_projection_content(model, configuration, writer):
    """Return what one valid configuration of a receipt states for its projection.

    The content is the bound variants in the tree order of their groups, the
    derived ones after them in the order of their derivations, each with its
    derivation's ID, and the selections outside the projection: unbound
    groups with their selected members, then the optional features the
    configuration sets explicitly. Each selection outside the projection is
    labelled by the PLEML feature path the receipt records, and a group's
    members by their feature names.
    """
    features = model["features"]
    order = {feature["path"]: index for index, feature in enumerate(features)}
    by_path = {feature["path"]: feature for feature in features}
    bindings = {item["binding"]: item for item in model["bindings"]}
    bound_features = {item["feature"] for item in model["bindings"]}
    states = configuration["states"]

    bound, derived = [], []
    for item in configuration["derived_variants"]:
        if "binding" in item:
            feature = by_path[bindings[item["binding"]]["feature"]]
            bound.append(((order[feature["group"] or feature["path"]], order[feature["path"]]), item))
        else:
            derived.append(item)
    derivation_order = {
        item["short_name"] or item["derivation"] or item["element_id"]: index
        for index, item in enumerate(model["derivations"])
    }
    derived.sort(key=lambda item: derivation_order[item["derivation"]])
    redefinitions = [(item["variation"], item["variant"])
                     for _key, item in sorted(bound, key=lambda entry: entry[0])]
    redefinitions += [(item["variation"], item["variant"]) for item in derived]
    derived_ids_by_part = {item["variation"]: item["derivation"] for item in derived}

    capability_annotations = []
    for feature in features:
        members = feature["members"]
        if (not members or set(members) & bound_features
                or states.get(feature["path"]) not in RECEIPT_SELECTED_STATES):
            continue
        chosen = [by_path[member]["name"] for member in members
                  if states.get(member) in RECEIPT_SELECTED_STATES]
        if chosen:
            capability_annotations.append((feature["path"], ", ".join(chosen)))
    explicit = writer["explicit_optional_states"]
    for feature in features:
        if feature["path"] in explicit:
            capability_annotations.append((feature["path"], explicit[feature["path"]]))
    return redefinitions, derived_ids_by_part, capability_annotations


def receipt_shared_assets_documents(model, element_sources):
    """Return all sorted shared-assets model documents holding variants, derived variations or bound elements."""
    ids = [item["variant_id"] for item in model.get("bindings") or ()]
    ids += [item["derived_variation_id"] for item in model.get("derivations") or ()]
    ids += [item["target_id"] for item in model.get("element_bindings") or ()]
    ids += [item["target_id"] for item in model.get("derived_variant_bindings") or ()]
    documents = {element_sources.get(item) for item in ids}
    if not documents or None in documents:
        raise ValueError(
            f"the feature model {model['feature_model']} references unmapped shared-assets documents: "
            f"{sorted(map(str, documents))}"
        )
    return sorted(documents)


def receipt_shared_assets(model, element_sources):
    """Return the one shared-assets model holding every variant a feature model binds or derives."""
    documents = receipt_shared_assets_documents(model, element_sources)
    if len(documents) != 1:
        raise ValueError(
            f"the feature model {model['feature_model']} binds variants in "
            f"{documents}, not in one shared-assets model"
        )
    return documents[0]


def _binding_lookup(model):
    """Build collision-safe lookup maps for ``model['bindings']`` keyed by (binding, variant_id) and element_id."""
    by_pair = {}
    by_name = {}
    for item in model.get("bindings") or ():
        by_pair[(item.get("binding"), item.get("variant_id"))] = item
        if item.get("element_id"):
            by_pair[(item.get("element_id"), item.get("variant_id"))] = item
        if item.get("binding"):
            by_name.setdefault(item["binding"], item)
    return by_pair, by_name


def _resolve_binding_item(derived_item, by_pair, by_name):
    return by_pair.get((derived_item.get("binding"), derived_item.get("variant_id"))) or by_name[derived_item["binding"]]


def _root_metatypes(model, payload):
    """Identify the serialized metatype (e.g. PartDefinition vs RequirementDefinition) of each projection root."""
    from de4sdv.semantic import pleml_configuration, pleml_receipts

    projections = model.get("projections") or ([model["projection"]] if model.get("projection") else [])
    return pleml_configuration.projection_root_metatypes(projections, payload, scope_source=pleml_receipts.SCOPE_SOURCE)


def _is_extended_product_model(model, configuration):
    """Whether this evaluated model/configuration uses multi-layer / ADR 0027 PLEML features."""
    if len(model.get("projections") or ()) > 1:
        return True
    if model.get("element_bindings") or model.get("derived_variant_bindings"):
        return True
    if (configuration.get("optional_resolutions") or configuration.get("active_requirements")
            or configuration.get("active_verification_cases")):
        return True
    for item in configuration.get("derived_variants") or ():
        if item.get("variation_kind") not in (None, "PartUsage"):
            return True
        if len(item.get("variation_path") or ()) > 1:
            return True
    return False


def load_receipt_configuration(receipt_path, name, root=REPO_ROOT):
    """Replay a receipt offline and return one of its configurations with what the writer reads.

    Returns ``(receipt, model, configuration, writer, shared_assets)``. The
    configuration is named by its declared name, its projection name or its
    source document. A receipt whose inputs changed, whose evaluation does
    not reproduce, or that records integrity errors is refused, with the
    evaluator's own replay. The writer inputs are read from the evaluated
    configuration.
    """
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from de4sdv.semantic import pleml_receipts

    receipt_path = Path(receipt_path)
    failures = pleml_receipts.replay_receipts([receipt_path], Path(root))
    if failures:
        raise ValueError("the receipt does not hold: " + "; ".join(failures))
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    found = [
        (model, configuration)
        for model in receipt["evaluation"]["feature_models"]
        for configuration in model["configurations"]
        if name in (configuration["configuration"], configuration["projection_name"],
                    configuration["source"])
    ]
    if len(found) != 1:
        raise ValueError(f"the receipt holds {len(found)} configurations named '{name}'")
    model, configuration = found[0]
    writer = pleml_receipts.writer_inputs(configuration, model["features"])
    elements_path = pleml_receipts._safe_relative(
        receipt_path.parent, (receipt.get("elements") or {}).get("path"), "elements path"
    )
    payload = pleml_receipts.read_elements(elements_path)
    writer["root_kinds"] = _root_metatypes(model, payload)
    documents = receipt_shared_assets_documents(model, payload["element_sources"])
    writer["shared_asset_documents"] = documents
    shared_assets = documents[0] if len(documents) == 1 else documents
    return receipt, model, configuration, writer, shared_assets


def served_configuration(configuration, root=REPO_ROOT):
    """Whether the configurator may project this configuration of a receipt.

    Only a configuration of the served model may be projected: its source
    document is one the export reads. The fixtures the receipts evaluate (the
    invalid configuration and the probes) are not.
    """
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from de4sdv.sysml_api.baseline import reviewed_source

    return reviewed_source(configuration["source"])


def receipt_projection(receipt_path, receipt, model, configuration, writer,
                       shared_assets, root=REPO_ROOT, output_format="auto"):
    """Render the product model of one valid configuration of a receipt that holds, with the writer.

    Keep the flat projection byte-compatible for legacy part models. Reject
    explicit legacy output when it would lose the root type, selections or case summary.
    Both auto and pleml reproduce the unified ``@PLEML::FCFGB`` form.
    """
    name = configuration["projection_name"]
    if not configuration["valid"]:
        raise ValueError(f"'{configuration['configuration']}' is not valid in its receipt")
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z_]\w*", name):
        raise ValueError(f"'{configuration['configuration']}' records no projection name")
    if output_format not in {"auto", "legacy", "pleml"}:
        raise ValueError(f"unknown output format '{output_format}'")

    projections = model.get("projections") or ([model["projection"]] if model.get("projection") else [])
    if not projections:
        raise ValueError(f"feature model {model['feature_model']} carries no projection metadata")
    root_kinds = writer.get("root_kinds") or {}
    _validate_root_kinds(projections, root_kinds)
    requires_pleml = (
        _is_extended_product_model(model, configuration)
        or any(kind != "PartDefinition" for kind in root_kinds.values())
    )
    if output_format == "legacy" and requires_pleml:
        raise ValueError("legacy projection supports only flat part models; use --format pleml")
    digests = {item["path"]: item["sha256"] for item in receipt["sources"]}
    receipt_path = Path(receipt_path)
    shared_docs = list(shared_assets) if isinstance(shared_assets, (list, tuple)) else [shared_assets]

    if output_format == "legacy":
        if len(shared_docs) != 1:
            raise ValueError(
                f"legacy projection requires one shared-assets model, got {shared_docs}; use --format pleml"
            )
        redefinitions, derived_ids_by_part, capability_annotations = (
            receipt_projection_content(model, configuration, writer)
        )
        one_asset = shared_docs[0]
        provenance = [
            "Generated by configure_variant.py from a PLEML configuration receipt.",
            "This is not a complete member-product specification.",
            "Shared-assets source baseline: "
            f"{sysml_comment_text(shared_asset_baseline(Path(root) / one_asset))}",
            f"Shared-assets model: {sysml_comment_text(one_asset)}",
            f"Shared-assets model SHA-256: {digests[one_asset]}",
            f"Receipt: {sysml_comment_text(provenance_path(receipt_path))}",
            f"Receipt SHA-256: {file_sha256(receipt_path)}",
            f"Elements SHA-256: {receipt['elements']['sha256']}",
            f"Feature configuration: {sysml_comment_text(configuration['source'])} "
            f"({sysml_comment_text(configuration['configuration'])})",
            f"Feature configuration SHA-256: {digests[configuration['source']]}",
            f"PLEML feature model: {sysml_comment_text(model['tree']['source'])}",
            f"PLEML feature model SHA-256: {digests[model['tree']['source']]}",
        ]
        return render_projection(
            name, writer["description"], model["projection"], redefinitions,
            derived_ids_by_part, capability_annotations, provenance, RECEIPT_SOURCE,
        )

    default_owner = f"{projections[0]['package']}::{projections[0]['owner']}"

    features = model["features"]
    order = {feature["path"]: index for index, feature in enumerate(features)}
    by_path = {feature["path"]: feature for feature in features}
    by_pair, by_name = _binding_lookup(model)
    bound_features = {item["feature"] for item in model["bindings"]}
    bound_features |= {item["feature"] for item in model.get("element_bindings") or ()}
    derivation_order = {
        item["short_name"] or item["derivation"] or item["element_id"]: index
        for index, item in enumerate(model["derivations"])
    }

    bound_items, derived_items = [], []
    for item in configuration["derived_variants"]:
        if "binding" in item:
            feature = by_path[_resolve_binding_item(item, by_pair, by_name)["feature"]]
            bound_items.append(((order[feature["group"] or feature["path"]], order[feature["path"]],
                                 item.get("projection_owner") or default_owner,
                                 tuple(item.get("variation_path") or (item["variation"],))), item))
        else:
            derived_items.append(item)
    derived_items.sort(key=lambda item: (derivation_order[item["derivation"]],
                                         item.get("projection_owner") or default_owner,
                                         tuple(item.get("variation_path") or (item["variation"],))))

    variant_entries_by_owner = {}
    derived_ids_by_variation = {}
    for _key, item in sorted(bound_items, key=lambda pair: pair[0]):
        owner_key = item.get("projection_owner") or default_owner
        path_tuple = tuple(item.get("variation_path") or (item["variation"],))
        path_kinds = item.get("variation_path_kinds") or ()
        anc_kinds = tuple(SYSML_USAGE_KEYWORDS.get(k, "part") for k in path_kinds[:-1])
        kw = SYSML_USAGE_KEYWORDS.get(item.get("variation_kind") or "PartUsage", "part")
        variant_entries_by_owner.setdefault(owner_key, []).append((path_tuple, kw, item["variant"], anc_kinds))
    for item in derived_items:
        owner_key = item.get("projection_owner") or default_owner
        path_tuple = tuple(item.get("variation_path") or (item["variation"],))
        path_kinds = item.get("variation_path_kinds") or ()
        anc_kinds = tuple(SYSML_USAGE_KEYWORDS.get(k, "part") for k in path_kinds[:-1])
        kw = SYSML_USAGE_KEYWORDS.get(item.get("variation_kind") or "PartUsage", "part")
        variant_entries_by_owner.setdefault(owner_key, []).append((path_tuple, kw, item["variant"], anc_kinds))
        derived_ids_by_variation[(owner_key, ".".join(path_tuple))] = item["derivation"]

    optional_entries_by_owner = {}
    for opt in configuration.get("optional_resolutions") or ():
        owner_key = opt.get("projection_owner") or default_owner
        path_tuple = tuple(opt["path"])
        path_kinds = opt.get("path_kinds") or ()
        anc_kinds = tuple(SYSML_USAGE_KEYWORDS.get(k, "part") for k in path_kinds[:-1])
        kw = SYSML_USAGE_KEYWORDS.get(opt.get("kind") or "PartUsage", "part")
        optional_entries_by_owner.setdefault(owner_key, []).append((path_tuple, kw, opt["multiplicity"], anc_kinds))

    states = configuration["states"]
    capability_annotations = []
    for feature in features:
        members = feature["members"]
        if not members or states.get(feature["path"]) not in RECEIPT_SELECTED_STATES:
            continue
        chosen = [by_path[member]["name"] for member in members
                  if member not in bound_features and states.get(member) in RECEIPT_SELECTED_STATES]
        if chosen:
            capability_annotations.append((feature["path"], ", ".join(chosen)))
    explicit = writer["explicit_optional_states"]
    for feature in features:
        if (feature["path"] in explicit and feature["path"] not in bound_features
                and feature.get("is_authoritative", True)):
            capability_annotations.append((feature["path"], explicit[feature["path"]]))

    admission = configuration.get("admission") or {}
    var_digests = receipt.get("variability_digests") or {}
    provenance = [
        "Generated by configure_variant.py from a PLEML configuration receipt.",
        f"Governed scope admitted: {'true' if admission.get('admitted') is True else 'false'}.",
    ]
    for doc_path in shared_docs:
        provenance.append(f"Shared-assets model: {sysml_comment_text(doc_path)}")
        if doc_path in digests:
            provenance.append(f"Shared-assets model SHA-256 (serialized): {digests[doc_path]}")
        if doc_path in var_digests:
            provenance.append(f"Shared-assets model variability SHA-256: {var_digests[doc_path]}")
        else:
            provenance.append(
                f"Shared-assets source baseline: {sysml_comment_text(shared_asset_baseline(Path(root) / doc_path))}"
            )
    provenance.extend([
        f"Receipt: {sysml_comment_text(provenance_path(receipt_path))}",
        f"Receipt SHA-256: {file_sha256(receipt_path)}",
        f"Elements SHA-256: {receipt['elements']['sha256']}",
        f"Feature configuration: {sysml_comment_text(configuration['source'])} "
        f"({sysml_comment_text(configuration['configuration'])})",
        f"Feature configuration SHA-256: {digests[configuration['source']]}",
        f"PLEML feature model: {sysml_comment_text(model['tree']['source'])}",
        f"PLEML feature model SHA-256: {digests[model['tree']['source']]}",
    ])
    for sub_source in model.get("sub_tree_sources") or ():
        if sub_source in digests:
            provenance.append(f"Composed PLEML sub-tree: {sysml_comment_text(sub_source)}")
            provenance.append(f"Composed PLEML sub-tree SHA-256: {digests[sub_source]}")

    return render_pleml_product_model(
        name=name,
        configuration_name=configuration["configuration"],
        feature_model_name=model.get("feature_model"),
        description=writer["description"],
        projections=projections,
        root_kinds=root_kinds,
        variant_entries_by_owner=variant_entries_by_owner,
        optional_entries_by_owner=optional_entries_by_owner,
        derived_ids_by_variation=derived_ids_by_variation,
        capability_annotations=capability_annotations,
        active_requirements=configuration.get("active_requirements") or [],
        active_verification_cases=configuration.get("active_verification_cases") or [],
        admission=admission,
        provenance=provenance,
        source=RECEIPT_SOURCE,
    )


def projection_file(text):
    """Return the content of a projection file, as the configurator writes it."""
    return text + "\n"


def write_projection(output, text):
    """Write a generated projection to ``output``, or to stdout without one."""
    if output:
        output_path = Path(output)
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "w") as f:
                f.write(projection_file(text))
        except OSError as exc:
            sys.stderr.write(f"Error writing output: {exc}\n")
            sys.exit(2)
        sys.stderr.write(f"✓ Generated {output_path}\n")
    else:
        print(text)


def main_receipt(args):
    """Replay the receipt, then project one of its valid configurations."""
    receipt_path = Path(args.receipt)
    try:
        receipt, model, configuration, writer, shared_assets = (
            load_receipt_configuration(receipt_path, args.configuration)
        )
    except (OSError, UnicodeError, ValueError, KeyError) as exc:
        sys.stderr.write(f"Error reading input: {exc}\n")
        sys.exit(2)

    if not args.check_only and not served_configuration(configuration):
        sys.stderr.write(
            f"Error: '{configuration['configuration']}' is a fixture of the receipt "
            f"({configuration['source']}), not a configuration of the served model: "
            "the configurator projects only a configuration whose document the export "
            "reads; --check-only reports a fixture's verdict\n"
        )
        sys.exit(2)

    if not configuration["valid"]:
        reasons = configuration["reasons"]
        sys.stderr.write(
            f"\n✗ Configuration INVALID — {len(reasons)} "
            f"violation(s) in the receipt:\n\n"
        )
        for reason in reasons:
            sys.stderr.write(f"  • {reason['detail']}\n")
        sys.stderr.write("\n")
        sys.exit(1)

    sys.stderr.write(
        "✓ Configuration valid — the receipt replays and records no violation.\n"
    )
    if args.check_only:
        return
    try:
        text = receipt_projection(receipt_path, receipt, model, configuration,
                                  writer, shared_assets, output_format=args.format)
    except (OSError, ValueError, KeyError) as exc:
        sys.stderr.write(f"Error reading input: {exc}\n")
        sys.exit(2)
    write_projection(args.output, text)


# ──────────────────────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Project one configuration of a committed PLEML configuration "
                    "receipt as a SysML v2 product-model projection"
    )
    parser.add_argument(
        "--receipt", required=True,
        help="a committed PLEML configuration receipt"
    )
    parser.add_argument(
        "--configuration", required=True,
        help="the configuration's declared name, projection name or source document"
    )
    parser.add_argument(
        "--output", default=None,
        help="Output .sysml path (default: stdout)"
    )
    parser.add_argument(
        "--check-only", action="store_true",
        help="Report the configuration's verdict without generating"
    )
    parser.add_argument(
        "--format", choices=("auto", "legacy", "pleml"), default="auto",
        help="Output format: auto (default) and pleml write unified product models; legacy supports flat parts only"
    )
    main_receipt(parser.parse_args())


if __name__ == "__main__":
    main()
