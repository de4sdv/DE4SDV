// DE4SDV timed virtual E/E bench (INC-EE-002): Phase 8 zone-controller
// firmware cores for BOTH zone controllers:
//   On eeTimedActuationZoneController:
//     - EETimedActuationZoneClockSyncFirmware
//     - EETimedActuationZoneGatewayFirmware
//   On eeTimedOtherZoneController:
//     - EETimedOtherZoneClockSyncFirmware
//     - EETimedOtherZoneBackgroundFirmware
#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

#include "de4sdv/ee_timed_bench/clock_sync_protocol.h"
#include "de4sdv/ee_timed_bench/timed_identity_protocol.h"
#include "de4sdv/ee_timed_bench/timed_node_hals.h"

namespace de4sdv::ee_timed_bench {

// Phase 8 EETimedActuationZoneClockSyncFirmware: disciplines local node clock
// from IEEE 802.1AS Sync/Follow-Up packets and bridges CanTSyn Sync/Follow-Up
// frames onto eeTimedActuationZoneCANFDBus (REQ-EE-011, REQ-EE-018).
class EETimedActuationZoneClockSyncFirmware {
 public:
  explicit EETimedActuationZoneClockSyncFirmware(double crystalDriftPpm = 250.0,
                                                 double initialSimTimeS = 0.0,
                                                 double initialHostMonoS = 0.0);

  bool OnEthernetSyncPacket(const EthernetClockSyncPacket& pkt,
                            double rxHostMonoS,
                            EETimedActuationZoneHAL& hal,
                            bool emitCanTSyn);

  double LocalSimTimeS(double hostMonoS) const { return servo_.LocalSimTimeS(hostMonoS); }
  double OffsetMs(double hostMonoS, double masterSimTimeS) const {
    return servo_.OffsetMs(hostMonoS, masterSimTimeS);
  }
  std::uint64_t EthernetSyncApplied() const { return servo_.SyncUpdatesApplied(); }
  std::uint64_t CanTSynRoundsBridged() const { return cantsyn_bridged_; }

 private:
  SoftwareClockServo servo_;
  bool has_pending_sync_ = false;
  std::uint16_t pending_seq_ = 0;
  double pending_rx_mono_s_ = 0.0;
  std::uint16_t can_seq_ = 0;
  std::uint64_t cantsyn_bridged_ = 0;
};

// Phase 8 EETimedActuationZoneGatewayFirmware: unwraps high-priority IEEE 1722
// ACF_CAN driving commands (busId == 1) and emits the verbatim 24-byte CAN FD
// frame onto canfd_zone without recomputing detection parts (REQ-EE-020).
// Answers startup identity queries, relays actuation-ECU identity responses,
// and actively monitors unexpected background frames (REQ-EE-013).
class EETimedActuationZoneGatewayFirmware {
 public:
  EETimedActuationZoneGatewayFirmware(std::array<std::uint8_t, 8> buildIdPrefix,
                                      std::array<std::uint8_t, 8> configDigestPrefix,
                                      RouteKind activeRoute,
                                      TimedShapingMode shapingMode,
                                      double crystalDriftPpm = 250.0,
                                      double initialSimTimeS = 0.0,
                                      double initialHostMonoS = 0.0);

  int Step(EETimedActuationZoneHAL& hal, double hostMonoS);

  const EETimedActuationZoneClockSyncFirmware& ClockSync() const { return clock_sync_; }
  std::uint64_t ForwardedCommands() const { return forwarded_commands_; }
  std::uint64_t IdentityQueriesAnswered() const { return identity_queries_answered_; }
  std::uint64_t RelayedActuationIdentities() const { return relayed_actuation_identities_; }
  std::uint64_t UnexpectedBackgroundSeen() const { return unexpected_background_seen_; }
  std::uint64_t IgnoredPackets() const { return ignored_packets_; }

