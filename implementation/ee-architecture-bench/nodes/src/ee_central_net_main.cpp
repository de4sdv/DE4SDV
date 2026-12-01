// DE4SDV E/E architecture bench (INC-EE-001): central computer network-side
// daemon (EENetworkIdentityRecorderService + EENetworkGatewayService) wired to
// Eclipse S-CORE mw::com service 7411 and LinuxCentralNetworkHAL.
//
// Enforces REQ-EE-010 startup identity readback BEFORE taking the first driving
// command from S-CORE mw::com. Uses a single [&state] capture in GetNewSamples
// to stay within score::cpp::move_only_function's 80-byte inline capacity.
#include <atomic>
#include <chrono>
#include <csignal>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <thread>

#include "de4sdv/ee_bench/central_network_core.h"
#include "linux_socket_hals.h"
#include "score/mw/com/runtime.h"
#include "score/mw/com/types.h"

namespace {

template <typename Trait>
struct DrivingCommandInterface : public Trait::Base {
  using Trait::Base::Base;
  typename Trait::template Event<de4sdv::ee_bench::DrivingCommandEventPayload>
      driving_command{*this, "driving_command"};
};
using DrivingCommandProxy = score::mw::com::AsProxy<DrivingCommandInterface>;
constexpr const char* kDrivingCommandSpecifier = "de4sdv/driver_assistance/driving_command";

std::atomic<bool> g_stop{false};
void OnSignal(int /*sig*/) { g_stop.store(true); }

struct GatewayRuntimeState {
  de4sdv::ee_bench::EENetworkGatewayService* gateway = nullptr;
  de4sdv::ee_bench::EECentralNetworkHAL* hal = nullptr;
  std::FILE* log = nullptr;
  int received = 0;

  void OnSample(const de4sdv::ee_bench::DrivingCommandEventPayload& cmd) {
    ++received;
    const auto res = gateway->ForwardDrivingCommand(cmd, *hal);
    if (log != nullptr) {
      std::fprintf(log,
                   "{\"event\":\"central.command\",\"seq\":%u,\"issue_sim_s\":%.6f,"
                   "\"checkValue\":%u,\"route\":\"%s\",\"forwarded\":%s}\n",
                   cmd.sequenceCount, cmd.issueTime, cmd.checkValue,
                   de4sdv::ee_bench::RouteKindName(res.route),
                   res.forwarded ? "true" : "false");
      std::fflush(log);
    }
  }
};

}  // namespace

