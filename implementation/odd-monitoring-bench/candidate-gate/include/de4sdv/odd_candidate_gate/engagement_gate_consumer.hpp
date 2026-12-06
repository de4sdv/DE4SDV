// GAP-ODD-001: Bounded mw::com 7423 engagement-gate consumer seam for the INC-DRIVING-002 candidate.
//
// Wraps candidate driving-command publication without altering VisionPilot decision modules,
// without mutating implementation/driver-assistance-bench/ baseline behavior, and with zero
// interface toward independent emergency braking (REQ-ODD-009, REQ-ODD-012).
#pragma once

#include <cstdint>
#include <functional>

#include "de4sdv/odd_bench/payloads.hpp"

namespace de4sdv::odd_candidate_gate {

class ODDEngagementGateConsumer {
 public:
  // Starts strictly fail-closed until a valid monotonic permit gate arrives on mw::com 7423.
  bool OnEngagementGate(const odd_bench::ODDEngagementGateEventPayload& gate) noexcept {
    if (gate.sequence_count == 0U || gate.sequence_count <= last_sequence_count_) {
      ++rejected_sequence_count_;
      return false;
    }
    last_sequence_count_ = gate.sequence_count;
    last_gate_kind_ = gate.gate_kind;
    last_cause_ = gate.cause;
    last_issue_time_s_ = gate.issue_time_s;

    switch (gate.gate_kind) {
      case odd_bench::ODDEngagementGateKind::kPermit:
        permitted_ = true;
        disengaged_ = false;
        ++permit_count_;
        return true;
      case odd_bench::ODDEngagementGateKind::kInhibit:
        permitted_ = false;
        ++inhibit_count_;
        return true;
      case odd_bench::ODDEngagementGateKind::kControlledDisengage:
        permitted_ = false;
        disengaged_ = true;
        ++disengage_count_;
        return true;
    }
    // Defensive fail-closed fallback on unexpected enum value.
    permitted_ = false;
    return false;
  }

  bool permitted() const noexcept { return permitted_; }
  bool disengaged() const noexcept { return disengaged_; }
  std::uint32_t last_sequence_count() const noexcept { return last_sequence_count_; }
  odd_bench::ODDEngagementGateKind last_gate_kind() const noexcept { return last_gate_kind_; }
  odd_bench::ODDStatusCause last_cause() const noexcept { return last_cause_; }
  double last_issue_time_s() const noexcept { return last_issue_time_s_; }
  std::uint64_t permit_count() const noexcept { return permit_count_; }
  std::uint64_t inhibit_count() const noexcept { return inhibit_count_; }
  std::uint64_t disengage_count() const noexcept { return disengage_count_; }
  std::uint64_t rejected_sequence_count() const noexcept { return rejected_sequence_count_; }

 private:
  bool permitted_ = false;
  bool disengaged_ = false;
  std::uint32_t last_sequence_count_ = 0;
  odd_bench::ODDEngagementGateKind last_gate_kind_ = odd_bench::ODDEngagementGateKind::kInhibit;
  odd_bench::ODDStatusCause last_cause_ = odd_bench::ODDStatusCause::kStartupWarmup;
  double last_issue_time_s_ = 0.0;
  std::uint64_t permit_count_ = 0;
  std::uint64_t inhibit_count_ = 0;
  std::uint64_t disengage_count_ = 0;
  std::uint64_t rejected_sequence_count_ = 0;
};

// Bounded wrapper around the INC-DRIVING-002 DrivingCommandWriter sink.
class GatedCandidateCommandForwarder {
 public:
  using CommandSink = std::function<bool(double steering_rad, double acceleration, double sim_time_s)>;

  GatedCandidateCommandForwarder(const ODDEngagementGateConsumer* consumer, CommandSink sink)
      : consumer_(consumer), sink_(std::move(sink)) {}

  bool TryForwardCommand(double steering_rad, double acceleration, double sim_time_s) {
    if (consumer_ == nullptr || !consumer_->permitted()) {
      ++withheld_count_;
      return false;
    }
    if (!sink_) {
      return false;
    }
    const bool ok = sink_(steering_rad, acceleration, sim_time_s);
    if (ok) {
      ++forwarded_count_;
    }
    return ok;
  }

  std::uint64_t forwarded_count() const noexcept { return forwarded_count_; }
  std::uint64_t withheld_count() const noexcept { return withheld_count_; }

 private:
  const ODDEngagementGateConsumer* consumer_;
  CommandSink sink_;
  std::uint64_t forwarded_count_ = 0;
  std::uint64_t withheld_count_ = 0;
};

}  // namespace de4sdv::odd_candidate_gate
