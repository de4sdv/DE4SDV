// System 1 ODDComplianceMonitorSCOREApplication core (Phase 7/8 four-module acyclic chain).
//
// Maps 1:1 to DE4SDV_ODDMonitoringPhysicalSoftwareRealization:
//   1. ODDObservationIngressModule   (carries oddObservationSupervisor, 7421 & 7422 separate)
//   2. ODDComplianceEngineModule     (carries oddComplianceEvaluator, fail-closed + hysteresis)
//   3. ODDEngagementGateModule       (carries oddEngagementGate, 7425 -> 7423, manual latch)
//   4. ODDStatusPublisherModule      (carries oddStatusPublisher, one-way leaf -> 7424 / 0x4df4)
//
// Zero hard-coded highway ODD numeric bounds exist here (REQ-ODD-001).
// Zero ports, headers, or writes touch independent emergency braking (REQ-ODD-012).
#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <functional>
#include <optional>
#include <vector>

#include "de4sdv/odd_bench/payloads.hpp"

namespace de4sdv::odd_monitor {

// In-process hand-off: ODDObservationIngressModule -> ODDComplianceEngineModule.
struct ODDSupervisedCODSample {
  odd_bench::ODDOnboardObservationEventPayload onboard{};
  odd_bench::ODDExternalWorldObservationEventPayload external{};
  double supervision_time_s = 0.0;
  double observation_age_ms = 0.0;
  bool both_streams_seen = false;
  bool fresh_valid = false;
  bool invalid_sample = false;
  bool stream_silent = false;
};

// In-process hand-off: ODDComplianceEngineModule -> ODDEngagementGateModule & ODDStatusPublisherModule.
struct ODDComplianceAssessment {
  odd_bench::ODDComplianceState compliance_state = odd_bench::ODDComplianceState::kUnknownFailClosed;
  odd_bench::ODDStatusCause cause = odd_bench::ODDStatusCause::kStartupWarmup;
  double evaluation_time_s = 0.0;
  bool startup_recovery_complete = false;
};

// In-process hand-off: ODDEngagementGateModule -> ODDStatusPublisherModule.
struct ODDGateDecisionEvent {
  odd_bench::ODDEngagementGateKind gate_kind = odd_bench::ODDEngagementGateKind::kInhibit;
  odd_bench::ODDStatusCause cause = odd_bench::ODDStatusCause::kStartupWarmup;
  double issue_time_s = 0.0;
  bool post_disengagement_latch_active = false;
};

// ─── Module 1: ODDObservationIngressModule ──────────────────────────────────

class ODDObservationIngressModule {
 public:
  void OnRulesetBounds(const odd_bench::ODDRulesetBoundsPayload& bounds) {
    if (bounds.loaded) {
      bounds_ = bounds;
    }
  }

  // Separate ingress for onboard sensing (mw::com 7421, VSS Vehicle_Speed).
  void OnOnboardObservation(const odd_bench::ODDOnboardObservationEventPayload& sample) {
    latest_onboard_ = sample;
    has_onboard_ = true;
  }

  // Separate ingress for external world & map-zone telemetry (mw::com 7422, non-VSS).
  void OnExternalWorldObservation(const odd_bench::ODDExternalWorldObservationEventPayload& sample) {
    latest_external_ = sample;
    has_external_ = true;
  }

