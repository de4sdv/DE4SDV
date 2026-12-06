// DE4SDV timed virtual E/E bench (INC-EE-002): other (non-actuation) zone
// controller daemon (EETimedOtherZoneBackgroundFirmware +
// EETimedOtherZoneClockSyncFirmware).
#include <array>
#include <atomic>
#include <chrono>
#include <csignal>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <thread>

#include "de4sdv/ee_timed_bench/timed_zone_gateway_core.h"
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

double MonotonicS() {
  return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
}

}  // namespace

int main(int argc, char** argv) {
  std::signal(SIGINT, OnSignal);
  std::signal(SIGTERM, OnSignal);

  std::string bindIp = "10.78.0.30";
  int cmdMonitorPort = 17220;
  int idPort = 17222;
  int clockPort = 17319;
  int bgPort = 17400;
  std::string centralIp = "10.78.0.10";
  int centralIdPort = 17222;
  std::string routeStr = "zoneControllerRoute";
  std::string shapingStr = "shapedStrictPriority";
  std::string buildHex = "0000000000000000";
  std::string configHex = "0000000000000000";
  double driftPpm = 250.0;
  std::string logPath;

  for (int i = 1; i < argc; ++i) {
    const std::string a = argv[i];
    if (a == "--bind-ip" && i + 1 < argc) bindIp = argv[++i];
    else if (a == "--cmd-monitor-port" && i + 1 < argc) cmdMonitorPort = std::atoi(argv[++i]);
    else if (a == "--id-port" && i + 1 < argc) idPort = std::atoi(argv[++i]);
    else if (a == "--clock-port" && i + 1 < argc) clockPort = std::atoi(argv[++i]);
    else if (a == "--bg-port" && i + 1 < argc) bgPort = std::atoi(argv[++i]);
    else if (a == "--central-ip" && i + 1 < argc) centralIp = argv[++i];
    else if (a == "--central-id-port" && i + 1 < argc) centralIdPort = std::atoi(argv[++i]);
    else if (a == "--route" && i + 1 < argc) routeStr = argv[++i];
    else if (a == "--shaping" && i + 1 < argc) shapingStr = argv[++i];
    else if (a == "--build-hex" && i + 1 < argc) buildHex = argv[++i];
    else if (a == "--config-hex" && i + 1 < argc) configHex = argv[++i];
    else if (a == "--drift-ppm" && i + 1 < argc) driftPpm = std::atof(argv[++i]);
    else if (a == "--log" && i + 1 < argc) logPath = argv[++i];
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

  de4sdv::ee_timed_bench::LinuxTimedOtherZoneHAL hal(
      bindIp, static_cast<std::uint16_t>(cmdMonitorPort), static_cast<std::uint16_t>(idPort),
      static_cast<std::uint16_t>(clockPort), static_cast<std::uint16_t>(bgPort),
      centralIp, static_cast<std::uint16_t>(centralIdPort));
  if (!hal.ok()) {
    std::fprintf(stderr, "ee_timed_other_zone: HAL init failed\n");
    return 2;
  }

  const double startMonoS = MonotonicS();
  de4sdv::ee_timed_bench::EETimedOtherZoneBackgroundFirmware fw(
      ParseHex8(buildHex), ParseHex8(configHex), route, shaping, driftPpm, 0.0, startMonoS);

  std::fprintf(log,
               "{\"event\":\"other_zone.ready\",\"bind\":\"%s:%d\",\"cmd_monitor_active\":true}\n",
               bindIp.c_str(), bgPort);
  std::fflush(log);

  std::uint64_t lastLoggedSync = 0;
  while (!g_stop.load()) {
    const double nowMonoS = MonotonicS();
    const int n = fw.Step(hal, nowMonoS);
    const std::uint64_t syncCount = fw.ClockSync().EthernetSyncApplied();
    if (syncCount != lastLoggedSync) {
      lastLoggedSync = syncCount;
      std::fprintf(log,
                   "{\"event\":\"other_zone.clock_sync\",\"sync_count\":%llu,"
                   "\"local_sim_s\":%.9f,\"mono_s\":%.9f}\n",
                   static_cast<unsigned long long>(syncCount),
                   fw.ClockSync().LocalSimTimeS(nowMonoS), nowMonoS);
    }
    if (n == 0) {
      std::this_thread::sleep_for(std::chrono::microseconds(250));
    }
  }

  std::fprintf(log,
               "{\"event\":\"other_zone.done\",\"forwarded_bg_frames\":%llu,"
               "\"forwarded_bg_bytes\":%llu,\"identity_answered\":%llu,"
               "\"unexpected_commands_seen\":%llu,\"eth_sync_applied\":%llu,\"ignored\":%llu}\n",
               static_cast<unsigned long long>(fw.ForwardedBackgroundFrames()),
               static_cast<unsigned long long>(fw.ForwardedBackgroundBytes()),
               static_cast<unsigned long long>(fw.IdentityQueriesAnswered()),
               static_cast<unsigned long long>(fw.UnexpectedCommandsSeen()),
               static_cast<unsigned long long>(fw.ClockSync().EthernetSyncApplied()),
               static_cast<unsigned long long>(fw.IgnoredPackets()));
  std::fflush(log);
  if (log != stdout) std::fclose(log);
  return 0;
}
