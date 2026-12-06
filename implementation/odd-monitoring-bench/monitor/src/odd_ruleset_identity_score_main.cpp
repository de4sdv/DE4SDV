// Eclipse S-CORE 0.6.0 entrypoint for ODDRulesetAndIdentityService (applicationId 3620).
// Starts first under Launch Manager: loads highway_corridor.openodd.json, atomically writes
// odd_run_identity.json BEFORE publishing startup ruleset bounds on mw::com 7420, then
// republishes at 1 Hz until SIGINT/SIGTERM (or --max-publishes for bounded test runs).
// Zero hard-coded highway thresholds and zero downstream inputs.
#include <atomic>
#include <chrono>
#include <csignal>
#include <cstdint>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <thread>

#include "de4sdv/odd_monitor/ruleset_identity_service.hpp"

#ifdef DE4SDV_WITH_SCORE_MW_COM
#include "de4sdv/odd_bench/score_mw_com_services.hpp"
#endif

namespace {

#ifdef DE4SDV_WITH_SCORE_MW_COM
std::atomic<bool> g_stop_requested{false};

void OnSignal(int) noexcept {
  g_stop_requested.store(true);
}

std::string FmtTime(double t) {
  std::ostringstream oss;
  oss << std::fixed << std::setprecision(6) << t;
  return oss.str();
}

bool WriteReadyMarker(const std::string& path, const std::string& content) {
  if (path.empty()) return true;
  const std::filesystem::path target(path);
  if (target.has_parent_path()) {
    std::error_code ec;
    std::filesystem::create_directories(target.parent_path(), ec);
    if (ec) return false;
  }
  const std::string tmp = path + ".tmp";
  {
    std::ofstream ofs(tmp, std::ios::binary | std::ios::trunc);
    if (!ofs.is_open()) return false;
    ofs << content << "\n";
    ofs.flush();
    if (!ofs.good()) return false;
  }
  std::error_code ec;
  std::filesystem::rename(tmp, target, ec);
  return !ec;
}
#endif

}  // namespace