int main(int argc, char** argv) {
  std::signal(SIGINT, OnSignal);
  std::signal(SIGTERM, OnSignal);

  std::string manifest;
  std::string routeStr = "zoneControllerRoute";
  std::string bindIp = "10.77.0.10";
  int bindPort = 17221;
  std::string zoneIp = "10.77.0.20";
  int zonePort = 17220;
  std::string directCan = "canfd_direct";
  std::string commitSha = "unknown";
  std::string logPath;
  std::uint32_t runNonce = 1u;
  int expectCount = 0;
  int timeoutMs = 60000;

  for (int i = 1; i < argc; ++i) {
    const std::string a = argv[i];
    if (a == "--manifest" && i + 1 < argc) manifest = argv[++i];
    else if (a == "--route" && i + 1 < argc) routeStr = argv[++i];
    else if (a == "--bind-ip" && i + 1 < argc) bindIp = argv[++i];
    else if (a == "--bind-port" && i + 1 < argc) bindPort = std::atoi(argv[++i]);
    else if (a == "--zone-ip" && i + 1 < argc) zoneIp = argv[++i];
    else if (a == "--zone-port" && i + 1 < argc) zonePort = std::atoi(argv[++i]);
    else if (a == "--direct-can" && i + 1 < argc) directCan = argv[++i];
    else if (a == "--commit" && i + 1 < argc) commitSha = argv[++i];
    else if (a == "--nonce" && i + 1 < argc) runNonce = static_cast<std::uint32_t>(std::strtoul(argv[++i], nullptr, 10));
    else if (a == "--expect" && i + 1 < argc) expectCount = std::atoi(argv[++i]);
    else if (a == "--timeout-ms" && i + 1 < argc) timeoutMs = std::atoi(argv[++i]);
    else if (a == "--log" && i + 1 < argc) logPath = argv[++i];
  }
  if (manifest.empty()) {
    std::fprintf(stderr, "usage: ee_central_net --manifest <json> [--route zoneControllerRoute|directLinkRoute]\n");
    return 1;
  }

  const auto route = (routeStr == "directLinkRoute")
                         ? de4sdv::ee_bench::RouteKind::kDirectLinkRoute
                         : de4sdv::ee_bench::RouteKind::kZoneControllerRoute;
  std::FILE* log = logPath.empty() ? stdout : std::fopen(logPath.c_str(), "w");
  if (log == nullptr) return 2;

  de4sdv::ee_bench::LinuxCentralNetworkHAL hal(
      bindIp, static_cast<std::uint16_t>(bindPort),
      zoneIp, static_cast<std::uint16_t>(zonePort), directCan);
  if (!hal.ok()) {
    std::fprintf(stderr, "ee_central_net: failed to initialize LinuxCentralNetworkHAL\n");
    return 3;
  }

  // Phase 8 startup node-identity readback BEFORE taking first command (REQ-EE-010).
  de4sdv::ee_bench::EENetworkIdentityRecorderService idRecorder(route, runNonce, commitSha);
  const auto idDeadline = std::chrono::steady_clock::now() + std::chrono::seconds(10);
  while (!idRecorder.IdentityReady().ready &&
         std::chrono::steady_clock::now() < idDeadline && !g_stop.load()) {
    idRecorder.SendStartupQueries(hal);
    for (int j = 0; j < 20 && !idRecorder.IdentityReady().ready; ++j) {
      if (idRecorder.PollStartupResponses(hal)) break;
      std::this_thread::sleep_for(std::chrono::milliseconds(25));
    }
  }
  if (!idRecorder.IdentityReady().ready) {
    std::fprintf(stderr, "ee_central_net: startup identity readback timed out (zone=%d act=%d)\n",
                 idRecorder.ZoneResponded() ? 1 : 0, idRecorder.ActuationResponded() ? 1 : 0);
    return 4;
  }
  const auto& ready = idRecorder.IdentityReady();
  std::fprintf(log,
               "{\"event\":\"central.identity_ready\",\"route\":\"%s\",\"nonce\":%u,"
               "\"commit\":\"%s\",\"zone_build\":\"%s\",\"zone_config\":\"%s\","
               "\"actuation_build\":\"%s\",\"actuation_config\":\"%s\"}\n",
               de4sdv::ee_bench::RouteKindName(ready.activeRoute), ready.runNonce,
               ready.commitSha.c_str(), ready.zoneBuildHex.c_str(),
               ready.zoneConfigHex.c_str(), ready.actuationBuildHex.c_str(),
               ready.actuationConfigHex.c_str());
  std::fflush(log);

  de4sdv::ee_bench::EENetworkGatewayService gateway(route);
  gateway.SetIdentityReady(ready);

  score::mw::com::runtime::InitializeRuntime(
      score::mw::com::runtime::RuntimeConfiguration{manifest});
  auto spec = score::mw::com::InstanceSpecifier::Create(std::string{kDrivingCommandSpecifier});
  if (!spec.has_value()) return 5;

  const auto deadline = std::chrono::steady_clock::now() + std::chrono::milliseconds(timeoutMs);
  auto handles = DrivingCommandProxy::FindService(spec.value());
  while ((!handles.has_value() || handles.value().empty()) &&
         std::chrono::steady_clock::now() < deadline && !g_stop.load()) {
    std::this_thread::sleep_for(std::chrono::milliseconds(50));
    handles = DrivingCommandProxy::FindService(spec.value());
  }
  if (!handles.has_value() || handles.value().empty()) return 6;

  auto proxyRes = DrivingCommandProxy::Create(handles.value().front());
  if (!proxyRes.has_value()) return 7;
  auto& proxy = proxyRes.value();
  if (!proxy.driving_command.Subscribe(8).has_value()) return 8;

  GatewayRuntimeState state{&gateway, &hal, log, 0};
  while (!g_stop.load() && std::chrono::steady_clock::now() < deadline &&
         (expectCount <= 0 || state.received < expectCount)) {
    const auto res = proxy.driving_command.GetNewSamples(
        [&state](score::mw::com::SamplePtr<de4sdv::ee_bench::DrivingCommandEventPayload> s) {
          state.OnSample(*s);
        },
        8);
    if (!res.has_value()) return 9;
    std::this_thread::sleep_for(std::chrono::milliseconds(1));
  }

  std::fprintf(log, "{\"event\":\"central.done\",\"received\":%d,\"forwarded\":%llu}\n",
               state.received, static_cast<unsigned long long>(gateway.ForwardedCount()));
  if (log != stdout) std::fclose(log);
  return (expectCount > 0 && state.received < expectCount) ? 10 : 0;
}
