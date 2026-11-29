// DE4SDV E/E architecture bench (INC-EE-001): driving-command payload contract.
//
// Matches implementation/driver-assistance-bench/interfaces/include/de4sdv/
// driver_assistance/payloads.h byte-for-byte (24-byte DrivingCommandEventPayload
// and IEEE 802.3 CRC32 DrivingCommandCheckValue). Kept self-contained so the
// E/E bench builds standalone or inside the Eclipse S-CORE overlay; unit tests
// assert exact layout and CRC32 parity with the driver-assistance header.
#pragma once

#include <cstddef>
#include <cstdint>
#include <cstring>
#include <type_traits>

namespace de4sdv::ee_bench {

inline std::uint32_t Crc32Ieee8023(const std::uint8_t* data, std::size_t size) {
  std::uint32_t crc = 0xFFFFFFFFu;
  for (std::size_t i = 0; i < size; ++i) {
    crc ^= data[i];
    for (int bit = 0; bit < 8; ++bit) {
      crc = (crc >> 1) ^ (0xEDB88320u & (0u - (crc & 1u)));
    }
  }
  return crc ^ 0xFFFFFFFFu;
}

// MAP-DRIVING-DA-COMMAND / MAP-EE-CAN-FRAME: 24-byte driving command carried
// verbatim inside one 24-byte CAN FD frame (DLC=12) and inside one IEEE 1722
// ACF_CAN packet on the Ethernet backbone.
struct DrivingCommandEventPayload {
  float acceleration;           // m/s^2, negative decelerates
  float steeringAngle;          // degrees, positive to the left
  double issueTime;             // simulation s
  std::uint32_t sequenceCount;  // monotonic >= 1 in each run
  std::uint32_t checkValue;     // IEEE 802.3 CRC32 over first 20 LE bytes
};

static_assert(std::is_standard_layout_v<DrivingCommandEventPayload>);
static_assert(std::is_trivially_copyable_v<DrivingCommandEventPayload>);
static_assert(sizeof(DrivingCommandEventPayload) == 24);
static_assert(offsetof(DrivingCommandEventPayload, acceleration) == 0);
static_assert(offsetof(DrivingCommandEventPayload, steeringAngle) == 4);
static_assert(offsetof(DrivingCommandEventPayload, issueTime) == 8);
static_assert(offsetof(DrivingCommandEventPayload, sequenceCount) == 16);
static_assert(offsetof(DrivingCommandEventPayload, checkValue) == 20);

namespace detail {
inline void PutLe32(std::uint8_t* out, std::uint32_t v) {
  for (int i = 0; i < 4; ++i) out[i] = static_cast<std::uint8_t>(v >> (8 * i));
}
inline void PutLe64(std::uint8_t* out, std::uint64_t v) {
  for (int i = 0; i < 8; ++i) out[i] = static_cast<std::uint8_t>(v >> (8 * i));
}
inline std::uint32_t GetLe32(const std::uint8_t* in) {
  return static_cast<std::uint32_t>(in[0]) |
         (static_cast<std::uint32_t>(in[1]) << 8) |
         (static_cast<std::uint32_t>(in[2]) << 16) |
         (static_cast<std::uint32_t>(in[3]) << 24);
}
inline std::uint64_t GetLe64(const std::uint8_t* in) {
  std::uint64_t v = 0;
  for (int i = 0; i < 8; ++i) v |= static_cast<std::uint64_t>(in[i]) << (8 * i);
  return v;
}
}  // namespace detail

inline std::uint32_t DrivingCommandCheckValue(const DrivingCommandEventPayload& p) {
  std::uint8_t bytes[20];
  std::uint32_t a = 0;
  std::uint32_t s = 0;
  std::uint64_t t = 0;
  std::memcpy(&a, &p.acceleration, sizeof(a));
  std::memcpy(&s, &p.steeringAngle, sizeof(s));
  std::memcpy(&t, &p.issueTime, sizeof(t));
  detail::PutLe32(bytes, a);
  detail::PutLe32(bytes + 4, s);
  detail::PutLe64(bytes + 8, t);
  detail::PutLe32(bytes + 16, p.sequenceCount);
  return Crc32Ieee8023(bytes, sizeof(bytes));
}

inline void SerializeDrivingCommandLe(const DrivingCommandEventPayload& p, std::uint8_t out[24]) {
  std::uint32_t a = 0;
  std::uint32_t s = 0;
  std::uint64_t t = 0;
  std::memcpy(&a, &p.acceleration, sizeof(a));
  std::memcpy(&s, &p.steeringAngle, sizeof(s));
  std::memcpy(&t, &p.issueTime, sizeof(t));
  detail::PutLe32(out, a);
  detail::PutLe32(out + 4, s);
  detail::PutLe64(out + 8, t);
  detail::PutLe32(out + 16, p.sequenceCount);
  detail::PutLe32(out + 20, p.checkValue);
}

inline DrivingCommandEventPayload DeserializeDrivingCommandLe(const std::uint8_t in[24]) {
  DrivingCommandEventPayload p{};
  const std::uint32_t a = detail::GetLe32(in);
  const std::uint32_t s = detail::GetLe32(in + 4);
  const std::uint64_t t = detail::GetLe64(in + 8);
  std::memcpy(&p.acceleration, &a, sizeof(a));
  std::memcpy(&p.steeringAngle, &s, sizeof(s));
  std::memcpy(&p.issueTime, &t, sizeof(t));
  p.sequenceCount = detail::GetLe32(in + 16);
  p.checkValue = detail::GetLe32(in + 20);
  return p;
}

// Raw 24-byte CAN FD frame (DLC=12) used across HAL boundaries so transit
// elements copy bytes verbatim without ever recomputing detection parts
// (REQ-EE-007).
struct CanFdFrame24 {
  std::uint32_t canId = 0;
  std::uint8_t flags = 0x05;  // CANFD_FDF | CANFD_BRS
  std::uint8_t payload[24]{};
};

inline constexpr std::uint32_t kDrivingCommandCanId = 0x123u;
inline constexpr std::uint32_t kIdentityQueryCanId = 0x701u;
inline constexpr std::uint32_t kIdentityResponseZoneCanId = 0x702u;
inline constexpr std::uint32_t kIdentityResponseActuationCanId = 0x703u;

}  // namespace de4sdv::ee_bench
