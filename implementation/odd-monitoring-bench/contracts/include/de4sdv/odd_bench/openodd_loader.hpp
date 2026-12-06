// Offline ASAM OpenODD 1.0.0 JSON loader for ODDRulesetAndIdentityService (REQ-ODD-001).
//
// Reads highway_corridor.openodd.json strictly from disk with zero external JSON library,
// zero YAML parser, and zero hard-coded highway threshold overrides.
#pragma once

#include <cctype>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <map>
#include <sstream>
#include <string>
#include <string_view>
#include <variant>
#include <vector>

#include "de4sdv/odd_bench/payloads.hpp"
#include "de4sdv/odd_bench/sha256.hpp"

namespace de4sdv::odd_bench {

struct JsonValue {
  using Array = std::vector<JsonValue>;
  using Object = std::map<std::string, JsonValue>;
  std::variant<std::nullptr_t, bool, double, std::string, Array, Object> data = nullptr;

  bool IsObject() const noexcept { return std::holds_alternative<Object>(data); }
  bool IsArray() const noexcept { return std::holds_alternative<Array>(data); }
  bool IsString() const noexcept { return std::holds_alternative<std::string>(data); }
  bool IsNumber() const noexcept { return std::holds_alternative<double>(data); }
  bool IsBool() const noexcept { return std::holds_alternative<bool>(data); }

  const Object& AsObject() const { return std::get<Object>(data); }
  const Array& AsArray() const { return std::get<Array>(data); }
  const std::string& AsString() const { return std::get<std::string>(data); }
  double AsNumber() const { return std::get<double>(data); }
  bool AsBool() const { return std::get<bool>(data); }

  const JsonValue* Field(const std::string& key) const {
    if (!IsObject()) return nullptr;
    const auto& obj = AsObject();
    auto it = obj.find(key);
    return it == obj.end() ? nullptr : &it->second;
  }
};

class StrictJsonParser {
 public:
  explicit StrictJsonParser(std::string_view src) : src_(src) {}

  bool Parse(JsonValue& out, std::string& err) {
    SkipWs();
    if (!ParseValue(out, err)) return false;
    SkipWs();
    if (pos_ != src_.size()) {
      err = "trailing characters after JSON value";
      return false;
    }
    return true;
  }

 private:
  void SkipWs() {
    while (pos_ < src_.size() && std::isspace(static_cast<unsigned char>(src_[pos_]))) {
      ++pos_;
    }
  }

  bool ParseValue(JsonValue& out, std::string& err) {
    SkipWs();
    if (pos_ >= src_.size()) {
      err = "unexpected end of JSON";
      return false;
    }
    const char ch = src_[pos_];
    if (ch == '{') return ParseObject(out, err);
    if (ch == '[') return ParseArray(out, err);
    if (ch == '"') {
      std::string s;
      if (!ParseString(s, err)) return false;
      out.data = std::move(s);
      return true;
    }
    if (ch == 't' && src_.substr(pos_, 4) == "true") {
      pos_ += 4;
      out.data = true;
      return true;
    }
    if (ch == 'f' && src_.substr(pos_, 5) == "false") {
      pos_ += 5;
      out.data = false;
      return true;
    }
    if (ch == 'n' && src_.substr(pos_, 4) == "null") {
      pos_ += 4;
      out.data = nullptr;
      return true;
    }
    if (ch == '-' || std::isdigit(static_cast<unsigned char>(ch))) {
      return ParseNumber(out, err);
    }
    err = std::string("unexpected token starting with '") + ch + "'";
    return false;
  }

