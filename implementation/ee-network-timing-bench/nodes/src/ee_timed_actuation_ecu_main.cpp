// DE4SDV timed virtual E/E bench (INC-EE-002): actuation ECU daemon
// (EETimedActuationControlFirmware + EETimedActuationClockSyncFirmware).
//
// Runs CanTSyn software clock servo on the active CAN FD link, checks driving
// commands against [-5.0 ms, +100.0 ms] local node clock age, tracks continuous
// monotonic elapsed absence (> 200 ms) separately for REQ-EE-022 stop response,
// and exposes a separated System 2 SC-EE-011 clock-offset injection hook.
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <csignal>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <thread>

#include "de4sdv/ee_timed_bench/timed_actuation_control_core.h"
#include "linux_timed_hals.h"

namespace {

std::atomic<bool> g_stop{false};
void OnSignal(int /*sig*/) { g_stop.store(true); }

std::array<std::uint8_t, 8> ParseHex8(const std::string& hex) {
  std::array<std::uint8_t, 8> out{};
  for (std::size_t i = 0; i < 8 && (i * 2 + 1) < hex.size(); ++i) {
    unsigned int byte = 0;
    std::sscanf(hex.c_str() + i * 2, "%2x", &byte);
    out[i] = static_cast<std::uint8_t>(byte & 0xFFu);
  }
  return out;
}

std::int64_t MonotonicNs() {
  return std::chrono::duration_cast<std::chrono::nanoseconds>(
             std::chrono::steady_clock::now().time_since_epoch())
      .count();
}

std::string BytesToHex(const std::uint8_t* data, std::size_t len) {
  static constexpr char kHex[] = "0123456789abcdef";
  std::string out;
  out.reserve(len * 2);
  for (std::size_t i = 0; i < len; ++i) {
    out.push_back(kHex[(data[i] >> 4) & 0x0Fu]);
    out.push_back(kHex[data[i] & 0x0Fu]);
  }
  return out;
}

}  // namespace

