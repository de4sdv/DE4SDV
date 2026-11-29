// DE4SDV E/E architecture bench (INC-EE-001): Phase 8 local node-level HAL
// boundaries (DE4SDV_EEArchitecturePhysicalSoftwareRealization).
//
// Each active node's application logic talks only to its own local HAL
// interface so unit tests run with in-memory mock HALs on macOS/Linux while
// production/bench runs bind Linux SocketCAN FD + UDP IEEE 1722 (and future
// MCU targets bind OpenBSW/Zephyr/ThreadX drivers without rewriting node logic).
#pragma once

#include <cstdint>
#include <string>

#include "de4sdv/ee_bench/driving_command.h"
#include "de4sdv/ee_bench/ieee1722_acf_can.h"

namespace de4sdv::ee_bench {

// Phase 8 EESwActuatorMotionSetpoint :> EEActuationOutput
// (owner decision of 2026-11-29: motion set-points only, no vehicle speed
// input inside INC-EE-001).
enum class ActuationOutputMode : std::uint8_t {
  kValidCommand = 1,
  kStopResponse = 2,
};

struct EESwActuatorMotionSetpoint {
  float accelerationMps2 = 0.0f;  // -4.0 m/s^2 in stop response (REQ-DRIVING-020)
  float steeringAngleDeg = 0.0f;  // held last valid or 0.0 deg if none (REQ-DRIVING-021)
  ActuationOutputMode mode = ActuationOutputMode::kValidCommand;
  double appliedSimTimeS = 0.0;
  std::uint32_t sourceSequenceCount = 0;  // 0 if stop response with no prior valid cmd
};

// Local HAL on eeCentralComputerNetworkSide (EECentralNetworkHAL).
class EECentralNetworkHAL {
 public:
  virtual ~EECentralNetworkHAL() = default;
  virtual bool SendBackboneIeee1722(const Ieee1722AcfCanPacket& packet) = 0;
  virtual bool SendDirectCanFd(const CanFdFrame24& frame) = 0;
  virtual bool PollBackboneIeee1722(Ieee1722AcfCanPacket* out) = 0;
  virtual bool PollDirectCanFd(CanFdFrame24* out) = 0;
};

// Local HAL on eeActuationZoneController (EEZoneNetworkHAL).
class EEZoneNetworkHAL {
 public:
  virtual ~EEZoneNetworkHAL() = default;
  virtual bool PollBackboneIeee1722(Ieee1722AcfCanPacket* out) = 0;
  virtual bool SendBackboneIeee1722(const Ieee1722AcfCanPacket& packet) = 0;
  virtual bool SendZoneCanFd(const CanFdFrame24& frame) = 0;
  virtual bool PollZoneCanFd(CanFdFrame24* out) = 0;
};

// Local HAL on eeActuationECU for vehicle-network ingress/readback
// (EEActuationNetworkHAL).
class EEActuationNetworkHAL {
 public:
  virtual ~EEActuationNetworkHAL() = default;
  virtual bool PollZoneCanFd(CanFdFrame24* out) = 0;
  virtual bool PollDirectCanFd(CanFdFrame24* out) = 0;
  virtual bool SendZoneCanFd(const CanFdFrame24& frame) = 0;
  virtual bool SendDirectCanFd(const CanFdFrame24& frame) = 0;
};

// Local HAL on eeActuationECU for smart low-level actuator output
// (EEActuationOutputHAL). Pluggable: in INC-EE-001 10b it writes retained
// virtual-vehicle records; in future integrated benches it plugs directly into
// the CARLA actuation adapter.
class EEActuationOutputHAL {
 public:
  virtual ~EEActuationOutputHAL() = default;
  virtual bool ApplyMotionSetpoint(const EESwActuatorMotionSetpoint& setpoint) = 0;
};

}  // namespace de4sdv::ee_bench
