// Test-only hooks for a private copy of the pinned CPU pipeline.
#pragma once

#include <onnxruntime_cxx_api.h>

#include <cstddef>
#include <memory>
#include <string>
#include <vector>

namespace witness {
std::unique_ptr<Ort::Session> open(const Ort::Env& env, const std::string& path, Ort::SessionOptions& options);
std::vector<Ort::Value> run(const std::string& role, Ort::Session& session, const Ort::RunOptions& options,
                            const char* const* inputs, const Ort::Value* values, std::size_t count,
                            const char* const* outputs, std::size_t requested);
void joined();
void longitudinal(bool drive_target, bool speed_target);
void lateral(bool initialized, bool path_valid, bool drive_valid);
}  // namespace witness
