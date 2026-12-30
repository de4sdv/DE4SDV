"""Shared SysML v2 textual-notation shape helpers for model tests.

Single home for the comment-stripping, braced-block extraction, and
verification-model discovery logic that used to be copy-pasted across
per-capability test files. Nothing here knows about AEBS or middleware:
discovery is tree-wide, so new capabilities are covered automatically.

Regex parsing is a test-side convenience, not a SysML v2 parser. Semantic
validation stays with syside (`python scripts/validate_sysml.py`).
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
MODEL_ROOT = REPO_ROOT / "textual-notation-of-model"

# Match multiline notes (//* ... */) before ordinary // line notes.
_COMMENT_RE = re.compile(r"//?\*.*?\*/|//[^\n]*", re.DOTALL)

# An optional SysML short name, such as <'VC-MW-011'>: the registered ID of a
# new model element (docs/naming/naming-conventions.md, section 8).
SHORT_NAME = r"(?:<(?:'[^']*'|\w+)>\s*)?"

# A verification usage instantiates a definition:
# verification [<short name>] <usage> : <Def> {
_USAGE_RE = re.compile(rf"\bverification\s+{SHORT_NAME}(\w+)\s*:\s*(\w+)\s*\{{")
_DEF_RE = re.compile(rf"\bverification\s+def\s+{SHORT_NAME}(\w+)(?:\s*:>\s*[\w:]+)?\s*\{{")
# Discovery must not silently lose a case just because its body uses an unsupported form.
_CASE_HEADER_RE = re.compile(rf"\bverification\s+(?:def\b|{SHORT_NAME}\w+\s*:)")
_VERIFY_TARGET_RE = re.compile(r"\bverify\s+(\w+)\s*;")
_PERFORM_RE = re.compile(r"\bperform\s+(\w+)\s*;")
_LOCAL_HEADER_RE = re.compile(rf"\b(?:requirement\s+(?:def\s+)?|alias\s+){SHORT_NAME}(?!def\b)(\w+)")
_IMPORT_RE = re.compile(r"\bimport\s+((?:\w+\s*::\s*)+)(\w+|\*+)\s*;")
_CONTRACT_TYPE_RE = re.compile(rf"\brequirement\s+def\s+{SHORT_NAME}(\w+)\s*:>\s*EvidenceContract\s*;")
_CONTRACT_USAGE_RE = re.compile(rf"\brequirement\s+{SHORT_NAME}(\w+)\s*:\s*(\w+)\s*\{{")
# A requirement verified by a case binds its subject to a part of the case's
# bench: verify <requirement> { subject <name> = verifiedBench.<part>; }
_BOUND_VERIFY_RE = re.compile(
    r"\bverify\s+(\w+)\s*\{\s*subject\s+(\w+)\s*=\s*verifiedBench\.(\w+)\s*;\s*\}"
)
_OBJECTIVE_RE = re.compile(rf"\bobjective\s+{SHORT_NAME}(\w+)\s*\{{")

# Match whole strings before comment markers, including URLs inside metadata.
_VERIFICATION_NON_CODE = re.compile(
    r"'(?:\\.|[^'\\])*'|" r'"(?:\\.|[^"\\])*"|' + _COMMENT_RE.pattern, re.DOTALL
)


def verification_code(source: str) -> str:
    """Keep declaration tokens, not claims quoted in metadata or comments."""
    # Keep quoted identifiers as a token (including inside <...>), not as bare names.
    return _VERIFICATION_NON_CODE.sub(lambda m: "''" if m[0].startswith("'") else " ", source)


def code_with_offsets(source: str, *, keep_identifiers: bool = False) -> str:
    """Keep offsets and, on request, quoted names but never code inside them."""
    def mask(match):
        token = match[0]
        if keep_identifiers and token.startswith("'"):
            if re.fullmatch(r"'\w+'", token):
                return token
            return "'" + "_" * (len(token) - 2) + "'"
        return " " * len(token)

    return _VERIFICATION_NON_CODE.sub(mask, source)


def strip_comments(source: str) -> str:
    """Return text with doc/block and line comments removed."""
    return _COMMENT_RE.sub("", source)


def member_references(package: str, names: set[str]) -> set[tuple[str, ...]]:
    """The bare and package-qualified spellings, not a namesake in another package."""
    return {(name,) for name in names} | {(package, name) for name in names}


def dependency_ends(source: str) -> list[tuple[tuple[str, ...], tuple[str, ...]]]:
    """Read dependency ends in the reviewed notation, including file-local aliases."""
    from de4sdv.sysml_api.qualified_names import parse_qualified_name

    if "dependency" not in source:
        return []
    # Keep unrestricted names opaque while looking for separators and keywords.
    # The same text in a comment or a string is not a declaration.
    quoted = []

    def protect(match):
        if match[0].startswith("'"):
            quoted.append(match[0])
            return f"'{len(quoted) - 1}'"
        return " "

    def qualified(text):
        raw = re.sub(r"'(\d+)'", lambda m: quoted[int(m[1])], " ".join(text.split()))
        name = parse_qualified_name(raw)
        assert name, raw
        return name

    code = _VERIFICATION_NON_CODE.sub(protect, source)
    aliases = {}
    # Either the short or the long name can occur at a dependency end or
    # qualify another member. A quoted name is still a protected token here.
    token = r"(?:\w+|'\d+')"
    alias_header = rf"\balias\b\s*(?:<\s*({token})\s*>\s*)?({token})?\s*\bfor\b\s*([^;{{}}]+)[;{{]"
    # Resolve file-local package aliases at their use site. Non-package
    # blocks get a private lexical scope, not a second file-wide alias map.
    scopes = {}
    if re.search(r"\balias\b", code):
        stack = [()]
        package = rf"\bpackage\s+(?:<\s*{token}\s*>\s*)?({token})\s*\{{"
        for event in re.finditer(rf"{package}|[{{}}]|\b(?:alias|dependency)\b", code):
            if event[0].endswith("{"):
                member = qualified(event[1]) if event[1] else (event.start(),)
                stack.append(stack[-1] + member)
            elif event[0] == "}":
                stack.pop()
            else:
                scopes[event.start()] = stack[-1]
        assert stack == [()]

    for match in re.finditer(alias_header, code):
        short, long_name, target = match.groups()
        assert short or long_name, target
        path = qualified(target)
        for spelling in (short, long_name):
            if spelling:
                alias = scopes[match.start()] + qualified(spelling)
                assert alias not in aliases, alias
                aliases[alias] = path

    def expand(name, scope, seen):
        # Try the nearest package first. Resolve the target in the package
        # that declared the alias, even for a chain reached from elsewhere.
        for depth in range(len(scope), -1, -1):
            for size in range(1, len(name) + 1):
                key = scope[:depth] + name[:size]
                if key in aliases:
                    assert key not in seen, key
                    return expand(aliases[key] + name[size:], key[:-1], seen | {key})
        return name

    def ends(text, scope):
        for item in text.split(","):
            name = qualified(item)
            yield expand(name, scope, set()) if aliases else name

    pairs = []
    for match in re.finditer(r"\bdependency\b([^;{}]*)(?=[;{])", code):
        # A named dependency has `from`; the anonymous form can start at its client.
        fields = re.split(r"\bto\b", match[1])
        assert len(fields) == 2, match[0]
        clients = re.split(r"\bfrom\b", fields[0])[-1]
        scope = scopes.get(match.start(), ())
        pairs.extend((c, s) for c in ends(clients, scope) for s in ends(fields[1], scope))
    return pairs


def without_bindings(path: Path, expected: dict[str, tuple[str, str, str]]) -> str:
    """Require each (metadata, client, supplier) once. Return code for the domain's no-other-use guard."""
    source = path.read_text(encoding="utf-8")
    # Match on a same-length mask. The caller must still see unrestricted
    # names, short IDs and all other references outside the approved spans.
    code = _VERIFICATION_NON_CODE.sub(lambda m: (" " if m[0].startswith("/") else "_") * len(m[0]), source)
    [package] = re.finditer(r"\bpackage\s+\w+\s*\{", code)
    assert expected
    spans = []
    for name, (metadata, client, supplier) in expected.items():
        pattern = (rf"#{metadata}\s+dependency\s+{re.escape(name)}\s+from\s+{re.escape(client)}"
                   rf"\s+to\s+{re.escape(supplier)}\s*;")
        matches = list(re.finditer(pattern, code))
        assert len(matches) == 1, (path, name, client, supplier, len(matches))
        start, end = matches[0].span()
        prefix = code[package.end():start]
        assert prefix.rstrip().endswith((";", "}")) or not prefix.strip(), (path, name, "unexpected prefix")
        assert start >= package.end() and prefix.count("{") == prefix.count("}"), (path, name, "not package level")
        spans.append((start, end))
    for start, end in sorted(spans, reverse=True):
        source = source[:start] + " " + source[end:]
    return source



