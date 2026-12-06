// DE4SDV timed virtual E/E bench (INC-EE-002): IEEE 802.1AS Ethernet sync,
// AUTOSAR-style CanTSyn CAN FD sync, competing background frame contract, and
// deterministic per-node software clock servo.
//
// Authoritative configuration file for clockSyncConfigRole (REQ-EE-023).
// Driving-command wire layout is reused directly without copy from
// implementation/ee-architecture-bench/contracts/include/de4sdv/ee_bench/driving_command.h.
#pragma once

#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>

#include "de4sdv/ee_bench/driving_command.h"

namespace de4sdv::ee_timed_bench {

// CAN FD identifiers matching eeTimedBenchRuntimeTopology.clockSyncProfile.
inline constexpr std::uint32_t kDrivingCommandCanId = de4sdv::ee_bench::kDrivingCommandCanId;  // 0x123 (291)
inline constexpr std::uint32_t kCanTSynSyncCanId = 0x080u;      // 128
inline constexpr std::uint32_t kCanTSynFollowUpCanId = 0x081u;  // 129

// Timing & validity bounds matching Phase 5 REQ-EE-016..022 and clockSyncProfile.
inline constexpr double kMaxShapedCarriageDelayMs = 20.0;
inline constexpr double kMaxDelaySpreadMs = 5.0;
inline constexpr double kMaxClockOffsetToleranceMs = 5.0;
inline constexpr double kInjectedClockOffsetMs = 150.0;
inline constexpr double kCommandAgeMinMs = -5.0;
inline constexpr double kCommandAgeMaxMs = 100.0;
inline constexpr double kStopAbsenceThresholdMs = 200.0;
inline constexpr double kStopOnsetCeilingMs = 300.0;
inline constexpr float kStopResponseDecelerationMps2 = -4.0f;
inline constexpr float kStopResponseDefaultSteeringDeg = 0.0f;

// IEEE 802.1Q VLAN PCP priority classes (high priority vs background).
inline constexpr std::uint8_t kVlanHighPriorityPcp = 6u;
inline constexpr std::uint8_t kVlanBackgroundPcp = 0u;
inline constexpr std::uint16_t kEthernetVlanId = 100u;

// ─── IEEE 802.1AS (gPTP-style) Ethernet clock-sync packet (32 bytes) ───
inline constexpr std::size_t kEthernetClockSyncPacketSize = 32u;
inline constexpr std::uint32_t kEthernetClockSyncMagic = 0x38303241u;  // "802A"
inline constexpr std::uint8_t kClockSyncMsgSync = 1u;
inline constexpr std::uint8_t kClockSyncMsgFollowUp = 2u;

struct EthernetClockSyncPacket {
  std::uint8_t msgType = kClockSyncMsgSync;
  std::uint8_t domainId = 0u;
  std::uint16_t sequenceId = 0u;
  std::int64_t masterMonotonicNs = 0;
  std::int64_t masterSimTimeNs = 0;
};

inline std::array<std::uint8_t, kEthernetClockSyncPacketSize> EncodeEthernetClockSync(
    const EthernetClockSyncPacket& pkt) {
  std::array<std::uint8_t, kEthernetClockSyncPacketSize> wire{};
  de4sdv::ee_bench::detail::PutLe32(wire.data(), kEthernetClockSyncMagic);
  wire[4] = pkt.msgType;
  wire[5] = pkt.domainId;
  wire[6] = static_cast<std::uint8_t>(pkt.sequenceId & 0xFFu);
  wire[7] = static_cast<std::uint8_t>((pkt.sequenceId >> 8) & 0xFFu);
  de4sdv::ee_bench::detail::PutLe64(wire.data() + 8, static_cast<std::uint64_t>(pkt.masterMonotonicNs));
  de4sdv::ee_bench::detail::PutLe64(wire.data() + 16, static_cast<std::uint64_t>(pkt.masterSimTimeNs));
  // [24..27] reserved zero
  const std::uint32_t crc = de4sdv::ee_bench::Crc32Ieee8023(wire.data(), 28u);
  de4sdv::ee_bench::detail::PutLe32(wire.data() + 28, crc);
  return wire;
}

inline bool DecodeEthernetClockSync(const std::uint8_t* wire,
                                    std::size_t size,
                                    EthernetClockSyncPacket* out) {
  if (wire == nullptr || out == nullptr || size != kEthernetClockSyncPacketSize) return false;
  if (de4sdv::ee_bench::detail::GetLe32(wire) != kEthernetClockSyncMagic) return false;
  const std::uint32_t expected = de4sdv::ee_bench::Crc32Ieee8023(wire, 28u);
  const std::uint32_t actual = de4sdv::ee_bench::detail::GetLe32(wire + 28);
  if (expected != actual) return false;
  if (wire[4] != kClockSyncMsgSync && wire[4] != kClockSyncMsgFollowUp) return false;
  out->msgType = wire[4];
  out->domainId = wire[5];
  out->sequenceId = static_cast<std::uint16_t>(wire[6] | (static_cast<std::uint16_t>(wire[7]) << 8));
  out->masterMonotonicNs = static_cast<std::int64_t>(de4sdv::ee_bench::detail::GetLe64(wire + 8));
  out->masterSimTimeNs = static_cast<std::int64_t>(de4sdv::ee_bench::detail::GetLe64(wire + 16));
  return true;
}

// ─── AUTOSAR-style CanTSyn Sync/Follow-Up CAN FD frame (24-byte payload) ───
inline constexpr std::uint32_t kCanTSynMagic = 0x43545359u;  // "CTSY"

struct CanTSynFrame {
  std::uint8_t msgType = kClockSyncMsgSync;
  std::uint8_t domainId = 0u;
  std::uint16_t sequenceId = 0u;
  std::int64_t masterSimTimeNs = 0;
  std::int32_t propagationDelayNs = 0;
};

inline de4sdv::ee_bench::CanFdFrame24 EncodeCanTSynFrame(const CanTSynFrame& msg) {
  de4sdv::ee_bench::CanFdFrame24 frame{};
  frame.canId = (msg.msgType == kClockSyncMsgFollowUp) ? kCanTSynFollowUpCanId : kCanTSynSyncCanId;
  frame.flags = 0x05u;  // CANFD_FDF | CANFD_BRS
  de4sdv::ee_bench::detail::PutLe32(frame.payload, kCanTSynMagic);
  frame.payload[4] = msg.msgType;
  frame.payload[5] = msg.domainId;
  frame.payload[6] = static_cast<std::uint8_t>(msg.sequenceId & 0xFFu);
  frame.payload[7] = static_cast<std::uint8_t>((msg.sequenceId >> 8) & 0xFFu);
  de4sdv::ee_bench::detail::PutLe64(frame.payload + 8, static_cast<std::uint64_t>(msg.masterSimTimeNs));
  de4sdv::ee_bench::detail::PutLe32(frame.payload + 16, static_cast<std::uint32_t>(msg.propagationDelayNs));
  const std::uint32_t crc = de4sdv::ee_bench::Crc32Ieee8023(frame.payload, 20u);
  de4sdv::ee_bench::detail::PutLe32(frame.payload + 20, crc);
  return frame;
}

inline bool DecodeCanTSynFrame(const de4sdv::ee_bench::CanFdFrame24& frame, CanTSynFrame* out) {
  if (out == nullptr) return false;
  if (frame.canId != kCanTSynSyncCanId && frame.canId != kCanTSynFollowUpCanId) return false;
  if (de4sdv::ee_bench::detail::GetLe32(frame.payload) != kCanTSynMagic) return false;
  const std::uint32_t expected = de4sdv::ee_bench::Crc32Ieee8023(frame.payload, 20u);
  const std::uint32_t actual = de4sdv::ee_bench::detail::GetLe32(frame.payload + 20);
  if (expected != actual) return false;
  const std::uint8_t msg_type = frame.payload[4];
  if (msg_type == kClockSyncMsgSync && frame.canId != kCanTSynSyncCanId) return false;
  if (msg_type == kClockSyncMsgFollowUp && frame.canId != kCanTSynFollowUpCanId) return false;
  out->msgType = msg_type;
  out->domainId = frame.payload[5];
  out->sequenceId = static_cast<std::uint16_t>(
      frame.payload[6] | (static_cast<std::uint16_t>(frame.payload[7]) << 8));
  out->masterSimTimeNs = static_cast<std::int64_t>(de4sdv::ee_bench::detail::GetLe64(frame.payload + 8));
  out->propagationDelayNs = static_cast<std::int32_t>(de4sdv::ee_bench::detail::GetLe32(frame.payload + 16));
  return true;
}

// ─── Competing background Ethernet frame header (24-byte prefix of 1400-byte UDP payload) ───
inline constexpr std::uint32_t kBackgroundFrameMagic = 0x42474C44u;  // "BGLD"
inline constexpr std::size_t kBackgroundFrameHeaderSize = 24u;
inline constexpr std::size_t kDefaultBackgroundFrameBytes = 1400u;
inline constexpr std::uint8_t kBackgroundKindSteady = 1u;
inline constexpr std::uint8_t kBackgroundKindBurst = 2u;

struct TimedBackgroundHeader {
  std::uint8_t kind = kBackgroundKindSteady;
  std::uint8_t vlanPcp = kVlanBackgroundPcp;
  std::uint16_t payloadBytes = static_cast<std::uint16_t>(kDefaultBackgroundFrameBytes);
  std::uint32_t sequenceId = 0u;
  std::int64_t txMonotonicNs = 0;
};

inline void EncodeBackgroundHeader(const TimedBackgroundHeader& hdr, std::uint8_t out[24]) {
  de4sdv::ee_bench::detail::PutLe32(out, kBackgroundFrameMagic);
  out[4] = hdr.kind;
  out[5] = hdr.vlanPcp;
  out[6] = static_cast<std::uint8_t>(hdr.payloadBytes & 0xFFu);
  out[7] = static_cast<std::uint8_t>((hdr.payloadBytes >> 8) & 0xFFu);
  de4sdv::ee_bench::detail::PutLe32(out + 8, hdr.sequenceId);
  de4sdv::ee_bench::detail::PutLe64(out + 12, static_cast<std::uint64_t>(hdr.txMonotonicNs));
  const std::uint32_t crc = de4sdv::ee_bench::Crc32Ieee8023(out, 20u);
  de4sdv::ee_bench::detail::PutLe32(out + 20, crc);
}

inline bool DecodeBackgroundHeader(const std::uint8_t* wire,
                                   std::size_t size,
                                   TimedBackgroundHeader* out) {
  if (wire == nullptr || out == nullptr || size < kBackgroundFrameHeaderSize) return false;
  if (de4sdv::ee_bench::detail::GetLe32(wire) != kBackgroundFrameMagic) return false;
  const std::uint32_t expected = de4sdv::ee_bench::Crc32Ieee8023(wire, 20u);
  const std::uint32_t actual = de4sdv::ee_bench::detail::GetLe32(wire + 20);
  if (expected != actual) return false;
  out->kind = wire[4];
  out->vlanPcp = wire[5];
  out->payloadBytes = static_cast<std::uint16_t>(wire[6] | (static_cast<std::uint16_t>(wire[7]) << 8));
  out->sequenceId = de4sdv::ee_bench::detail::GetLe32(wire + 8);
  out->txMonotonicNs = static_cast<std::int64_t>(de4sdv::ee_bench::detail::GetLe64(wire + 12));
  return true;
}

// ─── Per-node software clock servo (System 1 discipline + separated System 2 fault hook) ───
class SoftwareClockServo {
 public:
  explicit SoftwareClockServo(double crystalDriftPpm = 250.0,
                              double initialEpochSimTimeS = 0.0,
                              double initialHostMonoS = 0.0)
      : drift_ppm_(crystalDriftPpm),
        anchor_host_mono_s_(initialHostMonoS),
        anchor_local_sim_s_(initialEpochSimTimeS) {}

