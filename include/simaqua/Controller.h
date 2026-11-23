#pragma once

#include <cstdint>

namespace simaqua {

enum class SystemState : std::uint8_t {
  Starting,
  Normal,
  LowLevel,
  SensorFault,
  LeakSuspected,
};

struct Config {
  float tankHeightCm = 100.0F;
  float tankCapacityLiters = 1250.0F;
  float criticalVolumeLiters = 250.0F;
  float lowLevelHysteresisLiters = 50.0F;
  float leakFlowThresholdLpm = 2.0F;
  std::uint32_t leakConfirmationMs = 60'000;
  std::uint8_t invalidLevelLimit = 3;
  float trendAlpha = 0.15F;
};

struct Measurements {
  float distanceCm = 0.0F;
  float inflowLpm = 0.0F;
  float outflowLpm = 0.0F;
  float temperatureC = 0.0F;
  float humidityPercent = 0.0F;
  bool levelValid = false;
  bool environmentValid = false;
};

struct Snapshot {
  SystemState state = SystemState::Starting;
  float volumeLiters = 0.0F;
  float levelPercent = 0.0F;
  float inflowLpm = 0.0F;
  float outflowLpm = 0.0F;
  float netConsumptionLpm = 0.0F;
  float autonomyHours = 0.0F;
  float consumedLiters = 0.0F;
  float suppliedLiters = 0.0F;
  float temperatureC = 0.0F;
  float humidityPercent = 0.0F;
  bool levelValid = false;
  bool environmentValid = false;
  bool leakSuspected = false;
  bool pumpRequested = false;
  bool pumpEnabled = false;
};

class Controller {
 public:
  explicit Controller(Config config = {});

  const Snapshot& update(const Measurements& input, std::uint32_t elapsedMs);
  void requestPump(bool enabled);
  void restoreTotals(float consumedLiters, float suppliedLiters);

  const Snapshot& snapshot() const { return snapshot_; }
  const Config& config() const { return config_; }
  void setConfig(const Config& config);

  static const char* stateName(SystemState state);

 private:
  static float clamp(float value, float minimum, float maximum);
  float volumeFromDistance(float distanceCm) const;
  void updateLevel(const Measurements& input);
  void updateFlows(const Measurements& input, std::uint32_t elapsedMs);
  void updateState(std::uint32_t elapsedMs);
  void updatePumpInterlock();

  Config config_;
  Snapshot snapshot_;
  std::uint8_t consecutiveInvalidLevels_ = 0;
  std::uint32_t leakElapsedMs_ = 0;
  float trendConsumptionLpm_ = 0.0F;
};

}  // namespace simaqua

