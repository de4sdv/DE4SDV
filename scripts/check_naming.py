#!/usr/bin/env python3
"""Conservative naming/identity checks for DE4SDV (naming-conventions.md).

These checks encode only objective, low-risk rules from the authoritative
naming convention (docs/naming/naming-conventions.md):

- project-owned SysML filename shape;
- unexplained increment-number patterns in canonical concern filenames;
- registered identifier prefixes and subject namespaces for ID-shaped tokens;
- known generator output naming consistency for view diagrams.

Governed textual surface (documented in naming-conventions.md section 11):

- .sysml under the model roots — comment/doc/string content is scrubbed
  (SysML prose is not a governed identifier surface); code tokens are governed,
  including short names (`<'INC-AEBS-010'>`), which carry an element's identity.
- .yaml/.yml under the governed areas — scanned RAW: identifiers inside
  normal scalar values, including quoted values, are governed data.
- .md — fenced code blocks are illustrative examples and are stripped;
  inline and prose text is governed.

Python sources are deliberately NOT token-scanned: they are executable
realizations whose literals include regex fragments and test fixtures that
are not governed identities (tests also deliberately contain invalid
examples). Governed identities in Python are covered by the migration guard
tests, not by this checker. This narrowing is normative documentation, not a
silent omission.

Named exclusions (never scanned): upstream/vendored libraries, snapshots,
synthetic fixtures, generated diagrams, retained-evidence directories,
immutable ADR history, and retained raw bench-evidence JSON records.

This checker validates syntax against the registries only. Retired grammar
families (E-, N-, AC-) are deterministically grandfathered: the exact existing
identity sets are enumerated in _GRANDFATHERED_IDENTITIES, those records
remain valid, and any sibling spelling under the retired grammar (e.g.
E-MW-999) is rejected like any unregistered prefix. Provenance rules that
cannot be enumerated (e.g. subject selection for new increments) remain
review policy.
"""

from __future__ import annotations

from pathlib import Path
import re
import subprocess
import sys

try:
    from scripts import check_repo as _check_repo
except ImportError:  # Direct execution from scripts/.
    import check_repo as _check_repo

ROOT = Path(__file__).resolve().parents[1]

# ---------------------------------------------------------------------------
# Governed locations
# ---------------------------------------------------------------------------

# Project-owned SysML model roots (filename-shape checks apply here only).
SYSML_MODEL_ROOTS = (
    ROOT / "textual-notation-of-model/packages",
    ROOT / "model-based-product-line-engineering/product-models",
    ROOT / "model-based-product-line-engineering/feature-models",
    ROOT / "model-based-product-line-engineering/feature-configurations",
)

# Directories whose SysML/asset names follow external or historical rules.
_EXEMPT_SYSML_PATH_PARTS = {
    "libraries",  # upstream/vendored Sysand libraries
    "snapshots",  # historical spike snapshots
    "fixture",  # synthetic test fixture models
    "fixtures",  # synthetic configurations: the invalid one and the parity probes
}

# ---------------------------------------------------------------------------
# Governed textual surface for identifier scanning
# (naming-conventions.md section 11 — kept identical to the documentation)
# ---------------------------------------------------------------------------

GOVERNED_TEXT_AREAS = (
    "textual-notation-of-model/packages",
    "methodologies/sysmod-sysmlv2",
    "approach",
    "model-based-product-line-engineering",
    "implementation",
    "configuration-management",
    "continuous-homologation",
    "compliance",
    "devsecops",
    "simulation",
    "sysmlv2-api",
    "docs",
    "de4sdv/semantic/contract-data",
)

# Named exclusions from identifier scanning, each with a reason:
_EXEMPT_ID_PATH_PARTS = {
    "libraries",  # upstream/vendored Sysand libraries
    "snapshots",  # historical spike snapshots
    "fixture",  # synthetic fixture model area
    "fixtures",  # deliberate test-fixture locations
    "diagrams",  # generated SVG artifacts (names checked separately)
    "__pycache__",
}
_EXEMPT_PATH_PREFIXES = (
    # Retained evidence: historical records bound to evidence IDs.
    "implementation/aebs-aaos-sdv-visualization-bench/evidence/",
    "implementation/aaos-sdv-reference-interop-bench/evidence/",
    "implementation/aebs-autoware-nominal-vehicle-target-bench/evidence/",
    "implementation/aebs-autoware-stationary-target-bench/evidence/",
    # Immutable decision history (naming-conventions.md section 10).
    "docs/architecture-decisions/",
)
# Retained machine records whose token shapes are bench tooling, not DE4SDV IDs.
_EXEMPT_FILES = {
    "scenario-evidence.json",
    "run-metadata.json",
}

# Placeholder example artifacts (Status: draft/example, TBD rows): their IDs
# are illustrative template shapes, not governed records.
_EXAMPLE_TEMPLATE_FILES = {
    "compliance/safety/hazard-analysis-template.md",
    "compliance/security/threat-model-template.md",
    "continuous-homologation/evidence-register.md",
}

# Naming-authority docs quote unregistered forms as counterexamples and
# registry examples; their prose would otherwise self-flag. All three
# naming docs are exempt from token scanning — enforcement applies to the
# rest of the governed surface.
_EXEMPT_DOC_FILES = {
    "docs/naming/naming-conventions.md",
    "docs/naming/migration-manifest.md",
    "docs/naming/naming-qa-report.md",
    "docs/naming/model-organization-audit.md",
}

# Suffixes inside the governed surface. Python is intentionally excluded:
# governed IDs in Python are guarded by migration tests, and string scanning
# of Python produces regex-fragment false positives (naming-conventions.md
# section 11 documents this narrowing).
_GOVERNED_SUFFIXES = {".sysml", ".yaml", ".yml", ".md"}

# Ignored upstream/runtime workspaces under implementation benches: these
# directories hold vendored upstream source checkouts (Autoware) and build
# outputs produced by prepare/build scripts. They are git-ignored runtime
# material whose identifiers follow upstream naming, not the DE4SDV
# registry. Scanning them would fail CI whenever a developer has a local
# workspace checkout, regardless of committed content. The committed
# repository surface is still fully governed.
_IGNORABLE_RUNTIME_PARTS = {
    "workspace",  # bench runtime checkouts/build trees (git-ignored)
}

