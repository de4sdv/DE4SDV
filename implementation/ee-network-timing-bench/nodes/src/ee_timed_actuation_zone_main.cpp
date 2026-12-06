// DE4SDV timed virtual E/E bench (INC-EE-002): actuation zone controller daemon
// (EETimedActuationZoneGatewayFirmware + EETimedActuationZoneClockSyncFirmware).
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

// Read-only telemetry wrapper around LinuxTimedActuationZoneHAL that logs the
// raw 24-byte payload_hex on ingress and egress WITHOUT computing any check
// value or detection part inside a transit daemon (REQ-EE-020, R14, R17).
class ObservingTimedActuationZoneHAL final : public de4sdv::ee_timed_bench::EETimedActuationZoneHAL {
 public:
  ObservingTimedActuationZoneHAL(de4sdv::ee_timed_bench::LinuxTimedActuationZoneHAL& inner,
                                 std::FILE* log)
      : inner_(inner), log_(log) {}

  bool PollBackboneCommandPacket(de4sdv::ee_timed_bench::Ieee1722AcfCanPacket* out) override {
    if (!inner_.PollBackboneCommandPacket(out)) return false;
    if (log_ != nullptr && out->frame.canId == de4sdv::ee_timed_bench::kDrivingCommandCanId) {
      const std::string hex = BytesToHex(out->frame.payload, sizeof(out->frame.payload));
      std::fprintf(log_,
                   "{\"event\":\"actuation_zone.cmd_in\",\"payload_hex\":\"%s\",\"mono_s\":%.9f}\n",
                   hex.c_str(), MonotonicS());
    }
    return true;
  }
  bool PollBackboneClockSync(de4sdv::ee_timed_bench::EthernetClockSyncPacket* out) override {
    return inner_.PollBackboneClockSync(out);
  }
  bool PollBackboneUnexpectedBackground(std::uint32_t* sequenceOut) override {
    return inner_.PollBackboneUnexpectedBackground(sequenceOut);
  }
  bool SendBackboneIdentityPacket(const de4sdv::ee_timed_bench::Ieee1722AcfCanPacket& packet,
                                  std::uint8_t vlanPcp) override {
    return inner_.SendBackboneIdentityPacket(packet, vlanPcp);
  }
  bool SendZoneCanFd(const de4sdv::ee_timed_bench::CanFdFrame24& frame) override {
    const bool ok = inner_.SendZoneCanFd(frame);
    if (ok && log_ != nullptr && frame.canId == de4sdv::ee_timed_bench::kDrivingCommandCanId) {
      const std::string hex = BytesToHex(frame.payload, sizeof(frame.payload));
      std::fprintf(log_,
                   "{\"event\":\"actuation_zone.cmd_out\",\"payload_hex\":\"%s\",\"mono_s\":%.9f}\n",
                   hex.c_str(), MonotonicS());
    }
    return ok;
  }
  bool PollZoneCanFd(de4sdv::ee_timed_bench::CanFdFrame24* out) override {
    return inner_.PollZoneCanFd(out);
  }

 private:
  de4sdv::ee_timed_bench::LinuxTimedActuationZoneHAL& inner_;
  std::FILE* log_ = nullptr;
};

}  // namespace

