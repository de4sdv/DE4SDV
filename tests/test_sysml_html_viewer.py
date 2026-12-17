"""Tests for the DE4SDV static HTML model viewer (tools/sysml_html_viewer).

Uses a synthetic hand-authored fixture under
``tests/fixtures/sysml_viewer_model`` — original test data, not a copy of any
real model file.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURE = REPO_ROOT / "tests" / "fixtures" / "sysml_viewer_model"

sys.path.insert(0, str(REPO_ROOT))
from tools.sysml_html_viewer.generate import generate  # noqa: E402
from tools.sysml_html_viewer.model_parse import (  # noqa: E402
    artifact_filename,
    build_member_index,
    build_tree,
    load_model,
    parse_file,
)
from tools.sysml_html_viewer import svg_info  # noqa: E402

# scripts/generate_view_index.py must stay in agreement with the viewer's
# view parsing; the parity test imports it directly.
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import generate_view_index  # noqa: E402


@pytest.fixture()
def model_files():
    return load_model(FIXTURE, ["textual-notation-of-model/packages"])


@pytest.fixture()
def fixture_sysml():
    return FIXTURE / "textual-notation-of-model/packages/features/fixture/fixture_feature.sysml"


def test_load_model_leaves_out_the_fixtures_of_a_model_root(tmp_path):
    """The synthetic fixtures under a model root's fixtures/ (the invalid
    configuration and the parity probes) are no model files of the viewer, as they
    are none of the export; a model area named in the singular stays a model area."""
    root = "model-based-product-line-engineering/feature-configurations"
    for index, relative in enumerate(("member.sysml", "fixtures/invalid.sysml",
                                      "fixtures/parity-probes/probe.sysml", "fixture/area.sysml")):
        path = tmp_path / root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"package P{index} {{\n}}\n", encoding="utf-8")
    assert [model.rel_path for model in load_model(tmp_path, [root])] == [
        f"{root}/fixture/area.sysml", f"{root}/member.sysml"]


def test_parse_members(fixture_sysml):
    mf = parse_file(fixture_sysml, FIXTURE)
    kinds = {m.kind for m in mf.members}
    assert {"package", "part def", "part", "requirement", "concern", "view"} <= kinds
    names = {m.name for m in mf.members}
    assert "FixtureSystem" in names
    assert "fixtureSystem" in names
    assert "'quoted part'" in names
    assert "FixtureAbstractPart" in names
    # `exhibit state X {` indexes the exhibited usage under its real name
    assert "fixtureLifecycle" in names
    assert {m.kind for m in mf.members if m.name == "fixtureLifecycle"} == {"state"}
    assert "fixtureIdle" in names


def test_member_doc_attachment(fixture_sysml):
    mf = parse_file(fixture_sysml, FIXTURE)
    by_name = {m.name: m for m in mf.members}
    sys = by_name["FixtureSystem"]
    assert sys.doc.startswith("A synthetic system part definition")
    assert by_name["fixtureRequirement"].doc.startswith("Synthetic requirement")
    # nested ports are children of the part def
    assert {c.name for c in sys.children} == {"signalIn", "signalOut", "signalBridge"}
    # view doc comes through the member declaration
    view_member = by_name["fixtureStructureView"]
    assert view_member.doc.startswith("Synthetic structure view")


def test_doc_attachment_no_leak_and_star_stripping(fixture_sysml):
    """Regression: a doc nested inside `require constraint` must not leak
    onto the next member, and block-comment ` * ` markers are stripped."""
    mf = parse_file(fixture_sysml, FIXTURE)
    by_name = {m.name: m for m in mf.members}
    # the constraint doc belongs to the constraint, not the concern
    assert by_name["fixtureAdjacentConcern"].doc == ""
    # the next concern keeps its own real doc, clean of comment markers
    assert by_name["fixtureTargetConcern"].doc == (
        "The real doc of the target concern, with a\nsecond line."
    )


def test_doc_block_owner_exclusive(fixture_sysml):
    """Regression: a doc sitting right after a member's opening brace belongs
    to THAT member exclusively. Rule (a) ('doc immediately before a
    declaration') must not hand the same doc to the member that follows it —
    `part def X { doc ... }` followed by `part a ...` must give the doc to X
    only. The old code copied it onto the first nested member too."""
    mf = parse_file(fixture_sysml, FIXTURE)
    by_name = {m.name: m for m in mf.members}
    assert by_name["FixtureSystem"].doc.startswith("A synthetic system part")
    # the first port inside the block did NOT steal the block-owner's doc
    assert by_name["signalIn"].doc == ""
    assert by_name["signalOut"].doc == ""


def test_view_parsing(fixture_sysml):
    mf = parse_file(fixture_sysml, FIXTURE)
    views = {v.name: v for v in mf.views}
    assert set(views) == {"fixtureStructureView", "fixtureMatrixView"}
    sv = views["fixtureStructureView"]
    assert sv.viewpoint == "selectedFixtureViewpoint"
    assert sv.viewpoint_type == "FixtureViewpoint"
    assert sv.concern == "fixtureStructureConcern"
    assert sv.exposes == ["FixtureSystem"]
    assert sv.render == "asTreeDiagram"
    mv = views["fixtureMatrixView"]
    assert mv.view_type == "MVD::MatrixView"
    assert artifact_filename(mv.name, mv.view_type) == "diagram-matrix-fixtureMatrixView.svg"
    assert artifact_filename(sv.name, sv.view_type) == "diagram-fixtureStructureView.svg"


def test_view_parity_with_generate_view_index(fixture_sysml):
    """The viewer's view inventory must agree with scripts/generate_view_index."""
    mf = parse_file(fixture_sysml, FIXTURE)
    folder = fixture_sysml.parent
    collected = generate_view_index.collect_views(folder)
    assert len(collected) == 1
    _, index_views = collected[0]
    index_by_name = {v.name: v for v in index_views}
    assert set(index_by_name) == {v.name for v in mf.views}
    for v in mf.views:
        iv = index_by_name[v.name]
        assert iv.viewpoint == v.viewpoint
        assert iv.viewpoint_type == v.viewpoint_type
        assert iv.concern == v.concern
        assert iv.exposes == v.exposes
        assert iv.render == v.render
        assert iv.view_type == v.view_type


def test_build_tree(model_files):
    tree = build_tree(model_files)
    dirs = [c.label for c in tree.children]
    assert dirs == ["textual-notation-of-model"]
    packages = tree.children[0].children[0]
    assert packages.label == "packages"
    features = packages.children[0]
    assert features.label == "features"
    fixture = features.children[0]
    assert fixture.label == "fixture"
    file_node = fixture.children[0]
    assert file_node.label == "fixture_feature.sysml"
    child_kinds = {c.kind for c in file_node.children}
    assert "view" in child_kinds
    view_labels = {c.label for c in file_node.children if c.kind == "view"}
    assert view_labels == {"fixtureStructureView", "fixtureMatrixView"}
    # every declared member is listed (any nesting depth), packages are not
    member_labels = {c.label for c in file_node.children if c.kind != "view"}
    assert "fixtureSystem" in member_labels
    assert "signalIn" in member_labels  # port nested inside a part def
    assert "signalOut" in member_labels
    assert "RootLevelPart" in member_labels
    assert "FixtureRoot" not in member_labels  # packages are containers
    assert "Features" not in member_labels
    # the kind of every element is written out next to its name
    member_meta = {c.label: c.meta for c in file_node.children if c.kind != "view"}
    assert member_meta["fixtureSystem"] == "part"
    assert member_meta["signalIn"] == "port"
    assert member_meta["RootLevelPart"] == "part def"
    assert member_meta["fixtureRequirement"] == "requirement"
    view_meta = {c.label: c.meta for c in file_node.children if c.kind == "view"}
    assert view_meta["fixtureStructureView"].startswith("view · asTreeDiagram")


# --- hover enrichment -------------------------------------------------------


def test_extract_text_labels():
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg">'
        "<text x='1'>FixtureSystem</text>"
        "<text><tspan>fixtureSystem</tspan> : <tspan>FixtureSystem</tspan></text>"
        "<text>parts</text>"
        "<text>«part def»</text>"
        "<text>FixtureSystem :&gt; FixtureSuperType</text>"
        "<text>expose FixtureSystem::signalIn</text>"
        "</svg>"
    )
    labels = svg_info.extract_text_labels(svg)
    assert labels == [
        "FixtureSystem",
        "fixtureSystem : FixtureSystem",
        "parts",
        "«part def»",
        "FixtureSystem :> FixtureSuperType",
        "expose FixtureSystem::signalIn",
    ]


def test_resolve_labels(model_files, fixture_sysml):
    index = build_member_index(model_files)
    labels = [
        "FixtureSystem",
        "fixtureSystem : FixtureSystem",
        "parts",
        "«part def»",
        # specializer suffix (extract_text_labels unescapes the &gt; form)
        "FixtureSystem :> FixtureSuperType",
        # qualified path resolves by root name
        "expose FixtureSystem::signalIn",
        "expose FixtureSystem::'quoted part'",
        # redefines marker, dotted deployment path
        "^fixtureSystem.signalIn",
        # relationship / stakeholder usages
        "fixtureDependency",
        "fixtureStakeholder",
        # package name in an expose
        "expose FixtureRoot::*",
        # exhibited usage: plain label and plural-usage label
        "fixtureLifecycle",
        "states fixtureLifecycle",
        # stereotype/layout headers stay inert
        "exhibit states",
    ]
    resolved = svg_info.resolve_labels(
        labels,
        index,
        view_file=fixture_sysml.relative_to(FIXTURE).as_posix(),
        view_folder="textual-notation-of-model/packages/features/fixture",
    )
    by_label = {r.label: r for r in resolved}
    assert by_label["FixtureSystem"].kind == "part def"
    assert by_label["FixtureSystem"].doc.startswith("A synthetic system part")
    assert by_label["fixtureSystem : FixtureSystem"].kind == "part"
    assert by_label["fixtureSystem : FixtureSystem"].name == "fixtureSystem"
    # specializer resolves to the part def
    assert by_label["FixtureSystem :> FixtureSuperType"].name == "FixtureSystem"
    # qualified expose resolves by its member (most specific), not the root
    assert by_label["expose FixtureSystem::signalIn"].name == "signalIn"
    assert by_label["expose FixtureSystem::'quoted part'"].name == "'quoted part'"
    # redefines marker stripped; dotted path resolves by first segment
    assert by_label["^fixtureSystem.signalIn"].name == "fixtureSystem"
    assert by_label["^fixtureSystem.signalIn"].kind == "part"
    # relationship and stakeholder usages resolve
    assert by_label["fixtureDependency"].kind == "dependency"
    assert by_label["fixtureStakeholder"].kind == "stakeholder"
    # package exposes resolve to the package
    assert by_label["expose FixtureRoot::*"].kind == "package"
    assert by_label["expose FixtureRoot::*"].name == "FixtureRoot"
    # exhibited usage resolves under its real name (kind state)
    assert by_label["fixtureLifecycle"].kind == "state"
    assert by_label["states fixtureLifecycle"].name == "fixtureLifecycle"
    # the 'exhibit states' header label stays inert
    assert "exhibit states" not in by_label
    # layout text without a model match resolves to nothing
    assert "parts" not in by_label
    assert "«part def»" not in by_label


def test_typed_usage_doc_fallback(model_files, fixture_sysml):
    """A usage label (`name : Type`) whose resolved declaration carries no
    doc of its own shows the doc of its TYPE definition — the documentation
    a reader actually wants when hovering a part usage. The usage still
    links to its own declaration; only the doc text falls back."""
    index = build_member_index(model_files)
    resolved = svg_info.resolve_labels(
        ["boxPart : FixtureBoxType", "fixtureSystem : FixtureSystem"],
        index,
        view_file=fixture_sysml.relative_to(FIXTURE).as_posix(),
        view_folder="textual-notation-of-model/packages/features/fixture",
    )
    by_label = {r.label: r for r in resolved}
    # `part boxPart : FixtureBoxType` has no own doc; `part def
    # FixtureBoxType;` has none either -> no doc, no invention
    assert by_label["boxPart : FixtureBoxType"].name == "boxPart"
    assert by_label["boxPart : FixtureBoxType"].doc == ""
    # the usage WITH a documented type shows the type's doc
    assert by_label["fixtureSystem : FixtureSystem"].name == "fixtureSystem"
    assert by_label["fixtureSystem : FixtureSystem"].doc.startswith(
        "A synthetic system part"
    )
    # the usage still resolves (and links) to its own declaration, not the def
    assert by_label["fixtureSystem : FixtureSystem"].kind == "part"


def test_declared_type_captured(fixture_sysml):
    """Usage typings are captured at parse time (`part x : T;` -> "T") so the
    typed-doc fallback can fire from the resolved declaration itself, not
    only from labels that print `name : Type`."""
    mf = parse_file(fixture_sysml, FIXTURE)
    by_name = {m.name: m for m in mf.members}
    assert by_name["fixtureSystem"].type_name == "FixtureSystem"
    assert by_name["boxPart"].type_name == "FixtureBoxType"
    assert by_name["importedPart"].type_name == "FixtureSharedType"
    # definitions and untyped usages carry no typing
    assert by_name["FixtureSystem"].kind == "part def"
    assert by_name["FixtureSystem"].type_name == ""
    # a specialization is not a typing
    assert by_name["FixtureAbstractPart"].type_name == ""


def test_bare_label_typed_doc_fallback(model_files, fixture_sysml):
    """Matrix diagrams print BARE usage names (no `: Type` suffix). An
    undocumented usage resolved from such a label still shows its type
    definition's doc via ElementRef.type_name."""
    mf = parse_file(fixture_sysml, FIXTURE)
    index = build_member_index(model_files)
    resolved = svg_info.resolve_labels(
        ["fixtureSystem"],
        index,
        view_file=fixture_sysml.relative_to(FIXTURE).as_posix(),
        view_folder="textual-notation-of-model/packages/features/fixture",
    )
    assert len(resolved) == 1
    li = resolved[0]
    assert li.name == "fixtureSystem"
    assert li.kind == "part"
    # the usage has no doc; the fallback surfaces the def's doc
    assert li.doc.startswith("A synthetic system part")


def test_revision_picker_in_pages(tmp_path):
    """Every page carries the revision picker; the option hrefs are relative
    to that page and always resolve (they are crawled by the link test)."""
    out = tmp_path / "site"
    generate(FIXTURE, out, ["textual-notation-of-model/packages"])
    index = (out / "index.html").read_text(encoding="utf-8")
    assert 'id="refPicker"' in index
    # single build -> one selected option labeled working tree
    assert re.search(r'<option value="index\.html" selected>working tree</option>', index)
    file_page = (
        out
        / "pages"
        / "textual-notation-of-model/packages/features/fixture/fixture_feature.sysml.html"
    )
    html = file_page.read_text(encoding="utf-8")
    # the same picker, with a value that walks back up to the site root
    assert re.search(r'<option value="(\.\./)+index\.html" selected>working tree</option>', html)


def test_help_page_fallback_when_guide_missing(tmp_path):
    """help.html is always emitted; without docs/guides/model-viewer.md it
    carries the explicit fallback note, and the header Help link resolves."""
    out = tmp_path / "site"
    generate(FIXTURE, out, ["textual-notation-of-model/packages"])
    help_page = out / "help.html"
    assert help_page.is_file()
    html = help_page.read_text(encoding="utf-8")
    assert "DE4SDV Model Viewer — Help" in html
    assert "No help content found" in html
    assert 'class="help-back" href="index.html"' in html
    index = (out / "index.html").read_text(encoding="utf-8")
    assert '<a class="site-nav-link" href="help.html">Help</a>' in index
    # the elements page is always emitted too, with its own fallback
    elements_page = out / "elements.html"
    assert elements_page.is_file()
    elements_html = elements_page.read_text(encoding="utf-8")
    assert "DE4SDV Model Viewer — Model Elements" in elements_html
    assert "No element guide found" in elements_html
    assert '<a class="site-nav-link" href="elements.html">Elements</a>' in index


