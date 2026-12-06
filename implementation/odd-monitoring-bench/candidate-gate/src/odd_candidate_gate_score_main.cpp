// Eclipse S-CORE 0.6.0 entrypoint for GAP-ODD-001 ODDEngagementGateConsumer (applicationId 3624).
// Subscribes solely to mw::com 7423 (engagement_gate), enforces fail-closed command gating via
// GatedCandidateCommandForwarder, and logs every accepted gate transition for verification evidence.
// Zero mutation to implementation/driver-assistance-bench/ and zero independent emergency braking interface.
#include <atomic>
#include <chrono>
#include <cmath>
#include <csignal>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <thread>

#include "de4sdv/odd_candidate_gate/engagement_gate_consumer.hpp"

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
#endif

}  // namespace

int main(int argc, char** argv) {
  std::string mw_com_config;
  std::string log_path;
  double max_wall_s = 0.0;

  for (int i = 1; i < argc; ++i) {
    const std::string arg(argv[i]);
    auto next = [&](std::string& dst) -> bool {
      if (i + 1 >= argc) return false;
      dst = argv[++i];
      return true;
    };
    if (arg == "--mw-com-config" && next(mw_com_config)) continue;
    if (arg == "--log-out" && next(log_path)) continue;
    if (arg == "--max-wall-s") {
      std::string raw;
      if (!next(raw)) {
        std::cerr << "Incomplete argument: --max-wall-s\n";
        return 2;
      }
      char* endptr = nullptr;
      max_wall_s = std::strtod(raw.c_str(), &endptr);
      if (endptr == raw.c_str() || *endptr != '\0' || !std::isfinite(max_wall_s) || max_wall_s < 0.0) {
        std::cerr << "Invalid --max-wall-s value: " << raw << "\n";
        return 2;
      }
      continue;
    }
    std::cerr << "Unknown or incomplete argument: " << arg << "\n";
    return 2;
  }

  if (mw_com_config.empty()) {
    if (const char* env_cfg = std::getenv("MW_COM_CONFIG"); env_cfg != nullptr && env_cfg[0] != '\0') {
      mw_com_config = env_cfg;
    }
  }

  de4sdv::odd_candidate_gate::ODDEngagementGateConsumer consumer;
  de4sdv::odd_candidate_gate::GatedCandidateCommandForwarder forwarder(
      &consumer, [](double, double, double) { return true; });

#ifdef DE4SDV_WITH_SCORE_MW_COM
  if (mw_com_config.empty()) {
    std::cerr << "ERROR: --mw-com-config (or MW_COM_CONFIG) is required under DE4SDV_WITH_SCORE_MW_COM.\n";
    return 2;
  }

  std::ofstream log_out;
  if (!log_path.empty()) {
    const std::filesystem::path p(log_path);
    if (p.has_parent_path()) {
      std::error_code ec;
      std::filesystem::create_directories(p.parent_path(), ec);
    }
    log_out.open(p, std::ios::binary | std::ios::trunc);
    if (!log_out.is_open()) {
      std::cerr << "Cannot open --log-out: " << log_path << "\n";
      return 1;
    }
  }

  std::signal(SIGINT, OnSignal);
  std::signal(SIGTERM, OnSignal);

  score::mw::com::runtime::InitializeRuntime(
      score::mw::com::runtime::RuntimeConfiguration{mw_com_config});

  namespace lola = de4sdv::odd_bench::score_lola;
  lola::LolaSubscriber<lola::EngagementGateProxy, de4sdv::odd_bench::ODDEngagementGateEventPayload, 8> sub_7423;
  std::string err;
  if (!sub_7423.StartFind(lola::kEngagementGateSpecifier, err)) {
    std::cerr << "ODDEngagementGateConsumer StartFind(7423) failed: " << err << "\n";
    return 1;
  }

  const auto start_tp = std::chrono::steady_clock::now();
  while (!g_stop_requested.load()) {
    if (max_wall_s > 0.0 &&
        std::chrono::duration<double>(std::chrono::steady_clock::now() - start_tp).count() >= max_wall_s) {
      break;
    }
    sub_7423.Drain(
        [](lola::EngagementGateProxy& p) -> auto& { return p.engagement_gate; },
        [&](const de4sdv::odd_bench::ODDEngagementGateEventPayload& gate) {
          const bool accepted = consumer.OnEngagementGate(gate);
          const bool forwarded = forwarder.TryForwardCommand(0.0, 0.0, gate.issue_time_s);
          if (log_out.is_open()) {
            log_out << "{\"service_id\":7423,\"accepted\":" << (accepted ? "true" : "false")
                    << ",\"gate_kind\":\"" << de4sdv::odd_bench::ToString(gate.gate_kind)
                    << "\",\"cause\":\"" << de4sdv::odd_bench::ToString(gate.cause)
                    << "\",\"issue_time_s\":" << FmtTime(gate.issue_time_s)
                    << ",\"sequence_count\":" << gate.sequence_count
                    << ",\"permitted\":" << (consumer.permitted() ? "true" : "false")
                    << ",\"disengaged\":" << (consumer.disengaged() ? "true" : "false")
                    << ",\"probe_command_forwarded\":" << (forwarded ? "true" : "false") << "}\n";
            log_out.flush();
          }
        });
    std::this_thread::sleep_for(std::chrono::milliseconds(10));
  }

  if (log_out.is_open()) {
    log_out.flush();
    if (!log_out.good()) {
      std::cerr << "I/O write failure while flushing --log-out.\n";
      return 1;
    }
  }
  return 0;
#else
  (void)log_path;
  (void)max_wall_s;
  std::cerr << "Built without DE4SDV_WITH_SCORE_MW_COM; consumer permitted="
            << (consumer.permitted() ? "true" : "false")
            << " withheld=" << forwarder.withheld_count() << "\n";
  return 0;
#endif
}
