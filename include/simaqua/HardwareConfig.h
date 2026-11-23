#pragma once

#include <cstdint>

namespace simaqua::hardware {

constexpr std::uint8_t kUltrasonicEchoPin = 0;
constexpr std::uint8_t kUltrasonicTriggerPin = 1;
constexpr std::uint8_t kInflowPin = 3;
constexpr std::uint8_t kOutflowPin = 4;
constexpr std::uint8_t kDhtPin = 5;
constexpr std::uint8_t kRelayPin = 6;
constexpr std::uint8_t kStatusPin = 7;

constexpr float kFlowPulsesPerLiter = 450.0F;
constexpr std::uint32_t kSamplePeriodMs = 2'000;
constexpr std::uint32_t kUltrasonicTimeoutUs = 30'000;
constexpr bool kRelayActiveHigh = true;

}  // namespace simaqua::hardware