  bool ParseString(std::string& out, std::string& err) {
    if (pos_ >= src_.size() || src_[pos_] != '"') {
      err = "expected '\"'";
      return false;
    }
    ++pos_;
    out.clear();
    while (pos_ < src_.size()) {
      const char ch = src_[pos_++];
      if (ch == '"') return true;
      if (ch == '\\') {
        if (pos_ >= src_.size()) {
          err = "unterminated escape in string";
          return false;
        }
        const char esc = src_[pos_++];
        switch (esc) {
          case '"': out.push_back('"'); break;
          case '\\': out.push_back('\\'); break;
          case '/': out.push_back('/'); break;
          case 'b': out.push_back('\b'); break;
          case 'f': out.push_back('\f'); break;
          case 'n': out.push_back('\n'); break;
          case 'r': out.push_back('\r'); break;
          case 't': out.push_back('\t'); break;
          case 'u': {
            if (pos_ + 4 > src_.size()) {
              err = "incomplete \\uXXXX escape in string";
              return false;
            }
            std::uint32_t cp = 0;
            for (int i = 0; i < 4; ++i) {
              const char hx = src_[pos_++];
              cp <<= 4U;
              if (hx >= '0' && hx <= '9') cp |= static_cast<std::uint32_t>(hx - '0');
              else if (hx >= 'a' && hx <= 'f') cp |= static_cast<std::uint32_t>(hx - 'a' + 10);
              else if (hx >= 'A' && hx <= 'F') cp |= static_cast<std::uint32_t>(hx - 'A' + 10);
              else {
                err = "invalid hex digit in \\uXXXX escape";
                return false;
              }
            }
            if (cp < 0x80U) {
              out.push_back(static_cast<char>(cp));
            } else if (cp < 0x800U) {
              out.push_back(static_cast<char>(0xC0U | (cp >> 6U)));
              out.push_back(static_cast<char>(0x80U | (cp & 0x3FU)));
            } else {
              out.push_back(static_cast<char>(0xE0U | (cp >> 12U)));
              out.push_back(static_cast<char>(0x80U | ((cp >> 6U) & 0x3FU)));
              out.push_back(static_cast<char>(0x80U | (cp & 0x3FU)));
            }
            break;
          }
          default:
            err = std::string("unsupported escape \\") + esc;
            return false;
        }
      } else {
        out.push_back(ch);
      }
    }
    err = "unterminated JSON string";
    return false;
  }

  bool ParseNumber(JsonValue& out, std::string& err) {
    const std::size_t start = pos_;
    if (src_[pos_] == '-') ++pos_;
    const std::size_t int_start = pos_;
    while (pos_ < src_.size() && std::isdigit(static_cast<unsigned char>(src_[pos_]))) ++pos_;
    if (pos_ == int_start) {
      err = "invalid JSON number (missing integer digits)";
      return false;
    }
    if (pos_ < src_.size() && src_[pos_] == '.') {
      ++pos_;
      const std::size_t frac_start = pos_;
      while (pos_ < src_.size() && std::isdigit(static_cast<unsigned char>(src_[pos_]))) ++pos_;
      if (pos_ == frac_start) {
        err = "invalid JSON number (missing fractional digits after '.')";
        return false;
      }
    }
    if (pos_ < src_.size() && (src_[pos_] == 'e' || src_[pos_] == 'E')) {
      ++pos_;
      if (pos_ < src_.size() && (src_[pos_] == '+' || src_[pos_] == '-')) ++pos_;
      const std::size_t exp_start = pos_;
      while (pos_ < src_.size() && std::isdigit(static_cast<unsigned char>(src_[pos_]))) ++pos_;
      if (pos_ == exp_start) {
        err = "invalid JSON number (missing exponent digits)";
        return false;
      }
    }
    const std::string token(src_.substr(start, pos_ - start));
    char* end_ptr = nullptr;
    const double val = std::strtod(token.c_str(), &end_ptr);
    if (end_ptr != token.c_str() + token.size() || !std::isfinite(val)) {
      err = "invalid JSON number: " + token;
      return false;
    }
    out.data = val;
    return true;
  }

  bool ParseArray(JsonValue& out, std::string& err) {
    ++pos_;
    JsonValue::Array arr;
    SkipWs();
    if (pos_ < src_.size() && src_[pos_] == ']') {
      ++pos_;
      out.data = std::move(arr);
      return true;
    }
    while (true) {
      JsonValue elem;
      if (!ParseValue(elem, err)) return false;
      arr.push_back(std::move(elem));
      SkipWs();
      if (pos_ >= src_.size()) {
        err = "unterminated JSON array";
        return false;
      }
      if (src_[pos_] == ']') {
        ++pos_;
        out.data = std::move(arr);
        return true;
      }
      if (src_[pos_] != ',') {
        err = "expected ',' or ']' in JSON array";
        return false;
      }
      ++pos_;
    }
  }

