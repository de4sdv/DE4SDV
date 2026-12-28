"""Synthetic ADR 0011 BaselineExportBundle (de4sdv-sysml-api-baseline-export/v1) builder for tests.

Builds a minimal, clean KerML/SysML v2 API element graph in memory matching the exact serialized
shape produced by SysIDE Automator without duplicating or mirroring any .sysml model file.
"""

from __future__ import annotations

import itertools
from typing import Any


class _GraphBuilder:
    def __init__(self) -> None:
        self._seq = itertools.count(1)
        self.elements: list[dict[str, Any]] = []

    def _id(self, prefix: str = "el") -> str:
        return f"{prefix}-{next(self._seq):05d}"

    def add(self, elem: dict[str, Any]) -> dict[str, Any]:
        self.elements.append(elem)
        return elem

    def make_enum(self, name: str, literals: list[str]) -> dict[str, Any]:
        eid = self._id("enum")
        rels: list[dict[str, str]] = []
        for lit in literals:
            lit_el = self.add({"@id": self._id("lit"), "@type": "EnumerationUsage", "declaredName": lit})
            rel = self.add({
                "@id": self._id("vmem"),
                "@type": "VariantMembership",
                "ownedRelatedElement": [{"@id": lit_el["@id"]}],
            })
            rels.append({"@id": rel["@id"]})
        return self.add({
            "@id": eid,
            "@type": "EnumerationDefinition",
            "declaredName": name,
            "ownedRelationship": rels,
        })

    def _expr_for(self, value: Any, enum_lookup: dict[str, str]) -> dict[str, Any]:
        if isinstance(value, bool):
            return self.add({"@id": self._id("bool"), "@type": "LiteralBoolean", "value": value})
        if isinstance(value, int):
            if value < 0:
                pos = self.add({"@id": self._id("int"), "@type": "LiteralInteger", "value": -value})
                fv = self.add({"@id": self._id("fv"), "@type": "FeatureValue", "ownedRelatedElement": [{"@id": pos["@id"]}]})
                p = self.add({"@id": self._id("param"), "@type": "Feature", "ownedRelationship": [{"@id": fv["@id"]}]})
                pm = self.add({"@id": self._id("pm"), "@type": "ParameterMembership", "ownedRelatedElement": [{"@id": p["@id"]}]})
                return self.add({"@id": self._id("op"), "@type": "OperatorExpression", "operator": "-", "ownedRelationship": [{"@id": pm["@id"]}]})
            return self.add({"@id": self._id("int"), "@type": "LiteralInteger", "value": value})
        if isinstance(value, float):
            if value < 0:
                pos = self.add({"@id": self._id("rat"), "@type": "LiteralRational", "value": -value})
                fv = self.add({"@id": self._id("fv"), "@type": "FeatureValue", "ownedRelatedElement": [{"@id": pos["@id"]}]})
                p = self.add({"@id": self._id("param"), "@type": "Feature", "ownedRelationship": [{"@id": fv["@id"]}]})
                pm = self.add({"@id": self._id("pm"), "@type": "ParameterMembership", "ownedRelatedElement": [{"@id": p["@id"]}]})
                return self.add({"@id": self._id("op"), "@type": "OperatorExpression", "operator": "-", "ownedRelationship": [{"@id": pm["@id"]}]})
            return self.add({"@id": self._id("rat"), "@type": "LiteralRational", "value": value})
        if isinstance(value, tuple) and len(value) == 2 and value[0] == "ENUM":
            lit_id = enum_lookup[value[1]]
            mem = self.add({"@id": self._id("mem"), "@type": "Membership", "memberElement": {"@id": lit_id}})
            return self.add({"@id": self._id("fref"), "@type": "FeatureReferenceExpression", "ownedRelationship": [{"@id": mem["@id"]}]})
        if isinstance(value, str):
            return self.add({"@id": self._id("str"), "@type": "LiteralString", "value": value})
        if isinstance(value, list):
            if len(value) == 1:
                return self._expr_for(value[0], enum_lookup)
            pms: list[dict[str, str]] = []
            for item in value:
                sub = self._expr_for(item, enum_lookup)
                fv = self.add({"@id": self._id("fv"), "@type": "FeatureValue", "ownedRelatedElement": [{"@id": sub["@id"]}]})
                p = self.add({"@id": self._id("param"), "@type": "Feature", "ownedRelationship": [{"@id": fv["@id"]}]})
                pm = self.add({"@id": self._id("pm"), "@type": "ParameterMembership", "ownedRelatedElement": [{"@id": p["@id"]}]})
                pms.append({"@id": pm["@id"]})
            return self.add({"@id": self._id("op"), "@type": "OperatorExpression", "operator": ",", "ownedRelationship": pms})
        raise TypeError(f"Unsupported synthetic value: {value!r}")

    def make_attr(self, name: str, value: Any, enum_lookup: dict[str, str]) -> dict[str, Any]:
        expr = self._expr_for(value, enum_lookup)
        fv = self.add({"@id": self._id("fv"), "@type": "FeatureValue", "ownedRelatedElement": [{"@id": expr["@id"]}]})
        return self.add({
            "@id": self._id("attr"),
            "@type": "AttributeUsage",
            "declaredName": name,
            "ownedRelationship": [{"@id": fv["@id"]}],
        })

    def make_ref_part(self, name: str, chain_segments: list[str]) -> dict[str, Any]:
        chain_rels: list[dict[str, str]] = []
        for seg in chain_segments:
            seg_el = self.add({"@id": self._id("seg"), "@type": "PartUsage", "declaredName": seg})
            fc = self.add({"@id": self._id("fc"), "@type": "FeatureChaining", "chainingFeature": {"@id": seg_el["@id"]}})
            chain_rels.append({"@id": fc["@id"]})
        feat = self.add({"@id": self._id("feat"), "@type": "Feature", "ownedRelationship": chain_rels})
        rs = self.add({"@id": self._id("rsub"), "@type": "ReferenceSubsetting", "referencedFeature": {"@id": feat["@id"]}})
        return self.add({
            "@id": self._id("rpart"),
            "@type": "PartUsage",
            "declaredName": name,
            "ownedRelationship": [{"@id": rs["@id"]}],
        })

    def make_part(
        self,
        name: str,
        *,
        short_name: str | None = None,
        attrs: dict[str, Any] | None = None,
        refs: dict[str, list[str]] | None = None,
        children: list[dict[str, Any]] | None = None,
        enum_lookup: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        el_map = enum_lookup or {}
        rels: list[dict[str, str]] = []
        for rname, segs in (refs or {}).items():
            rp = self.make_ref_part(rname, segs)
            fm = self.add({"@id": self._id("fm"), "@type": "FeatureMembership", "ownedRelatedElement": [{"@id": rp["@id"]}]})
            rels.append({"@id": fm["@id"]})
        for aname, aval in (attrs or {}).items():
            au = self.make_attr(aname, aval, el_map)
            fm = self.add({"@id": self._id("fm"), "@type": "FeatureMembership", "ownedRelatedElement": [{"@id": au["@id"]}]})
            rels.append({"@id": fm["@id"]})
        for child in children or []:
            fm = self.add({"@id": self._id("fm"), "@type": "FeatureMembership", "ownedRelatedElement": [{"@id": child["@id"]}]})
            rels.append({"@id": fm["@id"]})
        entry: dict[str, Any] = {
            "@id": self._id("part"),
            "@type": "PartUsage",
            "declaredName": name,
            "ownedRelationship": rels,
        }
        if short_name:
            entry["declaredShortName"] = short_name
        return self.add(entry)


def build_synthetic_export_bundle(
    *,
    git_commit: str = "0123456789abcdef0123456789abcdef01234567",
    ruleset_overrides: dict[str, Any] | None = None,
    process_overrides: dict[str, dict[str, Any]] | None = None,
    event_overrides: dict[str, dict[str, Any]] | None = None,
    guest_overrides: dict[str, Any] | None = None,
    weather_overrides: dict[str, dict[str, Any]] | None = None,
    schedule_overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return a valid synthetic de4sdv-sysml-api-baseline-export/v1 bundle dict."""
    g = _GraphBuilder()

    enum_specs = {
        "RoadwayClass": ["motorway", "dividedHighway", "ruralRoad", "urbanStreet", "offRampOrJunction", "unknown"],
        "LaneMarkingState": ["clear", "degraded", "absent", "unknown"],
        "OperationalZoneStatus": ["insideAuthorizedZone", "approachingZoneBoundary", "outsideAuthorizedZone", "unknown"],
        "PrecipitationClass": ["none", "lightRain", "moderateRain", "heavyRain", "snowOrSleet", "unknown"],
        "IlluminationClass": ["daylight", "twilight", "night", "glareOrLowSun", "unknown"],
        "PerceptionInputHealth": ["valid", "degraded", "occluded", "stale", "unavailable"],
        "ODDComplianceState": ["unknownFailClosed", "inODD", "boundaryWarning", "outOfODD"],
        "ODDEngagementGateKind": ["permit", "inhibit", "controlledDisengage"],
        "ODDStatusCause": [
            "nominalInsideEnvelope", "approachingZoneBoundary", "outsideRoadwayClass",
            "outsideLaneMarkings", "outsideAuthorizedZone", "outsidePrecipitation",
            "outsideVisibility", "outsideIllumination", "outsideEgoSpeed",
            "observationInvalid", "observationStale", "startupWarmup", "awaitingDriverRequest",
        ],
        "ODDMonitoringScenarioIdentity": [
            "nominalHighwayDriving", "preActivationInhibition", "weatherOrIlluminationExit",
            "speedOrZoneBoundaryExit", "unavailableOrStaleObservations", "eligibilityRecoveryAfterExit",
        ],
        "ODDMonitoringEvidenceOutcome": [
            "passBoundedVerification", "passBoundedValidation", "failObservedBehavior",
            "inconclusiveMissingEvidence", "blockedTargetRuntime", "errorEvidence",
        ],
    }

    enum_lookup: dict[str, str] = {}
    for ename, lits in enum_specs.items():
        edef = g.make_enum(ename, lits)
        for rel_ref in edef["ownedRelationship"]:
            rel = next(e for e in g.elements if e["@id"] == rel_ref["@id"])
            lit_id = rel["ownedRelatedElement"][0]["@id"]
            lit_el = next(e for e in g.elements if e["@id"] == lit_id)
            enum_lookup[f"{ename}::{lit_el['declaredName']}"] = lit_id

    # ODD-CONFIG-001 configuredProduct
    g.make_part(
        "configuredProduct",
        short_name="ODD-CONFIG-001",
        attrs={"receiptSha256": "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a"},
    )

    rs_attrs: dict[str, Any] = {
        "openOddVersion": "1.0.0",
        "oddSpecificationMode": "restrictive",
        "artifactFilename": "highway_corridor.openodd.json",
        "moduleName": "european_divided_highway_corridor_odd",
        "taxonomyName": "de4sdv_operational_domain_highway_v1",
        "runIdentityFilename": "odd_run_identity.json",
        "allowedRoadwayClasses": [("ENUM", "RoadwayClass::motorway"), ("ENUM", "RoadwayClass::dividedHighway")],
        "allowedLaneMarkingStates": ("ENUM", "LaneMarkingState::clear"),
        "allowedZoneStatuses": [
            ("ENUM", "OperationalZoneStatus::insideAuthorizedZone"),
            ("ENUM", "OperationalZoneStatus::approachingZoneBoundary"),
        ],
        "boundaryWarningZoneStatus": ("ENUM", "OperationalZoneStatus::approachingZoneBoundary"),
        "allowedPrecipitations": [("ENUM", "PrecipitationClass::none"), ("ENUM", "PrecipitationClass::lightRain")],
        "allowedIlluminations": ("ENUM", "IlluminationClass::daylight"),
        "requiredPerceptionHealth": ("ENUM", "PerceptionInputHealth::valid"),
        "startupComplianceState": ("ENUM", "ODDComplianceState::unknownFailClosed"),
        "minVisibilityRangeMeters": 150.0,
        "maxEgoSpeedKmh": 113.0,
        "freshnessCeilingMs": 200,
        "recoveryWindowMinimumMs": 3000,
        "recoveryWindowMaximumMs": 3500,
        "codCadenceMs": 100,
        "evaluationDeadlineMs": 100,
        "activationGateDeadlineMs": 200,
        "departureDisengageDeadlineMs": 300,
        "invalidSampleDisengageDeadlineMs": 200,
        "silenceDisengageDeadlineMs": 400,
        "statusPublishDeadlineMs": 200,
    }
    if ruleset_overrides:
        rs_attrs.update(ruleset_overrides)

    proc_specs = {
        "rulesetIdentityServiceDeployment": (
            ["oddMonitoringPhysicalSystem", "centralComputer", "oddMonitorSoftware", "oddRulesetAndIdentityService"],
            {
                "processName": "odd_ruleset_and_identity_service",
                "configRole": "ruleset_and_identity_publisher",
                "mwComConfigFilename": "mw_com_config_odd_ruleset_identity.json",
                "applicationId": 3620,
                "launchOrder": 1,
                "publishedServiceIds": 7420,
                "republishRateHz": 1,
                "scoreCommunicationVersion": "0.6.0",
                "scoreBaselibsVersion": "0.2.17",
            },
        ),
        "someipdDeployment": (
            ["oddMonitoringPhysicalSystem", "centralComputer", "scoreServices", "someipd"],
            {
                "processName": "odd_someipd",
                "configRole": "someip_daemon",
                "mwComConfigFilename": "mw_com_config_odd_someipd.json",
                "applicationId": 3623,
                "launchOrder": 2,
                "publishedServiceIds": 6400,
                "republishRateHz": 0,
                "scoreCommunicationVersion": "0.6.0",
                "scoreBaselibsVersion": "0.2.17",
            },
        ),
        "gatewaydDeployment": (
            ["oddMonitoringPhysicalSystem", "centralComputer", "scoreServices", "gatewayd"],
            {
                "processName": "odd_gatewayd",
                "configRole": "someip_gateway_daemon",
                "mwComConfigFilename": "mw_com_config_odd_gatewayd.json",
                "applicationId": 3622,
                "launchOrder": 3,
                "subscribedServiceIds": [7424, 6400],
                "republishRateHz": 0,
                "scoreCommunicationVersion": "0.6.0",
                "scoreBaselibsVersion": "0.2.17",
            },
        ),
        "complianceMonitorAppDeployment": (
            ["oddMonitoringPhysicalSystem", "centralComputer", "oddMonitorSoftware", "oddComplianceMonitorApplication"],
            {
                "processName": "odd_compliance_monitor",
                "configRole": "compliance_monitor_application",
                "mwComConfigFilename": "mw_com_config_odd_monitor.json",
                "applicationId": 3621,
                "launchOrder": 4,
                "publishedServiceIds": [7423, 7424],
                "subscribedServiceIds": [7420, 7421, 7422, 7425],
                "republishRateHz": 0,
                "scoreCommunicationVersion": "0.6.0",
                "scoreBaselibsVersion": "0.2.17",
            },
        ),
    }

    ev_specs = {
        "rulesetBoundsEventBinding": (
            "MAP-ODD-RULESET-BOUNDS", "startup_ruleset_bounds", "/de4sdv/odd_monitor/RulesetBounds",
            7420, "ruleset_bounds", "de4sdv/odd_monitor/ruleset_bounds", 20, 2, 256, "",
        ),
        "onboardObservationEventBinding": (
            "MAP-ODD-ONBOARD-OBSERVATION", "onboard_vss_speed_and_perception", "/de4sdv/odd_monitor/OnboardObservation",
            7421, "onboard_observation", "de4sdv/odd_monitor/onboard_observation", 25, 2, 32, "egoSpeed:Vehicle_Speed",
        ),
        "externalWorldObservationEventBinding": (
            "MAP-ODD-EXTERNAL-WORLD-OBSERVATION", "external_world_and_map_zone", "/de4sdv/odd_monitor/ExternalWorldObservation",
            7422, "external_world_observation", "de4sdv/odd_monitor/external_world_observation", 25, 2, 40, "",
        ),
        "engagementGateEventBinding": (
            "MAP-ODD-ENGAGEMENT-GATE", "engagement_gate_to_candidate_only", "/de4sdv/odd_monitor/EngagementGate",
            7423, "engagement_gate", "de4sdv/odd_monitor/engagement_gate", 25, 2, 24, "",
        ),
        "statusNotificationEventBinding": (
            "MAP-ODD-STATUS-NOTIFICATION", "status_notification_one_way_to_gateway", "/de4sdv/odd_monitor/StatusNotification",
            7424, "status_notification", "de4sdv/odd_monitor/status_notification", 25, 2, 2048, "",
        ),
        "activationRequestEventBinding": (
            "MAP-ODD-ACTIVATION-REQUEST", "driver_activation_request", "/de4sdv/odd_monitor/ActivationRequest",
            7425, "activation_request", "de4sdv/odd_monitor/activation_request", 20, 2, 16, "",
        ),
    }

    guest_attrs: dict[str, Any] = {
        "someIpServiceIdHex": "0x4df4",
        "someIpServiceIdDecimal": 19956,
        "someIpInstanceIdHex": "0x0001",
        "someIpEventIdHex": "0x8001",
        "someIpEventIdDecimal": 32769,
        "someIpEventGroupIdHex": "0x0001",
        "someIpTransport": "TCP",
        "someIpTcpPort": 30514,
        "someIpPayloadBytes": 16,
        "someIpByteOrder": "big-endian",
        "someIpUnicastAddress": "192.168.98.1",
        "someIpNetmask": "255.255.255.0",
        "someIpNetworkName": "de4sdvodd",
        "gatewayServiceTypeName": "de4sdv_odd_monitor_status_notification",
        "dataTunnelTopic": "de4sdv.odd.v1.MonitorStatusNotification",
        "dataTunnelServiceUnit": "de4sdv-odd-monitor-status",
        "sdvCoreCatalogDir": "de4sdv_odd_monitor",
        "iviPackageName": "org.de4sdv.oddstatus",
        "iviBundleName": "ODDStatusPresentation",
        "collisionWarningServiceIdHex": "0x4df1",
        "collisionWarningServiceUnit": "de4sdv-driving-warning-request",
        "keptDisjointSomeIpServices": [
            "0x4dee:30509", "0x4df0:30510", "0x4df1:30511", "0x4df2:30512", "0x4df3:30513"
        ],
    }
    if guest_overrides:
        guest_attrs.update(guest_overrides)

    weather_specs = {
        "clearDayPreset": ("clear_day", 10.0, 0.0, 0.0, 1000.0, 0.2, 45.0, "PrecipitationClass::none", 1000.0, "IlluminationClass::daylight", True),
        "lightRainPreset": ("light_rain", 60.0, 20.0, 5.0, 300.0, 0.5, 45.0, "PrecipitationClass::lightRain", 300.0, "IlluminationClass::daylight", True),
        "heavyRainPreset": ("heavy_rain", 85.0, 80.0, 10.0, 200.0, 0.5, 45.0, "PrecipitationClass::heavyRain", 200.0, "IlluminationClass::daylight", False),
        "denseFogPreset": ("dense_fog", 10.0, 0.0, 80.0, 30.0, 2.0, 45.0, "PrecipitationClass::none", 30.0, "IlluminationClass::daylight", False),
        "nightDarkPreset": ("night_dark", 10.0, 0.0, 0.0, 1000.0, 0.2, -15.0, "PrecipitationClass::none", 1000.0, "IlluminationClass::night", False),
    }

    sched_attrs: dict[str, Any] = {
        "totalJudgedRuns": 21,
        "nominalHighwayRuns": 2,
        "preActivationInhibitionRuns": 7,
        "weatherOrIlluminationExitRuns": 3,
        "speedOrZoneBoundaryExitRuns": 2,
        "unavailableOrStaleObservationRuns": 5,
        "eligibilityRecoveryRuns": 2,
        "judgedRunKeys": [
            "sc_odd_001_nominal_clear_day",
            "sc_odd_001_light_rain_boundary_warning",
            "sc_odd_002_roadway_class",
            "sc_odd_002_lane_markings",
            "sc_odd_002_authorized_zone",
            "sc_odd_002_precipitation",
            "sc_odd_002_visibility",
            "sc_odd_002_illumination",
            "sc_odd_002_ego_speed",
            "sc_odd_003_heavy_rain_exit",
            "sc_odd_003_dense_fog_exit",
            "sc_odd_003_night_exit",
            "sc_odd_004_overspeed_exit",
            "sc_odd_004_zone_boundary_exit",
            "sc_odd_005_preact_startup_warmup",
            "sc_odd_005_preact_invalid_sample",
            "sc_odd_005_preact_stream_silence",
            "sc_odd_005_active_invalid_sample",
            "sc_odd_005_active_stream_silence",
            "sc_odd_006_clean_recovery_and_manual_reengage",
            "sc_odd_006_interrupted_recovery_timer_reset",
        ],
        "orchestrationMode": "two_host_carla_score_and_aaos_sdv_bench_with_adr0011_openodd_projection",
    }
    if schedule_overrides:
        sched_attrs.update(schedule_overrides)

    role_specs = [
        ("framingModelConfigRole", "sysml_framing", "textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_system.sysml"),
        ("operationalDomainModelConfigRole", "sysml_operational_domain_types", "textual-notation-of-model/packages/architecture/operational_domain.sysml"),
        ("operationalContextModelConfigRole", "sysml_operational_context", "textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_operational_context.sysml"),
        ("needsRequirementsModelConfigRole", "sysml_needs_and_requirements", "textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_needs_requirements.sysml"),
        ("functionalArchitectureModelConfigRole", "sysml_functional_architecture", "textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_functional_architecture.sysml"),
        ("logicalArchitectureModelConfigRole", "sysml_logical_architecture", "textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_logical_architecture.sysml"),
        ("physicalSoftwareModelConfigRole", "sysml_physical_software_realization", "textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_physical_software_realization.sysml"),
        ("variabilityConfigRole", "sysml_variability_configuration", "textual-notation-of-model/packages/features/odd/odd_monitoring_variability_configuration.sysml"),
        ("verificationEvidenceModelConfigRole", "sysml_verification_and_bench_topology", "textual-notation-of-model/packages/shared-assets/verification/odd_monitoring_verification_evidence.sysml"),
        ("openOddExporterConfigRole", "adr0011_openodd_json_exporter", "scripts/export_odd_openodd_json.py"),
        ("benchContractsConfigRole", "wire_payload_contracts", "implementation/odd-monitoring-bench/contracts/include/de4sdv/odd_bench/payloads.hpp"),
    ]

    children: list[dict[str, Any]] = [g.make_part("projectedRulesetSpec", attrs=rs_attrs, enum_lookup=enum_lookup)]
    for pname, (segs, pattrs) in proc_specs.items():
        merged = dict(pattrs)
        if process_overrides and pname in process_overrides:
            merged.update(process_overrides[pname])
        children.append(g.make_part(pname, refs={"realizedElement": segs}, attrs=merged, enum_lookup=enum_lookup))
    for ename, (mid, prole, stype, sid, evn, spec, slots, max_sub, pbytes, vss) in ev_specs.items():
        eattrs: dict[str, Any] = {
            "mappingId": mid, "payloadRole": prole, "serviceTypeName": stype, "versionMajor": 1, "versionMinor": 0,
            "transportBinding": "SHM", "serviceId": sid, "eventName": evn, "eventId": 1, "instanceSpecifier": spec,
            "instanceId": 1, "libraryAsilLiteral": "QM", "numberOfSampleSlots": slots, "maxSubscribers": max_sub,
            "samplePayloadBytes": pbytes, "vssTypedField": vss,
        }
        if event_overrides and ename in event_overrides:
            eattrs.update(event_overrides[ename])
        children.append(g.make_part(ename, attrs=eattrs, enum_lookup=enum_lookup))
    children.append(
        g.make_part(
            "someIpAndGuestNotificationBinding",
            refs={
                "realizedSDVCoreGuest": ["oddMonitoringPhysicalSystem", "oddSDVCoreGuest"],
                "realizedIVIPresentation": ["oddMonitoringPhysicalSystem", "oddIVIGuest", "oddStatusPresentation"],
            },
            attrs=guest_attrs,
            enum_lookup=enum_lookup,
        )
    )
    children.append(
        g.make_part(
            "benchHarnessBinding",
            attrs={
                "candidateGateConsumerAppId": 3624,
                "reusedCandidateAppId": 3412,
                "worldPublisherAppId": 3625,
                "busObserverAppId": 3626,
                "forbiddenMonitorWriteServiceIds": [7310, 7404, 7411, 7412, 7413],
                "forbiddenMonitorWriteSomeIpHex": ["0x4dee", "0x4df0", "0x4df1", "0x4df2", "0x4df3"],
            },
            enum_lookup=enum_lookup,
        )
    )
    children.append(
        g.make_part(
            "corridorGeometryProfile",
            attrs={
                "corridorRoadId": 40,
                "corridorLaneId": -5,
                "corridorLengthMeters": 470.6,
                "nominalSpawnSMeters": 10.0,
                "approachingZoneStartSMeters": 420.0,
                "zoneExitSpawnSMeters": 360.0,
                "exitRoadId": 71,
                "missingMarkingRoadId": 29,
                "missingMarkingLaneId": -6,
                "missingMarkingSMeters": 50.0,
                "clearMarkingSMeters": 100.0,
                "nominalCruiseSpeedKmh": 90.0,
                "overspeedTargetKmh": 122.4,
                "zoneExitCruiseSpeedKmh": 43.2,
                "maxAbsLaneOffsetMeters": 1.2,
            },
            enum_lookup=enum_lookup,
        )
    )
    for wname, (pn, cl, pp, fd, fdist, ff, sun, mp, mv, mi, exp) in weather_specs.items():
        wattrs: dict[str, Any] = {
            "presetName": pn, "cloudiness": cl, "precipitationPercent": pp, "fogDensity": fd,
            "fogDistanceMeters": fdist, "fogFalloff": ff, "sunAltitudeDegrees": sun,
            "mappedPrecipitation": ("ENUM", mp), "mappedVisibilityMeters": mv,
            "mappedIllumination": ("ENUM", mi), "expectedInOdd": exp,
        }
        if weather_overrides and wname in weather_overrides:
            wattrs.update(weather_overrides[wname])
        children.append(g.make_part(wname, attrs=wattrs, enum_lookup=enum_lookup))
    children.append(g.make_part("campaignSchedule", attrs=sched_attrs, enum_lookup=enum_lookup))
    for rpart, rname, rpath in role_specs:
        children.append(g.make_part(rpart, attrs={"roleName": rname, "repoPath": rpath}, enum_lookup=enum_lookup))

    g.make_part(
        "oddMonitoringBenchRuntimeTopology",
        attrs={
            "incrementId": "INC-ODD-001",
            "configurationId": "ODD-CONFIG-001",
            "benchId": "de4sdv-odd-inc-001",
            "simulatorMap": "Town06_Opt",
            "simulatorVersionPin": "carla-1.0-14ac3b1a50",
            "vehicleBlueprint": "vehicle.lincoln.mkz",
            "fixedDeltaSeconds": 0.05,
            "codStrideTicks": 2,
            "minPostEventTailSeconds": 1.0,
            "minRecoveryTailSeconds": 4.0,
            "candidateBaselineRef": "BL-DRIVING-002-P11",
            "candidateCommitPin": "014e0e7a",
        },
        children=children,
        enum_lookup=enum_lookup,
    )

    # 13 synthetic VerificationCaseDefinitions & VerificationCaseUsages (VC-ODD-001..VC-ODD-013).
    for idx in range(1, 14):
        dname = f"ODDCaseDef{idx:03d}"
        uname = f"oddCaseUsage{idx:03d}"
        vc_id = f"VC-ODD-{idx:03d}"
        req_id = f"REQ-ODD-{idx:03d}"
        method = "inspect, analyze" if idx == 1 else ("analyze" if idx == 12 else "test, analyze")
        d_rels: list[dict[str, str]] = []
        for ak, av in (
            ("verifiedRequirement", req_id),
            ("verificationMethod", method),
            ("verificationScenarios", "SC-ODD-001 to SC-ODD-006"),
            ("verificationCriteria", f"Criteria for {req_id}"),
            ("verificationStatus", "Not started"),
        ):
            au = g.make_attr(ak, av, enum_lookup)
            fm = g.add({"@id": g._id("fm"), "@type": "FeatureMembership", "ownedRelatedElement": [{"@id": au["@id"]}]})
            d_rels.append({"@id": fm["@id"]})
        vdef = g.add({
            "@id": g._id("vcdef"),
            "@type": "VerificationCaseDefinition",
            "declaredName": dname,
            "ownedRelationship": d_rels,
        })
        ft = g.add({"@id": g._id("ft"), "@type": "FeatureTyping", "type": {"@id": vdef["@id"]}})
        g.add({
            "@id": g._id("vcuse"),
            "@type": "VerificationCaseUsage",
            "declaredShortName": vc_id,
            "declaredName": uname,
            "ownedRelationship": [{"@id": ft["@id"]}],
        })

    return {
        "schema": "de4sdv-sysml-api-baseline-export/v1",
        "git_commit": git_commit,
        "elements": g.elements,
        "element_sources": {},
        "external_references": [],
        "source_manifest": [],
    }
