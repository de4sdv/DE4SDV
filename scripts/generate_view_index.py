#!/usr/bin/env python3
"""Generate a documented view inventory for a SysML v2 package folder.

Scans every .sysml file under the given folder, extracts each declared
`view` block (viewpoint, framed concerns, expose targets, depth, render
hint), and writes a human-readable index that explains the view and maps it
to the rendered artifact used by the privileged Syside validation workflow
(`syside viz view`).

Self-contained: no dependency on the view editor package, so it runs on
any branch.

Usage:
    python scripts/generate_view_index.py \
        textual-notation-of-model/packages/shared-assets/platform-software
"""
from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ViewSpec:
    name: str
    view_type: str = ""
    viewpoint: str = ""
    viewpoint_type: str = ""
    concerns: dict[str, str] = field(default_factory=dict)
    exposes: list[str] = field(default_factory=list)
    depth: str = ""
    render: str = ""

    @property
    def concern(self) -> str:
        """First own frame, for parity with the HTML viewer's singular field."""
        return next(iter(self.concerns), "")

    @property
    def explanation(self) -> str:
        return next(iter(self.concerns.values()), "Shows the model elements selected by this view.")


CONCERN_EXPLANATIONS = {
    "aebsAssuranceStakeholderNeedsConcern": (
        "Lists AEBS stakeholder needs for operational boundaries, product-line "
        "classification, regulatory assumptions and verification and validation planning."
    ),
    "conceptualFunctionMappingConcern": (
        "Maps functional responsibilities to the conceptual system elements "
        "that perform them."
    ),
    "conceptualInternalExchangeConcern": (
        "Shows the typed exchanges between conceptual system elements and "
        "their boundary interfaces."
    ),
    "conceptualStructureConcern": (
        "Shows the conceptual system boundary, its responsibilities, and its "
        "internal decomposition."
    ),
    "functionalBehaviorConcern": (
        "Shows the functional actions and the behavior chain used to realize "
        "the feature intent."
    ),
    "functionalInterfaceConcern": (
        "Shows the functional boundary interfaces and the information items "
        "they exchange."
    ),
    "physicalContextConcern": (
        "Shows the physical system of interest together with the external "
        "context used for this engineering slice."
    ),
    "physicalExchangeTypeConcern": (
        "Catalogues the physical exchange types used at the modeled boundary."
    ),
    "physicalInterfaceConcern": (
        "Shows the physical interfaces and typed items used by the selected "
        "realization."
    ),
    "physicalLogicalItemMappingConcern": (
        "Maps logical information items to the physical exchange items that "
        "carry them."
    ),
    "physicalLogicalMappingConcern": (
        "Maps logical responsibilities to the physical elements selected to "
        "realize them."
    ),
    "physicalStructureConcern": (
        "Shows the selected physical or software parts and their structural "
        "decomposition."
    ),
    "requirementTraceConcern": (
        "Shows the requirement set and its trace links to needs, behavior, or "
        "architecture."
    ),
    "stakeholderNeedsConcern": (
        "Lists the stakeholder needs that frame the feature and its engineering "
        "obligations."
    ),
    "visualizationFunctionExchangeConcern": (
        "Shows how visualization functions exchange observation and evidence "
        "information."
    ),
    "visualizationFunctionMappingConcern": (
        "Maps visualization requirements to the functions that address them."
    ),
    "visualizationFunctionStructureConcern": (
        "Shows the functional decomposition of the engineering visualization "
        "chain."
    ),
    "visualizationLogicalExchangeConcern": (
        "Shows the six exchanges inside the visualization instrument. "
        "The source connections from the native AEB and the coordinator "
        "belong to the enclosing observation context."
    ),
    "visualizationLogicalStructureConcern": (
        "Shows the logical roles that collect, transport, present, and retain "
        "visualization evidence."
    ),
    "visualizationNeedsConcern": (
        "Lists the stakeholder needs that justify the engineering visualization "
        "slice."
    ),
    "visualizationPhysicalExchangeConcern": (
        "Shows the exchanges across the selected physical visualization "
        "realization."
    ),
    "visualizationPhysicalStructureConcern": (
        "Shows the deployed parts that implement the visualization evidence "
        "chain."
    ),
    "visualizationProvenanceMappingConcern": (
        "Maps logical visualization responsibilities to their selected physical "
        "realization."
    ),
    "visualizationRequirementTraceConcern": (
        "Shows how visualization requirements trace to needs and downstream "
        "architecture."
    ),
}


