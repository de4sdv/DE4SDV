// DE4SDV timed virtual E/E bench (INC-EE-002): concrete Linux POSIX/SocketCAN FD
// implementations of the Phase 8 local node-level HALs with:
//   - SO_PRIORITY egress tagging (VLAN PCP 6 high-priority vs PCP 0 background)
//   - SO_TIMESTAMPING_SOFTWARE kernel packet receive timestamps
//   - Separate UDP ports per flow class (command, identity, clock sync, background)
//   - Linux SocketCAN FD (CANFD_MTU = 72)
//
// Compiled on x86_64 Linux targets (authorized Linux x86_64 bench host /
// containers). Pure node cores depend only on timed_node_hals.h and
// compile/test on both macOS and Linux.
#pragma once

#ifdef __linux__

#include <arpa/inet.h>
#include <fcntl.h>
#include <linux/can.h>
#include <linux/can/raw.h>
#include <linux/net_tstamp.h>
#include <net/if.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

#include "de4sdv/ee_bench/ieee1722_acf_can.h"
#include "de4sdv/ee_timed_bench/clock_sync_protocol.h"
#include "de4sdv/ee_timed_bench/timed_identity_protocol.h"
#include "de4sdv/ee_timed_bench/timed_node_hals.h"

namespace de4sdv::ee_timed_bench {

namespace linux_timed_hal_detail {

inline int OpenNonBlockingUdp(const std::string& bindIp,
                              std::uint16_t bindPort,
                              int soPriority = -1,
                              bool enableSwTimestamp = true) {
  int fd = ::socket(AF_INET, SOCK_DGRAM, 0);
  if (fd < 0) return -1;
  int reuse = 1;
  ::setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &reuse, sizeof(reuse));
  if (soPriority >= 0) {
    ::setsockopt(fd, SOL_SOCKET, SO_PRIORITY, &soPriority, sizeof(soPriority));
  }
  if (enableSwTimestamp) {
    // Enable RX software timestamping only (avoid SOF_TIMESTAMPING_TX_SOFTWARE
    // without MSG_ERRQUEUE draining, which would otherwise fill sk_error_queue).
    int tsFlags = SOF_TIMESTAMPING_SOFTWARE | SOF_TIMESTAMPING_RX_SOFTWARE;
    ::setsockopt(fd, SOL_SOCKET, SO_TIMESTAMPING, &tsFlags, sizeof(tsFlags));
  }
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

inline sockaddr_in MakeSockAddr(const std::string& ip, std::uint16_t port) {
  sockaddr_in addr{};
  addr.sin_family = AF_INET;
  addr.sin_port = htons(port);
  ::inet_pton(AF_INET, ip.c_str(), &addr.sin_addr);
  return addr;
}

inline bool SetSoPriority(int fd, std::uint8_t vlanPcp) {
  if (fd < 0) return false;
  int prio = static_cast<int>(vlanPcp);
  return ::setsockopt(fd, SOL_SOCKET, SO_PRIORITY, &prio, sizeof(prio)) == 0;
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

inline bool SendIeee1722Udp(int fd,
                           const sockaddr_in& dst,
                           const Ieee1722AcfCanPacket& pkt,
                           std::uint8_t vlanPcp) {
  if (fd < 0) return false;
  (void)SetSoPriority(fd, vlanPcp);
  const auto wire = de4sdv::ee_bench::EncodeIeee1722AcfCan(pkt);
  return ::sendto(fd, wire.data(), wire.size(), 0,
                  reinterpret_cast<const sockaddr*>(&dst), sizeof(dst)) ==
         static_cast<ssize_t>(wire.size());
}

inline bool PollIeee1722Udp(int fd, Ieee1722AcfCanPacket* out, std::int64_t* rxSwTsNs = nullptr) {
  if (fd < 0 || out == nullptr) return false;
  std::uint8_t buf[128]{};
  char cbuf[256]{};
  iovec iov{buf, sizeof(buf)};
  msghdr msg{};
  msg.msg_iov = &iov;
  msg.msg_iovlen = 1;
  msg.msg_control = cbuf;
  msg.msg_controllen = sizeof(cbuf);
  const ssize_t n = ::recvmsg(fd, &msg, 0);
  if (n != static_cast<ssize_t>(de4sdv::ee_bench::kIeee1722AcfCanPacketSize)) return false;
  if (rxSwTsNs != nullptr) {
    *rxSwTsNs = 0;
    for (cmsghdr* cmsg = CMSG_FIRSTHDR(&msg); cmsg != nullptr;
         cmsg = CMSG_NXTHDR(&msg, cmsg)) {
      if (cmsg->cmsg_level == SOL_SOCKET && cmsg->cmsg_type == SCM_TIMESTAMPING &&
          cmsg->cmsg_len >= CMSG_LEN(sizeof(timespec) * 3)) {
        const auto* ts = reinterpret_cast<const timespec*>(CMSG_DATA(cmsg));
        *rxSwTsNs = static_cast<std::int64_t>(ts[0].tv_sec) * 1000000000LL +
                    static_cast<std::int64_t>(ts[0].tv_nsec);
      }
    }
  }
  return de4sdv::ee_bench::DecodeIeee1722AcfCan(buf, static_cast<std::size_t>(n), out);
}

inline bool SendClockSyncUdp(int fd,
                             const sockaddr_in& dst,
                             const EthernetClockSyncPacket& pkt,
                             std::uint8_t vlanPcp) {
  if (fd < 0) return false;
  (void)SetSoPriority(fd, vlanPcp);
  const auto wire = EncodeEthernetClockSync(pkt);
  return ::sendto(fd, wire.data(), wire.size(), 0,
                  reinterpret_cast<const sockaddr*>(&dst), sizeof(dst)) ==
         static_cast<ssize_t>(wire.size());
}

inline bool PollClockSyncUdp(int fd, EthernetClockSyncPacket* out) {
  if (fd < 0 || out == nullptr) return false;
  std::uint8_t buf[64]{};
  const ssize_t n = ::recvfrom(fd, buf, sizeof(buf), 0, nullptr, nullptr);
  if (n != static_cast<ssize_t>(kEthernetClockSyncPacketSize)) return false;
  return DecodeEthernetClockSync(buf, static_cast<std::size_t>(n), out);
}

}  // namespace linux_timed_hal_detail

class LinuxTimedCentralNetworkHAL final : public EETimedCentralNetworkHAL {
 public:
  LinuxTimedCentralNetworkHAL(const std::string& localIp,
                              std::uint16_t cmdBindPort,
                              std::uint16_t identityBindPort,
                              const std::string& actZoneIp,
                              std::uint16_t actZoneCmdPort,
                              std::uint16_t actZoneIdPort,
                              std::uint16_t actZoneClockPort,
                              const std::string& otherZoneIp,
                              std::uint16_t otherZoneIdPort,
                              std::uint16_t otherZoneClockPort,
                              std::uint16_t otherZoneBgPort,
                              const std::string& directCanIface) {
    cmd_fd_ = linux_timed_hal_detail::OpenNonBlockingUdp(localIp, cmdBindPort, kVlanHighPriorityPcp);
    id_fd_ = linux_timed_hal_detail::OpenNonBlockingUdp(localIp, identityBindPort, kVlanHighPriorityPcp);
    sync_fd_ = linux_timed_hal_detail::OpenNonBlockingUdp(localIp, 0, kVlanHighPriorityPcp);
    bg_fd_ = linux_timed_hal_detail::OpenNonBlockingUdp(localIp, 0, kVlanBackgroundPcp);
    act_zone_cmd_dst_ = linux_timed_hal_detail::MakeSockAddr(actZoneIp, actZoneCmdPort);
    act_zone_id_dst_ = linux_timed_hal_detail::MakeSockAddr(actZoneIp, actZoneIdPort);
    act_zone_clock_dst_ = linux_timed_hal_detail::MakeSockAddr(actZoneIp, actZoneClockPort);
    other_zone_id_dst_ = linux_timed_hal_detail::MakeSockAddr(otherZoneIp, otherZoneIdPort);
    other_zone_clock_dst_ = linux_timed_hal_detail::MakeSockAddr(otherZoneIp, otherZoneClockPort);
    other_zone_bg_dst_ = linux_timed_hal_detail::MakeSockAddr(otherZoneIp, otherZoneBgPort);
    direct_can_fd_ = linux_timed_hal_detail::OpenNonBlockingCanFd(directCanIface);
  }