  ODDSupervisedCODSample SuperviseAtTick(double sim_time_s) const {
    ODDSupervisedCODSample out{};
    out.supervision_time_s = sim_time_s;
    out.onboard = latest_onboard_;
    out.external = latest_external_;
    out.both_streams_seen = has_onboard_ && has_external_;

    if (!bounds_.loaded || !std::isfinite(sim_time_s) || sim_time_s < 0.0) {
      out.invalid_sample = true;
      out.fresh_valid = false;
      return out;
    }

    if (!out.both_streams_seen) {
      // Waiting for initial samples from both separate ingress ports (startup warm-up).
      out.fresh_valid = false;
      out.invalid_sample = false;
      out.stream_silent = false;
      return out;
    }

    // Check explicit validity flags, finite non-negative numbers, valid known enum ranges, and perception health.
    const bool onboard_fields_ok =
        latest_onboard_.sample_valid &&
        std::isfinite(latest_onboard_.ego_speed_kmh) &&
        latest_onboard_.ego_speed_kmh >= 0.0 &&
        std::isfinite(latest_onboard_.sample_time_s) &&
        latest_onboard_.sample_time_s >= 0.0 &&
        odd_bench::IsKnownLaneMarkingState(latest_onboard_.lane_marking_state) &&
        odd_bench::IsValidPerceptionInputHealth(latest_onboard_.perception_health) &&
        latest_onboard_.perception_health == bounds_.required_perception_health;

    const bool external_fields_ok =
        latest_external_.sample_valid &&
        std::isfinite(latest_external_.visibility_range_m) &&
        latest_external_.visibility_range_m >= 0.0 &&
        std::isfinite(latest_external_.sample_time_s) &&
        latest_external_.sample_time_s >= 0.0 &&
        odd_bench::IsKnownRoadwayClass(latest_external_.roadway_class) &&
        odd_bench::IsKnownOperationalZoneStatus(latest_external_.zone_status) &&
        odd_bench::IsKnownPrecipitationClass(latest_external_.precipitation) &&
        odd_bench::IsKnownIlluminationClass(latest_external_.illumination);

    const double onboard_age_ms = (sim_time_s - latest_onboard_.sample_time_s) * 1000.0;
    const double external_age_ms = (sim_time_s - latest_external_.sample_time_s) * 1000.0;
    const double worst_age_ms = std::max(onboard_age_ms, external_age_ms);
    out.observation_age_ms = worst_age_ms;

    // Tolerance of 1e-6 ms (1 ns) prevents IEEE 754 representation jitter at exact boundaries.
    constexpr double kBoundaryEpsMs = 1e-6;

    if (!onboard_fields_ok || !external_fields_ok ||
        onboard_age_ms < -kBoundaryEpsMs || external_age_ms < -kBoundaryEpsMs) {
      out.invalid_sample = true;
      out.fresh_valid = false;
      return out;
    }

    if (worst_age_ms > static_cast<double>(bounds_.freshness_ceiling_ms) + kBoundaryEpsMs) {
      out.stream_silent = true;
      out.fresh_valid = false;
      return out;
    }

    out.fresh_valid = true;
    return out;
  }

 private:
  odd_bench::ODDRulesetBoundsPayload bounds_{};
  odd_bench::ODDOnboardObservationEventPayload latest_onboard_{};
  odd_bench::ODDExternalWorldObservationEventPayload latest_external_{};
  bool has_onboard_ = false;
  bool has_external_ = false;
};

// ─── Module 2: ODDComplianceEngineModule ────────────────────────────────────

class ODDComplianceEngineModule {
 public:
  void OnRulesetBounds(const odd_bench::ODDRulesetBoundsPayload& bounds) {
    if (bounds.loaded) {
      const bool first_load = !bounds_.loaded;
      bounds_ = bounds;
      if (first_load) {
        current_state_ = bounds_.startup_compliance_state;
        current_cause_ = odd_bench::ODDStatusCause::kStartupWarmup;
      }
    }
  }