# ---------------------------------------------------------------------------
# Identifier registry (docs/naming/naming-conventions.md section 5).
#
# STRICT_PREFIXES: `<TYPE>-<SUBJECT>-<SEQ>` trace IDs; the subject segment is
# validated against REGISTERED_SUBJECTS.
STRICT_PREFIXES = {
    "INC",
    "REQ",
    "NEED",
    "VC",
    "EVID",
    "GAP",
    "BL",
    "SC",
}

# Grandfathered identity sets: exact existing identities of retired grammars.
# New identities using these grammars are rejected deterministically; only
# the enumerated records below may still appear (naming-conventions.md §5.1).
#
# E-<SUBJECT>-<SEQ> (legacy evidence spelling) — superseded by EVID-.
# The retained set is the closed INC-MW-010 evidence chain referenced by
# middleware evidence records and the INC-AEBS-010 predecessor alignment;
# these identities are provenance-bearing and externally referenced.
_LEGACY_E_IDENTITIES = {
    "E-MW-008",
    "E-MW-010",
    "E-MW-011",
    "E-MW-012",
    "E-MW-013",
    "E-MW-014",
}

# N-<SUBJECT>-<SEQ> (legacy need spelling) — superseded by NEED- for new
# identities. Existing need records across AEBS 009-series benches, the
# middleware slice, and the AEBS operational-context pilot keep their
# identities (traceability anchors, evidence, bench configuration matrices).
_LEGACY_N_IDENTITIES = {
    "N-AEBS-001",
    "N-AEBS-002",
    "N-AEBS-003",
    "N-AEBS-004",
    "N-AEBS-005",
    "N-AEBS-006",
    "N-AEBS-007",
    "N-AEBS-008",
    "N-AEBS-009",
    "N-AEBS-010",
    "N-AEBS-011",
    "N-AEBS-012",
    "N-AEBS-013",
    "N-AEBS-014",
    "N-AEBS-OP-001",
    "N-AEBS-OP-002",
    "N-AEBS-OP-003",
    "N-AEBS-OP-004",
    "N-AEBS-OP-005",
    "N-MW-001",
    "N-MW-002",
    "N-MW-003",
    "N-MW-004",
    "N-MW-005",
    "N-MW-006",
    "N-MW-007",
    "N-MW-008",
    "N-MW-009",
}

# AC-<SUBJECT>-<SEQ> (acceptance criterion) — historical: a requirement states
# its own success criteria, so no new AC identity is allocated and none is
# reused. The set is every AC identity on the governed surface when the
# family closed, including the AC-MW-010 family reference in the SysML
# elements guide.
_LEGACY_AC_IDENTITIES = {
    "AC-AEBS-FRAME-001",
    "AC-AEBS-FRAME-002",
    "AC-AEBS-FRAME-003",
    "AC-AEBS-FRAME-004",
    "AC-AEBS-FRAME-005",
    "AC-AEBS-FRAME-006",
    "AC-AEBS-FUNC-001",
    "AC-AEBS-FUNC-002",
    "AC-AEBS-FUNC-003",
    "AC-AEBS-FUNC-004",
    "AC-AEBS-INT-001",
    "AC-AEBS-INT-002",
    "AC-AEBS-INT-003",
    "AC-AEBS-INT-004",
    "AC-AEBS-INT-005",
    "AC-AEBS-LOG-001",
    "AC-AEBS-LOG-002",
    "AC-AEBS-LOG-003",
    "AC-AEBS-LOG-004",
    "AC-AEBS-LOG-005",
    "AC-AEBS-LOG-006",
    "AC-AEBS-LOG-007",
    "AC-AEBS-LOG-008",
    "AC-AEBS-LOG-009",
    "AC-AEBS-LOG-010",
    "AC-AEBS-OP-001",
    "AC-AEBS-OP-002",
    "AC-AEBS-OP-003",
    "AC-AEBS-OP-004",
    "AC-AEBS-OP-005",
    "AC-AEBS-PHY-001",
    "AC-AEBS-PHY-002",
    "AC-AEBS-PHY-003",
    "AC-AEBS-PHY-004",
    "AC-AEBS-PHY-005",
    "AC-AEBS-PHY-006",
    "AC-AEBS-PHY-007",
    "AC-AEBS-PHY-008",
    "AC-AEBS-S2-001",
    "AC-AEBS-S2-002",
    "AC-AEBS-S2-003",
    "AC-AEBS-S2-004",
    "AC-AEBS-S2-005",
    "AC-AEBS-S2-006",
    "AC-AEBS-S2-007",
    "AC-AEBS-S2-008",
    "AC-MW-010",
    "AC-MW-010-01",
    "AC-MW-010-02",
    "AC-MW-010-03",
    "AC-MW-010-04",
    "AC-MW-010-05",
    "AC-MW-010-06",
    "AC-MW-010-07",
    "AC-MW-FC-001",
    "AC-MW-FC-002",
    "AC-MW-FC-003",
    "AC-MW-FC-004",
    "AC-MW-FC-005",
    "AC-MW-FC-006",
    "AC-MW-OC-001",
    "AC-MW-OC-002",
    "AC-MW-OC-003",
    "AC-MW-OC-004",
    "AC-MW-OC-005",
    "AC-MW-OC-006",
}

_GRANDFATHERED_IDENTITIES = _LEGACY_E_IDENTITIES | _LEGACY_N_IDENTITIES | _LEGACY_AC_IDENTITIES

