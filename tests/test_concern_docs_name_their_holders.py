"""Concern documentation names the parties that hold the concern.

Owner decision of 2026-11-02: a concern names as its stakeholders the parties
whose interest it states, and a need is held by those it serves. The doc of a
concern is what its framing view shows, so the doc names the same parties:

- every declared stakeholder member's role appears in the doc, and the doc
  names no known role that the concern does not declare;
- no doc gives the concern to unnamed "reviewers" (the role is the
  open-source reviewer, and the doc says so).

A concern without a doc shows no text that could name the wrong party, so it is
not checked; the count of documented concerns is pinned so that deleting a doc
cannot make the check pass.

Charters identify the remaining HMI and ODD packages. Discover the two driving
candidates and the shared visualization bench directly from their sources.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from driving_sources import assistance_sources, closed_loop_sources

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ROOT / "textual-notation-of-model" / "packages"

#: increment -> (file declaring the charter, charter name, test-id prefix, documented concerns at least)
CHARTERS = {
    "INC-HMI-001": ("features/hmi/hmi_display_framing.sysml",
                    "hmiDisplayCharter", "HMI001", 12),
    "INC-ODD-001": ("features/odd/odd_monitoring_framing.sysml",
                    "oddMonitoringCharter", "ODD001", 22),
}

#: kernel stakeholder role -> the words a doc uses for it (singular; plurals contain it)
ROLE_WORDS = {
    "SystemsEngineer": "systems engineer",
    "SystemArchitect": "system architect",
    "SoftwareDeveloper": "software developer",
    "HardwareDeveloper": "hardware developer",
    "Maintainer": "maintainer",
    "VerificationEngineer": "verification engineer",
    "SafetyExpert": "safety expert",
    "SecurityExpert": "security expert",
    "ComplianceEngineer": "compliance engineer",
    "ProductLineEngineer": "product-line engineer",
    "OpenSourceReviewer": "open-source reviewer",
    "VehicleOccupant": "occupant",
    "RoadUser": "road user",
    "Supplier": "supplier",
    "ProjectManager": "project manager",
}

GENERIC_REVIEWERS = re.compile(r"(?<!open-source )\breviewers?\b", re.IGNORECASE)
STAKEHOLDER = re.compile(r"\bstakeholder\s+\w+\s*:\s*([\w:]+)\s*;")
CONCERN_WITH_BODY = re.compile(r"\bconcern\s+(\w+)\s*:\s*[\w:]+\s*\{")
CONCERN_WITHOUT_BODY = re.compile(r"\bconcern\s+(\w+)\s*:\s*[\w:]+\s*;")
DOC = re.compile(r"\bdoc\s*/\*(.*?)\*/", re.DOTALL)


def _body(text: str, open_brace: int) -> str:
    depth, index = 1, open_brace + 1
    while depth and index < len(text):
        depth += {"{": 1, "}": -1}.get(text[index], 0)
        index += 1
    assert depth == 0, "unbalanced braces"
    return text[open_brace + 1:index - 1]


def _package_files() -> dict[str, Path]:
    files: dict[str, list[Path]] = {}
    for path in PACKAGES.rglob("*.sysml"):
        for name in re.findall(r"^\s*(?:public\s+|private\s+)?package\s+(\w+)\s*\{", path.read_text(encoding="utf-8"),
                               re.MULTILINE):
            files.setdefault(name, []).append(path)
    return {name: paths[0] for name, paths in files.items() if len(paths) == 1}


def _expected_artifacts(charter_file: str, charter: str) -> list[str]:
    text = (PACKAGES / charter_file).read_text(encoding="utf-8")
    declaration = re.search(rf"\b{charter}\b[^;{{]*\{{", text)
    assert declaration, f"charter {charter} not found in {charter_file}"
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", _body(text, declaration.end() - 1), re.DOTALL)
    assert artifacts, f"charter {charter} lists no expectedArtifacts"
    return re.findall(r'"(\w+)"', artifacts.group(1))


def _doc_text(raw: str) -> str:
    return " ".join(line.strip().lstrip("*").strip() for line in raw.splitlines()).strip()


def _sources():
    package_files = _package_files()
    for increment, (charter_file, charter, _prefix, _least) in CHARTERS.items():
        for package in _expected_artifacts(charter_file, charter):
            yield increment, package_files[package]
    for path in closed_loop_sources():
        yield "ClosedLoop", path
    for path in assistance_sources():
        yield "Assistance", path
    folder = PACKAGES / "shared-assets/verification"
    for path in sorted(folder.glob("aebs_visualization_*.sysml")):
        yield "AEBSVisualization", path


def _concerns() -> list[tuple[str, str, Path, list[str], str | None]]:
    found = []
    for scope, path in _sources():
        text = path.read_text(encoding="utf-8")
        for match in CONCERN_WITH_BODY.finditer(text):
            body = _body(text, match.end() - 1)
            holders = [role.split("::")[-1] for role in STAKEHOLDER.findall(body)]
            doc = DOC.search(body)
            found.append((scope, match.group(1), path, holders, _doc_text(doc.group(1)) if doc else None))
    return found


CONCERNS = _concerns()
DOCUMENTED = [concern for concern in CONCERNS if concern[4]]


def test_every_charter_package_resolves_to_one_file():
    package_files = _package_files()
    for increment, (charter_file, charter, _prefix, _least) in CHARTERS.items():
        artifacts = _expected_artifacts(charter_file, charter)
        assert artifacts, increment
        missing = [package for package in artifacts if package not in package_files]
        assert not missing, f"{increment}: packages declared in no single file: {missing}"


PREFIXES = {key: entry[2] for key, entry in CHARTERS.items()} | {
    "AEBSVisualization": "AEBS010", "ClosedLoop": "DRIVING001", "Assistance": "DRIVING002",
}


def test_every_scope_keeps_its_documented_concerns():
    minimum = {key: entry[3] for key, entry in CHARTERS.items()} | {
        "AEBSVisualization": 7, "ClosedLoop": 12, "Assistance": 7,
    }
    for scope, least in minimum.items():
        names = [name for key, name, *_rest in DOCUMENTED if key == scope]
        assert len(names) >= least, f"{scope}: {len(names)} documented concerns, expected at least {least}"


def test_every_concern_usage_has_a_body():
    for scope, path in _sources():
        text = path.read_text(encoding="utf-8")
        assert not CONCERN_WITHOUT_BODY.findall(text), f"{scope}: a concern usage without holders or doc"


@pytest.mark.parametrize(
    "increment,name,path,holders,doc",
    DOCUMENTED,
    ids=[f"{PREFIXES[inc]}__{name}" for inc, name, *_rest in DOCUMENTED],
)
def test_the_concern_doc_names_its_holders(increment, name, path, holders, doc):
    where = f"{increment} {name} ({path.relative_to(ROOT)})"
    assert holders, f"{where}: no stakeholder member"
    unknown = [role for role in holders if role not in ROLE_WORDS]
    assert not unknown, f"{where}: add the words for {unknown} to ROLE_WORDS"
    unnamed = [role for role in holders if ROLE_WORDS[role] not in doc.lower()]
    assert not unnamed, f"{where}: the doc does not name {unnamed}: {doc[:120]}"
    undeclared = [role for role, words in ROLE_WORDS.items() if role not in holders and words in doc.lower()]
    assert not undeclared, f"{where}: the doc names {undeclared}, which the concern does not declare: " \
                           "declare the stakeholder or reword the doc"
    generic = GENERIC_REVIEWERS.search(doc)
    assert not generic, f"{where}: the doc gives the concern to unnamed reviewers: {doc[:120]}"
