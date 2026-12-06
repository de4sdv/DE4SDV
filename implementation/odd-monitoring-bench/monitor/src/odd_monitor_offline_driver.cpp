// Offline deterministic driver running the real C++20 System 1 monitor cores
// (ODDRulesetAndIdentityServiceCore + ODDComplianceMonitorSCOREApplicationCore)
// over a JSONL stimulus trace and writing odd_run_identity.json + bus/SOME/IP logs.
//
// Zero hard-coded highway ODD numeric bounds exist here (REQ-ODD-001).
// Zero AEBS interfaces exist here (REQ-ODD-012).
#include <array>
#include <cmath>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <sstream>
#include <string>

#include "de4sdv/odd_bench/openodd_loader.hpp"
#include "de4sdv/odd_bench/payloads.hpp"
#include "de4sdv/odd_monitor/monitor_core.hpp"
#include "de4sdv/odd_monitor/ruleset_identity_service.hpp"

namespace {

std::string BytesToHex(const std::array<std::uint8_t, de4sdv::odd_bench::kStatusNotificationSomeIpBytes>& bytes) {
  std::string out;
  out.reserve(bytes.size() * 2);
  for (std::uint8_t b : bytes) {
    char pair[3];
    std::snprintf(pair, sizeof(pair), "%02x", static_cast<unsigned>(b));
    out.append(pair, 2);
  }
  return out;
}

std::string FmtTime(double t) {
  std::ostringstream oss;
  oss << std::fixed << std::setprecision(6) << t;
  return oss.str();
}

bool RequireNumber(const de4sdv::odd_bench::JsonValue& obj, const char* key, double& out, std::string& err) {
  const auto* v = obj.Field(key);
  if (!v || !v->IsNumber() || !std::isfinite(v->AsNumber())) {
    err = std::string("missing or non-finite numeric field '") + key + "'";
    return false;
  }
  out = v->AsNumber();
  return true;
}

bool RequireString(const de4sdv::odd_bench::JsonValue& obj, const char* key, std::string& out, std::string& err) {
  const auto* v = obj.Field(key);
  if (!v || !v->IsString()) {
    err = std::string("missing or non-string field '") + key + "'";
    return false;
  }
  out = v->AsString();
  return true;
}

bool RequireBool(const de4sdv::odd_bench::JsonValue& obj, const char* key, bool& out, std::string& err) {
  const auto* v = obj.Field(key);
  if (!v || !v->IsBool()) {
    err = std::string("missing or non-boolean field '") + key + "'";
    return false;
  }
  out = v->AsBool();
  return true;
}

}  // namespace