 private:
  std::array<std::uint8_t, 8> build_id_prefix_;
  std::array<std::uint8_t, 8> config_digest_prefix_;
  RouteKind active_route_;
  TimedShapingMode shaping_mode_;
  EETimedActuationZoneClockSyncFirmware clock_sync_;
  std::uint8_t ieee1722_seq_ = 0;
  std::uint64_t forwarded_commands_ = 0;
  std::uint64_t identity_queries_answered_ = 0;
  std::uint64_t relayed_actuation_identities_ = 0;
  std::uint64_t unexpected_background_seen_ = 0;
  std::uint64_t ignored_packets_ = 0;
};

// Phase 8 EETimedOtherZoneClockSyncFirmware: disciplines local node clock from
// IEEE 802.1AS Sync/Follow-Up packets on eeTimedOtherZoneController (REQ-EE-018).
class EETimedOtherZoneClockSyncFirmware {
 public:
  explicit EETimedOtherZoneClockSyncFirmware(double crystalDriftPpm = 250.0,
                                             double initialSimTimeS = 0.0,
                                             double initialHostMonoS = 0.0);

  bool OnEthernetSyncPacket(const EthernetClockSyncPacket& pkt, double rxHostMonoS);

  double LocalSimTimeS(double hostMonoS) const { return servo_.LocalSimTimeS(hostMonoS); }
  double OffsetMs(double hostMonoS, double masterSimTimeS) const {
    return servo_.OffsetMs(hostMonoS, masterSimTimeS);
  }
  std::uint64_t EthernetSyncApplied() const { return servo_.SyncUpdatesApplied(); }

 private:
  SoftwareClockServo servo_;
  bool has_pending_sync_ = false;
  std::uint16_t pending_seq_ = 0;
  double pending_rx_mono_s_ = 0.0;
};

// Phase 8 EETimedOtherZoneBackgroundFirmware: receives competing background
// Ethernet frames, forwards strictly to the non-actuation boundary sink,
// counts received bytes (REQ-EE-015), answers startup identity queries
// (REQ-EE-023), and actively monitors unexpected driving commands (REQ-EE-013).
class EETimedOtherZoneBackgroundFirmware {
 public:
  EETimedOtherZoneBackgroundFirmware(std::array<std::uint8_t, 8> buildIdPrefix,
                                     std::array<std::uint8_t, 8> configDigestPrefix,
                                     RouteKind activeRoute,
                                     TimedShapingMode shapingMode,
                                     double crystalDriftPpm = 250.0,
                                     double initialSimTimeS = 0.0,
                                     double initialHostMonoS = 0.0);

  int Step(EETimedOtherZoneHAL& hal, double hostMonoS);

  const EETimedOtherZoneClockSyncFirmware& ClockSync() const { return clock_sync_; }
  std::uint64_t ForwardedBackgroundFrames() const { return forwarded_bg_frames_; }
  std::uint64_t ForwardedBackgroundBytes() const { return forwarded_bg_bytes_; }
  std::uint64_t IdentityQueriesAnswered() const { return identity_queries_answered_; }
  std::uint64_t UnexpectedCommandsSeen() const { return unexpected_commands_seen_; }
  std::uint64_t IgnoredPackets() const { return ignored_packets_; }

 private:
  std::array<std::uint8_t, 8> build_id_prefix_;
  std::array<std::uint8_t, 8> config_digest_prefix_;
  RouteKind active_route_;
  TimedShapingMode shaping_mode_;
  EETimedOtherZoneClockSyncFirmware clock_sync_;
  std::uint8_t ieee1722_seq_ = 0;
  std::uint64_t forwarded_bg_frames_ = 0;
  std::uint64_t forwarded_bg_bytes_ = 0;
  std::uint64_t identity_queries_answered_ = 0;
  std::uint64_t unexpected_commands_seen_ = 0;
  std::uint64_t ignored_packets_ = 0;
};

}  // namespace de4sdv::ee_timed_bench