DIAGRAM_PUBLICATION_GAPS = {
    "aebsVisualizationFunctionInternalExchangeView": (
        "Withheld because the validated SVG contains only the view frame and "
        "expose rows; no exchange topology or endpoints materialized."
    ),
    "aebsVisualizationFunctionRequirementMappingView": (
        "Withheld because the validated native grid export reported no rows or "
        "columns. The model view remains authoritative, but the native diagram "
        "frame is not a usable mapping matrix."
    ),
}


KNOWN_PRESENTATION_NOTES = {
    "aebsPhysicalSoftwareDelegationView": (
        "Read each pair of `«end»` labels under `=` as one port binding. "
        "The thirteen pairs link the boundary ports to `aebNode`. "
        "They are not additional message paths."
    ),
    "aebsSystemInternalExchangeView": (
        "The `=` labels mark nine boundary bindings. The `«flow»` labels "
        "identify 17 internal flows by payload type. For direction and exact "
        "endpoints, read the `flow` statements in `VehicleTargetAEBSLogicalSystem`."
    ),
    "aebsSimulationPhysicalStructureView": (
        "The tree lists some ports without their types. Repeated rows within a part "
        "show the same declared port, not additional interfaces. The tree omits connections, "
        "port bindings and allocation boxes. Use the internal exchange view for "
        "candidate wiring, the context exchange view for bench crossings and "
        "the two matrices for mappings."
    ),
    "aebsSimulationPhysicalInternalExchangeView": (
        "Follow the ten internal connections between the six parts. The boundary ports "
        "on the outer frame do not show connections to System 2. Read the `flow` "
        "statements for direction and payload."
    ),
    "aebsExecutionEnvironmentAssuranceView": (
        "The tree omits the host binding. The source binds `candidateVehicleSystem1.host` "
        "to `executionEnvironment`. The later inspection is separate from the historical run."
    ),
    "aaosSdvBoundaryView": (
        "The parts compartment of `SDVCoreBoundary` lists `platformSoftware` "
        "like the other parts, without the `ref` keyword. In the source it is a "
        "reference (`ref part`) to guest operating-system content. In the "
        "configured member `MW-CONFIG-001`, the platform stack owns that content "
        "as its guest operating system."
    ),
    "aebsVisualizationProductLineConfigurationView": (
        "Long qualified labels overlap in the current SysIDE layout; use the "
        "source and exposure list above for exact names."
    ),
    "aebsVisualizationProductModelAssemblyView": (
        "Long qualified labels overlap in the current SysIDE layout; use the "
        "source and exposure list above for exact names."
    ),
    "aebsPhysicalLogicalMappingView": (
        "The single-column grid is narrower than its title; the mapping cells "
        "remain readable at full size."
    ),
    "closedLoopDrivingOperationalContextView": (
        "SysIDE lists the actions of `closedLoopDrivingOperation` but does not "
        "draw the flows between them. The flows are modeled in the source, in "
        "the action definition `ClosedLoopDrivingOperation`: camera images and "
        "ego motion from the vehicle into planning, steering and acceleration "
        "commands to the vehicle, and the published plan, vehicle state and "
        "health to AAOS SDV, with no flow back into the loop."
    ),
    "closedLoopDrivingFunctionBreakdownView": (
        "SysIDE lists the items and the seven functions of "
        "`closedLoopDrivingFunctionalFlow` but does not draw the flows between "
        "them. The flows are modeled in the source, in the action definition "
        "`ClosedLoopDrivingFunctionalFlow`, and the requirements each function "
        "carries are in `closedLoopDrivingRequirementFunctionMappingView`."
    ),
    "driverAssistanceFunctionBreakdownView": (
        "SysIDE lists the items and the four functions of "
        "`driverAssistanceFunctionalFlow` but does not draw the flows between "
        "them. The flows are modeled in the source, in the action definition "
        "`DriverAssistanceFunctionalFlow`, and the requirements each function "
        "carries are in `driverAssistanceRequirementFunctionMappingView`."
    ),
    "eeVehicleNetworkFunctionBreakdownView": (
        "SysIDE lists the items and the seven functions of "
        "`vehicleNetworkFunctionalFlow` without drawing internal flows. "
        "The flows live in `VehicleNetworkFunctionalFlow`, and the "
        "requirement allocations live in "
        "`eeVehicleNetworkRequirementFunctionMatrixView`."
    ),
    "eeVehicleNetworkSystemProcessView": (
        "The diagram draws the six lanes, the vehicle-network action, and the "
        "five boundary flows between them. The timing, clock-offset, and "
        "stop-response sequence lives in `VehicleNetworkSystemProcess` "
        "documentation, whose rows the diagram hides."
    ),
    "hmiDisplayFunctionBreakdownView": (
        "SysIDE lists the items and the five functions of "
        "`hmiDisplayFunctionalFlow` but does not draw the flows between "
        "them. The flows are modeled in the source, in the action definition "
        "`HmiDisplayFunctionalFlow`, and the requirements each function "
        "carries are in `hmiDisplayRequirementFunctionMatrixView`."
    ),
    "hmiDisplaySystemProcessView": (
        "SysIDE draws the lanes of the process and the flows between them but "
        "prints no doc in this form: the times of the warning sequence and the "
        "sequence of an outage are in the docs of `HmiDisplaySystemProcess` and "
        "of its lanes."
    ),
    "oddMonitoringFunctionBreakdownView": (
        "SysIDE lists the items and the seven functions of "
        "`oddMonitoringFunctionalFlow` without drawing the internal flows. "
        "The flows live in `ODDMonitoringFunctionalFlow`, and the requirement "
        "allocations live in `oddMonitoringRequirementFunctionMatrixView`."
    ),
    "oddMonitoringSystemProcessView": (
        "The diagram draws the seven lanes, the runtime ODD monitor action, "
        "and the eight boundary flows between them. Zero flow touches "
        "`protectedAEBSPath`. The simulation-time deadlines, freshness limits, "
        "and recovery hysteresis sequence live in `ODDMonitoringSystemProcess` "
        "documentation, whose rows the diagram hides."
    ),
    "oddMonitoringPhysicalInternalExchangeView": (
        "The diagram draws the Eclipse S-CORE monitor chain from startup "
        "ruleset loading through observation ingress, compliance evaluation, "
        "engagement gating and one-way ODD status publication across "
        "`gatewayd`, `someipd`, `oddSDVCoreGuest` and `oddIVIGuest`. Inside "
        "`oddSDVCoreGuest`, the SDV Core platform stays compact and its two "
        "boundary bindings (`statusSomeIpIn` and `statusTopicOut`) render as "
        "`=` end boxes. The operating system, hypervisor and Launch Manager "
        "appear in `oddMonitoringPhysicalStructureView`."
    ),
    "platformAAOSSDVStructureView": (
        "SysIDE prints `adapter` and `aaosSdvBoundary` inside the parts "
        "compartment without the `ref` keyword. Both stay `ref part` usages "
        "in `platform_aaos_sdv_software_realization.sysml`."
    ),
    "platformAAOSSDVAdapterExchangeView": (
        "The adapter and AAOS SDV boundary are dashed `«ref part»` boxes owned "
        "by the configured member stack. Only the wired vehicle-speed path is "
        "exposed; remaining candidate edges are filtered with `AdapterExchangeExcluded`."
    ),
    "platformSCORELogicalMappingView": (
        "Cells show ↗ for every allocation; the two partial allocations are "
        "typed `PartialLogicalToPhysicalSoftwareRealization`."
    ),
    "platformSCORELayerExchangeView": (
        "SysIDE 0.10.3 draws the referenced S-CORE, SDV Core, and SDV Gateway "
        "containers alongside the integration layer. It omits five frame-path "
        "connections through referenced parts (`frameEventOverSCORECommunication`, "
        "`frameEventOverGatewayIPC`, `frameEventOverSOMEIPAcrossHypervisor`, "
        "`frameTopicPublishedByBroker`, `frameTopicOverDataTunnelAcrossVMs`); "
        "they stay authoritative in `platform_score_software_realization.sysml`."
    ),
    "vehiclePhysicalStructureView": (
        "Feature compartments are suppressed (`maxCompartmentEntries = 0`) "
        "because SysIDE lists bound `ref part` slots without the `ref` keyword "
        "and repeats shared targets. Ownership and bindings stay authoritative "
        "in the source."
    ),
}