  // System 1 local node clock reading at current host monotonic instant.
  double LocalSimTimeS(double hostMonoS) const {
    const double elapsed = hostMonoS - anchor_host_mono_s_;
    const double drifted = anchor_local_sim_s_ + elapsed * (1.0 + drift_ppm_ * 1e-6);
    return drifted + injected_offset_s_;
  }

  // Offset relative to the central computer master time base (ms).
  double OffsetMs(double hostMonoS, double masterSimTimeS) const {
    return (LocalSimTimeS(hostMonoS) - masterSimTimeS) * 1000.0;
  }

  // System 1 sync update from a verified 802.1AS or CanTSyn Sync/Follow-Up pair.
  // Ignored while System 2 holds an active SC-EE-011 clock-offset fault injection.
  bool OnSyncUpdate(double rxHostMonoS, double masterSimTimeS, double pathDelayS = 0.0) {
    if (!std::isfinite(rxHostMonoS) || !std::isfinite(masterSimTimeS) || !std::isfinite(pathDelayS)) {
      return false;
    }
    if (!sync_enabled_ || injection_active_) {
      return false;
    }
    anchor_host_mono_s_ = rxHostMonoS;
    anchor_local_sim_s_ = masterSimTimeS + pathDelayS;
    ++sync_updates_applied_;
    return true;
  }

