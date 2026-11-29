// DE4SDV E/E architecture bench (INC-EE-001): startup node-identity readback
// contract (REQ-EE-010, owner decision of 2026-11-29).
//
// Before the central computer takes the first driving command of a run,
// EENetworkIdentityRecorderService reads startup identity frames over the
// vehicle network from the actuation zone controller and the actuation ECU.
// Only after both respond with valid digests matching the run's nonce does
// EENetworkIdentityRecorderService emit EESwIdentityReady to unlock
// EENetworkGatewayService.
#pragma once

#include <cstdint>
#include <cstring>
#include <string>

#include "de4sdv/ee_bench/driving_command.h"

namespace de4sdv::ee_bench {

enum class NodeRole : std::uint8_t {
  kCentralComputer = 1,
  kActuationZoneController = 2,
  kActuationEcu = 3,
};

enum class RouteKind : std::uint8_t {
  kZoneControllerRoute = 1,
  kDirectLinkRoute = 2,
};

inline const char* RouteKindName(RouteKind route) {
  switch (route) {
    case RouteKind::kZoneControllerRoute: return "zoneControllerRoute";
    case RouteKind::kDirectLinkRoute: return "directLinkRoute";
  }
  return "unknown";
}

// 24-byte CAN FD startup identity frame payload:
//   [0]     kind: 1 = query, 2 = response
//   [1]     nodeRole (NodeRole)
//   [2]     routeKind (RouteKind)
//   [3]     reserved (0)
//   [4..7]  runNonce (uint32 LE)
//   [8..15] buildIdPrefix (first 8 bytes of binary/commit SHA-256)
//   [16..23] configDigestPrefix (first 8 bytes of node config SHA-256)
struct StartupIdentityFrame {
  std::uint8_t kind = 0;  // 1 = query, 2 = response
  NodeRole nodeRole = NodeRole::kCentralComputer;
  RouteKind routeKind = RouteKind::kZoneControllerRoute;
  std::uint32_t runNonce = 0;
  std::uint8_t buildIdPrefix[8]{};
  std::uint8_t configDigestPrefix[8]{};
};

inline constexpr std::uint8_t kIdentityFrameQuery = 1u;
inline constexpr std::uint8_t kIdentityFrameResponse = 2u;

inline CanFdFrame24 EncodeStartupIdentityFrame(std::uint32_t canId,
                                               const StartupIdentityFrame& msg) {
  CanFdFrame24 frame{};
  frame.canId = canId;
  frame.flags = 0x05u;
  frame.payload[0] = msg.kind;
  frame.payload[1] = static_cast<std::uint8_t>(msg.nodeRole);
  frame.payload[2] = static_cast<std::uint8_t>(msg.routeKind);
  frame.payload[3] = 0u;
  detail::PutLe32(frame.payload + 4, msg.runNonce);
  std::memcpy(frame.payload + 8, msg.buildIdPrefix, 8);
  std::memcpy(frame.payload + 16, msg.configDigestPrefix, 8);
  return frame;
}

inline bool DecodeStartupIdentityFrame(const CanFdFrame24& frame,
                                       StartupIdentityFrame* out) {
  if (out == nullptr) return false;
  if (frame.payload[0] != kIdentityFrameQuery &&
      frame.payload[0] != kIdentityFrameResponse) {
    return false;
  }
  if (frame.payload[1] < 1u || frame.payload[1] > 3u) return false;
  if (frame.payload[2] < 1u || frame.payload[2] > 2u) return false;
  if (frame.payload[3] != 0u) return false;

  out->kind = frame.payload[0];
  out->nodeRole = static_cast<NodeRole>(frame.payload[1]);
  out->routeKind = static_cast<RouteKind>(frame.payload[2]);
  out->runNonce = detail::GetLe32(frame.payload + 4);
  std::memcpy(out->buildIdPrefix, frame.payload + 8, 8);
  std::memcpy(out->configDigestPrefix, frame.payload + 16, 8);
  return true;
}

// EESwIdentityReady (Phase 8 software realization): emitted by
// EENetworkIdentityRecorderService once startup identity readback succeeds.
struct EESwIdentityReady {
  bool ready = false;
  RouteKind activeRoute = RouteKind::kZoneControllerRoute;
  std::uint32_t runNonce = 0;
  std::string commitSha;
  std::string zoneBuildHex;
  std::string zoneConfigHex;
  std::string actuationBuildHex;
  std::string actuationConfigHex;
};

}  // namespace de4sdv::ee_bench