def test_help_page_renders_guide_markdown(tmp_path):
    """A repo docs/guides/model-viewer.md renders deterministically into
    help.html: headings, fenced code, lists, inline code, and links."""
    repo = _make_fixture_repo(tmp_path)
    guide = repo / "docs" / "guides" / "model-viewer.md"
    guide.parent.mkdir(parents=True)
    guide.write_text(
        "# Viewer help\n\n"
        "Some **bold** prose with `inline code` and a [link](https://example.com).\n\n"
        "- first item\n"
        "- second item\n\n"
        "```bash\npython -m tools.sysml_html_viewer.serve --repo . --port 8787\n```\n",
        encoding="utf-8",
    )
    out = tmp_path / "site"
    generate(repo, out, ["textual-notation-of-model/packages"])
    html = (out / "help.html").read_text(encoding="utf-8")
    assert '<h1 id="viewer-help">Viewer help</h1>' in html
    assert "<strong>bold</strong>" in html
    assert "<code>inline code</code>" in html
    assert 'href="https://example.com"' in html
    assert "<ul><li>first item</li><li>second item</li></ul>" in html
    assert "python -m tools.sysml_html_viewer.serve" in html
    assert "No help content found" not in html
    # deterministic: a second build produces identical bytes
    out2 = tmp_path / "site2"
    generate(repo, out2, ["textual-notation-of-model/packages"])
    assert (out2 / "help.html").read_bytes() == (out / "help.html").read_bytes()


def test_elements_page_renders_guide_markdown(tmp_path):
    """A repo docs/guides/sysml-elements.md renders deterministically into
    elements.html with the same markdown subset as the help page: headings
    with anchor ids, fenced code, lists, tables, italics, relative links
    resolved to GitHub, blockquotes, and thematic breaks."""
    repo = _make_fixture_repo(tmp_path)
    guide = repo / "docs" / "guides" / "sysml-elements.md"
    guide.parent.mkdir(parents=True)
    guide.write_text(
        "# Model elements\n\n"
        "Some **bold** and *italic* prose with `inline code` and a "
        "[link](https://example.com) plus a [repo doc](../../methodologies/x.md).\n\n"
        "- first item\n"
        "- second item\n\n"
        "> A quoted note with **bold**.\n\n"
        "---\n\n"
        "| Kind | Used for |\n"
        "|---|---|\n"
        "| `part def` | structure |\n"
        "| `dependency` | trace links |\n",
        encoding="utf-8",
    )
    out = tmp_path / "site"
    generate(repo, out, ["textual-notation-of-model/packages"])
    html = (out / "elements.html").read_text(encoding="utf-8")
    assert '<h1 id="model-elements">Model elements</h1>' in html
    assert "<strong>bold</strong>" in html
    assert "<em>italic</em>" in html
    assert "<code>inline code</code>" in html
    assert 'href="https://example.com"' in html
    assert (
        'href="https://github.com/de4sdv/DE4SDV/blob/main/methodologies/x.md"'
        in html
    )
    assert "<ul><li>first item</li><li>second item</li></ul>" in html
    assert "<blockquote><p>A quoted note with <strong>bold</strong>.</p></blockquote>" in html
    assert "<hr>" in html
    assert "<table><thead><tr><th>Kind</th><th>Used for</th></tr></thead><tbody>" in html
    assert ('<td data-label="Kind"><code>part def</code></td>'
            '<td data-label="Used for">structure</td>') in html
    assert ('<td data-label="Kind"><code>dependency</code></td>'
            '<td data-label="Used for">trace links</td>') in html
    assert "No element guide found" not in html
    index = (out / "index.html").read_text(encoding="utf-8")
    assert '<a class="site-nav-link" href="elements.html">Elements</a>' in index
    # deterministic: a second build produces identical bytes
    out2 = tmp_path / "site2"
    generate(repo, out2, ["textual-notation-of-model/packages"])
    assert (out2 / "elements.html").read_bytes() == (out / "elements.html").read_bytes()


def test_guide_markdown_lists_end_and_keep_their_own_type():
    """A list ends at a blank line or at other content and leaves no empty
    list behind. Each list has the type of its own items: a numbered list
    after a bullet list is an <ol>, a bullet list after it is a <ul>."""
    from tools.sysml_html_viewer.generate import _render_help_md

    assert _render_help_md(
        "- first\n"
        "- second\n"
        "\n"
        "Some prose.\n"
        "\n"
        "1. one\n"
        "2. two\n"
        "\n"
        "## Heading\n"
        "\n"
        "- after\n"
    ).split("\n") == [
        "<ul><li>first</li><li>second</li></ul>",
        "<p>Some prose.</p>",
        "<ol><li>one</li><li>two</li></ol>",
        '<h2 id="heading">Heading</h2>',
        "<ul><li>after</li></ul>",
    ]


def test_guide_markdown_list_item_continues_on_its_next_lines():
    """The lines after a list item that start no other block are part of
    that item, as in CommonMark. An item that wraps over several lines
    stays one item; its text is not split off into a paragraph."""
    from tools.sysml_html_viewer.generate import _render_help_md

    assert _render_help_md(
        "- **Model** answers about one\n"
        "  model element.\n"
        "- **Repository** answers about\n"
        "  the repository.\n"
        "\n"
        "1. First step,\n"
        "   on two lines.\n"
        "2. Second step.\n"
        "\n"
        "After the lists.\n"
    ).split("\n") == [
        "<ul><li><strong>Model</strong> answers about one model element.</li>"
        "<li><strong>Repository</strong> answers about the repository.</li></ul>",
        "<ol><li>First step, on two lines.</li><li>Second step.</li></ol>",
        "<p>After the lists.</p>",
    ]


def test_guide_table_cells_carry_the_name_of_their_column():
    """Each body cell of a guide table has the text of its column header in
    data-label, without markdown and escaped for the attribute. On a phone
    the rows stack, and each cell shows that name above its text. A cell
    without a header (a row longer than the header) has no data-label."""
    from tools.sysml_html_viewer.generate import _render_help_md

    html = _render_help_md(
        "| **Kind** | Used `for` | [Example](x.md) | A \"quoted\" <name> |\n"
        "|---|---|---|---|\n"
        "| `part def` | structure | `PartA` | q | extra |\n"
    )
    assert html == (
        "<table><thead><tr><th><strong>Kind</strong></th><th>Used <code>for</code></th>"
        '<th><a href="x.md" rel="noopener">Example</a></th>'
        "<th>A &quot;quoted&quot; &lt;name&gt;</th></tr></thead><tbody><tr>"
        '<td data-label="Kind"><code>part def</code></td>'
        '<td data-label="Used for">structure</td>'
        '<td data-label="Example"><code>PartA</code></td>'
        '<td data-label="A &quot;quoted&quot; &lt;name&gt;">q</td>'
        "<td>extra</td></tr></tbody></table>"
    )
    css = (REPO_ROOT / "tools/sysml_html_viewer/carbon.css").read_text(encoding="utf-8")
    assert "td[data-label]::before { content: attr(data-label);" in css


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True
    )


def _make_fixture_repo(tmp_path: Path) -> Path:
    """A real (tiny) git repository containing the viewer fixture tree."""
    repo = tmp_path / "repo"
    repo.mkdir()
    shutil.copytree(FIXTURE, repo, dirs_exist_ok=True)
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "add", "-A")
    _git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.com",
         "commit", "-q", "-m", "init")
    return repo


def test_generate_with_git_refs(tmp_path):
    """--refs builds a complete sub-site per revision from git itself; the
    picker switches between the working tree and each ref."""
    repo = _make_fixture_repo(tmp_path)
    # a feature branch with an extra model file
    extra = (
        repo
        / "textual-notation-of-model/packages/features/fixture/extra_feature.sysml"
    )
    _git(repo, "checkout", "-q", "-b", "feature")
    extra.write_text(
        "package FixtureExtraPackage {\n  part def ExtraPart;\n}\n",
        encoding="utf-8",
    )
    _git(repo, "add", "-A")
    _git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.com",
         "commit", "-q", "-m", "add extra feature")
    _git(repo, "checkout", "-q", "main")

    out = tmp_path / "site"
    rc = generate(repo, out, ["textual-notation-of-model/packages"], refs="feature")
    assert rc == 0

    # working-tree site (branch main) has no extra file
    index = (out / "index.html").read_text(encoding="utf-8")
    assert "extra_feature.sysml" not in index
    assert re.search(r'<option value="index\.html" selected>working tree · main</option>', index)
    assert re.search(r'<option value="refs/feature/index\.html">feature</option>', index)
    # main is current, so the picker lists no disabled entries and no
    # static-serving note (no buildable revision is missing)
    assert "not built" not in index
    assert "served statically" not in index

    # the feature sub-site contains the extra file
    ref_index = (out / "refs" / "feature" / "index.html").read_text(encoding="utf-8")
    assert "extra_feature.sysml" in ref_index
    assert re.search(r'<option value="index\.html" selected>feature</option>', ref_index)
    # from the ref sub-site the working tree is reachable
    assert re.search(r'<option value="\.\./\.\./index\.html">working tree · main</option>', ref_index)

    # every relative link in the ref sub-site resolves
    pages = sorted((out / "refs" / "feature").rglob("*.html"))
    assert len(pages) >= 4
    for page in pages:
        text = page.read_text(encoding="utf-8")
        for link in _collect_links(text):
            if link.startswith(("http://", "https://", "mailto:")):
                continue
            path_part = link.split("#", 1)[0].split("?", 1)[0]
            if not path_part:
                continue
            target = (page.parent / path_part).resolve()
            assert target.exists(), f"broken link {link!r} from {page}"
    # no git remote -> no PR labels; branch names are the labels
    assert "PR #" not in ref_index


def test_generate_with_remote_only_ref(tmp_path):
    """auto (default refs) includes branches that exist only on the remote
    (origin/<name>) — PR branches are typically not checked out locally."""
    repo = _make_fixture_repo(tmp_path)
    # a bare remote, and a branch that only lives there
    remote = tmp_path / "remote.git"
    _git(repo, "init", "-q", "--bare", str(remote))
    _git(repo, "checkout", "-q", "-b", "feature")
    _git(repo, "add", "-A")
    _git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.com",
         "commit", "-q", "-m", "feature work")
    _git(repo, "remote", "add", "origin", str(remote))
    _git(repo, "push", "-q", "-u", "origin", "feature")
    _git(repo, "checkout", "-q", "main")
    _git(repo, "branch", "-q", "-D", "feature")

    out = tmp_path / "site"
    rc = generate(repo, out, ["textual-notation-of-model/packages"], refs="auto")
    assert rc == 0
    ref_index = (out / "refs" / "feature" / "index.html").read_text(encoding="utf-8")
    assert re.search(r'<option value="index\.html" selected>feature</option>', ref_index)


def test_generate_public_mode(tmp_path):
    """--public labels the root build with the plain branch name — a
    published snapshot must not expose the local 'working tree' concept."""
    repo = _make_fixture_repo(tmp_path)
    _git(repo, "checkout", "-q", "-b", "feature")
    _git(repo, "add", "-A")
    _git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.com",
         "commit", "-q", "-m", "feature work")
    _git(repo, "checkout", "-q", "main")
    out = tmp_path / "site"
    rc = generate(
        repo, out, ["textual-notation-of-model/packages"],
        refs="feature", public=True,
    )
    assert rc == 0
    index = (out / "index.html").read_text(encoding="utf-8")
    assert re.search(r'<option value="index\.html" selected>main</option>', index)
    assert "working tree" not in index
    assert re.search(r'<option value="refs/feature/index\.html">feature</option>', index)


def test_unbuilt_buildable_ref_shows_hint(tmp_path):
    """A buildable branch that was not built appears disabled with the
    regenerate command, and the page shows the static-serving note."""
    repo = _make_fixture_repo(tmp_path)
    _git(repo, "checkout", "-q", "-b", "other")
    _git(repo, "add", "-A")
    _git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.com",
         "commit", "-q", "-m", "other branch")
    _git(repo, "checkout", "-q", "main")

    out = tmp_path / "site"
    rc = generate(repo, out, ["textual-notation-of-model/packages"], refs=None)
    assert rc == 0
    index = (out / "index.html").read_text(encoding="utf-8")
    assert re.search(
        r'<option value="" disabled title="[^"]*--refs other[^"]*">'
        r"other \(not built\)</option>",
        index,
    )
    assert "served statically" in index



def test_generate_skips_ref_without_model(tmp_path):
    """Refs that contain no .sysml under the model roots are skipped: the
    build stays green and the picker never lists a broken site."""
    repo = _make_fixture_repo(tmp_path)
    _git(repo, "checkout", "-q", "-b", "docs-only")
    (repo / "README.md").write_text("# docs only\n", encoding="utf-8")
    _git(repo, "rm", "-q", "-r", "textual-notation-of-model")
    _git(repo, "add", "-A")
    _git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.com",
         "commit", "-q", "-m", "docs only")
    _git(repo, "checkout", "-q", "main")

    out = tmp_path / "site"
    rc = generate(repo, out, ["textual-notation-of-model/packages"], refs="docs-only")
    assert rc == 0
    index = (out / "index.html").read_text(encoding="utf-8")
    assert "refs/docs-only" not in index
    assert not (out / "refs" / "docs_only").exists()
    # the branch is still known: a disabled picker entry explains why it
    # cannot be shown (no model content), and no static-serving note appears
    # because nothing buildable is missing
    assert re.search(
        r'<option value="" disabled title="[^"]*no \.sysml under the validated[^"]*">'
        r"docs-only \(no model content\)</option>",
        index,
    )
    assert "served statically" not in index


