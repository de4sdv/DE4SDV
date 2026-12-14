// DE4SDV timed virtual E/E bench (INC-EE-002): Phase 8 actuation ECU firmware
// cores on eeTimedActuationECU:
//   - EETimedActuationClockSyncFirmware (CanTSyn software servo + System 2 hook)
//   - EETimedActuationControlFirmware   (REQ-EE-019, REQ-EE-021, REQ-EE-022, REQ-EE-023)
//
// Key INC-EE-002 contract vs INC-EE-001:
//   - Command issue-time age is checked against the actuation ECU's LOCAL
//     synchronized node clock across [-5.0 ms, +100.0 ms] of simulation time.
//   - Stop-response absence (> 200.0 ms, onset in (200.0, 300.0] ms) uses a
//     separate continuous monotonic local elapsed clock so System 2 clock-offset
//     steps (+150 ms or -150 ms in SC-EE-011) neither trigger prematurely nor
//     delay stop-response onset beyond 300 ms.
#pragma once

#include <array>
#include <cstdint>

#include "de4sdv/ee_timed_bench/clock_sync_protocol.h"
#include "de4sdv/ee_timed_bench/timed_identity_protocol.h"
#include "de4sdv/ee_timed_bench/timed_node_hals.h"

namespace de4sdv::ee_timed_bench {

enum class ClockPolicy { kQualifiedOnly, kReplay };

// One atomic platform snapshot at receive time. Both monotonic stamps use
// the watchdog's time base. Unknown quality is never a successful check.
struct LocalClockReading {
  double synchronizedTimeS = 0.0;
  double sampleMonoS = 0.0;
  double validUntilMonoS = 0.0;
  double errorBoundMs = -1.0;  // Unknown, not a perfect clock.
  bool synchronizedToSource = false;
  bool expectedDomain = false;
  bool integrityValid = false;
  bool replay = false;

  static LocalClockReading Replay(double simS, double monoS) {
    return {.synchronizedTimeS = simS, .sampleMonoS = monoS, .replay = true};
  }
};

enum class TimedCommandDropReason : std::uint8_t {
  kNone = 0,
  kCorruption = 1,
  kRepetition = 2,
  kLoss = 3,
  kStale = 4,
  kFutureDated = 5,
  kNonFinite = 6,
  kAfterStopResponse = 7,
  kWrongRouteOrCanId = 8,
  kUnqualifiedTime = 9,
};

inline const char* TimedCommandDropReasonName(TimedCommandDropReason reason) {
  switch (reason) {
    case TimedCommandDropReason::kNone: return "none";
    case TimedCommandDropReason::kCorruption: return "corruption";
    case TimedCommandDropReason::kRepetition: return "repetition";
    case TimedCommandDropReason::kLoss: return "loss";
    case TimedCommandDropReason::kStale: return "stale";
    case TimedCommandDropReason::kFutureDated: return "future_dated";
    case TimedCommandDropReason::kNonFinite: return "non_finite";
    case TimedCommandDropReason::kAfterStopResponse: return "after_stop_response";
    case TimedCommandDropReason::kWrongRouteOrCanId: return "wrong_route_or_can_id";
    case TimedCommandDropReason::kUnqualifiedTime: return "unqualified_time";
  }
  return "unknown";
}

struct TimedActuationStepDecision {
  bool accepted = false;
  bool crcOk = false;
  bool stopTriggeredNow = false;
  TimedCommandDropReason dropReason = TimedCommandDropReason::kNone;
  std::uint32_t sequenceCount = 0;
  std::uint32_t referenceBefore = 0;
  double localSyncedSimTimeS = 0.0;
  double monotonicSimTimeS = 0.0;
  double commandAgeMs = 0.0;
  EESwActuatorMotionSetpoint appliedSetpoint{};
};

// Phase 8 EETimedActuationClockSyncFirmware: disciplines local node clock from
// CanTSyn Sync (0x080) and Follow-Up (0x081) CAN FD frames on the active link,
// keeping System 2 SC-EE-011 clock-offset injection strictly separate from
// System 1 sync logic (REQ-EE-011, REQ-EE-018).
class EETimedActuationClockSyncFirmware {
 public:
  explicit EETimedActuationClockSyncFirmware(double crystalDriftPpm = 250.0,
                                             double initialSimTimeS = 0.0,
                                             double initialHostMonoS = 0.0);

  bool OnCanTSynFrame(const CanFdFrame24& frame, double rxHostMonoS);

