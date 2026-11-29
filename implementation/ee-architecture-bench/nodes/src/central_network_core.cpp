#include "de4sdv/ee_bench/central_network_core.h"

#include <cstdio>
#include <utility>

namespace de4sdv::ee_bench {

EENetworkIdentityRecorderService::EENetworkIdentityRecorderService(
    RouteKind activeRoute,
    std::uint32_t runNonce,
    std::string commitSha)
    : active_route_(activeRoute), run_nonce_(runNonce) {
  ready_.activeRoute = activeRoute;
  ready_.runNonce = runNonce;
  ready_.commitSha = std::move(commitSha);
}

std::string EENetworkIdentityRecorderService::BytesToHex(const std::uint8_t* data,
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

bool EENetworkIdentityRecorderService::SendStartupQueries(EECentralNetworkHAL& hal) {
  StartupIdentityFrame query{};
  query.kind = kIdentityFrameQuery;
  query.nodeRole = NodeRole::kCentralComputer;
  query.routeKind = active_route_;
  query.runNonce = run_nonce_;

  const CanFdFrame24 queryFrame = EncodeStartupIdentityFrame(kIdentityQueryCanId, query);
  Ieee1722AcfCanPacket backbonePkt{};
  backbonePkt.sequenceNum = ++ieee1722_seq_;
  backbonePkt.busId = kActuationZoneBusId;
  backbonePkt.frame = queryFrame;

  const bool bbOk = hal.SendBackboneIeee1722(backbonePkt);
  if (active_route_ == RouteKind::kDirectLinkRoute) {
    const bool directOk = hal.SendDirectCanFd(queryFrame);
    return bbOk && directOk;
  }
  return bbOk;
}

bool EENetworkIdentityRecorderService::PollStartupResponses(EECentralNetworkHAL& hal) {
  auto acceptFrame = [this](const CanFdFrame24& frame) {
    StartupIdentityFrame resp{};
    if (!DecodeStartupIdentityFrame(frame, &resp)) return;
    if (resp.kind != kIdentityFrameResponse || resp.runNonce != run_nonce_) return;
    if (frame.canId == kIdentityResponseZoneCanId &&
        resp.nodeRole == NodeRole::kActuationZoneController) {
      zone_responded_ = true;
      ready_.zoneBuildHex = BytesToHex(resp.buildIdPrefix, 8);
      ready_.zoneConfigHex = BytesToHex(resp.configDigestPrefix, 8);
    } else if (frame.canId == kIdentityResponseActuationCanId &&
               resp.nodeRole == NodeRole::kActuationEcu) {
      actuation_responded_ = true;
      ready_.actuationBuildHex = BytesToHex(resp.buildIdPrefix, 8);
      ready_.actuationConfigHex = BytesToHex(resp.configDigestPrefix, 8);
    }
  };

  Ieee1722AcfCanPacket bbPkt{};
  while (hal.PollBackboneIeee1722(&bbPkt)) {
    acceptFrame(bbPkt.frame);
  }
  CanFdFrame24 directFrame{};
  while (hal.PollDirectCanFd(&directFrame)) {
    acceptFrame(directFrame);
  }

  if (zone_responded_ && actuation_responded_) {
    ready_.ready = true;
  }
  return ready_.ready;
}

EENetworkGatewayService::EENetworkGatewayService(RouteKind activeRoute)
    : active_route_(activeRoute) {}

CentralForwardResult EENetworkGatewayService::ForwardDrivingCommand(
    const DrivingCommandEventPayload& cmd,
    EECentralNetworkHAL& hal) {
  CentralForwardResult result{};
  result.route = active_route_;
  result.sequenceCount = cmd.sequenceCount;

  if (!identity_ready_.ready) {
    result.blockedNotReady = true;
    ++blocked_before_ready_;
    return result;
  }

  // Copy all 24 payload bytes verbatim without recomputing issueTime,
  // sequenceCount, or checkValue (REQ-EE-007).
  CanFdFrame24 frame{};
  frame.canId = kDrivingCommandCanId;
  frame.flags = 0x05u;
  SerializeDrivingCommandLe(cmd, frame.payload);

  bool ok = false;
  if (active_route_ == RouteKind::kZoneControllerRoute) {
    Ieee1722AcfCanPacket pkt{};
    pkt.sequenceNum = ++ieee1722_seq_;
    pkt.busId = kActuationZoneBusId;
    pkt.frame = frame;
    ok = hal.SendBackboneIeee1722(pkt);
  } else {
    ok = hal.SendDirectCanFd(frame);
  }

  result.forwarded = ok;
  if (ok) ++forwarded_count_;
  return result;
}

}  // namespace de4sdv::ee_bench