# FREE_FORM_PREFIXES: registered prefixes whose remainder is a free-form or
# tool-local name (role names, catalog records, bench identities, standard
# anchors). They must stay documented in the registry but their segments are
# not syntax-validated (no false positives on legitimate names).
FREE_FORM_PREFIXES = {
    "AO",  # acceptance objective (increment pilot index)
    "AGT",  # assurance argument (middleware evidence slice)
    "ASM",  # assumption (pilot index)
    "ACT",  # actor (pilot index)
    "ALT",  # realization alternative (pilot index)
    "BLK",  # physical element block (pilot index)
    "C",  # catalogue constraint (feature model); the C- common-capability node IDs retired at S7
    "CAP",  # capability (pilot index)
    "CC",  # common capability (pilot index)
    "CCM",  # counter-claim (assurance argumentation)
    "CLS",  # classification record (pilot index)
    "CLM",  # claim (assurance argumentation)
    "D",  # derived asset (feature model)
    "DEC",  # decision record (pilot index)
    "DEF",  # deferral (pilot index)
    "EC",  # evidence criterion (pilot index)
    "F",  # feature node (feature model)
    "FEAT",  # feature (pilot index)
    "FUNC",  # function (pilot index)
    "ITEM",  # information item (pilot index)
    "LCOMP",  # logical component (pilot index)
    "LPORT",  # logical port (pilot index)
    "MAP",  # signal mapping record (pilot index)
    "MC",  # method-conformance matrix case (frozen conformance specification)
    "PC",  # pilot contract obligation (declared method-conformance pilot)
    "PSC",  # pilot scope record (model-resident evaluation scope for a declared pilot)
    "UG",  # unified-plan general acceptance case (unified semantic engineering plan)
    "R0",  # reconciliation work-package handoff item (unified plan)
    "MODEL",  # model artifact index entry (pilot index)
    "PL",  # product line (feature-model root)
    "PORT",  # port (pilot index)
    "PROBE",  # realization-readiness probe (pilot index)
    "PF",  # bench preflight check
    "QF",  # qualification finding (pilot index)
    "REAL",  # realization record (pilot index)
    "SCN",  # bench scenario identity
    "SET",  # needs/requirements set (pilot index)
    "SRC",  # external source anchor
    "STK",  # stakeholder index entry (pilot index)
    "STORY",  # operational story (pilot index)
    "VAL",  # validation scenario (pilot index)
    "VM",  # campaign bench virtual-machine host label
    "H",  # hazard (compliance safety template form)
    "T",  # threat (compliance security template form)
    "VP",  # viewpoint selection (pilot index)
    "VSS",  # VSS source/simulation mapping record
    "DE4SDV",  # DE4SDV project artifact reference (e.g. DE4SDV-VSS-EXT)
    "SYSML",  # external spec anchor (e.g. SYSML-V2-RELEASE-3f895b7)
    "SAF",  # external SAF anchor (e.g. SAF-CONCEPTUAL-DOMAIN)
    "UNECE",  # external regulation anchor (e.g. SRC-UNECE-R152 rest segment)
}

# External names that merely look like IDs (upstream projects/specs/tools).
# Extend deliberately, never silently — see naming-conventions.md section 5.
_EXTERNAL_ID_NAMES = {
    "S-CORE",
    "SAF-SysMLV2",
    "SAF-SysMLV2-DE4SDV",
    "SYSML-V2-SPEC-7",
    "MBSE4U-SYSMOD-PROBLEM-STATEMENT",
    "COVESA-VSS-VEHICLE-SPEED",
    # Technical vocabulary, not governed identifiers:
    "SHA-256",  # hash algorithm name (provenance records)
    "SHA-1",  # hash algorithm name (provenance records)
    # Retained evidence-index filename (INC-AEBS-010 campaign), an artifact
    # label rather than a project identity; the file is lifecycle-owned.
    "VIDEO-EVIDENCE-DISPOSITION",
}

# Subject-first configuration identities (`<SUBJECT>-CONFIG-<SEQ>`); see
# naming-conventions.md section 5. `<SUBJECT>-` here is a registered subject
# namespace, so the generic strict-prefix scan would misread them.
_CONFIG_IDENTITY = re.compile(
    r"(?<![A-Za-z0-9-])(AEBS|MW|HMI|EE|ODD|DRIVING|VEHICLE|ADAS|PLATFORM)-CONFIG-[0-9]+(?:-[0-9]+)?\b"
)

# Subject-namespace registry (docs/naming/naming-conventions.md section 6).
# `UNECE` is the subject of SRC-UNECE-R152 (TYPE=SRC, SUBJECT=UNECE, REST=R152).
REGISTERED_SUBJECTS = {
    "ADAS",  # ADAS/AD Level 2 subsystem (sensing, driving/AEBS, and ODD monitoring)
    "AEBS",
    "DRIVING",  # automated-driving planning and control, distinct from AEBS
    "HMI",  # the HMI display: what it shows the driver and how it is drawn
    "MW",  # legacy registered code; canonical spelling is `middleware`
    "EE",  # the E/E architecture: computers, ECUs, sensors, actuators, networks, power distribution
    "ODD",  # operational design domain: operating conditions, spatial zones, compliance monitoring and exit handling
    "PLATFORM",  # shared vehicle platform software (OS, hypervisor, middleware, runtime, adapters)
    "UNECE",
    "VEHICLE",  # Level 1 whole-vehicle system root and cross-domain vehicle requirements
    "EXAMPLE",  # reserved for method tests and throwaway increments (decision D12)
}

# ID-shaped token: PREFIX-SUBJECT(-...). Governed IDs are all-caps tokens
# whose subject segment (a) runs 3+ letters (AEBS, MW, UNKNOWN, PLATFORM,
# AEBS-010-…), (b) contains a digit (H-001, PF-004, AEBS-009B-01), or
# (c) is exactly 2 letters followed by another -segment (AC-MW-010-02,
# EVID-MW-011). Single-letter prose ranges (A-Z), mixed-case prose
# (SERVER-IPv4, AI-Ready), SPDX headers, and single-suffix bench labels
# (VM-A) stay outside the grammar by construction. The lookbehind prevents
# matching the tail of a longer ID (e.g. MW-010-02 inside AC-MW-010-02).
_ID_TOKEN = re.compile(
    r"(?<![A-Za-z0-9-])"
    r"([A-Z][A-Z0-9]{0,5})-"
    r"((?:[A-Z]{3,}[A-Z0-9]*(?:-[A-Z0-9]*)*"
    r"|[A-Z]{2}(?:-[A-Z0-9]+)+"
    r"|[A-Z]{0,2}[0-9][A-Z0-9-]*))"
)

# Markdown fenced code blocks: illustrative examples, outside enforcement
# (naming-conventions.md section 11). Inline code and prose stay governed.
_MD_FENCE = re.compile(r"```.*?```", re.DOTALL)

# Canonical concern filename: no embedded increment numbers.
_CONCERN_NUMBER = re.compile(r"_?0\d\d(_|\.sysml$)")

# Filenames that legitimately carry an increment identity (records).
_RECORD_EXEMPTIONS = {
    # Exact increment projections (identity-bearing records).
    "inc_aebs_009a_jetson_execution_environment.sysml",
}

# Upstream-named assets (never normalized): the SAF reference catalogue keeps
# its upstream-style filename; scans still include it for ID tokens.
_UPSTREAM_NAMED_FILES = {
    "textual-notation-of-model/packages/methods/saf/SAF_Viewpoints.sysml",
}