  ODDComplianceAssessment Evaluate(const ODDSupervisedCODSample& sample) {
    constexpr double kBoundaryEpsMs = 1e-6;

    if (!bounds_.loaded || !sample.both_streams_seen) {
      ResetRecovery();
      current_state_ = odd_bench::ODDComplianceState::kUnknownFailClosed;
      current_cause_ = odd_bench::ODDStatusCause::kStartupWarmup;
      return MakeAssessment(sample.supervision_time_s);
    }

    if (sample.stream_silent) {
      ResetRecovery();
      current_state_ = odd_bench::ODDComplianceState::kUnknownFailClosed;
      current_cause_ = odd_bench::ODDStatusCause::kObservationStale;
      return MakeAssessment(sample.supervision_time_s);
    }

    if (sample.invalid_sample || !sample.fresh_valid) {
      ResetRecovery();
      current_state_ = odd_bench::ODDComplianceState::kUnknownFailClosed;
      current_cause_ = odd_bench::ODDStatusCause::kObservationInvalid;
      return MakeAssessment(sample.supervision_time_s);
    }

    // Evaluate all seven restrictive OD predicates from loaded ruleset bounds only.
    const std::optional<odd_bench::ODDStatusCause> violation = CheckOddViolation(sample);
    if (violation.has_value()) {
      ResetRecovery();
      current_state_ = odd_bench::ODDComplianceState::kOutOfODD;
      current_cause_ = *violation;
      return MakeAssessment(sample.supervision_time_s);
    }

    const bool approaching = (sample.external.zone_status == bounds_.boundary_warning_zone_status);
    const odd_bench::ODDComplianceState eligible_state =
        approaching ? odd_bench::ODDComplianceState::kBoundaryWarning : odd_bench::ODDComplianceState::kInODD;
    const odd_bench::ODDStatusCause eligible_cause =
        approaching ? odd_bench::ODDStatusCause::kApproachingZoneBoundary
                    : odd_bench::ODDStatusCause::kNominalInsideEnvelope;

    if (current_state_ == odd_bench::ODDComplianceState::kUnknownFailClosed ||
        current_state_ == odd_bench::ODDComplianceState::kOutOfODD) {
      if (!recovery_start_s_.has_value()) {
        recovery_start_s_ = sample.supervision_time_s;
      }
      const double continuous_ms = (sample.supervision_time_s - *recovery_start_s_) * 1000.0;
      if (continuous_ms + kBoundaryEpsMs >= static_cast<double>(bounds_.recovery_window_min_ms)) {
        current_state_ = eligible_state;
        current_cause_ = eligible_cause;
        startup_recovery_complete_ = true;
        ResetRecovery();
      }
      return MakeAssessment(sample.supervision_time_s);
    }

    // Already eligible: transition smoothly between inODD and boundaryWarning.
    current_state_ = eligible_state;
    current_cause_ = eligible_cause;
    return MakeAssessment(sample.supervision_time_s);
  }

  odd_bench::ODDComplianceState state() const noexcept { return current_state_; }
  odd_bench::ODDStatusCause cause() const noexcept { return current_cause_; }
  bool startup_recovery_complete() const noexcept { return startup_recovery_complete_; }

 private:
  void ResetRecovery() noexcept { recovery_start_s_.reset(); }

  std::optional<odd_bench::ODDStatusCause> CheckOddViolation(const ODDSupervisedCODSample& s) const noexcept {
    if (!odd_bench::BitmaskContains(bounds_.allowed_roadway_mask, s.external.roadway_class)) {
      return odd_bench::ODDStatusCause::kOutsideRoadwayClass;
    }
    if (!odd_bench::BitmaskContains(bounds_.allowed_lane_marking_mask, s.onboard.lane_marking_state)) {
      return odd_bench::ODDStatusCause::kOutsideLaneMarkings;
    }
    if (!odd_bench::BitmaskContains(bounds_.allowed_zone_mask, s.external.zone_status)) {
      return odd_bench::ODDStatusCause::kOutsideAuthorizedZone;
    }
    if (!odd_bench::BitmaskContains(bounds_.allowed_precipitation_mask, s.external.precipitation)) {
      return odd_bench::ODDStatusCause::kOutsidePrecipitation;
    }
    if (s.external.visibility_range_m + 1e-9 < bounds_.min_visibility_range_m) {
      return odd_bench::ODDStatusCause::kOutsideVisibility;
    }
    if (!odd_bench::BitmaskContains(bounds_.allowed_illumination_mask, s.external.illumination)) {
      return odd_bench::ODDStatusCause::kOutsideIllumination;
    }
    if (s.onboard.ego_speed_kmh > bounds_.max_ego_speed_kmh + 1e-9) {
      return odd_bench::ODDStatusCause::kOutsideEgoSpeed;
    }
    return std::nullopt;
  }

