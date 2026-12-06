// Eclipse S-CORE bootstrap entrypoint for ODDRulesetAndIdentityService (applicationId 3620).
// Starts first under Launch Manager, writes odd_run_identity.json before publishing bounds on mw::com 7420.
// Live LoLa skeleton binding remains open in GAP-ODD-003; under DE4SDV_WITH_SCORE_MW_COM this
// entrypoint initializes S-CORE runtime via RuntimeConfiguration and fails closed until skeleton
// wiring is added on the S-CORE target host.
#include <iostream>
#include <string>

#include "de4sdv/odd_monitor/ruleset_identity_service.hpp"

#ifdef DE4SDV_WITH_SCORE_MW_COM
#include "score/mw/com/runtime.h"
#include "score/mw/com/runtime_configuration.h"
#endif

int main(int argc, char** argv) {
  std::string openodd_path;
  std::string identity_path;
  std::string mw_com_config;
  std::string run_identity = "score-odd-run";
  std::string scenario_id = "SC-ODD-001";
  std::string build_commit = "unknown";
  std::string diff_path;

  for (int i = 1; i < argc; ++i) {
    const std::string arg(argv[i]);
    auto next = [&](std::string& dst) -> bool {
      if (i + 1 >= argc) return false;
      dst = argv[++i];
      return true;
    };
    if (arg == "--openodd-json" && next(openodd_path)) continue;
    if (arg == "--identity-out" && next(identity_path)) continue;
    if (arg == "--mw-com-config" && next(mw_com_config)) continue;
    if (arg == "--run-identity" && next(run_identity)) continue;
    if (arg == "--scenario-id" && next(scenario_id)) continue;
    if (arg == "--build-commit" && next(build_commit)) continue;
    if (arg == "--source-diff" && next(diff_path)) continue;
    std::cerr << "Unknown or incomplete argument: " << arg << "\n";
    return 2;
  }

  if (openodd_path.empty() || identity_path.empty()) {
    std::cerr << "Usage: odd_ruleset_and_identity_service --openodd-json <file> --identity-out <file> "
                 "[--mw-com-config <file>]\n";
    return 2;
  }

  de4sdv::odd_monitor::ODDRulesetAndIdentityServiceCore service;
  de4sdv::odd_monitor::RunIdentityLaunchContext ctx{};
  ctx.run_identity = run_identity;
  ctx.scenario_id = scenario_id;
  ctx.build_git_commit = build_commit;
  ctx.source_diff_path = diff_path;
  ctx.runtime_settings = {
      {"mw_com_config", mw_com_config},
      {"mw_com_service_id", "7420"},
      {"application_id", "3620"},
      {"republish_rate_hz", "1"},
  };

  std::string err;
  if (!service.Initialize(openodd_path, identity_path, ctx, err)) {
    std::cerr << "ODDRulesetAndIdentityService startup error: " << err << "\n";
    return 1;
  }

#ifdef DE4SDV_WITH_SCORE_MW_COM
  if (mw_com_config.empty()) {
    std::cerr << "ERROR: --mw-com-config is required when built with DE4SDV_WITH_SCORE_MW_COM.\n";
    return 2;
  }
  score::mw::com::runtime::InitializeRuntime(
      score::mw::com::runtime::RuntimeConfiguration{mw_com_config});
  std::cerr << "BLOCKED (GAP-ODD-003): live LoLa mw::com 7420 skeleton publisher wiring is pending "
               "live S-CORE host integration; failing closed instead of looping silently.\n";
  return 2;
#else
  std::cerr << "Built without DE4SDV_WITH_SCORE_MW_COM; identity written cleanly to " << identity_path
            << " (sha256=" << service.artifact().openodd_sha256 << ").\n";
  return 0;
#endif
}