# The folders with generated views come from the model
# (scripts/list_view_folders.py); none is named here.

# diagram-<table|matrix>-> prefixes are inserted by artifact_filename().
_DIAGRAM_NAME = re.compile(r"^diagram-(?:(?:table|matrix)-)?([A-Za-z][A-Za-z0-9]*)\.svg$")


def _is_exempt_sysml(path: Path) -> bool:
    parts = set(path.parts)
    return bool(parts & _EXEMPT_SYSML_PATH_PARTS)


def _is_exempt_from_id_scan(path: Path) -> bool:
    parts = set(path.parts)
    if parts & _EXEMPT_SYSML_PATH_PARTS:
        return True
    rel = path.relative_to(ROOT).as_posix()
    if path.name in _EXEMPT_FILES:
        return True
    if rel in _EXAMPLE_TEMPLATE_FILES or rel in _EXEMPT_DOC_FILES:
        return True
    if rel == "docs/plans/2026-07-27-aebs-009c-009i.md":
        # Historical implementation-plan record; its title has used the
        # subjectless INC form verbatim since PR #68. History is not rewritten.
        return True
    if any(part in _EXEMPT_ID_PATH_PARTS for part in parts):
        return True
    # Git-ignored bench runtime workspaces (vendored upstream checkouts and
    # build outputs) are outside the governed committed surface. Any tracked
    # file under a bench workspace remains scanned.
    if any(part in _IGNORABLE_RUNTIME_PARTS for part in parts):
        return _is_ignored_runtime_path(path)
    return any(rel.startswith(prefix) for prefix in _EXEMPT_PATH_PREFIXES)


def _is_ignored_runtime_path(path: Path, repository: Path | None = None) -> bool:
    """True only when git actually ignores the path (tracked files stay governed).

    ``repository`` defaults to the DE4SDV root; tests may pass an isolated
    fixture repository to exercise both sides of the rule deterministically.
    """
    repository = ROOT if repository is None else repository
    try:
        result = subprocess.run(
            ["git", "check-ignore", "-q", str(path.relative_to(repository))],
            cwd=repository,
            capture_output=True,
        )
    except (OSError, ValueError):
        return False
    return result.returncode == 0


# Technical tokens that merely look like ID-shaped but are external
# vocabulary or URL fragments (never governed identifiers). The URL-pattern
# guard strips GitHub line-anchor suffixes such as `#L743-L754` before
# scanning. Extend deliberately, never silently — see naming-conventions.md
# section 5.
_URL_LINE_ANCHOR = re.compile(r"#L\d+(?:-L\d+)?")

# The release designation of a specification, R with a two-digit year and a
# month (01 to 12), as an upstream record cites it in its text and its link,
# is the source's label, never a governed identifier. It is stripped from
# Markdown alone, the form of an upstream record, so a SysML short name or a
# YAML value of that form stays governed; the same characters after a
# governed prefix's hyphen stay part of that token.
_RELEASE_DESIGNATION = re.compile(r"(?<![A-Za-z0-9-])R\d{2}-(?:0[1-9]|1[0-2])(?![A-Za-z0-9-])")

# A quoted SysML short name (`<'INC-AEBS-010'>`) is an element's identity, not
# prose. A basic short name (`<incTest>`) is an unquoted code token that the
# scrub keeps anyway, and it cannot hold a hyphenated identifier.
_SYSML_SHORT_NAME = re.compile(r"<\s*'((?:\\.|[^'\\\n])*)'\s*>")


def _scrub_sysml_keeping_short_names(text: str) -> str:
    """Scrub SysML comments, doc blocks and strings, but keep short names.

    The scrub preserves positions, so a candidate is a short name exactly when
    its `<` and `>` survive it (both are code, outside any comment or string);
    its quoted text is then restored in place.
    """
    scrubbed = _check_repo._scrub_comments_and_strings(text)
    kept = list(scrubbed)
    for match in _SYSML_SHORT_NAME.finditer(text):
        if scrubbed[match.start()] == "<" and scrubbed[match.end() - 1] == ">":
            kept[match.start(1):match.end(1)] = text[match.start(1):match.end(1)]
    return "".join(kept)


def _prepare_text_for_suffix(text: str, suffix: str) -> str:
    """Artifact-aware preparation before ID scanning.

    - SysML: comments, doc blocks, and strings are scrubbed (SysML prose is
      not a governed identifier surface; code tokens are). Short names
      (`<'INC-AEBS-010'>`) are identities and stay governed.
    - Markdown: fenced code blocks are illustrative examples and are
      stripped; inline and prose text stays governed.
    - YAML (and everything else): returned raw — quoted scalar values ARE
      governed identifiers.
    """
    if suffix == ".sysml":
        text = _scrub_sysml_keeping_short_names(text)
    elif suffix == ".md":
        text = _MD_FENCE.sub(" ", text)
        text = _RELEASE_DESIGNATION.sub(" ", text)
    text = _URL_LINE_ANCHOR.sub(" ", text)
    text = _CONFIG_IDENTITY.sub("", text)
    for name in _EXTERNAL_ID_NAMES:
        text = text.replace(name, "")
    return text


def check_identifier_tokens_in_prepared(
    prepared_text: str, display_path: str
) -> list[str]:
    """Validate ID-shaped tokens in already-prepared text.

    Public seam: behavioral tests call this with fixture text to prove the
    observable checker behavior (registry enforcement), not regex internals.
    """
    errors: list[str] = []
    for match in _ID_TOKEN.finditer(prepared_text):
        prefix, rest = match.group(1), match.group(2)
        token = f"{prefix}-{rest}"
        if token in _GRANDFATHERED_IDENTITIES:
            # Grandfathered legacy identity: the exact record is retained;
            # sibling spellings (E-MW-999, N-MW-010) would not match and
            # fall through to normal validation below.
            continue
        if prefix in FREE_FORM_PREFIXES:
            continue
        if prefix not in STRICT_PREFIXES:
            errors.append(
                f"unregistered identifier prefix '{prefix}-' in {display_path}"
            )
            continue
        subject = rest.split("-", 1)[0]
        if subject not in REGISTERED_SUBJECTS:
            errors.append(
                f"unregistered identifier subject '{subject}' in {display_path}"
            )
    return errors


