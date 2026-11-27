"""Tests of the repositories that build.gradle.kts declares.

Robolectric 4.18.1 needs two modules that only Google's Maven repository publishes: androidx.test:monitor and
androidx.test.espresso:espresso-idling-resource. The build declares that repository in an exclusiveContent block
with exactly these two modules, so it serves nothing else and these two come from nowhere else. Everything else
comes from Maven Central. These tests read the build file as text; they need no Gradle.
"""

from __future__ import annotations

import re
from pathlib import Path

BUILD = Path(__file__).resolve().parent.parent / "build.gradle.kts"
GOOGLE_MODULES = {("androidx.test", "monitor"), ("androidx.test.espresso", "espresso-idling-resource")}


def _code() -> str:
    """The build file without its line comments."""
    assert BUILD.is_file(), f"the build file is missing: {BUILD}"
    return "\n".join(re.sub(r"//.*$", "", line) for line in BUILD.read_text(encoding="utf-8").splitlines())


def _blocks(code: str, name: str) -> list[str]:
    """The bodies of every `<name> { ... }` block of the code, braces matched."""
    bodies = []
    for match in re.finditer(r"\b" + re.escape(name) + r"\s*\{", code):
        depth, start = 1, match.end()
        for i in range(start, len(code)):
            depth += {"{": 1, "}": -1}.get(code[i], 0)
            if depth == 0:
                bodies.append(code[start:i])
                break
        else:
            raise AssertionError(f"unbalanced braces after {name!r} in {BUILD.name}")
    return bodies


def _statements(body: str) -> list[str]:
    return [s.strip() for s in re.split(r"[\n;]", body) if s.strip()]


def _repositories() -> str:
    blocks = _blocks(_code(), "repositories")
    assert len(blocks) == 1, f"expected one repositories block, found {len(blocks)}"
    return blocks[0]


def test_google_repository_is_exclusive_to_robolectrics_two_androidx_modules() -> None:
    exclusive = _blocks(_repositories(), "exclusiveContent")
    assert len(exclusive) == 1, f"expected one exclusiveContent block in repositories, found {len(exclusive)}"
    for_repository = _blocks(exclusive[0], "forRepository")
    assert [_statements(b) for b in for_repository] == [["google()"]], (
        f"the exclusiveContent block's forRepository must be google() alone: {for_repository}")
    filters = _blocks(exclusive[0], "filter")
    assert len(filters) == 1, f"expected one filter block in exclusiveContent, found {len(filters)}"
    statements = _statements(filters[0])
    modules = [re.fullmatch(r'includeModule\("([^"]+)",\s*"([^"]+)"\)', s) for s in statements]
    assert all(modules), f"the filter may hold includeModule entries only: {statements}"
    found = [m.groups() for m in modules]
    assert len(found) == len(set(found)) and set(found) == GOOGLE_MODULES, (
        f"the filter must hold exactly {sorted(GOOGLE_MODULES)}, found {found}")


def test_google_repository_is_declared_only_inside_exclusive_content() -> None:
    repositories = _repositories()
    exclusive = _blocks(repositories, "exclusiveContent")
    outside = repositories
    for body in exclusive:
        outside = outside.replace(body, "")
    assert "google" not in outside, f"Google's repository is declared outside exclusiveContent:\n{outside.strip()}"
    assert _code().count("google(") == 1, "google() must be declared once, in the exclusiveContent block"


def test_maven_central_serves_everything_else() -> None:
    repositories = _repositories()
    outside = repositories
    for body in _blocks(repositories, "exclusiveContent"):
        outside = outside.replace(body, "")
    statements = _statements(re.sub(r"\bexclusiveContent\s*\{\s*\}", "", outside))
    assert statements == ["mavenCentral()"], f"the other repositories must be Maven Central alone: {statements}"
