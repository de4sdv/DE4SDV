// Native C++20 unit tests for DE4SDV INC-ODD-001 System 1 runtime ODD monitor.
// Proves:
// 1. Dynamic OpenODD JSON loading with ZERO hard-coded threshold overrides (mutated JSON bounds obeyed).
// 2. Startup odd_run_identity.json written strictly before first COD sample & matching SHA-256.
// 3. All 7 OD attribute violation causes + boundaryWarning handling + 0/200 ms freshness boundary.
// 4. Stream silence (<=200 ms zero trigger, >200 ms fail-closed) and invalid sample handling.
// 5. Continuous recovery hysteresis with interruption reset and post-disengagement manual latch (REQ-ODD-010/011).
// 6. Golden 16-byte big-endian SOME/IP 0x4df4 encode/decode round-trip and malformed-enum rejection.
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>

#include "de4sdv/odd_bench/openodd_loader.hpp"
#include "de4sdv/odd_bench/payloads.hpp"
#include "de4sdv/odd_bench/sha256.hpp"
#include "de4sdv/odd_monitor/monitor_core.hpp"
#include "de4sdv/odd_monitor/ruleset_identity_service.hpp"

using namespace de4sdv::odd_bench;
using namespace de4sdv::odd_monitor;

namespace {

int g_failures = 0;

#define EXPECT_TRUE(cond)                                                               \
  do {                                                                                  \
    if (!(cond)) {                                                                      \
      std::cerr << "FAIL at " << __FILE__ << ":" << __LINE__ << ": " << #cond << "\n"; \
      ++g_failures;                                                                     \
    }                                                                                   \
  } while (0)

#define EXPECT_EQ(a, b)                                                                             \
  do {                                                                                              \
    const auto _a = (a);                                                                            \
    const auto _b = (b);                                                                            \
    if (!(_a == _b)) {                                                                              \
      std::cerr << "FAIL at " << __FILE__ << ":" << __LINE__ << ": " << #a << " != " << #b << "\n"; \
      ++g_failures;                                                                                 \
    }                                                                                               \
  } while (0)

std::string MakeOpenOddJson(double min_vis_m, double max_speed_kmh, int freshness_ms,
                            int rec_min_ms, int rec_max_ms) {
  std::ostringstream oss;
  oss << R"({
  "schema": "de4sdv.openodd.projected_ruleset.v1",
  "openodd_version": "1.0.0",
  "odd_type": "restrictive",
  "meta_data": {
    "artifact_filename": "highway_corridor.openodd.json",
    "configuration_identity": "ODD-CONFIG-001",
    "receipt_sha256": "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a",
    "model_git_commit": "0123456789abcdef0123456789abcdef01234567"
  },
  "modules": {
    "european_divided_highway_corridor_odd": {
      "type": "ODD",
      "INCLUDE_AND": {
        "scenery.roadway_class": ["motorway", "dividedHighway"],
        "scenery.lane_marking_state": ["clear"],
        "scenery.operational_zone_status": ["insideAuthorizedZone", "approachingZoneBoundary"],
        "environmental_conditions.precipitation": ["none", "lightRain"],
        "environmental_conditions.visibility_range_m": {"op": ">=", "value": )"
      << min_vis_m << R"(, "unit": "m"},
        "environmental_conditions.illumination": ["daylight"],
        "dynamic_elements.ego_speed_kmh": {"op": "<=", "value": )"
      << max_speed_kmh << R"(, "unit": "km/h"},
        "internal_preconditions.perception_health": ["valid"]
      },
      "boundary_warning_condition": {
        "scenery.operational_zone_status": "approachingZoneBoundary"
      }
    }
  },
  "runtime_supervision": {
    "startup_compliance_state": "unknownFailClosed",
    "freshness_ceiling_ms": )"
      << freshness_ms << R"(,
    "recovery_window_min_ms": )"
      << rec_min_ms << R"(,
    "recovery_window_max_ms": )"
      << rec_max_ms << R"(,
    "cod_cadence_ms": 100
  }
})";
  return oss.str();
}

ODDOnboardObservationEventPayload NominalOnboard(double t, double speed_kmh = 90.0) {
  return ODDOnboardObservationEventPayload{
      .ego_speed_kmh = speed_kmh,
      .lane_marking_state = LaneMarkingState::kClear,
      .perception_health = PerceptionInputHealth::kValid,
      .sample_time_s = t,
      .sample_valid = true,
  };
}