def check_identifier_tokens_in_text(
    text: str, display_path: str, suffix: str
) -> list[str]:
    """Prepare and validate one artifact's text (public behavioral seam)."""
    prepared = _prepare_text_for_suffix(text, suffix=suffix)
    return check_identifier_tokens_in_prepared(prepared, display_path=display_path)


def _iter_governed_text_files():
    for area in GOVERNED_TEXT_AREAS:
        base = ROOT / area
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file() or path.suffix not in _GOVERNED_SUFFIXES:
                continue
            if _is_exempt_from_id_scan(path):
                continue
            yield path


def check_identifier_tokens() -> list[str]:
    """ID-shaped tokens in the governed textual surface must be registered.

    Artifact-aware preparation: SysML comments/strings scrubbed, YAML raw
    (quoted scalars governed), Markdown fenced examples stripped.
    """
    errors: list[str] = []
    for path in _iter_governed_text_files():
        text = path.read_text(errors="replace")
        prepared = _prepare_text_for_suffix(text, suffix=path.suffix)
        errors.extend(
            check_identifier_tokens_in_prepared(
                prepared, display_path=str(path.relative_to(ROOT))
            )
        )
    return errors


# Lexical naming lint only: ASCII or single-quoted declaration names.
# Relationship endpoints and SysML semantics remain the licensed validator's job.
_DECLARATION_NAME = re.compile(
    r"\b(?:ref\s+)?(?:dependency|part|item|enum|concern|view|viewpoint|requirement|"
    r"verification|calc|action|port|flow|attribute|package|constraint|"
    r"connection|allocation|interface|state|analysis|use\s+case|"
    r"occurrence|metadata)\s+"
    r"(?:def\s+)?(?:<[^>]+>\s+)?(?P<name>'(?:\\.|[^'\\])*'|[A-Za-z_][A-Za-z0-9_]*)"
    r"|\bref\s+(?:<[^>]+>\s+)?(?P<ref_name>'(?:\\.|[^'\\])*'|[A-Za-z_][A-Za-z0-9_]*)"
)
_NAMING_PROSE = re.compile(
    r'"(?:\\.|[^"\\])*"|/\*.*?\*/|//[^\n]*', re.DOTALL
)
_COMPACT_TRACE_NAME = re.compile(r"^(?:req(?:s[12])?|need|s[12])\d", re.IGNORECASE)
_PROJECT_PREFIX = re.compile(r"^(?:DE4SDV_|de4sdv_|DE4SDV(?=[A-Z])|de4sdv(?=[A-Z]))")
_REDUNDANT_SDV_VEHICLE = re.compile(r"(?:sdv[\s_-]?vehicle|vehicle[\s_-]?sdv)", re.IGNORECASE)


def has_redundant_sdv_vehicle(name: str) -> bool:
    """Reject adjacent redundant SDV+Vehicle names (SDV already expands to Vehicle).

    Strips the DE4SDV project prefix (underscore or camelCase/PascalCase
    boundary) so valid names such as DE4SDV_VehicleSystem,
    de4sdvVehicleSpeedAdapterSource, and de4sdv_vehicle_system.sysml pass,
    while DE4SDV_SDVVehicleSystem, SDVVehicleLogicalSystem, VehicleSDVSystem,
    'SDV Vehicle System', and sdv_vehicle_system.sysml fail.
    """
    stem = _PROJECT_PREFIX.sub("", name)
    return bool(_REDUNDANT_SDV_VEHICLE.search(stem))


def has_role_shorthand(name: str) -> bool:
    """Recognize role shorthand, including numeric continuations, not ROS2."""
    for match in re.finditer(r"s[12]", name, re.IGNORECASE):
        if name[max(0, match.start() - 2):match.end()].lower() == "ros2":
            continue
        before = name[match.start() - 1] if match.start() else ""
        if not before or (not before.isupper() and not before.isdigit()):
            return True
    return False


def check_declaration_names_in_text(text: str, display_path: str) -> list[str]:
    """Reject compact role/trace names and redundant SDV+Vehicle names."""
    code = _NAMING_PROSE.sub(lambda m: "\n" * m.group().count("\n"), text)
    errors = []
    for match in _DECLARATION_NAME.finditer(code):
        raw = match.group("name") or match.group("ref_name")
        name = raw.strip("'")
        if _COMPACT_TRACE_NAME.search(name) or has_role_shorthand(name):
            errors.append(f"compact declaration name '{name}' in {display_path}")
        if has_redundant_sdv_vehicle(name):
            errors.append(
                f"redundant SDV+Vehicle declaration name '{name}' "
                f"(naming-conventions.md section 8) in {display_path}"
            )
    return errors


def iter_declaration_model_files():
    """Active project-owned models, including product-line scoping."""
    roots = (*SYSML_MODEL_ROOTS, ROOT / "model-based-product-line-engineering/scoping")
    for root in roots:
        for path in sorted(root.rglob("*")):
            if path.is_file() and path.suffix.lower() == ".sysml":
                if not _is_exempt_sysml(path):
                    yield path


def check_sysml_declaration_names() -> list[str]:
    errors = []
    for path in iter_declaration_model_files():
        errors.extend(check_declaration_names_in_text(
            path.read_text(), str(path.relative_to(ROOT))
        ))
    return errors


def check_sysml_filename(name: str, display_path: str) -> list[str]:
    """Validate one project-owned SysML filename against naming-conventions.md."""
    errors: list[str] = []
    if name != name.lower():
        errors.append(f"SysML filename not lower_snake_case: {display_path}")
    if not re.fullmatch(r"[a-z][a-z0-9_]*\.sysml", name):
        errors.append(
            f"SysML filename violates lower_snake_case grammar: {display_path}"
        )
    if name not in _RECORD_EXEMPTIONS and _CONCERN_NUMBER.search(name):
        errors.append(
            f"canonical concern filename embeds an increment number "
            f"(naming-conventions.md section 7): {display_path}"
        )
    if has_redundant_sdv_vehicle(name):
        errors.append(
            f"SysML filename combines redundant SDV and Vehicle "
            f"(naming-conventions.md section 8): {display_path}"
        )
    return errors


