// Native C++20 unit tests for GAP-ODD-001 candidate engagement-gate consumer seam.
#include <iostream>
#include <vector>

#include "de4sdv/odd_candidate_gate/engagement_gate_consumer.hpp"

using namespace de4sdv::odd_bench;
using namespace de4sdv::odd_candidate_gate;

int main() {
  ODDEngagementGateConsumer gate;
  std::vector<double> forwarded_times;
  GatedCandidateCommandForwarder forwarder(
      &gate, [&](double, double, double t) {
        forwarded_times.push_back(t);
        return true;
      });

  // Fail-closed before any permit arrives.
  if (gate.permitted() || forwarder.TryForwardCommand(0.01, 0.5, 1.0) || forwarder.withheld_count() != 1U) {
    std::cerr << "FAIL: consumer must start fail-closed\n";
    return 1;
  }

  // Explicit inhibit keeps candidate suppressed.
  if (!gate.OnEngagementGate(ODDEngagementGateEventPayload{
          ODDEngagementGateKind::kInhibit, ODDStatusCause::kOutsidePrecipitation, 2.0, 1U}) ||
      gate.permitted() || forwarder.TryForwardCommand(0.01, 0.5, 2.1)) {
    std::cerr << "FAIL: inhibit must suppress candidate commands\n";
    return 1;
  }

  // Permit opens command forwarding.
  if (!gate.OnEngagementGate(ODDEngagementGateEventPayload{
          ODDEngagementGateKind::kPermit, ODDStatusCause::kNominalInsideEnvelope, 4.0, 2U}) ||
      !gate.permitted() || !forwarder.TryForwardCommand(0.02, 0.3, 4.1) || forwarded_times.size() != 1U) {
    std::cerr << "FAIL: permit must allow command forwarding\n";
    return 1;
  }

  // Stale / replayed sequence count is rejected without altering gate state.
  if (gate.OnEngagementGate(ODDEngagementGateEventPayload{
          ODDEngagementGateKind::kInhibit, ODDStatusCause::kOutsideEgoSpeed, 3.0, 2U}) ||
      !gate.permitted() || gate.rejected_sequence_count() != 1U) {
    std::cerr << "FAIL: stale sequence count must be rejected\n";
    return 1;
  }

  // Controlled disengagement immediately suppresses commands until a fresh permit arrives.
  if (!gate.OnEngagementGate(ODDEngagementGateEventPayload{
          ODDEngagementGateKind::kControlledDisengage, ODDStatusCause::kOutsideEgoSpeed, 5.0, 3U}) ||
      gate.permitted() || !gate.disengaged() || forwarder.TryForwardCommand(0.02, 0.3, 5.1) ||
      forwarded_times.size() != 1U) {
    std::cerr << "FAIL: controlledDisengage must immediately suppress commands\n";
    return 1;
  }

  // New permit strictly later restores forwarding.
  if (!gate.OnEngagementGate(ODDEngagementGateEventPayload{
          ODDEngagementGateKind::kPermit, ODDStatusCause::kNominalInsideEnvelope, 9.0, 4U}) ||
      !gate.permitted() || gate.disengaged() || !forwarder.TryForwardCommand(0.0, 0.1, 9.1) ||
      forwarded_times.size() != 2U) {
    std::cerr << "FAIL: fresh permit after recovery must restore forwarding\n";
    return 1;
  }

  std::cout << "All GAP-ODD-001 candidate gate consumer unit tests passed!\n";
  return 0;
}
