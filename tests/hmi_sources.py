"""Find HMI sources by owner, not the retired work charter."""

from functools import cache
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ROOT / "textual-notation-of-model/packages"
CONFIGURED = PACKAGES / "features/hmi"
DESIGN = PACKAGES / "shared-assets/hmi"
SYSTEM = DESIGN / "hmi_display_system.sysml"
VERIFICATION = PACKAGES / "shared-assets/verification/hmi_verification.sysml"
# baseline/pre-mbple-consolidation-2026-12 is a snapshot, not an accepted HMI baseline.
SNAPSHOT = "1ff71fdc0f48bb41aa18f00f38f8d5caf53c6735"


def sources() -> list[Path]:
    return [*sorted(DESIGN.glob("*.sysml")), *sorted(CONFIGURED.glob("*.sysml")), VERIFICATION]


@cache
def original_framing() -> str:
    path = (CONFIGURED / "hmi_display_framing.sysml").relative_to(ROOT).as_posix()
    return subprocess.check_output(["git", "show", f"{SNAPSHOT}:{path}"], cwd=ROOT, text=True, encoding="utf-8")

@cache
def original_guide() -> str:
    return subprocess.check_output(["git", "show", f"{SNAPSHOT}:docs/guides/hmi-display-increment.md"],
                                   cwd=ROOT, text=True, encoding="utf-8")


# Migration control, not a decision or a runtime record.
MIGRATION_CONTROL = "b249dc27c5b95a6bde02b29cde715e4d1bc6ef88"


def before_move(path: Path) -> str:
    relative = path.relative_to(ROOT).as_posix()
    return subprocess.check_output(["git", "show", f"{MIGRATION_CONTROL}:{relative}"],
                                   cwd=ROOT, text=True, encoding="utf-8")