def braced_body(source: str, declaration: str) -> str:
    """Return the balanced-brace body following ``declaration``.

    ``declaration`` is the exact declaration prefix, e.g.
    ``"verification def NominalMovingVehicleTargetVerification"`` or
    ``"calc def MapDegradedInputOutcomeToVerdict"``.
    """
    start = source.index(declaration)
    opening = source.index("{", start + len(declaration))
    depth = 0
    for index in range(opening, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[opening + 1 : index]
    raise AssertionError(f"unclosed declaration: {declaration}")


PACKAGE_RE = re.compile(rf"\bpackage\s+{SHORT_NAME}(\w+)\s*\{{")
_SHORT_NAME_RE = re.compile(r"<'([^']+)'>")


def top_level_package_files(folders: dict[Path, set[str]]) -> dict[str, list[Path]]:
    """Find every declaration of each requested package, including duplicates in one file."""
    declared: dict[str, list[Path]] = {}
    for folder, expected in folders.items():
        for path in sorted(folder.glob("*.sysml")):
            # Indentation does not determine ownership.
            code = verification_code(path.read_text(encoding="utf-8"))
            for match in PACKAGE_RE.finditer(code):
                package = match[1]
                if package in expected and code.count("{", 0, match.start()) == code.count("}", 0, match.start()):
                    declared.setdefault(package, []).append(path)
    return declared


def charter_package_files(charter_file: Path, charter: str) -> tuple[Path, ...]:
    """Return the model files of the packages a charter names in ``expectedArtifacts``.

    An increment's packages are the ones its charter names. A features folder
    can hold more than one increment, so a test of one increment reads this
    list and not every file of the folder. During consolidation, look for
    verification packages in shared verification and the driving contexts,
    classifications, needs, requirements, functions, logical architectures
    and physical software realizations in ADAS/AD. The historical ODD and
    HMI layouts span three folders with one permitted owner per layer. Require
    exactly one top-level declaration across the permitted folders for each name.
    Return the files sorted. Reject values other than plain package names.
    """
    source = charter_file.read_text(encoding="utf-8")
    # Find the list in code, but validate each literal exactly as written.
    # A note marker inside a string must not turn it into a different name.
    code = code_with_offsets(source)
    declaration = f"item {charter} : IncrementCharter"
    body = braced_body(code, declaration)
    start = code.index("{", code.index(declaration) + len(declaration)) + 1
    # Locate the list assignment, not a reference or comparison. Check the
    # original text through the semicolon so masking cannot hide extra values.
    artifacts = re.search(r"\bexpectedArtifacts\b(\s*=\s*\([^;]*);", body)
    assert artifacts, f"charter {charter} lists no expectedArtifacts"
    assignment = source[start + artifacts.start(1) : start + artifacts.end(1)]
    named = []

    def mark_literal(match):
        token = match[0]
        if token.startswith('"'):
            named.append(token[1:-1])
            return '""'
        return " " if token.startswith("/") else token

    shape = _VERIFICATION_NON_CODE.sub(mark_literal, assignment)
    assert re.fullmatch(r'\s*=\s*\(\s*""(?:\s*,\s*"")*\s*\)\s*', shape), (
        f"charter {charter} lists no expectedArtifacts in the supported form"
    )
    not_plain = [value for value in named if not re.fullmatch(r"\w+", value)]
    assert not not_plain, f"charter {charter} names values that are not plain package names: {not_plain}"
    local = charter_file.parent.resolve()
    folders = {local: set(named)}
    split_domains = {
        "odd": ("DE4SDV_ODDMonitoring", "adas-ad"),
        "hmi": ("DE4SDV_HmiDisplay", "hmi"),
    }
    scoped_cases = {prefix + "VerificationEvidence" for prefix, _ in split_domains.values()}
    assurance = {name for name in named if name.endswith("VerificationEvidence")} - scoped_cases
    owners: dict[str, Path] = {}
    if local.parent.name == "features" and local.name in split_domains:
        prefix, domain = split_domains[local.name]
        design = local.parent.parent / "shared-assets" / domain
        verification = local.parent.parent / "shared-assets/verification"
        design_layers = (
            "OperationalContext", "CapabilityClassification", "NeedsRequirements",
            "FunctionalArchitecture", "LogicalArchitecture", "PhysicalSoftwareRealization",
        )
        owners = {prefix + layer: design for layer in design_layers}
        owners[prefix + "VerificationEvidence"] = verification
        # A duplicate in any of the charter's three folders is ambiguous.
        folders[design] = folders[verification] = set(named)
    elif local.parent.name == "features" and assurance:
        folders[local.parent.parent / "shared-assets/verification"] = assurance
    if local.parts[-2:] == ("features", "driving"):
        layers = set(named) & {
            "DE4SDV_ClosedLoopDrivingOperationalContext",
            "DE4SDV_ClosedLoopDrivingCapabilityClassification",
            "DE4SDV_ClosedLoopDrivingNeedsRequirements",
            "DE4SDV_ClosedLoopDrivingFunctionalArchitecture",
            "DE4SDV_ClosedLoopDrivingLogicalArchitecture",
            "DE4SDV_ClosedLoopDrivingPhysicalSoftwareRealization",
            "DE4SDV_DriverAssistanceOperationalContext",
            "DE4SDV_DriverAssistanceCapabilityClassification",
            "DE4SDV_DriverAssistanceNeedsRequirements",
            "DE4SDV_DriverAssistanceFunctionalArchitecture",
            "DE4SDV_DriverAssistanceLogicalArchitecture",
            "DE4SDV_DriverAssistancePhysicalSoftwareRealization",
        }
        if layers:
            folders[local.parent.parent / "shared-assets/adas-ad"] = layers
    declared = top_level_package_files(folders)
    unresolved = [package for package in named if len(declared.get(package, [])) != 1
                  or (owners and declared[package][0].parent != owners.get(package, local))]
    scope = "its folder" if len(folders) == 1 else "the permitted folders"
    assert not unresolved, f"charter {charter} names packages without exactly one file in {scope}: {unresolved}"
    return tuple(sorted({declared[package][0] for package in named}))


def short_name_declarations(pattern: str, roots: tuple[Path, ...]) -> dict[str, list[Path]]:
    """Return, for each short name that matches the pattern, the model files that declare it.

    A file is listed once for each occurrence, so a short name that is
    declared once has a list of one. The raw text is read: a short name in a
    comment counts, because a reader and a search find it there too.
    """
    wanted = re.compile(pattern)
    declared: dict[str, list[Path]] = {}
    for root in roots:
        for path in sorted(root.rglob("*.sysml")):
            for short in _SHORT_NAME_RE.findall(path.read_text(encoding="utf-8")):
                if wanted.fullmatch(short):
                    declared.setdefault(short, []).append(path)
    return declared


def requirement_block(model_text: str, element_name: str) -> str | None:
    """Return the full block of the named requirement usage, or None."""
    match = re.search(
        rf"\bre[^ ]* {re.escape(element_name)}\b[^{{]*\{{", model_text
    )
    if not match:
        return None
    start = match.end() - 1
    depth = 1
    for i in range(start + 1, len(model_text)):
        if model_text[i] == "{":
            depth += 1
        elif model_text[i] == "}":
            depth -= 1
            if depth == 0:
                return model_text[match.start() : i + 1]
    return None


@lru_cache(maxsize=1)
def verification_model_paths() -> tuple[Path, ...]:
    """Every model file under the notation tree declaring verification content."""
    return tuple(
        sorted(
            path
            for path in MODEL_ROOT.rglob("*.sysml")
            if _CASE_HEADER_RE.search(verification_code(path.read_text(encoding="utf-8")))
        )
    )


@lru_cache(maxsize=None)
def load_model(path: Path) -> tuple[str, str]:
    """Return (raw source, comment-stripped source) for a model file."""
    source = path.read_text(encoding="utf-8")
    return source, strip_comments(source)


def verification_declaration_count(code: str) -> int:
    """Count case headers independently of the supported body patterns."""
    return len(_CASE_HEADER_RE.findall(code))


def verification_defs(code: str) -> list[str]:
    """Names of all ``verification def`` declarations."""
    return _DEF_RE.findall(code)


def verification_definition_bodies(code: str) -> list[tuple[str, str]]:
    """Read the opening brace at the matched declaration, including any short name."""
    bodies = []
    for match in _DEF_RE.finditer(code):
        start, end = _braced_span(code, match.end() - 1)
        bodies.append((match[1], code[start + 1:end]))
    return bodies


def verification_usages(code: str) -> list[tuple[str, str]]:
    """(usage, definition) pairs of all verification usage declarations."""
    return _USAGE_RE.findall(code)


def verify_targets(code: str) -> list[str]:
    """Names referenced by ``verify <name>;`` relationships."""
    return _VERIFY_TARGET_RE.findall(code)


def performed_usages(code: str) -> list[str]:
    """Names referenced by ``perform <name>;`` statements."""
    return _PERFORM_RE.findall(code)


def _bare_targets_are_local_contracts(code: str) -> bool:
    """Resolve each target, then its type, from their respective lexical owners.

    Opening offsets distinguish siblings even at the same nesting depth. Index
    all requirement headers first: a product declaration (even one without a
    body) can shadow a contract, and declarations can follow their use.
    """
    scope = ()
    declarations = {}
    wildcards = set()
    kernel_imports = set()
    targets = []
    for token in re.finditer(r"[{}]|\b(?:requirement|alias|import|verify)\b", code):
        if token[0] == "{":
            scope += (token.start(),)
        elif token[0] == "}":
            if not scope:
                return False
            scope = scope[:-1]
        elif token[0] in {"requirement", "alias"}:
            header = _LOCAL_HEADER_RE.match(code, token.start())
            if not header:
                return False
            declarations.setdefault((scope, header[1]), []).append(token.start())
        elif token[0] == "import":
            # Only an explicit import proves the base. The usage and its type
            # must still be declared here, never supplied by an import.
            imported = _IMPORT_RE.match(code, token.start())
            if not imported:
                return False
            qualified = re.sub(r"\s", "", imported[1]) + imported[2]
            if imported[2].startswith("*"):
                wildcards.add(scope)
                continue
            if qualified == "DE4SDV_RequirementsKernel::EvidenceContract":
                kernel_imports.add(token.start())
            declarations.setdefault((scope, imported[2]), []).append(token.start())
        elif target := _VERIFY_TARGET_RE.match(code, token.start()):
            targets.append((scope, target[1]))

    def visible(owner, name):
        while (owner, name) not in declarations and owner:
            # An unresolved wildcard could hide a declaration further out.
            if owner in wildcards:
                return owner, []
            owner = owner[:-1]
        return owner, declarations.get((owner, name), [])

    for owner, name in targets:
        usage_owner, usages = visible(owner, name)
        if len(usages) != 1 or not (usage := _CONTRACT_USAGE_RE.match(code, usages[0])):
            return False
        type_owner, types = visible(usage_owner, usage[2])
        if len(types) != 1 or not _CONTRACT_TYPE_RE.match(code, types[0]):
            return False
        _, bases = visible(type_owner, "EvidenceContract")
        if len(bases) != 1 or bases[0] not in kernel_imports:
            return False
    return not scope


def has_product_claim(source: str) -> bool:
    """Reject claims outside the two bench forms, regardless of the target name.

    A bare target must be a local evidence contract. The invariant suite
    separately checks the subject and criteria of each bound requirement.
    Count every keyword: a recognized sibling must not mask a new form.
    """
    code = verification_code(source)
    bare = verify_targets(code)
    bound = bound_requirement_verifications(code)
    return (
        bool(re.search(r"\bsatisfy\b", code))
        or len(re.findall(r"\bverify\b", code)) != len(bare) + len(bound)
        or (bool(bare) and not _bare_targets_are_local_contracts(code))
    )


def _braced_span(source: str, opening: int) -> tuple[int, int]:
    """``(start, end)`` of the balanced-brace block opened at ``opening``."""
    depth = 0
    for index in range(opening, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return opening, index
    raise AssertionError(f"unclosed block at offset {opening}")


def bound_requirement_verifications(code: str) -> list[tuple[str, str, str, str, str]]:
    """``(objective, requirement, subject, bench part, bench type)`` per subject-bound verify.

    The bench type is the type of the ``verifiedBench`` subject of the
    verification definition that owns the objective ("" when none does).
    """
    cases = []
    for match in _DEF_RE.finditer(code):
        start, end = _braced_span(code, match.end() - 1)
        bench = re.search(r"\bsubject\s+verifiedBench\s*:\s*(\w+)\s*;", code[start:end])
        cases.append((start, end, bench.group(1) if bench else ""))
    found = []
    for match in _OBJECTIVE_RE.finditer(code):
        start, end = _braced_span(code, match.end() - 1)
        bench_type = next((t for s, e, t in cases if s < start and end < e), "")
        for requirement, subject, part in _BOUND_VERIFY_RE.findall(code[start:end]):
            found.append((match.group(1), requirement, subject, part, bench_type))
    return found
