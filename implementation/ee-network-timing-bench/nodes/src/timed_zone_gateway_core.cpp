#include "de4sdv/ee_timed_bench/timed_zone_gateway_core.h"

#include <cmath>
#include <cstring>

namespace de4sdv::ee_timed_bench {

// ─── eeTimedActuationZoneController ───

EETimedActuationZoneClockSyncFirmware::EETimedActuationZoneClockSyncFirmware(
    double crystalDriftPpm,
    double initialSimTimeS,
    double initialHostMonoS)
    : servo_(crystalDriftPpm, initialSimTimeS, initialHostMonoS) {}

bool EETimedActuationZoneClockSyncFirmware::OnEthernetSyncPacket(
    const EthernetClockSyncPacket& pkt,
    double rxHostMonoS,
    EETimedActuationZoneHAL& hal,
    bool emitCanTSyn) {
  if (pkt.msgType == kClockSyncMsgSync) {
    has_pending_sync_ = true;
    pending_seq_ = pkt.sequenceId;
    pending_rx_mono_s_ = rxHostMonoS;
    return true;
  }
  if (pkt.msgType == kClockSyncMsgFollowUp) {
    if (!has_pending_sync_ || pkt.sequenceId != pending_seq_) {
      return false;
    }
    has_pending_sync_ = false;
    const double masterSimTimeS = static_cast<double>(pkt.masterSimTimeNs) * 1e-9;
    const bool updated = servo_.OnSyncUpdate(pending_rx_mono_s_, masterSimTimeS, 0.0);
    if (updated && emitCanTSyn) {
      ++can_seq_;
      const std::int64_t bridgedSimNs =
          static_cast<std::int64_t>(std::llround(servo_.LocalSimTimeS(rxHostMonoS) * 1e9));

      CanTSynFrame canSync{};
      canSync.msgType = kClockSyncMsgSync;
      canSync.domainId = pkt.domainId;
      canSync.sequenceId = can_seq_;
      canSync.masterSimTimeNs = bridgedSimNs;
      canSync.propagationDelayNs = 0;

      CanTSynFrame canFollowUp = canSync;
      canFollowUp.msgType = kClockSyncMsgFollowUp;

      const bool sent =
          hal.SendZoneCanFd(EncodeCanTSynFrame(canSync)) &&
          hal.SendZoneCanFd(EncodeCanTSynFrame(canFollowUp));
      if (sent) ++cantsyn_bridged_;
    }
    return updated;
  }
  return false;
}

EETimedActuationZoneGatewayFirmware::EETimedActuationZoneGatewayFirmware(
    std::array<std::uint8_t, 8> buildIdPrefix,
    std::array<std::uint8_t, 8> configDigestPrefix,
    RouteKind activeRoute,
    TimedShapingMode shapingMode,
    double crystalDriftPpm,
    double initialSimTimeS,
    double initialHostMonoS)
    : build_id_prefix_(buildIdPrefix),
      config_digest_prefix_(configDigestPrefix),
      active_route_(activeRoute),
      shaping_mode_(shapingMode),
      clock_sync_(crystalDriftPpm, initialSimTimeS, initialHostMonoS) {}

int EETimedActuationZoneGatewayFirmware::Step(EETimedActuationZoneHAL& hal,
                                              double hostMonoS) {
  int processed = 0;

  EthernetClockSyncPacket syncPkt{};
  while (hal.PollBackboneClockSync(&syncPkt)) {
    ++processed;
    (void)clock_sync_.OnEthernetSyncPacket(
        syncPkt, hostMonoS, hal, active_route_ == RouteKind::kZoneControllerRoute);
  }

  std::uint32_t unexpectedBgSeq = 0;
  while (hal.PollBackboneUnexpectedBackground(&unexpectedBgSeq)) {
    ++processed;
    ++unexpected_background_seen_;
  }

  Ieee1722AcfCanPacket pkt{};
  while (hal.PollBackboneCommandPacket(&pkt)) {
    ++processed;
    if (pkt.busId != kActuationZoneBusId) {
      ++ignored_packets_;
      continue;
    }

    if (pkt.frame.canId == kTimedIdentityQueryCanId) {
      TimedStartupIdentityFrame query{};
      if (DecodeTimedStartupIdentityFrame(pkt.frame, &query) &&
          query.kind == kTimedIdentityFrameQuery) {
        TimedStartupIdentityFrame resp{};
        resp.kind = kTimedIdentityFrameResponse;
        resp.nodeRole = TimedNodeRole::kActuationZoneController;
        resp.routeKind = active_route_;
        resp.shapingMode = shaping_mode_;
        resp.runNonce = query.runNonce;
        std::memcpy(resp.buildIdPrefix, build_id_prefix_.data(), 8);
        std::memcpy(resp.configDigestPrefix, config_digest_prefix_.data(), 8);

        Ieee1722AcfCanPacket reply{};
        reply.sequenceNum = ++ieee1722_seq_;
        reply.busId = kActuationZoneBusId;
        reply.frame =
            EncodeTimedStartupIdentityFrame(kTimedIdentityResponseActuationZoneCanId, resp);
        if (hal.SendBackboneIdentityPacket(reply, kVlanHighPriorityPcp)) {
          ++identity_queries_answered_;
        }
        if (query.routeKind == RouteKind::kZoneControllerRoute &&
            active_route_ == RouteKind::kZoneControllerRoute) {
          (void)hal.SendZoneCanFd(pkt.frame);
        }
      } else {
        ++ignored_packets_;
      }
      continue;
    }

    if (pkt.frame.canId == kDrivingCommandCanId) {
      // Forward the 24-byte CAN FD driving command frame completely unchanged
      // without recomputing issueTime, sequenceCount, or checkValue (REQ-EE-020).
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
    if (zoneFrame.canId == kTimedIdentityResponseActuationEcuCanId) {
      Ieee1722AcfCanPacket relay{};
      relay.sequenceNum = ++ieee1722_seq_;
      relay.busId = kActuationZoneBusId;
      relay.frame = zoneFrame;
      if (hal.SendBackboneIdentityPacket(relay, kVlanHighPriorityPcp)) {
        ++relayed_actuation_identities_;
      }
    } else {
      ++ignored_packets_;
    }
  }

  return processed;
}

// ─── eeTimedOtherZoneController ───

EETimedOtherZoneClockSyncFirmware::EETimedOtherZoneClockSyncFirmware(
    double crystalDriftPpm,
    double initialSimTimeS,
    double initialHostMonoS)
    : servo_(crystalDriftPpm, initialSimTimeS, initialHostMonoS) {}

bool EETimedOtherZoneClockSyncFirmware::OnEthernetSyncPacket(
    const EthernetClockSyncPacket& pkt,
    double rxHostMonoS) {
  if (pkt.msgType == kClockSyncMsgSync) {
    has_pending_sync_ = true;
    pending_seq_ = pkt.sequenceId;
    pending_rx_mono_s_ = rxHostMonoS;
    return true;
  }
  if (pkt.msgType == kClockSyncMsgFollowUp) {
    if (!has_pending_sync_ || pkt.sequenceId != pending_seq_) {
      return false;
    }
    has_pending_sync_ = false;
    const double masterSimTimeS = static_cast<double>(pkt.masterSimTimeNs) * 1e-9;
    return servo_.OnSyncUpdate(pending_rx_mono_s_, masterSimTimeS, 0.0);
  }
  return false;
}

EETimedOtherZoneBackgroundFirmware::EETimedOtherZoneBackgroundFirmware(
    std::array<std::uint8_t, 8> buildIdPrefix,
    std::array<std::uint8_t, 8> configDigestPrefix,
    RouteKind activeRoute,
    TimedShapingMode shapingMode,
    double crystalDriftPpm,
    double initialSimTimeS,
    double initialHostMonoS)
    : build_id_prefix_(buildIdPrefix),
      config_digest_prefix_(configDigestPrefix),
      active_route_(activeRoute),
      shaping_mode_(shapingMode),
      clock_sync_(crystalDriftPpm, initialSimTimeS, initialHostMonoS) {}

int EETimedOtherZoneBackgroundFirmware::Step(EETimedOtherZoneHAL& hal, double hostMonoS) {
  int processed = 0;

  EthernetClockSyncPacket syncPkt{};
  while (hal.PollBackboneClockSync(&syncPkt)) {
    ++processed;
    (void)clock_sync_.OnEthernetSyncPacket(syncPkt, hostMonoS);
  }

  Ieee1722AcfCanPacket unexpectedCmd{};
  while (hal.PollBackboneUnexpectedCommand(&unexpectedCmd)) {
    ++processed;
    if (unexpectedCmd.frame.canId == kDrivingCommandCanId) {
      ++unexpected_commands_seen_;
    } else {
      ++ignored_packets_;
    }
  }

  Ieee1722AcfCanPacket idPkt{};
  while (hal.PollBackboneIdentityQuery(&idPkt)) {
    ++processed;
    if (idPkt.busId != kOtherZoneBusId || idPkt.frame.canId != kTimedIdentityQueryCanId) {
      ++ignored_packets_;
      continue;
    }
    TimedStartupIdentityFrame query{};
    if (DecodeTimedStartupIdentityFrame(idPkt.frame, &query) &&
        query.kind == kTimedIdentityFrameQuery) {
      TimedStartupIdentityFrame resp{};
      resp.kind = kTimedIdentityFrameResponse;
      resp.nodeRole = TimedNodeRole::kOtherZoneController;
      resp.routeKind = active_route_;
      resp.shapingMode = shaping_mode_;
      resp.runNonce = query.runNonce;
      std::memcpy(resp.buildIdPrefix, build_id_prefix_.data(), 8);
      std::memcpy(resp.configDigestPrefix, config_digest_prefix_.data(), 8);

      Ieee1722AcfCanPacket reply{};
      reply.sequenceNum = ++ieee1722_seq_;
      reply.busId = kOtherZoneBusId;
      reply.frame =
          EncodeTimedStartupIdentityFrame(kTimedIdentityResponseOtherZoneCanId, resp);
      if (hal.SendBackboneIdentityPacket(reply, kVlanHighPriorityPcp)) {
        ++identity_queries_answered_;
      }
    } else {
      ++ignored_packets_;
    }
  }

  TimedBackgroundHeader hdr{};
  std::size_t bytes = 0;
  while (hal.PollBackboneBackgroundFrame(&hdr, &bytes)) {
    ++processed;
    if (bytes >= kBackgroundFrameHeaderSize && hal.ForwardToNonActuationSink(hdr, bytes)) {
      ++forwarded_bg_frames_;
      forwarded_bg_bytes_ += bytes;
    } else {
      ++ignored_packets_;
    }
  }

  return processed;
}

}  // namespace de4sdv::ee_timed_bench
