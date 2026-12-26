"""Check external engineering closure records under rule 18, outside the semantic evaluator."""

from __future__ import annotations

import html
import re
from pathlib import Path

# These exact baseline / increment pairs predate the rule. Never infer an exemption
# from a date, a phase suffix or a claim that a record is historical.
_HISTORICAL = {
    "BL-DRIVING-001-P11": "INC-DRIVING-001",
    "BL-DRIVING-002-P11": "INC-DRIVING-002",
    "BL-EE-001-P11": "INC-EE-001",
    "BL-EE-002-P11": "INC-EE-002",
    "BL-MW-010-P12": "INC-MW-010",
    "BL-MW-011-P12": "INC-MW-011",
    "BL-ODD-001-P11": "INC-ODD-001",
}
_HEADING = "## Upward architecture review"
_REGISTER = ["Baseline ID", "ASELCM system", "Scope", "Version/tag", "Date", "Change reference", "Evidence"]
_COLUMNS = ["Scope", "Path", "Decision", "Rationale", "Stop reason"]
_ID = r"[A-Z0-9]+(?:-[A-Z0-9]+)*-[0-9]{3}[A-Z]?(?:-[A-Z0-9]+)*"
RECORD = re.compile(r"bl-[^/]*\.md", re.I)


def _cells(line: str) -> list[str]:
    if not line.startswith("|") or not line.endswith("|") or r"\|" in line:
        return []
    return [" ".join(cell.split()) for cell in line[1:-1].split("|")]


def _missing(value: str) -> bool:
    # Keep mathematical comparisons and multiplication in plain-text constraints.
    if re.search(r"(?<!\w)</?[A-Za-z][A-Za-z0-9-]*(?:\s+[\w:-]+=[^<>]*)?\s*/?>|\]\(|`|\*\*|~~", value):
        return True
    return not any(c.isalnum() for c in value) or bool(
        re.fullmatch(r"[\W_]*(?:tbd|todo|n/a|none)[\W_]*", value, re.I)
    )


def _review_errors(text: str) -> list[str]:
    lines = text.splitlines()
    if lines.count(_HEADING) != 1:
        return ["expected one upward architecture review section"]
    start = lines.index(_HEADING) + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("## ")), len(lines))
    table = "\n".join(line.rstrip() for line in lines[start:end]).strip("\n").splitlines()
    if len(table) < 3:
        return ["include the review table and at least one decision row"]
    if _cells(table[0]) != _COLUMNS or _cells(table[1]) != ["---"] * len(_COLUMNS):
        return ["expected review columns: " + " | ".join(_COLUMNS)]
    errors = []
    seen = set()
    for number, line in enumerate(table[2:], 1):
        cells = [" ".join(html.unescape(cell).split()) for cell in _cells(line)]
        if len(cells) != len(_COLUMNS):
            errors.append(f"decision row {number}: expected five cells")
            continue
        scope, path, decision, _, _ = cells
        levels = tuple(part.strip() for part in path.split(">"))
        # Identity fields are labels, not expressions. Do not compare formatted aliases.
        if any(re.search(r"[*\\]|(?<!\w)_|_(?!\w)", label) for label in (scope, *levels)):
            errors.append(f"decision row {number}: use unformatted scope and path labels")
        key = (scope, levels)
        if key in seen:
            errors.append(f"decision row {number}: duplicate scope and path")
        seen.add(key)
        for field, value in zip(_COLUMNS, cells, strict=True):
            if _missing(value):
                errors.append(f"decision row {number}: missing plain text for {field.lower()}")
        if any(_missing(level) for level in levels) or len(set(levels)) != len(levels):
            errors.append(f"decision row {number}: incomplete or repeated path level")
        if decision not in {"retain", "share", "coordinate"} and not re.fullmatch(rf"defer GAP-{_ID}", decision):
            errors.append(f"decision row {number}: use decision retain, share, coordinate or defer GAP-...")
    return errors


def _visible(text: str) -> str:
    """Exclude fenced examples and HTML comments from the controlled Markdown forms."""
    return re.sub(r"<!--.*?(?:-->|\Z)|^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?(?:^ {0,3}\1[ \t]*$|\Z)",
                  "", text, flags=re.MULTILINE | re.DOTALL)


def run_check_errors(root: Path) -> list[str]:
    cm = root / "configuration-management"
    register = cm / "baseline-register.md"
    records = cm / "baselines"
    if register.is_symlink() or not register.is_file() or records.is_symlink() or not records.is_dir():
        return ["missing engineering baseline register or records directory"]
    files = {path.name: path.read_text(encoding="utf-8") if not path.is_symlink() and path.is_file() else None
             for path in records.iterdir() if RECORD.fullmatch(path.name)}
    return check_records(register.read_text(encoding="utf-8"), files)


def check_records(register: str, records: dict[str, str | None]) -> list[str]:
    """Check one snapshot. A non-regular record has no text."""
    errors = []
    registered = set()
    # Read the controlled table, not a subset selected by plausible-looking IDs.
    lines = []
    production = False
    for line in _visible(register).splitlines():
        if re.match(r"^#{1,2}\s", line):
            production = bool(re.fullmatch(r"##\s+Production releases\s*", line))
        if not production:
            lines.append(line.rstrip())
    headers = [i for i, line in enumerate(lines) if _cells(line) == _REGISTER]
    if len(headers) != 1:
        return ["expected one engineering baseline table in baseline-register.md"]
    start = headers[0] + 2
    if start > len(lines) or _cells(lines[start - 1]) != ["---"] * len(_REGISTER):
        return ["invalid engineering baseline table separator"]
    end = next((i for i in range(start, len(lines)) if not lines[i]), len(lines))
    if end == start:
        errors.append("engineering baseline table has no records")
    for line in lines[:headers[0]] + lines[end:]:
        if "|" in line and "BL-" in line.upper():
            errors.append(f"engineering baseline outside the table: {line}")
    for line in lines[start:end]:
        cells = _cells(line)
        if len(cells) != len(_REGISTER) or not re.fullmatch(rf"BL-{_ID}", cells[0]):
            errors.append(f"invalid engineering baseline row: {line}")
            continue
        baseline = cells[0]
        filename = baseline.lower() + ".md"
        if filename in registered:
            errors.append(f"duplicate register row for {baseline}")
        registered.add(filename)
        match = re.match(rf"(INC-{_ID})\s", cells[2])
        if not match or f"[record](baselines/{filename})" not in cells[2]:
            errors.append(f"{baseline}: start scope with the increment and link [record](baselines/{filename})")
            continue
        increment = match[1]
        record = records.get(filename)
        if record is None:
            errors.append(f"{baseline}: missing regular record {filename}")
            continue
        text = _visible(record)
        for label, expected in (("Baseline ID", baseline), ("Increment", increment)):
            prefix = f"- **{label}:** "
            if [s for s in text.splitlines() if s.startswith(prefix)] != [f"{prefix}`{expected}`"]:
                errors.append(f"{filename}: expected one {label} {expected}")
        if baseline in _HISTORICAL:
            if _HISTORICAL[baseline] != increment:
                errors.append(f"{filename}: cannot reuse a historical baseline for {increment}")
        else:
            errors.extend(f"{filename}: {error}" for error in _review_errors(text))
    for filename in sorted(records.keys() - registered):
        errors.append(f"unregistered engineering baseline record: {filename}")
    return errors
