// DE4SDV timed virtual E/E bench (INC-EE-002): Phase 8 central computer
// network-side software cores on eeTimedCentralComputer:
//   - EETimedNetworkIdentityRecorderService (REQ-EE-023)
//   - EETimedNetworkGatewayService          (REQ-EE-012, REQ-EE-013, REQ-EE-014, REQ-EE-020)
//   - EETimedBackgroundTrafficService       (REQ-EE-013, REQ-EE-015)
//   - EETimedCentralClockSyncService        (REQ-EE-011, REQ-EE-018)
#pragma once

#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

#include "de4sdv/ee_bench/driving_command.h"
#include "de4sdv/ee_timed_bench/clock_sync_protocol.h"
#include "de4sdv/ee_timed_bench/timed_identity_protocol.h"
#include "de4sdv/ee_timed_bench/timed_node_hals.h"

namespace de4sdv::ee_timed_bench {

struct TimedCentralForwardResult {
  bool forwarded = false;
  bool blockedNotReady = false;
  RouteKind route = RouteKind::kZoneControllerRoute;
  std::uint8_t vlanPcpUsed = kVlanHighPriorityPcp;
  std::uint32_t sequenceCount = 0;
};

// Phase 8 EETimedNetworkIdentityRecorderService: collects startup identity
// frames from all three remote compute nodes before releasing
// EETimedSwIdentityReady to EETimedNetworkGatewayService (REQ-EE-023).
class EETimedNetworkIdentityRecorderService {
 public:
  EETimedNetworkIdentityRecorderService(RouteKind activeRoute,
                                        TimedShapingMode shapingMode,
                                        std::uint32_t runNonce,
                                        std::string commitSha);

  bool SendStartupQueries(EETimedCentralNetworkHAL& hal);
  bool PollStartupResponses(EETimedCentralNetworkHAL& hal);

  const EETimedSwIdentityReady& IdentityReady() const { return ready_; }
  bool ActuationZoneResponded() const { return actuation_zone_responded_; }
  bool OtherZoneResponded() const { return other_zone_responded_; }
  bool ActuationEcuResponded() const { return actuation_ecu_responded_; }

 private:
  static std::string BytesToHex(const std::uint8_t* data, std::size_t len);

  RouteKind active_route_;
  TimedShapingMode shaping_mode_;
  std::uint32_t run_nonce_;
  std::uint8_t ieee1722_seq_ = 0;
  bool actuation_zone_responded_ = false;
  bool other_zone_responded_ = false;
  bool actuation_ecu_responded_ = false;
  EETimedSwIdentityReady ready_{};
};

// Phase 8 EETimedNetworkGatewayService: takes DrivingCommandEventPayload from
// Eclipse S-CORE only after EETimedSwIdentityReady holds, serializes the 24
// bytes verbatim without recomputing issueTime, sequenceCount, or checkValue
// (REQ-EE-020), and sends ONLY over the active route (PCP 6 on zone route,
// CAN FD on direct route).
class EETimedNetworkGatewayService {
 public:
  explicit EETimedNetworkGatewayService(RouteKind activeRoute);

  void SetIdentityReady(const EETimedSwIdentityReady& ready) { identity_ready_ = ready; }
  bool IsIdentityReady() const { return identity_ready_.ready; }

  TimedCentralForwardResult ForwardDrivingCommand(const DrivingCommandEventPayload& cmd,
                                                  EETimedCentralNetworkHAL& hal);

  std::uint64_t ForwardedCount() const { return forwarded_count_; }
  std::uint64_t BlockedBeforeReadyCount() const { return blocked_before_ready_; }

 private:
  RouteKind active_route_;
  EETimedSwIdentityReady identity_ready_{};
  std::uint8_t ieee1722_seq_ = 0;
  std::uint64_t forwarded_count_ = 0;
  std::uint64_t blocked_before_ready_ = 0;
};

// Phase 8 EETimedBackgroundTrafficService: emits deterministic 1400-byte
// competing background Ethernet frames with VLAN PCP 0 toward
// eeTimedOtherZoneController, accounting offered frames and bytes (REQ-EE-015).
class EETimedBackgroundTrafficService {
 public:
  explicit EETimedBackgroundTrafficService(
      std::size_t frameBytes = kDefaultBackgroundFrameBytes);

  bool EmitBackgroundFrame(std::uint8_t kind,
                           std::int64_t txMonotonicNs,
                           EETimedCentralNetworkHAL& hal);

  std::uint64_t OfferedFrames() const { return offered_frames_; }
  std::uint64_t OfferedBytes() const { return offered_bytes_; }
  std::uint32_t LastSequenceId() const { return next_seq_; }

 private:
  std::size_t frame_bytes_;
  std::uint32_t next_seq_ = 0;
  std::uint64_t offered_frames_ = 0;
  std::uint64_t offered_bytes_ = 0;
  std::vector<std::uint8_t> scratch_;
};

// Phase 8 EETimedCentralClockSyncService: IEEE 802.1AS grandmaster on the
// Ethernet backbone (always active for both zone controllers) and direct
// CanTSyn master on canfd_direct when directLinkRoute is active (REQ-EE-018).
class EETimedCentralClockSyncService {
 public:
  explicit EETimedCentralClockSyncService(RouteKind activeRoute);

  bool EmitSyncRound(std::int64_t masterMonotonicNs,
                     std::int64_t masterSimTimeNs,
                     EETimedCentralNetworkHAL& hal);

  std::uint16_t SyncSequenceId() const { return sync_seq_; }
  std::uint64_t EthernetSyncRoundsSent() const { return eth_rounds_sent_; }
  std::uint64_t DirectCanSyncRoundsSent() const { return can_rounds_sent_; }

 private:
  RouteKind active_route_;
  std::uint16_t sync_seq_ = 0;
  std::uint64_t eth_rounds_sent_ = 0;
  std::uint64_t can_rounds_sent_ = 0;
};

}  // namespace de4sdv::ee_timed_bench