  ODDComplianceAssessment MakeAssessment(double eval_time_s) const noexcept {
    ODDComplianceAssessment a{};
    a.compliance_state = current_state_;
    a.cause = current_cause_;
    a.evaluation_time_s = eval_time_s;
    a.startup_recovery_complete = startup_recovery_complete_;
    return a;
  }

  odd_bench::ODDRulesetBoundsPayload bounds_{};
  odd_bench::ODDComplianceState current_state_ = odd_bench::ODDComplianceState::kUnknownFailClosed;
  odd_bench::ODDStatusCause current_cause_ = odd_bench::ODDStatusCause::kStartupWarmup;
  bool startup_recovery_complete_ = false;
  std::optional<double> recovery_start_s_{};
};

// ─── Module 3: ODDEngagementGateModule ──────────────────────────────────────

class ODDEngagementGateModule {
 public:
  struct Outputs {
    std::optional<odd_bench::ODDEngagementGateEventPayload> gate_payload;
    std::optional<ODDGateDecisionEvent> gate_event;
  };

  static bool IsEligible(odd_bench::ODDComplianceState s) noexcept {
    return s == odd_bench::ODDComplianceState::kInODD ||
           s == odd_bench::ODDComplianceState::kBoundaryWarning;
  }

  Outputs OnComplianceAssessment(const ODDComplianceAssessment& assessment) {
    Outputs out{};
    const bool was_eligible = IsEligible(latest_assessment_.compliance_state);
    const bool now_eligible = IsEligible(assessment.compliance_state);
    latest_assessment_ = assessment;

    if (!was_eligible && now_eligible) {
      recovery_restored_time_s_ = assessment.evaluation_time_s;
    }

    if (assistance_active_ && !now_eligible) {
      assistance_active_ = false;
      post_disengagement_latch_ = true;
      ++sequence_count_;
      out.gate_payload = odd_bench::ODDEngagementGateEventPayload{
          odd_bench::ODDEngagementGateKind::kControlledDisengage,
          assessment.cause,
          assessment.evaluation_time_s,
          sequence_count_,
      };
      out.gate_event = ODDGateDecisionEvent{
          odd_bench::ODDEngagementGateKind::kControlledDisengage,
          assessment.cause,
          assessment.evaluation_time_s,
          post_disengagement_latch_,
      };
    }
    return out;
  }

  Outputs OnActivationRequest(const odd_bench::ODDActivationRequestEventPayload& req) {
    Outputs out{};
    if (!req.requested) {
      return out;
    }

    const bool eligible =
        IsEligible(latest_assessment_.compliance_state) && latest_assessment_.startup_recovery_complete;

    // REQ-ODD-011: after controlled disengagement, require a new driver request strictly after recovery.
    if (eligible && post_disengagement_latch_) {
      if (recovery_restored_time_s_.has_value() && req.request_time_s > *recovery_restored_time_s_ + 1e-9) {
        post_disengagement_latch_ = false;
      } else {
        ++sequence_count_;
        out.gate_payload = odd_bench::ODDEngagementGateEventPayload{
            odd_bench::ODDEngagementGateKind::kInhibit,
            odd_bench::ODDStatusCause::kAwaitingDriverRequest,
            req.request_time_s,
            sequence_count_,
        };
        out.gate_event = ODDGateDecisionEvent{
            odd_bench::ODDEngagementGateKind::kInhibit,
            odd_bench::ODDStatusCause::kAwaitingDriverRequest,
            req.request_time_s,
            post_disengagement_latch_,
        };
        return out;
      }
    }

    if (eligible) {
      assistance_active_ = true;
      ++sequence_count_;
      out.gate_payload = odd_bench::ODDEngagementGateEventPayload{
          odd_bench::ODDEngagementGateKind::kPermit,
          latest_assessment_.cause,
          req.request_time_s,
          sequence_count_,
      };
      out.gate_event = ODDGateDecisionEvent{
          odd_bench::ODDEngagementGateKind::kPermit,
          latest_assessment_.cause,
          req.request_time_s,
          post_disengagement_latch_,
      };
      return out;
    }

    ++sequence_count_;
    out.gate_payload = odd_bench::ODDEngagementGateEventPayload{
        odd_bench::ODDEngagementGateKind::kInhibit,
        latest_assessment_.cause,
        req.request_time_s,
        sequence_count_,
    };
    out.gate_event = ODDGateDecisionEvent{
        odd_bench::ODDEngagementGateKind::kInhibit,
        latest_assessment_.cause,
        req.request_time_s,
        post_disengagement_latch_,
    };
    return out;
  }

