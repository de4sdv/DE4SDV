#!/usr/bin/env python3
"""Public-repository hygiene checks for DE4SDV.

Prevents accidental commits of credentials, workstation paths, Tailscale
addresses, cloud project/bucket identifiers, probe VM names, or operator-local
home paths.

Two tiers of rules are enforced over tracked text files:

1. ``STRICT_RULES`` (zero allowlist): private keys, cloud/VCS tokens,
   workstation home paths, and Tailscale CGNAT addresses are forbidden
   everywhere.
2. ``HOST_METADATA_RULES`` (frozen historical allowlist only): structural cloud
   project IDs, private GCS bucket URIs, probe VM names, project-specific
   gcloud configurations, non-placeholder Linux operator home paths, private
   SSH user@RFC1918 targets, and operator AOSP build fingerprints are forbidden
   outside explicitly listed frozen historical evidence artifacts.

In addition, ``implementation/driver-assistance-bench/session/hosts.env`` is
checked to guarantee that all committed host/project/zone/configuration
defaults remain ``bench-*`` placeholders and contain no RFC1918 IP addresses
or real cloud zones.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class HygieneRule:
    name: str
    pattern: re.Pattern[str]
    message: str


STRICT_RULES: tuple[HygieneRule, ...] = (
    HygieneRule(
        "private-key",
        re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"),
        "private key material must never be committed",
    ),
    HygieneRule(
        "github-token",
        re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
        "GitHub personal/app token must never be committed",
    ),
    HygieneRule(
        "google-api-key",
        re.compile(r"\bAIza[0-9A-Za-z\-_]{35}\b"),
        "Google API key must never be committed",
    ),
    HygieneRule(
        "aws-access-key",
        re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
        "AWS access key ID must never be committed",
    ),
    HygieneRule(
        "gcp-service-account-key",
        re.compile(r'"private_key_id"\s*:\s*"[0-9a-f]{20,}"'),
        "GCP service-account key JSON must never be committed",
    ),
    HygieneRule(
        "macos-home-path",
        re.compile(r"(?<![A-Za-z0-9_])/Users/[A-Za-z0-9._-]+/"),
        "local macOS workstation path must not be committed",
    ),
    HygieneRule(
        "windows-home-path",
        re.compile(r"(?i)\b[A-Z]:\\Users\\[A-Za-z0-9._-]+\\"),
        "local Windows workstation path must not be committed",
    ),
    HygieneRule(
        "tailscale-cgnat-ip",
        re.compile(r"\b100\.(?:6[4-9]|[7-9][0-9]|1[0-1][0-9]|12[0-7])\.\d{1,3}\.\d{1,3}\b"),
        "Tailscale / CGNAT IPv4 address must not be committed",
    ),
)

HOST_METADATA_RULES: tuple[HygieneRule, ...] = (
    HygieneRule(
        "gcp-uuid-project-id",
        re.compile(r"\bproject-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{3,}\b"),
        "real GCP project ID must not appear outside frozen evidence",
    ),
    HygieneRule(
        "gcp-hex-project-id",
        re.compile(r"\bde4sdv-(?:carla|hmi|bench|gcp)-[0-9a-f]{4,}\b"),
        "real project/bucket identifier must not appear outside frozen evidence",
    ),
    HygieneRule(
        "gcp-probe-vm",
        re.compile(r"\bde4sdv-probe-[a-z0-9-]+\b"),
        "real probe VM name must not appear outside frozen evidence",
    ),
    HygieneRule(
        "gcp-bucket-uri",
        re.compile(r"(?:gs://|storage\.googleapis\.com/storage/v1/b/)de4sdv-[a-z0-9-]+"),
        "private project GCS bucket URI must not appear outside frozen evidence",
    ),
    HygieneRule(
        "gcloud-config-name",
        re.compile(r"(?:--configuration=|GCLOUD_CONFIGURATION:=)de4sdv-[a-z0-9-]+"),
        "operator gcloud configuration name must not appear outside frozen evidence",
    ),
    HygieneRule(
        "linux-operator-home",
        re.compile(
            r"(?<![A-Za-z0-9_])/home/"
            r"(?!bench\b|user\b|runner\b|ubuntu\b|vscode\b|dev\b|ci\b|x\b|app\b|de4sdv\b|root\b)"
            r"[a-z][a-z0-9_-]{1,31}/"
        ),
        "operator-specific /home/<user>/ path must use $HOME, ~, or a generic placeholder",
    ),
    HygieneRule(
        "operator-ssh-target",
        re.compile(
            r"\b(?!bench@|user@|ubuntu@|root@|git@|runner@|ci@)[a-z][a-z0-9_-]{1,15}@"
            r"(?:10\.|192\.168\.|172\.(?:1[6-9]|2[0-9]|3[0-1])\.)\d{1,3}\.\d{1,3}\b"
        ),
        "operator-specific user@private-ip SSH target must be configurable or generic",
    ),
    HygieneRule(
        "aosp-operator-fingerprint",
        re.compile(
            r"\beng\.(?!bench\b|fake\b|user\b|ci\b|builder\b|test\b|android\b)"
            r"[a-z][a-z0-9_-]{1,15}(?:\.\d+|[:/])"
        ),
        "operator-specific AOSP build fingerprint must use a generic build user outside frozen evidence",
    ),
)

#: Already-frozen historical evidence trees whose retained logs/records must
#: remain byte-unchanged to preserve historical SHA-256 bindings.
FROZEN_EVIDENCE_PREFIXES: tuple[str, ...] = (
    "implementation/aaos-sdv-reference-interop-bench/evidence/",
    "implementation/aebs-aaos-sdv-visualization-bench/evidence/010/",
    "implementation/aebs-autoware-nominal-vehicle-target-bench/evidence/009b/",
    "implementation/driver-assistance-bench/evidence/s1-20261121T014447Z/",
)

#: Exact frozen files whose bytes are pinned by ADR 0019 or retained SysML
#: verification evidence records.
FROZEN_EXACT_PATHS: frozenset[str] = frozenset(
    {
        "docs/method-evaluation/conformance-baseline.md",
        "textual-notation-of-model/packages/shared-assets/verification/driver_assistance_verification_evidence.sysml",
    }
)

HOSTS_ENV_REL = "implementation/driver-assistance-bench/session/hosts.env"
HOSTS_ENV_PLACEHOLDER_VARS: tuple[str, ...] = (
    "GCLOUD_CONFIGURATION",
    "SIM_VM",
    "SIM_PROJECT",
    "SIM_ZONE",
    "SCORE_VM",
    "SCORE_PROJECT",
    "SCORE_ZONE",
    "GUEST_VM",
    "GUEST_PROJECT",
    "GUEST_ZONE",
)
_HOSTS_DEFAULT_RE = re.compile(r'^\s*:\s*"\$\{([A-Z0-9_]+):=([^}]*)\}"\s*$')
_CLOUD_ZONE_RE = re.compile(
    r"\b(?:europe|us|asia|australia|northamerica|southamerica|me|africa)-[a-z]+[0-9]-[a-z]\b"
)
_RFC1918_RE = re.compile(
    r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|"
    r"172\.(?:1[6-9]|2[0-9]|3[0-1])\.\d{1,3}\.\d{1,3})\b"
)

_SKIP_DIR_PARTS = frozenset({".git", ".sysand", "__pycache__", ".pytest_cache", ".mypy_cache"})


def _is_frozen_evidence(rel: str) -> bool:
    return rel in FROZEN_EXACT_PATHS or rel.startswith(FROZEN_EVIDENCE_PREFIXES)


def _iter_repo_files(root: Path) -> list[str]:
    if (root / ".git").exists():
        result = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z"],
            capture_output=True,
            check=False,
        )
        if result.returncode == 0:
            return sorted(p for p in result.stdout.decode("utf-8", errors="surrogateescape").split("\0") if p)

    files: list[str] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(root).parts
        if any(part in _SKIP_DIR_PARTS for part in rel_parts):
            continue
        files.append(path.relative_to(root).as_posix())
    return files


def _check_hosts_env(hosts_env_path: Path) -> list[str]:
    if not hosts_env_path.is_file():
        return []
    errors: list[str] = []
    seen: dict[str, tuple[int, str]] = {}
    for lineno, line in enumerate(hosts_env_path.read_text(encoding="utf-8").splitlines(), 1):
        m = _HOSTS_DEFAULT_RE.match(line)
        if m:
            seen[m.group(1)] = (lineno, m.group(2))
        if _CLOUD_ZONE_RE.search(line):
            errors.append(
                f"{HOSTS_ENV_REL}:{lineno} [hosts-env-zone]: "
                "committed hosts.env must not contain a real cloud zone; use ~/.config/de4sdv/da-hosts.env"
            )
        if _RFC1918_RE.search(line):
            errors.append(
                f"{HOSTS_ENV_REL}:{lineno} [hosts-env-private-ip]: "
                "committed hosts.env must not contain private RFC1918 IP addresses"
            )
    for var in HOSTS_ENV_PLACEHOLDER_VARS:
        if var not in seen:
            errors.append(f"{HOSTS_ENV_REL} [hosts-env-default]: missing placeholder default for {var}")
            continue
        lineno, val = seen[var]
        if not val.startswith("bench-"):
            errors.append(
                f"{HOSTS_ENV_REL}:{lineno} [hosts-env-placeholder]: "
                f"{var} default must be a 'bench-*' placeholder, got {val!r}"
            )
    return errors


def check_text(rel: str, text: str) -> list[str]:
    """Run hygiene rules against ``text`` for repository-relative path ``rel``."""
    errors: list[str] = []
    rules: tuple[HygieneRule, ...] = STRICT_RULES if _is_frozen_evidence(rel) else (STRICT_RULES + HOST_METADATA_RULES)
    for lineno, line in enumerate(text.splitlines(), 1):
        for rule in rules:
            if rule.pattern.search(line):
                errors.append(f"{rel}:{lineno} [{rule.name}]: {rule.message}")
    return errors


def run_check_errors(root: Path = ROOT) -> list[str]:
    """Return all public-repository hygiene violations under ``root``."""
    errors: list[str] = []
    for rel in _iter_repo_files(root):
        path = root / rel
        if not path.is_file() or path.is_symlink():
            continue
        raw = path.read_bytes()
        if b"\x00" in raw[:8192]:
            continue
        text = raw.decode("utf-8", errors="ignore")
        errors.extend(check_text(rel, text))
    errors.extend(_check_hosts_env(root / HOSTS_ENV_REL))
    return errors


def main() -> int:
    errors = run_check_errors(ROOT)
    if errors:
        print("Public hygiene check failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print("Public hygiene check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