QUALIFIED_NAME = r"[A-Za-z_][A-Za-z0-9_]*(?:::[A-Za-z_][A-Za-z0-9_]*)*"
# Quoted short names have already become underscores in _mask_non_code.
SHORT_NAME = r"(?:<\s*\w+\s*>\s*)?"
VIEW_RE = re.compile(
    rf"\bview\s+{SHORT_NAME}([A-Za-z_][A-Za-z0-9_]*)\s*(?::\s*({QUALIFIED_NAME}))?\s*\{{"
)
VIEWPOINT_RE = re.compile(
    rf"\bviewpoint\s+{SHORT_NAME}([A-Za-z_]\w*)\s*:\s*({QUALIFIED_NAME})\s*\{{"
)
FRAME_RE = re.compile(
    rf"\bframe\s+(?P<declaration>concern\s+)?(?P<name>{QUALIFIED_NAME}(?:\.\w+)*)"
    rf"\s*(?::\s*{QUALIFIED_NAME}\s*)?[;{{]"
)
PACKAGE_RE = re.compile(rf"\bpackage\s+{SHORT_NAME}({QUALIFIED_NAME})\s*\{{")
IMPORT_RE = re.compile(rf"\bimport\s+({QUALIFIED_NAME})::(\w+|\*)\s*;")
CONCERN_RE = re.compile(rf"\bconcern\s+{SHORT_NAME}(?!def\b)(\w+)\b[^;{{}}]*[;{{]")
DOC_RE = re.compile(r"\bdoc\b")
# Match multiline notes (//* ... */) before ordinary // line notes.
NON_CODE_RE = re.compile(r"""//?\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'""", re.S)
EXPOSE_RE = re.compile(r"\bexpose\s+([^;\n]+?)\s*;")
DEPTH_RE = re.compile(r"attribute\s+depth\s*=\s*(-?\d+)")
RENDER_RE = re.compile(r"render\s+([A-Za-z_][A-Za-z0-9_]*)")