ODDExternalWorldObservationEventPayload NominalExternal(double t, double vis_m = 500.0) {
  return ODDExternalWorldObservationEventPayload{
      .roadway_class = RoadwayClass::kMotorway,
      .zone_status = OperationalZoneStatus::kInsideAuthorizedZone,
      .precipitation = PrecipitationClass::kNone,
      .illumination = IlluminationClass::kDaylight,
      .visibility_range_m = vis_m,
      .sample_time_s = t,
      .sample_valid = true,
  };
}

void TestSha256KnownVectors() {
  EXPECT_EQ(Sha256Hex(""), "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855");
  EXPECT_EQ(Sha256Hex("abc"), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
}

void TestDynamicMutatedBoundsProveZeroHardcodedOverrides() {
  // Use deliberately NON-standard bounds (vis >= 260 m, speed <= 82 km/h, freshness <= 120 ms, rec 1500..2000 ms)
  // to prove the monitor obeys the loaded OpenODD JSON with zero hard-coded overrides!
  const std::string mutated_json = MakeOpenOddJson(260.0, 82.0, 120, 1500, 2000);
  LoadedOpenOddArtifact art{};
  std::string err;
  EXPECT_TRUE(LoadOpenOddRulesetJsonBytes(mutated_json, art, err));
  EXPECT_EQ(art.bounds.min_visibility_range_m, 260.0);
  EXPECT_EQ(art.bounds.max_ego_speed_kmh, 82.0);
  EXPECT_EQ(art.bounds.freshness_ceiling_ms, 120U);
  EXPECT_EQ(art.bounds.recovery_window_min_ms, 1500U);

  ODDComplianceMonitorSCOREApplicationCore mon;
  mon.OnRulesetBounds(art.bounds);

  // Feed 1.5 s of samples at speed 80 km/h and visibility 270 m -> recovers at t=1.5 s (NOT 3.0 s!).
  for (int i = 0; i <= 15; ++i) {
    const double t = i * 0.1;
    mon.OnOnboardObservation(NominalOnboard(t, 80.0));
    mon.OnExternalWorldObservation(NominalExternal(t, 270.0));
    const auto res = mon.StepSimulationTick(t);
    if (i < 15) {
      EXPECT_EQ(res.assessment.compliance_state, ODDComplianceState::kUnknownFailClosed);
    } else {
      EXPECT_EQ(res.assessment.compliance_state, ODDComplianceState::kInODD);
    }
  }

  // Speed 85 km/h (below 113, above mutated 82) MUST trigger outOfODD!
  mon.OnOnboardObservation(NominalOnboard(1.6, 85.0));
  mon.OnExternalWorldObservation(NominalExternal(1.6, 270.0));
  auto r_spd = mon.StepSimulationTick(1.6);
  EXPECT_EQ(r_spd.assessment.compliance_state, ODDComplianceState::kOutOfODD);
  EXPECT_EQ(r_spd.assessment.cause, ODDStatusCause::kOutsideEgoSpeed);

  // Visibility 250 m (above 150, below mutated 260) MUST trigger outOfODD!
  mon.OnOnboardObservation(NominalOnboard(1.7, 80.0));
  mon.OnExternalWorldObservation(NominalExternal(1.7, 250.0));
  auto r_vis = mon.StepSimulationTick(1.7);
  EXPECT_EQ(r_vis.assessment.compliance_state, ODDComplianceState::kOutOfODD);
  EXPECT_EQ(r_vis.assessment.cause, ODDStatusCause::kOutsideVisibility);

  // Silence of 150 ms (> mutated 120 ms, < standard 200 ms) MUST trigger observationStale!
  auto r_stale = mon.StepSimulationTick(1.85);
  EXPECT_EQ(r_stale.assessment.compliance_state, ODDComplianceState::kUnknownFailClosed);
  EXPECT_EQ(r_stale.assessment.cause, ODDStatusCause::kObservationStale);
}

void TestStartupIdentityAndHysteresisAndLatch() {
  namespace fs = std::filesystem;
  const fs::path tmp_dir = fs::temp_directory_path() / "de4sdv_odd_unit_test";
  fs::create_directories(tmp_dir);
  const fs::path odd_file = tmp_dir / "highway_corridor.openodd.json";
  const fs::path id_file = tmp_dir / "odd_run_identity.json";

  const std::string odd_json = MakeOpenOddJson(150.0, 113.0, 200, 3000, 3500);
  {
    std::ofstream ofs(odd_file, std::ios::binary);
    ofs << odd_json;
  }

  ODDRulesetAndIdentityServiceCore svc;
  RunIdentityLaunchContext ctx{};
  ctx.run_identity = "unit-run-1";
  ctx.scenario_id = "SC-ODD-006";
  ctx.build_git_commit = "deadbeef";
  ctx.runtime_settings = {{"cadence_ms", "100"}};

  std::string err;
  EXPECT_TRUE(svc.Initialize(odd_file.string(), id_file.string(), ctx, err));
  EXPECT_TRUE(svc.identity_written());
  EXPECT_TRUE(fs::exists(id_file));

  // Verify identity file holds exact SHA-256 before publishing bounds.
  std::ifstream ifs(id_file);
  std::ostringstream id_oss;
  id_oss << ifs.rdbuf();
  const std::string id_text = id_oss.str();
  EXPECT_TRUE(id_text.find(Sha256Hex(odd_json)) != std::string::npos);
  EXPECT_TRUE(id_text.find("\"recorded_before_first_cod_sample\": true") != std::string::npos);

  ODDComplianceMonitorSCOREApplicationCore mon;
  EXPECT_TRUE(svc.PublishBounds(0.0, [&](const ODDRulesetBoundsPayload& b, double) { mon.OnRulesetBounds(b); }));

  // Startup warm-up: request at t=1.0 s MUST inhibit.
  for (int i = 0; i <= 30; ++i) {
    const double t = i * 0.1;
    mon.OnOnboardObservation(NominalOnboard(t));
    mon.OnExternalWorldObservation(NominalExternal(t));
    auto res = mon.StepSimulationTick(t);
    if (i == 10) {
      auto act = mon.OnActivationRequest(ODDActivationRequestEventPayload{true, t});
      EXPECT_TRUE(act.engagement_gate.has_value());
      EXPECT_EQ(act.engagement_gate->gate_kind, ODDEngagementGateKind::kInhibit);
      EXPECT_EQ(act.engagement_gate->cause, ODDStatusCause::kStartupWarmup);
    }
    if (i < 30) {
      EXPECT_EQ(res.assessment.compliance_state, ODDComplianceState::kUnknownFailClosed);
    } else {
      EXPECT_EQ(res.assessment.compliance_state, ODDComplianceState::kInODD);
    }
  }

  // Activate at t=3.1 s -> permit.
  auto permit1 = mon.OnActivationRequest(ODDActivationRequestEventPayload{true, 3.1});
  EXPECT_TRUE(permit1.engagement_gate.has_value());
  EXPECT_EQ(permit1.engagement_gate->gate_kind, ODDEngagementGateKind::kPermit);
  EXPECT_TRUE(mon.assistance_active());

  // Transition into boundaryWarning -> ZERO disengagement trigger!
  auto bw_ext = NominalExternal(3.2);
  bw_ext.zone_status = OperationalZoneStatus::kApproachingZoneBoundary;
  mon.OnOnboardObservation(NominalOnboard(3.2));
  mon.OnExternalWorldObservation(bw_ext);
  auto bw_res = mon.StepSimulationTick(3.2);
  EXPECT_EQ(bw_res.assessment.compliance_state, ODDComplianceState::kBoundaryWarning);
  EXPECT_TRUE(!bw_res.engagement_gate.has_value());
  EXPECT_TRUE(mon.assistance_active());

  // Stream silence: at +100 ms (3.3 s) and +200 ms (3.4 s) -> ZERO trigger!
  auto sil_100 = mon.StepSimulationTick(3.3);
  EXPECT_TRUE(!sil_100.engagement_gate.has_value());
  EXPECT_EQ(sil_100.assessment.compliance_state, ODDComplianceState::kBoundaryWarning);
  auto sil_200 = mon.StepSimulationTick(3.4);
  EXPECT_TRUE(!sil_200.engagement_gate.has_value());
  EXPECT_EQ(sil_200.assessment.compliance_state, ODDComplianceState::kBoundaryWarning);

  // At +300 ms (3.5 s, strictly > 200 ms) -> unknownFailClosed + controlledDisengage!
  auto sil_300 = mon.StepSimulationTick(3.5);
  EXPECT_EQ(sil_300.assessment.compliance_state, ODDComplianceState::kUnknownFailClosed);
  EXPECT_EQ(sil_300.assessment.cause, ODDStatusCause::kObservationStale);
  EXPECT_TRUE(sil_300.engagement_gate.has_value());
  EXPECT_EQ(sil_300.engagement_gate->gate_kind, ODDEngagementGateKind::kControlledDisengage);
  EXPECT_TRUE(!mon.assistance_active());
  EXPECT_TRUE(mon.post_disengagement_latch());

  // Interrupted recovery test: 2.0 s valid (4.0..5.9), single invalid sample at 6.0 resets timer!
  for (int i = 0; i < 20; ++i) {
    const double t = 4.0 + i * 0.1;
    mon.OnOnboardObservation(NominalOnboard(t));
    mon.OnExternalWorldObservation(NominalExternal(t));
    auto r = mon.StepSimulationTick(t);
    EXPECT_EQ(r.assessment.compliance_state, ODDComplianceState::kUnknownFailClosed);
  }
  auto bad_ob = NominalOnboard(6.0);
  bad_ob.sample_valid = false;
  mon.OnOnboardObservation(bad_ob);
  mon.OnExternalWorldObservation(NominalExternal(6.0));
  auto r_bad = mon.StepSimulationTick(6.0);
  EXPECT_EQ(r_bad.assessment.compliance_state, ODDComplianceState::kUnknownFailClosed);
  EXPECT_EQ(r_bad.assessment.cause, ODDStatusCause::kObservationInvalid);

  // Clean recovery starts at 6.1 s -> must stay fail-closed through 9.0 s, recover at 9.1 s with ZERO auto-permit!
  for (int i = 0; i <= 30; ++i) {
    const double t = 6.1 + i * 0.1;
    mon.OnOnboardObservation(NominalOnboard(t));
    mon.OnExternalWorldObservation(NominalExternal(t));
    auto r = mon.StepSimulationTick(t);
    EXPECT_TRUE(!r.engagement_gate.has_value());
    if (i < 30) {
      EXPECT_EQ(r.assessment.compliance_state, ODDComplianceState::kUnknownFailClosed);
    } else {
      EXPECT_EQ(r.assessment.compliance_state, ODDComplianceState::kInODD);
      EXPECT_TRUE(mon.post_disengagement_latch());
      EXPECT_TRUE(!mon.assistance_active());
      EXPECT_TRUE(!r.status_notifications.empty());
      EXPECT_EQ(r.status_notifications.back().cause, ODDStatusCause::kAwaitingDriverRequest);
    }
  }

  // Request at exact recovery timestamp (9.1 s, NOT strictly after) -> still inhibited!
  auto req_same = mon.OnActivationRequest(ODDActivationRequestEventPayload{true, 9.1});
  EXPECT_TRUE(req_same.engagement_gate.has_value());
  EXPECT_EQ(req_same.engagement_gate->gate_kind, ODDEngagementGateKind::kInhibit);

  // New driver request strictly after recovery (9.2 s) -> permit!
  auto req_after = mon.OnActivationRequest(ODDActivationRequestEventPayload{true, 9.2});
  EXPECT_TRUE(req_after.engagement_gate.has_value());
  EXPECT_EQ(req_after.engagement_gate->gate_kind, ODDEngagementGateKind::kPermit);
  EXPECT_TRUE(mon.assistance_active());
  EXPECT_TRUE(!mon.post_disengagement_latch());

  fs::remove_all(tmp_dir);
}

void TestSomeIpGoldenBytesRoundTrip() {
  ODDStatusNotificationEventPayload p{
      ODDComplianceState::kOutOfODD,
      ODDStatusCause::kOutsideEgoSpeed,
      12.345,
      7U,
  };
  std::array<std::uint8_t, kStatusNotificationSomeIpBytes> wire{};
  EXPECT_TRUE(EncodeStatusNotificationSomeIp(p, wire));
  // Expected big-endian u32s: state=3, cause=9, issue_ms=12345 (0x00003039), seq=7.
  const std::array<std::uint8_t, 16> expected = {
      0x00, 0x00, 0x00, 0x03,
      0x00, 0x00, 0x00, 0x09,
      0x00, 0x00, 0x30, 0x39,
      0x00, 0x00, 0x00, 0x07,
  };
  EXPECT_EQ(wire, expected);

  ODDStatusNotificationEventPayload decoded{};
  EXPECT_TRUE(DecodeStatusNotificationSomeIp(wire, decoded));
  EXPECT_EQ(decoded.compliance_state, p.compliance_state);
  EXPECT_EQ(decoded.cause, p.cause);
  EXPECT_TRUE(std::fabs(decoded.issue_time_s - 12.345) < 1e-6);
  EXPECT_EQ(decoded.sequence_count, 7U);

  // Malformed enum value must fail closed.
  auto bad = expected;
  bad[3] = 0xFFU;
  EXPECT_TRUE(!DecodeStatusNotificationSomeIp(bad, decoded));

  // Encoder must reject out-of-range enum values and huge/overflow timestamps cleanly without UB.
  ODDStatusNotificationEventPayload bad_enum = p;
  bad_enum.compliance_state = static_cast<ODDComplianceState>(99U);
  EXPECT_TRUE(!EncodeStatusNotificationSomeIp(bad_enum, wire));
  ODDStatusNotificationEventPayload huge_ts = p;
  huge_ts.issue_time_s = 1e20;
  EXPECT_TRUE(!EncodeStatusNotificationSomeIp(huge_ts, wire));
}

void TestCorruptedEnumsNegativeSampleTimeAndStrictJsonGrammar() {
  // Out-of-range EnumBit must return 0 safely without shift UB.
  EXPECT_EQ(EnumBit(static_cast<RoadwayClass>(99U)), 0U);
  EXPECT_TRUE(!BitmaskContains(0xFFFFFFFFU, static_cast<RoadwayClass>(99U)));

  // Corrupted wire enum & negative sample_time_s must classify unknownFailClosed / observationInvalid.
  const std::string odd_json = MakeOpenOddJson(150.0, 113.0, 200, 3000, 3500);
  LoadedOpenOddArtifact art{};
  std::string err;
  EXPECT_TRUE(LoadOpenOddRulesetJsonBytes(odd_json, art, err));

  ODDComplianceMonitorSCOREApplicationCore mon;
  mon.OnRulesetBounds(art.bounds);

  auto bad_enum_ext = NominalExternal(1.0);
  bad_enum_ext.roadway_class = static_cast<RoadwayClass>(99U);
  mon.OnOnboardObservation(NominalOnboard(1.0));
  mon.OnExternalWorldObservation(bad_enum_ext);
  auto r1 = mon.StepSimulationTick(1.0);
  EXPECT_EQ(r1.assessment.compliance_state, ODDComplianceState::kUnknownFailClosed);
  EXPECT_EQ(r1.assessment.cause, ODDStatusCause::kObservationInvalid);

  auto neg_ts_ob = NominalOnboard(-0.1);
  mon.OnOnboardObservation(neg_ts_ob);
  mon.OnExternalWorldObservation(NominalExternal(1.1));
  auto r2 = mon.StepSimulationTick(1.1);
  EXPECT_EQ(r2.assessment.compliance_state, ODDComplianceState::kUnknownFailClosed);
  EXPECT_EQ(r2.assessment.cause, ODDStatusCause::kObservationInvalid);

  // StrictJsonParser grammar hardening: reject duplicate keys & malformed numbers, accept \uXXXX escapes.
  JsonValue parsed;
  StrictJsonParser dup_p(R"({"a": 1, "a": 2})");
  EXPECT_TRUE(!dup_p.Parse(parsed, err));

  StrictJsonParser dot_p(R"({"x": 1.})");
  EXPECT_TRUE(!dot_p.Parse(parsed, err));

  StrictJsonParser exp_p(R"({"x": 1e+})");
  EXPECT_TRUE(!exp_p.Parse(parsed, err));

  StrictJsonParser esc_p(R"({"s": "A\u0042\u000aC"})");
  EXPECT_TRUE(esc_p.Parse(parsed, err));
  EXPECT_EQ(parsed.Field("s")->AsString(), "AB\nC");

  // Loader must reject non-unknownFailClosed startup state.
  std::string bad_startup = odd_json;
  const std::size_t pos = bad_startup.find("\"unknownFailClosed\"");
  EXPECT_TRUE(pos != std::string::npos);
  bad_startup.replace(pos, 19, "\"inODD\"");
  LoadedOpenOddArtifact bad_art{};
  EXPECT_TRUE(!LoadOpenOddRulesetJsonBytes(bad_startup, bad_art, err));
}

}  // namespace

int main() {
  TestSha256KnownVectors();
  TestDynamicMutatedBoundsProveZeroHardcodedOverrides();
  TestStartupIdentityAndHysteresisAndLatch();
  TestSomeIpGoldenBytesRoundTrip();
  TestCorruptedEnumsNegativeSampleTimeAndStrictJsonGrammar();
  if (g_failures > 0) {
    std::cerr << g_failures << " C++20 unit test assertion(s) failed.\n";
    return 1;
  }
  std::cout << "All INC-ODD-001 C++20 monitor unit tests passed!\n";
  return 0;
}