  bool assistance_active() const noexcept { return assistance_active_; }
  bool post_disengagement_latch() const noexcept { return post_disengagement_latch_; }

 private:
  ODDComplianceAssessment latest_assessment_{};
  bool assistance_active_ = false;
  bool post_disengagement_latch_ = false;
  std::optional<double> recovery_restored_time_s_{};
  std::uint32_t sequence_count_ = 0;
};

// ─── Module 4: ODDStatusPublisherModule (strictly one-way leaf) ─────────────

class ODDStatusPublisherModule {
 public:
  std::optional<odd_bench::ODDStatusNotificationEventPayload> OnComplianceAssessment(
      const ODDComplianceAssessment& assessment,
      bool post_disengagement_latch_active) {
    odd_bench::ODDStatusCause effective_cause = assessment.cause;
    if (post_disengagement_latch_active &&
        (assessment.compliance_state == odd_bench::ODDComplianceState::kInODD ||
         assessment.compliance_state == odd_bench::ODDComplianceState::kBoundaryWarning)) {
      effective_cause = odd_bench::ODDStatusCause::kAwaitingDriverRequest;
    }

    const bool changed = !has_published_ ||
                         assessment.compliance_state != last_state_ ||
                         effective_cause != last_cause_;
    if (!changed) {
      return std::nullopt;
    }

    has_published_ = true;
    last_state_ = assessment.compliance_state;
    last_cause_ = effective_cause;
    ++sequence_count_;
    return odd_bench::ODDStatusNotificationEventPayload{
        assessment.compliance_state,
        effective_cause,
        assessment.evaluation_time_s,
        sequence_count_,
    };
  }

  std::optional<odd_bench::ODDStatusNotificationEventPayload> OnGateDecisionEvent(
      const ODDGateDecisionEvent& gate_event,
      odd_bench::ODDComplianceState current_state) {
    // REQ-ODD-008: every inhibition event and controlled disengagement triggers a dedicated status publication.
    if (gate_event.gate_kind == odd_bench::ODDEngagementGateKind::kInhibit ||
        gate_event.gate_kind == odd_bench::ODDEngagementGateKind::kControlledDisengage) {
      has_published_ = true;
      last_state_ = current_state;
      last_cause_ = gate_event.cause;
      ++sequence_count_;
      return odd_bench::ODDStatusNotificationEventPayload{
          current_state,
          gate_event.cause,
          gate_event.issue_time_s,
          sequence_count_,
      };
    }
    // Permit after recovery clears awaitingDriverRequest on the driver status display.
    if (gate_event.gate_kind == odd_bench::ODDEngagementGateKind::kPermit &&
        last_cause_ == odd_bench::ODDStatusCause::kAwaitingDriverRequest) {
      has_published_ = true;
      last_state_ = current_state;
      last_cause_ = gate_event.cause;
      ++sequence_count_;
      return odd_bench::ODDStatusNotificationEventPayload{
          current_state,
          gate_event.cause,
          gate_event.issue_time_s,
          sequence_count_,
      };
    }
    return std::nullopt;
  }