def _mask_non_code(text: str) -> str:
    """Keep offsets so declarations can be paired with the original prose."""
    return NON_CODE_RE.sub(lambda m: (" " if m[0].startswith("/") else "_") * len(m[0]), text)


def _body(code: str, start: int) -> str:
    """Body after an opening brace, stopping at its matching close."""
    depth = 1
    for token in re.finditer(r"[{}]", code[start:]):
        depth += 1 if token[0] == "{" else -1
        if not depth:
            return code[start : start + token.start()]
    return ""


def _direct(pattern: re.Pattern, body: str):
    for match in pattern.finditer(body):
        if body.count("{", 0, match.start()) == body.count("}", 0, match.start()):
            yield match


def _clean_doc(text: str) -> str:
    lines = [re.sub(r"^\s*\*\s?", "", line).strip() for line in text.splitlines()]
    return re.sub(r"\s+", " ", " ".join(lines)).strip()


def _first_sentence(text: str) -> str:
    match = re.match(r"(.+?[.!?])(?:\s|$)", text)
    return match.group(1) if match else text


def _concern_doc(text: str, code: str, start: int) -> str:
    # A concern's doc can follow its subject and stakeholders.
    doc = next(_direct(DOC_RE, _body(code, start)), None)
    if doc:
        match = re.match(r"\s*/\*(.*?)\*/", text[start + doc.end():], re.S)
        if match:
            prose = _clean_doc(match[1])
            # Some framing docs open with scope-item IDs, not the question.
            prose = re.sub(r"^\w+InScope\b[^.]*\.\s+", "", prose)
            return _first_sentence(prose)
    return ""


