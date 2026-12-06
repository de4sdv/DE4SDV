#!/usr/bin/env python3
"""Render SysIDE grid-view CSV exports as reviewable SVG tables/matrices."""

from __future__ import annotations

import argparse
import csv
import re
import textwrap
from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape

FONT_SIZE = 14
LINE_HEIGHT = 20
CELL_PAD_X = 12
CELL_PAD_Y = 10
MIN_COLUMN_WIDTH = 110
MAX_COLUMN_WIDTH = 360
TITLE_HEIGHT = 54
AXIS_TITLE_HEIGHT = 84


@dataclass(frozen=True)
class GridMetadata:
    title: str
    description: str
    row_label: str | None = None
    column_label: str | None = None


GRID_METADATA = {
    "matrix-aebsSystemFunctionMappingView": GridMetadata(
        "AEBS system-function mapping",
        "Maps system functions to conceptual system elements.",
        "system functions (action usages)",
        "conceptual system elements (part usages)",
    ),
    "matrix-aebsPhysicalLogicalMappingView": GridMetadata(
        "AEBS conceptual-to-physical mapping",
        "Maps conceptual system elements to physical/software elements.",
        "conceptual system elements (part usages)",
        "physical/software elements (part usages)",
    ),
    "matrix-aebsSimulationPhysicalLogicalMappingView": GridMetadata(
        "AEBS conceptual-to-simulation mapping",
        "Maps conceptual system elements to simulation/deployment elements.",
        "conceptual system elements (part usages)",
        "simulation/deployment elements (part usages)",
    ),
    "matrix-aebsSimulationPhysicalLogicalItemMappingView": GridMetadata(
        "AEBS conceptual-to-simulation item mapping",
        "Maps conceptual exchange items to simulation/deployment exchange items.",
        "conceptual exchange items",
        "simulation/deployment exchange items",
    ),
    "matrix-middlewareSystemFunctionMappingView": GridMetadata(
        "Middleware system-function mapping",
        "Maps system functions to conceptual system elements.",
        "system functions (action usages)",
        "conceptual system elements (part usages)",
    ),
    "matrix-scoreMiddlewareRequirementFunctionMappingView": GridMetadata(
        "S-CORE middleware requirement-function mapping",
        "Maps the requirements of the S-CORE member's integration layer to the system functions that carry them.",
        "requirements (requirement usages)",
        "system functions (action usages)",
    ),
    "matrix-scoreMiddlewareFunctionMappingView": GridMetadata(
        "S-CORE middleware system-function mapping",
        "Maps the system functions that carry the S-CORE member's requirements to the conceptual system elements they are allocated to.",
        "system functions (action usages)",
        "conceptual system elements (part usages)",
    ),
    "matrix-middlewarePhysicalLogicalMappingView": GridMetadata(
        "Middleware conceptual-to-physical mapping",
        "Maps conceptual system elements to physical/software elements.",
        "conceptual system elements (part usages)",
        "physical/software elements (part usages)",
    ),
    "matrix-scoreMiddlewarePhysicalLogicalMappingView": GridMetadata(
        "S-CORE middleware conceptual-to-physical mapping",
        "Maps the conceptual system elements of the S-CORE member's integration layer to the physical/software elements they are allocated to.",
        "conceptual system elements (part usages)",
        "physical/software elements (part usages)",
    ),
    "matrix-closedLoopDrivingRequirementFunctionMappingView": GridMetadata(
        "Closed-loop driving requirement-function mapping",
        "Maps the requirements of the driving system to the system functions that carry them.",
        "requirements (requirement usages)",
        "system functions (action usages)",
    ),
    "matrix-closedLoopDrivingFunctionMappingView": GridMetadata(
        "Closed-loop driving function-to-logical-element mapping",
        "Maps the seven functions of the driving system to the six logical elements that carry them.",
        "system functions (action usages)",
        "logical elements (part usages)",
    ),
    "matrix-closedLoopDrivingPhysicalLogicalMappingView": GridMetadata(
        "Closed-loop driving logical-to-software mapping",
        "Maps the six logical elements of the driving system to the eight software elements that realize them: "
        "the four activities of the driving agent, the actuation adapter, the state publisher and the two "
        "processes of the S-CORE SOME/IP gateway.",
        "logical elements (part usages)",
        "software elements (part usages)",
    ),
    "table-closedLoopDrivingModeDependenceTableView": GridMetadata(
        "Closed-loop driving system modes",
        "The modes of the driving system and the functions whose behavior differs in each.",
        "modes (state usages)",
        "",
    ),
    "matrix-driverAssistanceRequirementFunctionMappingView": GridMetadata(
        "Driver-assistance requirement-function mapping",
        "Maps the requirements of the driver-assistance system to the system functions that carry them.",
        "requirements (requirement usages)",
        "system functions (action usages)",
    ),
    "matrix-driverAssistanceFunctionMappingView": GridMetadata(
        "Driver-assistance function-to-logical-element mapping",
        "Maps the four functions of the driver-assistance system to the four logical elements that carry them.",
        "system functions (action usages)",
        "logical elements (part usages)",
    ),
    "matrix-driverAssistancePhysicalLogicalMappingView": GridMetadata(
        "Driver-assistance logical-to-software mapping",
        "Maps the four logical elements of the driver-assistance system to the six software elements that realize "
        "them: the identity recording application and the five modules of the candidate's S-CORE process, whose "
        "planner carries both the warning requester and the driving commander.",
        "logical elements (part usages)",
        "software elements (part usages)",
    ),
    "table-driverAssistanceModeDependenceTableView": GridMetadata(
        "Driver-assistance system modes",
        "The modes of the driver-assistance system and the functions whose behavior differs in each.",
        "modes (state usages)",
        "",
    ),
    "matrix-hmiDisplayRequirementFunctionMatrixView": GridMetadata(
        "HMI display requirement-function mapping",
        "Maps the requirements of the HMI display to the system functions that carry them.",
        "requirements (requirement usages)",
        "system functions (action usages)",
    ),
    "matrix-hmiDisplayFunctionMappingView": GridMetadata(
        "HMI display function-to-logical-element mapping",
        "Maps the five functions of the HMI display to the three logical elements that carry them.",
        "system functions (action usages)",
        "logical elements (part usages)",
    ),
    "matrix-hmiDisplayPhysicalLogicalMappingView": GridMetadata(
        "HMI display logical-to-physical mapping",
        "Maps the three logical elements of the HMI display to the four software elements that carry them.",
        "logical elements (part usages)",
        "software elements (part usages)",
    ),
    "table-hmiDisplayStateTableView": GridMetadata(
        "HMI display states",
        "The states of each element of the HMI display and of the collision warning, and the functions whose "
        "behavior differs in each.",
        "states (state usages)",
        "",
    ),
    "matrix-eeVehicleNetworkRequirementFunctionMatrixView": GridMetadata(
        "Vehicle network requirements by function",
        "Each requirement of phase 5 and the functions of the vehicle network that carry it; no function carries "
        "REQ-EE-001 or REQ-EE-003 in this phase.",
        "requirements (requirement usages)",
        "system functions (action usages)",
    ),
    "table-eeVehicleNetworkStateTableView": GridMetadata(
        "Vehicle network states",
        "The states of the actuation ECU in a run, by the valid driving commands that reach it, and the function "
        "whose behavior differs in each.",
        "states (state usages)",
        "",
    ),
    "matrix-eeNetworkTimingRequirementFunctionMatrixView": GridMetadata(
        "Timed vehicle network requirements by function",
        "Each phase 5 requirement and the functions of the timed vehicle network that carry it; REQ-EE-011 and "
        "REQ-EE-013 defer to phases 7 and 8.",
        "requirements (requirement usages)",
        "system functions (action usages)",
    ),
    "table-eeNetworkTimingStateTableView": GridMetadata(
        "Timed vehicle network actuation states",
        "The states of the actuation ECU in a run, by valid driving commands and monotonic absence time, and "
        "the dependent function.",
        "states (state usages)",
        "",
    ),
    "table-eeNetworkTimingVerificationCasesView": GridMetadata(
        "Timed vehicle network verification cases",
        "Lists all thirteen INC-EE-002 verification cases (VC-EE-011 to VC-EE-023) with verified requirements, "
        "methods, scenarios, criteria, and status.",
    ),
    "matrix-eeNetworkTimingFunctionMappingView": GridMetadata(
        "Timed vehicle network function-to-logical-element mapping",
        "Maps the seven functions of the timed vehicle network to the five logical elements that carry them.",
        "system functions (action usages)",
        "logical elements (part usages)",
    ),
    "matrix-eeNetworkTimingPhysicalLogicalMappingView": GridMetadata(
        "Timed vehicle network logical-to-physical mapping",
        "Maps the five logical elements of the timed vehicle network to the four active compute-node elements that carry them.",
        "logical elements (part usages)",
        "nodes (part usages)",
    ),
    "matrix-eeNetworkTimingSoftwareLogicalMappingView": GridMetadata(
        "Timed vehicle network logical-to-software mapping",
        "Maps the five logical elements of the timed vehicle network to the ten software elements across all four active compute nodes.",
        "logical elements (part usages)",
        "software elements (part usages)",
    ),
    "matrix-oddMonitoringRequirementFunctionMatrixView": GridMetadata(
        "ODD monitor requirements by function",
        "Each phase 5 requirement and the functions of the runtime ODD monitor that carry it; REQ-ODD-009 and "
        "REQ-ODD-012 defer to phase 8.",
        "requirements (requirement usages)",
        "system functions (action usages)",
    ),
    "table-oddMonitoringStateTableView": GridMetadata(
        "Runtime ODD monitor compliance states",
        "The four fail-closed compliance states of the runtime ODD monitor and the functions whose behavior "
        "depends on each.",
        "states (state usages)",
        "",
    ),
    "matrix-oddMonitoringFunctionMappingView": GridMetadata(
        "ODD monitor function-to-logical-element mapping",
        "Maps the seven functions of the runtime ODD monitor to the five logical elements that carry them.",
        "system functions (action usages)",
        "logical elements (part usages)",
    ),
    "matrix-oddMonitoringPhysicalLogicalMappingView": GridMetadata(
        "ODD monitor logical-to-software mapping",
        "Maps the five logical elements of the runtime ODD monitor to the five software elements that carry them.",
        "logical elements (part usages)",
        "software elements (part usages)",
    ),
    "table-oddMonitoringVerificationCasesView": GridMetadata(
        "Runtime ODD monitor verification cases",
        "Lists all thirteen INC-ODD-001 verification cases (VC-ODD-001 to VC-ODD-013) with verified requirements, "
        "methods, scenarios, criteria, and status.",
    ),
    "matrix-eeVehicleNetworkFunctionMappingView": GridMetadata(
        "Vehicle network function-to-logical-element mapping",
        "Maps the five functions of the vehicle network to the three logical elements that carry them.",
        "system functions (action usages)",
        "logical elements (part usages)",
    ),
    "matrix-eeVehicleNetworkPhysicalLogicalMappingView": GridMetadata(
        "Vehicle network logical-to-physical mapping",
        "Maps the three logical elements of the vehicle network to the three nodes that carry them.",
        "logical elements (part usages)",
        "nodes (part usages)",
    ),
    "matrix-eeSoftwarePhysicalLogicalMappingView": GridMetadata(
        "Vehicle network logical-to-software mapping",
        "Maps the three logical elements of the vehicle network to the four software elements that carry them across the active compute nodes.",
        "logical elements (part usages)",
        "software elements (part usages)",
    ),
    "table-middlewareProductLineClassificationView": GridMetadata(
        "Middleware product-line classification",
        "Classifies middleware characteristics and attaches each rationale to its element.",
    ),
    "table-middlewareStakeholderNeedsView": GridMetadata(
        "Middleware stakeholder needs",
        "Lists stakeholder needs with their authoritative natural-language statements.",
    ),
    "table-middlewareSystemRequirementsView": GridMetadata(
        "Middleware system requirements",
        "Lists system requirements with their authoritative natural-language statements.",
    ),
    "table-aebsStakeholderNeedsView": GridMetadata(
        "AEBS stakeholder needs",
        "Lists stakeholder needs with their authoritative statements.",
    ),
}


