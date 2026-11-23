#include <Arduino.h>
#include <DHT.h>
#include <Preferences.h>
#include <WiFi.h>

#include <cmath>

#include "simaqua/Controller.h"
#include "simaqua/HardwareConfig.h"

#if __has_include("secrets.h")
#include "secrets.h"
#else
constexpr char WIFI_SSID[] = "";
constexpr char WIFI_PASSWORD[] = "";
#endif

namespace {
using simaqua::Controller;
using simaqua::Measurements;
namespace hw = simaqua::hardware;

Controller controller;
DHT dht(hw::kDhtPin, DHT22);
Preferences preferences;
volatile std::uint32_t inflowPulses = 0;
volatile std::uint32_t outflowPulses = 0;
std::uint32_t lastSampleMs = 0;
std::uint32_t lastPersistenceMs = 0;

void IRAM_ATTR onInflowPulse() { ++inflowPulses; }
void IRAM_ATTR onOutflowPulse() { ++outflowPulses; }

float readDistanceCm() {
  digitalWrite(hw::kUltrasonicTriggerPin, LOW);
  delayMicroseconds(3);
  digitalWrite(hw::kUltrasonicTriggerPin, HIGH);
  delayMicroseconds(10);
  digitalWrite(hw::kUltrasonicTriggerPin, LOW);
  const unsigned long duration =
      pulseIn(hw::kUltrasonicEchoPin, HIGH, hw::kUltrasonicTimeoutUs);
  return duration == 0 ? NAN : static_cast<float>(duration) * 0.0343F / 2.0F;
}

float pulsesToLpm(std::uint32_t pulses, std::uint32_t elapsedMs) {
  if (elapsedMs == 0) return 0.0F;
  const float liters = static_cast<float>(pulses) / hw::kFlowPulsesPerLiter;
  return liters * 60'000.0F / static_cast<float>(elapsedMs);
}

Measurements readHardware(std::uint32_t elapsedMs) {
  noInterrupts();
  const std::uint32_t in = inflowPulses;
  const std::uint32_t out = outflowPulses;
  inflowPulses = 0;
  outflowPulses = 0;
  interrupts();

  Measurements m;
  m.distanceCm = readDistanceCm();
  m.levelValid = std::isfinite(m.distanceCm);
  m.inflowLpm = pulsesToLpm(in, elapsedMs);
  m.outflowLpm = pulsesToLpm(out, elapsedMs);
  m.temperatureC = dht.readTemperature();
  m.humidityPercent = dht.readHumidity();
  m.environmentValid =
      std::isfinite(m.temperatureC) && std::isfinite(m.humidityPercent);
  return m;
}

Measurements readSimulation(std::uint32_t nowMs) {
  const float minute = static_cast<float>(nowMs) / 60'000.0F;
  Measurements m;
  m.distanceCm = 34.0F + 20.0F * sinf(minute / 4.0F);
  m.inflowLpm = fmodf(minute, 12.0F) < 1.5F ? 9.5F : 0.0F;
  m.outflowLpm = 1.1F + 0.7F * (1.0F + sinf(minute));
  if (fmodf(minute, 18.0F) > 14.0F) m.outflowLpm += 3.0F;
  m.temperatureC = 27.0F + sinf(minute / 10.0F);
  m.humidityPercent = 62.0F;
  m.levelValid = true;
  m.environmentValid = true;
  return m;
}

void persistTotals(std::uint32_t nowMs) {
  if (nowMs - lastPersistenceMs < 60'000) return;
  const auto& s = controller.snapshot();
  preferences.putFloat("consumed", s.consumedLiters);
  preferences.putFloat("supplied", s.suppliedLiters);
  lastPersistenceMs = nowMs;
}

void printSnapshot() {
  const auto& s = controller.snapshot();
  Serial.printf("state=%s level=%.1f%% volume=%.1fL in=%.2fL/min "
                "out=%.2fL/min autonomy=%.1fh pump=%s\n",
                Controller::stateName(s.state), s.levelPercent, s.volumeLiters,
                s.inflowLpm, s.outflowLpm, s.autonomyHours,
                s.pumpEnabled ? "ON" : "OFF");
}
}  // namespace

void setup() {
  Serial.begin(115200);
  pinMode(hw::kUltrasonicTriggerPin, OUTPUT);
  pinMode(hw::kUltrasonicEchoPin, INPUT);
  pinMode(hw::kInflowPin, INPUT_PULLUP);
  pinMode(hw::kOutflowPin, INPUT_PULLUP);
  pinMode(hw::kRelayPin, OUTPUT);
  pinMode(hw::kStatusPin, OUTPUT);
  digitalWrite(hw::kRelayPin, hw::kRelayActiveHigh ? LOW : HIGH);

  attachInterrupt(digitalPinToInterrupt(hw::kInflowPin), onInflowPulse, FALLING);
  attachInterrupt(digitalPinToInterrupt(hw::kOutflowPin), onOutflowPulse, FALLING);
  dht.begin();
  preferences.begin("simaqua", false);
  controller.restoreTotals(preferences.getFloat("consumed", 0.0F),
                           preferences.getFloat("supplied", 0.0F));

  Serial.printf("SIMAQUA %s | modo=%s\n", SIMAQUA_VERSION,
                SIMAQUA_SIMULATION ? "simulacao" : "hardware");
  lastSampleMs = millis();
}

void loop() {
  const std::uint32_t now = millis();
  const std::uint32_t elapsed = now - lastSampleMs;
  if (elapsed < hw::kSamplePeriodMs) return;
  lastSampleMs = now;

  const Measurements m = SIMAQUA_SIMULATION ? readSimulation(now)
                                             : readHardware(elapsed);
  const auto& snapshot = controller.update(m, elapsed);
  digitalWrite(hw::kRelayPin,
               snapshot.pumpEnabled == hw::kRelayActiveHigh ? HIGH : LOW);
  digitalWrite(hw::kStatusPin, snapshot.state == simaqua::SystemState::Normal
                                    ? HIGH
                                    : (now / 300) % 2);
  persistTotals(now);
  printSnapshot();
}

