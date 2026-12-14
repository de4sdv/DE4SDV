#include "de4sdv/ee_timed_bench/timed_actuation_control_core.h"

#include <cmath>
#include <cstring>

namespace de4sdv::ee_timed_bench {

EETimedActuationClockSyncFirmware::EETimedActuationClockSyncFirmware(
    double crystalDriftPpm,
    double initialSimTimeS,
    double initialHostMonoS)
    : servo_(crystalDriftPpm, initialSimTimeS, initialHostMonoS) {}

bool EETimedActuationClockSyncFirmware::OnCanTSynFrame(const CanFdFrame24& frame,
                                                       double rxHostMonoS) {
  CanTSynFrame msg{};
  if (!DecodeCanTSynFrame(frame, &msg)) return false;
  if (msg.msgType == kClockSyncMsgSync) {
    has_pending_sync_ = true;
    pending_seq_ = msg.sequenceId;
    pending_rx_mono_s_ = rxHostMonoS;
    return true;
  }
  if (msg.msgType == kClockSyncMsgFollowUp) {
    if (!has_pending_sync_ || msg.sequenceId != pending_seq_) {
      return false;
    }
    has_pending_sync_ = false;
    const double masterSimTimeS = static_cast<double>(msg.masterSimTimeNs) * 1e-9;
    const double pathDelayS = static_cast<double>(msg.propagationDelayNs) * 1e-9;
    return servo_.OnSyncUpdate(pending_rx_mono_s_, masterSimTimeS, pathDelayS);
  }
  return false;
}

EETimedActuationControlFirmware::EETimedActuationControlFirmware(
    std::array<std::uint8_t, 8> buildIdPrefix,
    std::array<std::uint8_t, 8> configDigestPrefix,
    RouteKind activeRoute,
    TimedShapingMode shapingMode,
    double runStartMonoSimTimeS,
    ClockPolicy policy)
    : build_id_prefix_(buildIdPrefix),
      config_digest_prefix_(configDigestPrefix),
      active_route_(activeRoute),
      shaping_mode_(shapingMode),
      clock_policy_(policy),
      run_start_mono_sim_time_s_(runStartMonoSimTimeS),
      last_valid_mono_sim_time_s_(runStartMonoSimTimeS) {}

bool EETimedActuationControlFirmware::ExceedsStopWindow(double monotonicSimTimeS) const {
  if (!std::isfinite(monotonicSimTimeS)) return true;
  const double refTimeS =
      has_valid_command_ ? last_valid_mono_sim_time_s_ : run_start_mono_sim_time_s_;
  if (!std::isfinite(refTimeS) || monotonicSimTimeS < refTimeS) return true;
  // Strictly > 200.0 ms of continuous monotonic simulation time (REQ-EE-022):
  // an arrival at exactly 200.0 ms still qualifies.
  const double elapsedMs = (monotonicSimTimeS - refTimeS) * 1000.0;
  return elapsedMs > (kStopAbsenceThresholdMs + 1e-6);
}

void EETimedActuationControlFirmware::LatchStopResponse(
    double monotonicSimTimeS,
    EETimedActuationOutputHAL& outputHal) {
  if (stop_latched_) return;
  stop_latched_ = true;
  stop_start_mono_sim_time_s_ = monotonicSimTimeS;
  EESwActuatorMotionSetpoint stopSetpoint{};
  stopSetpoint.accelerationMps2 = kStopResponseDecelerationMps2;
  stopSetpoint.steeringAngleDeg =
      has_valid_command_ ? last_valid_steering_deg_ : kStopResponseDefaultSteeringDeg;
  stopSetpoint.mode = ActuationOutputMode::kStopResponse;
  stopSetpoint.appliedSimTimeS = monotonicSimTimeS;
  stopSetpoint.sourceSequenceCount = has_valid_command_ ? last_valid_seq_ : 0u;
  current_output_ = stopSetpoint;
  (void)outputHal.ApplyMotionSetpoint(stopSetpoint);
}

bool EETimedActuationControlFirmware::HandleStartupIdentityFrame(
    const CanFdFrame24& frame,
    bool fromZoneBus,
    EETimedActuationNetworkHAL& netHal) {
  if (frame.canId != kTimedIdentityQueryCanId) return false;
  TimedStartupIdentityFrame query{};
  if (!DecodeTimedStartupIdentityFrame(frame, &query) ||
      query.kind != kTimedIdentityFrameQuery) {
    return false;
  }
  TimedStartupIdentityFrame resp{};
  resp.kind = kTimedIdentityFrameResponse;
  resp.nodeRole = TimedNodeRole::kActuationEcu;
  resp.routeKind = active_route_;
  resp.shapingMode = shaping_mode_;
  resp.runNonce = query.runNonce;
  std::memcpy(resp.buildIdPrefix, build_id_prefix_.data(), 8);
  std::memcpy(resp.configDigestPrefix, config_digest_prefix_.data(), 8);
  const CanFdFrame24 replyFrame =
      EncodeTimedStartupIdentityFrame(kTimedIdentityResponseActuationEcuCanId, resp);
  return fromZoneBus ? netHal.SendZoneCanFd(replyFrame)
                     : netHal.SendDirectCanFd(replyFrame);
}

int EETimedActuationControlFirmware::PollStartupIdentity(
    EETimedActuationNetworkHAL& netHal) {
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

bool EETimedActuationControlFirmware::TickWatchdog(double monotonicSimTimeS,
                                                   EETimedActuationOutputHAL& outputHal) {
  if (stop_latched_) return false;
  if (ExceedsStopWindow(monotonicSimTimeS)) {
    LatchStopResponse(monotonicSimTimeS, outputHal);
    return true;
  }
  return false;
}

bool EETimedActuationControlFirmware::AnchorReplayRunStart(double runStartMonoSimTimeS) {
  if (clock_policy_ != ClockPolicy::kReplay || replay_run_start_anchored_ ||
      has_valid_command_ || stop_latched_ || !std::isfinite(runStartMonoSimTimeS)) {
    return false;
  }
  replay_run_start_anchored_ = true;
  run_start_mono_sim_time_s_ = runStartMonoSimTimeS;
  last_valid_mono_sim_time_s_ = runStartMonoSimTimeS;
  return true;
}

TimedActuationStepDecision EETimedActuationControlFirmware::OnDrivingCommandFrame(
    const CanFdFrame24& frame,
    bool fromZoneBus,
    const LocalClockReading& reading,
    double monotonicSimTimeS,
    EETimedActuationOutputHAL& outputHal) {
  TimedActuationStepDecision decision{};
  const double localSyncedSimTimeS = reading.synchronizedTimeS;
  decision.localSyncedSimTimeS = localSyncedSimTimeS;
  decision.monotonicSimTimeS = monotonicSimTimeS;
  decision.referenceBefore = reference_seq_;

  const bool expectedZoneBus = (active_route_ == RouteKind::kZoneControllerRoute);
  if (frame.canId != kDrivingCommandCanId) {
    decision.dropReason = TimedCommandDropReason::kWrongRouteOrCanId;
    ++rejected_count_;
    return decision;
  }
  if (fromZoneBus != expectedZoneBus) {
    ++inactive_route_commands_;
    decision.dropReason = TimedCommandDropReason::kWrongRouteOrCanId;
    ++rejected_count_;
    return decision;
  }

  const DrivingCommandEventPayload cmd =
      de4sdv::ee_bench::DeserializeDrivingCommandLe(frame.payload);
  decision.sequenceCount = cmd.sequenceCount;
  decision.crcOk = (de4sdv::ee_bench::DrivingCommandCheckValue(cmd) == cmd.checkValue);

  // REQ-EE-022: once strictly > 200 ms of continuous monotonic simulation time
  // pass without a valid command, latch stop response and apply no command
  // arriving after those 200 ms until run end.
  if (!stop_latched_ && ExceedsStopWindow(monotonicSimTimeS)) {
    LatchStopResponse(monotonicSimTimeS, outputHal);
    decision.stopTriggeredNow = true;
    decision.appliedSetpoint = current_output_;
    decision.dropReason = TimedCommandDropReason::kAfterStopResponse;
    ++rejected_count_;
    return decision;
  }
  if (stop_latched_) {
    decision.dropReason = TimedCommandDropReason::kAfterStopResponse;
    ++rejected_count_;
    return decision;
  }

  // 1. Corruption: check value fails; reference sequence stays unchanged.
  if (!decision.crcOk) {
    decision.dropReason = TimedCommandDropReason::kCorruption;
    ++rejected_count_;
    return decision;
  }

  const std::uint64_t refBefore = reference_seq_;
  const std::uint64_t seq = cmd.sequenceCount;

  // 2. Repetition (including seq == 0 or older seq): reference stays unchanged.
  if (seq <= refBefore) {
    decision.dropReason = TimedCommandDropReason::kRepetition;
    ++rejected_count_;
    return decision;
  }

  // 3. Greater count becomes the new reference regardless of loss/age/finiteness
  // verdict (Phase 5 Reference count definition).
  reference_seq_ = cmd.sequenceCount;
  if (seq > refBefore + 1u) {
    decision.dropReason = TimedCommandDropReason::kLoss;
    ++rejected_count_;
    return decision;
  }

  if (!std::isfinite(cmd.issueTime) ||
      !std::isfinite(localSyncedSimTimeS) ||
      !std::isfinite(monotonicSimTimeS) ||
      !std::isfinite(cmd.acceleration) ||
      !std::isfinite(cmd.steeringAngle)) {
    decision.dropReason = TimedCommandDropReason::kNonFinite;
    ++rejected_count_;
    return decision;
  }

  // The provider correlates both stamps at the same receive event. A cached
  // reading, an expired assurance or a replay epoch cannot qualify a command.
  // Keep the sequence rule above, but never refresh last_valid on rejection.
  const bool qualified = !reading.replay && reading.synchronizedToSource &&
                         reading.expectedDomain && reading.integrityValid &&
                         std::isfinite(reading.validUntilMonoS) &&
                         monotonicSimTimeS < reading.validUntilMonoS &&
                         reading.errorBoundMs >= 0.0 &&
                         reading.errorBoundMs <= kMaxClockOffsetToleranceMs;
  const bool usable = clock_policy_ == ClockPolicy::kReplay ? reading.replay : qualified;
  if (!usable || reading.sampleMonoS != monotonicSimTimeS) {
    decision.dropReason = TimedCommandDropReason::kUnqualifiedTime;
    ++rejected_count_;
    return decision;
  }

  // 4. Local-node-clock command age check across [-5.0 ms, +100.0 ms]
  // (REQ-EE-019, REQ-EE-021).
  const double ageMs = (localSyncedSimTimeS - cmd.issueTime) * 1000.0;
  decision.commandAgeMs = ageMs;
  if (ageMs < kCommandAgeMinMs - 1e-9) {
    decision.dropReason = TimedCommandDropReason::kFutureDated;
    ++rejected_count_;
    return decision;
  }
  if (ageMs > kCommandAgeMaxMs + 1e-9) {
    decision.dropReason = TimedCommandDropReason::kStale;
    ++rejected_count_;
    return decision;
  }

  // Valid command: commit immediately to local actuator output HAL without
  // queued delay (REQ-EE-019, REQ-EE-021).
  has_valid_command_ = true;
  last_valid_mono_sim_time_s_ = monotonicSimTimeS;
  last_valid_seq_ = cmd.sequenceCount;
  last_valid_steering_deg_ = cmd.steeringAngle;

  EESwActuatorMotionSetpoint setpoint{};
  setpoint.accelerationMps2 = cmd.acceleration;
  setpoint.steeringAngleDeg = cmd.steeringAngle;
  setpoint.mode = ActuationOutputMode::kValidCommand;
  setpoint.appliedSimTimeS = monotonicSimTimeS;
  setpoint.sourceSequenceCount = cmd.sequenceCount;
  current_output_ = setpoint;
  (void)outputHal.ApplyMotionSetpoint(setpoint);

  decision.accepted = true;
  decision.appliedSetpoint = setpoint;
  ++accepted_count_;
  return decision;
}

}  // namespace de4sdv::ee_timed_bench