def check_sysml_filenames() -> list[str]:
    """Project-owned SysML filenames must be lower_snake_case and canonical."""
    errors: list[str] = []
    for root in SYSML_MODEL_ROOTS:
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*.sysml")):
            if _is_exempt_sysml(path):
                continue
            name = path.name
            if str(path.relative_to(ROOT)) in _UPSTREAM_NAMED_FILES:
                continue
            errors.extend(check_sysml_filename(name, str(path.relative_to(ROOT))))
    return errors


def check_view_diagram_names() -> list[str]:
    """Committed diagram names must be generator-consistent (no stale view ids)."""
    errors: list[str] = []
    try:
        from scripts import generate_view_index, list_view_folders
    except ImportError:  # Direct execution from scripts/.
        import generate_view_index  # type: ignore
        import list_view_folders  # type: ignore
    for rel_dir in list_view_folders.view_folders(repository=ROOT):
        folder = ROOT / rel_dir
        diagrams = folder / "diagrams"
        if not diagrams.is_dir():
            continue
        try:
            collected = generate_view_index.collect_views(folder)
        except Exception as exc:  # pragma: no cover - defensive
            errors.append(f"could not collect views for {rel_dir}: {exc}")
            continue
        expected = {
            generate_view_index.artifact_filename(spec.name, spec.view_type)
            for _, views in collected
            for spec in views
        }
        for svg in sorted(diagrams.glob("*.svg")):
            match = _DIAGRAM_NAME.match(svg.name)
            if not match:
                errors.append(f"unrecognized diagram filename: {svg.relative_to(ROOT)}")
                continue
            if svg.name not in expected:
                errors.append(
                    f"stale diagram name (no matching view identity): "
                    f"{svg.relative_to(ROOT)}"
                )
    return errors


# Living System 1 shared-assets root (architecture-layer naming lint applies here only;
# unmigrated packages/features/ slices stay undisturbed until consolidated).
LIVING_SHARED_ASSETS_ROOT = ROOT / "textual-notation-of-model/packages/shared-assets"

# Identifier token splitter (CamelCase, acronyms, snake_case, digits): avoids
# substring false positives on English words such as Speed, Steering, Closed,
# Loss, Pose, Cross, or Host.
_IDENT_TOKEN = re.compile(r"[A-Z]+(?=[A-Z][a-z]|[^A-Za-z]|$)|[A-Z]?[a-z]+|[0-9]+")

# Single-word and adjacent-pair tokens forbidden in hardware-agnostic logical
# architecture names (naming-conventions.md section 8).
_FORBIDDEN_LOGICAL_TOKENS = frozenset({
    "ee",
    "physical",
    "software",
    "hardware",
    "os",
    "middleware",
    "score",
    "aaos",
})
_FORBIDDEN_VEHICLE_LOGICAL_PAIRS = frozenset({
    ("platform", "stack"),
    ("execution", "environment"),
})

_ANCHORED_PART_DEF = re.compile(
    r"(?P<prefix>(?:(?:#(?:[A-Za-z_][A-Za-z0-9_]*::)*[A-Za-z_][A-Za-z0-9_]*|abstract)\s+)+)"
    r"part\s+def\s+(?:<[^>]+>\s+)?(?P<name>[A-Za-z_][A-Za-z0-9_]*)"
    r"(?:\s*(?::>|specializes)\s*(?P<bases>[A-Za-z_][A-Za-z0-9_:\s,]*?))?"
    r"\s*(?=[{;])"
)
_ANCHOR_TAG = re.compile(r"#(?:[A-Za-z_][A-Za-z0-9_]*::)*([A-Za-z_][A-Za-z0-9_]*)")
_PART_DEF_BRACED_HEADER = re.compile(
    r"(?P<prefix>(?:(?:#(?:[A-Za-z_][A-Za-z0-9_]*::)*[A-Za-z_][A-Za-z0-9_]*|abstract)\s+)*)"
    r"\bpart\s+def\s+(?:<[^>]+>\s+)?(?P<name>[A-Za-z_][A-Za-z0-9_]*)"
    r"(?:\s*(?::>|specializes)\s*(?P<bases>[A-Za-z_][A-Za-z0-9_:\s,]*?))?"
    r"\s*\{"
)
_LOGICAL_ROOT_SUFFIXES = ("LogicalSystem", "LogicalArchitecture")
_PHYSICAL_DISCIPLINE_SUFFIXES = ("EERealization", "SoftwareRealization")
_NON_INTEGRATION_PART_DEF_BASES = frozenset({
    "SystemContext",
    "OperationalContext",
    "OperationalDomain",
    "ExecutionEnvironment",
    "EngineeringExecutionEnvironment",
    "VehicleTargetExecutionEnvironment",
})
_NON_INTEGRATION_PART_DEF_SUFFIXES = (
    "SystemContext",
    "OperationalContext",
    "ExecutionEnvironment",
)
_COMPOSED_PART_USAGE = re.compile(
    r"(?P<ref>\bref\s+)?\bpart\s+(?!def\b)(?:<[^>]+>\s+)?"
    r"(?P<name>[A-Za-z_][A-Za-z0-9_]*)"
    r"(?:\s*\[[^\]]*\])?"
    r"(?:\s*(?::>>|:>|\b(?:redefines|subsets)\b)\s*[A-Za-z_][A-Za-z0-9_:]*)*"
    r"(?:\s*(?::(?![>=])|\bdefined\s+by\b)\s*(?P<types>[A-Za-z_][A-Za-z0-9_:\s,]*?))?"
    r"(?:\s*\[[^\]]*\])?"
    r"(?=\s*(?:;|{|:>>|:>|:=|=|\b(?:redefines|subsets)\b))"
)


def split_identifier_tokens(name: str) -> list[str]:
    """Split a PascalCase, camelCase, acronym, or snake_case identifier into lowercase tokens."""
    return [tok.lower() for tok in _IDENT_TOKEN.findall(name)]


def _last_segment(qualified: str) -> str:
    return qualified.strip().split("::")[-1].strip()


def _forbidden_logical_hits(name: str, *, include_pairs: bool = False) -> list[str]:
    tokens = split_identifier_tokens(name)
    hits: list[str] = []
    for tok in tokens:
        if tok in _FORBIDDEN_LOGICAL_TOKENS and tok not in hits:
            hits.append(tok)
    if include_pairs:
        for left, right in zip(tokens, tokens[1:]):
            if (left, right) in _FORBIDDEN_VEHICLE_LOGICAL_PAIRS:
                label = f"{left}+{right}"
                if label not in hits:
                    hits.append(label)
    return hits


