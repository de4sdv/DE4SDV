// DE4SDV E/E architecture bench (INC-EE-001): actuation ECU daemon
// (EEActuationControlFirmware + LinuxActuationNetworkHAL + JsonlActuationOutputHAL).
#include <array>
#include <atomic>
#include <chrono>
#include <csignal>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <thread>

#include "de4sdv/ee_bench/actuation_control_core.h"
#include "linux_socket_hals.h"

namespace {
std::atomic<bool> g_stop{false};
void OnSignal(int /*sig*/) { g_stop.store(true); }

std::array<std::uint8_t, 8> ParseHex8(const std::string& hex) {
  std::array<std::uint8_t, 8> out{};
  for (std::size_t i = 0; i < 8 && (2 * i + 1) < hex.size(); ++i) {
    out[i] = static_cast<std::uint8_t>(std::strtoul(hex.substr(2 * i, 2).c_str(), nullptr, 16));
  }
  return out;
}
}  // namespace

int main(int argc, char** argv) {
  std::signal(SIGINT, OnSignal);
  std::signal(SIGTERM, OnSignal);

  std::string zoneCan = "canfd_zone";
  std::string directCan = "canfd_direct";
  std::string buildHex = "1112131415161718";
  std::string cfgHex = "b1b2b3b4b5b6b7b8";
  std::string logPath;
  double runStartSimS = 0.0;
  int durationMs = 60000;

  for (int i = 1; i < argc; ++i) {
    const std::string a = argv[i];
    if (a == "--zone-can" && i + 1 < argc) zoneCan = argv[++i];
    else if (a == "--direct-can" && i + 1 < argc) directCan = argv[++i];
    else if (a == "--build-hex" && i + 1 < argc) buildHex = argv[++i];
    else if (a == "--config-hex" && i + 1 < argc) cfgHex = argv[++i];
    else if (a == "--run-start-sim-s" && i + 1 < argc) runStartSimS = std::atof(argv[++i]);
    else if (a == "--duration-ms" && i + 1 < argc) durationMs = std::atoi(argv[++i]);
    else if (a == "--log" && i + 1 < argc) logPath = argv[++i];
  }

  std::FILE* log = logPath.empty() ? stdout : std::fopen(logPath.c_str(), "w");
  if (log == nullptr) return 1;

  de4sdv::ee_bench::LinuxActuationNetworkHAL netHal(zoneCan, directCan);
  if (!netHal.ok()) {
    std::fprintf(stderr, "ee_actuation_ecu: failed to open CAN FD interfaces\n");
    return 2;
  }
  de4sdv::ee_bench::JsonlActuationOutputHAL outHal(log);
  de4sdv::ee_bench::EEActuationControlFirmware fw(
      ParseHex8(buildHex), ParseHex8(cfgHex), runStartSimS);

  std::fprintf(log, "{\"event\":\"actuation_ecu.ready\",\"zone_can\":\"%s\",\"direct_can\":\"%s\"}\n",
               zoneCan.c_str(), directCan.c_str());
  std::fflush(log);

  const auto startWall = std::chrono::steady_clock::now();
  const auto deadline = startWall + std::chrono::milliseconds(durationMs);
  bool startedTraffic = false;

  while (!g_stop.load() && std::chrono::steady_clock::now() < deadline) {
    const auto now = std::chrono::steady_clock::now();
    const double simS = runStartSimS +
                        std::chrono::duration<double>(now - startWall).count();

    bool anyFrame = false;
    de4sdv::ee_bench::CanFdFrame24 frame{};
    while (netHal.PollZoneCanFd(&frame)) {
      anyFrame = true;
      if (frame.canId == de4sdv::ee_bench::kIdentityQueryCanId) {
        (void)fw.HandleStartupIdentityFrame(frame, true, netHal);
      } else if (frame.canId == de4sdv::ee_bench::kDrivingCommandCanId) {
        startedTraffic = true;
        const auto d = fw.OnDrivingCommandFrame(frame, simS, outHal);
        std::fprintf(log,
                     "{\"event\":\"actuation.rx\",\"ingress\":\"zone\",\"seq\":%u,"
                     "\"accepted\":%s,\"reason\":\"%s\",\"sim_s\":%.6f}\n",
                     d.sequenceCount, d.accepted ? "true" : "false",
                     de4sdv::ee_bench::CommandDropReasonName(d.dropReason), simS);
        std::fflush(log);
      }
    }
    while (netHal.PollDirectCanFd(&frame)) {
      anyFrame = true;
      if (frame.canId == de4sdv::ee_bench::kIdentityQueryCanId) {
        (void)fw.HandleStartupIdentityFrame(frame, false, netHal);
      } else if (frame.canId == de4sdv::ee_bench::kDrivingCommandCanId) {
        startedTraffic = true;
        const auto d = fw.OnDrivingCommandFrame(frame, simS, outHal);
        std::fprintf(log,
                     "{\"event\":\"actuation.rx\",\"ingress\":\"direct\",\"seq\":%u,"
                     "\"accepted\":%s,\"reason\":\"%s\",\"sim_s\":%.6f}\n",
                     d.sequenceCount, d.accepted ? "true" : "false",
                     de4sdv::ee_bench::CommandDropReasonName(d.dropReason), simS);
        std::fflush(log);
      }
    }

    if (startedTraffic) {
      (void)fw.TickWatchdog(simS, outHal);
    }
    if (!anyFrame) {
      std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
  }

  std::fprintf(log,
               "{\"event\":\"actuation_ecu.done\",\"accepted\":%llu,\"rejected\":%llu,"
               "\"stop_latched\":%s,\"stop_sim_s\":%.6f}\n",
               static_cast<unsigned long long>(fw.AcceptedCount()),
               static_cast<unsigned long long>(fw.RejectedCount()),
               fw.StopResponseLatched() ? "true" : "false", fw.StopStartSimTimeS());
  if (log != stdout) std::fclose(log);
  return 0;
}
