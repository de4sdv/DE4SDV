// DE4SDV timed virtual E/E bench (INC-EE-002): Phase 8 local node-level HAL
// boundaries (DE4SDV_EENetworkTimingPhysicalSoftwareRealization).
//
// Each active compute node talks strictly to its own local HAL interface so
// unit tests run with in-memory mocks on macOS and Linux while live runs bind
// Linux SocketCAN FD + UDP IEEE 1722 with SO_PRIORITY VLAN PCP tagging and
// SO_TIMESTAMPING_SOFTWARE.
#pragma once

#include <cstddef>
#include <cstdint>

#include "de4sdv/ee_bench/driving_command.h"
#include "de4sdv/ee_bench/ieee1722_acf_can.h"
#include "de4sdv/ee_bench/node_hals.h"
#include "de4sdv/ee_timed_bench/clock_sync_protocol.h"

namespace de4sdv::ee_timed_bench {

using de4sdv::ee_bench::ActuationOutputMode;
using de4sdv::ee_bench::CanFdFrame24;
using de4sdv::ee_bench::DrivingCommandEventPayload;
using de4sdv::ee_bench::EESwActuatorMotionSetpoint;
using de4sdv::ee_bench::Ieee1722AcfCanPacket;

// Local HAL on eeTimedCentralComputer (EETimedCentralNetworkHAL).
class EETimedCentralNetworkHAL {
 public:
  virtual ~EETimedCentralNetworkHAL() = default;
  virtual bool SendHighPriorityBackbonePacket(const Ieee1722AcfCanPacket& packet,
                                              std::uint8_t vlanPcp) = 0;
  virtual bool SendDirectCanFd(const CanFdFrame24& frame) = 0;
  virtual bool SendEthernetClockSync(const EthernetClockSyncPacket& syncPacket,
                                     std::uint8_t vlanPcp) = 0;
  virtual bool SendBackgroundFrame(const std::uint8_t* bytes,
                                   std::size_t size,
                                   std::uint8_t vlanPcp) = 0;
  virtual bool PollBackboneIdentityPacket(Ieee1722AcfCanPacket* out) = 0;
  virtual bool PollDirectCanFd(CanFdFrame24* out) = 0;
};

// Local HAL on eeTimedActuationZoneController (EETimedActuationZoneHAL).
class EETimedActuationZoneHAL {
 public:
  virtual ~EETimedActuationZoneHAL() = default;
  virtual bool PollBackboneCommandPacket(Ieee1722AcfCanPacket* out) = 0;
  virtual bool PollBackboneClockSync(EthernetClockSyncPacket* out) = 0;
  virtual bool PollBackboneUnexpectedBackground(std::uint32_t* sequenceOut) = 0;
  virtual bool SendBackboneIdentityPacket(const Ieee1722AcfCanPacket& packet,
                                          std::uint8_t vlanPcp) = 0;
  virtual bool SendZoneCanFd(const CanFdFrame24& frame) = 0;
  virtual bool PollZoneCanFd(CanFdFrame24* out) = 0;
};

// Local HAL on eeTimedOtherZoneController (EETimedOtherZoneHAL).
class EETimedOtherZoneHAL {
 public:
  virtual ~EETimedOtherZoneHAL() = default;
  virtual bool PollBackboneBackgroundFrame(TimedBackgroundHeader* hdrOut,
                                           std::size_t* bytesOut) = 0;
  virtual bool ForwardToNonActuationSink(const TimedBackgroundHeader& hdr,
                                         std::size_t bytes) = 0;
  virtual bool PollBackboneClockSync(EthernetClockSyncPacket* out) = 0;
  virtual bool PollBackboneUnexpectedCommand(Ieee1722AcfCanPacket* out) = 0;
  virtual bool PollBackboneIdentityQuery(Ieee1722AcfCanPacket* out) = 0;
  virtual bool SendBackboneIdentityPacket(const Ieee1722AcfCanPacket& packet,
                                          std::uint8_t vlanPcp) = 0;
};

// Local HAL on eeTimedActuationECU network side (EETimedActuationNetworkHAL).
class EETimedActuationNetworkHAL {
 public:
  virtual ~EETimedActuationNetworkHAL() = default;
  virtual bool PollZoneCanFd(CanFdFrame24* out) = 0;
  virtual bool PollDirectCanFd(CanFdFrame24* out) = 0;
  virtual bool SendZoneCanFd(const CanFdFrame24& frame) = 0;
  virtual bool SendDirectCanFd(const CanFdFrame24& frame) = 0;
};

// Local HAL on eeTimedActuationECU actuator side (EETimedActuationOutputHAL).
using EETimedActuationOutputHAL = de4sdv::ee_bench::EEActuationOutputHAL;

}  // namespace de4sdv::ee_timed_bench
