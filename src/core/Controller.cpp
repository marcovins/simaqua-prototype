#include "simaqua/Controller.h"

#include <algorithm>
#include <cmath>
#include <limits>

namespace simaqua {

namespace {
constexpr float kMinutesPerHour = 60.0F;
constexpr float kMsPerMinute = 60'000.0F;
constexpr float kMinimumTrendLpm = 0.01F;
}  // namespace

Controller::Controller(Config config) : config_(config) {
  setConfig(config);
}

void Controller::setConfig(const Config& config) {
  config_ = config;
  config_.tankHeightCm = std::max(config_.tankHeightCm, 1.0F);
  config_.tankCapacityLiters = std::max(config_.tankCapacityLiters, 1.0F);
  config_.criticalVolumeLiters =
      clamp(config_.criticalVolumeLiters, 0.0F, config_.tankCapacityLiters);
  config_.lowLevelHysteresisLiters =
      clamp(config_.lowLevelHysteresisLiters, 0.0F, config_.tankCapacityLiters);
  config_.leakFlowThresholdLpm = std::max(config_.leakFlowThresholdLpm, 0.0F);
  config_.invalidLevelLimit = std::max<std::uint8_t>(config_.invalidLevelLimit, 1);
  config_.trendAlpha = clamp(config_.trendAlpha, 0.01F, 1.0F);
}

const Snapshot& Controller::update(const Measurements& input,
                                   std::uint32_t elapsedMs) {
  snapshot_.inflowLpm = std::max(input.inflowLpm, 0.0F);
  snapshot_.outflowLpm = std::max(input.outflowLpm, 0.0F);
  snapshot_.temperatureC = input.temperatureC;
  snapshot_.humidityPercent = input.humidityPercent;
  snapshot_.environmentValid = input.environmentValid;

  updateLevel(input);
  updateFlows(input, elapsedMs);
  updateState(elapsedMs);
  updatePumpInterlock();
  return snapshot_;
}

void Controller::requestPump(bool enabled) {
  snapshot_.pumpRequested = enabled;
  updatePumpInterlock();
}

void Controller::restoreTotals(float consumedLiters, float suppliedLiters) {
  snapshot_.consumedLiters = std::max(consumedLiters, 0.0F);
  snapshot_.suppliedLiters = std::max(suppliedLiters, 0.0F);
}

float Controller::clamp(float value, float minimum, float maximum) {
  return std::max(minimum, std::min(value, maximum));
}

float Controller::volumeFromDistance(float distanceCm) const {
  const float waterHeight = config_.tankHeightCm - distanceCm;
  const float fraction = clamp(waterHeight / config_.tankHeightCm, 0.0F, 1.0F);
  return fraction * config_.tankCapacityLiters;
}

void Controller::updateLevel(const Measurements& input) {
  const bool plausible = input.levelValid && std::isfinite(input.distanceCm) &&
                         input.distanceCm >= 0.0F &&
                         input.distanceCm <= config_.tankHeightCm + 10.0F;

  if (!plausible) {
    if (consecutiveInvalidLevels_ < std::numeric_limits<std::uint8_t>::max()) {
      ++consecutiveInvalidLevels_;
    }
    snapshot_.levelValid = consecutiveInvalidLevels_ < config_.invalidLevelLimit;
    return;
  }

  consecutiveInvalidLevels_ = 0;
  snapshot_.levelValid = true;
  snapshot_.volumeLiters = volumeFromDistance(input.distanceCm);
  snapshot_.levelPercent =
      100.0F * snapshot_.volumeLiters / config_.tankCapacityLiters;
}

void Controller::updateFlows(const Measurements&, std::uint32_t elapsedMs) {
  const float elapsedMinutes = static_cast<float>(elapsedMs) / kMsPerMinute;
  snapshot_.consumedLiters += snapshot_.outflowLpm * elapsedMinutes;
  snapshot_.suppliedLiters += snapshot_.inflowLpm * elapsedMinutes;
  snapshot_.netConsumptionLpm =
      std::max(snapshot_.outflowLpm - snapshot_.inflowLpm, 0.0F);

  trendConsumptionLpm_ = config_.trendAlpha * snapshot_.netConsumptionLpm +
                         (1.0F - config_.trendAlpha) * trendConsumptionLpm_;
  snapshot_.autonomyHours = trendConsumptionLpm_ > kMinimumTrendLpm
                                ? snapshot_.volumeLiters /
                                      (trendConsumptionLpm_ * kMinutesPerHour)
                                : 0.0F;
}

void Controller::updateState(std::uint32_t elapsedMs) {
  if (!snapshot_.levelValid) {
    snapshot_.state = SystemState::SensorFault;
    snapshot_.leakSuspected = false;
    leakElapsedMs_ = 0;
    return;
  }

  const bool leakCandidate =
      snapshot_.outflowLpm >= config_.leakFlowThresholdLpm &&
      snapshot_.inflowLpm < 0.2F;
  if (leakCandidate) {
    leakElapsedMs_ =
        elapsedMs > std::numeric_limits<std::uint32_t>::max() - leakElapsedMs_
            ? std::numeric_limits<std::uint32_t>::max()
            : leakElapsedMs_ + elapsedMs;
  } else {
    leakElapsedMs_ = 0;
  }
  snapshot_.leakSuspected = leakElapsedMs_ >= config_.leakConfirmationMs;

  const float releaseThreshold = config_.criticalVolumeLiters +
                                 config_.lowLevelHysteresisLiters;
  const bool wasLow = snapshot_.state == SystemState::LowLevel;
  const bool lowNow = wasLow ? snapshot_.volumeLiters < releaseThreshold
                             : snapshot_.volumeLiters <= config_.criticalVolumeLiters;

  if (lowNow) {
    snapshot_.state = SystemState::LowLevel;
  } else if (snapshot_.leakSuspected) {
    snapshot_.state = SystemState::LeakSuspected;
  } else {
    snapshot_.state = SystemState::Normal;
  }
}

void Controller::updatePumpInterlock() {
  const bool safeState = snapshot_.state == SystemState::Normal ||
                         snapshot_.state == SystemState::LeakSuspected;
  snapshot_.pumpEnabled =
      snapshot_.pumpRequested && snapshot_.levelValid && safeState;
}

const char* Controller::stateName(SystemState state) {
  switch (state) {
    case SystemState::Starting: return "INICIANDO";
    case SystemState::Normal: return "NORMAL";
    case SystemState::LowLevel: return "NIVEL_BAIXO";
    case SystemState::SensorFault: return "FALHA_SENSOR";
    case SystemState::LeakSuspected: return "VAZAMENTO_PROVAVEL";
  }
  return "DESCONHECIDO";
}

}  // namespace simaqua

