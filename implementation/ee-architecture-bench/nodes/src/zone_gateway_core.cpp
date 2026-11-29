#include "de4sdv/ee_bench/zone_gateway_core.h"

#include <cstring>

namespace de4sdv::ee_bench {

EEZoneGatewayFirmware::EEZoneGatewayFirmware(
    std::array<std::uint8_t, 8> buildIdPrefix,
    std::array<std::uint8_t, 8> configDigestPrefix)
    : build_id_prefix_(buildIdPrefix), config_digest_prefix_(configDigestPrefix) {}

int EEZoneGatewayFirmware::Step(EEZoneNetworkHAL& hal) {
  int processed = 0;

  Ieee1722AcfCanPacket pkt{};
  while (hal.PollBackboneIeee1722(&pkt)) {
    ++processed;
    if (pkt.busId != kActuationZoneBusId) {
      ++ignored_packets_;
      continue;
    }

    if (pkt.frame.canId == kIdentityQueryCanId) {
      StartupIdentityFrame query{};
      if (DecodeStartupIdentityFrame(pkt.frame, &query) &&
          query.kind == kIdentityFrameQuery) {
        StartupIdentityFrame resp{};
        resp.kind = kIdentityFrameResponse;
        resp.nodeRole = NodeRole::kActuationZoneController;
        resp.routeKind = query.routeKind;
        resp.runNonce = query.runNonce;
        std::memcpy(resp.buildIdPrefix, build_id_prefix_.data(), 8);
        std::memcpy(resp.configDigestPrefix, config_digest_prefix_.data(), 8);

        Ieee1722AcfCanPacket reply{};
        reply.sequenceNum = ++ieee1722_seq_;
        reply.busId = kActuationZoneBusId;
        reply.frame = EncodeStartupIdentityFrame(kIdentityResponseZoneCanId, resp);
        if (hal.SendBackboneIeee1722(reply)) {
          ++identity_queries_answered_;
        }
        if (query.routeKind == RouteKind::kZoneControllerRoute) {
          // Relay startup query onto actuation-zone CAN FD bus.
          (void)hal.SendZoneCanFd(pkt.frame);
        }
      } else {
        ++ignored_packets_;
      }
      continue;
    }

    if (pkt.frame.canId == kDrivingCommandCanId) {
      // Forward the 24-byte CAN FD frame completely unchanged (REQ-EE-007).
      if (hal.SendZoneCanFd(pkt.frame)) {
        ++forwarded_commands_;
      }
      continue;
    }

    ++ignored_packets_;
  }

  CanFdFrame24 zoneFrame{};
  while (hal.PollZoneCanFd(&zoneFrame)) {
    ++processed;
    if (zoneFrame.canId == kIdentityResponseActuationCanId) {
      Ieee1722AcfCanPacket relay{};
      relay.sequenceNum = ++ieee1722_seq_;
      relay.busId = kActuationZoneBusId;
      relay.frame = zoneFrame;
      if (hal.SendBackboneIeee1722(relay)) {
        ++relayed_actuation_identities_;
      }
    } else {
      ++ignored_packets_;
    }
  }

  return processed;
}

}  // namespace de4sdv::ee_bench