  bool ParseObject(JsonValue& out, std::string& err) {
    ++pos_;
    JsonValue::Object obj;
    SkipWs();
    if (pos_ < src_.size() && src_[pos_] == '}') {
      ++pos_;
      out.data = std::move(obj);
      return true;
    }
    while (true) {
      SkipWs();
      std::string key;
      if (!ParseString(key, err)) return false;
      SkipWs();
      if (pos_ >= src_.size() || src_[pos_] != ':') {
        err = "expected ':' in JSON object";
        return false;
      }
      ++pos_;
      JsonValue val;
      if (!ParseValue(val, err)) return false;
      if (obj.find(key) != obj.end()) {
        err = "duplicate JSON key: " + key;
        return false;
      }
      obj.emplace(std::move(key), std::move(val));
      SkipWs();
      if (pos_ >= src_.size()) {
        err = "unterminated JSON object";
        return false;
      }
      if (src_[pos_] == '}') {
        ++pos_;
        out.data = std::move(obj);
        return true;
      }
      if (src_[pos_] != ',') {
        err = "expected ',' or '}' in JSON object";
        return false;
      }
      ++pos_;
    }
  }

  std::string_view src_;
  std::size_t pos_ = 0;
};

struct LoadedOpenOddArtifact {
  ODDRulesetBoundsPayload bounds{};
  std::string artifact_filename;
  std::string openodd_sha256;
  std::string configuration_identity;
  std::string receipt_sha256;
  std::string model_git_commit;
  std::string module_name;
};

namespace detail {

inline bool CopyCString(const std::string& src, char* dst, std::size_t cap) noexcept {
  if (cap == 0 || src.size() >= cap) return false;
  std::memset(dst, 0, cap);
  std::memcpy(dst, src.data(), src.size());
  return true;
}

template <typename EnumT, typename ParseFn>
inline bool ParseEnumMask(const JsonValue* arr_val, ParseFn parse_fn, std::uint32_t& mask_out, std::string& err,
                          const char* field_name) {
  if (!arr_val || !arr_val->IsArray() || arr_val->AsArray().empty()) {
    err = std::string("missing or empty enum array: ") + field_name;
    return false;
  }
  std::uint32_t mask = 0;
  for (const auto& item : arr_val->AsArray()) {
    if (!item.IsString()) {
      err = std::string("non-string enum entry in ") + field_name;
      return false;
    }
    const auto parsed = parse_fn(item.AsString());
    if (!parsed.has_value()) {
      err = std::string("unknown enum literal '") + item.AsString() + "' in " + field_name;
      return false;
    }
    mask |= EnumBit(*parsed);
  }
  mask_out = mask;
  return true;
}

inline bool RequirePositiveUint32(const JsonValue* parent, const char* key, std::uint32_t& out, std::string& err) {
  const JsonValue* v = parent ? parent->Field(key) : nullptr;
  if (!v || !v->IsNumber()) {
    err = std::string("missing numeric field: ") + key;
    return false;
  }
  const double d = v->AsNumber();
  if (!std::isfinite(d) || d <= 0.0 || std::floor(d) != d || d > static_cast<double>(UINT32_MAX)) {
    err = std::string("field must be a positive integer: ") + key;
    return false;
  }
  out = static_cast<std::uint32_t>(d);
  return true;
}

}  // namespace detail

inline bool LoadOpenOddRulesetJsonBytes(
    std::string_view raw_bytes,
    LoadedOpenOddArtifact& out,
    std::string& err) {
  out = LoadedOpenOddArtifact{};
  JsonValue root;
  StrictJsonParser parser(raw_bytes);
  if (!parser.Parse(root, err) || !root.IsObject()) {
    if (err.empty()) err = "OpenODD JSON root must be an object";
    return false;
  }

  const JsonValue* schema = root.Field("schema");
  const JsonValue* version = root.Field("openodd_version");
  const JsonValue* odd_type = root.Field("odd_type");
  if (!schema || !schema->IsString() || schema->AsString() != "de4sdv.openodd.projected_ruleset.v1") {
    err = "unsupported or missing OpenODD schema";
    return false;
  }
  if (!version || !version->IsString() || version->AsString() != "1.0.0") {
    err = "unsupported or missing openodd_version (expected 1.0.0)";
    return false;
  }
  if (!odd_type || !odd_type->IsString() || odd_type->AsString() != "restrictive") {
    err = "odd_type must be 'restrictive'";
    return false;
  }

  const JsonValue* meta = root.Field("meta_data");
  if (!meta || !meta->IsObject()) {
    err = "missing meta_data object";
    return false;
  }
  const JsonValue* art_name = meta->Field("artifact_filename");
  const JsonValue* cfg_id = meta->Field("configuration_identity");
  const JsonValue* rcpt = meta->Field("receipt_sha256");
  const JsonValue* commit = meta->Field("model_git_commit");
  if (!art_name || !art_name->IsString() || !cfg_id || !cfg_id->IsString() ||
      !rcpt || !rcpt->IsString() || !commit || !commit->IsString()) {
    err = "meta_data missing required string provenance fields";
    return false;
  }

  const JsonValue* modules = root.Field("modules");
  if (!modules || !modules->IsObject() || modules->AsObject().size() != 1) {
    err = "modules must declare exactly one ODD module";
    return false;
  }
  const auto& [mod_name, mod_val] = *modules->AsObject().begin();
  if (!mod_val.IsObject()) {
    err = "ODD module entry must be an object";
    return false;
  }
  const JsonValue* inc_and = mod_val.Field("INCLUDE_AND");
  if (!inc_and || !inc_and->IsObject()) {
    err = "ODD module missing INCLUDE_AND block";
    return false;
  }

  ODDRulesetBoundsPayload b{};
  if (!detail::ParseEnumMask<RoadwayClass>(
          inc_and->Field("scenery.roadway_class"), ParseRoadwayClass, b.allowed_roadway_mask, err,
          "scenery.roadway_class") ||
      !detail::ParseEnumMask<LaneMarkingState>(
          inc_and->Field("scenery.lane_marking_state"), ParseLaneMarkingState, b.allowed_lane_marking_mask, err,
          "scenery.lane_marking_state") ||
      !detail::ParseEnumMask<OperationalZoneStatus>(
          inc_and->Field("scenery.operational_zone_status"), ParseOperationalZoneStatus, b.allowed_zone_mask, err,
          "scenery.operational_zone_status") ||
      !detail::ParseEnumMask<PrecipitationClass>(
          inc_and->Field("environmental_conditions.precipitation"), ParsePrecipitationClass,
          b.allowed_precipitation_mask, err, "environmental_conditions.precipitation") ||
      !detail::ParseEnumMask<IlluminationClass>(
          inc_and->Field("environmental_conditions.illumination"), ParseIlluminationClass,
          b.allowed_illumination_mask, err, "environmental_conditions.illumination")) {
    return false;
  }

  const JsonValue* health_arr = inc_and->Field("internal_preconditions.perception_health");
  if (!health_arr || !health_arr->IsArray() || health_arr->AsArray().size() != 1 ||
      !health_arr->AsArray()[0].IsString()) {
    err = "internal_preconditions.perception_health must be a single-element string array";
    return false;
  }
  const auto parsed_health = ParsePerceptionInputHealth(health_arr->AsArray()[0].AsString());
  if (!parsed_health.has_value()) {
    err = "unknown perception_health literal";
    return false;
  }
  b.required_perception_health = *parsed_health;

  const JsonValue* vis_obj = inc_and->Field("environmental_conditions.visibility_range_m");
  if (!vis_obj || !vis_obj->IsObject() || !vis_obj->Field("op") || !vis_obj->Field("op")->IsString() ||
      vis_obj->Field("op")->AsString() != ">=" || !vis_obj->Field("value") || !vis_obj->Field("value")->IsNumber() ||
      vis_obj->Field("value")->AsNumber() <= 0.0) {
    err = "invalid environmental_conditions.visibility_range_m bound";
    return false;
  }
  b.min_visibility_range_m = vis_obj->Field("value")->AsNumber();

  const JsonValue* spd_obj = inc_and->Field("dynamic_elements.ego_speed_kmh");
  if (!spd_obj || !spd_obj->IsObject() || !spd_obj->Field("op") || !spd_obj->Field("op")->IsString() ||
      spd_obj->Field("op")->AsString() != "<=" || !spd_obj->Field("value") || !spd_obj->Field("value")->IsNumber() ||
      spd_obj->Field("value")->AsNumber() <= 0.0) {
    err = "invalid dynamic_elements.ego_speed_kmh bound";
    return false;
  }
  b.max_ego_speed_kmh = spd_obj->Field("value")->AsNumber();

  const JsonValue* bw = mod_val.Field("boundary_warning_condition");
  const JsonValue* bw_zone = bw ? bw->Field("scenery.operational_zone_status") : nullptr;
  if (!bw_zone || !bw_zone->IsString()) {
    err = "missing boundary_warning_condition.scenery.operational_zone_status";
    return false;
  }
  const auto parsed_bw = ParseOperationalZoneStatus(bw_zone->AsString());
  if (!parsed_bw.has_value() || !BitmaskContains(b.allowed_zone_mask, *parsed_bw)) {
    err = "boundary_warning_condition zone status is invalid or outside allowedZoneStatuses";
    return false;
  }
  b.boundary_warning_zone_status = *parsed_bw;

  const JsonValue* sup = root.Field("runtime_supervision");
  if (!sup || !sup->IsObject()) {
    err = "missing runtime_supervision object";
    return false;
  }
  const JsonValue* st = sup->Field("startup_compliance_state");
  if (!st || !st->IsString()) {
    err = "missing runtime_supervision.startup_compliance_state";
    return false;
  }
  const auto parsed_st = ParseODDComplianceState(st->AsString());
  if (!parsed_st.has_value() || *parsed_st != ODDComplianceState::kUnknownFailClosed) {
    err = "startup_compliance_state must be 'unknownFailClosed'";
    return false;
  }
  b.startup_compliance_state = *parsed_st;

  if (!detail::RequirePositiveUint32(sup, "freshness_ceiling_ms", b.freshness_ceiling_ms, err) ||
      !detail::RequirePositiveUint32(sup, "recovery_window_min_ms", b.recovery_window_min_ms, err) ||
      !detail::RequirePositiveUint32(sup, "recovery_window_max_ms", b.recovery_window_max_ms, err) ||
      !detail::RequirePositiveUint32(sup, "cod_cadence_ms", b.cod_cadence_ms, err)) {
    return false;
  }
  if (!(b.recovery_window_min_ms < b.recovery_window_max_ms)) {
    err = "recovery_window_min_ms must be strictly less than recovery_window_max_ms";
    return false;
  }

  const std::string sha = Sha256Hex(raw_bytes);
  if (!detail::CopyCString(art_name->AsString(), b.openodd_artifact_name.data(), b.openodd_artifact_name.size()) ||
      !detail::CopyCString(sha, b.openodd_sha256.data(), b.openodd_sha256.size())) {
    err = "artifact name or sha256 exceeds fixed wire buffer";
    return false;
  }
  b.loaded = true;

  out.bounds = b;
  out.artifact_filename = art_name->AsString();
  out.openodd_sha256 = sha;
  out.configuration_identity = cfg_id->AsString();
  out.receipt_sha256 = rcpt->AsString();
  out.model_git_commit = commit->AsString();
  out.module_name = mod_name;
  return true;
}

inline bool LoadOpenOddRulesetFile(
    const std::string& file_path,
    LoadedOpenOddArtifact& out,
    std::string& err) {
  std::ifstream ifs(file_path, std::ios::binary);
  if (!ifs.is_open()) {
    err = "cannot open projected OpenODD file: " + file_path;
    return false;
  }
  std::ostringstream oss;
  oss << ifs.rdbuf();
  if (ifs.bad()) {
    err = "failed reading projected OpenODD file: " + file_path;
    return false;
  }
  return LoadOpenOddRulesetJsonBytes(oss.str(), out, err);
}

}  // namespace de4sdv::odd_bench
