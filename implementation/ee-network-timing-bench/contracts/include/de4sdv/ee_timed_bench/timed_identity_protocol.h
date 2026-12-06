// DE4SDV timed virtual E/E bench (INC-EE-002): startup timed network identity
// readback contract across all three remote compute nodes (REQ-EE-023).
//
// Before EETimedNetworkGatewayService takes a run's first driving command from
// Eclipse S-CORE, EETimedNetworkIdentityRecorderService collects startup
// identity frames over the vehicle network from:
//   - eeTimedActuationZoneController (Ethernet backbone, busId = 1, CAN ID 0x702)
//   - eeTimedOtherZoneController     (Ethernet backbone, busId = 2, CAN ID 0x704)
//   - eeTimedActuationECU            (active route CAN FD, CAN ID 0x703)
// Only after all three reply matching runNonce, activeRoute, and shapingMode
// does EETimedNetworkIdentityRecorderService release EETimedSwIdentityReady.
#pragma once

#include <cstdint>
#include <cstring>
#include <string>

#include "de4sdv/ee_bench/driving_command.h"
#include "de4sdv/ee_bench/identity_protocol.h"
#include "de4sdv/ee_bench/ieee1722_acf_can.h"

namespace de4sdv::ee_timed_bench {

using de4sdv::ee_bench::CanFdFrame24;
using de4sdv::ee_bench::RouteKind;
using de4sdv::ee_bench::RouteKindName;

// IEEE 1722 ACF_CAN bus IDs distinguishing the two zone controllers on the
// shared Ethernet backbone.
inline constexpr std::uint8_t kActuationZoneBusId = de4sdv::ee_bench::kActuationZoneBusId;  // 1
inline constexpr std::uint8_t kOtherZoneBusId = 2u;

// Startup identity CAN IDs (extends INC-EE-001 0x701..0x703 with 0x704 for other zone).
inline constexpr std::uint32_t kTimedIdentityQueryCanId =
    de4sdv::ee_bench::kIdentityQueryCanId;  // 0x701
inline constexpr std::uint32_t kTimedIdentityResponseActuationZoneCanId =
    de4sdv::ee_bench::kIdentityResponseZoneCanId;  // 0x702
inline constexpr std::uint32_t kTimedIdentityResponseActuationEcuCanId =
    de4sdv::ee_bench::kIdentityResponseActuationCanId;  // 0x703
inline constexpr std::uint32_t kTimedIdentityResponseOtherZoneCanId = 0x704u;

enum class TimedNodeRole : std::uint8_t {
  kCentralComputer = 1,
  kActuationZoneController = 2,
  kActuationEcu = 3,
  kOtherZoneController = 4,
};

enum class TimedShapingMode : std::uint8_t {
  kShapedStrictPriority = 1,
  kUnshapedBaseline = 2,
};

inline const char* TimedShapingModeName(TimedShapingMode mode) {
  switch (mode) {
    case TimedShapingMode::kShapedStrictPriority: return "shapedStrictPriority";
    case TimedShapingMode::kUnshapedBaseline: return "unshapedBaseline";
  }
  return "unknown";
}

inline constexpr std::uint8_t kTimedIdentityFrameQuery = 1u;
inline constexpr std::uint8_t kTimedIdentityFrameResponse = 2u;

// 24-byte CAN FD startup timed network identity frame payload:
//   [0]      kind: 1 = query, 2 = response
//   [1]      nodeRole (TimedNodeRole: 1..4)
//   [2]      routeKind (RouteKind: 1..2)
//   [3]      shapingMode (TimedShapingMode: 1..2)
//   [4..7]   runNonce (uint32 LE)
//   [8..15]  buildIdPrefix (first 8 bytes of binary/commit SHA-256)
//   [16..23] configDigestPrefix (first 8 bytes of node config SHA-256)
struct TimedStartupIdentityFrame {
  std::uint8_t kind = 0;
  TimedNodeRole nodeRole = TimedNodeRole::kCentralComputer;
  RouteKind routeKind = RouteKind::kZoneControllerRoute;
  TimedShapingMode shapingMode = TimedShapingMode::kShapedStrictPriority;
  std::uint32_t runNonce = 0;
  std::uint8_t buildIdPrefix[8]{};
  std::uint8_t configDigestPrefix[8]{};
};

inline CanFdFrame24 EncodeTimedStartupIdentityFrame(std::uint32_t canId,
                                                    const TimedStartupIdentityFrame& msg) {
  CanFdFrame24 frame{};
  frame.canId = canId;
  frame.flags = 0x05u;
  frame.payload[0] = msg.kind;
  frame.payload[1] = static_cast<std::uint8_t>(msg.nodeRole);
  frame.payload[2] = static_cast<std::uint8_t>(msg.routeKind);
  frame.payload[3] = static_cast<std::uint8_t>(msg.shapingMode);
  de4sdv::ee_bench::detail::PutLe32(frame.payload + 4, msg.runNonce);
  std::memcpy(frame.payload + 8, msg.buildIdPrefix, 8);
  std::memcpy(frame.payload + 16, msg.configDigestPrefix, 8);
  return frame;
}

inline bool DecodeTimedStartupIdentityFrame(const CanFdFrame24& frame,
                                            TimedStartupIdentityFrame* out) {
  if (out == nullptr) return false;
  if (frame.payload[0] != kTimedIdentityFrameQuery &&
      frame.payload[0] != kTimedIdentityFrameResponse) {
    return false;
  }
  if (frame.payload[1] < 1u || frame.payload[1] > 4u) return false;
  if (frame.payload[2] < 1u || frame.payload[2] > 2u) return false;
  if (frame.payload[3] < 1u || frame.payload[3] > 2u) return false;

  out->kind = frame.payload[0];
  out->nodeRole = static_cast<TimedNodeRole>(frame.payload[1]);
  out->routeKind = static_cast<RouteKind>(frame.payload[2]);
  out->shapingMode = static_cast<TimedShapingMode>(frame.payload[3]);
  out->runNonce = de4sdv::ee_bench::detail::GetLe32(frame.payload + 4);
  std::memcpy(out->buildIdPrefix, frame.payload + 8, 8);
  std::memcpy(out->configDigestPrefix, frame.payload + 16, 8);
  return true;
}

// Phase 8 EETimedSwIdentityReady: released by
// EETimedNetworkIdentityRecorderService once all three remote compute nodes
// answer startup identity readback before the first command of the run.
struct EETimedSwIdentityReady {
  bool ready = false;
  RouteKind activeRoute = RouteKind::kZoneControllerRoute;
  TimedShapingMode shapingMode = TimedShapingMode::kShapedStrictPriority;
  std::uint32_t runNonce = 0;
  std::string commitSha;
  std::string actuationZoneBuildHex;
  std::string actuationZoneConfigHex;
  std::string otherZoneBuildHex;
  std::string otherZoneConfigHex;
  std::string actuationBuildHex;
  std::string actuationConfigHex;
};

}  // namespace de4sdv::ee_timed_bench
