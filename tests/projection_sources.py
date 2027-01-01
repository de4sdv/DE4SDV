"""The source of a committed product-model projection (ADR 0022).

Each committed projection is generated from the committed receipt of its PLEML
configuration by the configurator's writer, and must regenerate from it byte
for byte.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools/configure_variant.py"
PLE = Path("model-based-product-line-engineering")
RECEIPTS = PLE / "feature-models/receipts"
CONFIGURATIONS = PLE / "feature-configurations"


def committed_projections() -> dict[str, Path]:
    """Index product paths by configuration. Regeneration checks the actual bytes."""
    found = {}
    products = ROOT / PLE / "product-models"
    assert products.resolve() == products, f"symlink in product path: {products}"
    for projection in sorted(products.glob("*.sysml")):
        assert not projection.is_symlink() and projection.is_file(), f"symlink or non-file: {projection}"
        text = projection.read_text(encoding="utf-8")
        for document in re.findall(r"^ \* Feature configuration: (\S+) \(", text, re.MULTILINE):
            assert document not in found, (document, projection)
            assert projection not in found.values(), projection
            found[document] = projection
    return found


def receipt_of(configuration: str) -> Path:
    """The committed receipt whose feature model evaluates ``configuration``."""
    [path] = [path for path in sorted((ROOT / RECEIPTS).glob("*.receipt.json"))
              if configuration in json.loads(path.read_text(encoding="utf-8"))["model_sources"]]
    return path


def without_requirement_inventory(path: Path, text: str) -> str:
    """A projection reports selected requirements. It must not bind them again.

    Remove only the exact report from its doc block. Leave every other use,
    including quoted requirement IDs, visible to the binding checks.
    """
    if path.parent != ROOT / PLE / "product-models":
        return text
    for document, projection in committed_projections().items():
        if path != projection:
            continue
        receipt = json.loads(receipt_of(document).read_text(encoding="utf-8"))
        [(model, record)] = [(m, c) for m in receipt["evaluation"]["feature_models"]
                             for c in m["configurations"] if c["source"] == document]
        requirements = record.get("active_requirements", [])
        if not requirements:
            return text
        report = f"     * Active requirements ({len(requirements)}):\n" + "".join(
            f"     * - {req['short_name']} ({req['binding_mode']})\n" for req in requirements
        )
        from sysml_shapes import code_with_offsets

        # The writer places the report in the primary definition's first doc.
        owner = re.escape(record["projection_name"])
        declarations = list(re.finditer(rf"\bpart\s+def\s+{owner}\b", code_with_offsets(text)))
        assert len(declarations) == 1, (path, "requirement inventory owner")
        # A name collision makes the writer qualify the shared root with its package.
        primary = model["projection"]
        root = rf"(?:{re.escape(primary['package'])}::)?{re.escape(primary['owner'])}"
        body = text[declarations[0].end():]
        header = re.match(rf" :> {root} \{{\s*doc\b", body)
        assert header, (path, "requirement inventory owner")
        doc = re.match(r"\s*/\*.*?\*/", body[header.end():], re.DOTALL)
        assert doc and text.count(report) == 1 and report in doc[0], (path, "requirement inventory")
        return text.replace(report, "", 1)
    return text


def _run(*arguments: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *arguments], cwd=ROOT, capture_output=True,
                          text=True, check=False, timeout=180)


def receipt_projection(configuration: str) -> str:
    """The projection the configurator writes for ``configuration`` from its committed receipt."""
    with tempfile.TemporaryDirectory() as directory:
        output = Path(directory) / "projection.sysml"
        result = _run("--receipt", str(receipt_of(configuration)), "--configuration", configuration,
                      "--format", "pleml", "--output", str(output))
        if result.returncode != 0:
            raise AssertionError(f"the configurator refused {configuration}: {result.stderr}")
        return output.read_text(encoding="utf-8")


def assert_driving_stack(record: dict, layers: dict[str, tuple[str, str, str]]) -> None:
    """The two driving configurations select seven layers and derive two extra endpoints.

    The display endpoint differs even with the same guest. Neither endpoint adds
    a software layer to the configured subject or admits a product.
    """
    application, display = {
        "closedLoopDrivingAutoE2ESCOREReference": ("autoE2E", "none"),
        "driverAssistanceVisionPilotSCOREReference": ("visionPilot", "visionPilotAAOS"),
    }[record["configuration"]]
    expected = {key: variant for key, (_, variant, _) in layers.items()}
    assert len(expected) == 7 and expected["vehicleApplication"] == application
    assert expected["applicationMiddlewareAdapter"] == f"{application}ToSCORE"
    expected.update(cockpitDisplayEndpoint=display, guestDeliveryEndpoint="scoreToAAOS")
    choices = record["derived_variants"]
    assert len(choices) == len(expected) == 9
    assert {item["variation"]: item["variant"] for item in choices} == expected
    rules = {
        "applicationMiddlewareAdapter": ("D-ASSET-APPLICATION-MIDDLEWARE-ADAPTER", f"{application}EclipseSCORERule"),
        "cockpitDisplayEndpoint": ("D-ASSET-COCKPIT-DISPLAY-ENDPOINT", f"{application}GuestAndroidSDVRule"),
        "guestDeliveryEndpoint": ("D-ASSET-GUEST-DELIVERY-ENDPOINT", "eclipseSCOREGuestAndroidSDVRule"),
    }
    for item in choices:
        variation = item["variation"]
        assert item["projection_owner"] == "DE4SDV_SDVPlatformStack::SDVPlatformStack", variation
        assert item["variation_path"] == [variation], variation
        if variation in rules:
            assert (item["derivation"], item["rule"]) == rules[variation], variation
            assert "binding" not in item, variation
        else:
            assert item["binding"] and "rule" not in item and "derivation" not in item, variation
