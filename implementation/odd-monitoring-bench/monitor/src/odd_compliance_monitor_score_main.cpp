// Eclipse S-CORE bootstrap entrypoint for ODDComplianceMonitorSCOREApplication (applicationId 3621).
// Target subscriptions: 7420, 7421, 7422, 7425. Target publications: 7423, 7424. Zero AEBS interface (REQ-ODD-012).
// Live LoLa proxy/skeleton binding remains open in GAP-ODD-003; under DE4SDV_WITH_SCORE_MW_COM this
// entrypoint initializes S-CORE runtime via RuntimeConfiguration and fails closed until live wiring lands.
#include <iostream>
#include <string>

#include "de4sdv/odd_monitor/monitor_core.hpp"

#ifdef DE4SDV_WITH_SCORE_MW_COM
#include "score/mw/com/runtime.h"
#include "score/mw/com/runtime_configuration.h"
#endif

int main(int argc, char** argv) {
  std::string mw_com_config;
  for (int i = 1; i < argc; ++i) {
    const std::string arg(argv[i]);
    if (arg == "--mw-com-config" && i + 1 < argc) {
      mw_com_config = argv[++i];
      continue;
    }
    std::cerr << "Unknown or incomplete argument: " << arg << "\n";
    return 2;
  }

  de4sdv::odd_monitor::ODDComplianceMonitorSCOREApplicationCore monitor;

#ifdef DE4SDV_WITH_SCORE_MW_COM
  if (mw_com_config.empty()) {
    std::cerr << "ERROR: --mw-com-config is required when built with DE4SDV_WITH_SCORE_MW_COM.\n";
    return 2;
  }
  score::mw::com::runtime::InitializeRuntime(
      score::mw::com::runtime::RuntimeConfiguration{mw_com_config});
  std::cerr << "BLOCKED (GAP-ODD-003): live LoLa mw::com 7420..7425 proxy/skeleton wiring is pending "
               "live S-CORE host integration (initial state="
            << de4sdv::odd_bench::ToString(monitor.compliance_state())
            << "); failing closed instead of looping silently.\n";
  return 2;
#else
  std::cerr << "Built without DE4SDV_WITH_SCORE_MW_COM; initial compliance_state="
            << de4sdv::odd_bench::ToString(monitor.compliance_state()) << "\n";
  return 0;
#endif
}