def _ends_with_bare_physical(name: str) -> bool:
    tokens = split_identifier_tokens(name)
    if not tokens:
        return False
    return tokens[-1] == "physical" or tuple(tokens[-2:]) == ("physical", "system")


def _strip_nested_part_defs(body: str) -> str:
    """Remove nested braced ``part def ... { ... }`` blocks from ``body`` so direct composed-part
    checks inspect only the enclosing ``part def``."""
    out: list[str] = []
    cursor = 0
    while True:
        match = _PART_DEF_BRACED_HEADER.search(body, cursor)
        if match is None:
            out.append(body[cursor:])
            break
        out.append(body[cursor : match.start()])
        open_idx = match.end() - 1
        depth = 0
        end_idx = len(body)
        for idx in range(open_idx, len(body)):
            ch = body[idx]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    end_idx = idx + 1
                    break
        cursor = end_idx
    return "".join(out)


def _extract_part_def_bodies(code: str) -> list[tuple[set[str], str, set[str], str]]:
    """Extract ``(anchors, part_def_name, bases, direct_body)`` for every braced ``part def``."""
    found: list[tuple[set[str], str, set[str], str]] = []
    for match in _PART_DEF_BRACED_HEADER.finditer(code):
        open_idx = match.end() - 1
        if open_idx < 0 or code[open_idx] != "{":
            continue
        depth = 0
        end_idx = None
        for idx in range(open_idx, len(code)):
            ch = code[idx]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    end_idx = idx
                    break
        if end_idx is not None:
            anchors = set(_ANCHOR_TAG.findall(match.group("prefix") or ""))
            raw_bases = match.group("bases") or ""
            bases = {
                _last_segment(raw_base)
                for raw_base in raw_bases.split(",")
                if _last_segment(raw_base)
            }
            direct_body = _strip_nested_part_defs(code[open_idx + 1 : end_idx])
            found.append((anchors, match.group("name"), bases, direct_body))
    return found


# ADR 0029 retires the work package, not the concerns its views frame.
# Verification can still reference an EngineeringIncrement as a subject.
_SHARED_NAME = r"(?:'(?:\\.|[^'\\])*'|[A-Za-z_]\w*)"
_SHARED_PACKAGE = re.compile(
    rf"\bpackage\s+(?:<[^>]+>\s*)?(?P<name>{_SHARED_NAME})"
)
_WORK_PACKAGE = re.compile(
    r"\b(?:IncrementCharter|IncrementTraceObligations|IncrementBaselineDecision|"
    r"IncrementScope|IncrementEngineeringQuestion|IncrementBoundaryConcern|"
    r"IncrementFramingViewpoint|ProblemStatement|InScopeItem|OutOfScopeItem|"
    r"IncrementLifecycleDecision|expectedArtifacts)\b"
    # Short and long names are independently optional on a usage.
    rf"|\boccurrence\s+(?:def\s+)?(?:<[^>]+>\s*)?(?:{_SHARED_NAME}\s*)?"
    rf"(?::>?\s*|specializes\s+|defined\s+by\s+)(?:{_SHARED_NAME}\s*::\s*)*EngineeringIncrement\b"
)

# These existing verification usages describe scenarios, a stop condition and
# a referenced predecessor decision. Do not exempt the verification directory.
_VERIFICATION_RECORDS = {
    ("aebs_visualization_operational_context.sysml", "InScopeItem"): {
        "scenarioHealthyMonitoring", "scenarioWarningInterventionRelease", "scenarioStaleSource",
        "scenarioUnavailableSource", "scenarioInvalidEnvelope", "scenarioRestoration",
    },
    ("aebs_visualization_physical_software_realization.sysml", "IncrementLifecycleDecision"): {
        "realizationKillGate",
    },
    ("platform_software_verification.sysml", "IncrementLifecycleDecision"): {"successorIncrementDecision010"},
}


def _work_package_errors(code: str, display_path: str) -> list[str]:
    """Check shared package declarations and reserved charter tokens in code."""
    errors = []
    if Path(display_path).name.lower().endswith("_framing.sysml"):
        errors.append(f"{display_path}: name the shared file for its system, not the work package (ADR 0029)")
    for match in _SHARED_PACKAGE.finditer(code):
        name = match["name"]
        if name.strip("'").endswith("Framing"):
            errors.append(f"{display_path}: rename package {name} for the shared system (ADR 0029)")
    path = Path(display_path)
    verification = path.parent.parts[-2:] == ("shared-assets", "verification")
    for match in _WORK_PACKAGE.finditer(code):
        before = code[:match.start()]
        if match.group().startswith("occurrence") and re.search(r"\bref\s+$", before):
            continue
        if verification and (names := _VERIFICATION_RECORDS.get((path.name, match.group()))):
            declaration = re.search(r"\bitem\s+(\w+)\s*:\s*$", before)
            if declaration and declaration[1] in names:
                continue
        line = code.count("\n", 0, match.start()) + 1
        errors.append(
            f"{display_path}:{line}: keep {match.group()} out of shared assets; "
            "record work in GitHub and closure in the baseline (ADR 0029)"
        )
    return errors


