"""SC-EE-001..SC-EE-004 campaign matrix and single-fault injection contract.

Enforces Phase 5 / Phase 10 run-set rules (17 canonical runs across both routes
and every link of each route):
- Nominal runs on both routes:
  - SC-EE-001 (zoneControllerRoute)
  - SC-EE-002 (directLinkRoute)
- Single-fault runs (SC-EE-003: loss, delay_300ms, repetition, corruption) on
  EVERY link of each route:
  - eeEthernetBackbone (zoneControllerRoute)
  - eeActuationZoneCANFDBus (zoneControllerRoute)
  - eeDirectCANFDLink (directLinkRoute)
- Link-down runs (SC-EE-004: link_down) on EVERY link of each route:
  - eeEthernetBackbone (zoneControllerRoute)
  - eeActuationZoneCANFDBus (zoneControllerRoute)
  - eeDirectCANFDLink (directLinkRoute)
- Each fault is injected strictly after the first valid command and at least
  500 ms before run end; each run ends 100 ms of simulation time after the
  last driving command is given.
"""

from __future__ import annotations

from dataclasses import dataclass

ROUTES = ("zoneControllerRoute", "directLinkRoute")
FAULT_KINDS = ("none", "loss", "delay_300ms", "repetition", "corruption", "link_down")

ROUTE_FAULT_LINKS: dict[str, tuple[str, ...]] = {
    "zoneControllerRoute": ("eeEthernetBackbone", "eeActuationZoneCANFDBus"),
    "directLinkRoute": ("eeDirectCANFDLink",),
}

RUN_TAIL_AFTER_LAST_COMMAND_MS = 100.0
MIN_FAULT_MARGIN_BEFORE_END_MS = 500.0
DELAY_FAULT_MAGNITUDE_MS = 300.0


@dataclass(frozen=True)
class CampaignRunSpec:
    run_id: str
    route: str
    scenario_id: str
    scenario_enum: str
    fault_kind: str
    target_link: str
    inject_after_seq: int | None
    command_count: int
    command_period_ms: float = 100.0

    @property
    def run_duration_ms(self) -> float:
        # First command at t=0, last command at (command_count - 1) * period,
        # run ends 100 ms after last command (REQ-EE-009).
        return (self.command_count - 1) * self.command_period_ms + RUN_TAIL_AFTER_LAST_COMMAND_MS

    @property
    def injection_time_ms(self) -> float | None:
        if self.inject_after_seq is None:
            return None
        return self.inject_after_seq * self.command_period_ms

    @property
    def expects_stop_response(self) -> bool:
        # Repetition costs only its copy (<= 200 ms gap); loss, corruption,
        # delay_300ms, and link_down leave > 200 ms without a valid command.
        return self.fault_kind in ("loss", "delay_300ms", "corruption", "link_down")

    def validate(self) -> None:
        if self.route not in ROUTES:
            raise ValueError(f"Unknown route: {self.route}")
        if self.fault_kind not in FAULT_KINDS:
            raise ValueError(f"Unknown fault_kind: {self.fault_kind}")
        if self.command_count < 10:
            raise ValueError(f"command_count too small for fault margin: {self.command_count}")
        if self.fault_kind == "none":
            if self.inject_after_seq is not None:
                raise ValueError("Nominal run must not specify inject_after_seq")
            if self.target_link != "none":
                raise ValueError("Nominal run must have target_link == 'none'")
            return

        if self.inject_after_seq is None or self.inject_after_seq < 1:
            raise ValueError(
                f"Fault {self.fault_kind} must be injected after the first valid command (seq >= 1)"
            )
        inj_ms = self.injection_time_ms
        assert inj_ms is not None
        margin_ms = self.run_duration_ms - inj_ms
        if margin_ms < MIN_FAULT_MARGIN_BEFORE_END_MS:
            raise ValueError(
                f"Fault injection margin {margin_ms:.1f} ms < required "
                f"{MIN_FAULT_MARGIN_BEFORE_END_MS:.1f} ms before run end"
            )
        valid_links = ROUTE_FAULT_LINKS[self.route]
        if self.target_link not in valid_links:
            raise ValueError(
                f"target_link {self.target_link!r} does not belong to {self.route} ({valid_links})"
            )


def build_canonical_campaign(
    *, command_count: int = 50, inject_after_seq: int = 10
) -> tuple[CampaignRunSpec, ...]:
    """Return the complete 17-run Phase 5 Run set covering both routes and all active links."""
    runs: list[CampaignRunSpec] = [
        CampaignRunSpec(
            run_id="zone_nominal_sc001",
            route="zoneControllerRoute",
            scenario_id="SC-EE-001",
            scenario_enum="zoneRouteNominal",
            fault_kind="none",
            target_link="none",
            inject_after_seq=None,
            command_count=command_count,
        ),
        CampaignRunSpec(
            run_id="direct_nominal_sc002",
            route="directLinkRoute",
            scenario_id="SC-EE-002",
            scenario_enum="directRouteNominal",
            fault_kind="none",
            target_link="none",
            inject_after_seq=None,
            command_count=command_count,
        ),
    ]

    for route, fault_link, prefix in (
        ("zoneControllerRoute", "eeEthernetBackbone", "zone_backbone"),
        ("zoneControllerRoute", "eeActuationZoneCANFDBus", "zone_can"),
        ("directLinkRoute", "eeDirectCANFDLink", "direct"),
    ):
        for fault in ("loss", "delay_300ms", "repetition", "corruption"):
            runs.append(
                CampaignRunSpec(
                    run_id=f"{prefix}_fault_{fault}_sc003",
                    route=route,
                    scenario_id="SC-EE-003",
                    scenario_enum="commandFaultOnRoute",
                    fault_kind=fault,
                    target_link=fault_link,
                    inject_after_seq=inject_after_seq,
                    command_count=command_count,
                )
            )
        runs.append(
            CampaignRunSpec(
                run_id=f"{prefix}_link_down_sc004",
                route=route,
                scenario_id="SC-EE-004",
                scenario_enum="linkDownOnRoute",
                fault_kind="link_down",
                target_link=fault_link,
                inject_after_seq=inject_after_seq,
                command_count=command_count,
            )
        )

    for spec in runs:
        spec.validate()
    return tuple(runs)
