// DE4SDV E/E architecture bench (INC-EE-001): central computer network-side
// software cores (EENetworkIdentityRecorderService + EENetworkGatewayService).
#pragma once

#include <cstdint>
#include <string>

#include "de4sdv/ee_bench/driving_command.h"
#include "de4sdv/ee_bench/identity_protocol.h"
#include "de4sdv/ee_bench/node_hals.h"

namespace de4sdv::ee_bench {

struct CentralForwardResult {
  bool forwarded = false;
  bool blockedNotReady = false;
  RouteKind route = RouteKind::kZoneControllerRoute;
  std::uint32_t sequenceCount = 0;
};

// Phase 8 EENetworkIdentityRecorderService: performs startup node-identity
// readback over the vehicle network before any driving command is taken
// (REQ-EE-010, owner decision of 2026-11-29).
class EENetworkIdentityRecorderService {
 public:
  EENetworkIdentityRecorderService(RouteKind activeRoute,
                                   std::uint32_t runNonce,
                                   std::string commitSha);

  bool SendStartupQueries(EECentralNetworkHAL& hal);
  bool PollStartupResponses(EECentralNetworkHAL& hal);

  const EESwIdentityReady& IdentityReady() const { return ready_; }
  bool ZoneResponded() const { return zone_responded_; }
  bool ActuationResponded() const { return actuation_responded_; }

 private:
  static std::string BytesToHex(const std::uint8_t* data, std::size_t len);

  RouteKind active_route_;
  std::uint32_t run_nonce_;
  std::uint8_t ieee1722_seq_ = 0;
  bool zone_responded_ = false;
  bool actuation_responded_ = false;
  EESwIdentityReady ready_{};
};

// Phase 8 EENetworkGatewayService: takes DrivingCommandEventPayload from the
// Eclipse S-CORE path once EESwIdentityReady holds and forwards the verbatim
// 24-byte CAN FD frame ONLY over the active route (REQ-EE-002, REQ-EE-003,
// REQ-EE-004, REQ-EE-007).
class EENetworkGatewayService {
 public:
  explicit EENetworkGatewayService(RouteKind activeRoute);

  void SetIdentityReady(const EESwIdentityReady& ready) { identity_ready_ = ready; }
  bool IsIdentityReady() const { return identity_ready_.ready; }

  CentralForwardResult ForwardDrivingCommand(const DrivingCommandEventPayload& cmd,
                                             EECentralNetworkHAL& hal);

  std::uint64_t ForwardedCount() const { return forwarded_count_; }
  std::uint64_t BlockedBeforeReadyCount() const { return blocked_before_ready_; }

 private:
  RouteKind active_route_;
  EESwIdentityReady identity_ready_{};
  std::uint8_t ieee1722_seq_ = 0;
  std::uint64_t forwarded_count_ = 0;
  std::uint64_t blocked_before_ready_ = 0;
};

}  // namespace de4sdv::ee_bench
