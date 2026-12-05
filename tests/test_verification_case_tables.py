"""Verify Phase 10 verification-case table views and attribute-to-verify parity.

Owner decision of 2026-12-06: every new or open Phase 10 package publishes a
structured ``TVD::TableView`` typed by ``VerificationCaseDefinitionViewpoint``
alongside its ``ArgumentationAssuranceViewpoint`` tree. Each row binds to a
``SysML::VerificationCaseUsage`` and exposes seven columns:

    ID        -> CT::declaredShortName
    Case      -> CT::declaredName
    Verifies  -> CT::attributeValue (verifiedRequirement)
    Method    -> CT::attributeValue (verificationMethod)
    Scenarios -> CT::attributeValue (verificationScenarios)
    Criteria  -> CT::attributeValue (verificationCriteria)
    Status    -> CT::attributeValue (verificationStatus)

This check prevents silent drift between the table's ``verifiedRequirement``
attribute and the case definition's formal ``objective { verify ...; }``
statement, and ensures no verification case in the package is omitted from
the published table. Pre-existing merged Phase 10 baselines remain untouched.
"""

from __future__ import annotations

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ROOT / "textual-notation-of-model" / "packages"
WORKFLOW = ROOT / "methodologies" / "sysmod-sysmlv2" / "increment-workflow.md"

REQUIRED_COLUMNS: tuple[tuple[str, str, str | None], ...] = (
    ("ID", "declaredShortName", None),
    ("Case", "declaredName", None),
    ("Verifies", "attributeValue", "verifiedRequirement"),
    ("Method", "attributeValue", "verificationMethod"),
    ("Scenarios", "attributeValue", "verificationScenarios"),
    ("Criteria", "attributeValue", "verificationCriteria"),
    ("Status", "attributeValue", "verificationStatus"),
)

REQUIRED_ATTRIBUTES: tuple[str, ...] = (
    "verifiedRequirement",
    "verificationMethod",
    "verificationScenarios",
    "verificationCriteria",
    "verificationStatus",
)

PACKAGE_DECL = re.compile(r"\bpackage\s+(?:<'[^']*'>\s*)?(\w+)\s*\{")
VIEW_DECL = re.compile(
    r"^\s*view\s+(?:<'[^']*'>\s*)?(\w+)(?:\s*:\s*([\w:]+))?\s*\{",
    re.MULTILINE,
)
VERIF_DEF = re.compile(
    r"^\s*(?:abstract\s+)?verification\s+def\s+(?:<'[^']*'>\s*)?(\w+)(?:\s*:>\s*([\w:]+))?\s*\{",
    re.MULTILINE,
)
VERIF_USAGE = re.compile(
    r"^\s*verification\s+(?:<'([^']*)'>\s*)?(\w+)\s*:\s*([\w:]+)\s*(\{|;)",
    re.MULTILINE,
)
REQ_DECL = re.compile(r"\brequirement\s+<'([^']+)'>\s+(\w+)\b")
STRING_ATTR = re.compile(
    r'\battribute\s+(?:(?::>>\s*)?(\w+)|(\w+)\s*:>>\s*(\w+))'
    r'(?:\s*:\s*[\w:]+)?\s*=\s*"((?:[^"\\]|\\.)*)"\s*;'
)
OBJECTIVE_DECL = re.compile(r"\bobjective\b[^{;]*\{")


