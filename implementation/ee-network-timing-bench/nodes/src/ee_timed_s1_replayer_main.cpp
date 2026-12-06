// DE4SDV timed virtual E/E bench (INC-EE-002): Eclipse S-CORE mw::com publisher
// replaying the SHA-256-verified INC-DRIVING-002 S1 binary driving-command
// stream over service 7411 (applicationId 3512, >= 200 commands at 100 ms).
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <string>
#include <thread>
#include <vector>

#include "de4sdv/ee_bench/driving_command.h"
#include "score/mw/com/runtime.h"
#include "score/mw/com/types.h"

namespace {

template <typename Trait>
struct DrivingCommandInterface : public Trait::Base {
  using Trait::Base::Base;
  typename Trait::template Event<de4sdv::ee_bench::DrivingCommandEventPayload>
      driving_command{*this, "driving_command"};
};
using DrivingCommandSkeleton = score::mw::com::AsSkeleton<DrivingCommandInterface>;
constexpr const char* kDrivingCommandSpecifier = "de4sdv/driver_assistance/driving_command";

std::int64_t MonotonicNs() {
  return std::chrono::duration_cast<std::chrono::nanoseconds>(
             std::chrono::steady_clock::now().time_since_epoch())
      .count();
}

}  // namespace

int main(int argc, char** argv) {
  std::string manifest;
  std::string streamPath;
  std::string logPath;
  int maxCount = 200;
  int periodMs = 100;
  int warmupMs = 1000;
  int lingerMs = 500;
  for (int i = 1; i < argc; ++i) {
    const std::string a = argv[i];
    if (a == "--manifest" && i + 1 < argc) manifest = argv[++i];
    else if (a == "--stream" && i + 1 < argc) streamPath = argv[++i];
    else if (a == "--log" && i + 1 < argc) logPath = argv[++i];
    else if (a == "--count" && i + 1 < argc) maxCount = std::atoi(argv[++i]);
    else if (a == "--period-ms" && i + 1 < argc) periodMs = std::atoi(argv[++i]);
    else if (a == "--warmup-ms" && i + 1 < argc) warmupMs = std::atoi(argv[++i]);
    else if (a == "--linger-ms" && i + 1 < argc) lingerMs = std::atoi(argv[++i]);
  }
  if (manifest.empty() || streamPath.empty()) {
    std::fprintf(stderr,
                 "usage: ee_timed_s1_replayer --manifest <json> --stream <bin> "
                 "[--log <jsonl>] [--count 200] [--period-ms 100]\n");
    return 1;
  }

  std::ifstream in(streamPath, std::ios::binary);
  if (!in) {
    std::fprintf(stderr, "ee_timed_s1_replayer: cannot open %s\n", streamPath.c_str());
    return 2;
  }
  std::vector<de4sdv::ee_bench::DrivingCommandEventPayload> cmds;
  de4sdv::ee_bench::DrivingCommandEventPayload item{};
  while (in.read(reinterpret_cast<char*>(&item), sizeof(item))) {
    if (de4sdv::ee_bench::DrivingCommandCheckValue(item) != item.checkValue) {
      std::fprintf(stderr, "ee_timed_s1_replayer: input CRC mismatch at seq=%u\n",
                   item.sequenceCount);
      return 3;
    }
    cmds.push_back(item);
    if (maxCount > 0 && static_cast<int>(cmds.size()) >= maxCount) break;
  }
  if (cmds.empty()) return 4;

  std::FILE* log = logPath.empty() ? stdout : std::fopen(logPath.c_str(), "w");
  if (log == nullptr) return 5;
  if (log != stdout) {
    (void)std::setvbuf(log, nullptr, _IOFBF, 262144);
  }

  score::mw::com::runtime::InitializeRuntime(
      score::mw::com::runtime::RuntimeConfiguration{manifest});
  auto spec = score::mw::com::InstanceSpecifier::Create(std::string{kDrivingCommandSpecifier});
  if (!spec.has_value()) return 6;
  auto skelRes = DrivingCommandSkeleton::Create(spec.value());
  if (!skelRes.has_value()) return 7;
  auto skel = std::move(skelRes).value();
  if (!skel.OfferService().has_value()) return 8;

  std::fprintf(log, "{\"event\":\"replayer.offered\",\"count\":%zu,\"period_ms\":%d}\n",
               cmds.size(), periodMs);
  std::fflush(log);
  std::this_thread::sleep_for(std::chrono::milliseconds(warmupMs));

  int sent = 0;
  const auto streamStart = std::chrono::steady_clock::now();
  for (const auto& cmd : cmds) {
    auto slotRes = skel.driving_command.Allocate();
    if (!slotRes.has_value()) return 9;
    auto slot = std::move(slotRes).value();
    *slot = cmd;
    const std::int64_t txMonoNs = MonotonicNs();
    if (!skel.driving_command.Send(std::move(slot)).has_value()) return 10;
    ++sent;
    std::fprintf(log,
                 "{\"event\":\"replayer.sent\",\"seq\":%u,\"issue_sim_s\":%.6f,"
                 "\"tx_mono_ns\":%lld,\"checkValue\":%u}\n",
                 cmd.sequenceCount, cmd.issueTime, static_cast<long long>(txMonoNs),
                 cmd.checkValue);
    std::this_thread::sleep_until(
        streamStart + std::chrono::milliseconds(static_cast<std::int64_t>(sent) * periodMs));
  }
  std::this_thread::sleep_for(std::chrono::milliseconds(lingerMs));
  skel.StopOfferService();
  std::fprintf(log, "{\"event\":\"replayer.done\",\"sent\":%d}\n", sent);
  std::fflush(log);
  if (log != stdout) std::fclose(log);
  return 0;
}