int main(int argc, char** argv) {
  std::string openodd_path;
  std::string stimulus_path;
  std::string out_dir;
  std::string run_identity = "offline-rehearsal-run";
  std::string scenario_id = "SC-ODD-001";
  std::string build_commit = "unknown";
  std::string diff_path;

  for (int i = 1; i < argc; ++i) {
    const std::string arg(argv[i]);
    auto next = [&](std::string& dst) -> bool {
      if (i + 1 >= argc) return false;
      dst = argv[++i];
      return true;
    };
    if (arg == "--openodd-json" && next(openodd_path)) continue;
    if (arg == "--stimulus-jsonl" && next(stimulus_path)) continue;
    if (arg == "--out-dir" && next(out_dir)) continue;
    if (arg == "--run-identity" && next(run_identity)) continue;
    if (arg == "--scenario-id" && next(scenario_id)) continue;
    if (arg == "--build-commit" && next(build_commit)) continue;
    if (arg == "--source-diff" && next(diff_path)) continue;
    std::cerr << "Unknown or incomplete argument: " << arg << "\n";
    return 2;
  }

  if (openodd_path.empty() || stimulus_path.empty() || out_dir.empty()) {
    std::cerr << "Usage: odd_monitor_offline_driver --openodd-json <file> --stimulus-jsonl <file> --out-dir <dir>\n";
    return 2;
  }

  namespace fs = std::filesystem;
  std::error_code ec;
  fs::create_directories(out_dir, ec);
  if (ec) {
    std::cerr << "Cannot create out_dir: " << ec.message() << "\n";
    return 1;
  }

  // Step 1: Launch ODDRulesetAndIdentityService FIRST; write odd_run_identity.json BEFORE first COD sample.
  de4sdv::odd_monitor::ODDRulesetAndIdentityServiceCore ruleset_svc;
  de4sdv::odd_monitor::RunIdentityLaunchContext ctx{};
  ctx.run_identity = run_identity;
  ctx.scenario_id = scenario_id;
  ctx.build_git_commit = build_commit;
  ctx.source_diff_path = diff_path;
  ctx.runtime_settings = {
      {"execution_mode", "offline_rehearsal_cpp20_core"},
      {"mw_com_ruleset_service_id", "7420"},
      {"mw_com_onboard_service_id", "7421"},
      {"mw_com_external_service_id", "7422"},
      {"mw_com_gate_service_id", "7423"},
      {"mw_com_status_service_id", "7424"},
      {"mw_com_activation_service_id", "7425"},
      {"someip_status_service_id", "0x4df4"},
      {"someip_status_tcp_port", "30514"},
  };

  const std::string identity_path = (fs::path(out_dir) / "odd_run_identity.json").string();
  std::string err;
  if (!ruleset_svc.Initialize(openodd_path, identity_path, ctx, err)) {
    std::cerr << "ODDRulesetAndIdentityService initialization failed: " << err << "\n";
    return 1;
  }

  // Open and verify all eight structured simulation-timestamped output logs.
  std::ofstream log_7420(fs::path(out_dir) / "mw_com_7420_ruleset.jsonl");
  std::ofstream log_7421(fs::path(out_dir) / "mw_com_7421_onboard.jsonl");
  std::ofstream log_7422(fs::path(out_dir) / "mw_com_7422_external.jsonl");
  std::ofstream log_7425(fs::path(out_dir) / "mw_com_7425_activation.jsonl");
  std::ofstream log_assess(fs::path(out_dir) / "inproc_assessments.jsonl");
  std::ofstream log_7423(fs::path(out_dir) / "mw_com_7423_engagement_gate.jsonl");
  std::ofstream log_7424(fs::path(out_dir) / "mw_com_7424_status_notification.jsonl");
  std::ofstream log_someip(fs::path(out_dir) / "someip_0x4df4_frames.jsonl");

  std::array<std::ofstream*, 8> all_logs = {
      &log_7420, &log_7421, &log_7422, &log_7425, &log_assess, &log_7423, &log_7424, &log_someip};
  for (std::ofstream* os : all_logs) {
    if (!os->is_open()) {
      std::cerr << "Failed to open one or more output log files under " << out_dir << "\n";
      return 1;
    }
  }

  de4sdv::odd_monitor::ODDComplianceMonitorSCOREApplicationCore monitor;

  // Publish startup ruleset bounds on mw::com 7420 at t=0.0 before any COD sample arrives.
  ruleset_svc.PublishBounds(0.0, [&](const de4sdv::odd_bench::ODDRulesetBoundsPayload& b, double sim_t) {
    monitor.OnRulesetBounds(b);
    log_7420 << "{\"sim_time_s\":" << FmtTime(sim_t)
             << ",\"service_id\":7420,\"openodd_artifact_name\":\"" << b.openodd_artifact_name.data()
             << "\",\"openodd_sha256\":\"" << b.openodd_sha256.data()
             << "\",\"min_visibility_range_m\":" << b.min_visibility_range_m
             << ",\"max_ego_speed_kmh\":" << b.max_ego_speed_kmh
             << ",\"freshness_ceiling_ms\":" << b.freshness_ceiling_ms
             << ",\"recovery_window_min_ms\":" << b.recovery_window_min_ms
             << ",\"recovery_window_max_ms\":" << b.recovery_window_max_ms << "}\n";
  });

  std::ifstream stim(stimulus_path);
  if (!stim.is_open()) {
    std::cerr << "Cannot open stimulus file: " << stimulus_path << "\n";
    return 1;
  }

  auto emit_gate_and_status = [&](const de4sdv::odd_monitor::ODDComplianceMonitorSCOREApplicationCore::TickResult& r,
                                  double sim_t) {
    if (r.engagement_gate.has_value()) {
      const auto& g = *r.engagement_gate;
      log_7423 << "{\"sim_time_s\":" << FmtTime(sim_t)
               << ",\"service_id\":7423,\"gate_kind\":\"" << de4sdv::odd_bench::ToString(g.gate_kind)
               << "\",\"cause\":\"" << de4sdv::odd_bench::ToString(g.cause)
               << "\",\"issue_time_s\":" << FmtTime(g.issue_time_s)
               << ",\"sequence_count\":" << g.sequence_count << "}\n";
    }
    for (const auto& s : r.status_notifications) {
      log_7424 << "{\"sim_time_s\":" << FmtTime(sim_t)
               << ",\"service_id\":7424,\"compliance_state\":\"" << de4sdv::odd_bench::ToString(s.compliance_state)
               << "\",\"cause\":\"" << de4sdv::odd_bench::ToString(s.cause)
               << "\",\"issue_time_s\":" << FmtTime(s.issue_time_s)
               << ",\"sequence_count\":" << s.sequence_count << "}\n";
      std::array<std::uint8_t, de4sdv::odd_bench::kStatusNotificationSomeIpBytes> frame{};
      if (de4sdv::odd_bench::EncodeStatusNotificationSomeIp(s, frame)) {
        log_someip << "{\"sim_time_s\":" << FmtTime(sim_t)
                   << ",\"someip_service_id\":\"0x4df4\",\"tcp_port\":30514"
                   << ",\"data_tunnel_topic\":\"de4sdv.odd.v1.MonitorStatusNotification\""
                   << ",\"data_tunnel_unit\":\"de4sdv-odd-monitor-status\""
                   << ",\"compliance_state\":\"" << de4sdv::odd_bench::ToString(s.compliance_state)
                   << "\",\"cause\":\"" << de4sdv::odd_bench::ToString(s.cause)
                   << "\",\"issue_time_s\":" << FmtTime(s.issue_time_s)
                   << ",\"sequence_count\":" << s.sequence_count
                   << ",\"payload_hex\":\"" << BytesToHex(frame) << "\"}\n";
      }
    }
  };

  double next_republish_s = 1.0;
  std::string line;
  std::size_t line_no = 0;
  while (std::getline(stim, line)) {
    ++line_no;
    if (line.empty()) continue;
    de4sdv::odd_bench::JsonValue obj;
    de4sdv::odd_bench::StrictJsonParser parser(line);
    if (!parser.Parse(obj, err) || !obj.IsObject()) {
      std::cerr << "Malformed stimulus JSON at line " << line_no << ": " << err << "\n";
      return 1;
    }
    std::string kind;
    double sim_t = 0.0;
    if (!RequireString(obj, "kind", kind, err) || !RequireNumber(obj, "sim_time_s", sim_t, err)) {
      std::cerr << "Stimulus line " << line_no << ": " << err << "\n";
      return 1;
    }

    if (sim_t + 1e-6 >= next_republish_s) {
      ruleset_svc.PublishBounds(sim_t, [&](const de4sdv::odd_bench::ODDRulesetBoundsPayload& b, double t) {
        monitor.OnRulesetBounds(b);
        log_7420 << "{\"sim_time_s\":" << FmtTime(t)
                 << ",\"service_id\":7420,\"openodd_artifact_name\":\"" << b.openodd_artifact_name.data()
                 << "\",\"openodd_sha256\":\"" << b.openodd_sha256.data() << "\"}\n";
      });
      next_republish_s = std::floor(sim_t) + 1.0;
    }

    if (kind == "onboard") {
      de4sdv::odd_bench::ODDOnboardObservationEventPayload ob{};
      std::string lm_s, ph_s;
      if (!RequireNumber(obj, "ego_speed_kmh", ob.ego_speed_kmh, err) ||
          !RequireString(obj, "lane_marking_state", lm_s, err) ||
          !RequireString(obj, "perception_health", ph_s, err) ||
          !RequireNumber(obj, "sample_time_s", ob.sample_time_s, err) ||
          !RequireBool(obj, "sample_valid", ob.sample_valid, err)) {
        std::cerr << "Stimulus line " << line_no << " (onboard): " << err << "\n";
        return 1;
      }
      ob.lane_marking_state = de4sdv::odd_bench::ParseLaneMarkingState(lm_s)
                                  .value_or(de4sdv::odd_bench::LaneMarkingState::kUnknown);
      ob.perception_health = de4sdv::odd_bench::ParsePerceptionInputHealth(ph_s)
                                 .value_or(de4sdv::odd_bench::PerceptionInputHealth::kUnavailable);
      monitor.OnOnboardObservation(ob);
      log_7421 << "{\"sim_time_s\":" << FmtTime(sim_t)
               << ",\"service_id\":7421,\"source_tag\":\"onboard_vss\""
               << ",\"ego_speed_kmh\":" << ob.ego_speed_kmh
               << ",\"lane_marking_state\":\"" << de4sdv::odd_bench::ToString(ob.lane_marking_state)
               << "\",\"perception_health\":\"" << de4sdv::odd_bench::ToString(ob.perception_health)
               << "\",\"sample_time_s\":" << FmtTime(ob.sample_time_s)
               << ",\"sample_valid\":" << (ob.sample_valid ? "true" : "false") << "}\n";
    } else if (kind == "external") {
      de4sdv::odd_bench::ODDExternalWorldObservationEventPayload ex{};
      std::string rw_s, zn_s, pr_s, il_s;
      if (!RequireString(obj, "roadway_class", rw_s, err) ||
          !RequireString(obj, "zone_status", zn_s, err) ||
          !RequireString(obj, "precipitation", pr_s, err) ||
          !RequireNumber(obj, "visibility_range_m", ex.visibility_range_m, err) ||
          !RequireString(obj, "illumination", il_s, err) ||
          !RequireNumber(obj, "sample_time_s", ex.sample_time_s, err) ||
          !RequireBool(obj, "sample_valid", ex.sample_valid, err)) {
        std::cerr << "Stimulus line " << line_no << " (external): " << err << "\n";
        return 1;
      }
      ex.roadway_class = de4sdv::odd_bench::ParseRoadwayClass(rw_s)
                             .value_or(de4sdv::odd_bench::RoadwayClass::kUnknown);
      ex.zone_status = de4sdv::odd_bench::ParseOperationalZoneStatus(zn_s)
                           .value_or(de4sdv::odd_bench::OperationalZoneStatus::kUnknown);
      ex.precipitation = de4sdv::odd_bench::ParsePrecipitationClass(pr_s)
                             .value_or(de4sdv::odd_bench::PrecipitationClass::kUnknown);
      ex.illumination = de4sdv::odd_bench::ParseIlluminationClass(il_s)
                            .value_or(de4sdv::odd_bench::IlluminationClass::kUnknown);
      monitor.OnExternalWorldObservation(ex);
      log_7422 << "{\"sim_time_s\":" << FmtTime(sim_t)
               << ",\"service_id\":7422,\"source_tag\":\"external_world_oracle\""
               << ",\"roadway_class\":\"" << de4sdv::odd_bench::ToString(ex.roadway_class)
               << "\",\"zone_status\":\"" << de4sdv::odd_bench::ToString(ex.zone_status)
               << "\",\"precipitation\":\"" << de4sdv::odd_bench::ToString(ex.precipitation)
               << "\",\"visibility_range_m\":" << ex.visibility_range_m
               << ",\"illumination\":\"" << de4sdv::odd_bench::ToString(ex.illumination)
               << "\",\"sample_time_s\":" << FmtTime(ex.sample_time_s)
               << ",\"sample_valid\":" << (ex.sample_valid ? "true" : "false") << "}\n";
    } else if (kind == "tick") {
      const auto res = monitor.StepSimulationTick(sim_t);
      log_assess << "{\"sim_time_s\":" << FmtTime(sim_t)
                 << ",\"evaluation_time_s\":" << FmtTime(res.assessment.evaluation_time_s)
                 << ",\"compliance_state\":\"" << de4sdv::odd_bench::ToString(res.assessment.compliance_state)
                 << "\",\"cause\":\"" << de4sdv::odd_bench::ToString(res.assessment.cause)
                 << "\",\"startup_recovery_complete\":" << (res.assessment.startup_recovery_complete ? "true" : "false")
                 << ",\"fresh_valid\":" << (res.supervised_sample.fresh_valid ? "true" : "false")
                 << ",\"invalid_sample\":" << (res.supervised_sample.invalid_sample ? "true" : "false")
                 << ",\"stream_silent\":" << (res.supervised_sample.stream_silent ? "true" : "false")
                 << ",\"observation_age_ms\":" << res.supervised_sample.observation_age_ms
                 << ",\"assistance_active\":" << (monitor.assistance_active() ? "true" : "false")
                 << ",\"post_disengagement_latch\":" << (monitor.post_disengagement_latch() ? "true" : "false")
                 << "}\n";
      emit_gate_and_status(res, sim_t);
    } else if (kind == "activation_request") {
      de4sdv::odd_bench::ODDActivationRequestEventPayload req{};
      if (!RequireBool(obj, "requested", req.requested, err) ||
          !RequireNumber(obj, "request_time_s", req.request_time_s, err)) {
        std::cerr << "Stimulus line " << line_no << " (activation_request): " << err << "\n";
        return 1;
      }
      log_7425 << "{\"sim_time_s\":" << FmtTime(sim_t)
               << ",\"service_id\":7425,\"requested\":" << (req.requested ? "true" : "false")
               << ",\"request_time_s\":" << FmtTime(req.request_time_s) << "}\n";
      const auto res = monitor.OnActivationRequest(req);
      emit_gate_and_status(res, sim_t);
    } else {
      std::cerr << "Unknown stimulus kind '" << kind << "' at line " << line_no << "\n";
      return 1;
    }
  }

  for (std::ofstream* os : all_logs) {
    os->flush();
    if (!os->good()) {
      std::cerr << "I/O write failure while flushing output log files under " << out_dir << "\n";
      return 1;
    }
  }
  return 0;
}
