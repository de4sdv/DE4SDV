// System 2 Eclipse S-CORE 0.6.0 world-side publisher (applicationId 3625).
// Offers mw::com 7421 (onboard observation), 7422 (external world observation), and 7425 (activation request).
// Reads JSONL events from a file or stdin ("-"), paced in simulation wall time when --pace-realtime is enabled,
// and logs every published event for independent Phase 10 campaign evaluation.
#include <atomic>
#include <chrono>
#include <cmath>
#include <csignal>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <optional>
#include <sstream>
#include <string>
#include <thread>

#include "de4sdv/odd_bench/openodd_loader.hpp"
#include "de4sdv/odd_bench/payloads.hpp"

#ifdef DE4SDV_WITH_SCORE_MW_COM
#include "de4sdv/odd_bench/score_mw_com_services.hpp"
#endif

namespace {

std::atomic<bool> g_stop_requested{false};

void OnSignal(int) noexcept {
  g_stop_requested.store(true);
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
  std::string mw_com_config;
  std::string stimulus_path;
  std::string out_dir;
  bool pace_realtime = false;
  double start_delay_s = 0.0;

  for (int i = 1; i < argc; ++i) {
    const std::string arg(argv[i]);
    auto next = [&](std::string& dst) -> bool {
      if (i + 1 >= argc) return false;
      dst = argv[++i];
      return true;
    };
    if (arg == "--mw-com-config" && next(mw_com_config)) continue;
    if (arg == "--stimulus-jsonl" && next(stimulus_path)) continue;
    if (arg == "--out-dir" && next(out_dir)) continue;
    if (arg == "--pace-realtime") {
      pace_realtime = true;
      continue;
    }
    if (arg == "--start-delay-s") {
      std::string raw;
      if (!next(raw)) {
        std::cerr << "Incomplete argument: --start-delay-s\n";
        return 2;
      }
      char* endptr = nullptr;
      start_delay_s = std::strtod(raw.c_str(), &endptr);
      if (endptr == raw.c_str() || *endptr != '\0' || !std::isfinite(start_delay_s) || start_delay_s < 0.0) {
        std::cerr << "Invalid --start-delay-s value: " << raw << "\n";
        return 2;
      }
      continue;
    }
    std::cerr << "Unknown or incomplete argument: " << arg << "\n";
    return 2;
  }

  if (stimulus_path.empty() || out_dir.empty()) {
    std::cerr << "Usage: odd_world_publisher --stimulus-jsonl <path|-> --out-dir <dir> "
                 "[--mw-com-config <file>] [--pace-realtime] [--start-delay-s N]\n";
    return 2;
  }

  if (mw_com_config.empty()) {
    if (const char* env_cfg = std::getenv("MW_COM_CONFIG"); env_cfg != nullptr && env_cfg[0] != '\0') {
      mw_com_config = env_cfg;
    }
  }

  namespace fs = std::filesystem;
  std::error_code ec;
  fs::create_directories(out_dir, ec);
  if (ec) {
    std::cerr << "Cannot create --out-dir: " << ec.message() << "\n";
    return 1;
  }

  std::ofstream log_7421(fs::path(out_dir) / "mw_com_7421_onboard.jsonl", std::ios::binary | std::ios::trunc);
  std::ofstream log_7422(fs::path(out_dir) / "mw_com_7422_external.jsonl", std::ios::binary | std::ios::trunc);
  std::ofstream log_7425(fs::path(out_dir) / "mw_com_7425_activation.jsonl", std::ios::binary | std::ios::trunc);
  if (!log_7421.is_open() || !log_7422.is_open() || !log_7425.is_open()) {
    std::cerr << "Failed opening publisher output logs under " << out_dir << "\n";
    return 1;
  }

  std::ifstream file_in;
  std::istream* in_stream = nullptr;
  if (stimulus_path == "-") {
    in_stream = &std::cin;
  } else {
    file_in.open(stimulus_path);
    if (!file_in.is_open()) {
      std::cerr << "Cannot open --stimulus-jsonl: " << stimulus_path << "\n";
      return 1;
    }
    in_stream = &file_in;
  }

  std::signal(SIGINT, OnSignal);
  std::signal(SIGTERM, OnSignal);

#ifdef DE4SDV_WITH_SCORE_MW_COM
  if (mw_com_config.empty()) {
    std::cerr << "ERROR: --mw-com-config (or MW_COM_CONFIG) is required under DE4SDV_WITH_SCORE_MW_COM.\n";
    return 2;
  }
  score::mw::com::runtime::InitializeRuntime(
      score::mw::com::runtime::RuntimeConfiguration{mw_com_config});

  namespace lola = de4sdv::odd_bench::score_lola;
  std::string err;
  auto skel_7421_opt = lola::OfferSkeleton<lola::OnboardObservationSkeleton>(lola::kOnboardObservationSpecifier, err);
  auto skel_7422_opt =
      lola::OfferSkeleton<lola::ExternalWorldObservationSkeleton>(lola::kExternalWorldObservationSpecifier, err);
  auto skel_7425_opt = lola::OfferSkeleton<lola::ActivationRequestSkeleton>(lola::kActivationRequestSpecifier, err);
  if (!skel_7421_opt.has_value() || !skel_7422_opt.has_value() || !skel_7425_opt.has_value()) {
    std::cerr << "odd_world_publisher OfferSkeleton failed: " << err << "\n";
    return 1;
  }
  auto skel_7421 = std::move(*skel_7421_opt);
  auto skel_7422 = std::move(*skel_7422_opt);
  auto skel_7425 = std::move(*skel_7425_opt);
#endif

  if (start_delay_s > 0.0) {
    std::this_thread::sleep_for(std::chrono::duration<double>(start_delay_s));
  }

  std::optional<std::chrono::steady_clock::time_point> wall_t0;
  double first_sim_t = 0.0;
  std::string line;
  std::size_t line_no = 0;
  std::string parse_err;

  while (!g_stop_requested.load() && std::getline(*in_stream, line)) {
    ++line_no;
    if (line.empty()) continue;

    de4sdv::odd_bench::JsonValue obj;
    de4sdv::odd_bench::StrictJsonParser parser(line);
    if (!parser.Parse(obj, parse_err) || !obj.IsObject()) {
      std::cerr << "Malformed stimulus JSON at line " << line_no << ": " << parse_err << "\n";
      return 1;
    }
    std::string kind;
    double sim_t = 0.0;
    if (!RequireString(obj, "kind", kind, parse_err) || !RequireNumber(obj, "sim_time_s", sim_t, parse_err)) {
      std::cerr << "Stimulus line " << line_no << ": " << parse_err << "\n";
      return 1;
    }

    // Anchor wall_t0 on receipt of the first stimulus line (never before CARLA load_world finishes).
    if (!wall_t0.has_value()) {
      wall_t0 = std::chrono::steady_clock::now();
      first_sim_t = sim_t;
    }

    if (pace_realtime) {
      const double rel_s = sim_t > first_sim_t ? (sim_t - first_sim_t) : 0.0;
      const auto target_tp = *wall_t0 + std::chrono::duration_cast<std::chrono::steady_clock::duration>(
                                            std::chrono::duration<double>(rel_s));
      const auto now = std::chrono::steady_clock::now();
      if (target_tp > now) {
        std::this_thread::sleep_until(target_tp);
      }
    }

    if (kind == "onboard") {
      de4sdv::odd_bench::ODDOnboardObservationEventPayload ob{};
      std::string lm_s, ph_s;
      if (!RequireNumber(obj, "ego_speed_kmh", ob.ego_speed_kmh, parse_err) ||
          !RequireString(obj, "lane_marking_state", lm_s, parse_err) ||
          !RequireString(obj, "perception_health", ph_s, parse_err) ||
          !RequireNumber(obj, "sample_time_s", ob.sample_time_s, parse_err) ||
          !RequireBool(obj, "sample_valid", ob.sample_valid, parse_err)) {
        std::cerr << "Stimulus line " << line_no << " (onboard): " << parse_err << "\n";
        return 1;
      }
      ob.lane_marking_state = de4sdv::odd_bench::ParseLaneMarkingState(lm_s)
                                  .value_or(de4sdv::odd_bench::LaneMarkingState::kUnknown);
      ob.perception_health = de4sdv::odd_bench::ParsePerceptionInputHealth(ph_s)
                                 .value_or(de4sdv::odd_bench::PerceptionInputHealth::kUnavailable);
#ifdef DE4SDV_WITH_SCORE_MW_COM
      if (!de4sdv::odd_bench::score_lola::SendSample(skel_7421.onboard_observation, ob)) {
        std::cerr << "ERROR: SendSample(7421 onboard_observation) failed at line " << line_no << "\n";
        return 1;
      }
#endif
      log_7421 << "{\"sim_time_s\":" << FmtTime(sim_t)
               << ",\"service_id\":7421,\"source_tag\":\"onboard_vss\""
               << ",\"ego_speed_kmh\":" << ob.ego_speed_kmh
               << ",\"lane_marking_state\":\"" << de4sdv::odd_bench::ToString(ob.lane_marking_state)
               << "\",\"perception_health\":\"" << de4sdv::odd_bench::ToString(ob.perception_health)
               << "\",\"sample_time_s\":" << FmtTime(ob.sample_time_s)
               << ",\"sample_valid\":" << (ob.sample_valid ? "true" : "false") << "}\n";
      log_7421.flush();
    } else if (kind == "external") {
      de4sdv::odd_bench::ODDExternalWorldObservationEventPayload ex{};
      std::string rw_s, zn_s, pr_s, il_s;
      if (!RequireString(obj, "roadway_class", rw_s, parse_err) ||
          !RequireString(obj, "zone_status", zn_s, parse_err) ||
          !RequireString(obj, "precipitation", pr_s, parse_err) ||
          !RequireNumber(obj, "visibility_range_m", ex.visibility_range_m, parse_err) ||
          !RequireString(obj, "illumination", il_s, parse_err) ||
          !RequireNumber(obj, "sample_time_s", ex.sample_time_s, parse_err) ||
          !RequireBool(obj, "sample_valid", ex.sample_valid, parse_err)) {
        std::cerr << "Stimulus line " << line_no << " (external): " << parse_err << "\n";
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
#ifdef DE4SDV_WITH_SCORE_MW_COM
      if (!de4sdv::odd_bench::score_lola::SendSample(skel_7422.external_world_observation, ex)) {
        std::cerr << "ERROR: SendSample(7422 external_world_observation) failed at line " << line_no << "\n";
        return 1;
      }
#endif
      log_7422 << "{\"sim_time_s\":" << FmtTime(sim_t)
               << ",\"service_id\":7422,\"source_tag\":\"external_world_oracle\""
               << ",\"roadway_class\":\"" << de4sdv::odd_bench::ToString(ex.roadway_class)
               << "\",\"zone_status\":\"" << de4sdv::odd_bench::ToString(ex.zone_status)
               << "\",\"precipitation\":\"" << de4sdv::odd_bench::ToString(ex.precipitation)
               << "\",\"visibility_range_m\":" << ex.visibility_range_m
               << ",\"illumination\":\"" << de4sdv::odd_bench::ToString(ex.illumination)
               << "\",\"sample_time_s\":" << FmtTime(ex.sample_time_s)
               << ",\"sample_valid\":" << (ex.sample_valid ? "true" : "false") << "}\n";
      log_7422.flush();
    } else if (kind == "activation_request") {
      de4sdv::odd_bench::ODDActivationRequestEventPayload req{};
      if (!RequireBool(obj, "requested", req.requested, parse_err) ||
          !RequireNumber(obj, "request_time_s", req.request_time_s, parse_err)) {
        std::cerr << "Stimulus line " << line_no << " (activation_request): " << parse_err << "\n";
        return 1;
      }
#ifdef DE4SDV_WITH_SCORE_MW_COM
      if (!de4sdv::odd_bench::score_lola::SendSample(skel_7425.activation_request, req)) {
        std::cerr << "ERROR: SendSample(7425 activation_request) failed at line " << line_no << "\n";
        return 1;
      }
#endif
      log_7425 << "{\"sim_time_s\":" << FmtTime(sim_t)
               << ",\"service_id\":7425,\"requested\":" << (req.requested ? "true" : "false")
               << ",\"request_time_s\":" << FmtTime(req.request_time_s) << "}\n";
      log_7425.flush();
    } else if (kind == "tick") {
      // Tick marker used for wall-clock pacing in silence runs.
      continue;
    } else {
      std::cerr << "Unknown stimulus kind '" << kind << "' at line " << line_no << "\n";
      return 1;
    }
  }

#ifdef DE4SDV_WITH_SCORE_MW_COM
  skel_7425.StopOfferService();
  skel_7422.StopOfferService();
  skel_7421.StopOfferService();
#endif

  for (std::ofstream* os : {&log_7421, &log_7422, &log_7425}) {
    os->flush();
    if (!os->good()) {
      std::cerr << "I/O write failure while flushing publisher logs under " << out_dir << "\n";
      return 1;
    }
  }
  return 0;
}
