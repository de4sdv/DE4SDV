// System 1 ODDRulesetAndIdentityService core (carries oddRulesetAuthority: REQ-ODD-001, REQ-ODD-013).
//
// Starts first under Launch Manager before ODDComplianceMonitorSCOREApplication:
// 1. Loads all highway ODD bounds offline solely from highway_corridor.openodd.json.
// 2. Computes its SHA-256 digest and atomically writes odd_run_identity.json BEFORE
//    publishing bounds on mw::com 7420 or allowing the first COD sample.
// 3. Publishes ODDRulesetBoundsPayload at startup and at 1 Hz for late subscribers.
// Zero hard-coded threshold overrides and zero downstream input.
#pragma once

#include <chrono>
#include <cstdio>
#include <ctime>
#include <filesystem>
#include <fstream>
#include <functional>
#include <map>
#include <sstream>
#include <string>

#include "de4sdv/odd_bench/openodd_loader.hpp"
#include "de4sdv/odd_bench/payloads.hpp"
#include "de4sdv/odd_bench/sha256.hpp"

namespace de4sdv::odd_monitor {

struct RunIdentityLaunchContext {
  std::string run_identity;
  std::string scenario_id;
  std::string build_git_commit;
  std::string source_diff_path;
  std::map<std::string, std::string> runtime_settings;
};

namespace detail {

inline std::string EscapeJsonString(std::string_view s) {
  std::string out;
  out.reserve(s.size() + 8);
  for (char c : s) {
    switch (c) {
      case '"': out += "\\\""; break;
      case '\\': out += "\\\\"; break;
      case '\b': out += "\\b"; break;
      case '\f': out += "\\f"; break;
      case '\n': out += "\\n"; break;
      case '\r': out += "\\r"; break;
      case '\t': out += "\\t"; break;
      default: {
        const auto uc = static_cast<unsigned char>(c);
        if (uc < 0x20U) {
          char esc[7];
          std::snprintf(esc, sizeof(esc), "\\u%04x", static_cast<unsigned>(uc));
          out += esc;
        } else {
          out.push_back(c);
        }
        break;
      }
    }
  }
  return out;
}

inline std::string CurrentUtcIso8601() {
  const auto now = std::chrono::system_clock::now();
  const std::time_t tt = std::chrono::system_clock::to_time_t(now);
  std::tm utc_tm{};
#if defined(_WIN32)
  if (gmtime_s(&utc_tm, &tt) != 0) return {};
#else
  if (gmtime_r(&tt, &utc_tm) == nullptr) return {};
#endif
  char buf[sizeof("YYYY-MM-DDTHH:MM:SSZ")];
  if (std::strftime(buf, sizeof(buf), "%Y-%m-%dT%H:%M:%SZ", &utc_tm) != sizeof(buf) - 1) return {};
  return std::string(buf);
}

}  // namespace detail

class ODDRulesetAndIdentityServiceCore {
 public:
  using BoundsSink = std::function<void(const odd_bench::ODDRulesetBoundsPayload&, double)>;

  bool Initialize(const std::string& openodd_json_path,
                  const std::string& identity_output_path,
                  const RunIdentityLaunchContext& ctx,
                  std::string& err) {
    initialized_ = false;
    identity_written_ = false;
    publish_count_ = 0;

    if (!odd_bench::LoadOpenOddRulesetFile(openodd_json_path, artifact_, err)) {
      return false;
    }

    std::string diff_sha256 = odd_bench::Sha256Hex("");
    std::size_t diff_bytes = 0;
    if (!ctx.source_diff_path.empty()) {
      std::ifstream dif(ctx.source_diff_path, std::ios::binary);
      if (!dif.is_open()) {
        err = "cannot open source diff file: " + ctx.source_diff_path;
        return false;
      }
      std::ostringstream dss;
      dss << dif.rdbuf();
      const std::string diff_content = dss.str();
      diff_bytes = diff_content.size();
      diff_sha256 = odd_bench::Sha256Hex(diff_content);
    }

    if (!WriteIdentityFileAtomic(identity_output_path, openodd_json_path, ctx, diff_sha256, diff_bytes, err)) {
      return false;
    }

    identity_written_ = true;
    initialized_ = true;
    return true;
  }

  // Publishes loaded ruleset bounds on mw::com 7420 ONLY after odd_run_identity.json exists on disk.
  bool PublishBounds(double sim_time_s, const BoundsSink& sink) {
    if (!initialized_ || !identity_written_ || !artifact_.bounds.loaded) {
      return false;
    }
    if (sink) {
      sink(artifact_.bounds, sim_time_s);
    }
    ++publish_count_;
    return true;
  }

