// Eclipse S-CORE 0.6.0 entrypoint for ODDComplianceMonitorSCOREApplication (applicationId 3621).
// Subscriptions: mw::com 7420 (ruleset bounds), 7421 (onboard COD), 7422 (external world COD),
// 7425 (driver activation request).
// Publications: mw::com 7423 (engagement gate toward candidate only) and 7424 (16-byte big-endian
// SOME/IP 0x4df4 inside PreSerializedData<2048> toward gatewayd -> someipd -> AAOS SDV Core).
// Zero hard-coded highway thresholds (REQ-ODD-001) and zero independent emergency braking interface (REQ-ODD-012).
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <csignal>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <optional>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

#include "de4sdv/odd_monitor/monitor_core.hpp"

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

struct PendingTickBucket {
  std::optional<de4sdv::odd_bench::ODDOnboardObservationEventPayload> onboard;
  std::optional<de4sdv::odd_bench::ODDExternalWorldObservationEventPayload> external;
  std::chrono::steady_clock::time_point first_receipt_tp;
  double sim_time_s = 0.0;
};

long long TickKeyMs(double sim_time_s) {
  return std::llround(sim_time_s * 1000.0);
}
#endif

}  // namespace

int main(int argc, char** argv) {
  std::string mw_com_config;
  std::string out_dir;
  std::string ready_file;
  std::string end_marker_file;
  double max_wall_s = 0.0;
  double stop_after_sim_s = -1.0;

  for (int i = 1; i < argc; ++i) {
    const std::string arg(argv[i]);
    auto next = [&](std::string& dst) -> bool {
      if (i + 1 >= argc) return false;
      dst = argv[++i];
      return true;
    };
    if (arg == "--mw-com-config" && next(mw_com_config)) continue;
    if (arg == "--out-dir" && next(out_dir)) continue;
    if (arg == "--ready-file" && next(ready_file)) continue;
    if (arg == "--end-marker-file" && next(end_marker_file)) continue;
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
    if (arg == "--stop-after-sim-s") {
      std::string raw;
      if (!next(raw)) {
        std::cerr << "Incomplete argument: --stop-after-sim-s\n";
        return 2;
      }
      char* endptr = nullptr;
      stop_after_sim_s = std::strtod(raw.c_str(), &endptr);
      if (endptr == raw.c_str() || *endptr != '\0' || !std::isfinite(stop_after_sim_s) || stop_after_sim_s < 0.0) {
        std::cerr << "Invalid --stop-after-sim-s value: " << raw << "\n";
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

  de4sdv::odd_monitor::ODDComplianceMonitorSCOREApplicationCore monitor;

#ifdef DE4SDV_WITH_SCORE_MW_COM
  if (mw_com_config.empty()) {
    std::cerr << "ERROR: --mw-com-config (or MW_COM_CONFIG) is required under DE4SDV_WITH_SCORE_MW_COM.\n";
    return 2;
  }

  namespace fs = std::filesystem;
  std::ofstream log_assess;
  std::ofstream log_7423;
  std::ofstream log_7424;
  std::ofstream log_someip;
  if (!out_dir.empty()) {
    std::error_code ec;
    fs::create_directories(out_dir, ec);
    if (ec) {
      std::cerr << "Cannot create --out-dir: " << ec.message() << "\n";
      return 1;
    }
    log_assess.open(fs::path(out_dir) / "inproc_assessments.jsonl", std::ios::binary | std::ios::trunc);
    log_7423.open(fs::path(out_dir) / "mw_com_7423_engagement_gate.jsonl", std::ios::binary | std::ios::trunc);
    log_7424.open(fs::path(out_dir) / "mw_com_7424_status_notification.jsonl", std::ios::binary | std::ios::trunc);
    log_someip.open(fs::path(out_dir) / "someip_0x4df4_frames.jsonl", std::ios::binary | std::ios::trunc);
    if (!log_assess.is_open() || !log_7423.is_open() || !log_7424.is_open() || !log_someip.is_open()) {
      std::cerr << "Failed opening monitor output logs under " << out_dir << "\n";
      return 1;
    }
  }

  std::signal(SIGINT, OnSignal);
  std::signal(SIGTERM, OnSignal);

  score::mw::com::runtime::InitializeRuntime(
      score::mw::com::runtime::RuntimeConfiguration{mw_com_config});

  namespace lola = de4sdv::odd_bench::score_lola;
  std::string err;

  auto gate_skel_opt = lola::OfferSkeleton<lola::EngagementGateSkeleton>(lola::kEngagementGateSpecifier, err);
  if (!gate_skel_opt.has_value()) {
    std::cerr << "ODDComplianceMonitor OfferSkeleton(7423) failed: " << err << "\n";
    return 1;
  }
  auto gate_skel = std::move(*gate_skel_opt);

  auto status_skel_opt =
      lola::OfferSkeleton<lola::StatusNotificationSkeleton>(lola::kStatusNotificationSpecifier, err);
  if (!status_skel_opt.has_value()) {
    std::cerr << "ODDComplianceMonitor OfferSkeleton(7424) failed: " << err << "\n";
    gate_skel.StopOfferService();
    return 1;
  }
  auto status_skel = std::move(*status_skel_opt);

  lola::LolaSubscriber<lola::RulesetBoundsProxy, de4sdv::odd_bench::ODDRulesetBoundsPayload, 4> sub_7420;
  lola::LolaSubscriber<lola::OnboardObservationProxy, de4sdv::odd_bench::ODDOnboardObservationEventPayload, 16> sub_7421;
  lola::LolaSubscriber<lola::ExternalWorldObservationProxy, de4sdv::odd_bench::ODDExternalWorldObservationEventPayload,
                       16>
      sub_7422;
  lola::LolaSubscriber<lola::ActivationRequestProxy, de4sdv::odd_bench::ODDActivationRequestEventPayload, 8> sub_7425;

  if (!sub_7420.StartFind(lola::kRulesetBoundsSpecifier, err) ||
      !sub_7421.StartFind(lola::kOnboardObservationSpecifier, err) ||
      !sub_7422.StartFind(lola::kExternalWorldObservationSpecifier, err) ||
      !sub_7425.StartFind(lola::kActivationRequestSpecifier, err)) {
    std::cerr << "ODDComplianceMonitor StartFind failed: " << err << "\n";
    status_skel.StopOfferService();
    gate_skel.StopOfferService();
    return 1;
  }

  bool transport_failed = false;

  auto emit_outputs = [&](const de4sdv::odd_monitor::ODDComplianceMonitorSCOREApplicationCore::TickResult& r,
                          double sim_t) -> bool {
    if (r.engagement_gate.has_value()) {
      const auto& g = *r.engagement_gate;
      if (!lola::SendSample(gate_skel.engagement_gate, g)) {
        std::cerr << "ERROR: SendSample(7423 engagement_gate) failed at sim_time_s=" << FmtTime(sim_t) << "\n";
        transport_failed = true;
        return false;
      }
      if (log_7423.is_open()) {
        log_7423 << "{\"sim_time_s\":" << FmtTime(sim_t)
                 << ",\"service_id\":7423,\"gate_kind\":\"" << de4sdv::odd_bench::ToString(g.gate_kind)
                 << "\",\"cause\":\"" << de4sdv::odd_bench::ToString(g.cause)
                 << "\",\"issue_time_s\":" << FmtTime(g.issue_time_s)
                 << ",\"sequence_count\":" << g.sequence_count << "}\n";
        log_7423.flush();
      }
    }
    for (const auto& s : r.status_notifications) {
      std::array<std::uint8_t, de4sdv::odd_bench::kStatusNotificationSomeIpBytes> wire{};
      if (!lola::SendStatusNotificationPreSerialized(status_skel, s, &wire)) {
        std::cerr << "ERROR: SendStatusNotificationPreSerialized(7424) failed at sim_time_s=" << FmtTime(sim_t)
                  << "\n";
        transport_failed = true;
        return false;
      }
      if (log_7424.is_open()) {
        log_7424 << "{\"sim_time_s\":" << FmtTime(sim_t)
                 << ",\"service_id\":7424,\"compliance_state\":\"" << de4sdv::odd_bench::ToString(s.compliance_state)
                 << "\",\"cause\":\"" << de4sdv::odd_bench::ToString(s.cause)
                 << "\",\"issue_time_s\":" << FmtTime(s.issue_time_s)
                 << ",\"sequence_count\":" << s.sequence_count << "}\n";
        log_7424.flush();
      }
      if (log_someip.is_open()) {
        log_someip << "{\"sim_time_s\":" << FmtTime(sim_t)
                   << ",\"someip_service_id\":\"0x4df4\",\"tcp_port\":30514"
                   << ",\"data_tunnel_topic\":\"de4sdv.odd.v1.MonitorStatusNotification\""
                   << ",\"data_tunnel_unit\":\"de4sdv-odd-monitor-status\""
                   << ",\"compliance_state\":\"" << de4sdv::odd_bench::ToString(s.compliance_state)
                   << "\",\"cause\":\"" << de4sdv::odd_bench::ToString(s.cause)
                   << "\",\"issue_time_s\":" << FmtTime(s.issue_time_s)
                   << ",\"sequence_count\":" << s.sequence_count
                   << ",\"payload_hex\":\"" << BytesToHex(wire) << "\"}\n";
        log_someip.flush();
      }
    }
    return true;
  };

  bool ruleset_loaded = false;
  std::uint32_t cod_cadence_ms = 100U;
  std::uint32_t freshness_ceiling_ms = 0U;
  constexpr std::uint32_t kSilenceEntryJitterMarginMs = 80U;
  constexpr long long kPairingWindowMs = 40;
  std::map<long long, PendingTickBucket> pending_ticks;
  std::vector<de4sdv::odd_bench::ODDActivationRequestEventPayload> pending_activations;
  std::optional<double> last_stepped_sim_t;
  std::optional<double> last_real_sim_t;
  std::optional<std::chrono::steady_clock::time_point> last_real_wall_tp;
  std::uint64_t silence_steps = 0U;

  const auto start_wall_tp = std::chrono::steady_clock::now();

  auto run_step = [&](double sim_t, std::chrono::steady_clock::time_point receipt_tp, bool is_real_sample) -> bool {
    if (last_stepped_sim_t.has_value() && sim_t <= *last_stepped_sim_t + 1e-6) {
      return true;
    }
    const auto res = monitor.StepSimulationTick(sim_t);
    const auto done_tp = std::chrono::steady_clock::now();
    const double proc_s = std::chrono::duration<double>(done_tp - receipt_tp).count();
    const double eval_time_s = sim_t + (proc_s > 0.0 ? proc_s : 0.0);
    if (log_assess.is_open()) {
      log_assess << "{\"sim_time_s\":" << FmtTime(sim_t)
                 << ",\"evaluation_time_s\":" << FmtTime(eval_time_s)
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
      log_assess.flush();
    }
    if (!emit_outputs(res, sim_t)) {
      return false;
    }
    last_stepped_sim_t = sim_t;
    if (is_real_sample) {
      last_real_sim_t = sim_t;
      last_real_wall_tp = done_tp;
      silence_steps = 0U;
    }
    return true;
  };

  auto dispatch_ready_activations = [&]() -> bool {
    if (pending_activations.empty()) return true;
    std::vector<de4sdv::odd_bench::ODDActivationRequestEventPayload> deferred;
    for (const auto& req : pending_activations) {
      const long long req_key = TickKeyMs(req.request_time_s);
      const bool blocked_by_pending = !pending_ticks.empty() && pending_ticks.begin()->first <= req_key;
      const bool stepped_to_req = last_stepped_sim_t.has_value() && (*last_stepped_sim_t + 1e-6 >= req.request_time_s);
      if (blocked_by_pending || !stepped_to_req) {
        deferred.push_back(req);
        continue;
      }
      const auto act_res = monitor.OnActivationRequest(req);
      if (!emit_outputs(act_res, req.request_time_s)) {
        return false;
      }
    }
    pending_activations = std::move(deferred);
    return true;
  };

  auto step_silence_to = [&](std::uint64_t target_steps, std::chrono::steady_clock::time_point ref_tp) -> bool {
    const double cadence_s = static_cast<double>(cod_cadence_ms) / 1000.0;
    while (silence_steps < target_steps) {
      ++silence_steps;
      const double next_sim_t =
          std::round((*last_real_sim_t + static_cast<double>(silence_steps) * cadence_s) * 1000.0) / 1000.0;
      if (!run_step(next_sim_t, ref_tp, false)) return false;
      if (!dispatch_ready_activations()) return false;
    }
    return true;
  };

  auto drain_inputs = [&]() {
    for (int pass = 0; pass < 64; ++pass) {
      std::size_t drained = 0;
      drained += sub_7421.Drain(
          [](lola::OnboardObservationProxy& p) -> auto& { return p.onboard_observation; },
          [&](const de4sdv::odd_bench::ODDOnboardObservationEventPayload& ob) {
            const long long key = TickKeyMs(ob.sample_time_s);
            auto& bucket = pending_ticks[key];
            if (!bucket.onboard.has_value() && !bucket.external.has_value()) {
              bucket.first_receipt_tp = std::chrono::steady_clock::now();
              bucket.sim_time_s = ob.sample_time_s;
            }
            bucket.onboard = ob;
          });

      drained += sub_7422.Drain(
          [](lola::ExternalWorldObservationProxy& p) -> auto& { return p.external_world_observation; },
          [&](const de4sdv::odd_bench::ODDExternalWorldObservationEventPayload& ex) {
            const long long key = TickKeyMs(ex.sample_time_s);
            auto& bucket = pending_ticks[key];
            if (!bucket.onboard.has_value() && !bucket.external.has_value()) {
              bucket.first_receipt_tp = std::chrono::steady_clock::now();
              bucket.sim_time_s = ex.sample_time_s;
            }
            bucket.external = ex;
          });

      drained += sub_7425.Drain(
          [](lola::ActivationRequestProxy& p) -> auto& { return p.activation_request; },
          [&](const de4sdv::odd_bench::ODDActivationRequestEventPayload& req) {
            pending_activations.push_back(req);
          });

      if (drained == 0) break;
    }
  };

  auto step_ready_buckets = [&](std::chrono::steady_clock::time_point now, bool flush_all) -> bool {
    while (!pending_ticks.empty()) {
      auto it = pending_ticks.begin();
      const auto& bucket = it->second;
      const bool both_ready = bucket.onboard.has_value() && bucket.external.has_value();
      const auto waited_ms = std::chrono::duration_cast<std::chrono::milliseconds>(now - bucket.first_receipt_tp).count();
      if (!both_ready && !flush_all && waited_ms < kPairingWindowMs) {
        break;
      }
      const double step_t = bucket.sim_time_s;
      const auto receipt_tp = bucket.first_receipt_tp;
      if (bucket.onboard.has_value()) {
        monitor.OnOnboardObservation(*bucket.onboard);
      }
      if (bucket.external.has_value()) {
        monitor.OnExternalWorldObservation(*bucket.external);
      }
      pending_ticks.erase(it);
      if (!run_step(step_t, receipt_tp, true)) return false;
      if (!dispatch_ready_activations()) return false;
    }
    return true;
  };

  while (!g_stop_requested.load() && !transport_failed) {
    const auto now = std::chrono::steady_clock::now();
    if (max_wall_s > 0.0 && std::chrono::duration<double>(now - start_wall_tp).count() >= max_wall_s) {
      break;
    }

    sub_7420.Drain(
        [](lola::RulesetBoundsProxy& p) -> auto& { return p.ruleset_bounds; },
        [&](const de4sdv::odd_bench::ODDRulesetBoundsPayload& b) {
          if (!b.loaded) return;
          monitor.OnRulesetBounds(b);
          if (b.cod_cadence_ms > 0U) {
            cod_cadence_ms = b.cod_cadence_ms;
          }
          if (b.freshness_ceiling_ms > 0U) {
            freshness_ceiling_ms = b.freshness_ceiling_ms;
          }
          if (!ruleset_loaded) {
            ruleset_loaded = true;
            static_cast<void>(WriteReadyMarker(ready_file, std::string("READY sha256=") + b.openodd_sha256.data()));
          }
        });

    if (!ruleset_loaded) {
      std::this_thread::sleep_for(std::chrono::milliseconds(10));
      continue;
    }

    drain_inputs();

    const bool end_signaled = !end_marker_file.empty() && fs::exists(end_marker_file);
    if (!step_ready_buckets(now, end_signaled)) break;

    if (end_signaled) {
      // One brief drain cycle so any in-flight final sample/activation settles cleanly.
      std::this_thread::sleep_for(std::chrono::milliseconds(50));
      drain_inputs();
      const auto end_tp = std::chrono::steady_clock::now();
      if (!step_ready_buckets(end_tp, true)) break;
      // Only when ALREADY in an active stream-silence run, catch up synthetic silence ticks to exact elapsed cadence.
      if (silence_steps > 0U && last_real_wall_tp.has_value() && last_real_sim_t.has_value() && cod_cadence_ms > 0U) {
        const auto elapsed_ms = std::chrono::duration_cast<std::chrono::milliseconds>(end_tp - *last_real_wall_tp).count();
        if (elapsed_ms > 0) {
          const auto target_steps = static_cast<std::uint64_t>(elapsed_ms / static_cast<long long>(cod_cadence_ms));
          if (!step_silence_to(target_steps, end_tp)) break;
        }
      }
      for (const auto& req : pending_activations) {
        const auto act_res = monitor.OnActivationRequest(req);
        if (!emit_outputs(act_res, req.request_time_s)) break;
      }
      pending_activations.clear();
      break;
    }

    if (pending_ticks.empty() && last_real_wall_tp.has_value() && last_real_sim_t.has_value() && cod_cadence_ms > 0U) {
      // Anchor silence timing to last_real_wall_tp (zero cumulative cadence drift):
      // enter silence only after freshness_ceiling_ms + 80 ms (safely above single-tick CARLA VPC jitter,
      // strictly inside the silence reaction window), then step at true 1.0x cod_cadence_ms.
      const auto elapsed_ms = std::chrono::duration_cast<std::chrono::milliseconds>(now - *last_real_wall_tp).count();
      const long long entry_ms =
          static_cast<long long>(freshness_ceiling_ms > 0U ? freshness_ceiling_ms : (2U * cod_cadence_ms)) +
          static_cast<long long>(kSilenceEntryJitterMarginMs);
      if (silence_steps == 0U) {
        if (elapsed_ms >= entry_ms) {
          const auto target_steps = static_cast<std::uint64_t>(elapsed_ms / static_cast<long long>(cod_cadence_ms));
          if (!step_silence_to(target_steps, now)) break;
        }
      } else {
        const auto target_steps = static_cast<std::uint64_t>(elapsed_ms / static_cast<long long>(cod_cadence_ms));
        if (target_steps > silence_steps) {
          if (!step_silence_to(target_steps, now)) break;
        }
      }
    }

    if (!dispatch_ready_activations()) break;

    if (stop_after_sim_s >= 0.0 && last_stepped_sim_t.has_value() && *last_stepped_sim_t >= stop_after_sim_s - 1e-6) {
      break;
    }

    std::this_thread::sleep_for(std::chrono::milliseconds(10));
  }

  status_skel.StopOfferService();
  gate_skel.StopOfferService();

  for (std::ofstream* os : {&log_assess, &log_7423, &log_7424, &log_someip}) {
    if (os->is_open()) {
      os->flush();
      if (!os->good()) {
        std::cerr << "I/O write failure while flushing monitor logs under " << out_dir << "\n";
        return 1;
      }
    }
  }
  return transport_failed ? 1 : 0;
#else
  (void)out_dir;
  (void)ready_file;
  (void)end_marker_file;
  (void)max_wall_s;
  (void)stop_after_sim_s;
  std::cerr << "Built without DE4SDV_WITH_SCORE_MW_COM; initial compliance_state="
            << de4sdv::odd_bench::ToString(monitor.compliance_state()) << "\n";
  return 0;
#endif
}
