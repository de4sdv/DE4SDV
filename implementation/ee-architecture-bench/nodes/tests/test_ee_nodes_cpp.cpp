// DE4SDV E/E architecture bench (INC-EE-001): C++20 unit tests for all three
// Phase 8 node cores, IEEE 1722 ACF_CAN framing, startup identity readback,
// detection-part pass-through, and >200 ms latched stop response.
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <vector>

#include "de4sdv/ee_bench/actuation_control_core.h"
#include "de4sdv/ee_bench/central_network_core.h"
#include "de4sdv/ee_bench/driving_command.h"
#include "de4sdv/ee_bench/identity_protocol.h"
#include "de4sdv/ee_bench/ieee1722_acf_can.h"
#include "de4sdv/ee_bench/zone_gateway_core.h"

using namespace de4sdv::ee_bench;

namespace {

int g_failures = 0;

#define EXPECT_TRUE(cond)                                                            \
  do {                                                                               \
    if (!(cond)) {                                                                   \
      std::fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);           \
      ++g_failures;                                                                  \
    }                                                                                \
  } while (0)

#define EXPECT_EQ(a, b)                                                              \
  do {                                                                               \
    const auto _va = (a);                                                            \
    const auto _vb = (b);                                                            \
    if (!(_va == _vb)) {                                                             \
      std::fprintf(stderr, "FAIL %s:%d: %s != %s\n", __FILE__, __LINE__, #a, #b);    \
      ++g_failures;                                                                  \
    }                                                                                \
  } while (0)

#define EXPECT_NEAR(a, b, tol)                                                       \
  do {                                                                               \
    const double _va = static_cast<double>(a);                                       \
    const double _vb = static_cast<double>(b);                                       \
    if (std::fabs(_va - _vb) > (tol)) {                                              \
      std::fprintf(stderr, "FAIL %s:%d: %.6f vs %.6f\n", __FILE__, __LINE__, _va, _vb); \
      ++g_failures;                                                                  \
    }                                                                                \
  } while (0)

struct MockFabric {
  std::deque<Ieee1722AcfCanPacket> c_to_z_bb;
  std::deque<Ieee1722AcfCanPacket> z_to_c_bb;
  std::deque<CanFdFrame24> z_to_a_can;
  std::deque<CanFdFrame24> a_to_z_can;
  std::deque<CanFdFrame24> c_to_a_direct;
  std::deque<CanFdFrame24> a_to_c_direct;
  std::uint64_t bb_tx_count = 0;
  std::uint64_t direct_tx_count = 0;
};

class MockCentralHAL final : public EECentralNetworkHAL {
 public:
  explicit MockCentralHAL(MockFabric& f) : f_(f) {}
  bool SendBackboneIeee1722(const Ieee1722AcfCanPacket& packet) override {
    f_.c_to_z_bb.push_back(packet);
    ++f_.bb_tx_count;
    return true;
  }
  bool SendDirectCanFd(const CanFdFrame24& frame) override {
    f_.c_to_a_direct.push_back(frame);
    ++f_.direct_tx_count;
    return true;
  }
  bool PollBackboneIeee1722(Ieee1722AcfCanPacket* out) override {
    if (f_.z_to_c_bb.empty()) return false;
    *out = f_.z_to_c_bb.front();
    f_.z_to_c_bb.pop_front();
    return true;
  }
  bool PollDirectCanFd(CanFdFrame24* out) override {
    if (f_.a_to_c_direct.empty()) return false;
    *out = f_.a_to_c_direct.front();
    f_.a_to_c_direct.pop_front();
    return true;
  }

 private:
  MockFabric& f_;
};

class MockZoneHAL final : public EEZoneNetworkHAL {
 public:
  explicit MockZoneHAL(MockFabric& f) : f_(f) {}
  bool PollBackboneIeee1722(Ieee1722AcfCanPacket* out) override {
    if (f_.c_to_z_bb.empty()) return false;
    *out = f_.c_to_z_bb.front();
    f_.c_to_z_bb.pop_front();
    return true;
  }
  bool SendBackboneIeee1722(const Ieee1722AcfCanPacket& packet) override {
    f_.z_to_c_bb.push_back(packet);
    return true;
  }
  bool SendZoneCanFd(const CanFdFrame24& frame) override {
    f_.z_to_a_can.push_back(frame);
    return true;
  }
  bool PollZoneCanFd(CanFdFrame24* out) override {
    if (f_.a_to_z_can.empty()) return false;
    *out = f_.a_to_z_can.front();
    f_.a_to_z_can.pop_front();
    return true;
  }

 private:
  MockFabric& f_;
};

class MockActuationNetHAL final : public EEActuationNetworkHAL {
 public:
  explicit MockActuationNetHAL(MockFabric& f) : f_(f) {}
  bool PollZoneCanFd(CanFdFrame24* out) override {
    if (f_.z_to_a_can.empty()) return false;
    *out = f_.z_to_a_can.front();
    f_.z_to_a_can.pop_front();
    return true;
  }
  bool PollDirectCanFd(CanFdFrame24* out) override {
    if (f_.c_to_a_direct.empty()) return false;
    *out = f_.c_to_a_direct.front();
    f_.c_to_a_direct.pop_front();
    return true;
  }
  bool SendZoneCanFd(const CanFdFrame24& frame) override {
    f_.a_to_z_can.push_back(frame);
    return true;
  }
  bool SendDirectCanFd(const CanFdFrame24& frame) override {
    f_.a_to_c_direct.push_back(frame);
    return true;
  }

 private:
  MockFabric& f_;
};

class MockActuationOutputHAL final : public EEActuationOutputHAL {
 public:
  bool ApplyMotionSetpoint(const EESwActuatorMotionSetpoint& sp) override {
    applied.push_back(sp);
    return true;
  }
  std::vector<EESwActuatorMotionSetpoint> applied;
};

DrivingCommandEventPayload MakeValidCmd(std::uint32_t seq,
                                        float acc,
                                        float steer,
                                        double issueSimS) {
  DrivingCommandEventPayload p{};
  p.acceleration = acc;
  p.steeringAngle = steer;
  p.issueTime = issueSimS;
  p.sequenceCount = seq;
  p.checkValue = DrivingCommandCheckValue(p);
  return p;
}

void TestCrc32AndS1Vector() {
  const std::uint8_t standard[] = {'1', '2', '3', '4', '5', '6', '7', '8', '9'};
  EXPECT_EQ(Crc32Ieee8023(standard, sizeof(standard)), 0xCBF43926u);

  // Real S1 SC-DRIVING-013@30/r1 seq=1 vector (steeringAngle = -0.0f).
  DrivingCommandEventPayload s1{};
  s1.acceleration = 1.4972531795501709f;
  s1.steeringAngle = -0.0f;
  s1.issueTime = 1515.9394812742321;
  s1.sequenceCount = 1u;
  EXPECT_EQ(DrivingCommandCheckValue(s1), 3240432682u);

  std::uint8_t wire[24]{};
  s1.checkValue = DrivingCommandCheckValue(s1);
  SerializeDrivingCommandLe(s1, wire);
  const auto rt = DeserializeDrivingCommandLe(wire);
  EXPECT_EQ(rt.sequenceCount, 1u);
  EXPECT_EQ(rt.checkValue, 3240432682u);
  EXPECT_EQ(DrivingCommandCheckValue(rt), 3240432682u);
}

void TestIeee1722RoundTripAndRejection() {
  Ieee1722AcfCanPacket pkt{};
  pkt.sequenceNum = 42u;
  pkt.busId = kActuationZoneBusId;
  pkt.frame.canId = kDrivingCommandCanId;
  pkt.frame.flags = 0x05u;
  const auto cmd = MakeValidCmd(7u, -1.25f, 3.5f, 10.0);
  SerializeDrivingCommandLe(cmd, pkt.frame.payload);

  auto wire = EncodeIeee1722AcfCan(pkt);
  EXPECT_EQ(wire.size(), kIeee1722AcfCanPacketSize);

  Ieee1722AcfCanPacket dec{};
  EXPECT_TRUE(DecodeIeee1722AcfCan(wire.data(), wire.size(), &dec));
  EXPECT_EQ(dec.sequenceNum, 42u);
  EXPECT_EQ(dec.busId, kActuationZoneBusId);
  EXPECT_EQ(dec.frame.canId, kDrivingCommandCanId);
  EXPECT_EQ(std::memcmp(dec.frame.payload, pkt.frame.payload, 24), 0);

  // Mutating subtype or bus_id consistency must fail decoding.
  auto badSubtype = wire;
  badSubtype[0] = 0x00u;
  EXPECT_TRUE(!DecodeIeee1722AcfCan(badSubtype.data(), badSubtype.size(), &dec));

  auto badBus = wire;
  badBus[15] = 0x02u;
  EXPECT_TRUE(!DecodeIeee1722AcfCan(badBus.data(), badBus.size(), &dec));

  EXPECT_TRUE(!DecodeIeee1722AcfCan(wire.data(), wire.size() - 1, &dec));
}

void TestZoneRouteEndToEndAndZeroRecompute() {
  MockFabric fabric;
  MockCentralHAL cHal(fabric);
  MockZoneHAL zHal(fabric);
  MockActuationNetHAL aNet(fabric);
  MockActuationOutputHAL aOut;

  EENetworkIdentityRecorderService idRec(
      RouteKind::kZoneControllerRoute, 0x12345678u, "deadbeef");
  EENetworkGatewayService gw(RouteKind::kZoneControllerRoute);
  EEZoneGatewayFirmware zoneFw({1, 2, 3, 4, 5, 6, 7, 8}, {9, 9, 9, 9, 9, 9, 9, 9});
  EEActuationControlFirmware actFw({0xaa, 0xbb, 0xcc, 0xdd, 1, 2, 3, 4},
                                   {0xee, 0xff, 0, 0, 0, 0, 0, 0}, 10.0);

  // REQ-EE-010: commands must be blocked until startup identity readback succeeds.
  const auto blocked = gw.ForwardDrivingCommand(MakeValidCmd(1u, 1.0f, 0.5f, 10.0), cHal);
  EXPECT_TRUE(blocked.blockedNotReady && !blocked.forwarded);
  EXPECT_EQ(fabric.bb_tx_count, 0u);

  // Perform startup identity readback over the zone route.
  EXPECT_TRUE(idRec.SendStartupQueries(cHal));
  EXPECT_TRUE(zoneFw.Step(zHal) >= 1);
  EXPECT_EQ(actFw.PollStartupIdentity(aNet), 1);
  EXPECT_TRUE(zoneFw.Step(zHal) >= 1);
  EXPECT_TRUE(idRec.PollStartupResponses(cHal));
  EXPECT_TRUE(idRec.IdentityReady().ready);
  EXPECT_EQ(idRec.IdentityReady().zoneBuildHex, std::string("0102030405060708"));
  EXPECT_EQ(idRec.IdentityReady().zoneConfigHex, std::string("0909090909090909"));
  EXPECT_EQ(idRec.IdentityReady().actuationBuildHex, std::string("aabbccdd01020304"));
  EXPECT_EQ(idRec.IdentityReady().actuationConfigHex, std::string("eeff000000000000"));
  gw.SetIdentityReady(idRec.IdentityReady());

  // Reset tx counters after startup readback to assert REQ-EE-003 strict route exclusivity.
  fabric.bb_tx_count = 0;
  fabric.direct_tx_count = 0;

  // Send 3 valid commands over zoneControllerRoute.
  for (std::uint32_t seq = 1; seq <= 3; ++seq) {
    const double issueS = 10.0 + (seq - 1) * 0.1;
    const auto cmd = MakeValidCmd(seq, -0.5f * seq, 2.0f * seq, issueS);
    const auto fwd = gw.ForwardDrivingCommand(cmd, cHal);
    EXPECT_TRUE(fwd.forwarded);
    EXPECT_EQ(zoneFw.Step(zHal), 1);

    CanFdFrame24 rx{};
    EXPECT_TRUE(aNet.PollZoneCanFd(&rx));
    const auto dec = actFw.OnDrivingCommandFrame(rx, issueS + 0.02, aOut);
    EXPECT_TRUE(dec.accepted && dec.crcOk);
  }
  EXPECT_EQ(fabric.bb_tx_count, 3u);
  EXPECT_EQ(fabric.direct_tx_count, 0u);  // REQ-EE-003: direct link never touched
  EXPECT_EQ(aOut.applied.size(), 3u);

  // REQ-EE-007: corrupted command passed through central + zone MUST NOT have
  // its CRC recomputed in transit; actuation ECU must detect kCorruption.
  auto badCmd = MakeValidCmd(4u, -1.0f, 5.0f, 10.3);
  badCmd.checkValue ^= 0x000000FFu;
  EXPECT_TRUE(gw.ForwardDrivingCommand(badCmd, cHal).forwarded);
  EXPECT_EQ(zoneFw.Step(zHal), 1);
  CanFdFrame24 badRx{};
  EXPECT_TRUE(aNet.PollZoneCanFd(&badRx));
  const auto badDec = actFw.OnDrivingCommandFrame(badRx, 10.32, aOut);
  EXPECT_TRUE(!badDec.accepted && !badDec.crcOk);
  EXPECT_EQ(badDec.dropReason, CommandDropReason::kCorruption);
  // REQ-EE-008: nothing applied for rejected command; reference stays at 3.
  EXPECT_EQ(aOut.applied.size(), 3u);
  EXPECT_EQ(actFw.ReferenceSequence(), 3u);
}

void TestDirectRouteExclusivity() {
  MockFabric fabric;
  MockCentralHAL cHal(fabric);
  MockZoneHAL zHal(fabric);
  MockActuationNetHAL aNet(fabric);
  MockActuationOutputHAL aOut;

  EENetworkIdentityRecorderService idRec(
      RouteKind::kDirectLinkRoute, 0xCAFEBABEu, "feedface");
  EENetworkGatewayService gw(RouteKind::kDirectLinkRoute);
  EEZoneGatewayFirmware zoneFw({1, 1, 1, 1, 1, 1, 1, 1}, {2, 2, 2, 2, 2, 2, 2, 2});
  EEActuationControlFirmware actFw({3, 3, 3, 3, 3, 3, 3, 3}, {4, 4, 4, 4, 4, 4, 4, 4}, 20.0);

  EXPECT_TRUE(idRec.SendStartupQueries(cHal));
  EXPECT_TRUE(zoneFw.Step(zHal) >= 1);
  EXPECT_EQ(actFw.PollStartupIdentity(aNet), 1);
  EXPECT_TRUE(idRec.PollStartupResponses(cHal));
  EXPECT_TRUE(idRec.IdentityReady().ready);
  gw.SetIdentityReady(idRec.IdentityReady());

  fabric.bb_tx_count = 0;
  fabric.direct_tx_count = 0;

  const auto cmd = MakeValidCmd(1u, 0.8f, -1.5f, 20.0);
  EXPECT_TRUE(gw.ForwardDrivingCommand(cmd, cHal).forwarded);
  EXPECT_EQ(fabric.bb_tx_count, 0u);      // REQ-EE-003: backbone untouched on direct route
  EXPECT_EQ(fabric.direct_tx_count, 1u);

  CanFdFrame24 rx{};
  EXPECT_TRUE(aNet.PollDirectCanFd(&rx));
  const auto dec = actFw.OnDrivingCommandFrame(rx, 20.015, aOut);
  EXPECT_TRUE(dec.accepted);
  EXPECT_EQ(aOut.applied.size(), 1u);
}

void TestActuationDetectionAndStopBoundaries() {
  MockActuationOutputHAL out;
  EEActuationControlFirmware fw({0}, {0}, 0.0);

  auto send = [&](const DrivingCommandEventPayload& cmd, double arrivalS) {
    CanFdFrame24 f{};
    f.canId = kDrivingCommandCanId;
    SerializeDrivingCommandLe(cmd, f.payload);
    return fw.OnDrivingCommandFrame(f, arrivalS, out);
  };

  // Seq 1 arrives at exact 100 ms age -> accepted.
  EXPECT_TRUE(send(MakeValidCmd(1u, 1.0f, 7.5f, 0.0), 0.100).accepted);
  // Repetition of seq 1 -> rejected, reference stays 1, nothing applied.
  const auto rep = send(MakeValidCmd(1u, 9.9f, 9.9f, 0.0), 0.120);
  EXPECT_TRUE(!rep.accepted && rep.dropReason == CommandDropReason::kRepetition);
  EXPECT_EQ(fw.ReferenceSequence(), 1u);
  EXPECT_EQ(out.applied.size(), 1u);

  // Seq 2 arrives at exact 200.0 ms after seq 1 arrival (0.100 + 0.200 = 0.300s)
  // with age 50 ms -> MUST STILL BE ACCEPTED (REQ-EE-009: strictly > 200 ms).
  const auto exact200 = send(MakeValidCmd(2u, -0.25f, 12.25f, 0.250), 0.300);
  EXPECT_TRUE(exact200.accepted && !fw.StopResponseLatched());
  EXPECT_EQ(out.applied.size(), 2u);

  // Seq 3 arrives 101 ms old -> rejected as kDelay, reference advances to 3.
  const auto stale = send(MakeValidCmd(3u, 0.0f, 0.0f, 0.300), 0.401);
  EXPECT_TRUE(!stale.accepted && stale.dropReason == CommandDropReason::kDelay);
  EXPECT_EQ(fw.ReferenceSequence(), 3u);

  // Seq 5 (skipping 4) -> rejected as kLoss, reference advances to 5.
  const auto loss = send(MakeValidCmd(5u, 0.0f, 0.0f, 0.450), 0.460);
  EXPECT_TRUE(!loss.accepted && loss.dropReason == CommandDropReason::kLoss);
  EXPECT_EQ(fw.ReferenceSequence(), 5u);

  // Watchdog at exact 200.0 ms after last valid arrival (0.300 + 0.200 = 0.500s) -> NOT triggered.
  EXPECT_TRUE(!fw.TickWatchdog(0.500, out));
  EXPECT_TRUE(!fw.StopResponseLatched());

  // Watchdog at 201.0 ms (> 200 ms) -> MUST latch stop response at -4.0 m/s^2 holding 12.25 deg!
  EXPECT_TRUE(fw.TickWatchdog(0.501, out));
  EXPECT_TRUE(fw.StopResponseLatched());
  EXPECT_EQ(out.applied.size(), 3u);
  EXPECT_EQ(out.applied.back().mode, ActuationOutputMode::kStopResponse);
  EXPECT_NEAR(out.applied.back().accelerationMps2, -4.0f, 1e-5);
  EXPECT_NEAR(out.applied.back().steeringAngleDeg, 12.25f, 1e-5);

  // Valid seq 6 arriving after stop latch MUST be ignored permanently (REQ-EE-009).
  const auto afterStop = send(MakeValidCmd(6u, 2.0f, -5.0f, 0.520), 0.540);
  EXPECT_TRUE(!afterStop.accepted && afterStop.dropReason == CommandDropReason::kAfterStopResponse);
  EXPECT_EQ(out.applied.size(), 3u);
}

void TestStopResponseWithZeroPriorValidCommands() {
  MockActuationOutputHAL out;
  EEActuationControlFirmware fw({0}, {0}, 5.0);
  EXPECT_TRUE(!fw.TickWatchdog(5.200, out));
  EXPECT_TRUE(fw.TickWatchdog(5.205, out));
  EXPECT_TRUE(fw.StopResponseLatched());
  EXPECT_EQ(out.applied.size(), 1u);
  EXPECT_EQ(out.applied[0].mode, ActuationOutputMode::kStopResponse);
  EXPECT_NEAR(out.applied[0].accelerationMps2, -4.0f, 1e-5);
  EXPECT_NEAR(out.applied[0].steeringAngleDeg, 0.0f, 1e-5);  // REQ-EE-009: 0 deg when none applied
  EXPECT_EQ(out.applied[0].sourceSequenceCount, 0u);
}

}  // namespace

int main() {
  TestCrc32AndS1Vector();
  TestIeee1722RoundTripAndRejection();
  TestZoneRouteEndToEndAndZeroRecompute();
  TestDirectRouteExclusivity();
  TestActuationDetectionAndStopBoundaries();
  TestStopResponseWithZeroPriorValidCommands();
  if (g_failures > 0) {
    std::fprintf(stderr, "TOTAL FAILURES: %d\n", g_failures);
    return 1;
  }
  std::printf("ALL EE C++20 NODE TESTS PASSED\n");
  return 0;
}
