// DE4SDV E/E architecture bench (INC-EE-001): actuation ECU control firmware
// core (EEActuationControlFirmware).
//
// Enforces:
//   - Exact INC-DRIVING-002 detection rules (CRC32, sequence count loss /
//     repetition, 100 ms staleness against arrival simulation time)
//   - REQ-EE-006: apply each valid command before stop response starts
//   - REQ-EE-008: give vehicle only the last valid applied command before stop
//   - REQ-EE-009: latch stop response (-4.0 m/s^2, last valid steering or 0.0
//     deg) once strictly > 200 ms pass without a valid command; apply no later
//     command until run end
//   - REQ-EE-010: respond to startup identity query on its ingress CAN FD link
#pragma once

#include <array>
#include <cstdint>

#include "de4sdv/ee_bench/driving_command.h"
#include "de4sdv/ee_bench/identity_protocol.h"
#include "de4sdv/ee_bench/node_hals.h"

namespace de4sdv::ee_bench {

enum class CommandDropReason : std::uint8_t {
  kNone = 0,
  kCorruption = 1,
  kRepetition = 2,
  kLoss = 3,
  kDelay = 4,
  kNonFinite = 5,
  kAfterStopResponse = 6,
  kWrongRouteOrCanId = 7,
};

inline const char* CommandDropReasonName(CommandDropReason reason) {
  switch (reason) {
    case CommandDropReason::kNone: return "none";
    case CommandDropReason::kCorruption: return "corruption";
    case CommandDropReason::kRepetition: return "repetition";
    case CommandDropReason::kLoss: return "loss";
    case CommandDropReason::kDelay: return "delay";
    case CommandDropReason::kNonFinite: return "non_finite";
    case CommandDropReason::kAfterStopResponse: return "after_stop_response";
    case CommandDropReason::kWrongRouteOrCanId: return "wrong_route_or_can_id";
  }
  return "unknown";
}

struct ActuationStepDecision {
  bool accepted = false;
  bool crcOk = false;
  bool stopTriggeredNow = false;
  CommandDropReason dropReason = CommandDropReason::kNone;
  std::uint32_t sequenceCount = 0;
  std::uint32_t referenceBefore = 0;
  double arrivalSimTimeS = 0.0;
  EESwActuatorMotionSetpoint appliedSetpoint{};
};

class EEActuationControlFirmware {
 public:
  static constexpr double kMaxCommandAgeMs = 100.0;
  static constexpr double kStopResponseThresholdMs = 200.0;
  static constexpr float kStopResponseDecelerationMps2 = -4.0f;  // REQ-DRIVING-020
  static constexpr float kStopResponseDefaultSteeringDeg = 0.0f;  // REQ-EE-009

  EEActuationControlFirmware(std::array<std::uint8_t, 8> buildIdPrefix,
                             std::array<std::uint8_t, 8> configDigestPrefix,
                             double runStartSimTimeS);

  // Answers startup identity queries arriving on either zone or direct CAN FD.
  int PollStartupIdentity(EEActuationNetworkHAL& netHal);

  // Handles one startup identity query frame on the given ingress bus.
  bool HandleStartupIdentityFrame(const CanFdFrame24& frame,
                                  bool fromZoneBus,
                                  EEActuationNetworkHAL& netHal);

  // Processes one arriving driving-command CAN FD frame at arrivalSimTimeS.
  ActuationStepDecision OnDrivingCommandFrame(const CanFdFrame24& frame,
                                              double arrivalSimTimeS,
                                              EEActuationOutputHAL& outputHal);

  // Evaluates the > 200 ms stop-response watchdog at currentSimTimeS.
  bool TickWatchdog(double currentSimTimeS, EEActuationOutputHAL& outputHal);

  bool StopResponseLatched() const { return stop_latched_; }
  double StopStartSimTimeS() const { return stop_start_sim_time_s_; }
  bool HasValidCommand() const { return has_valid_command_; }
  std::uint32_t ReferenceSequence() const { return reference_seq_; }
  std::uint32_t LastValidSequence() const { return last_valid_seq_; }
  std::uint64_t AcceptedCount() const { return accepted_count_; }
  std::uint64_t RejectedCount() const { return rejected_count_; }
  const EESwActuatorMotionSetpoint& CurrentOutput() const { return current_output_; }

 private:
  static bool IssueTimeTooOldOrFuture(double issueTimeS, double arrivalSimTimeS);
  bool ExceedsStopWindow(double simTimeS) const;
  void LatchStopResponse(double simTimeS, EEActuationOutputHAL& outputHal);

  std::array<std::uint8_t, 8> build_id_prefix_;
  std::array<std::uint8_t, 8> config_digest_prefix_;
  double run_start_sim_time_s_ = 0.0;
  double last_valid_arrival_sim_time_s_ = 0.0;
  bool has_valid_command_ = false;
  bool stop_latched_ = false;
  double stop_start_sim_time_s_ = -1.0;
  std::uint32_t reference_seq_ = 0;
  std::uint32_t last_valid_seq_ = 0;
  float last_valid_steering_deg_ = kStopResponseDefaultSteeringDeg;
  std::uint64_t accepted_count_ = 0;
  std::uint64_t rejected_count_ = 0;
  EESwActuatorMotionSetpoint current_output_{};
};

}  // namespace de4sdv::ee_bench