  ~LinuxTimedCentralNetworkHAL() override {
    if (cmd_fd_ >= 0) ::close(cmd_fd_);
    if (id_fd_ >= 0) ::close(id_fd_);
    if (sync_fd_ >= 0) ::close(sync_fd_);
    if (bg_fd_ >= 0) ::close(bg_fd_);
    if (direct_can_fd_ >= 0) ::close(direct_can_fd_);
  }

  bool ok() const { return cmd_fd_ >= 0 && id_fd_ >= 0 && sync_fd_ >= 0 && bg_fd_ >= 0; }
  bool directCanOk() const { return direct_can_fd_ >= 0; }

  bool SendHighPriorityBackbonePacket(const Ieee1722AcfCanPacket& packet,
                                      std::uint8_t vlanPcp) override {
    if (packet.frame.canId == kTimedIdentityQueryCanId) {
      const sockaddr_in& dst =
          (packet.busId == kOtherZoneBusId) ? other_zone_id_dst_ : act_zone_id_dst_;
      return linux_timed_hal_detail::SendIeee1722Udp(id_fd_, dst, packet, vlanPcp);
    }
    return linux_timed_hal_detail::SendIeee1722Udp(cmd_fd_, act_zone_cmd_dst_, packet, vlanPcp);
  }

  bool SendDirectCanFd(const CanFdFrame24& frame) override {
    return linux_timed_hal_detail::SendCanFd24(direct_can_fd_, frame);
  }