def test_serve_on_demand(tmp_path):
    """Server mode: /_refs lists every revision; unbuilt refs generate on
    the first request and are cached afterwards."""
    repo = _make_fixture_repo(tmp_path)
    extra = (
        repo
        / "textual-notation-of-model/packages/features/fixture/extra_feature.sysml"
    )
    _git(repo, "checkout", "-q", "-b", "feature")
    extra.write_text(
        "package FixtureExtraPackage {\n  part def ExtraPart;\n}\n",
        encoding="utf-8",
    )
    _git(repo, "add", "-A")
    _git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.com",
         "commit", "-q", "-m", "extra")
    _git(repo, "checkout", "-q", "main")

    from tools.sysml_html_viewer import serve

    out = tmp_path / "site"
    server = serve.make_server(repo, out, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_address[1]
    base = f"http://127.0.0.1:{port}"
    try:
        # manifest: working tree + every branch
        with urllib.request.urlopen(base + "/_refs") as r:
            data = json.loads(r.read())
        assert any(x["id"] == "" for x in data["refs"])  # working tree
        labels = {x["label"] for x in data["refs"]}
        assert "feature" in labels
        # built flags: working tree built, feature not yet
        feature_entry = next(x for x in data["refs"] if x["id"] == "feature")
        assert feature_entry["built"] is False
        work_entry = next(x for x in data["refs"] if x["id"] == "")
        assert work_entry["built"] is True
        # working tree site is served (generated on first start), stamped
        # with the server marker so the picker JS enables dynamic mode
        with urllib.request.urlopen(base + "/index.html") as r:
            body = r.read().decode()
        assert "DE4SDV" in body
        assert "__DE4SDV_VIEWER_SERVER__" in body
        # unbuilt ref generates on demand
        with urllib.request.urlopen(base + "/refs/feature/index.html", timeout=120) as r:
            body = r.read().decode()
        assert "extra_feature.sysml" in body
        assert "__DE4SDV_VIEWER_SERVER__" in body  # marker on ref pages too
        # ... and the manifest now reports it as built
        with urllib.request.urlopen(base + "/_refs") as r:
            data = json.loads(r.read())
        feature_entry = next(x for x in data["refs"] if x["id"] == "feature")
        assert feature_entry["built"] is True
        # ... and is cached: the second request is fast
        t0 = time.monotonic()
        with urllib.request.urlopen(base + "/refs/feature/index.html") as r:
            r.read()
        assert time.monotonic() - t0 < 2
        # unknown ref -> 404
        with pytest.raises(urllib.error.HTTPError) as exc_info:
            urllib.request.urlopen(base + "/refs/nope/index.html")
        assert exc_info.value.code == 404
        # working-tree model changes are picked up automatically: editing a
        # .sysml file makes the next request regenerate the served site
        feature_file = (
            repo
            / "textual-notation-of-model/packages/features/fixture/fixture_feature.sysml"
        )
        feature_file.write_text(
            feature_file.read_text(encoding="utf-8")
            + "\npart def WorktreeAddedPart;\n",
            encoding="utf-8",
        )
        page_url = (
            base
            + "/pages/textual-notation-of-model/packages/features/fixture/"
            + "fixture_feature.sysml.html"
        )
        with urllib.request.urlopen(page_url, timeout=120) as r:
            body = r.read().decode()
        assert "WorktreeAddedPart" in body
        # viewer code updates make stale sites rebuild: touching the tool's
        # viewer.js marks every built site stale until regenerated
        tool_js = REPO_ROOT / "tools/sysml_html_viewer/viewer.js"
        old_mtime = tool_js.stat().st_mtime
        os.utime(tool_js, (time.time() + 10, time.time() + 10))
        try:
            with urllib.request.urlopen(base + "/_refs") as r:
                data = json.loads(r.read())
            feature_entry = next(x for x in data["refs"] if x["id"] == "feature")
            assert feature_entry["built"] is False  # stale -> unbuilt
            # requesting the ref page still serves it (rebuilding first)
            with urllib.request.urlopen(base + "/refs/feature/index.html", timeout=120) as r:
                assert "extra_feature.sysml" in r.read().decode()
        finally:
            os.utime(tool_js, (old_mtime, old_mtime))
        # once the tool code is back to normal, the ref is current again
        with urllib.request.urlopen(base + "/_refs") as r:
            data = json.loads(r.read())
        feature_entry = next(x for x in data["refs"] if x["id"] == "feature")
        assert feature_entry["built"] is True
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_inline_svg_and_hover_json_in_page(tmp_path):
    out = tmp_path / "site"
    generate(FIXTURE, out, ["textual-notation-of-model/packages"])
    file_page = (
        out
        / "pages"
        / "textual-notation-of-model/packages/features/fixture/fixture_feature.sysml.html"
    )
    html = file_page.read_text(encoding="utf-8")
    # hover JSON is embedded for the view with a diagram
    m = re.search(
        r'<script type="application/json" class="diagram-info" '
        r'data-for="fixtureStructureView">(.*?)</script>',
        html,
        re.S,
    )
    assert m is not None
    payload = json.loads(m.group(1))
    info = payload["FixtureSystem"]
    assert info["kind"] == "part def"
    assert re.search(r"fixture_feature\.sysml\.html#src-\d+$", info["href"])
    # the matrix view has no committed diagram -> no hover JSON for it
    assert 'data-for="fixtureMatrixView"' not in html
    # viewer.js is shipped with the site, stamped against stale caches
    assert (out / "assets" / "viewer.js").exists()
    assert re.search(r'src="\.\./\.\./\.\./\.\./\.\./assets/viewer\.js\?v=[0-9a-f]{10}"', html)


def test_viewer_bootstrap_attaches_tree_resizer():
    """Regression: page startup must run the shared viewer initializer.

    The requirements-browser addition once bootstrapped only its guarded
    initializer, leaving the tree divider (and every other shared viewer
    interaction) without event listeners.
    """
    script = r"""
const fs = require('fs');
const documentListeners = {};

function element() {
  return {
    style: {setProperty(name, value) { this[name] = value; }},
    classList: {
      add() {}, remove() {}, toggle() {}, contains() { return false; }
    },
    appendChild() {},
    querySelector() { return null; },
    querySelectorAll() { return []; },
    addEventListener(type, fn) {
      this.listeners = this.listeners || {};
      this.listeners[type] = fn;
    },
    getAttribute() { return null; },
    setAttribute() {},
    hasAttribute() { return false; },
    closest() { return null; },
    getBoundingClientRect() { return {left: 0, top: 0, width: 0, height: 0}; }
  };
}

const resizer = element();
const layout = element();
layout.getBoundingClientRect = () => ({left: 0});

global.document = {
  readyState: 'complete',
  body: element(),
  documentElement: {style: {setProperty() {}}},
  createElement: element,
  createDocumentFragment: element,
  createTextNode(text) { return {textContent: text}; },
  querySelector(selector) { return selector === '.layout' ? layout : null; },
  querySelectorAll() { return []; },
  getElementById(id) { return id === 'treeResizer' ? resizer : null; },
  addEventListener(type, fn) { documentListeners[type] = fn; },
  removeEventListener() {}
};
global.window = {
  innerWidth: 1440,
  innerHeight: 900,
  USES_INDEX: {},
  localStorage: {getItem() { return null; }, setItem() {}},
  addEventListener() {}
};
global.location = {hash: '', pathname: ''};
global.sessionStorage = {getItem() { return null; }, removeItem() {}, setItem() {}};

eval(fs.readFileSync(process.argv[1], 'utf8'));
if (!resizer.listeners || !resizer.listeners.mousedown) {
  throw new Error('tree resizer mousedown listener was not attached at startup');
}
resizer.listeners.mousedown({preventDefault() {}, clientX: 320});
documentListeners.mousemove({clientX: 500});
if (layout.style['--tree-w'] !== '500px') {
  throw new Error('tree width did not follow the dragged divider');
}
// the width is only a custom property: an inline grid-template-columns
// would also apply on a narrow screen and make the page scroll sideways
if (layout.style.gridTemplateColumns !== undefined) {
  throw new Error('the divider set the grid columns inline');
}
"""
    result = subprocess.run(
        ["node", "-e", script, str(REPO_ROOT / "tools/sysml_html_viewer/viewer.js")],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


# a shorthand property sets these properties too
_CSS_SHORTHANDS = {
    "padding": ("padding-top", "padding-right", "padding-bottom", "padding-left"),
    "margin": ("margin-top", "margin-right", "margin-bottom", "margin-left"),
    "overflow": ("overflow-x", "overflow-y"),
    "flex": ("flex-grow", "flex-shrink", "flex-basis"),
    "gap": ("row-gap", "column-gap"),
    "inset": ("top", "right", "bottom", "left"),
}


def _css_declarations(text: str) -> list[tuple[bool, str, str]]:
    """(narrow, selector, property) of each declaration, in source order.

    narrow is True in an `@media (max-width: ...)` block. The declarations
    of the other at-rule blocks (other media queries, keyframes) are left
    out: they are neither base rules nor narrow-screen rules."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    out: list[tuple[bool, str, str]] = []

    def plain_rules(block: str, narrow: bool) -> None:
        for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", block):
            selectors = [" ".join(s.split()) for s in m.group(1).split(",")]
            for decl in m.group(2).split(";"):
                if ":" in decl:
                    prop = decl.split(":", 1)[0].strip().lower()
                    out.extend((narrow, sel, prop) for sel in selectors)

    pos = 0
    while True:
        at = text.find("@", pos)
        plain_rules(text[pos: len(text) if at == -1 else at], False)
        if at == -1:
            return out
        brace = text.find("{", at)
        depth, end = 1, brace + 1
        while depth:
            depth += {"{": 1, "}": -1}.get(text[end], 0)
            end += 1
        prelude = text[at:brace]
        if prelude.startswith("@media") and "max-width" in prelude:
            plain_rules(text[brace + 1: end - 1], True)
        pos = end


def _dead_narrow_rules(texts: list[str]) -> list[tuple[str, str]]:
    """Narrow-screen declarations that a later base rule cancels.

    The texts are given in the order the page loads them. A narrow-screen
    rule has no effect when a base rule for the same selector and property
    comes after it and no narrow-screen rule follows that base rule."""
    decls = [d for text in texts for d in _css_declarations(text)]

    def same(a: str, b: str) -> bool:
        return a == b or b in _CSS_SHORTHANDS.get(a, ()) or a in _CSS_SHORTHANDS.get(b, ())

    dead = []
    for i, (narrow, sel, prop) in enumerate(decls):
        if not narrow:
            continue
        later = [(j, n) for j, (n, s, p) in enumerate(decls) if j > i and s == sel and same(p, prop)]
        last_base = max((j for j, n in later if not n), default=-1)
        if last_base != -1 and not any(n and j > last_base for j, n in later):
            dead.append((sel, prop))
    return dead


def test_every_narrow_screen_rule_comes_after_its_base_rule():
    """A narrow-screen rule (`@media (max-width: ...)`) of viewer.css or
    carbon.css must come after the base rule that it changes. The page
    loads viewer.css first and carbon.css after it, and selectors of the
    same specificity follow the source order. Thus a base rule after the
    narrow-screen rule cancels it, and the narrow screen keeps the
    desktop value.

    Limits of the check: it compares only rules with the same selector
    text, so a base rule with another selector for the same element (for
    example `.a table td` for `.a td`) is not seen. Its shorthand map has
    padding, margin, overflow, flex, gap and inset; it does not know
    border, background, font or list-style and their longhand
    properties."""
    # the check finds a cancelled rule, and accepts a rule that a later
    # narrow-screen rule states again after the base rule
    assert _dead_narrow_rules([
        "@media (max-width: 640px) { .a { padding: 1px; } }",
        ".a { padding: 2px; } .b { color: red; }",
    ]) == [(".a", "padding")]
    assert _dead_narrow_rules([
        "@media (max-width: 640px) { .a { padding-left: 1px; } }",
        ".a { padding: 2px; }\n@media (max-width: 900px) { .a { padding-left: 3px; } }",
    ]) == []
    viewer_dir = REPO_ROOT / "tools/sysml_html_viewer"
    texts = [(viewer_dir / name).read_text(encoding="utf-8") for name in ("viewer.css", "carbon.css")]
    assert sum(narrow for text in texts for narrow, _, _ in _css_declarations(text)) > 20
    assert _dead_narrow_rules(texts) == []


def test_active_path_chain_stays_open(tmp_path):
    """Regression: the tree on a file page must keep the whole ancestor
    chain of the active file open (root > dirs > file), not just the root."""
    out = tmp_path / "site"
    generate(FIXTURE, out, ["textual-notation-of-model/packages"])
    file_page = (
        out
        / "pages"
        / "textual-notation-of-model/packages/features/fixture/fixture_feature.sysml.html"
    )
    html = file_page.read_text(encoding="utf-8")
    # every dir on the path to the active file is open
    for label in ("textual-notation-of-model", "packages", "features", "fixture"):
        m = re.search(
            r'<details class="tree-node tree-dir" open[^>]*>.*?'
            rf'<a href="[^"]*">{re.escape(label)}</a>',
            html,
            re.S,
        )
        assert m is not None, f"dir {label} not open on the file page"
    # the active file node itself is open and marked active
    m = re.search(
        r'<details class="tree-node tree-file active" open[^>]*>.*?'
        r"fixture_feature\.sysml</a>",
        html,
        re.S,
    )
    assert m is not None


def test_source_view_only(tmp_path):
    """File pages show only the highlighted source below the diagrams —
    no members list, no Source/Members tab switch."""
    out = tmp_path / "site"
    generate(FIXTURE, out, ["textual-notation-of-model/packages"])
    file_page = (
        out
        / "pages"
        / "textual-notation-of-model/packages/features/fixture/fixture_feature.sysml.html"
    )
    html = file_page.read_text(encoding="utf-8")
    # no tabs, no members pane
    assert "tab-source" not in html
    assert "tab-members" not in html
    assert "pane-members" not in html
    assert "member-list" not in html
    assert "member-node" not in html
    # source pane: actual file content, numbered lines, highlighted tokens
    assert 'class="source-view"' in html
    assert "FixtureRoot" in html  # keyword is span-wrapped, name is plain
    assert re.search(r'class="src-kw">package</span>', html)
    assert re.search(r'class="src-cmt">', html)
    assert re.search(r'id="src-1"', html)
    line_count = len(re.findall(r'class="src-line"', html))
    assert line_count >= 40  # fixture file length
    # regression: multi-line comments must not nest later lines inside the
    # first line's block (every src-line is a direct child of the pre)
    pre_m = re.search(r'<pre class="source-view">(.*?)</pre>', html, re.S)
    assert pre_m is not None
    pre_body = pre_m.group(1)
    assert pre_body.count("<span") == pre_body.count("</span>")
    assert "src-cmt" in pre_body
    # regression: no newline between line blocks — inside a white-space:pre
    # <pre> a newline between blocks renders as an extra line box (doubled
    # perceived line spacing)
    assert "\n" not in pre_body
    # no comment span may contain a newline (would break line wrapping)
    for cmt in re.findall(r'<span class="src-cmt">(.*?)</span>', pre_body, re.S):
        assert "\n" not in cmt


def test_long_names_on_a_file_page_wrap_between_words(tmp_path):
    """A file page puts <wbr> at the word boundaries of the long names that
    it shows once: the file path heading, the view heading, the diagram
    file name and the view metadata. A word boundary is after `::`, `/`,
    `.` and `_`, and before a capital letter that starts a word. A narrow
    screen then wraps a long name between two words, not inside a word.
    The text of each name stays the same."""
    from tools.sysml_html_viewer.render import wbr

    assert wbr("MiddlewareIntegrationFlow::translateSignal") == (
        "Middleware<wbr>Integration<wbr>Flow::<wbr>translate<wbr>Signal")
    assert wbr("features/aebs_needs.sysml") == "features/<wbr>aebs_<wbr>needs.<wbr>sysml"
    assert wbr("AEBSAutoware") == "AEBS<wbr>Autoware"
    assert wbr("a<b & 'c'") == "a&lt;b &amp; &#x27;c&#x27;"
    assert wbr("") == ""

    out = tmp_path / "site"
    generate(FIXTURE, out, ["textual-notation-of-model/packages"])
    rel = "textual-notation-of-model/packages/features/fixture/fixture_feature.sysml"
    html = (out / "pages" / f"{rel}.html").read_text(encoding="utf-8")
    assert f"<h1>{wbr(rel)}</h1>" in html
    assert f"{wbr('fixtureStructureView')}<a class=\"view-src-jump\"" in html
    assert (f'<span class="diagram-toolbar-file">'
            f'{wbr("diagram-fixtureStructureView.svg")}</span>') in html
    source_row = re.search(r"<tr><th>Source</th><td><code>(.*?)</code></td></tr>", html)
    assert source_row and "<wbr>" in source_row.group(1)
    assert source_row.group(1).replace("<wbr>", "").startswith(f"{rel}:")


def test_member_links_target_source_lines(tmp_path):
    """Tree member nodes and hover JSON jump to declaration lines (#src-N)."""
    out = tmp_path / "site"
    generate(FIXTURE, out, ["textual-notation-of-model/packages"])
    file_page = (
        out
        / "pages"
        / "textual-notation-of-model/packages/features/fixture/fixture_feature.sysml.html"
    )
    html = file_page.read_text(encoding="utf-8")
    # tree member links point at source lines
    assert re.search(r'href="[^"]*fixture_feature\.sysml\.html#src-\d+"', html)
    # hover JSON hrefs for members also point at source lines
    m = re.search(
        r'<script type="application/json" class="diagram-info" '
        r'data-for="fixtureStructureView">(.*?)</script>',
        html,
        re.S,
    )
    assert m is not None
    payload = json.loads(m.group(1))
    info = payload["FixtureSystem"]
    assert re.search(r"fixture_feature\.sysml\.html#src-\d+$", info["href"])
    # the view itself still links to its section anchor (tree)
    assert "#view-fixtureStructureView" in html


def test_source_refs_link_to_definitions(tmp_path):
    """Identifiers in the source that resolve to model elements become
    references: cross-file ones jump to the defining file, same-file usages
    jump within the page; declarations themselves are not annotated."""
    out = tmp_path / "site"
    generate(FIXTURE, out, ["textual-notation-of-model/packages"])
    file_page = (
        out
        / "pages"
        / "textual-notation-of-model/packages/features/fixture/fixture_feature.sysml.html"
    )
    html = file_page.read_text(encoding="utf-8")
    # cross-file reference: SignalInputPort is declared in fixture_shared.sysml
    m = re.search(
        r'<a class="src-ref" href="([^"]*fixture_shared\.sysml\.html#src-\d+)" '
        r'data-tip-kind="part def" data-tip-name="SignalInputPort"[^>]*>'
        r"SignalInputPort</a>",
        html,
    )
    assert m is not None
    target = (file_page.parent / m.group(1).split("#", 1)[0]).resolve()
    assert target.exists()
    # ... as is the explicitly imported type
    assert re.search(
        r'<a class="src-ref" href="[^"]*fixture_shared\.sysml\.html#src-\d+" '
        r'[^>]*data-tip-name="FixtureSharedType"',
        html,
    )
    # same-file usage (expose FixtureSystem) jumps within the page
    assert re.search(
        r'<a class="src-ref" href="#src-13" data-tip-kind="part def" '
        r'data-tip-name="FixtureSystem"',
        html,
    )
    # the declaration line itself is not annotated
    seg = html[html.find('id="src-13"'): html.find('id="src-14"')]
    assert "src-ref" not in seg
    # exactly the four usages of FixtureSystem are annotated (typed parts,
    # expose statements), not the declaration
    # 4 source refs + 1 project-tree element node (tree identity attrs)
    assert html.count('data-tip-name="FixtureSystem"') == 5


def test_tree_search(tmp_path):
    """The search box lives in the tree pane on every page and filters the
    tree in place (same layout); the whole-model index is not shipped as a
    separate asset anymore — the tree itself is the search space."""
    out = tmp_path / "site"
    generate(FIXTURE, out, ["textual-notation-of-model/packages"])
    assert not (out / "search.html").exists()
    assert not (out / "assets" / "search-index.js").exists()

    # root page: search box + status line in the tree pane, tree container
    index = (out / "index.html").read_text(encoding="utf-8")
    assert 'id="treeSearch"' in index
    assert 'id="treeSearchStatus"' in index
    assert 'id="treeNav"' in index
    assert 'id="treeSearchResults"' not in index
    # no separate index script tag on the page
    assert "search-index.js" not in index

    # nested file page: same input/status/tree, prefix-aware title link
    file_page = (
        out
        / "pages"
        / "textual-notation-of-model/packages/features/fixture/fixture_feature.sysml.html"
    ).read_text(encoding="utf-8")
    assert 'id="treeSearch"' in file_page
    assert 'id="treeSearchStatus"' in file_page
    assert 'id="treeNav"' in file_page
    assert "search-index.js" not in file_page
    # no header search link / no-tree remnants
    assert "site-search-link" not in file_page
    assert "no-tree" not in file_page
    # the header title links back to the site index (prefix-aware)
    assert '<a class="site-title" href="../../../../../index.html">' in file_page
    # design package: IBM Plex Sans/Mono are loaded (docs vs code type)
    assert "IBM+Plex+Sans" in index
    assert "IBM+Plex+Mono" in file_page
    # header links to the community chat (beside the brand, with icon)
    assert 'class="site-nav-link" href="https://chat.de4sdv.org" target="_blank" rel="noopener"' in index
    assert 'class="site-nav-link" href="https://chat.de4sdv.org"' in file_page
    assert "site-chat-icon" in index
    # no subtitle line in the header anymore
    assert "site-sub" not in index
    # the header must not carry a subtitle; the landing welcome card may
    header_html = index.split("<header", 1)[1].split("</header>", 1)[0]
    assert "read-only browser over the SysML v2 textual model" not in header_html


def test_source_symbol_tooltips(tmp_path):
    """Operator symbols in the highlighted source carry hover tooltips
    explaining the SysML v2 textual-notation construct."""
    out = tmp_path / "site"
    generate(FIXTURE, out, ["textual-notation-of-model/packages"])
    file_page = (
        out
        / "pages"
        / "textual-notation-of-model/packages/features/fixture/fixture_feature.sysml.html"
    ).read_text(encoding="utf-8")
    # typing colon and qualified-name separator get operator symbol tips
    assert re.search(
        r'<span class="src-op src-sym" data-tip-kind="operator" '
        r'data-tip-name=":" data-tip-doc="[^"]+"',
        file_page,
    )
    assert re.search(r'data-tip-name="::" data-tip-doc="[^"]+"', file_page)
    # every emitted symbol tip carries a non-empty explanation
    for m in re.finditer(
        r'data-tip-name="([^"]+)" data-tip-doc="([^"]+)"', file_page
    ):
        assert m.group(2), f"empty tooltip for {m.group(1)!r}"
    # the dictionary covers the textual-notation operators the tokenizer marks
    from tools.sysml_html_viewer.render import _SYM_TIPS

    assert set(_SYM_TIPS) == {":", ":>", ":>>", "::"}


def test_viewpoint_tooltips(tmp_path, monkeypatch):
    """Viewpoint names in the view metadata carry a hover tooltip with the
    SAF GfSE description when one is known."""
    import tools.sysml_html_viewer.render as render_mod

    monkeypatch.setattr(
        render_mod,
        "SAF_VIEWPOINT_INFO",
        {**render_mod.SAF_VIEWPOINT_INFO, "FixtureViewpoint": "Synthetic SAF description."},
    )
    out = tmp_path / "site"
    generate(FIXTURE, out, ["textual-notation-of-model/packages"])
    file_page = (
        out
        / "pages"
        / "textual-notation-of-model/packages/features/fixture/fixture_feature.sysml.html"
    ).read_text(encoding="utf-8")
    assert re.search(
        r"<span class='muted vp-tip' data-tip-kind=\"SAF viewpoint\" "
        r'data-tip-name="FixtureViewpoint" '
        r'data-tip-doc="Synthetic SAF description\."> \(Fixture<wbr>Viewpoint\)</span>',
        file_page,
    )
    # the SAF info map is populated and every entry is a non-empty description
    assert render_mod.SAF_VIEWPOINT_INFO
    for name, doc in render_mod.SAF_VIEWPOINT_INFO.items():
        assert doc.strip(), f"empty SAF description for {name}"
        assert name.endswith("Viewpoint")


def test_connector_tooltips():
    """Connector polylines pair with the label lying on them — the flow or
    connection usage wins over endpoint port labels."""
    from tools.sysml_html_viewer.svg_info import (
        _normalize,
        extract_text_labels,
        resolve_connectors,
        resolve_labels,
    )
    from tools.sysml_html_viewer.model_parse import ElementRef

    svg = (
        '<svg><polyline points="10,10 90,10" fill="none" stroke="#1A1A1A"/></svg>'
        '<text x="50" y="12">providerToObserverPayload of VehicleSpeedProviderMessage</text>'
        '<text x="10" y="12">vehicleSpeedOut</text>'
        '<text x="90" y="12">vehicleSpeedIn</text>'
        '<polyline points="10,30 90,30" fill="none" stroke="#336680"/>'
        '<text x="50" y="32">compartment line</text>'
    )
    flow = ElementRef(name="providerToObserverPayload", kind="flow", rel_path="p/f.sysml", line=1, anchor="src-1")
    port_a = ElementRef(name="vehicleSpeedOut", kind="port", rel_path="p/f.sysml", line=2, anchor="src-2")
    port_b = ElementRef(name="vehicleSpeedIn", kind="port", rel_path="p/f.sysml", line=3, anchor="src-3")
    index = {
        "providerToObserverPayload": [flow],
        "vehicleSpeedOut": [port_a],
        "vehicleSpeedIn": [port_b],
    }
    labels = extract_text_labels(svg)
    resolved = {li.label: li for li in resolve_labels(labels, index, "p/f.sysml", "p")}
    conns = resolve_connectors(svg, resolved, index, "p/f.sysml", "p")
    # the #1A1A1A polyline pairs with the flow label (the " of " flow form)
    assert "10,10 90,10" in conns
    assert conns["10,10 90,10"].name == "providerToObserverPayload"
    # the #336680 separator is not a connector
    assert "10,30 90,30" not in conns
    # the " of " label normalizes to the flow name
    assert "providerToObserverPayload" in {
        c for c in _normalize("providerToObserverPayload of VehicleSpeedProviderMessage")
    }


def test_connection_kind_parsed(tmp_path):
    """`connection name connect a to b;` parses as a member so connector
    labels resolve."""
    from tools.sysml_html_viewer.model_parse import build_member_index, parse_file

    f = tmp_path / "conn.sysml"
    f.write_text(
        "package P {\n"
        "  part def A { port x; }\n"
        "  part def B { port y; }\n"
        "  connection ab connect A.x to B.y;\n"
        "}\n",
        encoding="utf-8",
    )
    mf = parse_file(f, tmp_path)
    conn = next(m for m in mf.members if m.name == "ab")
    assert conn.kind == "connection"
    index = build_member_index([mf])
    assert index["ab"][0].kind == "connection"


_PREFIXES_MODEL = (
    "package P {\n"
    "  part def Stack {\n"
    "    variation part hostLayer : Layer {\n"
    "      variant part own : Own;\n"
    "      variant ref part shared : Shared references guestLayer::shared;\n"
    "    }\n"
    "    variation part guestLayer : Layer {\n"
    "      variant part shared : Shared;\n"
    "    }\n"
    "    abstract ref part slot : Slot;\n"
    "  }\n"
    "  action def Refuel {\n"
    "    in item nozzle : Nozzle;\n"
    "    in ref item fuel : Fuel;\n"
    "    out derived ref attribute total : Real;\n"
    "  }\n"
    "}\n"
)


def test_declarations_with_several_prefix_keywords_are_indexed(tmp_path):
    """A usage declaration can have more than one prefix keyword. Examples
    from the SysML v2 textual notation are `variant ref part`, `in ref item`
    and `out derived ref attribute`. The index has each such declaration
    under its own name and parent. Declarations with one prefix keyword or
    none parse as before."""
    f = tmp_path / "prefixes.sysml"
    f.write_text(_PREFIXES_MODEL, encoding="utf-8")
    index = build_member_index([parse_file(f, tmp_path)])

    def entries(name):
        return [(r.kind, r.parent_name, r.line, r.type_name) for r in index.get(name, [])]

    # more than one prefix keyword
    assert entries("slot") == [("part", "Stack", 10, "Slot")]
    assert entries("fuel") == [("item", "Refuel", 14, "Fuel")]
    assert entries("total") == [("attribute", "Refuel", 15, "Real")]
    # the variant reference and the variant that it references are two
    # declarations with the same name
    assert entries("shared") == [
        ("part", "hostLayer", 5, "Shared"), ("part", "guestLayer", 8, "Shared")]
    # one prefix keyword or none
    assert entries("Stack") == [("part def", "P", 2, "")]
    assert entries("hostLayer") == [("part", "Stack", 3, "Layer")]
    assert entries("own") == [("part", "hostLayer", 4, "Own")]
    assert entries("nozzle") == [("item", "Refuel", 13, "Nozzle")]


def test_variant_reference_label_resolves_in_its_own_variation(tmp_path):
    """Two variants in different variations can have the same name. Here,
    one references the other. A diagram label resolves to the variant of
    the variation that contains the label."""
    f = tmp_path / "prefixes.sysml"
    f.write_text(_PREFIXES_MODEL, encoding="utf-8")
    index = build_member_index([parse_file(f, tmp_path)])
    resolved = svg_info.resolve_labels(
        ["hostLayer : Layer", "shared : Shared", "guestLayer : Layer", "shared : Shared"],
        index,
        view_file="prefixes.sysml",
        view_folder="",
    )
    assert [(li.name, li.line) for li in resolved] == [
        ("hostLayer", 3), ("shared", 5), ("guestLayer", 7), ("shared", 8)]


def test_declared_type_before_a_reference_subsetting_or_redefinition(tmp_path):
    """A typing can come before a reference, a subsetting or a
    redefinition, as a keyword or as a symbol. The declared type is
    captured in each of these forms. A usage that only specializes has no
    declared type. In a declaration on one line with a body, a typing in
    the body belongs to the usage in the body, not to the declaration."""
    f = tmp_path / "typings.sysml"
    f.write_text(
        "package P {\n"
        "  part def Layer {\n"
        "    variant ref part a : A references b::a;\n"
        "    part b : B subsets c;\n"
        "    part d : D redefines e;\n"
        "    part f : F ::> g;\n"
        "    part h : H :> i;\n"
        "    part j : J :>> k;\n"
        "    part l :> m;\n"
        "  }\n"
        "  port def N :> Base { in item n : T redefines payload; }\n"
        "  port def O { out item o : T; }\n"
        "}\n",
        encoding="utf-8",
    )
    types = {m.name: m.type_name for m in parse_file(f, tmp_path).members}
    assert types == {"P": "", "Layer": "", "a": "A", "b": "B", "d": "D",
                     "f": "F", "h": "H", "j": "J", "l": "", "N": "", "O": ""}


def test_declared_type_before_a_value_a_multiplicity_or_a_relationship(tmp_path):
    """The declared type is captured when a value, a multiplicity or a
    default follows the typing, when the type is a qualified name, and when
    the typing comes before `about`, `connect`, `allocate` or `bind`. In a
    typing list, the type is the first type and type_names has all types.
    A ` : ` in a value (after `=`) is no typing."""
    f = tmp_path / "typings2.sysml"
    f.write_text(
        "package P {\n"
        "  part def Layer {\n"
        "    attribute a : A = 3;\n"
        "    attribute b : Q::B;\n"
        "    attribute c : Q :: C = 1;\n"
        "    part d : D[0..1];\n"
        "    attribute e : E default 1;\n"
        "    metadata f : F about x;\n"
        "    connection g : G connect x to y;\n"
        "    allocation h : H allocate x to y;\n"
        "    binding i : I bind x = y;\n"
        "    ref part j : J, Q::K {\n"
        "    }\n"
        "    attribute l = cond ? m : n;\n"
        "    attribute o : O[*] ordered;\n"
        "  }\n"
        "}\n",
        encoding="utf-8",
    )
    members = {m.name: m for m in parse_file(f, tmp_path).members}
    assert {name: m.type_name for name, m in members.items()} == {
        "P": "", "Layer": "", "a": "A", "b": "Q::B", "c": "Q::C", "d": "D", "e": "E",
        "f": "F", "g": "G", "h": "H", "i": "I", "j": "J", "l": "", "o": "O"}
    assert members["j"].type_names == ("J", "Q::K")
    assert members["a"].type_names == ("A",)
    assert members["l"].type_names == ()
    index = build_member_index([parse_file(f, tmp_path)])
    assert index["j"][0].type_names == ("J", "Q::K")


def test_typed_doc_fallback_with_a_qualified_type_or_a_typing_list(tmp_path):
    """The typed-doc fallback of a diagram label finds a qualified type
    (`Q::T`) by its last name, and a declaration that Q owns comes first.
    In a typing list, the first type with a doc gives the doc. The Ask
    evidence names all types of a typing list."""
    from tools.sysml_html_viewer.ask_model import build_evidence

    f = tmp_path / "qualified_types.sysml"
    f.write_text(
        "package Q {\n"
        "  part def T {\n"
        "    doc /* The T that Q owns. */\n"
        "  }\n"
        "}\n"
        "package Other {\n"
        "  part def T {\n"
        "    doc /* Another T. */\n"
        "  }\n"
        "  part def Plain;\n"
        "  part def Documented {\n"
        "    doc /* The documented type. */\n"
        "  }\n"
        "}\n"
        "package Use {\n"
        "  part a : Q::T;\n"
        "  part b : Plain, Documented;\n"
        "}\n",
        encoding="utf-8",
    )
    mf = parse_file(f, tmp_path)
    index = build_member_index([mf])
    resolved = {li.name: li for li in svg_info.resolve_labels(
        ["a", "b"], index, view_file="qualified_types.sysml", view_folder="")}
    assert resolved["a"].doc == "The T that Q owns."
    assert resolved["b"].doc == "The documented type."
    assert build_evidence(index["b"][0], [mf])["element"]["typed_as"] == "Plain, Documented"
    assert build_evidence(index["a"][0], [mf])["element"]["typed_as"] == "Q::T"


# Synthetic model for qualified names in the source view (`Q::name`). The
# two layers of the stack have a variant `shared` each. The rack has a
# `guestLayer::shared` of its own. In the physical system, `layer` has no
# body: its `adapter` is a feature of its type. The `layer` of the context
# has an `adapter` of its own.
_QUALIFIED_MODEL = {
    "stack/stack.sysml": (
        "package P {\n"
        "  part def Stack {\n"
        "    variation part hostLayer : Layer {\n"
        "      variant ref part shared : Shared references guestLayer::shared;\n"
        "    }\n"
        "    variation part guestLayer : Layer {\n"
        "      variant part shared : Shared;\n"
        "    }\n"
        "  }\n"
        "}\n"
    ),
    "stack/member.sysml": (
        "package M {\n"
        "  part member : P::Stack {\n"
        "    part :>> hostLayer = hostLayer::shared;\n"
        "    part :>> guestLayer = guestLayer :: shared;\n"
        "    part other = Unknown::shared;\n"
        "  }\n"
        "}\n"
    ),
    "rack/rack.sysml": (
        "package R {\n"
        "  part def Rack {\n"
        "    part guestLayer : Layer {\n"
        "      part shared : Shared;\n"
        "    }\n"
        "  }\n"
        "  part chained = P::Stack::guestLayer::shared;\n"
        "}\n"
    ),
    "physical/physical.sysml": (
        "package Phys {\n"
        "  part def Realization {\n"
        "    part adapter : Process;\n"
        "  }\n"
        "  part def PhysicalSystem {\n"
        "    part layer : Realization;\n"
        "  }\n"
        "  part system : PhysicalSystem;\n"
        "  allocation a allocate x to system::layer::adapter;\n"
        "}\n"
    ),
    "context/context.sysml": (
        "package Ctx {\n"
        "  part def Context {\n"
        "    part layer : Layer {\n"
        "      part adapter : Adapter;\n"
        "    }\n"
        "  }\n"
        "}\n"
    ),
    "refs/refs.sysml": (
        "package S {\n"
        "  part def Holder {\n"
        "    part hostLayer : Layer;\n"
        "    ref part probe : P::Stack ::> hostLayer;\n"
        "  }\n"
        "}\n"
    ),
}


def _qualified_model_site(tmp_path):
    root = tmp_path / "textual-notation-of-model" / "packages"
    for rel, text in _QUALIFIED_MODEL.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    out = tmp_path / "site"
    generate(tmp_path, out, ["textual-notation-of-model/packages"])
    return out


def _source_links(out, rel, line):
    """(name, file name, line) of each source reference on one source line."""
    page = out / "pages" / "textual-notation-of-model" / "packages" / f"{rel}.html"
    html = page.read_text(encoding="utf-8")
    seg = html[html.find(f'id="src-{line}"'): html.find(f'id="src-{line + 1}"')]
    return [
        (name, Path(file).name, int(target))
        for name, file, target in re.findall(
            r'<a class="src-ref"[^>]*data-tip-name="([^"]*)"[^>]*'
            r'data-tip-file="([^"]*)" data-tip-line="(\d+)"',
            seg,
        )
    ]


def test_qualified_source_reference_resolves_in_its_qualifier(tmp_path):
    """In `Q::name`, the source reference of name goes to the declaration of
    name that Q owns. Each qualifier of a chain `A::B::name` is resolved
    in this way. There can be spaces around `::`."""
    out = _qualified_model_site(tmp_path)
    assert _source_links(out, "stack/member.sysml", 3) == [
        ("hostLayer", "stack.sysml", 3), ("hostLayer", "stack.sysml", 3),
        ("shared", "stack.sysml", 4)]
    assert _source_links(out, "stack/member.sysml", 4) == [
        ("guestLayer", "stack.sysml", 6), ("guestLayer", "stack.sysml", 6),
        ("shared", "stack.sysml", 7)]
    # the rack file has a guestLayer::shared of its own
    assert _source_links(out, "rack/rack.sysml", 7) == [
        ("P", "stack.sysml", 1), ("Stack", "stack.sysml", 2),
        ("guestLayer", "stack.sysml", 6), ("shared", "stack.sysml", 7)]


def test_qualified_source_reference_on_the_declaration_line_of_its_name(tmp_path):
    """A variant can reference a variant with the same name
    (`variant ref part shared : Shared references guestLayer::shared;`).
    The declared name has no source reference. The qualified name keeps its
    source reference."""
    out = _qualified_model_site(tmp_path)
    assert _source_links(out, "stack/stack.sysml", 4) == [
        ("guestLayer", "stack.sysml", 6), ("shared", "stack.sysml", 7)]


def test_qualified_source_reference_without_an_owned_declaration(tmp_path):
    """If the declaration of Q owns no declaration of name, or Q has no
    declaration, the rules for a name without a qualifier apply. In
    `system::layer::adapter`, the part `layer : Realization` has no body,
    and adapter is a feature of its type. The name layer is not used to
    find adapter. Here, the rules pick the adapter in the same file."""
    out = _qualified_model_site(tmp_path)
    assert _source_links(out, "physical/physical.sysml", 9) == [
        ("system", "physical.sysml", 8), ("layer", "physical.sysml", 6),
        ("adapter", "physical.sysml", 3)]
    # no declaration has the name Unknown
    assert _source_links(out, "stack/member.sysml", 5) == [("shared", "stack.sysml", 4)]


def test_name_after_the_references_symbol_has_no_qualifier(tmp_path):
    """The symbol `::>` means `references`. It starts with `::`, but the
    name after it has no qualifier. Thus in `P::Stack ::> hostLayer`,
    hostLayer is not the hostLayer that Stack owns."""
    out = _qualified_model_site(tmp_path)
    assert _source_links(out, "refs/refs.sysml", 4) == [
        ("P", "stack.sysml", 1), ("Stack", "stack.sysml", 2),
        ("hostLayer", "refs.sysml", 3)]


def _site(tmp_path, model: dict[str, str]):
    root = tmp_path / "textual-notation-of-model" / "packages"
    for rel, text in model.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    out = tmp_path / "site"
    generate(tmp_path, out, ["textual-notation-of-model/packages"])
    return out


def test_a_name_in_a_string_is_no_source_reference(tmp_path):
    """A string ("...") is text, like a quoted name: a word in it that is
    also the name of a declaration is no source reference."""
    out = _site(tmp_path, {"s/s.sysml": (
        "package S {\n"
        "  part def Vehicle;\n"
        "  attribute note = \"Vehicle signals\" ; part v : Vehicle;\n"
        "}\n")})
    assert _source_links(out, "s/s.sysml", 3) == [("Vehicle", "s.sysml", 2)]
    html = (out / "pages/textual-notation-of-model/packages/s/s.sysml.html").read_text(encoding="utf-8")
    assert '<span class="src-str">&quot;Vehicle signals&quot;</span>' in html


def test_a_library_declaration_is_a_target_only_where_the_library_is_named(tmp_path):
    """A declaration in a library package is a source reference target and
    a diagram label target only in its own file and in a file that names
    the library package as a qualifier (`import L::*`, `L::x`). Thus a
    common name in another file (`kind`) does not go to the library."""
    out = _site(tmp_path, {
        "lib/l.sysml": (
            "library package L {\n"
            "  metadata def SignalMetadata {\n"
            "    attribute kind : String;\n"
            "  }\n"
            "  attribute def Speed;\n"
            "  part def Holder { attribute s : Speed; }\n"
            "}\n"),
        "use/importing.sysml": (
            "package A {\n"
            "  private import L::*;\n"
            "  attribute speed : Speed;\n"
            "  @SignalMetadata { kind = \"sensor\"; }\n"
            "}\n"),
        "use/other.sysml": (
            "package B {\n"
            "  attribute speed : Speed;\n"
            "  @VerificationMethod { kind = test; }\n"
            "}\n"),
    })
    assert _source_links(out, "use/importing.sysml", 3) == [("Speed", "l.sysml", 5)]
    assert _source_links(out, "use/importing.sysml", 4) == [
        ("SignalMetadata", "l.sysml", 2), ("kind", "l.sysml", 3)]
    assert _source_links(out, "use/other.sysml", 2) == []
    assert _source_links(out, "use/other.sysml", 3) == []
    # the library's own file sees its declarations
    assert _source_links(out, "lib/l.sysml", 6) == [("Speed", "l.sysml", 5)]
    # the index has the library declarations for Ask and the tree
    files = load_model(tmp_path, ["textual-notation-of-model/packages"])
    index = build_member_index(files)
    assert [(r.kind, r.library) for r in index["kind"]] == [("attribute", "L")]
    other = next(mf for mf in files if mf.rel_path.endswith("other.sysml"))
    from tools.sysml_html_viewer.model_parse import file_index

    assert "kind" not in file_index(index, other)
    assert not svg_info.resolve_labels(["kind"], file_index(index, other), other.rel_path, "")


def test_anonymous_usage_indexed(tmp_path):
    """Anonymous usages (objective/subject) are parsed, nested, and get
    their doc — so diagram compartment labels can resolve to them."""
    from tools.sysml_html_viewer.model_parse import (
        build_member_index,
        parse_file,
    )

    f = tmp_path / "anon.sysml"
    f.write_text(
        "package P {\n"
        "  use case UC {\n"
        "    objective {\n"
        "      doc /* The real objective text. */\n"
        "    }\n"
        "    subject;\n"
        "  }\n"
        "}\n",
        encoding="utf-8",
    )
    mf = parse_file(f, tmp_path)
    uc = next(m for m in mf.members if m.name == "UC")
    obj = next(m for m in uc.children if m.name == "objective")
    assert obj.kind == "objective"
    assert obj.doc == "The real objective text."
    subj = next(m for m in uc.children if m.name == "subject")
    assert subj.kind == "subject"

    index = build_member_index([mf])
    refs = index["objective"]
    assert len(refs) == 1
    assert refs[0].doc == "The real objective text."
    assert refs[0].parent_name == "UC"
    assert refs[0].parent_line == uc.line


def _parents(index: dict) -> dict[str, tuple[str, int]]:
    """Declaration name -> (parent name, parent line) of the source entries."""
    return {
        name: (r.parent_name, r.parent_line)
        for name, refs in index.items()
        for r in refs
        if r.anchor.startswith("src-")
    }


def test_package_after_a_sibling_usage_keeps_the_parent_of_its_braces(tmp_path):
    """A package that follows a sibling declaration is a member of the
    package that contains both. The members after that package keep their
    parent too. All members get one depth: the number of open braces before
    the declaration, plus 1. The Ask evidence names the same owner and the
    same children."""
    from tools.sysml_html_viewer.ask_model import build_evidence

    f = tmp_path / "depth.sysml"
    f.write_text(
        "package Outer {\n"
        "  part def A {\n"
        "    part x;\n"
        "  }\n"
        "  package Inner {\n"
        "    part def B;\n"
        "  }\n"
        "  part def C;\n"
        "}\n",
        encoding="utf-8",
    )
    mf = parse_file(f, tmp_path)
    assert [(m.name, m.depth) for m in mf.members] == [
        ("Outer", 1), ("A", 2), ("x", 3), ("Inner", 2), ("B", 3), ("C", 2)]
    by_name = {m.name: m for m in mf.members}
    assert [c.name for c in by_name["Outer"].children] == ["A", "Inner", "C"]
    assert [c.name for c in by_name["A"].children] == ["x"]
    assert [c.name for c in by_name["Inner"].children] == ["B"]

    index = build_member_index([mf])
    assert _parents(index) == {
        "Outer": ("", 0), "A": ("Outer", 1), "x": ("A", 2),
        "Inner": ("Outer", 1), "B": ("Inner", 5), "C": ("Outer", 1)}
    assert build_evidence(index["C"][0], [mf])["element"]["owner"] == "Outer"
    assert build_evidence(index["Inner"][0], [mf])["element"]["owner"] == "Outer"
    assert build_evidence(index["A"][0], [mf])["child_elements"] == ["x"]
    assert build_evidence(index["Outer"][0], [mf])["child_elements"] == ["A", "Inner", "C"]


def test_package_after_a_sibling_package_keeps_the_parent_of_its_braces(tmp_path):
    """Two sibling packages are members of the package that contains them,
    and the declaration after them is a member of that package too."""
    f = tmp_path / "siblings.sysml"
    f.write_text(
        "package Outer {\n"
        "  package First {\n"
        "    part def A;\n"
        "  }\n"
        "  package Second {\n"
        "    part def B;\n"
        "  }\n"
        "  part def C;\n"
        "}\n",
        encoding="utf-8",
    )
    mf = parse_file(f, tmp_path)
    assert [(m.name, m.depth) for m in mf.members] == [
        ("Outer", 1), ("First", 2), ("A", 3), ("Second", 2), ("B", 3), ("C", 2)]
    assert _parents(build_member_index([mf])) == {
        "Outer": ("", 0), "First": ("Outer", 1), "A": ("First", 2),
        "Second": ("Outer", 1), "B": ("Second", 5), "C": ("Outer", 1)}


def test_top_level_declarations_are_index_roots(tmp_path):
    """A declaration outside all braces has no parent, whatever its kind.
    A second top-level package is not a member of the first. A file
    without a package, such as a derived product model with one top-level
    part definition, has that definition in the index with its members."""
    two = tmp_path / "two_packages.sysml"
    two.write_text(
        "package One {\n"
        "  part def A;\n"
        "}\n"
        "package Two {\n"
        "  part def B;\n"
        "}\n",
        encoding="utf-8",
    )
    product = tmp_path / "product.sysml"
    product.write_text(
        "private import Lib::Base;\n"
        "\n"
        "part def Member :> Base {\n"
        "  part slot;\n"
        "}\n",
        encoding="utf-8",
    )
    assert _parents(build_member_index([parse_file(two, tmp_path)])) == {
        "One": ("", 0), "A": ("One", 1), "Two": ("", 0), "B": ("Two", 4)}
    product_mf = parse_file(product, tmp_path)
    assert [(m.name, m.depth) for m in product_mf.members] == [("Member", 1), ("slot", 2)]
    assert _parents(build_member_index([product_mf])) == {
        "Member": ("", 0), "slot": ("Member", 3)}


# Synthetic model with short names (`<'ID'> name`). The short name can
# follow the kind directly or after `def`, and the name can follow the short
# name without a space.
_SHORT_NAMES_MODEL = (
    "package P {\n"
    "  requirement def R;\n"
    "  requirement <'REQ-1'> reqDeliver : R {\n"
    "    doc /* The first requirement. */\n"
    "    subject s : S;\n"
    "  }\n"
    "  part <'GAP-1'>gapOpen : Gap;\n"
    "  verification def <'VC-1'>Check {\n"
    "    objective { doc /* The goal. */ }\n"
    "  }\n"
    "  assert constraint <'C1'> needsLinux :> requires {\n"
    "    doc /* The constraint. */\n"
    "  }\n"
    "  assert constraint plainConstraint;\n"
    "}\n"
)


def test_declarations_with_a_short_name_are_indexed(tmp_path):
    """A declaration can have a short name between the kind and the name
    (`requirement <'REQ-1'> reqDeliver`). The index has the declaration
    under its name, with its kind, parent, type and short name, and also
    under its short name. Its members have it as parent, and a doc right
    after its `{` is its doc, not the doc of its first member. `def` is a
    keyword, never the name of a declaration."""
    f = tmp_path / "short.sysml"
    f.write_text(_SHORT_NAMES_MODEL, encoding="utf-8")
    mf = parse_file(f, tmp_path)
    index = build_member_index([mf])

    def entries(name):
        return [(r.kind, r.parent_name, r.line, r.type_name, r.short_name)
                for r in index.get(name, [])]

    assert entries("reqDeliver") == [("requirement", "P", 3, "R", "REQ-1")]
    assert entries("s") == [("subject", "reqDeliver", 5, "S", "")]
    assert entries("gapOpen") == [("part", "P", 7, "Gap", "GAP-1")]
    assert entries("Check") == [("verification def", "P", 8, "", "VC-1")]
    assert entries("objective") == [("objective", "Check", 9, "", "")]
    assert entries("needsLinux") == [("assert constraint", "P", 11, "", "C1")]
    assert entries("plainConstraint") == [("assert constraint", "P", 14, "", "")]
    assert "def" not in index
    # the short name is a name of the declaration too
    assert [r.name for r in index["REQ-1"]] == ["reqDeliver"]
    assert [r.name for r in index["VC-1"]] == ["Check"]
    by_name = {m.name: m for m in mf.members}
    assert by_name["reqDeliver"].doc == "The first requirement."
    assert by_name["s"].doc == ""
    assert by_name["needsLinux"].doc == "The constraint."
    assert by_name["reqDeliver"].short_name == "REQ-1"


def _short_names_site(tmp_path):
    root = tmp_path / "textual-notation-of-model" / "packages" / "short"
    root.mkdir(parents=True)
    (root / "short.sysml").write_text(_SHORT_NAMES_MODEL, encoding="utf-8")
    (root / "uses.sysml").write_text(
        "package U {\n"
        "  allocate reqDeliver to sys;\n"
        "}\n",
        encoding="utf-8",
    )
    out = tmp_path / "site"
    generate(tmp_path, out, ["textual-notation-of-model/packages"])
    return out


def test_short_names_are_shown_and_searchable_in_the_tree(tmp_path):
    """The tree shows a short name before the name, as the SysIDE diagrams
    do (`<REQ-1> reqDeliver`). The tree search reads the label text, so it
    finds the element by its short name and by its name. The element
    identity of the tree node (data-tip-name, which Ask uses) stays the
    name."""
    out = _short_names_site(tmp_path)
    page = out / "pages" / "textual-notation-of-model" / "packages" / "short" / "short.sysml.html"
    for html in ((out / "index.html").read_text(encoding="utf-8"),
                 page.read_text(encoding="utf-8")):
        node = re.search(
            r'<li class="tree-node tree-requirement" ([^>]*)>.*?<a href="[^"]*#src-3">([^<]*)</a>',
            html)
        assert node is not None
        assert 'data-tip-name="reqDeliver"' in node.group(1)
        assert 'data-tip-short="REQ-1"' in node.group(1)
        assert node.group(2) == "&lt;REQ-1&gt; reqDeliver"
        # a declaration without a short name keeps its plain label
        assert re.search(r'<a href="[^"]*#src-14">plainConstraint</a>', html)


def test_short_names_in_source_tooltips_diagram_labels_and_ask(tmp_path):
    """A source reference to an element with a short name carries the short
    name for its tooltip (data-tip-short). SysIDE prints the short name
    before the name in a diagram label (`<REQ-1> reqDeliver : R`): the label
    resolves to the element, and its hover entry carries the short name. The
    Ask evidence names the short name too."""
    from tools.sysml_html_viewer.ask_model import build_evidence

    out = _short_names_site(tmp_path)
    page = out / "pages" / "textual-notation-of-model" / "packages" / "short" / "uses.sysml.html"
    html = page.read_text(encoding="utf-8")
    seg = html[html.find('id="src-2"'): html.find('id="src-3"')]
    link = re.search(r'<a class="src-ref"[^>]*data-tip-name="reqDeliver"[^>]*>', seg)
    assert link is not None and 'data-tip-short="REQ-1"' in link.group(0)

    f = tmp_path / "textual-notation-of-model" / "packages" / "short" / "short.sysml"
    mf = parse_file(f, tmp_path)
    index = build_member_index([mf])
    resolved = svg_info.resolve_labels(
        ["<REQ-1> reqDeliver : R", "<VC-1> Check", "<GAP-1> gapOpen : Gap"], index,
        view_file=mf.rel_path, view_folder="textual-notation-of-model/packages/short")
    assert [(li.label, li.name, li.line) for li in resolved] == [
        ("<REQ-1> reqDeliver : R", "reqDeliver", 3), ("<VC-1> Check", "Check", 8),
        ("<GAP-1> gapOpen : Gap", "gapOpen", 7)]
    payload = json.loads(svg_info.labels_to_json(resolved, ""))
    assert payload["<REQ-1> reqDeliver : R"]["short"] == "REQ-1"
    element = build_evidence(index["reqDeliver"][0], [mf])["element"]
    assert (element["short_name"], element["owner"], element["typed_as"]) == ("REQ-1", "P", "R")
    assert build_evidence(index["s"][0], [mf])["element"]["short_name"] is None


def test_tooltip_shows_the_short_name_before_the_name():
    """viewer.js puts a short name before the name in a tooltip."""
    script = r"""
const fs = require('fs');
const listeners = {};
function element(tag) {
  return {
    tagName: (tag || 'div').toUpperCase(), children: [], style: {setProperty() {}},
    classList: {add() {}, remove() {}, toggle() {}, contains() { return false; }},
    appendChild(c) { this.children.push(c); return c; },
    removeChild() {},
    querySelector() { return null; }, querySelectorAll() { return []; },
    addEventListener() {}, getAttribute() { return null; }, setAttribute() {},
    hasAttribute() { return false; }, closest() { return null; },
    getBoundingClientRect() { return {left: 0, top: 0, width: 10, height: 10}; }
  };
}
const created = [];
global.document = {
  readyState: 'complete', body: element('body'),
  documentElement: {style: {setProperty() {}}},
  createElement(tag) { const e = element(tag); created.push(e); return e; },
  createDocumentFragment: element, createTextNode(t) { return {textContent: t}; },
  querySelector() { return null; }, querySelectorAll() { return []; },
  getElementById() { return null; },
  addEventListener(type, fn) { (listeners[type] = listeners[type] || []).push(fn); },
  removeEventListener() {}
};
global.window = {innerWidth: 1440, innerHeight: 900, USES_INDEX: {},
  localStorage: {getItem() { return null; }, setItem() {}}, addEventListener() {}};
global.location = {hash: '', pathname: ''};
global.sessionStorage = {getItem() { return null; }, removeItem() {}, setItem() {}};
eval(fs.readFileSync(process.argv[1], 'utf8'));
const attrs = {'data-tip-kind': 'requirement', 'data-tip-name': 'reqDeliver',
  'data-tip-short': 'REQ-1', 'data-tip-file': 'p/f.sysml', 'data-tip-line': '3'};
const a = element('a');
a.getAttribute = (k) => (k in attrs ? attrs[k] : null);
a.closest = (sel) => (sel.indexOf('a.src-ref') !== -1 ? a : null);
for (const fn of listeners.mouseover || []) fn({target: a, clientX: 5, clientY: 5});
const names = created.filter(e => e.className === 'tip-name').map(e => e.textContent);
if (names.indexOf('<REQ-1> reqDeliver') === -1) {
  throw new Error('tooltip names: ' + JSON.stringify(names));
}
"""
    result = subprocess.run(
        ["node", "-e", script, str(REPO_ROOT / "tools/sysml_html_viewer/viewer.js")],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def test_members_of_an_unparsed_brace_owner_get_the_nearest_parsed_ancestor(tmp_path):
    """The scanner does not index `perform ... {` and unnamed redefinitions
    (`attribute :>> featureToRender = ... {`). The members inside their
    braces get the nearest declaration that the scanner parses as parent,
    never a sibling that comes before the brace. The Ask evidence names the
    same owner and the same children."""
    from tools.sysml_html_viewer.ask_model import build_evidence

    f = tmp_path / "owners.sysml"
    f.write_text(
        "package P {\n"
        "  part def Chain {\n"
        "    port inPort : InPort;\n"
        "    perform flow : Flow {\n"
        "      in item x = inPort.x;\n"
        "    }\n"
        "    attribute :>> featureToRender = CT::constraintLanguage {\n"
        "      attribute constraintName = \"statement\";\n"
        "    }\n"
        "    port outPort : OutPort;\n"
        "  }\n"
        "  part def Other;\n"
        "}\n",
        encoding="utf-8",
    )
    mf = parse_file(f, tmp_path)
    index = build_member_index([mf])
    assert _parents(index) == {
        "P": ("", 0), "Chain": ("P", 1), "inPort": ("Chain", 2), "x": ("Chain", 2),
        "constraintName": ("Chain", 2), "outPort": ("Chain", 2), "Other": ("P", 1)}
    by_name = {m.name: m for m in mf.members}
    assert [c.name for c in by_name["Chain"].children] == [
        "inPort", "x", "constraintName", "outPort"]
    assert by_name["inPort"].children == []
    assert build_evidence(index["x"][0], [mf])["element"]["owner"] == "Chain"
    assert build_evidence(index["inPort"][0], [mf])["child_elements"] is None


def test_braces_in_comments_strings_and_names_do_not_count(tmp_path):
    """A brace in a comment, in a string or in a quoted name opens or closes
    nothing. A note (`//`, `//* ... */`) is no code either."""
    f = tmp_path / "text.sysml"
    f.write_text(
        "package P {\n"
        "  part def A {\n"
        "    doc /* an open brace { in a doc */\n"
        "    attribute s : String = \"}\";\n"
        "    // a note with a brace {\n"
        "    //* a multi-line note {\n"
        "     */\n"
        "    part x;\n"
        "  }\n"
        "  part 'odd { name' : T;\n"
        "  part y;\n"
        "}\n",
        encoding="utf-8",
    )
    mf = parse_file(f, tmp_path)
    assert [(m.name, m.depth) for m in mf.members] == [
        ("P", 1), ("A", 2), ("s", 3), ("x", 3), ("'odd { name'", 2), ("y", 2)]
    assert _parents(build_member_index([mf])) == {
        "P": ("", 0), "A": ("P", 1), "s": ("A", 2), "x": ("A", 2),
        "'odd { name'": ("P", 1), "odd { name": ("P", 1), "y": ("P", 1)}


def test_library_packages_and_their_members_are_indexed(tmp_path):
    """`library package` and `standard library package` declare packages.
    Their members are in the index with their parents, like the members of
    any other package."""
    f = tmp_path / "lib.sysml"
    f.write_text(
        "library package Lib {\n"
        "  package Defs {\n"
        "    attribute def Speed;\n"
        "  }\n"
        "  part def Vehicle {\n"
        "    attribute speed : Speed;\n"
        "  }\n"
        "}\n"
        "standard library package Std {\n"
        "  attribute def Real;\n"
        "}\n",
        encoding="utf-8",
    )
    mf = parse_file(f, tmp_path)
    index = build_member_index([mf])
    assert _parents(index) == {
        "Lib": ("", 0), "Defs": ("Lib", 1), "Speed": ("Defs", 2), "Vehicle": ("Lib", 1),
        "speed": ("Vehicle", 5), "Std": ("", 0), "Real": ("Std", 9)}
    assert {r.kind for name in ("Lib", "Defs", "Std") for r in index[name]} == {"package"}
    assert mf.file_doc == ""
    assert "Lib" not in {c.label for c in _walk(build_tree([mf]))}


def _walk(node):
    yield node
    for child in node.children:
        yield from _walk(child)


def test_a_named_binding_is_indexed_under_its_name(tmp_path):
    """`binding name bind a = b;` declares the binding `name`, also when its
    `bind` part is on the next line. That line continues the declaration and
    declares nothing. An unnamed `bind a = b;` stays a member under the name
    of its first end. A diagram connector with the name of the binding pairs
    with the binding."""
    from tools.sysml_html_viewer.svg_info import (
        extract_text_labels,
        resolve_connectors,
        resolve_labels,
    )

    f = tmp_path / "binding.sysml"
    f.write_text(
        "package P {\n"
        "  part a { part x; }\n"
        "  part b { part y; }\n"
        "  binding xToY\n"
        "    bind a.x = b.y;\n"
        "  binding direct bind a = b;\n"
        "  bind a = b;\n"
        "}\n",
        encoding="utf-8",
    )
    mf = parse_file(f, tmp_path)
    assert [(m.kind, m.name, m.line) for m in mf.members if m.kind in ("bind", "binding")] == [
        ("binding", "xToY", 4), ("binding", "direct", 6), ("bind", "a", 7)]
    index = build_member_index([mf])
    assert "a.x" not in index
    assert [(r.kind, r.parent_name) for r in index["xToY"]] == [("binding", "P")]

    svg = (
        '<svg>'
        '<polyline points="10,10 90,10" fill="none" stroke="#1A1A1A"/>'
        '<text x="45" y="8">xToY</text>'
        '</svg>'
    )
    resolved_list = resolve_labels(
        extract_text_labels(svg), index, "binding.sysml", "", svg)
    resolved = {li.label: li for li in resolved_list}
    connectors = resolve_connectors(svg, resolved, index, "binding.sysml", "")
    assert connectors["10,10 90,10"].name == "xToY"
    assert connectors["10,10 90,10"].kind == "binding"


def test_connection_definitions_are_indexed_under_their_name(tmp_path):
    """`connection def X` declares the connection definition X, not a
    connection usage with the name `def`."""
    f = tmp_path / "trace.sysml"
    f.write_text(
        "package Trace {\n"
        "  connection def DerivesFromNeed {\n"
        "    doc /* A requirement derives from a need. */\n"
        "  }\n"
        "  abstract connection def Assignment;\n"
        "  connection def FunctionAssignment :> Assignment;\n"
        "}\n",
        encoding="utf-8",
    )
    index = build_member_index([parse_file(f, tmp_path)])
    assert [(r.kind, r.parent_name, r.line, r.doc) for r in index["DerivesFromNeed"]] == [
        ("connection def", "Trace", 2, "A requirement derives from a need.")]
    assert [(r.kind, r.line) for r in index["Assignment"]] == [("connection def", 5)]
    assert [(r.kind, r.line) for r in index["FunctionAssignment"]] == [("connection def", 6)]
    assert "def" not in index


def test_a_keyword_after_the_kind_is_no_name(tmp_path):
    """`attribute redefines x = ...;` is an unnamed attribute that
    redefines x, like `attribute :>> x = ...;`: it declares no member with
    the name `redefines`. `part subsets x;` and `ref references x;` are
    unnamed too. `flow of T from a to b;` is an unnamed flow of T: like
    `objective`, it is listed under its keyword, not under the name `of`.
    A keyword is no source reference."""
    out = _site(tmp_path, {"k/k.sysml": (
        "package K {\n"
        "  use case def Brake {\n"
        "    attribute ucResult : String;\n"
        "  }\n"
        "  use case brake : Brake {\n"
        "    attribute redefines ucResult = \"stopped\";\n"
        "    part subsets parts;\n"
        "    ref references target;\n"
        "  }\n"
        "  flow of Payload from a.out to b.in;\n"
        "  attribute redefines ucResult = \"again\";\n"
        "}\n")})
    mf = parse_file(tmp_path / "textual-notation-of-model/packages/k/k.sysml", tmp_path)
    assert [(m.kind, m.name) for m in mf.members] == [
        ("package", "K"), ("use case def", "Brake"), ("attribute", "ucResult"),
        ("use case", "brake"), ("flow", "flow")]
    assert _source_links(out, "k/k.sysml", 11) == [("ucResult", "k.sysml", 3)]


def test_svg_label_context_resolution():
    """Compartment labels resolve via the current context element, and
    qualified expose labels resolve to their member, not the package."""
    from tools.sysml_html_viewer.svg_info import resolve_labels
    from tools.sysml_html_viewer.model_parse import ElementRef

    uc = ElementRef(
        name="'integrate ADAS'",
        kind="use case",
        doc="The use case doc.",
        rel_path="p/f.sysml",
        line=10,
        anchor="src-10",
        has_children=True,
    )
    obj_other = ElementRef(
        name="objective", kind="objective", rel_path="p/f.sysml", line=5,
        anchor="src-5", parent_name="OTHER", parent_line=3,
    )
    obj_inside = ElementRef(
        name="objective", kind="objective", doc="Inside objective doc.",
        rel_path="p/f.sysml", line=12, anchor="src-12",
        parent_name="'integrate ADAS'", parent_line=10,
    )
    index = {
        "'integrate ADAS'": [uc],
        "integrate ADAS": [uc],
        "objective": [obj_other, obj_inside],
    }
    labels = [
        "integrate ADAS : IntegrateADASWithVehiclePlatform",
        "objective",
        "doc The objective body text.",
        "actors",
        "expose OperationalContext::'integrate ADAS'",
    ]
    resolved = {li.label: li for li in resolve_labels(labels, index, "p/f.sysml", "p")}
    # qualified expose label resolves to the use case member, not a package
    assert resolved["expose OperationalContext::'integrate ADAS'"].name == "'integrate ADAS'"
    # objective picks the usage nested in the context element (with its doc)
    assert resolved["objective"].doc == "Inside objective doc."
    # heading and doc rows fall back to the context element
    assert resolved["actors"].name == "'integrate ADAS'"
    assert resolved["doc The objective body text."].name == "'integrate ADAS'"
    assert resolved["doc The objective body text."].doc == "The use case doc."


# Synthetic diagram: element boxes, each with a stereotype, a title and a
# doc row. Holder has members (the last element with members before the
# second box); plan has none; the third box has a title that does not
# resolve. Other has no box: its doc row is below its title in the same
# column.
_COMPARTMENT_SVG = (
    '<svg>'
    '<path d="M 10,10 H 200 V 100 H 10 Z" fill="#FFFFFF"/>'
    '<text x="100" y="20">«part def»</text>'
    '<text x="100" y="36">Holder</text>'
    '<text x="100" y="54">doc</text>'
    '<path d="M 10,110 H 200 V 200 H 10 Z" fill="#FFFFFF"/>'
    '<text x="100" y="120">«part»</text>'
    '<text x="100" y="136">plan : Plan</text>'
    '<text x="100" y="154">doc</text>'
    '<text x="20" y="170">doc The plan of the review.</text>'
    '<path d="M 10,210 H 200 V 300 H 10 Z" fill="#FFFFFF"/>'
    '<text x="100" y="220">«part»</text>'
    '<text x="100" y="236">unknown : Unknown</text>'
    '<text x="100" y="254">doc</text>'
    '<text x="300" y="20">Other</text>'
    '<text x="300" y="40">doc</text>'
    '</svg>'
)


def _compartment_index():
    from tools.sysml_html_viewer.model_parse import ElementRef

    refs = [
        ElementRef(name="Holder", kind="part def", doc="The holder.", rel_path="p/f.sysml",
                   line=1, anchor="src-1", has_children=True),
        ElementRef(name="plan", kind="part", doc="The plan.", rel_path="p/f.sysml",
                   line=5, anchor="src-5"),
        ElementRef(name="Other", kind="part def", doc="The other.", rel_path="p/f.sysml",
                   line=9, anchor="src-9"),
    ]
    return {r.name: [r] for r in refs}


def test_a_compartment_row_resolves_to_the_title_of_its_box():
    """A compartment row (`doc`, `doc text`, `attributes`, `subject`, ...)
    belongs to the element whose box contains it: the title of the box, the
    topmost text in the box that is no stereotype. A row in no box belongs
    to the title above it in the same column. If the title does not
    resolve, the row resolves to nothing. The last element with members
    before the row is not its owner."""
    resolved = svg_info.resolve_labels(
        svg_info.extract_text_labels(_COMPARTMENT_SVG), _compartment_index(),
        "p/f.sysml", "p", _COMPARTMENT_SVG)
    by_position = {(li.x, li.y): li.name for li in resolved}
    assert by_position[(100, 54)] == "Holder"
    assert by_position[(100, 154)] == "plan"
    assert by_position[(20, 170)] == "plan"
    assert by_position[(300, 40)] == "Other"
    assert (100, 254) not in by_position


def test_a_compartment_row_has_no_entry_under_its_text(tmp_path):
    """Many rows have the same text (`doc`). The hover data has a row only
    under its position, never under its text: under the text, a row without
    its own entry would show the tooltip of another row."""
    from tools.sysml_html_viewer.model_parse import ModelFile, ViewInfo
    from tools.sysml_html_viewer.render import _svg_hover_json

    mf = ModelFile(path=tmp_path / "f.sysml", rel_path="p/f.sysml")
    payload = json.loads(_svg_hover_json(
        _COMPARTMENT_SVG, ViewInfo(name="v"), mf, _compartment_index(), "").replace("<\\/", "</"))
    assert "doc" not in payload and "doc The plan of the review." not in payload
    assert payload["Holder"]["name"] == "Holder"
    assert payload["positions"]["100,154"]["name"] == "plan"
    assert "100,254" not in payload["positions"]



def test_bind_kind_parsed(tmp_path):
    """`bind a = b;` and `bind a.b = c;` parse as members (BindingConnector
    usages are first-class relationships in SysML v2)."""
    from tools.sysml_html_viewer.model_parse import build_member_index, parse_file

    f = tmp_path / "bind.sysml"
    f.write_text(
        "package P {\n"
        "  part x;\n"
        "  part y;\n"
        "  bind x = y;\n"
        "  bind a.b = c;\n"
        "}\n",
        encoding="utf-8",
    )
    mf = parse_file(f, tmp_path)
    binds = [m for m in mf.members if m.kind == "bind"]
    assert [m.name for m in binds] == ["x", "a.b"]
    index = build_member_index([mf])
    # the part declared earlier still resolves first for plain labels
    assert index["x"][0].kind == "part"
    assert any(r.kind == "bind" for r in index["x"])
    # the dotted bind is indexed under its full path
    assert index["a.b"][0].kind == "bind"


def test_diagram_boxes_and_bind_connectors(tmp_path):
    """Element-box paths carry the box owner's tooltip, and connector
    pairing prefers a same-name bind over a port (the label resolves to
    the port first, but the connection the diagram draws is the bind)."""
    out = tmp_path / "site"
    generate(FIXTURE, out, ["textual-notation-of-model/packages"])
    page = (
        out
        / "pages"
        / "textual-notation-of-model/packages/features/fixture/fixture_feature.sysml.html"
    ).read_text(encoding="utf-8")
    boxes = {}
    connectors = {}
    for m in re.finditer(r'<script[^>]*application/json[^>]*>(.*?)</script>', page, re.S):
        data = json.loads(m.group(1).replace("<\\/", "</"))
        boxes.update(data.get("boxes", {}))
        connectors.update(data.get("connectors", {}))
    # the white rounded box path pairs with the part label inside it
    assert boxes, "no element boxes resolved"
    assert any(v["name"] == "boxPart" and v["kind"] == "part" for v in boxes.values())
    # the small white port glyph pairs with its port label
    assert any(v["name"] == "signalIn" and v["kind"] == "port" for v in boxes.values())
    # the polyline labeled signalBridge pairs with the BIND, not the port
    bridge = [v for v in connectors.values() if v["name"] == "signalBridge"]
    assert bridge and bridge[0]["kind"] == "bind"


def test_positional_disambiguation():
    """Same-name ports on different parts resolve by label position: the
    label near the observer's port glyph resolves to the observer port,
    the label near the bundle's glyph to the bundle port."""
    from tools.sysml_html_viewer.svg_info import extract_text_labels, resolve_labels
    from tools.sysml_html_viewer.model_parse import ElementRef

    svg = (
        "<svg>"
        '<path d="M 100,50 H 300 A 6,6 0 0 1 306,56 V 200 A 6,6 0 0 1 300,206'
        ' H 100 A 6,6 0 0 1 94,200 V 56 A 6,6 0 0 1 100,50 Z" fill="#FFFFFF"/>'
        '<text x="120" y="80">^observer : AAOSVehicleSpeedObserver</text>'
        '<path d="M 400,40 H 800 A 6,6 0 0 1 806,46 V 220 A 6,6 0 0 1 800,226'
        ' H 400 A 6,6 0 0 1 394,220 V 46 A 6,6 0 0 1 400,40 Z" fill="#FFFFFF"/>'
        '<text x="420" y="60">cuttlefishGuest : AAOSVehicleSpeedServiceBundle</text>'
        '<path d="M 90,150 H 104 V 164 H 90 V 150 Z" fill="#FFFFFF"/>'
        '<text x="60" y="160">^structuredLogcatOut</text>'
        '<path d="M 796,150 H 810 V 164 H 796 V 150 Z" fill="#FFFFFF"/>'
        '<text x="820" y="160">^structuredLogcatOut</text>'
        "</svg>"
    )
    observer = ElementRef(
        name="observer", kind="part", rel_path="p/f.sysml", line=448, anchor="src-448",
        parent_name="cuttlefishGuest", parent_line=440,
    )
    bundle = ElementRef(
        name="cuttlefishGuest", kind="part", rel_path="p/f.sysml", line=458, anchor="src-458",
    )
    observer_port = ElementRef(
        name="structuredLogcatOut", kind="port", rel_path="p/f.sysml", line=455,
        anchor="src-455", parent_name="AAOSVehicleSpeedObserver", parent_line=448,
    )
    bundle_port = ElementRef(
        name="structuredLogcatOut", kind="port", rel_path="p/f.sysml", line=465,
        anchor="src-465", parent_name="AAOSVehicleSpeedServiceBundle", parent_line=458,
    )
    index = {
        "observer": [observer],
        "cuttlefishGuest": [bundle],
        "structuredLogcatOut": [observer_port, bundle_port],
    }
    resolved = resolve_labels(
        extract_text_labels(svg), index, "p/f.sysml", "p", svg
    )
    by_x = {li.x: li for li in resolved if li.name == "structuredLogcatOut"}
    assert by_x[60.0].line == 455, "observer-side label must resolve to the observer port"
    assert by_x[820.0].line == 465, "bundle-side label must resolve to the bundle port"


def test_connector_shapes_and_relationship_labels_are_resolved():
    """Every semantic connector primitive is hoverable, regardless of stroke
    color, while nearby part labels do not turn separator lines into fake
    relationships."""
    from tools.sysml_html_viewer.svg_info import (
        extract_text_labels,
        resolve_connectors,
        resolve_labels,
    )
    from tools.sysml_html_viewer.model_parse import ElementRef

    svg = (
        '<svg>'
        '<polyline points="10,10 90,10" fill="none" stroke="#1A1A1A"/>'
        '<line x1="10" y1="30" x2="90" y2="30" stroke="#336680"/>'
        '<path d="M 10,50 H 50 V 70 H 90" fill="none" stroke="#1A1A1A"/>'
        '<polyline points="10,90 90,90" fill="none" stroke="#336680"/>'
        '<text x="45" y="8">blueConnection</text>'
        '<text x="45" y="28">lineFlow</text>'
        '<text x="45" y="48">pathBinding</text>'
        '<text x="45" y="88">nearbyPart</text>'
        '</svg>'
    )
    refs = [
        ElementRef(name="blueConnection", kind="connection", rel_path="p/f.sysml", line=1, anchor="src-1"),
        ElementRef(name="lineFlow", kind="flow", rel_path="p/f.sysml", line=2, anchor="src-2"),
        ElementRef(name="pathBinding", kind="bind", rel_path="p/f.sysml", line=3, anchor="src-3"),
        ElementRef(name="nearbyPart", kind="part", rel_path="p/f.sysml", line=4, anchor="src-4"),
    ]
    index = {r.name: [r] for r in refs}
    resolved_list = resolve_labels(
        extract_text_labels(svg), index, "p/f.sysml", "p", svg
    )
    resolved = {li.label: li for li in resolved_list}
    resolved_pos = {f"{li.x:g},{li.y:g}": li for li in resolved_list}
    connectors = resolve_connectors(
        svg, resolved, index, "p/f.sysml", "p", resolved_pos=resolved_pos
    )

    assert connectors["10,10 90,10"].name == "blueConnection"
    assert connectors["line:10,30,90,30"].name == "lineFlow"
    assert connectors["path:M 10,50 H 50 V 70 H 90"].name == "pathBinding"
    assert "10,90 90,90" not in connectors


def test_connector_resolution_reassigns_competing_labels():
    """A second relationship label gets the next-nearest unused shape."""
    from tools.sysml_html_viewer.svg_info import (
        extract_text_labels,
        resolve_connectors,
        resolve_labels,
    )
    from tools.sysml_html_viewer.model_parse import ElementRef

    svg = (
        '<svg>'
        '<polyline points="10,10 90,10" fill="none" stroke="#1A1A1A"/>'
        '<polyline points="10,20 90,20" fill="none" stroke="#1A1A1A"/>'
        '<text x="50" y="11">firstFlow</text>'
        '<text x="50" y="12">secondFlow</text>'
        '</svg>'
    )
    refs = {
        "firstFlow": [ElementRef(name="firstFlow", kind="flow", rel_path="p/f.sysml", line=1)],
        "secondFlow": [ElementRef(name="secondFlow", kind="flow", rel_path="p/f.sysml", line=2)],
    }
    resolved_list = resolve_labels(extract_text_labels(svg), refs, "p/f.sysml", "p", svg)
    resolved = {li.label: li for li in resolved_list}
    positions = {f"{li.x:g},{li.y:g}": li for li in resolved_list}
    connectors = resolve_connectors(svg, resolved, refs, "p/f.sysml", "p", resolved_pos=positions)
    assert {li.name for li in connectors.values()} == {"firstFlow", "secondFlow"}


def test_connector_resolution_groups_duplicate_declaration_labels():
    """Repeated printed labels for one declaration do not consume extra shapes."""
    from tools.sysml_html_viewer.svg_info import (
        extract_text_labels,
        resolve_connectors,
        resolve_labels,
    )
    from tools.sysml_html_viewer.model_parse import ElementRef

    svg = (
        '<svg>'
        '<polyline points="10,10 90,10" fill="none" stroke="#1A1A1A"/>'
        '<polyline points="10,20 90,20" fill="none" stroke="#1A1A1A"/>'
        '<text x="50" y="11">sameFlow</text>'
        '<text x="50" y="12">sameFlow</text>'
        '</svg>'
    )
    ref = ElementRef(name="sameFlow", kind="flow", rel_path="p/f.sysml", line=1)
    resolved_list = resolve_labels(
        extract_text_labels(svg), {"sameFlow": [ref]}, "p/f.sysml", "p", svg
    )
    resolved = {li.label: li for li in resolved_list}
    positions = {f"{li.x:g},{li.y:g}": li for li in resolved_list}
    connectors = resolve_connectors(
        svg, resolved, {"sameFlow": [ref]}, "p/f.sysml", "p", resolved_pos=positions
    )
    assert len(connectors) == 1


def test_connector_shape_inventory_excludes_box_paths():
    """Rounded element boxes are not relationship hit targets even when a
    nearby relationship label makes a broad geometric search possible."""
    from tools.sysml_html_viewer.svg_info import _connector_polylines

    svg = (
        '<svg>'
        '<path d="M 10,10 H 90 V 90 H 10 Z" fill="#FFFFFF" stroke="#1A1A1A"/>'
        '<path d="M 10,50 H 90" fill="none" stroke="#1A1A1A"/>'
        '</svg>'
    )
    shapes = _connector_polylines(svg)
    assert [key for key, _ in shapes] == ["path:M 10,50 H 90"]


def test_hover_json_preserves_duplicate_label_identity(tmp_path):
    """Two same-text labels keep different positional tooltip targets."""
    out = tmp_path / "site"
    generate(FIXTURE, out, ["textual-notation-of-model/packages"])
    page = (
        out
        / "pages"
        / "textual-notation-of-model/packages/features/fixture/fixture_feature.sysml.html"
    ).read_text(encoding="utf-8")
    payloads = []
    for m in re.finditer(r'<script[^>]*application/json[^>]*>(.*?)</script>', page, re.S):
        payloads.append(json.loads(m.group(1).replace("<\\/", "</")))
    diagram = next(p for p in payloads if "positions" in p)
    signal_positions = [
        value for value in diagram["positions"].values()
        if value["name"] == "signalIn"
    ]
    assert signal_positions
    assert all(item["line"] for item in signal_positions)


def test_uses_index_generated(tmp_path):
    """The site carries a reverse index (declaration -> views whose diagram
    shows it), every page loads it, and fixture elements used in the
    fixture view appear in it."""
    out = tmp_path / "site"
    generate(FIXTURE, out, ["textual-notation-of-model/packages"])
    uses_js = (out / "assets" / "uses-index.js").read_text(encoding="utf-8")
    assert uses_js.startswith("window.USES_INDEX = ")
    data = json.loads(uses_js[len("window.USES_INDEX = "):-1])
    # FixtureSystem appears in the fixtureStructureView diagram
    hit = [
        (key, u)
        for key, us in data.items()
        for u in us
        if u["v"] == "fixtureStructureView" and "fixture_feature.sysml:" in key
    ]
    assert hit, "fixtureStructureView not indexed"
    assert any(u["a"].startswith("view-fixture") for _, u in hit)
    # every page loads the index asset with the content stamp
    index = (out / "index.html").read_text(encoding="utf-8")
    assert re.search(r'<script src="assets/uses-index\.js\?v=[0-9a-f]{10}"></script>', index)
    file_page = (
        out
        / "pages"
        / "textual-notation-of-model/packages/features/fixture/fixture_feature.sysml.html"
    ).read_text(encoding="utf-8")
    assert 'window.VIEWER_PREFIX = "' in file_page
    assert 'src="../../../../../assets/uses-index.js?v=' in file_page


def test_tree_filters(tmp_path):
    """The tree pane carries kind/SAF-domain/SAF-aspect/viewpoint filters
    derived from the model, and every tree node carries the data-*
    attributes the filters operate on."""
    out = tmp_path / "site"
    generate(FIXTURE, out, ["textual-notation-of-model/packages"])
    index = (out / "index.html").read_text(encoding="utf-8")

    # four filter selects in the tree pane
    for sid in ("kindFilter", "domainFilter", "aspectFilter", "viewpointFilter"):
        assert f'id="{sid}"' in index, f"missing {sid}"
    # kind options come from the tree (members, views, files, dirs)
    for opt in ("part def", "view", "viewpoint def", "file", "dir"):
        assert f'<option value="{opt}">{opt} (' in index, f"missing kind count {opt}"
    # SAF options come from the viewpoint def's doc comment
    assert '<option value="Fixture">Fixture (' in index
    assert '<option value="Test &amp; Sample">Test &amp; Sample (' in index
    assert '<option value="FixtureViewpoint">FixtureViewpoint (' in index
    assert 'id="clearFilters"' in index

    # view node carries kind + viewpoint + SAF domain/aspect attrs
    assert re.search(
        r'<details class="tree-node tree-file"[^>]*>.*?'
        r'data-kind="view" data-vp="FixtureViewpoint" '
        r'data-domain="Fixture" data-aspect="Test &amp; Sample"',
        index,
        re.S,
    ), "view node lacks SAF data attributes"
    # member and dir/file nodes carry their kind
    assert re.search(r'data-kind="part def"', index)
    assert re.search(r'data-kind="file"', index)
    assert re.search(r'data-kind="dir"', index)


def _collect_links(html: str) -> list[str]:
    hrefs = re.findall(r'href="([^"]+)"', html)
    srcs = re.findall(r'src="([^"]+)"', html)
    return hrefs + srcs


def test_generated_ask_labels_do_not_claim_authority(tmp_path):
    out = tmp_path / "site"
    assert generate(FIXTURE, out, ["textual-notation-of-model/packages"]) == 0
    for relative in ("index.html", "assets/viewer.js"):
        content = (out / relative).read_text(encoding="utf-8")
        assert "(element-grounded query)" in content
        assert "(authoritative query)" not in content


def test_generate_site_and_links(tmp_path):
    """Generate the site from the fixture; every relative link must resolve."""
    out = tmp_path / "site"
    rc = generate(FIXTURE, out, ["textual-notation-of-model/packages"])
    assert rc == 0
    pages = sorted(out.rglob("*.html"))
    assert len(pages) >= 3  # index + dir page(s) + file page
    # index exists and contains the tree
    index = (out / "index.html").read_text(encoding="utf-8")
    assert "DE4SDV systems model" in index
    assert "fixture_feature.sysml" in index
    # file page: view section with embedded SVG and placeholder matrix view
    file_page = (
        out
        / "pages"
        / "textual-notation-of-model/packages/features/fixture/fixture_feature.sysml.html"
    )
    html = file_page.read_text(encoding="utf-8")
    assert 'id="view-fixtureStructureView"' in html
    assert "diagram-fixtureStructureView.svg" in html
    assert 'id="view-fixtureMatrixView"' in html
    assert "No committed diagram" in html
    assert "quoted part" in html
    # all relative links resolve (strip #fragments, skip external/mailto)
    for page in pages:
        text = page.read_text(encoding="utf-8")
        for link in _collect_links(text):
            if link.startswith(("http://", "https://", "mailto:")):
                continue
            path_part = link.split("#", 1)[0].split("?", 1)[0]
            if not path_part:
                continue
            target = (page.parent / path_part).resolve()
            assert target.exists(), f"broken link {link!r} from {page.name}"


def test_generate_deterministic(tmp_path):
    out1 = tmp_path / "site1"
    out2 = tmp_path / "site2"
    assert generate(FIXTURE, out1, ["textual-notation-of-model/packages"]) == 0
    assert generate(FIXTURE, out2, ["textual-notation-of-model/packages"]) == 0
    files1 = {p.relative_to(out1).as_posix() for p in out1.rglob("*.html")}
    files2 = {p.relative_to(out2).as_posix() for p in out2.rglob("*.html")}
    assert files1 == files2
    for rel in files1:
        a = (out1 / rel).read_bytes()
        b = (out2 / rel).read_bytes()
        assert a == b, f"non-deterministic output for {rel}"

def test_requirements_browser_page(tmp_path):
    """The needs & requirements browser page exists on every build with the
    search/filter controls; on the real model it carries all record cards,
    kind filter chips, and the embedded trace JSON."""
    out = tmp_path / "site"
    generate(FIXTURE, out, ["textual-notation-of-model/packages"])
    page = (out / "requirements.html").read_text(encoding="utf-8")
    assert 'id="reqSearch"' in page
    assert "req-filter" in page
    assert 'id="reqTraceData"' in page
    # the fixture's requirement usage gets a card even without a controlled ID
    assert "req-card" in page
    # index header links to the browser page
    index = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="requirements.html"' in index

    # real model: full record inventory on the page
    out2 = tmp_path / "site-real"
    generate(REPO_ROOT, out2, ["textual-notation-of-model/packages"])
    real = (out2 / "requirements.html").read_text(encoding="utf-8")
    for rid in ("NEED-MW-005", "REQ-MW-001", "N-AEBS-001", "EC-AEBS-009B-01"):
        assert f'id="req-{rid}"' in real, f"missing card {rid}"
    # kind filter chips for the kinds present in the model
    for kind in ("need", "requirement", "evidence contract"):
        assert f'data-kind="{kind}"' in real
    # trace links between records resolve to existing card anchors
    m = re.search(
        r'<script type="application/json" id="reqTraceData">(.*?)</script>',
        real, re.S,
    )
    traces = json.loads(m.group(1))
    assert traces, "trace network empty"
    card_ids = set(re.findall(r'data-id="([^"]+)"', real))
    for src, targets in traces.items():
        assert src in card_ids
        for tgt in targets:
            assert tgt in card_ids, f"dangling trace {src} -> {tgt}"

def test_requirements_records_extraction():
    """Real model: needs/requirements/ACs/ECs/claims extracted with IDs,
    statements, subjects, and a resolvable trace network."""
    from tools.sysml_html_viewer.requirements_data import (
        build_trace_links,
        collect_requirement_records,
    )
    files = load_model(REPO_ROOT, ["textual-notation-of-model/packages"])
    records = collect_requirement_records(files)
    assert len(records) > 80  # the model carries 100+ requirement-usage records
    by_id = {r.rid: r for r in records if r.rid}
    # the middleware and AEBS slices are present with their controlled IDs
    for rid in ("NEED-MW-005", "REQ-MW-001", "N-AEBS-001", "REQ-AEBS-001",
                "EC-AEBS-009B-01"):
        assert rid in by_id, f"missing record {rid}"
    # needs vs requirements classified by ID prefix
    assert by_id["NEED-MW-005"].kind == "need"
    assert by_id["REQ-MW-001"].kind == "requirement"
    # statements and subjects come from the model text
    assert by_id["REQ-MW-001"].statement.startswith("Each SDV product-line member product")
    assert "platformSoftware" in by_id["NEED-MW-005"].subject
    assert "platformEngineer" in by_id["NEED-MW-005"].stakeholders
    # trace network is bidirectional and resolvable
    links = build_trace_links(records)
    assert "N-AEBS-008" in links.get("REQ-AEBS-005", [])
    assert "REQ-AEBS-005" in links.get("N-AEBS-008", [])



def test_tree_element_nodes_carry_ask_identity_attrs(model_files):
    """Right-click menu identity: declared member and view tree nodes carry
    data-tip-* model identity (name/kind/file/line); dir and file nodes
    must not."""
    from tools.sysml_html_viewer.render import node_data_attrs, render_tree

    tree = build_tree(model_files)
    element_attrs = []
    html = render_tree(tree, "")

    import re
    # every node with an href pointing at a declaration line or view anchor
    # must carry the full identity attribute set
    for m in re.finditer(r"<(details|li) class=\"tree-node[^\"]*\"([^>]*)>", html):
        attrs = m.group(2)
        href_line = 'href="pages/' in attrs or True  # hrefs live on <a> inside
        # classify: element nodes are those whose data-kind is not dir/file/root
        kind = re.search(r'data-kind="([^"]+)"', attrs)
        if not kind or kind.group(1) in ("dir", "file", "root"):
            assert "data-tip-name" not in attrs, (kind, attrs)
            continue
        # declared member or view node
        assert 'data-tip-name="' in attrs, (kind, attrs)
        assert 'data-tip-file="textual-notation-of-model/' in attrs, (
            kind, attrs
        )
        assert 'data-tip-line="' in attrs, (kind, attrs)
        element_attrs.append(attrs)
    assert element_attrs, "no element tree nodes rendered"


def test_line_offset_matches_linear_line_start() -> None:
    from tools.sysml_html_viewer.model_parse import (
        _build_line_starts,
        _line_offset,
        _line_start,
    )

    for sample in ("", "one", "a\nb\nc", "\n\nfoo\nbar\n", "x\ny"):
        starts = _build_line_starts(sample)
        for line in range(0, sample.count("\n") + 5):
            assert _line_offset(starts, len(sample), line) == _line_start(sample, line)


def test_requirements_data_handles_short_names_subset_subjects_and_ask_model(tmp_path: Path) -> None:
    from tools.sysml_html_viewer.ask_model import build_method_context, resolve_element
    from tools.sysml_html_viewer.model_parse import build_member_index, parse_file
    from tools.sysml_html_viewer.requirements_data import collect_requirement_records

    pkg = tmp_path / "sample_reqs.sysml"
    pkg.write_text(
        "package SampleReqs {\n"
        "  part def SampleSystem {}\n"
        "  part sampleSystem : SampleSystem {}\n"
        "  requirement <'NEED-SMP-001'> needOne : StakeholderNeedCandidate {\n"
        "    doc /* See GAP-SMP-001 draft note. */\n"
        "    subject platformAlias :> SampleReqs::sampleSystem;\n"
        "    require constraint statement { language \"English\" /* Need statement. */ }\n"
        "  }\n"
        "  requirement <'EC-009D-01'>evidenceContractNoSpace : EvidenceContract {\n"
        "    subject sampleSystem : SampleSystem;\n"
        "    require constraint statement { language \"English\" /* Contract statement. */ }\n"
        "  }\n"
        "}\n",
        encoding="utf-8",
    )
    files = [parse_file(pkg, tmp_path)]
    records = {r.rid: r for r in collect_requirement_records(files)}
    assert set(records) == {"NEED-SMP-001", "EC-009D-01"}
    assert records["NEED-SMP-001"].kind == "need"
    assert records["NEED-SMP-001"].status == ""
    assert records["NEED-SMP-001"].subject_type == "sampleSystem"
    assert records["EC-009D-01"].name == "evidenceContractNoSpace"

    ref, _ = resolve_element(build_member_index(files), "sampleSystem")
    assert ref is not None
    ctx = build_method_context(ref, files)
    rids = {entry["id"] for entry in ctx.get("requirement_subject_of", [])}
    assert {"NEED-SMP-001", "EC-009D-01"} <= rids