def _read_rows(path: Path) -> list[list[str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = [[cell.strip() for cell in row] for row in csv.reader(stream)]
    if not rows:
        raise ValueError(f"grid CSV is empty: {path}")
    width = max(len(row) for row in rows)
    return [row + [""] * (width - len(row)) for row in rows]


def _column_widths(rows: list[list[str]]) -> list[int]:
    widths: list[int] = []
    for column in range(len(rows[0])):
        longest = max(len(row[column]) for row in rows)
        estimated = longest * 8 + 2 * CELL_PAD_X
        widths.append(max(MIN_COLUMN_WIDTH, min(MAX_COLUMN_WIDTH, estimated)))
    return widths


TOKEN_BOUNDARY = re.compile(
    r"(?<=[a-z])(?=[A-Z0-9])|(?<=[0-9])(?=[A-Za-z])|(?<=[A-Z])(?=[A-Z][a-z])|(?<=[_/-])"
)


def _split_long_token(token: str, width: int) -> list[str]:
    """Break an oversized identifier at CamelCase or delimiter boundaries."""
    width = max(1, width)
    parts = [part for part in TOKEN_BOUNDARY.split(token) if part]
    chunks: list[str] = []
    current = ""
    for part in parts:
        while len(part) > width:
            if current:
                chunks.append(current)
                current = ""
            chunks.append(part[:width])
            part = part[width:]
        if not current:
            current = part
        elif len(current) + len(part) <= width:
            current += part
        else:
            chunks.append(current)
            current = part
    if current:
        chunks.append(current)
    return chunks or [token]


def _wrap(value: str, width_px: int) -> list[str]:
    characters = max(8, (width_px - 2 * CELL_PAD_X) // 8)
    tokens = value.split()
    if not any(len(token) > characters for token in tokens):
        return textwrap.wrap(value, width=characters, break_long_words=False) or [""]

    normalized_lines: list[str] = []
    for raw_line in value.splitlines() or [value]:
        expanded: list[str] = []
        for token in raw_line.split():
            if len(token) > characters:
                expanded.extend(_split_long_token(token, characters))
            else:
                expanded.append(token)
        wrapped = textwrap.wrap(
            " ".join(expanded),
            width=characters,
            break_long_words=False,
            break_on_hyphens=False,
        )
        normalized_lines.extend(wrapped or [""])
    return normalized_lines or [""]


def render_csv(source: Path, output: Path) -> None:
    rows = _read_rows(source)
    widths = _column_widths(rows)
    wrapped = [[_wrap(cell, widths[index]) for index, cell in enumerate(row)] for row in rows]
    row_heights = [
        max(len(cell_lines) for cell_lines in row) * LINE_HEIGHT + 2 * CELL_PAD_Y
        for row in wrapped
    ]
    table_width = sum(widths)
    table_height = sum(row_heights)
    metadata = GRID_METADATA.get(source.stem)
    title = metadata.title if metadata else source.stem
    description = (
        metadata.description
        if metadata
        else f"{title}. Generated from SysIDE grid CSV."
    )
    has_axes = bool(metadata and metadata.row_label and metadata.column_label)
    title_height = AXIS_TITLE_HEIGHT if has_axes else TITLE_HEIGHT
    total_height = title_height + table_height

    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{table_width}" '
            f'height="{total_height}" viewBox="0 0 {table_width} {total_height}" '
            f'role="img" aria-labelledby="title description">'
        ),
        f"  <title id=\"title\">{escape(title)}</title>",
        f"  <desc id=\"description\">{escape(description)}</desc>",
        "  <!-- Generated from SysIDE grid CSV; SysML remains authoritative. -->",
        "  <rect width=\"100%\" height=\"100%\" fill=\"#ffffff\"/>",
        f'  <rect x="0" y="0" width="{table_width}" height="{title_height}" fill="#172033"/>',
        (
            f'  <text x="{CELL_PAD_X}" y="34" font-family="Inter, Arial, sans-serif" '
            f'font-size="20" font-weight="700" fill="#ffffff">{escape(title)}</text>'
        ),
    ]

    if has_axes and metadata:
        axis_summary = (
            f"Rows ↓: {metadata.row_label}   |   "
            f"Columns →: {metadata.column_label}"
        )
        parts.append(
            f'  <text x="{CELL_PAD_X}" y="62" font-family="Inter, Arial, sans-serif" '
            f'font-size="13" fill="#d9e2f2">{escape(axis_summary)}</text>'
        )

    y = title_height
    for row_index, row in enumerate(wrapped):
        height = row_heights[row_index]
        background = "#e8eef8" if row_index == 0 else ("#ffffff" if row_index % 2 else "#f6f8fb")
        x = 0
        for column_index, lines in enumerate(row):
            width = widths[column_index]
            parts.append(
                f'  <rect x="{x}" y="{y}" width="{width}" height="{height}" '
                f'fill="{background}" stroke="#9aa7b8" stroke-width="1"/>'
            )
            mapped = any(line in {"✔", "↗", "↙", "X", "x"} for line in lines)
            if mapped and row_index > 0:
                parts.append(
                    f'  <rect x="{x + 3}" y="{y + 3}" width="{width - 6}" '
                    f'height="{height - 6}" rx="5" fill="#dff4e5"/>'
                )
            font_weight = "700" if row_index == 0 or column_index == 0 else "400"
            anchor = "middle" if mapped and row_index > 0 else "start"
            text_x = x + width / 2 if anchor == "middle" else x + CELL_PAD_X
            text_y = y + CELL_PAD_Y + FONT_SIZE
            parts.append(
                f'  <text x="{text_x}" y="{text_y}" font-family="Inter, Arial, sans-serif" '
                f'font-size="{FONT_SIZE}" font-weight="{font_weight}" fill="#172033" '
                f'text-anchor="{anchor}">'
            )
            for line_index, line in enumerate(lines):
                dy = 0 if line_index == 0 else LINE_HEIGHT
                parts.append(
                    f'    <tspan x="{text_x}" dy="{dy}">{escape(line)}</tspan>'
                )
            parts.append("  </text>")
            x += width
        y += height

    parts.append("</svg>")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(parts) + "\n", encoding="utf-8")


def render_directory(source_dir: Path, output_dir: Path) -> list[Path]:
    outputs: list[Path] = []
    for source in sorted(source_dir.glob("*.csv")):
        output = output_dir / f"diagram-{source.stem}.svg"
        render_csv(source, output)
        outputs.append(output)
    return outputs


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Render SysIDE grid CSV exports as deterministic SVGs."
    )
    parser.add_argument("source_dir", type=Path)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    outputs = render_directory(args.source_dir, args.output_dir)
    if not outputs:
        parser.error(f"no CSV files found in {args.source_dir}")
    for output in outputs:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