  double LocalSimTimeS(double hostMonoS) const { return servo_.LocalSimTimeS(hostMonoS); }
  double OffsetMs(double hostMonoS, double masterSimTimeS) const {
    return servo_.OffsetMs(hostMonoS, masterSimTimeS);
  }
  std::uint64_t SyncUpdatesApplied() const { return servo_.SyncUpdatesApplied(); }

  // Separated System 2 testbed fault-injection hook (SC-EE-011).
  void InjectSystem2ClockOffsetMs(double offsetMs, double atHostMonoS) {
    servo_.InjectSystem2ClockOffsetMs(offsetMs, atHostMonoS);
  }
  void ClearSystem2ClockOffset() { servo_.ClearSystem2ClockOffset(); }
  bool InjectionActive() const { return servo_.InjectionActive(); }
  double InjectedOffsetMs() const { return servo_.InjectedOffsetMs(); }

 private:
  SoftwareClockServo servo_;
  bool has_pending_sync_ = false;
  std::uint16_t pending_seq_ = 0;
  double pending_rx_mono_s_ = 0.0;
};

// Phase 8 EETimedActuationControlFirmware: checks incoming driving commands
// against CRC-32, sequence count (ref + 1), and [-5.0 ms, +100.0 ms] local
// node clock age; applies valid commands immediately; latches -4.0 m/s^2 stop
// response once continuous monotonic absence exceeds 200.0 ms.
class EETimedActuationControlFirmware {
 public:
  EETimedActuationControlFirmware(std::array<std::uint8_t, 8> buildIdPrefix,
                                  std::array<std::uint8_t, 8> configDigestPrefix,
                                  RouteKind activeRoute,
                                  TimedShapingMode shapingMode,
                                  double runStartMonoSimTimeS,
                                  ClockPolicy policy = ClockPolicy::kQualifiedOnly);

  bool HandleStartupIdentityFrame(const CanFdFrame24& frame,
                                  bool fromZoneBus,
                                  EETimedActuationNetworkHAL& netHal);

  int PollStartupIdentity(EETimedActuationNetworkHAL& netHal);

  TimedActuationStepDecision OnDrivingCommandFrame(const CanFdFrame24& frame,
                                                   bool fromZoneBus,
                                                   const LocalClockReading& reading,
                                                   double monotonicSimTimeS,
                                                   EETimedActuationOutputHAL& outputHal);

  bool TickWatchdog(double monotonicSimTimeS, EETimedActuationOutputHAL& outputHal);

  bool AnchorReplayRunStart(double runStartMonoSimTimeS);

  bool StopResponseLatched() const { return stop_latched_; }
  double StopStartMonoSimTimeS() const { return stop_start_mono_sim_time_s_; }
  bool HasValidCommand() const { return has_valid_command_; }
  std::uint32_t ReferenceSequence() const { return reference_seq_; }
  std::uint32_t LastValidSequence() const { return last_valid_seq_; }
  std::uint64_t AcceptedCount() const { return accepted_count_; }
  std::uint64_t RejectedCount() const { return rejected_count_; }
  std::uint64_t InactiveRouteCommandCount() const { return inactive_route_commands_; }
  const EESwActuatorMotionSetpoint& CurrentOutput() const { return current_output_; }

 private:
  bool ExceedsStopWindow(double monotonicSimTimeS) const;
  void LatchStopResponse(double monotonicSimTimeS, EETimedActuationOutputHAL& outputHal);

  std::array<std::uint8_t, 8> build_id_prefix_;
  std::array<std::uint8_t, 8> config_digest_prefix_;
  RouteKind active_route_;
  TimedShapingMode shaping_mode_;
  ClockPolicy clock_policy_;
  bool replay_run_start_anchored_ = false;
  double run_start_mono_sim_time_s_ = 0.0;
  double last_valid_mono_sim_time_s_ = 0.0;
  bool has_valid_command_ = false;
  bool stop_latched_ = false;
  double stop_start_mono_sim_time_s_ = -1.0;
  std::uint32_t reference_seq_ = 0;
  std::uint32_t last_valid_seq_ = 0;
  float last_valid_steering_deg_ = kStopResponseDefaultSteeringDeg;
  std::uint64_t accepted_count_ = 0;
  std::uint64_t rejected_count_ = 0;
  std::uint64_t inactive_route_commands_ = 0;
  EESwActuatorMotionSetpoint current_output_{};
};

}  // namespace de4sdv::ee_timed_bench