def _scopes(text: str, code: str, owner: str = "", offset: int = 0):
    """Keep declaration offsets and package boundaries, including sibling packages in one file."""
    pieces = []
    pos = 0
    for package in _direct(PACKAGE_RE, code):
        start = package.end()
        body = _body(code, start)
        end = start + len(body)
        name = f"{owner}::{package[1]}" if owner else package[1]
        yield from _scopes(text[start:end], body, name, offset + start)
        # Do not let a parent discover views or docs inside its child packages.
        pieces.extend((code[pos:package.start()], " " * (end + 1 - package.start())))
        pos = end + 1
    yield owner, offset, text, "".join(pieces) + code[pos:]


def _concern_docs(text: str, code: str) -> dict[str, str]:
    docs = {}
    for match in _direct(CONCERN_RE, code):
        name = match[1]
        # An undocumented or ambiguous local name still shadows imports.
        if name in docs or match[0].endswith(";"):
            docs[name] = ""
        else:
            docs[name] = _concern_doc(text, code, match.end())
    return docs


def _providers(scopes, owners: set[str] | None = None) -> dict[str, dict[str, str]]:
    found = {}
    for name, _, text, code in scopes:
        if name and (owners is None or name in owners):
            # Never choose between duplicate package declarations by source order.
            found[name] = {} if name in found else _concern_docs(text, code)
    return found


def _fallback(concern: str) -> str:
    if concern in CONCERN_EXPLANATIONS:
        return CONCERN_EXPLANATIONS[concern]
    words = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", concern)
    words = re.sub(r"Concern$", "", words).lower().strip()
    return f"Shows the model elements selected to address the {words} concern."


def _external_concerns(folder: Path, owners: set[str]) -> dict[str, dict[str, str]]:
    """Read concern definitions, not views, from the other product and assurance folders."""
    folder = folder.resolve()
    roots = ("features", "shared-assets")
    if not owners or folder.parent.name not in roots or folder.parent.parent.name != "packages":
        return {}

    def sources():
        for root in roots:
            for path in (folder.parent.parent / root).glob("*/*.sysml"):
                if path.parent == folder or path.is_symlink() or path.parent.is_symlink():
                    continue
                text = path.read_text(encoding="utf-8")
                if any(owner.split("::", 1)[0] in text for owner in owners):
                    yield from _scopes(text, _mask_non_code(text))

    return _providers(sources(), owners)


def _import_candidates(scope: str, owner: str):
    """Look up the first segment in the nearest enclosing namespace first."""
    first = owner.split("::", 1)[0]
    while scope:
        yield f"{scope}::{first}", f"{scope}::{owner}"
        scope = scope.rpartition("::")[0]
    yield first, owner