  bool SendEthernetClockSync(const EthernetClockSyncPacket& syncPacket,
                             std::uint8_t vlanPcp) override {
    const bool okAct =
        linux_timed_hal_detail::SendClockSyncUdp(sync_fd_, act_zone_clock_dst_, syncPacket, vlanPcp);
    const bool okOther =
        linux_timed_hal_detail::SendClockSyncUdp(sync_fd_, other_zone_clock_dst_, syncPacket, vlanPcp);
    return okAct && okOther;
  }

  bool SendBackgroundFrame(const std::uint8_t* bytes,
                           std::size_t size,
                           std::uint8_t vlanPcp) override {
    if (bg_fd_ < 0 || bytes == nullptr || size == 0) return false;
    (void)linux_timed_hal_detail::SetSoPriority(bg_fd_, vlanPcp);
    return ::sendto(bg_fd_, bytes, size, 0,
                    reinterpret_cast<const sockaddr*>(&other_zone_bg_dst_),
                    sizeof(other_zone_bg_dst_)) == static_cast<ssize_t>(size);
  }

  bool PollBackboneIdentityPacket(Ieee1722AcfCanPacket* out) override {
    return linux_timed_hal_detail::PollIeee1722Udp(id_fd_, out);
  }

  bool PollDirectCanFd(CanFdFrame24* out) override {
    return linux_timed_hal_detail::PollCanFd24(direct_can_fd_, out);
  }

 private:
  int cmd_fd_ = -1;
  int id_fd_ = -1;
  int sync_fd_ = -1;
  int bg_fd_ = -1;
  int direct_can_fd_ = -1;
  sockaddr_in act_zone_cmd_dst_{};
  sockaddr_in act_zone_id_dst_{};
  sockaddr_in act_zone_clock_dst_{};
  sockaddr_in other_zone_id_dst_{};
  sockaddr_in other_zone_clock_dst_{};
  sockaddr_in other_zone_bg_dst_{};
};

class LinuxTimedActuationZoneHAL final : public EETimedActuationZoneHAL {
 public:
  LinuxTimedActuationZoneHAL(const std::string& bindIp,
                             std::uint16_t cmdPort,
                             std::uint16_t idPort,
                             std::uint16_t clockPort,
                             std::uint16_t bgMonitorPort,
                             const std::string& centralIp,
                             std::uint16_t centralIdPort,
                             const std::string& zoneCanIface) {
    cmd_fd_ = linux_timed_hal_detail::OpenNonBlockingUdp(bindIp, cmdPort, kVlanHighPriorityPcp);
    id_fd_ = linux_timed_hal_detail::OpenNonBlockingUdp(bindIp, idPort, kVlanHighPriorityPcp);
    sync_fd_ = linux_timed_hal_detail::OpenNonBlockingUdp(bindIp, clockPort, kVlanHighPriorityPcp);
    bg_mon_fd_ = linux_timed_hal_detail::OpenNonBlockingUdp(bindIp, bgMonitorPort, kVlanBackgroundPcp);
    central_id_dst_ = linux_timed_hal_detail::MakeSockAddr(centralIp, centralIdPort);
    zone_can_fd_ = linux_timed_hal_detail::OpenNonBlockingCanFd(zoneCanIface);
  }

  ~LinuxTimedActuationZoneHAL() override {
    if (cmd_fd_ >= 0) ::close(cmd_fd_);
    if (id_fd_ >= 0) ::close(id_fd_);
    if (sync_fd_ >= 0) ::close(sync_fd_);
    if (bg_mon_fd_ >= 0) ::close(bg_mon_fd_);
    if (zone_can_fd_ >= 0) ::close(zone_can_fd_);
  }

