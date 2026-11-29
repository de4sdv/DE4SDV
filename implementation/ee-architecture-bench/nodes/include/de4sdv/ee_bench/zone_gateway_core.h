// DE4SDV E/E architecture bench (INC-EE-001): actuation zone controller
// firmware core (EEZoneGatewayFirmware).
#pragma once

#include <array>
#include <cstdint>

#include "de4sdv/ee_bench/driving_command.h"
#include "de4sdv/ee_bench/identity_protocol.h"
#include "de4sdv/ee_bench/node_hals.h"

namespace de4sdv::ee_bench {

// Phase 8 EEZoneGatewayFirmware: unwraps IEEE 1722 ACF_CAN packets destined
// for busId == kActuationZoneBusId and emits the verbatim 24-byte CAN FD frame
// onto the actuation zone CAN FD bus without recomputing any detection part
// (REQ-EE-004, REQ-EE-007). Also answers startup identity queries and relays
// actuation-ECU identity responses back to the central computer (REQ-EE-010).
class EEZoneGatewayFirmware {
 public:
  EEZoneGatewayFirmware(std::array<std::uint8_t, 8> buildIdPrefix,
                        std::array<std::uint8_t, 8> configDigestPrefix);

  int Step(EEZoneNetworkHAL& hal);

  std::uint64_t ForwardedCommands() const { return forwarded_commands_; }
  std::uint64_t IdentityQueriesAnswered() const { return identity_queries_answered_; }
  std::uint64_t RelayedActuationIdentities() const { return relayed_actuation_identities_; }
  std::uint64_t IgnoredPackets() const { return ignored_packets_; }

 private:
  std::array<std::uint8_t, 8> build_id_prefix_;
  std::array<std::uint8_t, 8> config_digest_prefix_;
  std::uint8_t ieee1722_seq_ = 0;
  std::uint64_t forwarded_commands_ = 0;
  std::uint64_t identity_queries_answered_ = 0;
  std::uint64_t relayed_actuation_identities_ = 0;
  std::uint64_t ignored_packets_ = 0;
};

}  // namespace de4sdv::ee_bench