def _visible_docs(
    scope: str, text: str, code: str, packages: dict[str, dict[str, str]], external: dict[str, dict[str, str]],
) -> tuple[dict[str, str], set[str]]:
    """Keep local precedence. Only named imports can cross folder boundaries."""
    local = _concern_docs(text, code)
    visible = dict(local)
    imported = set()
    for match in _direct(IMPORT_RE, code):
        relative, member = match.groups()
        # A nearer package hides the outer one even if the member is absent.
        owner = next((path for first, path in _import_candidates(scope, relative)
                      if first in packages or first in external or path in packages or path in external), relative)
        definitions = packages.get(owner, external.get(owner, {}))
        names = packages.get(owner, {}) if member == "*" else (member,)
        for name in names:
            if name in local:
                continue
            # A second named import is ambiguous even if its owner is unavailable.
            visible[name] = definitions.get(name, "") if name not in visible else ""
            # Named imports retain their meaning when a file moves into this
            # folder. An ambiguous name must not pick a nested declaration.
            if member != "*":
                imported.add(name)
    return visible, imported


def _single_explanation(text: str, code: str, name: str, inline: int | None) -> str:
    # Preserve the single-concern index's local opening-doc convention.
    start = inline
    if start is None:
        local = [m for m in _direct(CONCERN_RE, code) if m[1] == name]
        if len(local) != 1 or local[0][0].endswith(";"):
            return _fallback(name)
        start = local[0].end()
    doc = re.match(r"\s*doc\b", code[start:])
    if doc:
        match = re.match(r"\s*/\*(.*?)\*/", text[start + doc.end():], re.S)
        if match:
            return _first_sentence(_clean_doc(match[1]))
    return _fallback(name)


def _parse_view(
    text: str, code: str, view: re.Match, docs: dict[str, str], named_imports: set[str] | None = None,
) -> ViewSpec:
    block = _body(code, view.end())
    spec = ViewSpec(name=view[1], view_type=view[2] or "")
    # Keep both view-level frames and the frames of its own viewpoints in
    # source order, without borrowing frames from nested views.
    frames = [(frame.end(), frame) for frame in _direct(FRAME_RE, block)]
    for vp in _direct(VIEWPOINT_RE, block):
        if not spec.viewpoint:
            spec.viewpoint, spec.viewpoint_type = vp[1], vp[2]
        frames.extend(
            (vp.end() + frame.end(), frame)
            for frame in _direct(FRAME_RE, _body(block, vp.end()))
        )
    inline = None
    undocumented = set()
    for end, frame in sorted(frames):
        name = frame["name"]
        doc = docs.get(name)
        if frame[0].endswith("{"):
            start = view.end() + end
            if inline is None:
                inline = start
            doc = _concern_doc(text, code, start)
        elif frame["declaration"]:
            # An inline declaration without a body has no documentation of its own.
            undocumented.add(name)
            spec.concerns[name] = _fallback(name)
            continue
        spec.concerns.setdefault(name, doc or _fallback(name))
    # Local and inline concerns keep the opening-doc convention. A named
    # import uses the provider's explanation regardless of folder.
    if (len(spec.concerns) == 1 and spec.concern not in undocumented
            and (inline is not None or not named_imports or spec.concern not in named_imports)):
        spec.concerns[spec.concern] = _single_explanation(text, code, spec.concern, inline)
    spec.exposes = [
        text[view.end() + m.start(1) : view.end() + m.end(1)]
        for m in EXPOSE_RE.finditer(block) if m[1] != spec.name
    ]
    depth = DEPTH_RE.search(block)
    if depth:
        spec.depth = depth.group(1)
    render = RENDER_RE.search(block)
    if render:
        spec.render = render.group(1)
    return spec


def _views(scopes, packages, external) -> list[ViewSpec]:
    ordered = []
    for scope, offset, text, code in scopes:
        if not VIEW_RE.search(code):
            continue
        docs, named_imports = _visible_docs(scope, text, code, packages, external)
        for view in VIEW_RE.finditer(code):
            ordered.append((offset + view.start(), _parse_view(text, code, view, docs, named_imports)))
    return [spec for _, spec in sorted(ordered)]


