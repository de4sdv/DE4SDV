// DE4SDV E/E architecture bench (INC-EE-001): concrete Linux POSIX/SocketCAN FD
// implementations of the Phase 8 local node-level HALs.
//
// Compiled on x86_64 Linux targets (de4sdv-ee-vm / containers). Pure node cores
// depend only on node_hals.h and compile/test on both macOS and Linux.
#pragma once

#ifdef __linux__

#include <arpa/inet.h>
#include <fcntl.h>
#include <linux/can.h>
#include <linux/can/raw.h>
#include <net/if.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>

#include <cstdio>
#include <cstring>
#include <string>

#include "de4sdv/ee_bench/ieee1722_acf_can.h"
#include "de4sdv/ee_bench/node_hals.h"

namespace de4sdv::ee_bench {

namespace linux_hal_detail {

inline int OpenNonBlockingUdp(const std::string& bindIp, std::uint16_t bindPort) {
  int fd = ::socket(AF_INET, SOCK_DGRAM, 0);
  if (fd < 0) return -1;
  int reuse = 1;
  ::setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &reuse, sizeof(reuse));
  if (bindPort > 0) {
    sockaddr_in addr{};
    addr.sin_family = AF_INET;
    addr.sin_port = htons(bindPort);
    if (bindIp.empty()) {
      addr.sin_addr.s_addr = INADDR_ANY;
    } else {
      ::inet_pton(AF_INET, bindIp.c_str(), &addr.sin_addr);
    }
    if (::bind(fd, reinterpret_cast<sockaddr*>(&addr), sizeof(addr)) < 0) {
      ::close(fd);
      return -1;
    }
  }
  const int flags = ::fcntl(fd, F_GETFL, 0);
  ::fcntl(fd, F_SETFL, flags | O_NONBLOCK);
  return fd;
}

inline int OpenNonBlockingCanFd(const std::string& iface) {
  if (iface.empty()) return -1;
  int fd = ::socket(PF_CAN, SOCK_RAW, CAN_RAW);
  if (fd < 0) return -1;
  int enableFd = 1;
  if (::setsockopt(fd, SOL_CAN_RAW, CAN_RAW_FD_FRAMES, &enableFd, sizeof(enableFd)) < 0) {
    ::close(fd);
    return -1;
  }
  ifreq ifr{};
  std::strncpy(ifr.ifr_name, iface.c_str(), IFNAMSIZ - 1);
  if (::ioctl(fd, SIOCGIFINDEX, &ifr) < 0) {
    ::close(fd);
    return -1;
  }
  sockaddr_can addr{};
  addr.can_family = AF_CAN;
  addr.can_ifindex = ifr.ifr_ifindex;
  if (::bind(fd, reinterpret_cast<sockaddr*>(&addr), sizeof(addr)) < 0) {
    ::close(fd);
    return -1;
  }
  const int flags = ::fcntl(fd, F_GETFL, 0);
  ::fcntl(fd, F_SETFL, flags | O_NONBLOCK);
  return fd;
}

inline bool SendCanFd24(int fd, const CanFdFrame24& frame) {
  if (fd < 0) return false;
  canfd_frame raw{};
  raw.can_id = frame.canId;
  raw.len = sizeof(frame.payload);
  raw.flags = frame.flags;
  std::memcpy(raw.data, frame.payload, sizeof(frame.payload));
  return ::write(fd, &raw, CANFD_MTU) == static_cast<ssize_t>(CANFD_MTU);
}

inline bool PollCanFd24(int fd, CanFdFrame24* out) {
  if (fd < 0 || out == nullptr) return false;
  canfd_frame raw{};
  const ssize_t n = ::read(fd, &raw, CANFD_MTU);
  if (n != static_cast<ssize_t>(CANFD_MTU) || raw.len != sizeof(out->payload)) {
    return false;
  }
  out->canId = raw.can_id;
  out->flags = raw.flags;
  std::memcpy(out->payload, raw.data, sizeof(out->payload));
  return true;
}

inline bool SendIeee1722Udp(int fd, const sockaddr_in& dst, const Ieee1722AcfCanPacket& pkt) {
  if (fd < 0) return false;
  const auto wire = EncodeIeee1722AcfCan(pkt);
  return ::sendto(fd, wire.data(), wire.size(), 0,
                  reinterpret_cast<const sockaddr*>(&dst), sizeof(dst)) ==
         static_cast<ssize_t>(wire.size());
}

inline bool PollIeee1722Udp(int fd, Ieee1722AcfCanPacket* out) {
  if (fd < 0 || out == nullptr) return false;
  std::uint8_t buf[128]{};
  const ssize_t n = ::recvfrom(fd, buf, sizeof(buf), 0, nullptr, nullptr);
  if (n != static_cast<ssize_t>(kIeee1722AcfCanPacketSize)) return false;
  return DecodeIeee1722AcfCan(buf, static_cast<std::size_t>(n), out);
}

}  // namespace linux_hal_detail

class LinuxCentralNetworkHAL final : public EECentralNetworkHAL {
 public:
  LinuxCentralNetworkHAL(const std::string& localBindIp,
                         std::uint16_t localBindPort,
                         const std::string& zoneDstIp,
                         std::uint16_t zoneDstPort,
                         const std::string& directCanIface) {
    udp_fd_ = linux_hal_detail::OpenNonBlockingUdp(localBindIp, localBindPort);
    zone_dst_.sin_family = AF_INET;
    zone_dst_.sin_port = htons(zoneDstPort);
    ::inet_pton(AF_INET, zoneDstIp.c_str(), &zone_dst_.sin_addr);
    direct_can_fd_ = linux_hal_detail::OpenNonBlockingCanFd(directCanIface);
  }
  ~LinuxCentralNetworkHAL() override {
    if (udp_fd_ >= 0) ::close(udp_fd_);
    if (direct_can_fd_ >= 0) ::close(direct_can_fd_);
  }