  void SetSyncEnabled(bool enabled) { sync_enabled_ = enabled; }
  bool SyncEnabled() const { return sync_enabled_; }

  // System 2 testbed fault-injection control (strictly outside System 1 per REQ-EE-011):
  // holds a constant beyond-tolerance offset (e.g. +0.150 s or -0.150 s) for the
  // remainder of an SC-EE-011 run.
  void InjectSystem2ClockOffsetMs(double offsetMs, double atHostMonoS) {
    // Re-anchor current local reading before freezing sync updates and applying the step.
    const double current = LocalSimTimeS(atHostMonoS) - injected_offset_s_;
    anchor_host_mono_s_ = atHostMonoS;
    anchor_local_sim_s_ = current;
    injected_offset_s_ = offsetMs / 1000.0;
    injection_active_ = true;
  }

  void ClearSystem2ClockOffset() {
    injected_offset_s_ = 0.0;
    injection_active_ = false;
  }

  bool InjectionActive() const { return injection_active_; }
  double InjectedOffsetMs() const { return injected_offset_s_ * 1000.0; }
  std::uint64_t SyncUpdatesApplied() const { return sync_updates_applied_; }

 private:
  double drift_ppm_ = 250.0;
  double anchor_host_mono_s_ = 0.0;
  double anchor_local_sim_s_ = 0.0;
  double injected_offset_s_ = 0.0;
  bool sync_enabled_ = true;
  bool injection_active_ = false;
  std::uint64_t sync_updates_applied_ = 0;
};

}  // namespace de4sdv::ee_timed_bench
