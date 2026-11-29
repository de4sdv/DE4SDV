// DE4SDV E/E architecture bench (INC-EE-001): actuation zone controller daemon
// (EEZoneGatewayFirmware + LinuxZoneNetworkHAL).
#include <array>
#include <atomic>
#include <chrono>
#include <csignal>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <thread>

#include "de4sdv/ee_bench/zone_gateway_core.h"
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

  std::string bindIp = "10.77.0.20";
  int bindPort = 17220;
  std::string centralIp = "10.77.0.10";
  int centralPort = 17221;
  std::string zoneCan = "canfd_zone";
  std::string buildHex = "0102030405060708";
  std::string cfgHex = "a1a2a3a4a5a6a7a8";
  std::string logPath;
  int durationMs = 60000;

  for (int i = 1; i < argc; ++i) {
    const std::string a = argv[i];
    if (a == "--bind-ip" && i + 1 < argc) bindIp = argv[++i];
    else if (a == "--bind-port" && i + 1 < argc) bindPort = std::atoi(argv[++i]);
    else if (a == "--central-ip" && i + 1 < argc) centralIp = argv[++i];
    else if (a == "--central-port" && i + 1 < argc) centralPort = std::atoi(argv[++i]);
    else if (a == "--zone-can" && i + 1 < argc) zoneCan = argv[++i];
    else if (a == "--build-hex" && i + 1 < argc) buildHex = argv[++i];
    else if (a == "--config-hex" && i + 1 < argc) cfgHex = argv[++i];
    else if (a == "--duration-ms" && i + 1 < argc) durationMs = std::atoi(argv[++i]);
    else if (a == "--log" && i + 1 < argc) logPath = argv[++i];
  }

  std::FILE* log = logPath.empty() ? stdout : std::fopen(logPath.c_str(), "w");
  if (log == nullptr) return 1;

  de4sdv::ee_bench::LinuxZoneNetworkHAL hal(
      bindIp, static_cast<std::uint16_t>(bindPort),
      centralIp, static_cast<std::uint16_t>(centralPort), zoneCan);
  if (!hal.ok()) {
    std::fprintf(stderr, "ee_zone_gw: failed to initialize LinuxZoneNetworkHAL\n");
    return 2;
  }

  de4sdv::ee_bench::EEZoneGatewayFirmware fw(ParseHex8(buildHex), ParseHex8(cfgHex));
  std::fprintf(log, "{\"event\":\"zone_gw.ready\",\"bind\":\"%s:%d\",\"zone_can\":\"%s\"}\n",
               bindIp.c_str(), bindPort, zoneCan.c_str());
  std::fflush(log);

  const auto deadline = std::chrono::steady_clock::now() + std::chrono::milliseconds(durationMs);
  while (!g_stop.load() && std::chrono::steady_clock::now() < deadline) {
    if (fw.Step(hal) == 0) {
      std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
  }

  std::fprintf(log,
               "{\"event\":\"zone_gw.done\",\"forwarded\":%llu,"
               "\"identity_answered\":%llu,\"relayed_actuation_id\":%llu}\n",
               static_cast<unsigned long long>(fw.ForwardedCommands()),
               static_cast<unsigned long long>(fw.IdentityQueriesAnswered()),
               static_cast<unsigned long long>(fw.RelayedActuationIdentities()));
  if (log != stdout) std::fclose(log);
  return 0;
}
