// Eclipse S-CORE 0.6.0 mw::com LoLa service traits, instance specifiers, and skeleton/proxy helpers
// for INC-ODD-001 (mw::com services 7420..7425, GAP-ODD-003).
//
// Follows the proven S-CORE Communication 0.6.0 API (score::mw::com::AsSkeleton, AsProxy,
// InstanceSpecifier, RuntimeConfiguration, PreSerializedData<2048>).
// Zero hard-coded highway thresholds and zero independent emergency braking interfaces.
#pragma once

#ifdef DE4SDV_WITH_SCORE_MW_COM

#include <cstddef>
#include <cstdint>
#include <cstring>
#include <functional>
#include <memory>
#include <mutex>
#include <optional>
#include <string>
#include <type_traits>
#include <utility>

#include "de4sdv/odd_bench/payloads.hpp"
#include "score/mw/com/runtime.h"
#include "score/mw/com/types.h"
#include "score/serializer/pre_serialized_data.h"

namespace de4sdv::odd_bench::score_lola {

// Matches SysML statusNotificationEventBinding samplePayloadBytes and gatewayd null_serializer max_message_size.
inline constexpr std::size_t kStatusNotificationSampleCapacity = 2048;
using StatusNotificationPreSerializedSample =
    score::someip_gateway::serializer::PreSerializedData<kStatusNotificationSampleCapacity>;
static_assert(std::is_standard_layout_v<StatusNotificationPreSerializedSample>);
static_assert(offsetof(StatusNotificationPreSerializedSample, size) == 0);
static_assert(offsetof(StatusNotificationPreSerializedSample, data) == alignof(std::max_align_t));
static_assert(kStatusNotificationSomeIpBytes <= kStatusNotificationSampleCapacity);

// Exact SysML instance specifiers from oddMonitoringBenchRuntimeTopology (7420..7425).
inline constexpr const char* kRulesetBoundsSpecifier = "de4sdv/odd_monitor/ruleset_bounds";
inline constexpr const char* kOnboardObservationSpecifier = "de4sdv/odd_monitor/onboard_observation";
inline constexpr const char* kExternalWorldObservationSpecifier = "de4sdv/odd_monitor/external_world_observation";
inline constexpr const char* kEngagementGateSpecifier = "de4sdv/odd_monitor/engagement_gate";
inline constexpr const char* kStatusNotificationSpecifier = "de4sdv/odd_monitor/status_notification";
inline constexpr const char* kActivationRequestSpecifier = "de4sdv/odd_monitor/activation_request";

// 7420: MAP-ODD-RULESET-BOUNDS
template <typename Trait>
struct RulesetBoundsInterface : public Trait::Base {
  using Trait::Base::Base;
  typename Trait::template Event<ODDRulesetBoundsPayload> ruleset_bounds{*this, "ruleset_bounds"};
};
using RulesetBoundsSkeleton = score::mw::com::AsSkeleton<RulesetBoundsInterface>;
using RulesetBoundsProxy = score::mw::com::AsProxy<RulesetBoundsInterface>;

// 7421: MAP-ODD-ONBOARD-OBSERVATION
template <typename Trait>
struct OnboardObservationInterface : public Trait::Base {
  using Trait::Base::Base;
  typename Trait::template Event<ODDOnboardObservationEventPayload> onboard_observation{*this, "onboard_observation"};
};
using OnboardObservationSkeleton = score::mw::com::AsSkeleton<OnboardObservationInterface>;
using OnboardObservationProxy = score::mw::com::AsProxy<OnboardObservationInterface>;

// 7422: MAP-ODD-EXTERNAL-WORLD-OBSERVATION
template <typename Trait>
struct ExternalWorldObservationInterface : public Trait::Base {
  using Trait::Base::Base;
  typename Trait::template Event<ODDExternalWorldObservationEventPayload> external_world_observation{
      *this, "external_world_observation"};
};
using ExternalWorldObservationSkeleton = score::mw::com::AsSkeleton<ExternalWorldObservationInterface>;
using ExternalWorldObservationProxy = score::mw::com::AsProxy<ExternalWorldObservationInterface>;

// 7423: MAP-ODD-ENGAGEMENT-GATE
template <typename Trait>
struct EngagementGateInterface : public Trait::Base {
  using Trait::Base::Base;
  typename Trait::template Event<ODDEngagementGateEventPayload> engagement_gate{*this, "engagement_gate"};
};
using EngagementGateSkeleton = score::mw::com::AsSkeleton<EngagementGateInterface>;
using EngagementGateProxy = score::mw::com::AsProxy<EngagementGateInterface>;

// 7424: MAP-ODD-STATUS-NOTIFICATION (16-byte big-endian SOME/IP 0x4df4 inside PreSerializedData<2048>)
template <typename Trait>
struct StatusNotificationInterface : public Trait::Base {
  using Trait::Base::Base;
  typename Trait::template Event<StatusNotificationPreSerializedSample> status_notification{
      *this, "status_notification"};
};
using StatusNotificationSkeleton = score::mw::com::AsSkeleton<StatusNotificationInterface>;
using StatusNotificationProxy = score::mw::com::AsProxy<StatusNotificationInterface>;

// 7425: MAP-ODD-ACTIVATION-REQUEST
template <typename Trait>
struct ActivationRequestInterface : public Trait::Base {
  using Trait::Base::Base;
  typename Trait::template Event<ODDActivationRequestEventPayload> activation_request{*this, "activation_request"};
};
using ActivationRequestSkeleton = score::mw::com::AsSkeleton<ActivationRequestInterface>;
using ActivationRequestProxy = score::mw::com::AsProxy<ActivationRequestInterface>;

template <typename Skeleton>
inline std::optional<Skeleton> OfferSkeleton(const char* specifier_text, std::string& err) {
  auto specifier = score::mw::com::InstanceSpecifier::Create(std::string{specifier_text});
  if (!specifier.has_value()) {
    err = std::string("invalid InstanceSpecifier: ") + specifier_text;
    return std::nullopt;
  }
  auto created = Skeleton::Create(specifier.value());
  if (!created.has_value()) {
    err = std::string("Skeleton::Create failed for ") + specifier_text;
    return std::nullopt;
  }
  Skeleton skeleton = std::move(created).value();
  if (!skeleton.OfferService().has_value()) {
    err = std::string("OfferService failed for ") + specifier_text;
    return std::nullopt;
  }
  return std::optional<Skeleton>(std::move(skeleton));
}

template <typename EventField, typename Payload>
inline bool SendSample(EventField& event_field, const Payload& payload) {
  auto slot = event_field.Allocate();
  if (!slot.has_value()) {
    return false;
  }
  auto sample = std::move(slot).value();
  *sample = payload;
  return event_field.Send(std::move(sample)).has_value();
}

inline bool SendStatusNotificationPreSerialized(
    StatusNotificationSkeleton& skeleton,
    const ODDStatusNotificationEventPayload& payload,
    std::array<std::uint8_t, kStatusNotificationSomeIpBytes>* out_wire = nullptr) {
  std::array<std::uint8_t, kStatusNotificationSomeIpBytes> wire{};
  if (!EncodeStatusNotificationSomeIp(payload, wire)) {
    return false;
  }
  auto slot = skeleton.status_notification.Allocate();
  if (!slot.has_value()) {
    return false;
  }
  auto sample = std::move(slot).value();
  sample->size = wire.size();
  std::memcpy(sample->data, wire.data(), wire.size());
  if (!skeleton.status_notification.Send(std::move(sample)).has_value()) {
    return false;
  }
  if (out_wire != nullptr) {
    *out_wire = wire;
  }
  return true;
}

// Asynchronous StartFindService + single-threaded proxy Subscribe/GetNewSamples wrapper.
template <typename ProxyT, typename PayloadT, std::size_t MaxSampleCount>
class LolaSubscriber {
 public:
  using HandleType = typename ProxyT::HandleType;