int main(int argc, char** argv) {
  std::string openodd_path;
  std::string identity_path;
  std::string mw_com_config;
  std::string run_identity = "score-odd-run";
  std::string scenario_id = "SC-ODD-001";
  std::string build_commit = "unknown";
  std::string diff_path;
  std::string log_7420_path;
  std::string ready_file;
  std::uint64_t max_publishes = 0;

  for (int i = 1; i < argc; ++i) {
    const std::string arg(argv[i]);
    auto next = [&](std::string& dst) -> bool {
      if (i + 1 >= argc) return false;
      dst = argv[++i];
      return true;
    };
    if (arg == "--openodd-json" && next(openodd_path)) continue;
    if (arg == "--identity-out" && next(identity_path)) continue;
    if (arg == "--mw-com-config" && next(mw_com_config)) continue;
    if (arg == "--run-identity" && next(run_identity)) continue;
    if (arg == "--scenario-id" && next(scenario_id)) continue;
    if (arg == "--build-commit" && next(build_commit)) continue;
    if (arg == "--source-diff" && next(diff_path)) continue;
    if (arg == "--log-7420" && next(log_7420_path)) continue;
    if (arg == "--ready-file" && next(ready_file)) continue;
    if (arg == "--max-publishes") {
      std::string raw;
      if (!next(raw)) {
        std::cerr << "Incomplete argument: --max-publishes\n";
        return 2;
      }
      char* endptr = nullptr;
      const unsigned long long parsed = std::strtoull(raw.c_str(), &endptr, 10);
      if (endptr == raw.c_str() || *endptr != '\0') {
        std::cerr << "Invalid integer for --max-publishes: " << raw << "\n";
        return 2;
      }
      max_publishes = static_cast<std::uint64_t>(parsed);
      continue;
    }
    std::cerr << "Unknown or incomplete argument: " << arg << "\n";
    return 2;
  }

  if (openodd_path.empty() || identity_path.empty()) {
    std::cerr << "Usage: odd_ruleset_and_identity_service --openodd-json <file> --identity-out <file> "
                 "[--mw-com-config <file>] [--log-7420 <file>] [--ready-file <file>] [--max-publishes N]\n";
    return 2;
  }

  if (mw_com_config.empty()) {
    if (const char* env_cfg = std::getenv("MW_COM_CONFIG"); env_cfg != nullptr && env_cfg[0] != '\0') {
      mw_com_config = env_cfg;
    }
  }

  de4sdv::odd_monitor::ODDRulesetAndIdentityServiceCore service;
  de4sdv::odd_monitor::RunIdentityLaunchContext ctx{};
  ctx.run_identity = run_identity;
  ctx.scenario_id = scenario_id;
  ctx.build_git_commit = build_commit;
  ctx.source_diff_path = diff_path;
  ctx.runtime_settings = {
      {"execution_mode", "score_lola_mw_com_live"},
      {"mw_com_ruleset_service_id", "7420"},
      {"mw_com_onboard_service_id", "7421"},
      {"mw_com_external_service_id", "7422"},
      {"mw_com_gate_service_id", "7423"},
      {"mw_com_status_service_id", "7424"},
      {"mw_com_activation_service_id", "7425"},
      {"someip_status_service_id", "0x4df4"},
      {"someip_status_tcp_port", "30514"},
  };

  std::string err;
  if (!service.Initialize(openodd_path, identity_path, ctx, err)) {
    std::cerr << "ODDRulesetAndIdentityService startup error: " << err << "\n";
    return 1;
  }

#ifdef DE4SDV_WITH_SCORE_MW_COM
  if (mw_com_config.empty()) {
    std::cerr << "ERROR: --mw-com-config (or MW_COM_CONFIG) is required under DE4SDV_WITH_SCORE_MW_COM.\n";
    return 2;
  }

  std::ofstream log_7420;
  if (!log_7420_path.empty()) {
    const std::filesystem::path p(log_7420_path);
    if (p.has_parent_path()) {
      std::error_code ec;
      std::filesystem::create_directories(p.parent_path(), ec);
    }
    log_7420.open(p, std::ios::binary | std::ios::trunc);
    if (!log_7420.is_open()) {
      std::cerr << "ERROR: cannot open --log-7420 file: " << log_7420_path << "\n";
      return 1;
    }
  }

  std::signal(SIGINT, OnSignal);
  std::signal(SIGTERM, OnSignal);

  score::mw::com::runtime::InitializeRuntime(
      score::mw::com::runtime::RuntimeConfiguration{mw_com_config});

  auto skeleton_opt = de4sdv::odd_bench::score_lola::OfferSkeleton<
      de4sdv::odd_bench::score_lola::RulesetBoundsSkeleton>(
      de4sdv::odd_bench::score_lola::kRulesetBoundsSpecifier, err);
  if (!skeleton_opt.has_value()) {
    std::cerr << "ODDRulesetAndIdentityService OfferSkeleton error: " << err << "\n";
    return 1;
  }
  auto skeleton = std::move(*skeleton_opt);

  const auto start_tp = std::chrono::steady_clock::now();
  auto publish_once = [&](double sim_t) -> bool {
    bool sent = false;
    const bool ok = service.PublishBounds(sim_t, [&](const de4sdv::odd_bench::ODDRulesetBoundsPayload& b, double t) {
      sent = de4sdv::odd_bench::score_lola::SendSample(skeleton.ruleset_bounds, b);
      if (sent && log_7420.is_open()) {
        log_7420 << "{\"sim_time_s\":" << FmtTime(t)
                 << ",\"service_id\":7420,\"openodd_artifact_name\":\"" << b.openodd_artifact_name.data()
                 << "\",\"openodd_sha256\":\"" << b.openodd_sha256.data()
                 << "\",\"min_visibility_range_m\":" << b.min_visibility_range_m
                 << ",\"max_ego_speed_kmh\":" << b.max_ego_speed_kmh
                 << ",\"freshness_ceiling_ms\":" << b.freshness_ceiling_ms
                 << ",\"recovery_window_min_ms\":" << b.recovery_window_min_ms
                 << ",\"recovery_window_max_ms\":" << b.recovery_window_max_ms << "}\n";
        log_7420.flush();
      }
    });
    return ok && sent;
  };

  // Startup publication at sim_time_s = 0.0 strictly AFTER atomic odd_run_identity.json write.
  if (!publish_once(0.0)) {
    std::cerr << "ODDRulesetAndIdentityService initial mw::com 7420 Send failed.\n";
    skeleton.StopOfferService();
    return 1;
  }
  if (!WriteReadyMarker(ready_file, "READY sha256=" + service.artifact().openodd_sha256)) {
    std::cerr << "ODDRulesetAndIdentityService failed writing ready marker: " << ready_file << "\n";
    skeleton.StopOfferService();
    return 1;
  }

  auto next_repub = start_tp + std::chrono::milliseconds(1000);
  while (!g_stop_requested.load()) {
    if (max_publishes > 0 && service.publish_count() >= max_publishes) {
      break;
    }
    const auto now = std::chrono::steady_clock::now();
    if (now >= next_repub) {
      const double elapsed_s = std::chrono::duration<double>(now - start_tp).count();
      if (!publish_once(elapsed_s)) {
        std::cerr << "ODDRulesetAndIdentityService periodic mw::com 7420 Send failed.\n";
        skeleton.StopOfferService();
        return 1;
      }
      next_repub += std::chrono::milliseconds(1000);
    }
    std::this_thread::sleep_for(std::chrono::milliseconds(25));
  }

  skeleton.StopOfferService();
  if (log_7420.is_open()) {
    log_7420.flush();
    if (!log_7420.good()) {
      std::cerr << "ODDRulesetAndIdentityService failed flushing --log-7420.\n";
      return 1;
    }
  }
  return 0;
#else
  (void)log_7420_path;
  (void)ready_file;
  (void)max_publishes;
  std::cerr << "Built without DE4SDV_WITH_SCORE_MW_COM; identity written cleanly to " << identity_path
            << " (sha256=" << service.artifact().openodd_sha256 << ").\n";
  return 0;
#endif
}
