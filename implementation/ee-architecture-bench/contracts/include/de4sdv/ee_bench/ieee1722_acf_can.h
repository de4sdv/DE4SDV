// DE4SDV E/E architecture bench (INC-EE-001): IEEE 1722 NTSCF + ACF_CAN
// encapsulation for carrying one unchanged 24-byte CAN FD frame over the
// Ethernet backbone between central computer and actuation zone controller.
#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>

#include "de4sdv/ee_bench/driving_command.h"

namespace de4sdv::ee_bench {

inline constexpr std::size_t kIeee1722AcfCanPacketSize = 44;
inline constexpr std::uint8_t kIeee1722SubtypeNtscf = 0x82u;
inline constexpr std::uint8_t kAcfMsgTypeCan = 0x01u;
inline constexpr std::uint8_t kActuationZoneBusId = 0x01u;
inline constexpr std::uint16_t kDefaultIeee1722UdpPort = 17220u;

struct Ieee1722AcfCanPacket {
  std::uint8_t sequenceNum = 0;
  std::uint8_t busId = kActuationZoneBusId;
  CanFdFrame24 frame{};
};

// Encodes one 44-byte IEEE 1722 NTSCF + ACF_CAN packet:
//   [0..11]  NTSCF header: subtype=0x82, sv/ver=0, ntscf_data_length=32,
//            seq_num, stream_id=0xDE45D700000001
//   [12..19] ACF_CAN header: msg_type=CAN(1), length_quadlets=8 (32 B),
//            flags (FDF|BRS), bus_id, big-endian 32-bit CAN ID
//   [20..43] Verbatim 24-byte CAN FD payload (zero recomputation of detection
//            parts per REQ-EE-007).
inline std::array<std::uint8_t, kIeee1722AcfCanPacketSize> EncodeIeee1722AcfCan(
    const Ieee1722AcfCanPacket& packet) {
  std::array<std::uint8_t, kIeee1722AcfCanPacketSize> wire{};
  wire[0] = kIeee1722SubtypeNtscf;
  wire[1] = 0x00u;
  constexpr std::uint16_t kNtscfDataLen = 32u;  // 8B ACF_CAN hdr + 24B payload
  wire[2] = static_cast<std::uint8_t>((kNtscfDataLen >> 8) & 0x07u);
  wire[3] = static_cast<std::uint8_t>(kNtscfDataLen & 0xFFu);
  wire[4] = packet.sequenceNum;
  wire[5] = 0xDEu;
  wire[6] = 0x45u;
  wire[7] = 0xD7u;
  wire[8] = 0x00u;
  wire[9] = 0x00u;
  wire[10] = 0x00u;
  wire[11] = packet.busId;

  wire[12] = static_cast<std::uint8_t>(kAcfMsgTypeCan << 1);
  wire[13] = 8u;  // 8 quadlets = 32 bytes
  wire[14] = packet.frame.flags;
  wire[15] = packet.busId;
  wire[16] = static_cast<std::uint8_t>((packet.frame.canId >> 24) & 0xFFu);
  wire[17] = static_cast<std::uint8_t>((packet.frame.canId >> 16) & 0xFFu);
  wire[18] = static_cast<std::uint8_t>((packet.frame.canId >> 8) & 0xFFu);
  wire[19] = static_cast<std::uint8_t>(packet.frame.canId & 0xFFu);

  std::memcpy(wire.data() + 20, packet.frame.payload, sizeof(packet.frame.payload));
  return wire;
}

inline bool DecodeIeee1722AcfCan(const std::uint8_t* wire,
                                 std::size_t size,
                                 Ieee1722AcfCanPacket* out) {
  if (wire == nullptr || out == nullptr || size != kIeee1722AcfCanPacketSize) {
    return false;
  }
  if (wire[0] != kIeee1722SubtypeNtscf || wire[1] != 0x00u) return false;
  const std::uint16_t ntscf_len =
      static_cast<std::uint16_t>(((wire[2] & 0x07u) << 8) | wire[3]);
  if (ntscf_len != 32u) return false;
  if (wire[5] != 0xDEu || wire[6] != 0x45u || wire[7] != 0xD7u) return false;
  if ((wire[12] >> 1) != kAcfMsgTypeCan || wire[13] != 8u) return false;
  if (wire[15] != wire[11]) return false;

  out->sequenceNum = wire[4];
  out->busId = wire[15];
  out->frame.flags = wire[14];
  out->frame.canId = (static_cast<std::uint32_t>(wire[16]) << 24) |
                     (static_cast<std::uint32_t>(wire[17]) << 16) |
                     (static_cast<std::uint32_t>(wire[18]) << 8) |
                     static_cast<std::uint32_t>(wire[19]);
  std::memcpy(out->frame.payload, wire + 20, sizeof(out->frame.payload));
  return true;
}

}  // namespace de4sdv::ee_bench
