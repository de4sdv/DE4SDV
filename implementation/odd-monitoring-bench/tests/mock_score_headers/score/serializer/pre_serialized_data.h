// Test-only mock of Eclipse S-CORE inc_someip_gateway score/serializer/pre_serialized_data.h.
// Matches upstream inc_someip_gateway d9eac670 layout (size at offset 0, alignas(max_align_t) std::byte data[]).
#pragma once

#include <cstddef>

namespace score::someip_gateway::serializer {

template <std::size_t Capacity>
struct PreSerializedData {
  std::size_t size = 0;
  alignas(std::max_align_t) std::byte data[Capacity]{};
};

}  // namespace score::someip_gateway::serializer
