// Host-only probe. No vehicle, command output, middleware or changes to the candidate build.
#include "inference_witness.h"
#include "sha256.h"
#include <de4sdv/score_interface/score_warning_request_publisher.hpp>
#include <models/inference.hpp>
#include <planning/longitudinal_planning.hpp>

#include <chrono>
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <sstream>
#include <stdexcept>

namespace witness {
using de4sdv::driver_assistance::identity::Sha256;
using de4sdv::driver_assistance::identity::Sha256Hex;
using namespace std::chrono;

static auto now_ns() {
  return duration_cast<nanoseconds>(steady_clock::now().time_since_epoch()).count();
}

static std::string read(const std::string& path) {
  std::ifstream file(path, std::ios::binary);
  std::ostringstream data;
  data << file.rdbuf();
  if (!file || !data) throw std::runtime_error("cannot read " + path);
  return data.str();
}

// One pipeline, one producer thread per role, one process per trial. Only the main
// thread opens/replaces sessions and clears the slots, outside process().
struct Slot {
  const Ort::Session* handle = nullptr;
  unsigned generation = 0;
  std::string loaded, id, call;
};
static std::map<std::string, Slot> slots;
static int frame;
static std::int64_t join_ns;
static std::string lead_gate, curvature_gate;

std::unique_ptr<Ort::Session> open(const Ort::Env& env, const std::string& path, Ort::SessionOptions& options) {
  const auto role = std::filesystem::path(path).stem().string();
  const auto data = read(path);
  options.SetIntraOpNumThreads(1).SetInterOpNumThreads(1);
  auto session = std::make_unique<Ort::Session>(env, data.data(), data.size(), options);
  auto& slot = slots[role.substr(0, role.find('_'))];
  slot.handle = session.get();
  ++slot.generation;
  slot.loaded = Sha256Hex(data);
  return session;
}

static void tensors(std::ostream& out, const char* const* names, const Ort::Value* values, std::size_t count) {
  out << '[';
  for (std::size_t i = 0; i < count; ++i) {
    const auto info = values[i].GetTensorTypeAndShapeInfo();
    if (info.GetElementType() != ONNX_TENSOR_ELEMENT_DATA_TYPE_FLOAT) throw std::runtime_error("not float32");
    Sha256 sha;
    sha.Update(values[i].GetTensorData<float>(), info.GetElementCount() * sizeof(float));
    out << (i ? "," : "") << "{\"name\":" << std::quoted(names[i]) << ",\"shape\":[";
    const auto shape = info.GetShape();
    for (std::size_t j = 0; j < shape.size(); ++j) out << (j ? "," : "") << shape[j];
    out << "],\"sha256\":\"" << sha.HexDigest() << "\"}";
  }
  out << ']';
}

std::vector<Ort::Value> run(const std::string& role, Ort::Session& session, const Ort::RunOptions& options,
                            const char* const* inputs, const Ort::Value* values, std::size_t count,
                            const char* const* outputs, std::size_t requested) {
  auto& slot = slots.at(role);
  if (slot.handle != &session || !slot.call.empty()) throw std::runtime_error("unexpected session or repeat call");
  const auto before = now_ns();
  slot.id = role + ":" + std::to_string(slot.generation) + ":" + std::to_string(frame);
  std::ostringstream row;
  row << "{\"id\":" << std::quoted(slot.id) << ",\"generation\":" << slot.generation
      << ",\"loaded\":" << std::quoted(slot.loaded) << ",\"inputs\":";
  tensors(row, inputs, values, count);
  const auto start = now_ns();
  auto results = session.Run(options, inputs, values, count, outputs, requested);
  const auto end = now_ns();
  row << ",\"outputs\":";
  tensors(row, outputs, results.data(), results.size());
  row << ",\"start_ns\":" << start << ",\"end_ns\":" << end
      << ",\"observation_ns\":" << (start - before) + (now_ns() - end) << '}';
  slot.call = row.str();
  return results;
}

void joined() {
  join_ns = now_ns();  // after all three future::get calls, before either fusion update
  for (const auto& entry : slots) {
    if (entry.second.call.empty()) throw std::runtime_error("missing result at join");
  }
}

// Record both pairs where the fusion code actually evaluates them. A valid
// model result can still fail the path fit or the forward-target threshold.
void longitudinal(bool drive_target, bool speed_target) {
  if (!join_ns || !lead_gate.empty()) throw std::runtime_error("unexpected target gate");
  std::ostringstream data;
  data << std::boolalpha << ",\"longitudinal\":[" << std::quoted(slots.at("autodrive").id) << ','
       << std::quoted(slots.at("autospeed").id) << "],\"drive_target\":" << drive_target
       << ",\"speed_target\":" << speed_target;
  lead_gate = data.str();
}

void lateral(bool initialized, bool path_valid, bool drive_valid) {
  if (lead_gate.empty() || !curvature_gate.empty() || !drive_valid) throw std::runtime_error("unexpected path gate");
  std::ostringstream data;
  data << std::boolalpha << ",\"lateral\":[" << std::quoted(slots.at("autosteer").id) << ','
       << std::quoted(slots.at("autodrive").id) << "],\"filter_initialized\":" << initialized
       << ",\"path_fit\":" << path_valid;
  curvature_gate = data.str();
}

static bool warning(double acceleration) {
  std::vector<Warning> warnings;
  // The exact FCW/AEB branch from the pinned planner. Do not simulate the lateral solver.
#include "warning_branch.inc"
  return de4sdv::score_interface::HoldsForwardCollisionWarningOrEmergencyBraking(warnings);
}

static void trial() {
  namespace fs = std::filesystem;
  using namespace visionpilot;
  cv::setNumThreads(1);
  const std::string steer = "modules/models/weights/autosteer_fp32.onnx";
  const auto overwrite = fs::copy_options::overwrite_existing;
  fs::copy_file(steer, "original.onnx");
  engine::OnnxEngine engine(engine::Config{});
  models::InferencePipeline pipeline(engine, models::Config{});
  const cv::Mat resized(512, 1024, CV_8UC3, cv::Scalar(180, 120, 160));
  const cv::Mat h = (cv::Mat_<double>(3, 3) << 0., 15./511., 1., 16./1024., 0., -8., 0., 0., 1.);
  pipeline.set_H_resized(h, resized.size());
  LongitudinalPlanner planner(LongitudinalPlanner::Config{20.0});
  std::ofstream out("trace.jsonl");
  out.exceptions(std::ios::failbit | std::ios::badbit);
  out << std::setprecision(17) << std::boolalpha;
  out << "{\"runtime\":" << std::quoted(OrtGetApiBase()->GetVersionString())
      << ",\"provider\":" << std::quoted(engine.config().provider) << ",\"opencv\":"
      << std::quoted(cv::getVersionString()) << "}\n";
  int previous = 0;
  for (frame = 1; frame <= 8; ++frame) {
    if (frame == 3) fs::copy_file("modules/models/weights/autosteer_int8.onnx", steer, overwrite);
    if (frame == 5) fs::copy_file("original.onnx", steer, overwrite);
    if (frame == 4 || frame == 6) pipeline.reopen_for_probe(engine, steer);
    if (frame == 7) {
      pipeline.reset();
      previous = 0;
    }
    for (auto& entry : slots) entry.second.call.clear();
    lead_gate.clear();
    curvature_gate.clear();
    join_ns = 0;
    const auto visible = Sha256Hex(read(steer));
    const cv::Mat warped(512, 1024, CV_8UC3, cv::Scalar(frame * 10, 100, 160));
    const auto begin = now_ns();
    const auto r = pipeline.process(warped, resized);
    if (frame == 1 || frame == 7) {
      if (r || join_ns) throw std::runtime_error("unexpected primer result");
      for (const auto& entry : slots) {
        if (!entry.second.call.empty()) throw std::runtime_error("unexpected primer call");
      }
      continue;
    }
    if (!r || curvature_gate.empty() || !r->auto_drive.valid || !r->auto_steer.valid || !r->auto_speed.valid)
      throw std::runtime_error("incomplete inference");
    const bool lead = r->cipo.valid && r->cipo.distance_m < 150.0;
    const double accel = planner.compute_acceleration(r->lateral.curvature, 15.0, lead,
                                                     lead ? r->cipo.velocity_ms : 20.0, r->cipo.distance_m);
    const bool requested = warning(accel);
    const auto decision = now_ns();

    out << "{\"frame\":" << frame << ",\"pipeline_frame\":" << r->frame_id
        << ",\"previous\":" << (previous ? std::to_string(previous) : "null")
        << ",\"visible\":" << std::quoted(visible) << ",\"calls\":{";
    bool first = true;
    for (const auto& [role, slot] : slots) {
      out << (first ? "" : ",") << std::quoted(role) << ':' << slot.call;
      first = false;
    }
    out << '}' << lead_gate << curvature_gate
        << ",\"begin_ns\":" << begin << ",\"join_ns\":" << join_ns << ",\"decision_ns\":" << decision
        << ",\"lead\":" << lead
        << ",\"curvature\":" << r->lateral.curvature << ",\"acceleration\":" << accel
        << ",\"requested\":" << requested << "}\n";
    previous = frame;
  }
  out.close();
}
}  // namespace witness

int main() {
  try {
    witness::trial();
  } catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
  }
}
