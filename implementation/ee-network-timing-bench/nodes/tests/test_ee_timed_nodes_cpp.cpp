// DE4SDV timed virtual E/E bench (INC-EE-002): portable C++20 unit tests for
// all 4 Phase 8 node cores, IEEE 802.1AS + CanTSyn software clock servos,
// [-5.0 ms, +100.0 ms] local-clock age boundaries, separated monotonic >200 ms
// stop-response watchdog under +150/-150 ms clock-offset steps, REQ-EE-020
// verbatim zero-recomputation carriage, REQ-EE-013 isolation monitors, and
// REQ-EE-023 3-remote-node startup identity readback.
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <deque>
#include <limits>
#include <string>
#include <utility>
#include <vector>

#include "de4sdv/ee_timed_bench/clock_sync_protocol.h"
#include "de4sdv/ee_timed_bench/timed_actuation_control_core.h"
#include "de4sdv/ee_timed_bench/timed_central_network_core.h"
#include "de4sdv/ee_timed_bench/timed_identity_protocol.h"
#include "de4sdv/ee_timed_bench/timed_zone_gateway_core.h"

namespace {

using namespace de4sdv::ee_timed_bench;

#define CHECK(cond)                                                            \
  do {                                                                         \
    if (!(cond)) {                                                             \
      std::fprintf(stderr, "CHECK FAILED at %s:%d: %s\n", __FILE__, __LINE__,  \
                   #cond);                                                     \
      std::exit(1);                                                            \
    }                                                                          \
  } while (0)

struct MockCentralHal final : public EETimedCentralNetworkHAL {
  std::deque<std::pair<Ieee1722AcfCanPacket, std::uint8_t>> sentHighPrio;
  std::deque<CanFdFrame24> sentDirectCan;
  std::deque<std::pair<EthernetClockSyncPacket, std::uint8_t>> sentEthSync;
  std::deque<std::pair<std::vector<std::uint8_t>, std::uint8_t>> sentBg;
  std::deque<Ieee1722AcfCanPacket> rxBackboneId;
  std::deque<CanFdFrame24> rxDirectCan;

  bool SendHighPriorityBackbonePacket(const Ieee1722AcfCanPacket& packet,
                                      std::uint8_t vlanPcp) override {
    sentHighPrio.emplace_back(packet, vlanPcp);
    return true;
  }
  bool SendDirectCanFd(const CanFdFrame24& frame) override {
    sentDirectCan.push_back(frame);
    return true;
  }
  bool SendEthernetClockSync(const EthernetClockSyncPacket& syncPacket,
                             std::uint8_t vlanPcp) override {
    sentEthSync.emplace_back(syncPacket, vlanPcp);
    return true;
  }
  bool SendBackgroundFrame(const std::uint8_t* bytes,
                           std::size_t size,
                           std::uint8_t vlanPcp) override {
    sentBg.emplace_back(std::vector<std::uint8_t>(bytes, bytes + size), vlanPcp);
    return true;
  }
  bool PollBackboneIdentityPacket(Ieee1722AcfCanPacket* out) override {
    if (rxBackboneId.empty()) return false;
    *out = rxBackboneId.front();
    rxBackboneId.pop_front();
    return true;
  }
  bool PollDirectCanFd(CanFdFrame24* out) override {
    if (rxDirectCan.empty()) return false;
    *out = rxDirectCan.front();
    rxDirectCan.pop_front();
    return true;
  }
};

struct MockActuationZoneHal final : public EETimedActuationZoneHAL {
  std::deque<Ieee1722AcfCanPacket> rxBackboneCmd;
  std::deque<EthernetClockSyncPacket> rxBackboneSync;
  std::deque<std::uint32_t> rxUnexpectedBg;
  std::deque<std::pair<Ieee1722AcfCanPacket, std::uint8_t>> sentBackboneId;
  std::deque<CanFdFrame24> sentZoneCan;
  std::deque<CanFdFrame24> rxZoneCan;

  bool PollBackboneCommandPacket(Ieee1722AcfCanPacket* out) override {
    if (rxBackboneCmd.empty()) return false;
    *out = rxBackboneCmd.front();
    rxBackboneCmd.pop_front();
    return true;
  }
  bool PollBackboneClockSync(EthernetClockSyncPacket* out) override {
    if (rxBackboneSync.empty()) return false;
    *out = rxBackboneSync.front();
    rxBackboneSync.pop_front();
    return true;
  }
  bool PollBackboneUnexpectedBackground(std::uint32_t* sequenceOut) override {
    if (rxUnexpectedBg.empty()) return false;
    *sequenceOut = rxUnexpectedBg.front();
    rxUnexpectedBg.pop_front();
    return true;
  }
  bool SendBackboneIdentityPacket(const Ieee1722AcfCanPacket& packet,
                                  std::uint8_t vlanPcp) override {
    sentBackboneId.emplace_back(packet, vlanPcp);
    return true;
  }
  bool SendZoneCanFd(const CanFdFrame24& frame) override {
    sentZoneCan.push_back(frame);
    return true;
  }
  bool PollZoneCanFd(CanFdFrame24* out) override {
    if (rxZoneCan.empty()) return false;
    *out = rxZoneCan.front();
    rxZoneCan.pop_front();
    return true;
  }
};

struct MockOtherZoneHal final : public EETimedOtherZoneHAL {
  std::deque<std::pair<TimedBackgroundHeader, std::size_t>> rxBg;
  std::deque<std::pair<TimedBackgroundHeader, std::size_t>> sinkBg;
  std::deque<EthernetClockSyncPacket> rxSync;
  std::deque<Ieee1722AcfCanPacket> rxUnexpectedCmd;
  std::deque<Ieee1722AcfCanPacket> rxIdQuery;
  std::deque<std::pair<Ieee1722AcfCanPacket, std::uint8_t>> sentId;

  bool PollBackboneBackgroundFrame(TimedBackgroundHeader* hdrOut,
                                   std::size_t* bytesOut) override {
    if (rxBg.empty()) return false;
    *hdrOut = rxBg.front().first;
    *bytesOut = rxBg.front().second;
    rxBg.pop_front();
    return true;
  }
  bool ForwardToNonActuationSink(const TimedBackgroundHeader& hdr,
                                 std::size_t bytes) override {
    sinkBg.emplace_back(hdr, bytes);
    return true;
  }
  bool PollBackboneClockSync(EthernetClockSyncPacket* out) override {
    if (rxSync.empty()) return false;
    *out = rxSync.front();
    rxSync.pop_front();
    return true;
  }
  bool PollBackboneUnexpectedCommand(Ieee1722AcfCanPacket* out) override {
    if (rxUnexpectedCmd.empty()) return false;
    *out = rxUnexpectedCmd.front();
    rxUnexpectedCmd.pop_front();
    return true;
  }
  bool PollBackboneIdentityQuery(Ieee1722AcfCanPacket* out) override {
    if (rxIdQuery.empty()) return false;
    *out = rxIdQuery.front();
    rxIdQuery.pop_front();
    return true;
  }
  bool SendBackboneIdentityPacket(const Ieee1722AcfCanPacket& packet,
                                  std::uint8_t vlanPcp) override {
    sentId.emplace_back(packet, vlanPcp);
    return true;
  }
};

struct MockActuationNetworkHal final : public EETimedActuationNetworkHAL {
  std::deque<CanFdFrame24> rxZone;
  std::deque<CanFdFrame24> rxDirect;
  std::deque<CanFdFrame24> txZone;
  std::deque<CanFdFrame24> txDirect;

  bool PollZoneCanFd(CanFdFrame24* out) override {
    if (rxZone.empty()) return false;
    *out = rxZone.front();
    rxZone.pop_front();
    return true;
  }
  bool PollDirectCanFd(CanFdFrame24* out) override {
    if (rxDirect.empty()) return false;
    *out = rxDirect.front();
    rxDirect.pop_front();
    return true;
  }
  bool SendZoneCanFd(const CanFdFrame24& frame) override {
    txZone.push_back(frame);
    return true;
  }
  bool SendDirectCanFd(const CanFdFrame24& frame) override {
    txDirect.push_back(frame);
    return true;
  }
};

struct MockActuationOutputHal final : public EETimedActuationOutputHAL {
  std::vector<EESwActuatorMotionSetpoint> applied;
  bool ApplyMotionSetpoint(const EESwActuatorMotionSetpoint& setpoint) override {
    applied.push_back(setpoint);
    return true;
  }
};

DrivingCommandEventPayload MakeValidCommand(std::uint32_t seq,
                                            double issueTimeS,
                                            float accel = -1.5f,
                                            float steer = 3.25f) {
  DrivingCommandEventPayload cmd{};
  cmd.acceleration = accel;
  cmd.steeringAngle = steer;
  cmd.issueTime = issueTimeS;
  cmd.sequenceCount = seq;
  cmd.checkValue = de4sdv::ee_bench::DrivingCommandCheckValue(cmd);
  return cmd;
}

CanFdFrame24 PackCommandFrame(const DrivingCommandEventPayload& cmd) {
  CanFdFrame24 f{};
  f.canId = kDrivingCommandCanId;
  f.flags = 0x05u;
  de4sdv::ee_bench::SerializeDrivingCommandLe(cmd, f.payload);
  return f;
}

void TestWireCodecRoundTrips() {
  // 802.1AS packet round-trip + corruption rejection
  EthernetClockSyncPacket pkt{};
  pkt.msgType = kClockSyncMsgFollowUp;
  pkt.domainId = 0;
  pkt.sequenceId = 42;
  pkt.masterMonotonicNs = 123456789000LL;
  pkt.masterSimTimeNs = 98765432100LL;
  auto wire = EncodeEthernetClockSync(pkt);
  EthernetClockSyncPacket decoded{};
  CHECK(DecodeEthernetClockSync(wire.data(), wire.size(), &decoded));
  CHECK(decoded.sequenceId == 42);
  CHECK(decoded.masterSimTimeNs == 98765432100LL);
  wire[10] ^= 0x01u;
  CHECK(!DecodeEthernetClockSync(wire.data(), wire.size(), &decoded));

  // CanTSyn frame round-trip + CAN ID mismatch rejection
  CanTSynFrame cf{};
  cf.msgType = kClockSyncMsgSync;
  cf.sequenceId = 7;
  cf.masterSimTimeNs = 5500000000LL;
  cf.propagationDelayNs = 12000;
  auto canFrame = EncodeCanTSynFrame(cf);
  CHECK(canFrame.canId == kCanTSynSyncCanId);
  CanTSynFrame decCan{};
  CHECK(DecodeCanTSynFrame(canFrame, &decCan));
  CHECK(decCan.sequenceId == 7 && decCan.propagationDelayNs == 12000);
  canFrame.canId = kCanTSynFollowUpCanId;
  CHECK(!DecodeCanTSynFrame(canFrame, &decCan));

  // Background header round-trip + CRC check
  TimedBackgroundHeader bh{};
  bh.kind = kBackgroundKindBurst;
  bh.vlanPcp = kVlanBackgroundPcp;
  bh.payloadBytes = 1400;
  bh.sequenceId = 999;
  bh.txMonotonicNs = 444444444LL;
  std::uint8_t bhWire[24]{};
  EncodeBackgroundHeader(bh, bhWire);
  TimedBackgroundHeader decBh{};
  CHECK(DecodeBackgroundHeader(bhWire, 24, &decBh));
  CHECK(decBh.sequenceId == 999 && decBh.kind == kBackgroundKindBurst);
  bhWire[19] ^= 0x80u;
  CHECK(!DecodeBackgroundHeader(bhWire, 24, &decBh));
}

void TestSoftwareClockServoAndOffsetSeparation() {
  // Unsynced 250 ppm crystal over 25 seconds drifts 6.25 ms (> 5 ms tolerance).
  SoftwareClockServo unsynced(250.0, 0.0, 0.0);
  unsynced.SetSyncEnabled(false);
  CHECK(std::fabs(unsynced.OffsetMs(25.0, 25.0)) > 5.0);

  // Synced at 8 Hz (every 0.125 s), max offset stays ~0.031 ms (<< 5 ms).
  SoftwareClockServo synced(250.0, 0.0, 0.0);
  double maxAbsOffsetMs = 0.0;
  for (int i = 1; i <= 200; ++i) {
    const double t = static_cast<double>(i) * 0.125;
    const double beforeSync = std::fabs(synced.OffsetMs(t, t));
    if (beforeSync > maxAbsOffsetMs) maxAbsOffsetMs = beforeSync;
    CHECK(synced.OnSyncUpdate(t, t, 0.0));
  }
  CHECK(maxAbsOffsetMs < 0.1);
  CHECK(synced.SyncUpdatesApplied() == 200);

  // System 2 +150 ms injection blocks subsequent System 1 sync updates cleanly.
  synced.InjectSystem2ClockOffsetMs(+150.0, 25.0);
  CHECK(synced.InjectionActive());
  CHECK(!synced.OnSyncUpdate(25.125, 25.125, 0.0));
  CHECK(std::fabs(synced.OffsetMs(25.125, 25.125) - 150.0) < 0.2);
}

void TestFourNodeStartupIdentityAndVerbatimCarriage(RouteKind route) {
  MockCentralHal centralHal;
  MockActuationZoneHal actZoneHal;
  MockOtherZoneHal otherZoneHal;
  MockActuationNetworkHal actNetHal;
  MockActuationOutputHal outHal;

  const TimedShapingMode shaping = TimedShapingMode::kShapedStrictPriority;
  const std::uint32_t nonce = (route == RouteKind::kZoneControllerRoute) ? 0x11223344u : 0x55667788u;

  EETimedNetworkIdentityRecorderService idRec(route, shaping, nonce, "deadbeef");
  EETimedNetworkGatewayService gateway(route);
  EETimedActuationZoneGatewayFirmware actZoneFw(
      {1, 2, 3, 4, 5, 6, 7, 8}, {0xa1, 0xa2, 0xa3, 0xa4, 0xa5, 0xa6, 0xa7, 0xa8},
      route, shaping);
  EETimedOtherZoneBackgroundFirmware otherZoneFw(
      {9, 10, 11, 12, 13, 14, 15, 16}, {0xb1, 0xb2, 0xb3, 0xb4, 0xb5, 0xb6, 0xb7, 0xb8},
      route, shaping);
  EETimedActuationControlFirmware actFw(
      {17, 18, 19, 20, 21, 22, 23, 24}, {0xc1, 0xc2, 0xc3, 0xc4, 0xc5, 0xc6, 0xc7, 0xc8},
      route, shaping, 1.0);

  // Gateway must block commands before all 3 remote nodes reply (REQ-EE-023).
  const auto blocked = gateway.ForwardDrivingCommand(MakeValidCommand(1, 1.0), centralHal);
  CHECK(blocked.blockedNotReady && !blocked.forwarded);
  CHECK(gateway.BlockedBeforeReadyCount() == 1);

  // Send startup queries across all 3 remote nodes.
  CHECK(idRec.SendStartupQueries(centralHal));
  while (!centralHal.sentHighPrio.empty()) {
    const auto [pkt, pcp] = centralHal.sentHighPrio.front();
    centralHal.sentHighPrio.pop_front();
    CHECK(pcp == kVlanHighPriorityPcp);
    if (pkt.busId == kActuationZoneBusId) actZoneHal.rxBackboneCmd.push_back(pkt);
    else if (pkt.busId == kOtherZoneBusId) otherZoneHal.rxIdQuery.push_back(pkt);
  }
  while (!centralHal.sentDirectCan.empty()) {
    actNetHal.rxDirect.push_back(centralHal.sentDirectCan.front());
    centralHal.sentDirectCan.pop_front();
  }

  actZoneFw.Step(actZoneHal, 0.01);
  otherZoneFw.Step(otherZoneHal, 0.01);
  while (!actZoneHal.sentZoneCan.empty()) {
    actNetHal.rxZone.push_back(actZoneHal.sentZoneCan.front());
    actZoneHal.sentZoneCan.pop_front();
  }
  CHECK(actFw.PollStartupIdentity(actNetHal) == 1);
  while (!actNetHal.txZone.empty()) {
    actZoneHal.rxZoneCan.push_back(actNetHal.txZone.front());
    actNetHal.txZone.pop_front();
  }
  while (!actNetHal.txDirect.empty()) {
    centralHal.rxDirectCan.push_back(actNetHal.txDirect.front());
    actNetHal.txDirect.pop_front();
  }
  actZoneFw.Step(actZoneHal, 0.02);

  while (!actZoneHal.sentBackboneId.empty()) {
    centralHal.rxBackboneId.push_back(actZoneHal.sentBackboneId.front().first);
    actZoneHal.sentBackboneId.pop_front();
  }
  while (!otherZoneHal.sentId.empty()) {
    centralHal.rxBackboneId.push_back(otherZoneHal.sentId.front().first);
    otherZoneHal.sentId.pop_front();
  }

  CHECK(idRec.PollStartupResponses(centralHal));
  CHECK(idRec.ActuationZoneResponded());
  CHECK(idRec.OtherZoneResponded());
  CHECK(idRec.ActuationEcuResponded());
  CHECK(idRec.IdentityReady().ready);
  CHECK(idRec.IdentityReady().otherZoneBuildHex == "090a0b0c0d0e0f10");

  gateway.SetIdentityReady(idRec.IdentityReady());

  // Forward a deliberately CORRUPTED command to prove REQ-EE-020: neither
  // central gateway nor zone gateway recomputes checkValue!
  DrivingCommandEventPayload corrupted = MakeValidCommand(1, 1.0);
  corrupted.checkValue ^= 0xDEADBEEFu;
  const auto fwd = gateway.ForwardDrivingCommand(corrupted, centralHal);
  CHECK(fwd.forwarded);

  CanFdFrame24 arrived{};
  bool fromZone = false;
  if (route == RouteKind::kZoneControllerRoute) {
    CHECK(centralHal.sentDirectCan.empty());
    CHECK(centralHal.sentHighPrio.size() == 1);
    CHECK(centralHal.sentHighPrio.front().second == kVlanHighPriorityPcp);
    actZoneHal.rxBackboneCmd.push_back(centralHal.sentHighPrio.front().first);
    centralHal.sentHighPrio.pop_front();
    actZoneFw.Step(actZoneHal, 1.001);
    CHECK(actZoneHal.sentZoneCan.size() == 1);
    arrived = actZoneHal.sentZoneCan.front();
    fromZone = true;
  } else {
    CHECK(centralHal.sentHighPrio.empty());
    CHECK(centralHal.sentDirectCan.size() == 1);
    arrived = centralHal.sentDirectCan.front();
    fromZone = false;
  }
  const auto decodedAtEcu = de4sdv::ee_bench::DeserializeDrivingCommandLe(arrived.payload);
  CHECK(decodedAtEcu.checkValue == corrupted.checkValue);
  const auto dropDec = actFw.OnDrivingCommandFrame(arrived, fromZone, 1.002, 1.002, outHal);
  CHECK(!dropDec.accepted && !dropDec.crcOk);
  CHECK(dropDec.dropReason == TimedCommandDropReason::kCorruption);
  CHECK(actFw.ReferenceSequence() == 0);  // unchanged on corruption
  CHECK(outHal.applied.empty());
}

void TestAgeBoundariesAndStopUnderClockOffsets() {
  MockActuationOutputHal outHal;
  EETimedActuationControlFirmware fw(
      {1, 1, 1, 1, 1, 1, 1, 1}, {2, 2, 2, 2, 2, 2, 2, 2},
      RouteKind::kZoneControllerRoute, TimedShapingMode::kShapedStrictPriority, 1.0);

  // Exact -5.0 ms boundary: ACCEPTED (REQ-EE-019)
  auto d1 = fw.OnDrivingCommandFrame(
      PackCommandFrame(MakeValidCommand(1, 1.005, -0.5f, 1.0f)), true, 1.000, 1.000, outHal);
  CHECK(d1.accepted && fw.ReferenceSequence() == 1);

  // -5.1 ms future-dated: REJECTED, reference advances to 2
  auto d2 = fw.OnDrivingCommandFrame(
      PackCommandFrame(MakeValidCommand(2, 1.1051, -0.6f, 2.0f)), true, 1.100, 1.100, outHal);
  CHECK(!d2.accepted && d2.dropReason == TimedCommandDropReason::kFutureDated);
  CHECK(fw.ReferenceSequence() == 2);

  // Exact +100.0 ms boundary: ACCEPTED (seq 3, ref=2 -> valid)
  auto d3 = fw.OnDrivingCommandFrame(
      PackCommandFrame(MakeValidCommand(3, 1.050, -0.7f, 4.5f)), true, 1.150, 1.150, outHal);
  CHECK(d3.accepted && fw.LastValidSequence() == 3);

  // +100.1 ms stale: REJECTED, reference advances to 4
  auto d4 = fw.OnDrivingCommandFrame(
      PackCommandFrame(MakeValidCommand(4, 1.0999, -0.8f, 6.0f)), true, 1.200, 1.200, outHal);
  CHECK(!d4.accepted && d4.dropReason == TimedCommandDropReason::kStale);
  CHECK(fw.ReferenceSequence() == 4);

  // Inactive-route CAN arrival is rejected & counted without touching ref
  auto dWrong = fw.OnDrivingCommandFrame(
      PackCommandFrame(MakeValidCommand(5, 1.200)), false, 1.200, 1.200, outHal);
  CHECK(!dWrong.accepted && dWrong.dropReason == TimedCommandDropReason::kWrongRouteOrCanId);
  CHECK(fw.InactiveRouteCommandCount() == 1);
  CHECK(fw.ReferenceSequence() == 4);

  // SC-EE-011 -150 ms clock offset test: monotonic time continues advancing;
  // local synced time jumps backward by -150 ms. Commands at 1.25 s and 1.35 s
  // have age -150 ms -> rejected. Watchdog ticks on MONOTONIC time at 1.351 s
  // (201 ms after last valid at 1.150 s -> inside (200, 300] ms!) and latches
  // -4.0 m/s^2 holding steering 4.5 deg.
  auto d5 = fw.OnDrivingCommandFrame(
      PackCommandFrame(MakeValidCommand(5, 1.250)), true, 1.100, 1.250, outHal);
  CHECK(!d5.accepted && d5.dropReason == TimedCommandDropReason::kFutureDated);
  CHECK(!fw.StopResponseLatched());

  // At exactly 200.0 ms (1.350 s), watchdog must NOT latch yet!
  CHECK(!fw.TickWatchdog(1.350, outHal));
  CHECK(!fw.StopResponseLatched());

  // At 205.0 ms (1.355 s), watchdog latches stop response!
  CHECK(fw.TickWatchdog(1.355, outHal));
  CHECK(fw.StopResponseLatched());
  CHECK(std::fabs(fw.StopStartMonoSimTimeS() - 1.355) < 1e-6);
  CHECK(std::fabs(fw.CurrentOutput().accelerationMps2 - (-4.0f)) < 1e-5);
  CHECK(std::fabs(fw.CurrentOutput().steeringAngleDeg - 4.5f) < 1e-5);
  CHECK(fw.CurrentOutput().mode == ActuationOutputMode::kStopResponse);

  // Late valid command arriving after stop latch MUST NOT be applied (REQ-EE-022)
  auto dLate = fw.OnDrivingCommandFrame(
      PackCommandFrame(MakeValidCommand(6, 1.400, 0.0f, 0.0f)), true, 1.400, 1.400, outHal);
  CHECK(!dLate.accepted && dLate.dropReason == TimedCommandDropReason::kAfterStopResponse);
  CHECK(fw.CurrentOutput().mode == ActuationOutputMode::kStopResponse);
}

void TestIsolationMonitorsAndBackgroundForwarding() {
  MockCentralHal centralHal;
  MockActuationZoneHal actZoneHal;
  MockOtherZoneHal otherZoneHal;

  EETimedBackgroundTrafficService bgSvc(1400);
  CHECK(bgSvc.EmitBackgroundFrame(kBackgroundKindSteady, 1000000LL, centralHal));
  CHECK(bgSvc.EmitBackgroundFrame(kBackgroundKindBurst, 2000000LL, centralHal));
  CHECK(bgSvc.OfferedFrames() == 2 && bgSvc.OfferedBytes() == 2800);
  CHECK(centralHal.sentBg.size() == 2);
  CHECK(centralHal.sentBg[0].second == kVlanBackgroundPcp);

  // Deliver background frames to otherZoneController
  EETimedOtherZoneBackgroundFirmware otherFw(
      {1, 1, 1, 1, 1, 1, 1, 1}, {2, 2, 2, 2, 2, 2, 2, 2},
      RouteKind::kZoneControllerRoute, TimedShapingMode::kShapedStrictPriority);
  for (const auto& [bytes, pcp] : centralHal.sentBg) {
    CHECK(pcp == kVlanBackgroundPcp);
    TimedBackgroundHeader hdr{};
    CHECK(DecodeBackgroundHeader(bytes.data(), bytes.size(), &hdr));
    otherZoneHal.rxBg.emplace_back(hdr, bytes.size());
  }
  // Also inject one unexpected driving command on otherZone to prove active monitor counts it
  Ieee1722AcfCanPacket rogueCmd{};
  rogueCmd.busId = kOtherZoneBusId;
  rogueCmd.frame = PackCommandFrame(MakeValidCommand(1, 1.0));
  otherZoneHal.rxUnexpectedCmd.push_back(rogueCmd);
  otherFw.Step(otherZoneHal, 1.0);
  CHECK(otherFw.ForwardedBackgroundFrames() == 2);
  CHECK(otherFw.ForwardedBackgroundBytes() == 2800);
  CHECK(otherFw.UnexpectedCommandsSeen() == 1);

  // Inject one unexpected background frame on actuationZone to prove active monitor counts it
  EETimedActuationZoneGatewayFirmware actZoneFw(
      {1, 1, 1, 1, 1, 1, 1, 1}, {2, 2, 2, 2, 2, 2, 2, 2},
      RouteKind::kZoneControllerRoute, TimedShapingMode::kShapedStrictPriority);
  actZoneHal.rxUnexpectedBg.push_back(77u);
  actZoneFw.Step(actZoneHal, 1.0);
  CHECK(actZoneFw.UnexpectedBackgroundSeen() == 1);
}

void TestEndToEndClockSyncChain() {
  MockCentralHal centralHal;
  MockActuationZoneHal actZoneHal;
  MockOtherZoneHal otherZoneHal;
  EETimedCentralClockSyncService centralSync(RouteKind::kZoneControllerRoute);
  EETimedActuationZoneGatewayFirmware actZoneFw(
      {1, 1, 1, 1, 1, 1, 1, 1}, {2, 2, 2, 2, 2, 2, 2, 2},
      RouteKind::kZoneControllerRoute, TimedShapingMode::kShapedStrictPriority, 250.0, 0.0, 0.0);
  EETimedOtherZoneBackgroundFirmware otherZoneFw(
      {1, 1, 1, 1, 1, 1, 1, 1}, {2, 2, 2, 2, 2, 2, 2, 2},
      RouteKind::kZoneControllerRoute, TimedShapingMode::kShapedStrictPriority, 250.0, 0.0, 0.0);
  EETimedActuationClockSyncFirmware actSync(250.0, 0.0, 0.0);

  for (int i = 1; i <= 160; ++i) {
    const double t = static_cast<double>(i) * 0.125;
    const std::int64_t ns = static_cast<std::int64_t>(std::llround(t * 1e9));
    CHECK(centralSync.EmitSyncRound(ns, ns, centralHal));
    while (!centralHal.sentEthSync.empty()) {
      const auto [pkt, pcp] = centralHal.sentEthSync.front();
      centralHal.sentEthSync.pop_front();
      CHECK(pcp == kVlanHighPriorityPcp);
      actZoneHal.rxBackboneSync.push_back(pkt);
      otherZoneHal.rxSync.push_back(pkt);
    }
    actZoneFw.Step(actZoneHal, t + 0.0002);
    otherZoneFw.Step(otherZoneHal, t + 0.0002);
    while (!actZoneHal.sentZoneCan.empty()) {
      CHECK(actSync.OnCanTSynFrame(actZoneHal.sentZoneCan.front(), t + 0.0004));
      actZoneHal.sentZoneCan.pop_front();
    }
    CHECK(std::fabs(actZoneFw.ClockSync().OffsetMs(t + 0.05, t + 0.05)) < 1.0);
    CHECK(std::fabs(otherZoneFw.ClockSync().OffsetMs(t + 0.05, t + 0.05)) < 1.0);
    CHECK(std::fabs(actSync.OffsetMs(t + 0.05, t + 0.05)) < 1.0);
  }
  CHECK(actZoneFw.ClockSync().CanTSynRoundsBridged() == 160);
  CHECK(actSync.SyncUpdatesApplied() == 160);
}

}  // namespace

int main() {
  TestWireCodecRoundTrips();
  TestSoftwareClockServoAndOffsetSeparation();
  TestFourNodeStartupIdentityAndVerbatimCarriage(RouteKind::kZoneControllerRoute);
  TestFourNodeStartupIdentityAndVerbatimCarriage(RouteKind::kDirectLinkRoute);
  TestAgeBoundariesAndStopUnderClockOffsets();
  TestIsolationMonitorsAndBackgroundForwarding();
  TestEndToEndClockSyncChain();
  std::printf("ALL_EE_TIMED_CPP_NODE_TESTS_PASSED\n");
  return 0;
}