def _strip_comments_preserving_strings(text: str) -> str:
    """Strip SysML /* ... */ and // comments without altering quoted strings."""
    out: list[str] = []
    i, n = 0, len(text)
    quote: str | None = None
    while i < n:
        ch = text[i]
        if quote is not None:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ('"', "'"):
            quote = ch
            out.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                out.append("\n" if text[i] == "\n" else " ")
                i += 1
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _mask_double_quoted_strings(text: str) -> str:
    """Replace double-quoted string payloads with spaces for keyword scanning."""
    out: list[str] = []
    i, n = 0, len(text)
    in_str = False
    while i < n:
        ch = text[i]
        if in_str:
            if ch == "\\" and i + 1 < n:
                out.append("  ")
                i += 2
                continue
            if ch == '"':
                in_str = False
                out.append('"')
            else:
                out.append("\n" if ch == "\n" else " ")
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append('"')
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def _body(text: str, open_brace: int) -> str:
    """Extract balanced `{ ... }` body while ignoring braces inside quotes."""
    depth = 1
    index = open_brace + 1
    n = len(text)
    quote: str | None = None
    while depth and index < n:
        ch = text[index]
        if quote is not None:
            if ch == "\\" and index + 1 < n:
                index += 2
                continue
            if ch == quote:
                quote = None
            index += 1
            continue
        if ch in ('"', "'"):
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        index += 1
    assert depth == 0, "unbalanced braces"
    return text[open_brace + 1 : index - 1]


def _extract_columns(view_body: str) -> list[tuple[str, str, str | None]]:
    columns: list[tuple[str, str, str | None]] = []
    for match in re.finditer(r"\bview\s+(\w+)\s*:>\s*columnViews\s*\{", view_body):
        col_name = match.group(1)
        col_body = _body(view_body, match.end() - 1)
        ct_match = re.search(
            r"\bfeatureToRender\s*=\s*(?:CT::)?(\w+)\s*(\{|;)", col_body
        )
        if not ct_match:
            columns.append((col_name, "", None))
            continue
        ct_kind, delim = ct_match.group(1), ct_match.group(2)
        if delim == "{":
            ct_body = _body(col_body, ct_match.end() - 1)
            attr_match = re.search(
                r'\battributeName\s*=\s*"((?:[^"\\]|\\.)*)"', ct_body
            )
            attr_name = attr_match.group(1) if attr_match else None
        else:
            attr_name = None
        columns.append((col_name, ct_kind, attr_name))
    return columns


def _extract_string_attributes(block: str) -> dict[str, str]:
    attrs: dict[str, str] = {}
    for direct_name, _alias, redef_name, raw_value in STRING_ATTR.findall(block):
        key = direct_name or redef_name
        attrs[key] = raw_value.replace('\\"', '"').replace("\\\\", "\\")
    return attrs


def _extract_objective_verify_targets(block: str) -> list[str]:
    masked = _mask_double_quoted_strings(block)
    targets: list[str] = []
    for match in OBJECTIVE_DECL.finditer(masked):
        obj_body = _body(masked, match.end() - 1)
        targets.extend(re.findall(r"\bverify\s+([\w:]+)\b", obj_body))
    return targets


def _def_lineage(
    def_name: str, vdefs: dict[str, tuple[str | None, str]]
) -> list[str]:
    """Return base-to-derived list of bodies for a verification def chain."""
    chain: list[str] = []
    seen: set[str] = set()
    current: str | None = def_name
    while current and current in vdefs and current not in seen:
        seen.add(current)
        parent, body = vdefs[current]
        chain.append(body)
        current = parent
    chain.reverse()
    return chain


