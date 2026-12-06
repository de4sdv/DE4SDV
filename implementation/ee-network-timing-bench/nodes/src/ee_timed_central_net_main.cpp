// DE4SDV timed virtual E/E bench (INC-EE-002): central computer network-side
// daemon wired to Eclipse S-CORE mw::com service 7411 (applicationId 3513) and
// LinuxTimedCentralNetworkHAL.
//
// Runs all four Phase 8 central software elements:
//   - EETimedNetworkIdentityRecorderService (all 3 remote nodes BEFORE first command)
//   - EETimedNetworkGatewayService          (verbatim 24-byte command carriage, PCP 6)
//   - EETimedCentralClockSyncService        (802.1AS GM + direct CanTSyn master at 8 Hz)
//   - EETimedBackgroundTrafficService       (deterministic steady + burst PCP 0 load)
#include <atomic>
#include <chrono>
#include <csignal>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <thread>

#include "de4sdv/ee_timed_bench/timed_central_network_core.h"
#include "linux_timed_hals.h"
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

std::int64_t MonotonicNs() {
  return std::chrono::duration_cast<std::chrono::nanoseconds>(
             std::chrono::steady_clock::now().time_since_epoch())
      .count();
}

struct TimedGatewayRuntimeState {
  de4sdv::ee_timed_bench::EETimedNetworkGatewayService* gateway = nullptr;
  de4sdv::ee_timed_bench::EETimedCentralNetworkHAL* hal = nullptr;
  std::FILE* log = nullptr;
  int received = 0;
  bool hasEpoch = false;
  std::int64_t epochMonoNs = 0;
  double epochSimTimeS = 0.0;

  void OnSample(const de4sdv::ee_bench::DrivingCommandEventPayload& cmd) {
    const std::int64_t takeMonoNs = MonotonicNs();
    if (!hasEpoch) {
      hasEpoch = true;
      epochMonoNs = takeMonoNs;
      epochSimTimeS = cmd.issueTime;
    }
    ++received;
    const auto res = gateway->ForwardDrivingCommand(cmd, *hal);
    const double takeSimTimeS =
        epochSimTimeS + static_cast<double>(takeMonoNs - epochMonoNs) * 1e-9;
    if (log != nullptr) {
      std::fprintf(log,
                   "{\"event\":\"central.command\",\"seq\":%u,\"issue_sim_s\":%.17g,"
                   "\"take_sim_s\":%.17g,\"take_mono_ns\":%lld,\"checkValue\":%u,"
                   "\"route\":\"%s\",\"pcp\":%u,\"forwarded\":%s}\n",
                   cmd.sequenceCount, cmd.issueTime, takeSimTimeS,
                   static_cast<long long>(takeMonoNs), cmd.checkValue,
                   de4sdv::ee_timed_bench::RouteKindName(res.route),
                   static_cast<unsigned>(res.vlanPcpUsed),
                   res.forwarded ? "true" : "false");
    }
  }
};

}  // namespace