def check_shared_assets_architecture_names_in_text(
    text: str, display_path: str
) -> list[str]:
    """Enforce deterministic architecture-layer naming rules on living shared-assets SysML.

    Public seam for unit tests and repository checks:
    1. #PhysicalEERealization part def names must end with 'EERealization'.
    2. #PhysicalSoftwareRealization part def names must end with 'SoftwareRealization'.
    3. #LogicalArchitecture part def names must end with 'LogicalSystem' or
       'LogicalArchitecture' and avoid physical/platform tokens in both their
       own name and any direct specialization base.
    4. Composed parts inside logical roots and structural logical integration
       roots (any #LogicalArchitecture root, '*LogicalSystem'/'*LogicalArchitecture'
       part def, or part def composing '*LogicalSystem'/'*LogicalArchitecture'
       parts) must avoid physical, E/E, software, hardware, platform-stack, and
       execution-environment tokens in both part names and declared types.
    5. Composed parts inside unanchored physical integration roots (any
       '*PhysicalSystem' part def or unanchored part def composing
       '*EERealization'/'*SoftwareRealization' parts) must not use bare
       '*Physical' or '*PhysicalSystem' part names or declared types.
    6. Shared systems do not carry the names and records of work packages.
    """
    # A block comment can be the only separator between two SysML tokens.
    code = _NAMING_PROSE.sub(lambda m: " " + "\n" * m.group().count("\n"), text)
    errors = _work_package_errors(code, display_path)

    for match in _ANCHORED_PART_DEF.finditer(code):
        anchors = set(_ANCHOR_TAG.findall(match.group("prefix")))
        if not anchors:
            continue
        name = match.group("name")
        if "PhysicalEERealization" in anchors and not name.endswith("EERealization"):
            errors.append(
                f"#PhysicalEERealization part def '{name}' must end with "
                f"'EERealization' (naming-conventions.md section 8) in {display_path}"
            )
        if "PhysicalSoftwareRealization" in anchors and not name.endswith("SoftwareRealization"):
            errors.append(
                f"#PhysicalSoftwareRealization part def '{name}' must end with "
                f"'SoftwareRealization' (naming-conventions.md section 8) in {display_path}"
            )
        if "LogicalArchitecture" in anchors:
            if not name.endswith(_LOGICAL_ROOT_SUFFIXES):
                errors.append(
                    f"#LogicalArchitecture part def '{name}' must end with "
                    f"'LogicalSystem' or 'LogicalArchitecture' "
                    f"(naming-conventions.md section 8) in {display_path}"
                )
            name_hits = _forbidden_logical_hits(name)
            if name_hits:
                errors.append(
                    f"#LogicalArchitecture part def '{name}' contains forbidden "
                    f"realization token(s) {', '.join(name_hits)} "
                    f"(naming-conventions.md section 8) in {display_path}"
                )
            raw_bases = match.group("bases") or ""
            for raw_base in raw_bases.split(","):
                base = _last_segment(raw_base)
                if not base:
                    continue
                base_hits = _forbidden_logical_hits(base)
                if base_hits:
                    errors.append(
                        f"#LogicalArchitecture part def '{name}' specializes '{base}' "
                        f"with forbidden realization token(s) {', '.join(base_hits)} "
                        f"(naming-conventions.md section 8) in {display_path}"
                    )

    norm_display = "/" + display_path.replace("\\", "/").lstrip("/")
    is_verification_path = "/verification/" in norm_display

    for anchors, def_name, bases, body in _extract_part_def_bodies(code):
        composed: list[tuple[str, list[str]]] = []
        for match in _COMPOSED_PART_USAGE.finditer(body):
            if match.group("ref"):
                continue
            part_name = match.group("name")
            raw_types = match.group("types") or ""
            type_names = [
                _last_segment(raw_type)
                for raw_type in raw_types.split(",")
                if _last_segment(raw_type)
            ]
            composed.append((part_name, type_names))

        has_physical_anchor = bool(
            anchors & {"PhysicalEERealization", "PhysicalSoftwareRealization", "PhysicalRealization"}
        )
        is_non_integration_context = (
            bool(bases & _NON_INTEGRATION_PART_DEF_BASES)
            or def_name.endswith(_NON_INTEGRATION_PART_DEF_SUFFIXES)
        )
        is_logical_root = ("LogicalArchitecture" in anchors) or (
            not has_physical_anchor
            and not is_non_integration_context
            and not is_verification_path
            and (
                def_name.endswith(_LOGICAL_ROOT_SUFFIXES)
                or any(t.endswith(_LOGICAL_ROOT_SUFFIXES) for _pn, types in composed for t in types)
            )
        )
        if is_logical_root:
            for part_name, type_names in composed:
                part_hits = _forbidden_logical_hits(part_name, include_pairs=True)
                if part_hits:
                    errors.append(
                        f"Logical root '{def_name}' composed part '{part_name}' contains forbidden "
                        f"realization token(s) {', '.join(part_hits)} "
                        f"(naming-conventions.md section 8) in {display_path}"
                    )
                for type_name in type_names:
                    type_hits = _forbidden_logical_hits(type_name, include_pairs=True)
                    if type_hits:
                        errors.append(
                            f"Logical root '{def_name}' composed part '{part_name}' type '{type_name}' "
                            f"contains forbidden realization token(s) {', '.join(type_hits)} "
                            f"(naming-conventions.md section 8) in {display_path}"
                        )
            continue

        is_physical_integration_root = (
            not anchors
            and not is_non_integration_context
            and not is_verification_path
            and (
                def_name.endswith("PhysicalSystem")
                or any(t.endswith(_PHYSICAL_DISCIPLINE_SUFFIXES) for _pn, types in composed for t in types)
            )
        )
        if is_physical_integration_root:
            for part_name, type_names in composed:
                if _ends_with_bare_physical(part_name):
                    errors.append(
                        f"Physical root '{def_name}' composed part '{part_name}' uses bare "
                        f"'*Physical'/'*PhysicalSystem' naming; use explicit discipline naming "
                        f"(naming-conventions.md section 8) in {display_path}"
                    )
                for type_name in type_names:
                    if _ends_with_bare_physical(type_name):
                        errors.append(
                            f"Physical root '{def_name}' composed part '{part_name}' type '{type_name}' "
                            f"uses bare '*Physical'/'*PhysicalSystem' naming; use explicit "
                            f"'*EERealization'/'*SoftwareRealization' discipline naming "
                            f"(naming-conventions.md section 8) in {display_path}"
                        )

    return errors


def check_living_shared_assets_architecture_names() -> list[str]:
    """Run architecture-layer naming lint over living shared-assets/ SysML files only."""
    if not LIVING_SHARED_ASSETS_ROOT.is_dir():
        return []
    errors: list[str] = []
    for path in sorted(LIVING_SHARED_ASSETS_ROOT.rglob("*.sysml")):
        if _is_exempt_sysml(path):
            continue
        errors.extend(
            check_shared_assets_architecture_names_in_text(
                path.read_text(encoding="utf-8"),
                str(path.relative_to(ROOT)),
            )
        )
    return errors


def run_all_checks() -> list[str]:
    errors: list[str] = []
    errors.extend(check_sysml_filenames())
    errors.extend(check_sysml_declaration_names())
    errors.extend(check_living_shared_assets_architecture_names())
    errors.extend(check_identifier_tokens())
    errors.extend(check_view_diagram_names())
    return errors


def main() -> int:
    errors = run_all_checks()
    if errors:
        print("Naming check failed (docs/naming/naming-conventions.md):")
        for error in errors:
            print(f"- {error}")
        return 1
    print("Naming check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
