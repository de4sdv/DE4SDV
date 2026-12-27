"""Separate the two living driving boundaries from their original work records."""

from functools import cache
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ROOT / "textual-notation-of-model/packages"
ADAS = PACKAGES / "shared-assets/adas-ad"
VERIFICATION = PACKAGES / "shared-assets/verification"
CONFIGURED = PACKAGES / "features/driving"
FRAMING = ADAS / "closed_loop_driving_system.sysml"
ASSISTANCE_FRAMING = ADAS / "driver_assistance_system.sysml"

# baseline/pre-mbple-consolidation-2026-12, not the revision of either bench run.
SNAPSHOT = "1ff71fdc0f48bb41aa18f00f38f8d5caf53c6735"
ORIGINAL = (CONFIGURED / "closed_loop_driving_framing.sysml").relative_to(ROOT).as_posix()
ORIGINAL_ASSISTANCE = (CONFIGURED / "driver_assistance_framing.sysml").relative_to(ROOT).as_posix()


@cache
def _original(path: str) -> bytes:
    return subprocess.check_output(["git", "show", f"{SNAPSHOT}:{path}"], cwd=ROOT)


def original_framing() -> str:
    return _original(ORIGINAL).decode("utf-8")


def original_assistance_framing() -> str:
    return _original(ORIGINAL_ASSISTANCE).decode("utf-8")


def original_assistance_evidence() -> bytes:
    return _original("textual-notation-of-model/packages/features/driving/driver_assistance_verification_evidence.sysml")


def _sources(stem: str) -> list[Path]:
    return [path for folder in (ADAS, VERIFICATION, CONFIGURED) for path in sorted(folder.glob(f"{stem}_*.sysml"))]


def closed_loop_sources() -> list[Path]:
    return _sources("closed_loop_driving")


def assistance_sources() -> list[Path]:
    return _sources("driver_assistance")