def parse_view_spec(model_text: str, name: str) -> ViewSpec | None:
    scopes = list(_scopes(model_text, _mask_non_code(model_text)))
    return next((v for v in _views(scopes, _providers(scopes), {}) if v.name == name), None)


def artifact_filename(view_name: str, view_type: str) -> str:
    short_type = view_type.rsplit("::", 1)[-1]
    if short_type == "MatrixView":
        return f"diagram-matrix-{view_name}.svg"
    if short_type == "TableView":
        return f"diagram-table-{view_name}.svg"
    return f"diagram-{view_name}.svg"


def collect_views(folder: Path) -> list[tuple[Path, list[ViewSpec]]]:
    sources = {}
    owners = set()
    for path in sorted(folder.glob("*.sysml")):
        text = path.read_text(encoding="utf-8")
        sources[path] = list(_scopes(text, _mask_non_code(text)))
        for scope, _, _, code in sources[path]:
            framed = {frame["name"] for frame in FRAME_RE.finditer(code) if not frame["declaration"]}
            for match in _direct(IMPORT_RE, code):
                if match[2] in framed:
                    for first, path_name in _import_candidates(scope, match[1]):
                        owners.update((first, path_name))
    packages = _providers(scope for scopes in sources.values() for scope in scopes)
    external = _external_concerns(folder, owners)
    # A provider beside the view is no more authoritative than one elsewhere.
    for owner in packages.keys() & external.keys():
        packages[owner] = {}
    out = []
    for path, scopes in sources.items():
        views = _views(scopes, packages, external)
        if views:
            out.append((path, views))
    return out


def _folder_title(folder: Path) -> str:
    if folder.name == "adas-ad":
        return "ADAS/AD Views"
    if folder.name == "aebs":
        return "AEBS Views"
    if folder.name == "de4sdv":
        return "DE4SDV Method Views"
    if folder.name == "ee-vehicle-network":
        return "E/E Vehicle Network Views"
    if folder.name == "product-models":
        return "Product Model Views"
    label = folder.name.replace("_", " ").replace("-", " ").title()
    return f"{label} Views"


def _count_label(count: int, singular: str) -> str:
    suffix = "" if count == 1 else "s"
    return f"{count} {singular}{suffix}"


def _svg_labels(svg: Path) -> list[str]:
    try:
        root = ET.parse(svg).getroot()
    except (OSError, ET.ParseError):
        return []
    labels = []
    for element in root.iter():
        if element.tag.rsplit("}", 1)[-1] != "text":
            continue
        label = re.sub(r"\s+", " ", "".join(element.itertext())).strip()
        if label:
            labels.append(label)
    return labels


def _presentation_notes(svg: Path, view_name: str) -> list[str]:
    labels = _svg_labels(svg)
    notes = []
    if any(label in {"…", "..."} for label in labels):
        notes.append(
            "The current SVG truncates at least one compartment with an "
            "ellipsis; use the linked source for the complete declaration."
        )
    if len(labels) >= 120:
        notes.append(
            "This is a dense review artifact; open the SVG at full size rather "
            "than reading it from the page thumbnail."
        )
    statement_notes = _table_statement_notes(labels)
    if statement_notes:
        for note in statement_notes:
            notes.append(note)
    anonymous_comments = labels.count("«comment»")
    if anonymous_comments >= 3:
        notes.append(
            f"This render contains {anonymous_comments} anonymous «comment» "
            "boxes; the renderer does not attach them to the elements they "
            "annotate, so treat each comment as a section note for the "
            "declarations that follow it in the source file."
        )
    known_note = KNOWN_PRESENTATION_NOTES.get(view_name)
    if known_note:
        notes.append(known_note)
    return notes


