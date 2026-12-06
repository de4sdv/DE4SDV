"""Authoritative Ethernet traffic-shaping controller for INC-EE-002 (REQ-EE-011, REQ-EE-016, REQ-EE-017).

This module fulfills ``shapingProfileConfigRole`` declared in
``eeTimedBenchRuntimeTopology``. It reads every shaping parameter directly in
memory from SysML v2 (via ``scripts/generate_ee_timed_bench_artifacts.py``) and
emits exact, deterministic Linux ``ip`` / ``tc`` command sequences for:

- ``shapedStrictPriority``: IEEE 802.1Q VLAN 100 egress PCP mapping (SO_PRIORITY
  6 -> PCP 6 high-priority driving commands, 802.1AS clock sync, startup
  identity; SO_PRIORITY 0 -> PCP 0 competing background traffic) above one
  shared 10 Mbps ``tc htb`` root (class ``1:10`` prio 0 vs class ``1:20`` prio 1).
- ``unshapedBaseline``: paired ``SC-EE-010`` control sharing the exact same
  10 Mbps wire ceiling via a single FIFO ``tc tbf`` qdisc, so paired
  ``SC-EE-008`` and ``SC-EE-010`` runs differ solely in whether Ethernet traffic
  shaping is active.
"""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
from pathlib import Path
import sys
from typing import Any

BENCH_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BENCH_ROOT.parents[1]

SHAPED_STRICT_PRIORITY = "shapedStrictPriority"
UNSHAPED_BASELINE = "unshapedBaseline"
VALID_SHAPING_MODES: tuple[str, str] = (SHAPED_STRICT_PRIORITY, UNSHAPED_BASELINE)