  LolaSubscriber() = default;
  ~LolaSubscriber() {
    if (find_handle_.has_value()) {
      static_cast<void>(ProxyT::StopFindService(find_handle_.value()));
    }
  }

  LolaSubscriber(const LolaSubscriber&) = delete;
  LolaSubscriber& operator=(const LolaSubscriber&) = delete;

  bool StartFind(const char* specifier_text, std::string& err) {
    specifier_text_ = specifier_text;
    auto specifier = score::mw::com::InstanceSpecifier::Create(std::string{specifier_text});
    if (!specifier.has_value()) {
      err = std::string("invalid InstanceSpecifier: ") + specifier_text;
      return false;
    }
    auto started = ProxyT::StartFindService(
        [this](score::mw::com::ServiceHandleContainer<HandleType> handles, score::mw::com::FindServiceHandle) {
          std::lock_guard<std::mutex> lock(mutex_);
          if (handle_.has_value() || handles.empty()) {
            return;
          }
          handle_.emplace(handles.front());
        },
        specifier.value());
    if (!started.has_value()) {
      err = std::string("StartFindService failed for ") + specifier_text;
      return false;
    }
    find_handle_.emplace(started.value());
    return true;
  }

  template <typename EventAccessor, typename Callback>
  std::size_t Drain(EventAccessor&& get_event, Callback&& on_sample) {
    if (!EnsureSubscribed(get_event)) {
      return 0;
    }
    std::size_t count = 0;
    auto& ev = get_event(*proxy_);
    static_cast<void>(ev.GetNewSamples(
        [&](score::mw::com::SamplePtr<PayloadT> sample) {
          on_sample(*sample);
          ++count;
        },
        MaxSampleCount));
    return count;
  }

  bool connected() const noexcept { return proxy_ != nullptr; }

 private:
  template <typename EventAccessor>
  bool EnsureSubscribed(EventAccessor&& get_event) {
    if (proxy_ != nullptr) {
      return true;
    }
    std::optional<HandleType> handle;
    {
      std::lock_guard<std::mutex> lock(mutex_);
      handle = handle_;
    }
    if (!handle.has_value()) {
      return false;
    }
    auto created = ProxyT::Create(handle.value());
    if (!created.has_value()) {
      return false;
    }
    proxy_ = std::make_unique<ProxyT>(std::move(created).value());
    auto& ev = get_event(*proxy_);
    if (!ev.Subscribe(MaxSampleCount).has_value()) {
      proxy_.reset();
      return false;
    }
    return true;
  }

  std::string specifier_text_;
  std::mutex mutex_;
  std::optional<HandleType> handle_;
  std::optional<score::mw::com::FindServiceHandle> find_handle_;
  std::unique_ptr<ProxyT> proxy_;
};

}  // namespace de4sdv::odd_bench::score_lola

#endif  // DE4SDV_WITH_SCORE_MW_COM
