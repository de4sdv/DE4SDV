#include "de4sdv/ee_timed_bench/timed_central_network_core.h"

#include <cstring>
#include <utility>

namespace de4sdv::ee_timed_bench {

EETimedNetworkIdentityRecorderService::EETimedNetworkIdentityRecorderService(
    RouteKind activeRoute,
    TimedShapingMode shapingMode,
    std::uint32_t runNonce,
    std::string commitSha)
    : active_route_(activeRoute), shaping_mode_(shapingMode), run_nonce_(runNonce) {
  ready_.activeRoute = activeRoute;
  ready_.shapingMode = shapingMode;
  ready_.runNonce = runNonce;
  ready_.commitSha = std::move(commitSha);
}

std::string EETimedNetworkIdentityRecorderService::BytesToHex(const std::uint8_t* data,
                                                              std::size_t len) {
  static constexpr char kHex[] = "0123456789abcdef";
  std::string out;
  out.reserve(len * 2);
  for (std::size_t i = 0; i < len; ++i) {
    out.push_back(kHex[(data[i] >> 4) & 0x0Fu]);
    out.push_back(kHex[data[i] & 0x0Fu]);
  }
  return out;
}

bool EETimedNetworkIdentityRecorderService::SendStartupQueries(EETimedCentralNetworkHAL& hal) {
  TimedStartupIdentityFrame query{};
  query.kind = kTimedIdentityFrameQuery;
  query.nodeRole = TimedNodeRole::kCentralComputer;
  query.routeKind = active_route_;
  query.shapingMode = shaping_mode_;
  query.runNonce = run_nonce_;

  const CanFdFrame24 queryFrame =
      EncodeTimedStartupIdentityFrame(kTimedIdentityQueryCanId, query);

  Ieee1722AcfCanPacket actZonePkt{};
  actZonePkt.sequenceNum = ++ieee1722_seq_;
  actZonePkt.busId = kActuationZoneBusId;
  actZonePkt.frame = queryFrame;
  const bool actZoneOk = hal.SendHighPriorityBackbonePacket(actZonePkt, kVlanHighPriorityPcp);

  Ieee1722AcfCanPacket otherZonePkt{};
  otherZonePkt.sequenceNum = ++ieee1722_seq_;
  otherZonePkt.busId = kOtherZoneBusId;
  otherZonePkt.frame = queryFrame;
  const bool otherZoneOk = hal.SendHighPriorityBackbonePacket(otherZonePkt, kVlanHighPriorityPcp);

  if (active_route_ == RouteKind::kDirectLinkRoute) {
    const bool directOk = hal.SendDirectCanFd(queryFrame);
    return actZoneOk && otherZoneOk && directOk;
  }
  return actZoneOk && otherZoneOk;
}

bool EETimedNetworkIdentityRecorderService::PollStartupResponses(EETimedCentralNetworkHAL& hal) {
  auto acceptFrame = [this](const CanFdFrame24& frame) {
    TimedStartupIdentityFrame resp{};
    if (!DecodeTimedStartupIdentityFrame(frame, &resp)) return;
    if (resp.kind != kTimedIdentityFrameResponse ||
        resp.runNonce != run_nonce_ ||
        resp.routeKind != active_route_ ||
        resp.shapingMode != shaping_mode_) {
      return;
    }
    if (frame.canId == kTimedIdentityResponseActuationZoneCanId &&
        resp.nodeRole == TimedNodeRole::kActuationZoneController) {
      actuation_zone_responded_ = true;
      ready_.actuationZoneBuildHex = BytesToHex(resp.buildIdPrefix, 8);
      ready_.actuationZoneConfigHex = BytesToHex(resp.configDigestPrefix, 8);
    } else if (frame.canId == kTimedIdentityResponseOtherZoneCanId &&
               resp.nodeRole == TimedNodeRole::kOtherZoneController) {
      other_zone_responded_ = true;
      ready_.otherZoneBuildHex = BytesToHex(resp.buildIdPrefix, 8);
      ready_.otherZoneConfigHex = BytesToHex(resp.configDigestPrefix, 8);
    } else if (frame.canId == kTimedIdentityResponseActuationEcuCanId &&
               resp.nodeRole == TimedNodeRole::kActuationEcu) {
      actuation_ecu_responded_ = true;
      ready_.actuationBuildHex = BytesToHex(resp.buildIdPrefix, 8);
      ready_.actuationConfigHex = BytesToHex(resp.configDigestPrefix, 8);
    }
  };

  Ieee1722AcfCanPacket bbPkt{};
  while (hal.PollBackboneIdentityPacket(&bbPkt)) {
    acceptFrame(bbPkt.frame);
  }
  CanFdFrame24 directFrame{};
  while (hal.PollDirectCanFd(&directFrame)) {
    acceptFrame(directFrame);
  }

  if (actuation_zone_responded_ && other_zone_responded_ && actuation_ecu_responded_) {
    ready_.ready = true;
  }
  return ready_.ready;
}

EETimedNetworkGatewayService::EETimedNetworkGatewayService(RouteKind activeRoute)
    : active_route_(activeRoute) {}

TimedCentralForwardResult EETimedNetworkGatewayService::ForwardDrivingCommand(
    const DrivingCommandEventPayload& cmd,
    EETimedCentralNetworkHAL& hal) {
  TimedCentralForwardResult result{};
  result.route = active_route_;
  result.vlanPcpUsed = kVlanHighPriorityPcp;
  result.sequenceCount = cmd.sequenceCount;

  if (!identity_ready_.ready) {
    result.blockedNotReady = true;
    ++blocked_before_ready_;
    return result;
  }

  // Serialize the 24 payload bytes verbatim without recomputing issueTime,
  // sequenceCount, or checkValue (REQ-EE-020).
  CanFdFrame24 frame{};
  frame.canId = kDrivingCommandCanId;
  frame.flags = 0x05u;
  de4sdv::ee_bench::SerializeDrivingCommandLe(cmd, frame.payload);

  bool ok = false;
  if (active_route_ == RouteKind::kZoneControllerRoute) {
    Ieee1722AcfCanPacket pkt{};
    pkt.sequenceNum = ++ieee1722_seq_;
    pkt.busId = kActuationZoneBusId;
    pkt.frame = frame;
    ok = hal.SendHighPriorityBackbonePacket(pkt, kVlanHighPriorityPcp);
  } else {
    ok = hal.SendDirectCanFd(frame);
  }

  result.forwarded = ok;
  if (ok) ++forwarded_count_;
  return result;
}

EETimedBackgroundTrafficService::EETimedBackgroundTrafficService(std::size_t frameBytes)
    : frame_bytes_(frameBytes < kBackgroundFrameHeaderSize ? kBackgroundFrameHeaderSize
                                                           : frameBytes),
      scratch_(frame_bytes_, 0u) {
  for (std::size_t i = kBackgroundFrameHeaderSize; i < scratch_.size(); ++i) {
    scratch_[i] = static_cast<std::uint8_t>((i * 31u + 7u) & 0xFFu);
  }
}

bool EETimedBackgroundTrafficService::EmitBackgroundFrame(std::uint8_t kind,
                                                          std::int64_t txMonotonicNs,
                                                          EETimedCentralNetworkHAL& hal) {
  TimedBackgroundHeader hdr{};
  hdr.kind = kind;
  hdr.vlanPcp = kVlanBackgroundPcp;
  hdr.payloadBytes = static_cast<std::uint16_t>(frame_bytes_);
  hdr.sequenceId = ++next_seq_;
  hdr.txMonotonicNs = txMonotonicNs;
  EncodeBackgroundHeader(hdr, scratch_.data());

  const bool sent = hal.SendBackgroundFrame(scratch_.data(), frame_bytes_, kVlanBackgroundPcp);
  if (sent) {
    ++offered_frames_;
    offered_bytes_ += frame_bytes_;
  }
  return sent;
}

EETimedCentralClockSyncService::EETimedCentralClockSyncService(RouteKind activeRoute)
    : active_route_(activeRoute) {}

bool EETimedCentralClockSyncService::EmitSyncRound(std::int64_t masterMonotonicNs,
                                                   std::int64_t masterSimTimeNs,
                                                   EETimedCentralNetworkHAL& hal) {
  ++sync_seq_;

  EthernetClockSyncPacket ethSync{};
  ethSync.msgType = kClockSyncMsgSync;
  ethSync.domainId = 0u;
  ethSync.sequenceId = sync_seq_;
  ethSync.masterMonotonicNs = masterMonotonicNs;
  ethSync.masterSimTimeNs = masterSimTimeNs;

  EthernetClockSyncPacket ethFollowUp = ethSync;
  ethFollowUp.msgType = kClockSyncMsgFollowUp;

  const bool ethOk =
      hal.SendEthernetClockSync(ethSync, kVlanHighPriorityPcp) &&
      hal.SendEthernetClockSync(ethFollowUp, kVlanHighPriorityPcp);
  if (ethOk) ++eth_rounds_sent_;

  if (active_route_ == RouteKind::kDirectLinkRoute) {
    CanTSynFrame canSync{};
    canSync.msgType = kClockSyncMsgSync;
    canSync.domainId = 0u;
    canSync.sequenceId = sync_seq_;
    canSync.masterSimTimeNs = masterSimTimeNs;
    canSync.propagationDelayNs = 0;

    CanTSynFrame canFollowUp = canSync;
    canFollowUp.msgType = kClockSyncMsgFollowUp;

    const bool canOk =
        hal.SendDirectCanFd(EncodeCanTSynFrame(canSync)) &&
        hal.SendDirectCanFd(EncodeCanTSynFrame(canFollowUp));
    if (canOk) ++can_rounds_sent_;
    return ethOk && canOk;
  }

  return ethOk;
}

}  // namespace de4sdv::ee_timed_bench