def _table_statement_notes(labels: list[str]) -> list[str]:
    header = next(
        (
            index
            for index in range(len(labels) - 2)
            if labels[index : index + 3] == ["ID", "Name", "Statement"]
        ),
        None,
    )
    if header is None:
        return []
    rows = labels[header + 3 :]
    statements = rows[2::3]
    notes = []
    if statements and all(
        re.match(r"^(N-[A-Z]+-\d+|REQ-[A-Z0-9-]+|MW-\d+)\b", s or " ")
        for s in statements
    ):
        notes.append(
            "Every Statement cell shows a short status line rather than the "
            "full need or requirement prose; the complete statements live in "
            "the source file and the viewer tooltips."
        )
    return notes


def render_markdown(folder: Path) -> str:
    collected = collect_views(folder)
    diagrams_dir = folder / "diagrams"
    view_count = sum(len(views) for _, views in collected)
    published_count = sum(
        (diagrams_dir / artifact_filename(spec.name, spec.view_type)).is_file()
        for _, views in collected
        for spec in views
    )
    lines = [
        f"# {_folder_title(folder)}",
        "",
        "This index lists every SysML v2 `view` declared in the `.sysml` files of",
        "this first-level model area. Each entry explains the reviewer question in",
        "plain language and embeds the committed diagram SysIDE renders from the",
        "view (`syside viz view`, run by the Privileged Syside Validation workflow).",
        "The SVGs live in [`diagrams/`](diagrams/) beside the model files.",
        "",
        "Generated by `scripts/generate_view_index.py` — do not edit by hand.",
        "",
        f"**{_count_label(len(collected), 'file')}, "
        f"{_count_label(view_count, 'view')}, "
        f"{_count_label(published_count, 'published diagram')}.**",
        "",
    ]
    for path, views in collected:
        lines.append(f"## `{path.name}`")
        lines.append("")
        for spec in views:
            lines.append(f"### `{spec.name}`")
            lines.append("")
            if len(spec.concerns) <= 1:
                lines.append(spec.explanation)
                lines.append("")
            lines.append(f"- **Source:** `{path.name}`")
            if spec.viewpoint:
                lines.append(
                    f"- **Viewpoint:** `{spec.viewpoint}` (`{spec.viewpoint_type}`)"
                )
            if spec.view_type:
                lines.append(f"- **View type:** `{spec.view_type}`")
            for concern, explanation in spec.concerns.items():
                detail = f" — {explanation}" if len(spec.concerns) > 1 else ""
                lines.append(f"- **Concern:** `{concern}`{detail}")
            if spec.exposes:
                lines.append(
                    "- **Exposes:** " + ", ".join(f"`{e}`" for e in spec.exposes)
                )
            if spec.depth:
                lines.append(f"- **Depth:** `{spec.depth}`")
            if spec.render:
                lines.append(f"- **Render:** `{spec.render}`")
            lines.append("")
            filename = artifact_filename(spec.name, spec.view_type)
            svg = diagrams_dir / filename
            if svg.exists():
                lines.append("- **Diagram status:** Published from the committed SysIDE SVG.")
                for note in _presentation_notes(svg, spec.name):
                    lines.append(f"- **Presentation note:** {note}")
                lines.append("")
                lines.append(f"![{spec.name}](diagrams/{filename})")
            else:
                gap = DIAGRAM_PUBLICATION_GAPS.get(spec.name)
                if gap:
                    lines.append(f"- **Diagram status:** {gap}")
                else:
                    lines.append("- **Diagram status:** Not yet published in this folder.")
                lines.append("")
                lines.append(f"_Diagram not present: `diagrams/{filename}` "
                             f"(regenerate via the Privileged Syside Validation workflow)._")
            lines.append("")
    return "\n".join(lines)


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    folder = Path(sys.argv[1]).resolve()
    if not folder.is_dir():
        print(f"Not a folder: {folder}", file=sys.stderr)
        return 2
    output = folder / "VIEWS.md"
    output.write_text(render_markdown(folder), encoding="utf-8")
    print(f"wrote {output} ({len(output.read_text(encoding='utf-8').splitlines())} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