  bool initialized() const noexcept { return initialized_; }
  bool identity_written() const noexcept { return identity_written_; }
  std::uint64_t publish_count() const noexcept { return publish_count_; }
  const odd_bench::LoadedOpenOddArtifact& artifact() const noexcept { return artifact_; }
  const odd_bench::ODDRulesetBoundsPayload& bounds() const noexcept { return artifact_.bounds; }

 private:
  bool WriteIdentityFileAtomic(const std::string& output_path,
                               const std::string& openodd_json_path,
                               const RunIdentityLaunchContext& ctx,
                               const std::string& diff_sha256,
                               std::size_t diff_bytes,
                               std::string& err) {
    namespace fs = std::filesystem;
    const fs::path target(output_path);
    if (target.has_parent_path()) {
      std::error_code ec;
      fs::create_directories(target.parent_path(), ec);
      if (ec) {
        err = "failed creating identity directory: " + ec.message();
        return false;
      }
    }

    const auto written_wall_utc = detail::CurrentUtcIso8601();
    if (written_wall_utc.empty()) {
      err = "failed to format the identity timestamp in UTC";
      return false;
    }
    std::ostringstream js;
    js << "{\n";
    js << "  \"schema\": \"de4sdv.odd_run_identity.v1\",\n";
    js << "  \"run_identity\": \"" << detail::EscapeJsonString(ctx.run_identity) << "\",\n";
    js << "  \"scenario_id\": \"" << detail::EscapeJsonString(ctx.scenario_id) << "\",\n";
    js << "  \"configuration_identity\": \"" << detail::EscapeJsonString(artifact_.configuration_identity) << "\",\n";
    js << "  \"receipt_sha256\": \"" << detail::EscapeJsonString(artifact_.receipt_sha256) << "\",\n";
    js << "  \"model_git_commit\": \"" << detail::EscapeJsonString(artifact_.model_git_commit) << "\",\n";
    js << "  \"build_git_commit\": \"" << detail::EscapeJsonString(ctx.build_git_commit) << "\",\n";
    js << "  \"source_diff_path\": \"" << detail::EscapeJsonString(ctx.source_diff_path) << "\",\n";
    js << "  \"source_diff_sha256\": \"" << diff_sha256 << "\",\n";
    js << "  \"source_diff_bytes\": " << diff_bytes << ",\n";
    js << "  \"openodd_artifact_name\": \"" << detail::EscapeJsonString(artifact_.artifact_filename) << "\",\n";
    js << "  \"openodd_artifact_path\": \"" << detail::EscapeJsonString(openodd_json_path) << "\",\n";
    js << "  \"openodd_sha256\": \"" << artifact_.openodd_sha256 << "\",\n";
    js << "  \"openodd_module_name\": \"" << detail::EscapeJsonString(artifact_.module_name) << "\",\n";
    js << "  \"recorded_before_first_cod_sample\": true,\n";
    js << "  \"written_wall_utc\": \"" << written_wall_utc << "\",\n";
    js << "  \"runtime_settings\": {\n";
    std::size_t idx = 0;
    for (const auto& [k, v] : ctx.runtime_settings) {
      js << "    \"" << detail::EscapeJsonString(k) << "\": \"" << detail::EscapeJsonString(v) << "\"";
      if (++idx < ctx.runtime_settings.size()) js << ",";
      js << "\n";
    }
    js << "  }\n";
    js << "}\n";

    const fs::path tmp_path = target.string() + ".tmp";
    {
      std::ofstream ofs(tmp_path, std::ios::binary | std::ios::trunc);
      if (!ofs.is_open()) {
        err = "cannot open temp identity file for writing: " + tmp_path.string();
        return false;
      }
      const std::string body = js.str();
      ofs.write(body.data(), static_cast<std::streamsize>(body.size()));
      ofs.flush();
      if (!ofs.good()) {
        err = "failed writing temp identity file: " + tmp_path.string();
        return false;
      }
    }

    std::error_code ec;
    fs::rename(tmp_path, target, ec);
    if (ec) {
      err = "failed atomic rename of identity file: " + ec.message();
      return false;
    }
    return true;
  }

  odd_bench::LoadedOpenOddArtifact artifact_{};
  bool initialized_ = false;
  bool identity_written_ = false;
  std::uint64_t publish_count_ = 0;
};

}  // namespace de4sdv::odd_monitor