int main(int argc, char** argv) {
  std::signal(SIGINT, OnSignal);
  std::signal(SIGTERM, OnSignal);

  std::string zoneCan = "canfd_zone";
  std::string directCan = "canfd_direct";
  std::string routeStr = "zoneControllerRoute";
  std::string shapingStr = "shapedStrictPriority";
  std::string buildHex = "0000000000000000";
  std::string configHex = "0000000000000000";
  double driftPpm = 250.0;
  double injectOffsetMs = 0.0;
  int injectAfterSeq = 0;
  bool replayClock = false;
  std::string logPath;

  for (int i = 1; i < argc; ++i) {
    const std::string a = argv[i];
    if (a == "--zone-can" && i + 1 < argc) zoneCan = argv[++i];
    else if (a == "--direct-can" && i + 1 < argc) directCan = argv[++i];
    else if (a == "--route" && i + 1 < argc) routeStr = argv[++i];
    else if (a == "--shaping" && i + 1 < argc) shapingStr = argv[++i];
    else if (a == "--build-hex" && i + 1 < argc) buildHex = argv[++i];
    else if (a == "--config-hex" && i + 1 < argc) configHex = argv[++i];
    else if (a == "--drift-ppm" && i + 1 < argc) driftPpm = std::atof(argv[++i]);
    else if (a == "--inject-clock-offset-ms" && i + 1 < argc) injectOffsetMs = std::atof(argv[++i]);
    else if (a == "--inject-after-seq" && i + 1 < argc) injectAfterSeq = std::atoi(argv[++i]);
    else if (a == "--replay-clock") replayClock = true;
    else if (a == "--log" && i + 1 < argc) logPath = argv[++i];
  }

  // This daemon has a simulation clock, not a target platform quality provider.
  if (!replayClock) {
    std::fprintf(stderr, "No platform time provider. Use --replay-clock only for the timed bench.\n");
    return 2;
  }
  const auto route = (routeStr == "directLinkRoute")
                         ? de4sdv::ee_timed_bench::RouteKind::kDirectLinkRoute
                         : de4sdv::ee_timed_bench::RouteKind::kZoneControllerRoute;
  const auto shaping =
      (shapingStr == "unshapedBaseline")
          ? de4sdv::ee_timed_bench::TimedShapingMode::kUnshapedBaseline
          : de4sdv::ee_timed_bench::TimedShapingMode::kShapedStrictPriority;

  std::FILE* log = logPath.empty() ? stdout : std::fopen(logPath.c_str(), "w");
  if (log == nullptr) return 1;
  if (log != stdout) {
    (void)std::setvbuf(log, nullptr, _IOFBF, 262144);
  }

  de4sdv::ee_timed_bench::LinuxTimedActuationNetworkHAL netHal(zoneCan, directCan);
  if (!netHal.ok()) {
    std::fprintf(stderr, "ee_timed_actuation_ecu: CAN HAL init failed\n");
    return 2;
  }
  de4sdv::ee_timed_bench::JsonlTimedActuationOutputHAL outHal(log);

  const std::int64_t bootMonoNs = MonotonicNs();
  const double bootMonoS = static_cast<double>(bootMonoNs) * 1e-9;

  de4sdv::ee_timed_bench::EETimedActuationClockSyncFirmware clockSync(driftPpm, 0.0, bootMonoS);
  de4sdv::ee_timed_bench::EETimedActuationControlFirmware fw(
      ParseHex8(buildHex), ParseHex8(configHex), route, shaping, 0.0,
      de4sdv::ee_timed_bench::ClockPolicy::kReplay);

  bool hasRunEpoch = false;
  std::int64_t runEpochMonoNs = 0;
  double runEpochSimS = 0.0;
  bool injectionTriggered = false;

  std::fprintf(log,
               "{\"event\":\"actuation.ready\",\"route\":\"%s\",\"zone_can\":\"%s\","
               "\"direct_can\":\"%s\",\"clock_policy\":\"replay\",\"inactive_can_monitor_active\":true}\n",
               de4sdv::ee_timed_bench::RouteKindName(route), zoneCan.c_str(), directCan.c_str());
  std::fflush(log);

  auto handleFrame = [&](const de4sdv::ee_timed_bench::CanFdFrame24& frame, bool fromZoneBus) {
    const std::int64_t rxMonoNs = MonotonicNs();
    const double rxMonoS = static_cast<double>(rxMonoNs) * 1e-9;
    if (frame.canId == de4sdv::ee_timed_bench::kTimedIdentityQueryCanId) {
      if (fw.HandleStartupIdentityFrame(frame, fromZoneBus, netHal)) {
        std::fprintf(log,
                     "{\"event\":\"actuation.identity_replied\",\"from_zone\":%s,"
                     "\"mono_ns\":%lld}\n",
                     fromZoneBus ? "true" : "false", static_cast<long long>(rxMonoNs));
        std::fflush(log);
      }
      return;
    }
    if (frame.canId == de4sdv::ee_timed_bench::kCanTSynSyncCanId ||
        frame.canId == de4sdv::ee_timed_bench::kCanTSynFollowUpCanId) {
      const bool expectedZone = (route == de4sdv::ee_timed_bench::RouteKind::kZoneControllerRoute);
      if (fromZoneBus == expectedZone) {
        const std::uint64_t before = clockSync.SyncUpdatesApplied();
        (void)clockSync.OnCanTSynFrame(frame, rxMonoS);
        if (clockSync.SyncUpdatesApplied() != before) {
          const double syncedSimS = clockSync.LocalSimTimeS(rxMonoS);
          std::fprintf(log,
                       "{\"event\":\"actuation.clock_sync\",\"sync_count\":%llu,"
                       "\"local_sim_s\":%.9f,\"mono_s\":%.9f,\"injection_active\":%s}\n",
                       static_cast<unsigned long long>(clockSync.SyncUpdatesApplied()),
                       syncedSimS, rxMonoS,
                       clockSync.InjectionActive() ? "true" : "false");
        }
      }
      return;
    }
    if (frame.canId == de4sdv::ee_timed_bench::kDrivingCommandCanId) {
      const auto decoded = de4sdv::ee_bench::DeserializeDrivingCommandLe(frame.payload);
      const bool expectedZone = (route == de4sdv::ee_timed_bench::RouteKind::kZoneControllerRoute);
      if (!hasRunEpoch && fromZoneBus == expectedZone && std::isfinite(decoded.issueTime) &&
          de4sdv::ee_bench::DrivingCommandCheckValue(decoded) == decoded.checkValue) {
        hasRunEpoch = true;
        runEpochMonoNs = rxMonoNs;
        runEpochSimS = decoded.issueTime;
        // The replay epoch is not a CanTSyn update. Keep it out of the servo.
        fw = de4sdv::ee_timed_bench::EETimedActuationControlFirmware(
            ParseHex8(buildHex), ParseHex8(configHex), route, shaping, runEpochSimS,
            de4sdv::ee_timed_bench::ClockPolicy::kReplay);
      }
      const double monoSimS =
          hasRunEpoch
              ? (runEpochSimS + static_cast<double>(rxMonoNs - runEpochMonoNs) * 1e-9)
              : 0.0;
      const double localSyncedSimS =
          clockSync.SyncUpdatesApplied() > 0
              ? clockSync.LocalSimTimeS(rxMonoS)
              : monoSimS + clockSync.InjectedOffsetMs() * 1e-3;

      const auto reading = de4sdv::ee_timed_bench::LocalClockReading::Replay(localSyncedSimS, monoSimS);
      const auto dec = fw.OnDrivingCommandFrame(frame, fromZoneBus, reading, monoSimS, outHal);
      // Sample doneMonoNs AFTER checking and output commit (Phase 5 Carriage delay, R7).
      const std::int64_t doneMonoNs = MonotonicNs();
      // Log exact 24-byte payload_hex so System 2 preserves bit-exact IEEE 754
      // floats (-0.0, full double issueTime, subnormals) and CRC-32 (R14).
      const std::string payloadHex = BytesToHex(frame.payload, sizeof(frame.payload));
      std::fprintf(
          log,
          "{\"event\":\"actuation.command\",\"seq\":%u,\"from_zone\":%s,"
          "\"payload_hex\":\"%s\","
          "\"steeringAngle\":%.9g,\"acceleration\":%.9g,\"issue_sim_s\":%.17g,"
          "\"checkValue\":%u,\"accepted\":%s,\"crc_ok\":%s,\"drop_reason\":\"%s\","
          "\"local_sim_s\":%.9f,\"mono_sim_s\":%.9f,\"rx_mono_ns\":%lld,"
          "\"done_mono_ns\":%lld,\"age_ms\":%.3f,\"stop_latched\":%s}\n",
          dec.sequenceCount, fromZoneBus ? "true" : "false",
          payloadHex.c_str(),
          static_cast<double>(decoded.steeringAngle),
          static_cast<double>(decoded.acceleration),
          decoded.issueTime, decoded.checkValue,
          dec.accepted ? "true" : "false", dec.crcOk ? "true" : "false",
          de4sdv::ee_timed_bench::TimedCommandDropReasonName(dec.dropReason),
          dec.localSyncedSimTimeS, dec.monotonicSimTimeS,
          static_cast<long long>(rxMonoNs), static_cast<long long>(doneMonoNs),
          dec.commandAgeMs, fw.StopResponseLatched() ? "true" : "false");

      if (!injectionTriggered && injectAfterSeq > 0 && injectOffsetMs != 0.0 &&
          dec.accepted && static_cast<int>(dec.sequenceCount) >= injectAfterSeq) {
        clockSync.InjectSystem2ClockOffsetMs(injectOffsetMs, rxMonoS);
        injectionTriggered = true;
        std::fprintf(log,
                     "{\"event\":\"system2.clock_offset_injected\",\"offset_ms\":%.3f,"
                     "\"after_seq\":%u,\"mono_sim_s\":%.6f}\n",
                     injectOffsetMs, dec.sequenceCount, monoSimS);
      }
    }
  };

  while (!g_stop.load()) {
    int work = 0;
    de4sdv::ee_timed_bench::CanFdFrame24 frame{};
    while (netHal.PollZoneCanFd(&frame)) {
      ++work;
      handleFrame(frame, true);
    }
    while (netHal.PollDirectCanFd(&frame)) {
      ++work;
      handleFrame(frame, false);
    }
    if (hasRunEpoch && !fw.StopResponseLatched()) {
      const double monoSimS =
          runEpochSimS + static_cast<double>(MonotonicNs() - runEpochMonoNs) * 1e-9;
      if (fw.TickWatchdog(monoSimS, outHal)) {
        std::fprintf(log,
                     "{\"event\":\"actuation.stop_watchdog\",\"mono_sim_s\":%.6f}\n",
                     monoSimS);
      }
    }
    if (work == 0) {
      std::this_thread::sleep_for(std::chrono::microseconds(500));
    }
  }

  std::fprintf(log,
               "{\"event\":\"actuation.done\",\"accepted\":%llu,\"rejected\":%llu,"
               "\"inactive_route_commands\":%llu,\"cantsyn_applied\":%llu,"
               "\"stop_latched\":%s,\"stop_start_sim_s\":%.6f}\n",
               static_cast<unsigned long long>(fw.AcceptedCount()),
               static_cast<unsigned long long>(fw.RejectedCount()),
               static_cast<unsigned long long>(fw.InactiveRouteCommandCount()),
               static_cast<unsigned long long>(clockSync.SyncUpdatesApplied()),
               fw.StopResponseLatched() ? "true" : "false", fw.StopStartMonoSimTimeS());
  std::fflush(log);
  if (log != stdout) std::fclose(log);
  return 0;
}
