// DE4SDV INC-ODD-001 wire payload contracts for Eclipse S-CORE mw::com (7420..7425)
// and SOME/IP 0x4df4 (TCP 30514, 16-byte big-endian status notification).
//
// Zero hard-coded highway ODD numeric bounds exist in this header (REQ-ODD-001).
// Zero AEBS or collision-warning interfaces exist in this header (REQ-ODD-012).
#pragma once

#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <optional>
#include <string_view>

namespace de4sdv::odd_bench {

// ─── DE4SDV_OperationalDomain enumerations (1:1 wire values) ────────────────

enum class RoadwayClass : std::uint32_t {
  kMotorway = 0,
  kDividedHighway = 1,
  kRuralRoad = 2,
  kUrbanStreet = 3,
  kOffRampOrJunction = 4,
  kUnknown = 5,
};

enum class LaneMarkingState : std::uint32_t {
  kClear = 0,
  kDegraded = 1,
  kAbsent = 2,
  kUnknown = 3,
};

enum class OperationalZoneStatus : std::uint32_t {
  kInsideAuthorizedZone = 0,
  kApproachingZoneBoundary = 1,
  kOutsideAuthorizedZone = 2,
  kUnknown = 3,
};

enum class PrecipitationClass : std::uint32_t {
  kNone = 0,
  kLightRain = 1,
  kModerateRain = 2,
  kHeavyRain = 3,
  kSnowOrSleet = 4,
  kUnknown = 5,
};

enum class IlluminationClass : std::uint32_t {
  kDaylight = 0,
  kTwilight = 1,
  kNight = 2,
  kGlareOrLowSun = 3,
  kUnknown = 4,
};

enum class PerceptionInputHealth : std::uint32_t {
  kValid = 0,
  kDegraded = 1,
  kOccluded = 2,
  kStale = 3,
  kUnavailable = 4,
};

// Zero value is fail-closed so zero-initialized state never permits engagement.
enum class ODDComplianceState : std::uint32_t {
  kUnknownFailClosed = 0,
  kInODD = 1,
  kBoundaryWarning = 2,
  kOutOfODD = 3,
};

// Zero value is inhibit (fail-closed default).
enum class ODDEngagementGateKind : std::uint32_t {
  kInhibit = 0,
  kPermit = 1,
  kControlledDisengage = 2,
};

enum class ODDStatusCause : std::uint32_t {
  kStartupWarmup = 0,
  kNominalInsideEnvelope = 1,
  kApproachingZoneBoundary = 2,
  kOutsideRoadwayClass = 3,
  kOutsideLaneMarkings = 4,
  kOutsideAuthorizedZone = 5,
  kOutsidePrecipitation = 6,
  kOutsideVisibility = 7,
  kOutsideIllumination = 8,
  kOutsideEgoSpeed = 9,
  kObservationInvalid = 10,
  kObservationStale = 11,
  kAwaitingDriverRequest = 12,
};

// ─── Bitmask and enum range helpers for projected enum sets ─────────────────

template <typename EnumT>
constexpr std::uint32_t EnumBit(EnumT value) noexcept {
  const auto shift = static_cast<std::uint32_t>(value);
  return shift < 32U ? (std::uint32_t{1} << shift) : 0U;
}

template <typename EnumT>
constexpr bool BitmaskContains(std::uint32_t mask, EnumT value) noexcept {
  const auto bit = EnumBit(value);
  return bit != 0U && (mask & bit) != 0U;
}

constexpr bool IsKnownRoadwayClass(RoadwayClass v) noexcept {
  const auto u = static_cast<std::uint32_t>(v);
  return u < static_cast<std::uint32_t>(RoadwayClass::kUnknown);
}
constexpr bool IsKnownLaneMarkingState(LaneMarkingState v) noexcept {
  const auto u = static_cast<std::uint32_t>(v);
  return u < static_cast<std::uint32_t>(LaneMarkingState::kUnknown);
}
constexpr bool IsKnownOperationalZoneStatus(OperationalZoneStatus v) noexcept {
  const auto u = static_cast<std::uint32_t>(v);
  return u < static_cast<std::uint32_t>(OperationalZoneStatus::kUnknown);
}
constexpr bool IsKnownPrecipitationClass(PrecipitationClass v) noexcept {
  const auto u = static_cast<std::uint32_t>(v);
  return u < static_cast<std::uint32_t>(PrecipitationClass::kUnknown);
}
constexpr bool IsKnownIlluminationClass(IlluminationClass v) noexcept {
  const auto u = static_cast<std::uint32_t>(v);
  return u < static_cast<std::uint32_t>(IlluminationClass::kUnknown);
}
constexpr bool IsValidPerceptionInputHealth(PerceptionInputHealth v) noexcept {
  return static_cast<std::uint32_t>(v) <= static_cast<std::uint32_t>(PerceptionInputHealth::kUnavailable);
}
constexpr bool IsValidComplianceState(ODDComplianceState v) noexcept {
  return static_cast<std::uint32_t>(v) <= static_cast<std::uint32_t>(ODDComplianceState::kOutOfODD);
}
constexpr bool IsValidStatusCause(ODDStatusCause v) noexcept {
  return static_cast<std::uint32_t>(v) <= static_cast<std::uint32_t>(ODDStatusCause::kAwaitingDriverRequest);
}

// ─── Bidirectional SysML literal string codecs ──────────────────────────────

constexpr std::string_view ToString(RoadwayClass v) noexcept {
  switch (v) {
    case RoadwayClass::kMotorway: return "motorway";
    case RoadwayClass::kDividedHighway: return "dividedHighway";
    case RoadwayClass::kRuralRoad: return "ruralRoad";
    case RoadwayClass::kUrbanStreet: return "urbanStreet";
    case RoadwayClass::kOffRampOrJunction: return "offRampOrJunction";
    case RoadwayClass::kUnknown: return "unknown";
  }
  return "unknown";
}

inline std::optional<RoadwayClass> ParseRoadwayClass(std::string_view s) noexcept {
  if (s == "motorway") return RoadwayClass::kMotorway;
  if (s == "dividedHighway") return RoadwayClass::kDividedHighway;
  if (s == "ruralRoad") return RoadwayClass::kRuralRoad;
  if (s == "urbanStreet") return RoadwayClass::kUrbanStreet;
  if (s == "offRampOrJunction") return RoadwayClass::kOffRampOrJunction;
  if (s == "unknown") return RoadwayClass::kUnknown;
  return std::nullopt;
}

constexpr std::string_view ToString(LaneMarkingState v) noexcept {
  switch (v) {
    case LaneMarkingState::kClear: return "clear";
    case LaneMarkingState::kDegraded: return "degraded";
    case LaneMarkingState::kAbsent: return "absent";
    case LaneMarkingState::kUnknown: return "unknown";
  }
  return "unknown";
}

inline std::optional<LaneMarkingState> ParseLaneMarkingState(std::string_view s) noexcept {
  if (s == "clear") return LaneMarkingState::kClear;
  if (s == "degraded") return LaneMarkingState::kDegraded;
  if (s == "absent") return LaneMarkingState::kAbsent;
  if (s == "unknown") return LaneMarkingState::kUnknown;
  return std::nullopt;
}

constexpr std::string_view ToString(OperationalZoneStatus v) noexcept {
  switch (v) {
    case OperationalZoneStatus::kInsideAuthorizedZone: return "insideAuthorizedZone";
    case OperationalZoneStatus::kApproachingZoneBoundary: return "approachingZoneBoundary";
    case OperationalZoneStatus::kOutsideAuthorizedZone: return "outsideAuthorizedZone";
    case OperationalZoneStatus::kUnknown: return "unknown";
  }
  return "unknown";
}

inline std::optional<OperationalZoneStatus> ParseOperationalZoneStatus(std::string_view s) noexcept {
  if (s == "insideAuthorizedZone") return OperationalZoneStatus::kInsideAuthorizedZone;
  if (s == "approachingZoneBoundary") return OperationalZoneStatus::kApproachingZoneBoundary;
  if (s == "outsideAuthorizedZone") return OperationalZoneStatus::kOutsideAuthorizedZone;
  if (s == "unknown") return OperationalZoneStatus::kUnknown;
  return std::nullopt;
}

constexpr std::string_view ToString(PrecipitationClass v) noexcept {
  switch (v) {
    case PrecipitationClass::kNone: return "none";
    case PrecipitationClass::kLightRain: return "lightRain";
    case PrecipitationClass::kModerateRain: return "moderateRain";
    case PrecipitationClass::kHeavyRain: return "heavyRain";
    case PrecipitationClass::kSnowOrSleet: return "snowOrSleet";
    case PrecipitationClass::kUnknown: return "unknown";
  }
  return "unknown";
}

inline std::optional<PrecipitationClass> ParsePrecipitationClass(std::string_view s) noexcept {
  if (s == "none") return PrecipitationClass::kNone;
  if (s == "lightRain") return PrecipitationClass::kLightRain;
  if (s == "moderateRain") return PrecipitationClass::kModerateRain;
  if (s == "heavyRain") return PrecipitationClass::kHeavyRain;
  if (s == "snowOrSleet") return PrecipitationClass::kSnowOrSleet;
  if (s == "unknown") return PrecipitationClass::kUnknown;
  return std::nullopt;
}

constexpr std::string_view ToString(IlluminationClass v) noexcept {
  switch (v) {
    case IlluminationClass::kDaylight: return "daylight";
    case IlluminationClass::kTwilight: return "twilight";
    case IlluminationClass::kNight: return "night";
    case IlluminationClass::kGlareOrLowSun: return "glareOrLowSun";
    case IlluminationClass::kUnknown: return "unknown";
  }
  return "unknown";
}

inline std::optional<IlluminationClass> ParseIlluminationClass(std::string_view s) noexcept {
  if (s == "daylight") return IlluminationClass::kDaylight;
  if (s == "twilight") return IlluminationClass::kTwilight;
  if (s == "night") return IlluminationClass::kNight;
  if (s == "glareOrLowSun") return IlluminationClass::kGlareOrLowSun;
  if (s == "unknown") return IlluminationClass::kUnknown;
  return std::nullopt;
}

constexpr std::string_view ToString(PerceptionInputHealth v) noexcept {
  switch (v) {
    case PerceptionInputHealth::kValid: return "valid";
    case PerceptionInputHealth::kDegraded: return "degraded";
    case PerceptionInputHealth::kOccluded: return "occluded";
    case PerceptionInputHealth::kStale: return "stale";
    case PerceptionInputHealth::kUnavailable: return "unavailable";
  }
  return "unavailable";
}

inline std::optional<PerceptionInputHealth> ParsePerceptionInputHealth(std::string_view s) noexcept {
  if (s == "valid") return PerceptionInputHealth::kValid;
  if (s == "degraded") return PerceptionInputHealth::kDegraded;
  if (s == "occluded") return PerceptionInputHealth::kOccluded;
  if (s == "stale") return PerceptionInputHealth::kStale;
  if (s == "unavailable") return PerceptionInputHealth::kUnavailable;
  return std::nullopt;
}

constexpr std::string_view ToString(ODDComplianceState v) noexcept {
  switch (v) {
    case ODDComplianceState::kUnknownFailClosed: return "unknownFailClosed";
    case ODDComplianceState::kInODD: return "inODD";
    case ODDComplianceState::kBoundaryWarning: return "boundaryWarning";
    case ODDComplianceState::kOutOfODD: return "outOfODD";
  }
  return "unknownFailClosed";
}

inline std::optional<ODDComplianceState> ParseODDComplianceState(std::string_view s) noexcept {
  if (s == "unknownFailClosed") return ODDComplianceState::kUnknownFailClosed;
  if (s == "inODD") return ODDComplianceState::kInODD;
  if (s == "boundaryWarning") return ODDComplianceState::kBoundaryWarning;
  if (s == "outOfODD") return ODDComplianceState::kOutOfODD;
  return std::nullopt;
}

constexpr std::string_view ToString(ODDEngagementGateKind v) noexcept {
  switch (v) {
    case ODDEngagementGateKind::kInhibit: return "inhibit";
    case ODDEngagementGateKind::kPermit: return "permit";
    case ODDEngagementGateKind::kControlledDisengage: return "controlledDisengage";
  }
  return "inhibit";
}

inline std::optional<ODDEngagementGateKind> ParseODDEngagementGateKind(std::string_view s) noexcept {
  if (s == "inhibit") return ODDEngagementGateKind::kInhibit;
  if (s == "permit") return ODDEngagementGateKind::kPermit;
  if (s == "controlledDisengage") return ODDEngagementGateKind::kControlledDisengage;
  return std::nullopt;
}

constexpr std::string_view ToString(ODDStatusCause v) noexcept {
  switch (v) {
    case ODDStatusCause::kStartupWarmup: return "startupWarmup";
    case ODDStatusCause::kNominalInsideEnvelope: return "nominalInsideEnvelope";
    case ODDStatusCause::kApproachingZoneBoundary: return "approachingZoneBoundary";
    case ODDStatusCause::kOutsideRoadwayClass: return "outsideRoadwayClass";
    case ODDStatusCause::kOutsideLaneMarkings: return "outsideLaneMarkings";
    case ODDStatusCause::kOutsideAuthorizedZone: return "outsideAuthorizedZone";
    case ODDStatusCause::kOutsidePrecipitation: return "outsidePrecipitation";
    case ODDStatusCause::kOutsideVisibility: return "outsideVisibility";
    case ODDStatusCause::kOutsideIllumination: return "outsideIllumination";
    case ODDStatusCause::kOutsideEgoSpeed: return "outsideEgoSpeed";
    case ODDStatusCause::kObservationInvalid: return "observationInvalid";
    case ODDStatusCause::kObservationStale: return "observationStale";
    case ODDStatusCause::kAwaitingDriverRequest: return "awaitingDriverRequest";
  }
  return "observationInvalid";
}

// ─── Eclipse S-CORE mw::com wire payloads (7420..7425) ──────────────────────

// MAP-ODD-RULESET-BOUNDS (mw::com 7420).
// Every field initializes to zero/false; values come solely from highway_corridor.openodd.json.
struct ODDRulesetBoundsPayload {
  bool loaded = false;
  std::uint32_t allowed_roadway_mask = 0;
  std::uint32_t allowed_lane_marking_mask = 0;
  std::uint32_t allowed_zone_mask = 0;
  OperationalZoneStatus boundary_warning_zone_status = OperationalZoneStatus::kUnknown;
  std::uint32_t allowed_precipitation_mask = 0;
  std::uint32_t allowed_illumination_mask = 0;
  PerceptionInputHealth required_perception_health = PerceptionInputHealth::kUnavailable;
  ODDComplianceState startup_compliance_state = ODDComplianceState::kUnknownFailClosed;
  double min_visibility_range_m = 0.0;
  double max_ego_speed_kmh = 0.0;
  std::uint32_t freshness_ceiling_ms = 0;
  std::uint32_t recovery_window_min_ms = 0;
  std::uint32_t recovery_window_max_ms = 0;
  std::uint32_t cod_cadence_ms = 0;
  std::array<char, 64> openodd_artifact_name{};
  std::array<char, 65> openodd_sha256{};
};

// MAP-ODD-ONBOARD-OBSERVATION (mw::com 7421). ego_speed_kmh maps to COVESA VSS Vehicle_Speed.
struct ODDOnboardObservationEventPayload {
  double ego_speed_kmh = 0.0;
  LaneMarkingState lane_marking_state = LaneMarkingState::kUnknown;
  PerceptionInputHealth perception_health = PerceptionInputHealth::kUnavailable;
  double sample_time_s = 0.0;
  bool sample_valid = false;
};

// MAP-ODD-EXTERNAL-WORLD-OBSERVATION (mw::com 7422, strictly separate from onboard 7421).
// Four uint32_t enums are grouped before doubles so sizeof == 40 bytes (matching SysML samplePayloadBytes).
struct ODDExternalWorldObservationEventPayload {
  RoadwayClass roadway_class = RoadwayClass::kUnknown;
  OperationalZoneStatus zone_status = OperationalZoneStatus::kUnknown;
  PrecipitationClass precipitation = PrecipitationClass::kUnknown;
  IlluminationClass illumination = IlluminationClass::kUnknown;
  double visibility_range_m = 0.0;
  double sample_time_s = 0.0;
  bool sample_valid = false;
};

// MAP-ODD-ACTIVATION-REQUEST (mw::com 7425).
struct ODDActivationRequestEventPayload {
  bool requested = false;
  double request_time_s = 0.0;
};

// MAP-ODD-ENGAGEMENT-GATE (mw::com 7423, toward INC-DRIVING-002 candidate only).
struct ODDEngagementGateEventPayload {
  ODDEngagementGateKind gate_kind = ODDEngagementGateKind::kInhibit;
  ODDStatusCause cause = ODDStatusCause::kStartupWarmup;
  double issue_time_s = 0.0;
  std::uint32_t sequence_count = 0;
};

// MAP-ODD-STATUS-NOTIFICATION (mw::com 7424 -> gatewayd -> someipd -> SOME/IP 0x4df4).
struct ODDStatusNotificationEventPayload {
  ODDComplianceState compliance_state = ODDComplianceState::kUnknownFailClosed;
  ODDStatusCause cause = ODDStatusCause::kStartupWarmup;
  double issue_time_s = 0.0;
  std::uint32_t sequence_count = 0;
};

// Compile-time payload size budgets matching SysML oddMonitoringBenchRuntimeTopology samplePayloadBytes.
static_assert(sizeof(ODDRulesetBoundsPayload) <= 256, "mw::com 7420 payload exceeds 256-byte SysML budget");
static_assert(sizeof(ODDOnboardObservationEventPayload) <= 32, "mw::com 7421 payload exceeds 32-byte SysML budget");
static_assert(sizeof(ODDExternalWorldObservationEventPayload) <= 40, "mw::com 7422 payload exceeds 40-byte SysML budget");
static_assert(sizeof(ODDEngagementGateEventPayload) <= 24, "mw::com 7423 payload exceeds 24-byte SysML budget");
static_assert(sizeof(ODDStatusNotificationEventPayload) <= 2048, "mw::com 7424 payload exceeds 2048-byte SysML budget");
static_assert(sizeof(ODDActivationRequestEventPayload) <= 16, "mw::com 7425 payload exceeds 16-byte SysML budget");

// ─── SOME/IP 0x4df4 16-byte big-endian codec (ZERO length field) ────────────

inline constexpr std::size_t kStatusNotificationSomeIpBytes = 16;

inline void WriteBigEndianU32(std::uint8_t* dst, std::uint32_t value) noexcept {
  dst[0] = static_cast<std::uint8_t>((value >> 24U) & 0xFFU);
  dst[1] = static_cast<std::uint8_t>((value >> 16U) & 0xFFU);
  dst[2] = static_cast<std::uint8_t>((value >> 8U) & 0xFFU);
  dst[3] = static_cast<std::uint8_t>(value & 0xFFU);
}

inline std::uint32_t ReadBigEndianU32(const std::uint8_t* src) noexcept {
  return (static_cast<std::uint32_t>(src[0]) << 24U) |
         (static_cast<std::uint32_t>(src[1]) << 16U) |
         (static_cast<std::uint32_t>(src[2]) << 8U) |
         static_cast<std::uint32_t>(src[3]);
}

inline bool EncodeStatusNotificationSomeIp(
    const ODDStatusNotificationEventPayload& payload,
    std::array<std::uint8_t, kStatusNotificationSomeIpBytes>& out) noexcept {
  if (!IsValidComplianceState(payload.compliance_state) || !IsValidStatusCause(payload.cause)) {
    return false;
  }
  if (!std::isfinite(payload.issue_time_s) || payload.issue_time_s < 0.0) {
    return false;
  }
  const double scaled_ms = payload.issue_time_s * 1000.0;
  if (!std::isfinite(scaled_ms) || scaled_ms < 0.0 || scaled_ms > static_cast<double>(UINT32_MAX)) {
    return false;
  }
  const double rounded_ms = std::round(scaled_ms);
  if (rounded_ms < 0.0 || rounded_ms > static_cast<double>(UINT32_MAX)) {
    return false;
  }
  const auto issue_time_sim_ms = static_cast<std::uint32_t>(rounded_ms);
  WriteBigEndianU32(out.data() + 0, static_cast<std::uint32_t>(payload.compliance_state));
  WriteBigEndianU32(out.data() + 4, static_cast<std::uint32_t>(payload.cause));
  WriteBigEndianU32(out.data() + 8, issue_time_sim_ms);
  WriteBigEndianU32(out.data() + 12, payload.sequence_count);
  return true;
}

inline bool DecodeStatusNotificationSomeIp(
    const std::array<std::uint8_t, kStatusNotificationSomeIpBytes>& in,
    ODDStatusNotificationEventPayload& out) noexcept {
  const std::uint32_t state_raw = ReadBigEndianU32(in.data() + 0);
  const std::uint32_t cause_raw = ReadBigEndianU32(in.data() + 4);
  const std::uint32_t issue_ms = ReadBigEndianU32(in.data() + 8);
  const std::uint32_t seq = ReadBigEndianU32(in.data() + 12);
  if (state_raw > static_cast<std::uint32_t>(ODDComplianceState::kOutOfODD)) {
    return false;
  }
  if (cause_raw > static_cast<std::uint32_t>(ODDStatusCause::kAwaitingDriverRequest)) {
    return false;
  }
  out.compliance_state = static_cast<ODDComplianceState>(state_raw);
  out.cause = static_cast<ODDStatusCause>(cause_raw);
  out.issue_time_s = static_cast<double>(issue_ms) / 1000.0;
  out.sequence_count = seq;
  return true;
}

}  // namespace de4sdv::odd_bench
