#!/usr/bin/env python3
"""Generate and validate Cuttlefish 3-guest `cvd load` overlay config for INC-HMI-001.

Layout follows upstream `display_safety/service/ds-toolkit/res/ds-multi-cvd-config-template.json`
extended with the third SDV Core guest (`vm2`) that runs `someip_broker` for 0x4df2 and 0x4df3:

  - vm0 (`sdv_har_cf`,  instance3, virt.address=5): HAR 1920x720 (`gfxstream_guest_angle_host_swiftshader`)
  - vm1 (`sdv_ivi_cf`,  instance2, virt.address=4): IVI display 0 (1920x1080) + display 1 (1920x720)
        with `"overlays": [{"vm_index": 0, "display_index": 0}]`
  - vm2 (`sdv_core_cf`, instance1, virt.address=3): SDV Core (`someip_broker`, `someip.enable=true`)

SELinux mode per VM is explicit in both the generated JSON and the sidecar manifest so no
permissive experimental condition is ever hidden.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

HAR_GPU_MODE = "gfxstream_guest_angle_host_swiftshader"
IVI_GPU_MODE = "guest_swiftshader"
CORE_GPU_MODE = "guest_swiftshader"

CLUSTER_WIDTH = 1920
CLUSTER_HEIGHT = 720
CLUSTER_DPI = 160
IVI_MAIN_WIDTH = 1920
IVI_MAIN_HEIGHT = 1080

DEFAULT_MEDIA_BOOTCONFIG = (
    "androidboot.sdv.instance_name=instance3 androidboot.sdv.boot_mode=unlocked "
    "androidboot.virt.address=5 androidboot.sdv.init_open_dice.sample_file=dice_handover_instance3 "
    "androidboot.sdv.vvmfactorytrust=c779a73d0595a6814ba0414a419e99ad4026ad0feb603f2ad80ee6a9e4d1adb7 "
    "androidboot.sdv.keymint.rpc.hbk=c1e9daeff3917170e81ea6fe9157ebbc95982462b6c7e622082c22db71972e83 "
    "androidboot.sdv.preprovisioned_vvmtruststore=img androidboot.sdv.ignore_avb_state=true "
    "androidboot.sdv.someip.enable=false"
)
DEFAULT_IVI_BOOTCONFIG = (
    "androidboot.sdv.instance_name=instance2 androidboot.sdv.boot_mode=unlocked "
    "androidboot.virt.address=4 androidboot.sdv.ignore_avb_state=true"
)
DEFAULT_CORE_BOOTCONFIG = (
    "androidboot.sdv.instance_name=instance1 androidboot.sdv.boot_mode=unlocked "
    "androidboot.virt.address=3 androidboot.sdv.ignore_avb_state=true "
    "androidboot.sdv.someip.enable=true"
)


class OverlayConfigError(ValueError):
    """Raised when a Cuttlefish 3-guest overlay config violates structural invariants."""


@dataclass(frozen=True)
class OverlaySpec:
    host_package: str
    har_product_out: str
    ivi_product_out: str
    core_product_out: str
    har_gpu_mode: str = HAR_GPU_MODE
    har_enforce_security: bool = False
    ivi_enforce_security: bool = False
    core_enforce_security: bool = True
    har_cpus: int = 4
    har_mem_mb: int = 4096
    ivi_cpus: int = 4
    ivi_mem_mb: int = 8192
    core_cpus: int = 4
    core_mem_mb: int = 4096
    media_bootconfig: str = DEFAULT_MEDIA_BOOTCONFIG
    ivi_bootconfig: str = DEFAULT_IVI_BOOTCONFIG
    core_bootconfig: str = DEFAULT_CORE_BOOTCONFIG


def _bool_str(flag: bool) -> str:
    return "true" if flag else "false"


def build_overlay_config(spec: OverlaySpec) -> dict[str, Any]:
    """Build the 3-guest `cvd load` configuration dict and validate it before returning."""
    cfg: dict[str, Any] = {
        "common": {
            "host_package": spec.host_package,
        },
        "instances": [
            {
                "name": "vm0",
                "disk": {"default_build": spec.har_product_out},
                "boot": {"extra_bootconfig_args": spec.media_bootconfig},
                "vm": {"cpus": spec.har_cpus, "memory_mb": spec.har_mem_mb},
                "security": {"guest_enforce_security": _bool_str(spec.har_enforce_security)},
                "graphics": {
                    "gpu_mode": spec.har_gpu_mode,
                    "displays": [
                        {"width": CLUSTER_WIDTH, "height": CLUSTER_HEIGHT, "dpi": CLUSTER_DPI},
                    ],
                },
            },
            {
                "@import": "auto",
                "name": "vm1",
                "disk": {"default_build": spec.ivi_product_out},
                "boot": {"extra_bootconfig_args": spec.ivi_bootconfig},
                "vm": {
                    "setupwizard_mode": "OPTIONAL",
                    "cpus": spec.ivi_cpus,
                    "memory_mb": spec.ivi_mem_mb,
                },
                "security": {"guest_enforce_security": _bool_str(spec.ivi_enforce_security)},
                "graphics": {
                    "gpu_mode": IVI_GPU_MODE,
                    "displays": [
                        {"width": IVI_MAIN_WIDTH, "height": IVI_MAIN_HEIGHT, "dpi": CLUSTER_DPI},
                        {
                            "width": CLUSTER_WIDTH,
                            "height": CLUSTER_HEIGHT,
                            "dpi": CLUSTER_DPI,
                            "overlays": [{"vm_index": 0, "display_index": 0}],
                        },
                    ],
                },
            },
            {
                "name": "vm2",
                "disk": {"default_build": spec.core_product_out},
                "boot": {"extra_bootconfig_args": spec.core_bootconfig},
                "vm": {"cpus": spec.core_cpus, "memory_mb": spec.core_mem_mb},
                "security": {"guest_enforce_security": _bool_str(spec.core_enforce_security)},
                "graphics": {
                    "gpu_mode": CORE_GPU_MODE,
                    "displays": [
                        {"width": 1280, "height": 720, "dpi": CLUSTER_DPI},
                    ],
                },
            },
        ],
    }
    validate_overlay_config(cfg)
    return cfg


def validate_overlay_config(cfg: dict[str, Any]) -> None:
    """Verify structural, SDV instance-uniqueness, and HAR-over-IVI overlay invariants."""
    common = cfg.get("common")
    if not isinstance(common, dict) or not common.get("host_package"):
        raise OverlayConfigError("common.host_package is required")
    instances = cfg.get("instances")
    if not isinstance(instances, list) or len(instances) != 3:
        raise OverlayConfigError("exactly 3 instances (vm0=HAR, vm1=IVI, vm2=Core) are required")

    names = [inst.get("name") for inst in instances]
    if names != ["vm0", "vm1", "vm2"]:
        raise OverlayConfigError(f"expected instance names ['vm0', 'vm1', 'vm2'], got {names}")

    seen_sdv_instances: set[str] = set()
    seen_virt_addrs: set[str] = set()
    for inst in instances:
        bcfg = str(inst.get("boot", {}).get("extra_bootconfig_args", ""))
        tokens = dict(tok.split("=", 1) for tok in bcfg.split() if "=" in tok)
        sdv_name = tokens.get("androidboot.sdv.instance_name")
        virt_addr = tokens.get("androidboot.virt.address")
        if not sdv_name or not virt_addr:
            raise OverlayConfigError(f"{inst['name']}: bootconfig missing instance_name or virt.address")
        if sdv_name in seen_sdv_instances:
            raise OverlayConfigError(f"duplicate androidboot.sdv.instance_name: {sdv_name}")
        if virt_addr in seen_virt_addrs:
            raise OverlayConfigError(f"duplicate androidboot.virt.address: {virt_addr}")
        seen_sdv_instances.add(sdv_name)
        seen_virt_addrs.add(virt_addr)
        sec = inst.get("security", {}).get("guest_enforce_security")
        if sec not in ("true", "false"):
            raise OverlayConfigError(f"{inst['name']}: guest_enforce_security must be 'true' or 'false'")

    har_displays = instances[0]["graphics"]["displays"]
    ivi_displays = instances[1]["graphics"]["displays"]
    if len(har_displays) < 1 or len(ivi_displays) < 2:
        raise OverlayConfigError("HAR requires >=1 display and IVI requires >=2 displays (display 1 = cluster)")
    har_d0 = har_displays[0]
    ivi_d1 = ivi_displays[1]
    if (har_d0["width"], har_d0["height"]) != (ivi_d1["width"], ivi_d1["height"]):
        raise OverlayConfigError(
            f"HAR display 0 ({har_d0['width']}x{har_d0['height']}) must match IVI cluster display 1 "
            f"({ivi_d1['width']}x{ivi_d1['height']})"
        )
    overlays = ivi_d1.get("overlays")
    if overlays != [{"vm_index": 0, "display_index": 0}]:
        raise OverlayConfigError(f"IVI display 1 must overlay vm0:display0, got {overlays!r}")

    core_bcfg = str(instances[2]["boot"]["extra_bootconfig_args"])
    if "androidboot.sdv.someip.enable=true" not in core_bcfg:
        raise OverlayConfigError("vm2 (SDV Core) must enable androidboot.sdv.someip.enable=true")


def render_manifest(cfg: dict[str, Any], raw_json_bytes: bytes) -> dict[str, Any]:
    """Build an explicit provenance + SELinux-mode sidecar manifest for the generated config."""
    return {
        "schema": "de4sdv-hmi-cuttlefish-overlay-manifest-v1",
        "config_sha256": hashlib.sha256(raw_json_bytes).hexdigest(),
        "cluster_geometry": {"width": CLUSTER_WIDTH, "height": CLUSTER_HEIGHT, "dpi": CLUSTER_DPI},
        "overlay": {"target_vm": "vm1", "target_display_index": 1, "source_vm": "vm0", "source_display_index": 0},
        "guests": [
            {
                "name": inst["name"],
                "product_out": inst["disk"]["default_build"],
                "gpu_mode": inst["graphics"]["gpu_mode"],
                "guest_enforce_security": inst["security"]["guest_enforce_security"] == "true",
            }
            for inst in cfg["instances"]
        ],
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Generate Cuttlefish 3-guest HAR-over-IVI overlay config")
    p.add_argument("--host-package", required=True, help="Cuttlefish host_package path (<out>/host/linux-x86)")
    p.add_argument("--har-product-out", required=True, help="sdv_har_cf product output dir")
    p.add_argument("--ivi-product-out", required=True, help="sdv_ivi_cf product output dir")
    p.add_argument("--core-product-out", required=True, help="sdv_core_cf product output dir")
    p.add_argument("--har-gpu-mode", default=HAR_GPU_MODE)
    p.add_argument("--har-enforce", action="store_true", help="Enable SELinux enforcing on vm0 (HAR)")
    p.add_argument("--ivi-enforce", action="store_true", help="Enable SELinux enforcing on vm1 (IVI)")
    p.add_argument("--core-permissive", action="store_true", help="Run vm2 (Core) permissive")
    p.add_argument("--media-bootconfig", default=DEFAULT_MEDIA_BOOTCONFIG)
    p.add_argument("--ivi-bootconfig", default=DEFAULT_IVI_BOOTCONFIG)
    p.add_argument("--core-bootconfig", default=DEFAULT_CORE_BOOTCONFIG)
    p.add_argument("--out", required=True, help="Output cvd load JSON path")
    p.add_argument("--manifest-out", help="Optional sidecar manifest JSON path")
    args = p.parse_args(argv)

    spec = OverlaySpec(
        host_package=args.host_package,
        har_product_out=args.har_product_out,
        ivi_product_out=args.ivi_product_out,
        core_product_out=args.core_product_out,
        har_gpu_mode=args.har_gpu_mode,
        har_enforce_security=args.har_enforce,
        ivi_enforce_security=args.ivi_enforce,
        core_enforce_security=not args.core_permissive,
        media_bootconfig=args.media_bootconfig,
        ivi_bootconfig=args.ivi_bootconfig,
        core_bootconfig=args.core_bootconfig,
    )
    cfg = build_overlay_config(spec)
    encoded = (json.dumps(cfg, indent=2) + "\n").encode("utf-8")
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(encoded)
    if args.manifest_out:
        mpath = Path(args.manifest_out)
        mpath.parent.mkdir(parents=True, exist_ok=True)
        mpath.write_text(json.dumps(render_manifest(cfg, encoded), indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