  bool ok() const {
    return cmd_fd_ >= 0 && id_fd_ >= 0 && sync_fd_ >= 0 && bg_mon_fd_ >= 0 && zone_can_fd_ >= 0;
  }

  bool PollBackboneCommandPacket(Ieee1722AcfCanPacket* out) override {
    if (linux_timed_hal_detail::PollIeee1722Udp(id_fd_, out, &last_rx_sw_ts_ns_)) return true;
    return linux_timed_hal_detail::PollIeee1722Udp(cmd_fd_, out, &last_rx_sw_ts_ns_);
  }

  bool PollBackboneClockSync(EthernetClockSyncPacket* out) override {
    return linux_timed_hal_detail::PollClockSyncUdp(sync_fd_, out);
  }

  bool PollBackboneUnexpectedBackground(std::uint32_t* sequenceOut) override {
    if (bg_mon_fd_ < 0 || sequenceOut == nullptr) return false;
    std::uint8_t buf[2048]{};
    const ssize_t n = ::recvfrom(bg_mon_fd_, buf, sizeof(buf), 0, nullptr, nullptr);
    if (n <= 0) return false;
    TimedBackgroundHeader hdr{};
    if (DecodeBackgroundHeader(buf, static_cast<std::size_t>(n), &hdr)) {
      *sequenceOut = hdr.sequenceId;
    } else {
      *sequenceOut = 0u;
    }
    return true;
  }

  bool SendBackboneIdentityPacket(const Ieee1722AcfCanPacket& packet,
                                  std::uint8_t vlanPcp) override {
    return linux_timed_hal_detail::SendIeee1722Udp(id_fd_, central_id_dst_, packet, vlanPcp);
  }

  bool SendZoneCanFd(const CanFdFrame24& frame) override {
    return linux_timed_hal_detail::SendCanFd24(zone_can_fd_, frame);
  }

  bool PollZoneCanFd(CanFdFrame24* out) override {
    return linux_timed_hal_detail::PollCanFd24(zone_can_fd_, out);
  }

  std::int64_t LastRxSwTimestampNs() const { return last_rx_sw_ts_ns_; }

 private:
  int cmd_fd_ = -1;
  int id_fd_ = -1;
  int sync_fd_ = -1;
  int bg_mon_fd_ = -1;
  int zone_can_fd_ = -1;
  std::int64_t last_rx_sw_ts_ns_ = 0;
  sockaddr_in central_id_dst_{};
};

class LinuxTimedOtherZoneHAL final : public EETimedOtherZoneHAL {
 public:
  LinuxTimedOtherZoneHAL(const std::string& bindIp,
                         std::uint16_t cmdMonitorPort,
                         std::uint16_t idPort,
                         std::uint16_t clockPort,
                         std::uint16_t bgPort,
                         const std::string& centralIp,
                         std::uint16_t centralIdPort) {
    cmd_mon_fd_ = linux_timed_hal_detail::OpenNonBlockingUdp(bindIp, cmdMonitorPort, kVlanHighPriorityPcp);
    id_fd_ = linux_timed_hal_detail::OpenNonBlockingUdp(bindIp, idPort, kVlanHighPriorityPcp);
    sync_fd_ = linux_timed_hal_detail::OpenNonBlockingUdp(bindIp, clockPort, kVlanHighPriorityPcp);
    bg_fd_ = linux_timed_hal_detail::OpenNonBlockingUdp(bindIp, bgPort, kVlanBackgroundPcp);
    central_id_dst_ = linux_timed_hal_detail::MakeSockAddr(centralIp, centralIdPort);
  }

  ~LinuxTimedOtherZoneHAL() override {
    if (cmd_mon_fd_ >= 0) ::close(cmd_mon_fd_);
    if (id_fd_ >= 0) ::close(id_fd_);
    if (sync_fd_ >= 0) ::close(sync_fd_);
    if (bg_fd_ >= 0) ::close(bg_fd_);
  }

  bool ok() const { return cmd_mon_fd_ >= 0 && id_fd_ >= 0 && sync_fd_ >= 0 && bg_fd_ >= 0; }

  bool PollBackboneBackgroundFrame(TimedBackgroundHeader* hdrOut, std::size_t* bytesOut) override {
    if (bg_fd_ < 0 || hdrOut == nullptr || bytesOut == nullptr) return false;
    std::uint8_t buf[2048]{};
    const ssize_t n = ::recvfrom(bg_fd_, buf, sizeof(buf), 0, nullptr, nullptr);
    if (n < static_cast<ssize_t>(kBackgroundFrameHeaderSize)) return false;
    if (!DecodeBackgroundHeader(buf, static_cast<std::size_t>(n), hdrOut)) return false;
    *bytesOut = static_cast<std::size_t>(n);
    return true;
  }

