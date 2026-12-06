// Test-only mock of Eclipse S-CORE 0.6.0 score/mw/com/runtime.h for zero-spend compilation checks.
#pragma once

#include <string>

namespace score::mw::com::runtime {

struct RuntimeConfiguration {
  std::string config_path;
};

inline void InitializeRuntime(const RuntimeConfiguration&) {}

}  // namespace score::mw::com::runtime