def _load_projector(repo_root: Path = REPO_ROOT) -> Any:
    mod_name = "_de4sdv_generate_ee_timed_bench_artifacts"
    script_path = (repo_root / "scripts" / "generate_ee_timed_bench_artifacts.py").resolve()
    cached = sys.modules.get(mod_name)
    if cached is not None and Path(getattr(cached, "__file__", "")).resolve() == script_path:
        return cached
    spec = importlib.util.spec_from_file_location(mod_name, script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load INC-EE-002 SysML projector at {script_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = module
    spec.loader.exec_module(module)
    return module


@dataclass(frozen=True)
class ShapingParameters:
    shaping_discipline: str
    linux_qdisc: str
    unshaped_control_qdisc: str
    shared_backbone_rate_mbps: int
    vlan_id: int
    high_priority_pcp: int
    high_priority_class: str
    background_pcp: int
    background_class: str
    timestamping_mode: str
    paired_control_sole_difference: str


def load_shaping_parameters(repo_root: Path = REPO_ROOT) -> ShapingParameters:
    """Load the authoritative shaping profile directly from SysML v2."""
    topo = _load_projector(repo_root).build_topology_dict(repo_root)
    sp = topo["shapingProfile"]
    return ShapingParameters(
        shaping_discipline=str(sp["shapingDiscipline"]),
        linux_qdisc=str(sp["linuxQdisc"]),
        unshaped_control_qdisc=str(sp["unshapedControlQdisc"]),
        shared_backbone_rate_mbps=int(sp["sharedBackboneRateMbps"]),
        vlan_id=int(sp["vlanId"]),
        high_priority_pcp=int(sp["highPriorityPcp"]),
        high_priority_class=str(sp["highPriorityClass"]),
        background_pcp=int(sp["backgroundPcp"]),
        background_class=str(sp["backgroundClass"]),
        timestamping_mode=str(sp["timestampingMode"]),
        paired_control_sole_difference=str(sp["pairedControlSoleDifference"]),
    )


def build_vlan_egress_commands(
    parent_iface: str,
    vlan_iface: str,
    ip_cidr: str,
    params: ShapingParameters,
) -> list[list[str]]:
    """Build deterministic IEEE 802.1Q VLAN subinterface + PCP egress mapping commands."""
    if not parent_iface or not vlan_iface or not ip_cidr:
        raise ValueError("parent_iface, vlan_iface, and ip_cidr must be non-empty")
    pcp_hi = params.high_priority_pcp
    pcp_bg = params.background_pcp
    return [
        [
            "ip",
            "link",
            "add",
            "link",
            parent_iface,
            "name",
            vlan_iface,
            "type",
            "vlan",
            "id",
            str(params.vlan_id),
            "egress-qos-map",
            f"{pcp_bg}:{pcp_bg}",
            f"{pcp_hi}:{pcp_hi}",
        ],
        ["ip", "addr", "add", ip_cidr, "dev", vlan_iface],
        ["ip", "link", "set", parent_iface, "up"],
        ["ip", "link", "set", vlan_iface, "up"],
    ]


def build_backbone_qdisc_commands(
    iface: str,
    shaping_mode: str,
    params: ShapingParameters,
) -> list[list[str]]:
    """Build deterministic ``tc`` commands for either shaped strict-priority or unshaped FIFO.

    Both modes enforce the exact same shared 10 Mbps rate ceiling on ``iface``.
    In ``shapedStrictPriority``, a single ``tc htb`` root (10 Mbps) serves class
    ``1:10`` (prio 0, high-priority commands/sync/identity, skb prio 6 / VLAN
    PCP 6) strictly ahead of class ``1:20`` (prio 1, competing background, PCP 0).
    In ``unshapedBaseline``, a single ``tc tbf`` FIFO caps the same 10 Mbps link
    without priority separation.
    """
    if not iface:
        raise ValueError("iface must be non-empty")
    if shaping_mode not in VALID_SHAPING_MODES:
        raise ValueError(f"Unsupported shaping_mode: {shaping_mode!r}")

    rate = f"{params.shared_backbone_rate_mbps}mbit"
    hi_cls = params.high_priority_class
    bg_cls = params.background_class
    hi_minor = hi_cls.split(":")[1]
    bg_minor = bg_cls.split(":")[1]

    if shaping_mode == UNSHAPED_BASELINE:
        return [
            ["tc", "qdisc", "replace", "dev", iface, "root", "handle", "1:", "tbf",
             "rate", rate, "burst", "32kbit", "latency", "400ms"],
        ]

    # shapedStrictPriority: shared 10 Mbps HTB root with strict-priority classes.
    return [
        ["tc", "qdisc", "replace", "dev", iface, "root", "handle", "1:", "htb", "default", bg_minor],
        ["tc", "class", "replace", "dev", iface, "parent", "1:", "classid", "1:1", "htb",
         "rate", rate, "ceil", rate, "burst", "16k", "cburst", "16k"],
        ["tc", "class", "replace", "dev", iface, "parent", "1:1", "classid", hi_cls, "htb",
         "rate", "2mbit", "ceil", rate, "prio", "0", "burst", "16k", "cburst", "16k"],
        ["tc", "class", "replace", "dev", iface, "parent", "1:1", "classid", bg_cls, "htb",
         "rate", "8mbit", "ceil", rate, "prio", "1", "burst", "32k", "cburst", "32k"],
        ["tc", "qdisc", "replace", "dev", iface, "parent", hi_cls, "handle", f"{hi_minor}0:", "pfifo", "limit", "64"],
        ["tc", "qdisc", "replace", "dev", iface, "parent", bg_cls, "handle", f"{bg_minor}0:", "pfifo", "limit", "256"],
        # Match IEEE 802.1Q VLAN 100 PCP 6 via flower onto strict-priority class 1:10.
        ["tc", "filter", "replace", "dev", iface, "protocol", "802.1Q", "parent", "1:", "prio", "1",
         "flower", "vlan_id", str(params.vlan_id), "vlan_prio", str(params.high_priority_pcp),
         "flowid", hi_cls],
    ]


def describe_runtime_shaping_settings(
    shaping_mode: str,
    params: ShapingParameters,
) -> dict[str, Any]:
    """Return verbatim runtime shaping settings recorded in REQ-EE-023 identity records."""
    if shaping_mode not in VALID_SHAPING_MODES:
        raise ValueError(f"Unsupported shaping_mode: {shaping_mode!r}")
    return {
        "shapingMode": shaping_mode,
        "ethernetShapingActive": shaping_mode == SHAPED_STRICT_PRIORITY,
        "shapingDiscipline": params.shaping_discipline,
        "activeQdisc": (
            params.linux_qdisc if shaping_mode == SHAPED_STRICT_PRIORITY else params.unshaped_control_qdisc
        ),
        "sharedBackboneRateMbps": params.shared_backbone_rate_mbps,
        "vlanId": params.vlan_id,
        "highPriorityPcp": params.high_priority_pcp,
        "highPriorityClass": params.high_priority_class,
        "backgroundPcp": params.background_pcp,
        "backgroundClass": params.background_class,
        "timestampingMode": params.timestamping_mode,
    }