  bool ForwardToNonActuationSink(const TimedBackgroundHeader& /*hdr*/,
                                 std::size_t bytes) override {
    sink_frames_ += 1;
    sink_bytes_ += bytes;
    return true;
  }

  bool PollBackboneClockSync(EthernetClockSyncPacket* out) override {
    return linux_timed_hal_detail::PollClockSyncUdp(sync_fd_, out);
  }

  bool PollBackboneUnexpectedCommand(Ieee1722AcfCanPacket* out) override {
    return linux_timed_hal_detail::PollIeee1722Udp(cmd_mon_fd_, out);
  }

  bool PollBackboneIdentityQuery(Ieee1722AcfCanPacket* out) override {
    return linux_timed_hal_detail::PollIeee1722Udp(id_fd_, out);
  }

  bool SendBackboneIdentityPacket(const Ieee1722AcfCanPacket& packet,
                                  std::uint8_t vlanPcp) override {
    return linux_timed_hal_detail::SendIeee1722Udp(id_fd_, central_id_dst_, packet, vlanPcp);
  }

  std::uint64_t SinkFrames() const { return sink_frames_; }
  std::uint64_t SinkBytes() const { return sink_bytes_; }

 private:
  int cmd_mon_fd_ = -1;
  int id_fd_ = -1;
  int sync_fd_ = -1;
  int bg_fd_ = -1;
  std::uint64_t sink_frames_ = 0;
  std::uint64_t sink_bytes_ = 0;
  sockaddr_in central_id_dst_{};
};

class LinuxTimedActuationNetworkHAL final : public EETimedActuationNetworkHAL {
 public:
  LinuxTimedActuationNetworkHAL(const std::string& zoneCanIface,
                                const std::string& directCanIface) {
    zone_fd_ = linux_timed_hal_detail::OpenNonBlockingCanFd(zoneCanIface);
    direct_fd_ = linux_timed_hal_detail::OpenNonBlockingCanFd(directCanIface);
  }

  ~LinuxTimedActuationNetworkHAL() override {
    if (zone_fd_ >= 0) ::close(zone_fd_);
    if (direct_fd_ >= 0) ::close(direct_fd_);
  }

  // Require BOTH active and inactive CAN FD sockets open so REQ-EE-013
  // inactive-route monitoring is positively proven alive.
  bool ok() const { return zone_fd_ >= 0 && direct_fd_ >= 0; }

  bool PollZoneCanFd(CanFdFrame24* out) override {
    return linux_timed_hal_detail::PollCanFd24(zone_fd_, out);
  }
  bool PollDirectCanFd(CanFdFrame24* out) override {
    return linux_timed_hal_detail::PollCanFd24(direct_fd_, out);
  }
  bool SendZoneCanFd(const CanFdFrame24& frame) override {
    return linux_timed_hal_detail::SendCanFd24(zone_fd_, frame);
  }
  bool SendDirectCanFd(const CanFdFrame24& frame) override {
    return linux_timed_hal_detail::SendCanFd24(direct_fd_, frame);
  }

 private:
  int zone_fd_ = -1;
  int direct_fd_ = -1;
};

class JsonlTimedActuationOutputHAL final : public EETimedActuationOutputHAL {
 public:
  explicit JsonlTimedActuationOutputHAL(std::FILE* out) : out_(out) {}

  bool ApplyMotionSetpoint(const EESwActuatorMotionSetpoint& sp) override {
    if (out_ == nullptr) return false;
    const char* modeStr =
        (sp.mode == ActuationOutputMode::kStopResponse) ? "stop_response" : "valid_command";
    std::fprintf(
        out_,
        "{\"event\":\"out.motion_setpoint\",\"mode\":\"%s\",\"sim_s\":%.9f,"
        "\"seq\":%u,\"acceleration\":%.9g,\"steeringAngle\":%.9g}\n",
        modeStr, sp.appliedSimTimeS, sp.sourceSequenceCount,
        static_cast<double>(sp.accelerationMps2), static_cast<double>(sp.steeringAngleDeg));
    std::fflush(out_);
    return true;
  }

 private:
  std::FILE* out_ = nullptr;
};

}  // namespace de4sdv::ee_timed_bench

#endif  // __linux__