def _requirement_short_names(texts: list[str]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for raw in texts:
        code = _strip_comments_preserving_strings(raw)
        for short_name, req_name in REQ_DECL.findall(code):
            mapping[req_name] = short_name
    return mapping


def validate_verification_case_tables(
    package_source: str,
    requirement_short_names: dict[str, str],
) -> list[str]:
    """Validate every VerificationCaseDefinitionViewpoint view in one SysML file."""
    code = _strip_comments_preserving_strings(package_source)
    masked_code = _mask_double_quoted_strings(code)
    errors: list[str] = []

    pkg_names = set(PACKAGE_DECL.findall(masked_code))

    vdefs: dict[str, tuple[str | None, str]] = {}
    for match in VERIF_DEF.finditer(code):
        parent = match.group(2).split("::")[-1] if match.group(2) else None
        vdefs[match.group(1)] = (parent, _body(code, match.end() - 1))

    vusages: dict[str, tuple[str | None, str, str]] = {}
    for match in VERIF_USAGE.finditer(code):
        short_name, name, def_ref, delim = (
            match.group(1),
            match.group(2),
            match.group(3),
            match.group(4),
        )
        usage_body = _body(code, match.end() - 1) if delim == "{" else ""
        vusages[name] = (short_name, def_ref.split("::")[-1], usage_body)

    table_views: list[tuple[str, str | None, str]] = []
    for match in VIEW_DECL.finditer(code):
        view_name, view_type = match.group(1), match.group(2)
        view_body = _body(code, match.end() - 1)
        masked_view = _mask_double_quoted_strings(view_body)
        if re.search(
            r"\bviewpoint\s+(?:\w+\s*)?:\s*(?:[\w:]+::)?VerificationCaseDefinitionViewpoint\b",
            masked_view,
        ):
            table_views.append((view_name, view_type, view_body))

    for view_name, view_type, view_body in table_views:
        if not view_type or view_type.split("::")[-1] != "TableView":
            errors.append(
                f"{view_name}: VerificationCaseDefinitionViewpoint view must be typed by TVD::TableView (got {view_type!r})"
            )
            continue

        masked_view = _mask_double_quoted_strings(view_body)
        if not re.search(r"\bfilter\s+@\s*SysML::VerificationCaseUsage\s*;", masked_view):
            errors.append(
                f"{view_name}: must filter @ SysML::VerificationCaseUsage;"
            )
        if not re.search(
            r"\battribute\s*:>>\s*includeReferenceElements\s*=\s*true\s*;",
            masked_view,
        ):
            errors.append(
                f"{view_name}: must set attribute :>> includeReferenceElements = true;"
            )

        columns = _extract_columns(view_body)
        if tuple(columns) != REQUIRED_COLUMNS:
            errors.append(
                f"{view_name}: columns {columns} != required {list(REQUIRED_COLUMNS)}"
            )

        exposed_raw = re.findall(r"\bexpose\s+([\w:*]+)\s*;", masked_view)
        exposed_names: list[str] = []
        unknown: list[str] = []
        for item in exposed_raw:
            if item.endswith("::*"):
                prefix = item[:-3].split("::")[-1]
                if prefix in pkg_names:
                    exposed_names.extend(vusages.keys())
                else:
                    unknown.append(item)
            else:
                leaf = item.split("::")[-1]
                if leaf in vusages:
                    exposed_names.append(leaf)
                else:
                    unknown.append(leaf)
        exposed_unique = list(dict.fromkeys(exposed_names))

        missing = sorted(set(vusages) - set(exposed_unique))
        if missing:
            errors.append(f"{view_name}: omits verification cases {missing}")
        if unknown:
            errors.append(
                f"{view_name}: exposes non-usage elements {sorted(set(unknown))}"
            )

        for case_name in exposed_unique:
            short_name, def_name, usage_body = vusages[case_name]
            if not short_name:
                errors.append(f"{view_name}/{case_name}: missing <'VC-...'> short name")

            lineage = _def_lineage(def_name, vdefs)
            attrs: dict[str, str] = {}
            for def_body in lineage:
                attrs.update(_extract_string_attributes(def_body))
            attrs.update(_extract_string_attributes(usage_body))

            for attr in REQUIRED_ATTRIBUTES:
                if not attrs.get(attr, "").strip():
                    errors.append(
                        f"{view_name}/{case_name}: missing or empty attribute '{attr}'"
                    )

            verified_targets: list[str] = []
            for block in [*lineage, usage_body]:
                verified_targets.extend(_extract_objective_verify_targets(block))

            unmapped = sorted(
                {
                    target.split("::")[-1]
                    for target in verified_targets
                    if target.split("::")[-1] not in requirement_short_names
                }
            )
            if unmapped:
                errors.append(
                    f"{view_name}/{case_name}: unresolvable verify target(s) in objective {unmapped}"
                )

            expected_ids = sorted(
                {
                    requirement_short_names[target.split("::")[-1]]
                    for target in verified_targets
                    if target.split("::")[-1] in requirement_short_names
                }
            )
            declared_raw = attrs.get("verifiedRequirement", "")
            declared_list = [
                part.strip() for part in declared_raw.split(",") if part.strip()
            ]
            if len(declared_list) != len(set(declared_list)):
                errors.append(
                    f"{view_name}/{case_name}: duplicate requirement IDs in verifiedRequirement {declared_list}"
                )
            elif not expected_ids:
                errors.append(
                    f"{view_name}/{case_name}: no resolvable verify target in objective"
                )
            elif sorted(declared_list) != expected_ids:
                errors.append(
                    f"{view_name}/{case_name}: verifiedRequirement {sorted(declared_list)} "
                    f"!= objective verify targets {expected_ids}"
                )

    return errors


def test_workflow_documents_the_seven_phase_10_table_columns() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    for token in (
        "`VerificationCaseDefinitionViewpoint` (DE4SDV)",
        "`TVD::TableView`",
        "`SysML::VerificationCaseUsage`",
        "`verifiedRequirement`",
        "`verificationMethod`",
        "`verificationScenarios`",
        "`verificationCriteria`",
        "`verificationStatus`",
    ):
        assert token in text, f"missing {token} in increment-workflow.md"


def test_all_live_verification_case_tables_match_schema_and_verify_targets() -> None:
    all_sysml = sorted(PACKAGES.rglob("*.sysml"))
    req_short_names = _requirement_short_names(
        [path.read_text(encoding="utf-8") for path in all_sysml]
    )
    all_errors: list[str] = []
    for path in all_sysml:
        source = path.read_text(encoding="utf-8")
        if "VerificationCaseDefinitionViewpoint" not in source:
            continue
        if path.name == "de4sdv_method_concerns_and_viewpoints.sysml":
            continue
        all_errors.extend(
            f"{path.relative_to(ROOT)}: {err}"
            for err in validate_verification_case_tables(source, req_short_names)
        )
    assert all_errors == [], "\n".join(all_errors)


SAMPLE_VALID_PACKAGE = """
package SampleVerificationEvidence {
  verification def SampleCaseDef {
    attribute verifiedRequirement : String = "REQ-SAMPLE-001";
    attribute verificationMethod : String = "test, analyze";
    attribute verificationScenarios : String = "SC-SAMPLE-001";
    attribute verificationCriteria : String = "Pass if delay <= 20 ms; fail if > 20 ms.";
    attribute verificationStatus : String = "Not started";
    objective sampleObj {
      verify reqSampleDelay;
    }
  }

  verification <'VC-SAMPLE-001'> sampleCase : SampleCaseDef {
    attribute :>> verificationStatus = "Passed (EVID-SAMPLE-001)";
  }

  view sampleVerificationCasesView : TVD::TableView {
    viewpoint vp : VerificationCaseDefinitionViewpoint {
      frame sampleConcern;
    }
    expose sampleCase;
    filter @ SysML::VerificationCaseUsage;
    attribute :>> includeReferenceElements = true;
    view ID :> columnViews { attribute :>> featureToRender = CT::declaredShortName; }
    view Case :> columnViews { attribute :>> featureToRender = CT::declaredName; }
    view Verifies :> columnViews { attribute :>> featureToRender = CT::attributeValue { attribute attributeName = "verifiedRequirement"; } }
    view Method :> columnViews { attribute :>> featureToRender = CT::attributeValue { attribute attributeName = "verificationMethod"; } }
    view Scenarios :> columnViews { attribute :>> featureToRender = CT::attributeValue { attribute attributeName = "verificationScenarios"; } }
    view Criteria :> columnViews { attribute :>> featureToRender = CT::attributeValue { attribute attributeName = "verificationCriteria"; } }
    view Status :> columnViews { attribute :>> featureToRender = CT::attributeValue { attribute attributeName = "verificationStatus"; } }
  }
}
"""


def test_validator_accepts_valid_phase_10_verification_case_table() -> None:
    errors = validate_verification_case_tables(
        SAMPLE_VALID_PACKAGE, {"reqSampleDelay": "REQ-SAMPLE-001"}
    )
    assert errors == []


def test_validator_rejects_drifted_verified_requirement_attribute() -> None:
    drifted = SAMPLE_VALID_PACKAGE.replace('"REQ-SAMPLE-001"', '"REQ-SAMPLE-999"')
    errors = validate_verification_case_tables(
        drifted, {"reqSampleDelay": "REQ-SAMPLE-001"}
    )
    assert any(
        "verifiedRequirement ['REQ-SAMPLE-999'] != objective verify targets ['REQ-SAMPLE-001']"
        in err
        for err in errors
    )


def test_validator_rejects_omitted_verification_case() -> None:
    extra_case = SAMPLE_VALID_PACKAGE.replace(
        "  view sampleVerificationCasesView",
        "  verification <'VC-SAMPLE-002'> omittedCase : SampleCaseDef {}\n\n  view sampleVerificationCasesView",
    )
    errors = validate_verification_case_tables(
        extra_case, {"reqSampleDelay": "REQ-SAMPLE-001"}
    )
    assert any("omits verification cases ['omittedCase']" in err for err in errors)


def test_validator_rejects_missing_column_or_attribute() -> None:
    missing_col = SAMPLE_VALID_PACKAGE.replace(
        '    view Status :> columnViews { attribute :>> featureToRender = CT::attributeValue { attribute attributeName = "verificationStatus"; } }\n',
        "",
    )
    errors = validate_verification_case_tables(
        missing_col, {"reqSampleDelay": "REQ-SAMPLE-001"}
    )
    assert any("columns" in err and "!= required" in err for err in errors)

    missing_attr = SAMPLE_VALID_PACKAGE.replace(
        '    attribute verificationCriteria : String = "Pass if delay <= 20 ms; fail if > 20 ms.";\n',
        "",
    )
    errors = validate_verification_case_tables(
        missing_attr, {"reqSampleDelay": "REQ-SAMPLE-001"}
    )
    assert any(
        "missing or empty attribute 'verificationCriteria'" in err for err in errors
    )


def test_validator_rejects_non_table_view_using_verification_table_viewpoint() -> None:
    non_table = SAMPLE_VALID_PACKAGE.replace(
        "view sampleVerificationCasesView : TVD::TableView",
        "view sampleVerificationCasesView",
    )
    errors = validate_verification_case_tables(
        non_table, {"reqSampleDelay": "REQ-SAMPLE-001"}
    )
    assert any("must be typed by TVD::TableView" in err for err in errors)


def test_validator_ignores_verify_words_in_prose_and_requires_real_objective() -> None:
    prose_mention = SAMPLE_VALID_PACKAGE.replace(
        "Pass if delay <= 20 ms; fail if > 20 ms.",
        "Pass if delay <= 20 ms without needing to verify reqOther.",
    )
    errors = validate_verification_case_tables(
        prose_mention,
        {"reqSampleDelay": "REQ-SAMPLE-001", "reqOther": "REQ-SAMPLE-002"},
    )
    assert errors == []

    no_objective_only_prose = SAMPLE_VALID_PACKAGE.replace(
        "Pass if delay <= 20 ms; fail if > 20 ms.",
        "Pass if delay <= 20 ms to verify reqSampleDelay.",
    ).replace(
        "    objective sampleObj {\n      verify reqSampleDelay;\n    }\n",
        "",
    )
    errors = validate_verification_case_tables(
        no_objective_only_prose, {"reqSampleDelay": "REQ-SAMPLE-001"}
    )
    assert any("no resolvable verify target in objective" in err for err in errors)


def test_validator_rejects_unresolvable_verify_and_duplicate_verified_ids() -> None:
    unmapped = SAMPLE_VALID_PACKAGE.replace(
        "      verify reqSampleDelay;",
        "      verify reqSampleDelay;\n      verify reqGhostUnmapped;",
    )
    errors = validate_verification_case_tables(
        unmapped, {"reqSampleDelay": "REQ-SAMPLE-001"}
    )
    assert any("unresolvable verify target(s)" in err and "reqGhostUnmapped" in err for err in errors)

    duplicate = SAMPLE_VALID_PACKAGE.replace(
        '"REQ-SAMPLE-001"', '"REQ-SAMPLE-001, REQ-SAMPLE-001"'
    )
    errors = validate_verification_case_tables(
        duplicate, {"reqSampleDelay": "REQ-SAMPLE-001"}
    )
    assert any("duplicate requirement IDs" in err for err in errors)


def test_validator_requires_ct_attribute_value_on_structured_columns() -> None:
    wrong_ct = SAMPLE_VALID_PACKAGE.replace(
        'featureToRender = CT::attributeValue { attribute attributeName = "verifiedRequirement"; }',
        'featureToRender = CT::declaredName { attribute attributeName = "verifiedRequirement"; }',
    )
    errors = validate_verification_case_tables(
        wrong_ct, {"reqSampleDelay": "REQ-SAMPLE-001"}
    )
    assert any("columns" in err and "!= required" in err for err in errors)


def test_validator_accepts_wildcard_expose_semicolon_usage_inheritance_and_special_strings() -> None:
    advanced = """
package AdvancedVerificationEvidence {
  abstract verification def BaseCaseDef {
    attribute verifiedRequirement : String = "REQ-ADV-001";
    attribute verificationMethod : String = "test";
    attribute verificationScenarios : String = "SC-ADV-001";
    attribute verificationCriteria : String = "Pass if status == \\"ready\\" and URL https://example.org/x } matches.";
    attribute verificationStatus : String = "Not started";
    objective baseObj {
      verify reqAdvOne;
    }
  }

  verification def ChildCaseDef :> BaseCaseDef {
    /* Inherits attributes and objective from BaseCaseDef. */
  }

  verification <'VC-ADV-001'> advCase : ChildCaseDef;

  view <'VW-ADV-1'> advVerificationCasesView : TVD::TableView {
    viewpoint vp : VerificationCaseDefinitionViewpoint {
      frame advConcern;
    }
    expose AdvancedVerificationEvidence::*;
    filter @ SysML::VerificationCaseUsage;
    attribute :>> includeReferenceElements = true;
    view ID :> columnViews { attribute :>> featureToRender = CT::declaredShortName; }
    view Case :> columnViews { attribute :>> featureToRender = CT::declaredName; }
    view Verifies :> columnViews { attribute :>> featureToRender = CT::attributeValue { attribute attributeName = "verifiedRequirement"; } }
    view Method :> columnViews { attribute :>> featureToRender = CT::attributeValue { attribute attributeName = "verificationMethod"; } }
    view Scenarios :> columnViews { attribute :>> featureToRender = CT::attributeValue { attribute attributeName = "verificationScenarios"; } }
    view Criteria :> columnViews { attribute :>> featureToRender = CT::attributeValue { attribute attributeName = "verificationCriteria"; } }
    view Status :> columnViews { attribute :>> featureToRender = CT::attributeValue { attribute attributeName = "verificationStatus"; } }
  }
}
"""
    errors = validate_verification_case_tables(advanced, {"reqAdvOne": "REQ-ADV-001"})
    assert errors == []