int main(int argc, char** argv) {
  std::signal(SIGINT, OnSignal);
  std::signal(SIGTERM, OnSignal);

  std::string manifest;
  std::string routeStr = "zoneControllerRoute";
  std::string shapingStr = "shapedStrictPriority";
  std::string localIp = "10.78.0.10";
  int cmdBindPort = 17221;
  int idBindPort = 17222;
  std::string actZoneIp = "10.78.0.20";
  int actZoneCmdPort = 17220;
  int actZoneIdPort = 17222;
  int actZoneClockPort = 17319;
  std::string otherZoneIp = "10.78.0.30";
  int otherZoneIdPort = 17222;
  int otherZoneClockPort = 17319;
  int otherZoneBgPort = 17400;
  std::string directCan = "canfd_direct";
  std::string commitSha = "unknown";
  std::string logPath;
  std::uint32_t runNonce = 1u;
  int expectCount = 200;
  int timeoutMs = 60000;
  int syncRateHz = 8;
  int bgBytes = 1400;
  int bgSteadyUs = 2500;
  int bgBurstPeriodMs = 250;
  int bgBurstCount = 46;
  bool enableBg = true;

  for (int i = 1; i < argc; ++i) {
    const std::string a = argv[i];
    if (a == "--manifest" && i + 1 < argc) manifest = argv[++i];
    else if (a == "--route" && i + 1 < argc) routeStr = argv[++i];
    else if (a == "--shaping" && i + 1 < argc) shapingStr = argv[++i];
    else if (a == "--local-ip" && i + 1 < argc) localIp = argv[++i];
    else if (a == "--cmd-bind-port" && i + 1 < argc) cmdBindPort = std::atoi(argv[++i]);
    else if (a == "--id-bind-port" && i + 1 < argc) idBindPort = std::atoi(argv[++i]);
    else if (a == "--act-zone-ip" && i + 1 < argc) actZoneIp = argv[++i];
    else if (a == "--act-zone-cmd-port" && i + 1 < argc) actZoneCmdPort = std::atoi(argv[++i]);
    else if (a == "--act-zone-id-port" && i + 1 < argc) actZoneIdPort = std::atoi(argv[++i]);
    else if (a == "--act-zone-clock-port" && i + 1 < argc) actZoneClockPort = std::atoi(argv[++i]);
    else if (a == "--other-zone-ip" && i + 1 < argc) otherZoneIp = argv[++i];
    else if (a == "--other-zone-id-port" && i + 1 < argc) otherZoneIdPort = std::atoi(argv[++i]);
    else if (a == "--other-zone-clock-port" && i + 1 < argc) otherZoneClockPort = std::atoi(argv[++i]);
    else if (a == "--other-zone-bg-port" && i + 1 < argc) otherZoneBgPort = std::atoi(argv[++i]);
    else if (a == "--direct-can" && i + 1 < argc) directCan = argv[++i];
    else if (a == "--commit" && i + 1 < argc) commitSha = argv[++i];
    else if (a == "--nonce" && i + 1 < argc) runNonce = static_cast<std::uint32_t>(std::strtoul(argv[++i], nullptr, 10));
    else if (a == "--expect" && i + 1 < argc) expectCount = std::atoi(argv[++i]);
    else if (a == "--timeout-ms" && i + 1 < argc) timeoutMs = std::atoi(argv[++i]);
    else if (a == "--sync-rate-hz" && i + 1 < argc) syncRateHz = std::atoi(argv[++i]);
    else if (a == "--bg-bytes" && i + 1 < argc) bgBytes = std::atoi(argv[++i]);
    else if (a == "--bg-steady-us" && i + 1 < argc) bgSteadyUs = std::atoi(argv[++i]);
    else if (a == "--bg-burst-period-ms" && i + 1 < argc) bgBurstPeriodMs = std::atoi(argv[++i]);
    else if (a == "--bg-burst-count" && i + 1 < argc) bgBurstCount = std::atoi(argv[++i]);
    else if (a == "--no-bg") enableBg = false;
    else if (a == "--log" && i + 1 < argc) logPath = argv[++i];
  }
  if (manifest.empty()) {
    std::fprintf(stderr, "usage: ee_timed_central_net --manifest <json> [--route ...]\n");
    return 1;
  }

  const auto route = (routeStr == "directLinkRoute")
                         ? de4sdv::ee_timed_bench::RouteKind::kDirectLinkRoute
                         : de4sdv::ee_timed_bench::RouteKind::kZoneControllerRoute;
  const auto shaping =
      (shapingStr == "unshapedBaseline")
          ? de4sdv::ee_timed_bench::TimedShapingMode::kUnshapedBaseline
          : de4sdv::ee_timed_bench::TimedShapingMode::kShapedStrictPriority;

  std::FILE* log = logPath.empty() ? stdout : std::fopen(logPath.c_str(), "w");
  if (log == nullptr) return 2;
  if (log != stdout) {
    (void)std::setvbuf(log, nullptr, _IOFBF, 262144);
  }

  de4sdv::ee_timed_bench::LinuxTimedCentralNetworkHAL hal(
      localIp, static_cast<std::uint16_t>(cmdBindPort),
      static_cast<std::uint16_t>(idBindPort),
      actZoneIp, static_cast<std::uint16_t>(actZoneCmdPort),
      static_cast<std::uint16_t>(actZoneIdPort),
      static_cast<std::uint16_t>(actZoneClockPort),
      otherZoneIp, static_cast<std::uint16_t>(otherZoneIdPort),
      static_cast<std::uint16_t>(otherZoneClockPort),
      static_cast<std::uint16_t>(otherZoneBgPort), directCan);
  if (!hal.ok()) {
    std::fprintf(stderr, "ee_timed_central_net: failed to initialize LinuxTimedCentralNetworkHAL\n");
    return 3;
  }

  // Phase 8 startup node-identity readback across ALL THREE remote nodes BEFORE
  // taking the first driving command (REQ-EE-023).
  de4sdv::ee_timed_bench::EETimedNetworkIdentityRecorderService idRecorder(
      route, shaping, runNonce, commitSha);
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
    std::fprintf(stderr,
                 "ee_timed_central_net: startup identity timed out (act_zone=%d other_zone=%d act_ecu=%d)\n",
                 idRecorder.ActuationZoneResponded() ? 1 : 0,
                 idRecorder.OtherZoneResponded() ? 1 : 0,
                 idRecorder.ActuationEcuResponded() ? 1 : 0);
    return 4;
  }
  const auto& ready = idRecorder.IdentityReady();
  const std::int64_t identityReadyMonoNs = MonotonicNs();
  std::fprintf(log,
               "{\"event\":\"central.identity_ready\",\"mono_ns\":%lld,\"route\":\"%s\","
               "\"shaping\":\"%s\",\"nonce\":%u,\"commit\":\"%s\","
               "\"actuation_zone_build\":\"%s\",\"actuation_zone_config\":\"%s\","
               "\"other_zone_build\":\"%s\",\"other_zone_config\":\"%s\","
               "\"actuation_build\":\"%s\",\"actuation_config\":\"%s\"}\n",
               static_cast<long long>(identityReadyMonoNs),
               de4sdv::ee_timed_bench::RouteKindName(ready.activeRoute),
               de4sdv::ee_timed_bench::TimedShapingModeName(ready.shapingMode),
               ready.runNonce, ready.commitSha.c_str(),
               ready.actuationZoneBuildHex.c_str(), ready.actuationZoneConfigHex.c_str(),
               ready.otherZoneBuildHex.c_str(), ready.otherZoneConfigHex.c_str(),
               ready.actuationBuildHex.c_str(), ready.actuationConfigHex.c_str());
  std::fflush(log);

  de4sdv::ee_timed_bench::EETimedNetworkGatewayService gateway(route);
  gateway.SetIdentityReady(ready);
  de4sdv::ee_timed_bench::EETimedCentralClockSyncService clockSync(route);
  de4sdv::ee_timed_bench::EETimedBackgroundTrafficService bgTraffic(
      static_cast<std::size_t>(bgBytes));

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

  TimedGatewayRuntimeState state{&gateway, &hal, log, 0, false, 0, 0.0};
  const std::int64_t syncPeriodNs = (syncRateHz > 0) ? (1000000000LL / syncRateHz) : 125000000LL;
  const std::int64_t steadyPeriodNs = static_cast<std::int64_t>(bgSteadyUs) * 1000LL;
  const std::int64_t burstPeriodNs = static_cast<std::int64_t>(bgBurstPeriodMs) * 1000000LL;
  bool pacingInitialized = false;
  std::int64_t nextSyncNs = 0;
  std::int64_t nextSteadyNs = 0;
  std::int64_t nextBurstNs = 0;

  while (!g_stop.load() && std::chrono::steady_clock::now() < deadline &&
         (expectCount <= 0 || state.received < expectCount)) {
    const auto res = proxy.driving_command.GetNewSamples(
        [&state](score::mw::com::SamplePtr<de4sdv::ee_bench::DrivingCommandEventPayload> s) {
          state.OnSample(*s);
        },
        8);
    if (!res.has_value()) return 9;

    // Gate both clock synchronization and competing background load strictly
    // on state.hasEpoch so pre-run warmup never emits simNowNs=0 sync frames
    // or accumulates back-to-back catch-up bursts on seq=1 (R1, R2).
    if (state.hasEpoch) {
      const std::int64_t nowNs = MonotonicNs();
      if (!pacingInitialized) {
        pacingInitialized = true;
        const std::int64_t initSimNs = static_cast<std::int64_t>(state.epochSimTimeS * 1e9);
        (void)clockSync.EmitSyncRound(state.epochMonoNs, initSimNs, hal);
        nextSyncNs = state.epochMonoNs + syncPeriodNs;
        nextSteadyNs = state.epochMonoNs;
        nextBurstNs = state.epochMonoNs + burstPeriodNs;
      }

      if (nowNs >= nextSyncNs) {
        const double simNowS =
            state.epochSimTimeS + static_cast<double>(nowNs - state.epochMonoNs) * 1e-9;
        const std::int64_t simNowNs = static_cast<std::int64_t>(simNowS * 1e9);
        (void)clockSync.EmitSyncRound(nowNs, simNowNs, hal);
        nextSyncNs += syncPeriodNs;
      }

      if (enableBg) {
        if (nowNs >= nextSteadyNs) {
          (void)bgTraffic.EmitBackgroundFrame(
              de4sdv::ee_timed_bench::kBackgroundKindSteady, nowNs, hal);
          nextSteadyNs += steadyPeriodNs;
        }
        if (nowNs >= nextBurstNs) {
          for (int b = 0; b < bgBurstCount; ++b) {
            (void)bgTraffic.EmitBackgroundFrame(
                de4sdv::ee_timed_bench::kBackgroundKindBurst, MonotonicNs(), hal);
          }
          nextBurstNs += burstPeriodNs;
        }
      }
    }

    std::this_thread::sleep_for(std::chrono::microseconds(250));
  }

  std::fprintf(log,
               "{\"event\":\"central.done\",\"received\":%d,\"forwarded\":%llu,"
               "\"eth_sync_rounds\":%llu,\"direct_can_sync_rounds\":%llu,"
               "\"bg_offered_frames\":%llu,\"bg_offered_bytes\":%llu}\n",
               state.received, static_cast<unsigned long long>(gateway.ForwardedCount()),
               static_cast<unsigned long long>(clockSync.EthernetSyncRoundsSent()),
               static_cast<unsigned long long>(clockSync.DirectCanSyncRoundsSent()),
               static_cast<unsigned long long>(bgTraffic.OfferedFrames()),
               static_cast<unsigned long long>(bgTraffic.OfferedBytes()));
  std::fflush(log);
  if (log != stdout) std::fclose(log);
  return (expectCount > 0 && state.received < expectCount) ? 10 : 0;
}
