"""Read the living ODD model separately from the work and decisions that produced it."""

from functools import cache
from pathlib import Path
import subprocess

from sysml_shapes import top_level_package_files

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ROOT / "textual-notation-of-model/packages"
ADAS = PACKAGES / "shared-assets/adas-ad"
VERIFICATION = PACKAGES / "shared-assets/verification"
CONFIGURED = PACKAGES / "features/odd"
SYSTEM = ADAS / "odd_monitoring_system.sysml"

# baseline/pre-mbple-consolidation-2026-12. Not the execution revision of the campaign.
SNAPSHOT = "1ff71fdc0f48bb41aa18f00f38f8d5caf53c6735"


def odd_sources() -> list[Path]:
    owners = {
        "DE4SDV_ODDMonitoringSystem": ADAS,
        "DE4SDV_ODDMonitoringOperationalContext": ADAS,
        "DE4SDV_ODDMonitoringCapabilityClassification": ADAS,
        "DE4SDV_ODDMonitoringNeedsRequirements": ADAS,
        "DE4SDV_ODDMonitoringFunctionalArchitecture": ADAS,
        "DE4SDV_ODDMonitoringLogicalArchitecture": ADAS,
        "DE4SDV_ODDMonitoringPhysicalSoftwareRealization": ADAS,
        "DE4SDV_ODDMonitoringVerificationEvidence": VERIFICATION,
        "DE4SDV_ODDMonitoringVariabilityConfiguration": CONFIGURED,
    }
    declared = top_level_package_files({folder: set(owners) for folder in set(owners.values())})
    paths = []
    for name, folder in owners.items():
        matches = declared.get(name, [])
        assert len(matches) == 1 and matches[0].parent == folder, (name, matches)
        paths.append(matches[0])
    inventory = {path for folder in set(owners.values()) for path in folder.glob("odd_monitoring_*.sysml")}
    assert len(set(paths)) == len(owners) and set(paths) == inventory
    return sorted(paths)


@cache
def original_file(name: str) -> str:
    path = (CONFIGURED / name).relative_to(ROOT).as_posix()
    return subprocess.check_output(["git", "show", f"{SNAPSHOT}:{path}"], cwd=ROOT, encoding="utf-8")


def original_source(stem: str) -> str:
    return original_file(f"{stem}.sysml")


def original_framing() -> str:
    return original_source("odd_monitoring_framing")