  bool ok() const { return udp_fd_ >= 0; }
  bool directCanOk() const { return direct_can_fd_ >= 0; }

  bool SendBackboneIeee1722(const Ieee1722AcfCanPacket& packet) override {
    return linux_hal_detail::SendIeee1722Udp(udp_fd_, zone_dst_, packet);
  }
  bool SendDirectCanFd(const CanFdFrame24& frame) override {
    return linux_hal_detail::SendCanFd24(direct_can_fd_, frame);
  }
  bool PollBackboneIeee1722(Ieee1722AcfCanPacket* out) override {
    return linux_hal_detail::PollIeee1722Udp(udp_fd_, out);
  }
  bool PollDirectCanFd(CanFdFrame24* out) override {
    return linux_hal_detail::PollCanFd24(direct_can_fd_, out);
  }

 private:
  int udp_fd_ = -1;
  int direct_can_fd_ = -1;
  sockaddr_in zone_dst_{};
};

class LinuxZoneNetworkHAL final : public EEZoneNetworkHAL {
 public:
  LinuxZoneNetworkHAL(const std::string& bindIp,
                      std::uint16_t bindPort,
                      const std::string& centralReplyIp,
                      std::uint16_t centralReplyPort,
                      const std::string& zoneCanIface) {
    udp_fd_ = linux_hal_detail::OpenNonBlockingUdp(bindIp, bindPort);
    central_dst_.sin_family = AF_INET;
    central_dst_.sin_port = htons(centralReplyPort);
    ::inet_pton(AF_INET, centralReplyIp.c_str(), &central_dst_.sin_addr);
    zone_can_fd_ = linux_hal_detail::OpenNonBlockingCanFd(zoneCanIface);
  }
  ~LinuxZoneNetworkHAL() override {
    if (udp_fd_ >= 0) ::close(udp_fd_);
    if (zone_can_fd_ >= 0) ::close(zone_can_fd_);
  }

  bool ok() const { return udp_fd_ >= 0 && zone_can_fd_ >= 0; }

  bool PollBackboneIeee1722(Ieee1722AcfCanPacket* out) override {
    return linux_hal_detail::PollIeee1722Udp(udp_fd_, out);
  }
  bool SendBackboneIeee1722(const Ieee1722AcfCanPacket& packet) override {
    return linux_hal_detail::SendIeee1722Udp(udp_fd_, central_dst_, packet);
  }
  bool SendZoneCanFd(const CanFdFrame24& frame) override {
    return linux_hal_detail::SendCanFd24(zone_can_fd_, frame);
  }
  bool PollZoneCanFd(CanFdFrame24* out) override {
    return linux_hal_detail::PollCanFd24(zone_can_fd_, out);
  }

 private:
  int udp_fd_ = -1;
  int zone_can_fd_ = -1;
  sockaddr_in central_dst_{};
};

class LinuxActuationNetworkHAL final : public EEActuationNetworkHAL {
 public:
  LinuxActuationNetworkHAL(const std::string& zoneCanIface,
                           const std::string& directCanIface) {
    zone_fd_ = linux_hal_detail::OpenNonBlockingCanFd(zoneCanIface);
    direct_fd_ = linux_hal_detail::OpenNonBlockingCanFd(directCanIface);
  }
  ~LinuxActuationNetworkHAL() override {
    if (zone_fd_ >= 0) ::close(zone_fd_);
    if (direct_fd_ >= 0) ::close(direct_fd_);
  }

  bool ok() const { return zone_fd_ >= 0 || direct_fd_ >= 0; }

  bool PollZoneCanFd(CanFdFrame24* out) override {
    return linux_hal_detail::PollCanFd24(zone_fd_, out);
  }
  bool PollDirectCanFd(CanFdFrame24* out) override {
    return linux_hal_detail::PollCanFd24(direct_fd_, out);
  }
  bool SendZoneCanFd(const CanFdFrame24& frame) override {
    return linux_hal_detail::SendCanFd24(zone_fd_, frame);
  }
  bool SendDirectCanFd(const CanFdFrame24& frame) override {
    return linux_hal_detail::SendCanFd24(direct_fd_, frame);
  }

 private:
  int zone_fd_ = -1;
  int direct_fd_ = -1;
};

class JsonlActuationOutputHAL final : public EEActuationOutputHAL {
 public:
  explicit JsonlActuationOutputHAL(std::FILE* out) : out_(out) {}

  bool ApplyMotionSetpoint(const EESwActuatorMotionSetpoint& sp) override {
    if (out_ == nullptr) return false;
    const char* modeStr =
        (sp.mode == ActuationOutputMode::kStopResponse) ? "stop_response" : "valid_command";
    std::fprintf(
        out_,
        "{\"event\":\"out.motion_setpoint\",\"mode\":\"%s\",\"sim_s\":%.6f,"
        "\"seq\":%u,\"acceleration\":%.6f,\"steeringAngle\":%.6f}\n",
        modeStr, sp.appliedSimTimeS, sp.sourceSequenceCount,
        static_cast<double>(sp.accelerationMps2), static_cast<double>(sp.steeringAngleDeg));
    std::fflush(out_);
    return true;
  }

 private:
  std::FILE* out_ = nullptr;
};

}  // namespace de4sdv::ee_bench

#endif  // __linux__
