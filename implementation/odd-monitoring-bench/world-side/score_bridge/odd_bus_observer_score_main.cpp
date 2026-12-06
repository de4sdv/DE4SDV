// System 2 Eclipse S-CORE 0.6.0 passive bus observer (applicationId 3626).
// Subscribes passively to mw::com 7420, 7423, and 7424 (decoding the 16-byte big-endian SOME/IP 0x4df4
// wire payload inside PreSerializedData<2048>) to verify Eclipse S-CORE LoLa transport delivery.
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <csignal>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <thread>

#include "de4sdv/odd_bench/payloads.hpp"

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
#endif

}  // namespace

int main(int argc, char** argv) {
  std::string mw_com_config;
  std::string out_dir;
  double max_wall_s = 0.0;

  for (int i = 1; i < argc; ++i) {
    const std::string arg(argv[i]);
    auto next = [&](std::string& dst) -> bool {
      if (i + 1 >= argc) return false;
      dst = argv[++i];
      return true;
    };
    if (arg == "--mw-com-config" && next(mw_com_config)) continue;
    if (arg == "--out-dir" && next(out_dir)) continue;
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

  if (out_dir.empty()) {
    std::cerr << "Usage: odd_bus_observer --out-dir <dir> [--mw-com-config <file>] [--max-wall-s N]\n";
    return 2;
  }
  if (mw_com_config.empty()) {
    if (const char* env_cfg = std::getenv("MW_COM_CONFIG"); env_cfg != nullptr && env_cfg[0] != '\0') {
      mw_com_config = env_cfg;
    }
  }

#ifdef DE4SDV_WITH_SCORE_MW_COM
  if (mw_com_config.empty()) {
    std::cerr << "ERROR: --mw-com-config (or MW_COM_CONFIG) is required under DE4SDV_WITH_SCORE_MW_COM.\n";
    return 2;
  }

  namespace fs = std::filesystem;
  std::error_code ec;
  fs::create_directories(out_dir, ec);
  if (ec) {
    std::cerr << "Cannot create --out-dir: " << ec.message() << "\n";
    return 1;
  }

  std::ofstream obs_7420(fs::path(out_dir) / "observer_7420_ruleset.jsonl", std::ios::binary | std::ios::trunc);
  std::ofstream obs_7423(fs::path(out_dir) / "observer_7423_engagement_gate.jsonl", std::ios::binary | std::ios::trunc);
  std::ofstream obs_7424(fs::path(out_dir) / "observer_7424_status_notification.jsonl", std::ios::binary | std::ios::trunc);
  if (!obs_7420.is_open() || !obs_7423.is_open() || !obs_7424.is_open()) {
    std::cerr << "Failed opening observer output logs under " << out_dir << "\n";
    return 1;
  }

  std::signal(SIGINT, OnSignal);
  std::signal(SIGTERM, OnSignal);

  score::mw::com::runtime::InitializeRuntime(
      score::mw::com::runtime::RuntimeConfiguration{mw_com_config});

  namespace lola = de4sdv::odd_bench::score_lola;
  lola::LolaSubscriber<lola::RulesetBoundsProxy, de4sdv::odd_bench::ODDRulesetBoundsPayload, 4> sub_7420;
  lola::LolaSubscriber<lola::EngagementGateProxy, de4sdv::odd_bench::ODDEngagementGateEventPayload, 8> sub_7423;
  lola::LolaSubscriber<lola::StatusNotificationProxy, lola::StatusNotificationPreSerializedSample, 8> sub_7424;

  std::string err;
  if (!sub_7420.StartFind(lola::kRulesetBoundsSpecifier, err) ||
      !sub_7423.StartFind(lola::kEngagementGateSpecifier, err) ||
      !sub_7424.StartFind(lola::kStatusNotificationSpecifier, err)) {
    std::cerr << "odd_bus_observer StartFind failed: " << err << "\n";
    return 1;
  }

  const auto start_tp = std::chrono::steady_clock::now();
  while (!g_stop_requested.load()) {
    const auto now = std::chrono::steady_clock::now();
    const double wall_elapsed_s = std::chrono::duration<double>(now - start_tp).count();
    if (max_wall_s > 0.0 && wall_elapsed_s >= max_wall_s) {
      break;
    }

    sub_7420.Drain(
        [](lola::RulesetBoundsProxy& p) -> auto& { return p.ruleset_bounds; },
        [&](const de4sdv::odd_bench::ODDRulesetBoundsPayload& b) {
          obs_7420 << "{\"wall_s\":" << FmtTime(wall_elapsed_s)
                   << ",\"service_id\":7420,\"openodd_artifact_name\":\"" << b.openodd_artifact_name.data()
                   << "\",\"openodd_sha256\":\"" << b.openodd_sha256.data() << "\"}\n";
          obs_7420.flush();
        });

    sub_7423.Drain(
        [](lola::EngagementGateProxy& p) -> auto& { return p.engagement_gate; },
        [&](const de4sdv::odd_bench::ODDEngagementGateEventPayload& g) {
          obs_7423 << "{\"wall_s\":" << FmtTime(wall_elapsed_s)
                   << ",\"service_id\":7423,\"gate_kind\":\"" << de4sdv::odd_bench::ToString(g.gate_kind)
                   << "\",\"cause\":\"" << de4sdv::odd_bench::ToString(g.cause)
                   << "\",\"issue_time_s\":" << FmtTime(g.issue_time_s)
                   << ",\"sequence_count\":" << g.sequence_count << "}\n";
          obs_7423.flush();
        });

    sub_7424.Drain(
        [](lola::StatusNotificationProxy& p) -> auto& { return p.status_notification; },
        [&](const lola::StatusNotificationPreSerializedSample& raw) {
          if (raw.size != de4sdv::odd_bench::kStatusNotificationSomeIpBytes) {
            obs_7424 << "{\"wall_s\":" << FmtTime(wall_elapsed_s)
                     << ",\"service_id\":7424,\"decode_error\":\"bad_size\",\"size\":" << raw.size << "}\n";
            obs_7424.flush();
            return;
          }
          std::array<std::uint8_t, de4sdv::odd_bench::kStatusNotificationSomeIpBytes> wire{};
          std::memcpy(wire.data(), raw.data, wire.size());
          de4sdv::odd_bench::ODDStatusNotificationEventPayload decoded{};
          if (!de4sdv::odd_bench::DecodeStatusNotificationSomeIp(wire, decoded)) {
            obs_7424 << "{\"wall_s\":" << FmtTime(wall_elapsed_s)
                     << ",\"service_id\":7424,\"decode_error\":\"invalid_enum\",\"payload_hex\":\""
                     << BytesToHex(wire) << "\"}\n";
            obs_7424.flush();
            return;
          }
          obs_7424 << "{\"wall_s\":" << FmtTime(wall_elapsed_s)
                   << ",\"service_id\":7424,\"someip_service_id\":\"0x4df4\",\"tcp_port\":30514"
                   << ",\"compliance_state\":\"" << de4sdv::odd_bench::ToString(decoded.compliance_state)
                   << "\",\"cause\":\"" << de4sdv::odd_bench::ToString(decoded.cause)
                   << "\",\"issue_time_s\":" << FmtTime(decoded.issue_time_s)
                   << ",\"sequence_count\":" << decoded.sequence_count
                   << ",\"payload_hex\":\"" << BytesToHex(wire) << "\"}\n";
          obs_7424.flush();
        });

    std::this_thread::sleep_for(std::chrono::milliseconds(10));
  }

  for (std::ofstream* os : {&obs_7420, &obs_7423, &obs_7424}) {
    os->flush();
    if (!os->good()) {
      std::cerr << "I/O write failure while flushing observer logs under " << out_dir << "\n";
      return 1;
    }
  }
  return 0;
#else
  (void)max_wall_s;
  std::cerr << "Built without DE4SDV_WITH_SCORE_MW_COM; observer idle.\n";
  return 0;
#endif
}