int main(int argc, char** argv) {
  std::signal(SIGINT, OnSignal);
  std::signal(SIGTERM, OnSignal);

  std::string bindIp = "10.78.0.20";
  int cmdPort = 17220;
  int idPort = 17222;
  int clockPort = 17319;
  int bgMonitorPort = 17400;
  std::string centralIp = "10.78.0.10";
  int centralIdPort = 17222;
  std::string zoneCan = "canfd_zone";
  std::string routeStr = "zoneControllerRoute";
  std::string shapingStr = "shapedStrictPriority";
  std::string buildHex = "0000000000000000";
  std::string configHex = "0000000000000000";
  double driftPpm = 250.0;
  std::string logPath;

  for (int i = 1; i < argc; ++i) {
    const std::string a = argv[i];
    if (a == "--bind-ip" && i + 1 < argc) bindIp = argv[++i];
    else if (a == "--cmd-port" && i + 1 < argc) cmdPort = std::atoi(argv[++i]);
    else if (a == "--id-port" && i + 1 < argc) idPort = std::atoi(argv[++i]);
    else if (a == "--clock-port" && i + 1 < argc) clockPort = std::atoi(argv[++i]);
    else if (a == "--bg-monitor-port" && i + 1 < argc) bgMonitorPort = std::atoi(argv[++i]);
    else if (a == "--central-ip" && i + 1 < argc) centralIp = argv[++i];
    else if (a == "--central-id-port" && i + 1 < argc) centralIdPort = std::atoi(argv[++i]);
    else if (a == "--zone-can" && i + 1 < argc) zoneCan = argv[++i];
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

  de4sdv::ee_timed_bench::LinuxTimedActuationZoneHAL hal(
      bindIp, static_cast<std::uint16_t>(cmdPort), static_cast<std::uint16_t>(idPort),
      static_cast<std::uint16_t>(clockPort), static_cast<std::uint16_t>(bgMonitorPort),
      centralIp, static_cast<std::uint16_t>(centralIdPort), zoneCan);
  if (!hal.ok()) {
    std::fprintf(stderr, "ee_timed_actuation_zone: HAL init failed\n");
    return 2;
  }

  const double startMonoS = MonotonicS();
  de4sdv::ee_timed_bench::EETimedActuationZoneGatewayFirmware fw(
      ParseHex8(buildHex), ParseHex8(configHex), route, shaping, driftPpm, 0.0, startMonoS);

  std::fprintf(log,
               "{\"event\":\"actuation_zone.ready\",\"bind\":\"%s:%d\",\"zone_can\":\"%s\","
               "\"bg_monitor_active\":true}\n",
               bindIp.c_str(), cmdPort, zoneCan.c_str());
  std::fflush(log);

  ObservingTimedActuationZoneHAL obsHal(hal, log);

  std::uint64_t lastLoggedSync = 0;
  while (!g_stop.load()) {
    const double nowMonoS = MonotonicS();
    const int n = fw.Step(obsHal, nowMonoS);
    const std::uint64_t syncCount = fw.ClockSync().EthernetSyncApplied();
    if (syncCount != lastLoggedSync) {
      lastLoggedSync = syncCount;
      std::fprintf(log,
                   "{\"event\":\"actuation_zone.clock_sync\",\"sync_count\":%llu,"
                   "\"local_sim_s\":%.9f,\"mono_s\":%.9f,\"cantsyn_bridged\":%llu}\n",
                   static_cast<unsigned long long>(syncCount),
                   fw.ClockSync().LocalSimTimeS(nowMonoS), nowMonoS,
                   static_cast<unsigned long long>(fw.ClockSync().CanTSynRoundsBridged()));
    }
    if (n == 0) {
      std::this_thread::sleep_for(std::chrono::microseconds(250));
    }
  }

  std::fprintf(log,
               "{\"event\":\"actuation_zone.done\",\"forwarded_commands\":%llu,"
               "\"identity_answered\":%llu,\"relayed_actuation_identities\":%llu,"
               "\"unexpected_background_seen\":%llu,\"eth_sync_applied\":%llu,"
               "\"cantsyn_bridged\":%llu,\"ignored\":%llu}\n",
               static_cast<unsigned long long>(fw.ForwardedCommands()),
               static_cast<unsigned long long>(fw.IdentityQueriesAnswered()),
               static_cast<unsigned long long>(fw.RelayedActuationIdentities()),
               static_cast<unsigned long long>(fw.UnexpectedBackgroundSeen()),
               static_cast<unsigned long long>(fw.ClockSync().EthernetSyncApplied()),
               static_cast<unsigned long long>(fw.ClockSync().CanTSynRoundsBridged()),
               static_cast<unsigned long long>(fw.IgnoredPackets()));
  std::fflush(log);
  if (log != stdout) std::fclose(log);
  return 0;
}
