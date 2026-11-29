#include "de4sdv/ee_bench/actuation_control_core.h"

#include <cmath>
#include <cstring>

namespace de4sdv::ee_bench {

EEActuationControlFirmware::EEActuationControlFirmware(
    std::array<std::uint8_t, 8> buildIdPrefix,
    std::array<std::uint8_t, 8> configDigestPrefix,
    double runStartSimTimeS)
    : build_id_prefix_(buildIdPrefix),
      config_digest_prefix_(configDigestPrefix),
      run_start_sim_time_s_(runStartSimTimeS),
      last_valid_arrival_sim_time_s_(runStartSimTimeS) {}

bool EEActuationControlFirmware::IssueTimeTooOldOrFuture(double issueTimeS,
                                                         double arrivalSimTimeS) {
  if (!std::isfinite(issueTimeS) || !std::isfinite(arrivalSimTimeS)) return true;
  // Whole-millisecond comparison matching INC-DRIVING-002 actuation_core.cpp.
  const double ageMs =
      std::round(arrivalSimTimeS * 1000.0) - std::round(issueTimeS * 1000.0);
  return ageMs > kMaxCommandAgeMs || ageMs < 0.0;
}

bool EEActuationControlFirmware::ExceedsStopWindow(double simTimeS) const {
  if (!std::isfinite(simTimeS)) return true;
  const double refTimeS =
      has_valid_command_ ? last_valid_arrival_sim_time_s_ : run_start_sim_time_s_;
  // Strictly > 200 ms: an arrival at exactly 200.0 ms still counts (REQ-EE-009).
  const double elapsedMs = (simTimeS - refTimeS) * 1000.0;
  return elapsedMs > (kStopResponseThresholdMs + 1e-6);
}

void EEActuationControlFirmware::LatchStopResponse(double simTimeS,
                                                   EEActuationOutputHAL& outputHal) {
  if (stop_latched_) return;
  stop_latched_ = true;
  stop_start_sim_time_s_ = simTimeS;
  EESwActuatorMotionSetpoint stopSetpoint{};
  stopSetpoint.accelerationMps2 = kStopResponseDecelerationMps2;
  stopSetpoint.steeringAngleDeg =
      has_valid_command_ ? last_valid_steering_deg_ : kStopResponseDefaultSteeringDeg;
  stopSetpoint.mode = ActuationOutputMode::kStopResponse;
  stopSetpoint.appliedSimTimeS = simTimeS;
  stopSetpoint.sourceSequenceCount = has_valid_command_ ? last_valid_seq_ : 0u;
  current_output_ = stopSetpoint;
  (void)outputHal.ApplyMotionSetpoint(stopSetpoint);
}

bool EEActuationControlFirmware::HandleStartupIdentityFrame(
    const CanFdFrame24& frame,
    bool fromZoneBus,
    EEActuationNetworkHAL& netHal) {
  if (frame.canId != kIdentityQueryCanId) return false;
  StartupIdentityFrame query{};
  if (!DecodeStartupIdentityFrame(frame, &query) ||
      query.kind != kIdentityFrameQuery) {
    return false;
  }
  StartupIdentityFrame resp{};
  resp.kind = kIdentityFrameResponse;
  resp.nodeRole = NodeRole::kActuationEcu;
  resp.routeKind = query.routeKind;
  resp.runNonce = query.runNonce;
  std::memcpy(resp.buildIdPrefix, build_id_prefix_.data(), 8);
  std::memcpy(resp.configDigestPrefix, config_digest_prefix_.data(), 8);
  const CanFdFrame24 replyFrame =
      EncodeStartupIdentityFrame(kIdentityResponseActuationCanId, resp);
  return fromZoneBus ? netHal.SendZoneCanFd(replyFrame)
                     : netHal.SendDirectCanFd(replyFrame);
}

int EEActuationControlFirmware::PollStartupIdentity(EEActuationNetworkHAL& netHal) {
  int answered = 0;
  CanFdFrame24 frame{};
  while (netHal.PollZoneCanFd(&frame)) {
    if (HandleStartupIdentityFrame(frame, true, netHal)) ++answered;
  }
  while (netHal.PollDirectCanFd(&frame)) {
    if (HandleStartupIdentityFrame(frame, false, netHal)) ++answered;
  }
  return answered;
}

bool EEActuationControlFirmware::TickWatchdog(double currentSimTimeS,
                                              EEActuationOutputHAL& outputHal) {
  if (stop_latched_) return false;
  if (ExceedsStopWindow(currentSimTimeS)) {
    LatchStopResponse(currentSimTimeS, outputHal);
    return true;
  }
  return false;
}

ActuationStepDecision EEActuationControlFirmware::OnDrivingCommandFrame(
    const CanFdFrame24& frame,
    double arrivalSimTimeS,
    EEActuationOutputHAL& outputHal) {
  ActuationStepDecision decision{};
  decision.arrivalSimTimeS = arrivalSimTimeS;
  decision.referenceBefore = reference_seq_;

  if (frame.canId != kDrivingCommandCanId) {
    decision.dropReason = CommandDropReason::kWrongRouteOrCanId;
    ++rejected_count_;
    return decision;
  }

  const DrivingCommandEventPayload cmd = DeserializeDrivingCommandLe(frame.payload);
  decision.sequenceCount = cmd.sequenceCount;
  decision.crcOk = (DrivingCommandCheckValue(cmd) == cmd.checkValue);

  // REQ-EE-009: once > 200 ms have passed or stop response is latched, apply no
  // later driving command until the run ends.
  if (!stop_latched_ && ExceedsStopWindow(arrivalSimTimeS)) {
    LatchStopResponse(arrivalSimTimeS, outputHal);
    decision.stopTriggeredNow = true;
    decision.appliedSetpoint = current_output_;
    decision.dropReason = CommandDropReason::kAfterStopResponse;
    ++rejected_count_;
    return decision;
  }
  if (stop_latched_) {
    decision.dropReason = CommandDropReason::kAfterStopResponse;
    ++rejected_count_;
    return decision;
  }

  // 1. Corruption: CRC32 fails; reference sequence stays unchanged.
  if (!decision.crcOk) {
    decision.dropReason = CommandDropReason::kCorruption;
    ++rejected_count_;
    return decision;
  }

  const std::uint64_t refBefore = reference_seq_;
  const std::uint64_t seq = cmd.sequenceCount;

  // 2. Repetition (including seq == 0 or older seq): reference stays unchanged.
  if (seq <= refBefore) {
    decision.dropReason = CommandDropReason::kRepetition;
    ++rejected_count_;
    return decision;
  }

  // 3. Greater count becomes the new reference regardless of loss/delay verdict
  // (exact INC-DRIVING-002 adapter counting rule).
  reference_seq_ = cmd.sequenceCount;
  if (seq > refBefore + 1u) {
    decision.dropReason = CommandDropReason::kLoss;
    ++rejected_count_;
    return decision;
  }
  if (IssueTimeTooOldOrFuture(cmd.issueTime, arrivalSimTimeS)) {
    decision.dropReason = CommandDropReason::kDelay;
    ++rejected_count_;
    return decision;
  }
  if (!std::isfinite(cmd.acceleration) || !std::isfinite(cmd.steeringAngle)) {
    decision.dropReason = CommandDropReason::kNonFinite;
    ++rejected_count_;
    return decision;
  }

  // Valid command: apply immediately (REQ-EE-006, REQ-EE-008).
  has_valid_command_ = true;
  last_valid_arrival_sim_time_s_ = arrivalSimTimeS;
  last_valid_seq_ = cmd.sequenceCount;
  last_valid_steering_deg_ = cmd.steeringAngle;

  EESwActuatorMotionSetpoint setpoint{};
  setpoint.accelerationMps2 = cmd.acceleration;
  setpoint.steeringAngleDeg = cmd.steeringAngle;
  setpoint.mode = ActuationOutputMode::kValidCommand;
  setpoint.appliedSimTimeS = arrivalSimTimeS;
  setpoint.sourceSequenceCount = cmd.sequenceCount;
  current_output_ = setpoint;
  (void)outputHal.ApplyMotionSetpoint(setpoint);

  decision.accepted = true;
  decision.appliedSetpoint = setpoint;
  ++accepted_count_;
  return decision;
}

}  // namespace de4sdv::ee_bench