 private:
  bool has_published_ = false;
  odd_bench::ODDComplianceState last_state_ = odd_bench::ODDComplianceState::kUnknownFailClosed;
  odd_bench::ODDStatusCause last_cause_ = odd_bench::ODDStatusCause::kStartupWarmup;
  std::uint32_t sequence_count_ = 0;
};

// ─── ODDComplianceMonitorSCOREApplicationCore (acyclic one-way pipeline) ────

class ODDComplianceMonitorSCOREApplicationCore {
 public:
  struct TickResult {
    ODDSupervisedCODSample supervised_sample{};
    ODDComplianceAssessment assessment{};
    std::optional<odd_bench::ODDEngagementGateEventPayload> engagement_gate;
    std::vector<odd_bench::ODDStatusNotificationEventPayload> status_notifications;
  };

  void OnRulesetBounds(const odd_bench::ODDRulesetBoundsPayload& bounds) {
    ingress_.OnRulesetBounds(bounds);
    engine_.OnRulesetBounds(bounds);
  }

  void OnOnboardObservation(const odd_bench::ODDOnboardObservationEventPayload& sample) {
    ingress_.OnOnboardObservation(sample);
  }

  void OnExternalWorldObservation(const odd_bench::ODDExternalWorldObservationEventPayload& sample) {
    ingress_.OnExternalWorldObservation(sample);
  }

  TickResult StepSimulationTick(double sim_time_s) {
    TickResult res{};
    res.supervised_sample = ingress_.SuperviseAtTick(sim_time_s);
    res.assessment = engine_.Evaluate(res.supervised_sample);

    const auto gate_out = gate_.OnComplianceAssessment(res.assessment);
    res.engagement_gate = gate_out.gate_payload;

    if (const auto status = publisher_.OnComplianceAssessment(res.assessment, gate_.post_disengagement_latch());
        status.has_value()) {
      res.status_notifications.push_back(*status);
    }
    if (gate_out.gate_event.has_value() &&
        gate_out.gate_event->gate_kind == odd_bench::ODDEngagementGateKind::kControlledDisengage &&
        res.status_notifications.empty()) {
      if (const auto st = publisher_.OnGateDecisionEvent(*gate_out.gate_event, res.assessment.compliance_state);
          st.has_value()) {
        res.status_notifications.push_back(*st);
      }
    }
    return res;
  }

  TickResult OnActivationRequest(const odd_bench::ODDActivationRequestEventPayload& req) {
    TickResult res{};
    res.assessment.compliance_state = engine_.state();
    res.assessment.cause = engine_.cause();
    res.assessment.evaluation_time_s = req.request_time_s;
    res.assessment.startup_recovery_complete = engine_.startup_recovery_complete();

    const auto gate_out = gate_.OnActivationRequest(req);
    res.engagement_gate = gate_out.gate_payload;
    if (gate_out.gate_event.has_value()) {
      if (const auto st = publisher_.OnGateDecisionEvent(*gate_out.gate_event, engine_.state());
          st.has_value()) {
        res.status_notifications.push_back(*st);
      }
    }
    return res;
  }

  bool assistance_active() const noexcept { return gate_.assistance_active(); }
  bool post_disengagement_latch() const noexcept { return gate_.post_disengagement_latch(); }
  odd_bench::ODDComplianceState compliance_state() const noexcept { return engine_.state(); }
  odd_bench::ODDStatusCause status_cause() const noexcept { return engine_.cause(); }

 private:
  ODDObservationIngressModule ingress_;
  ODDComplianceEngineModule engine_;
  ODDEngagementGateModule gate_;
  ODDStatusPublisherModule publisher_;
};

}  // namespace de4sdv::odd_monitor
