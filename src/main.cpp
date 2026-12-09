#include <Arduino.h>
#include <DHT.h>
#include <Preferences.h>
#include <WebServer.h>
#include <WiFi.h>
#include <ArduinoJson.h>

#include <cmath>

#include "simaqua/Controller.h"
#include "simaqua/Dashboard.h"
#include "simaqua/HardwareConfig.h"

#if __has_include("secrets.h")
#include "secrets.h"
#else
constexpr char WIFI_SSID[] = "";
constexpr char WIFI_PASSWORD[] = "";
constexpr char AP_PASSWORD[] = "simaqua-demo";
constexpr char CONTROL_TOKEN[] = "";
#endif

namespace {
using simaqua::Controller;
using simaqua::Measurements;
namespace hw = simaqua::hardware;

Controller controller;
DHT dht(hw::kDhtPin, DHT22);
Preferences preferences;
WebServer server(80);
volatile std::uint32_t inflowPulses = 0;
volatile std::uint32_t outflowPulses = 0;
std::uint32_t lastSampleMs = 0;
std::uint32_t lastPersistenceMs = 0;

void sendStatus() {
  const auto& s = controller.snapshot();
  JsonDocument json;
  json["version"] = SIMAQUA_VERSION;
  json["simulation"] = static_cast<bool>(SIMAQUA_SIMULATION);
  json["state"] = Controller::stateName(s.state);
  json["volume_l"] = s.volumeLiters;
  json["level_percent"] = s.levelPercent;
  json["inflow_lpm"] = s.inflowLpm;
  json["outflow_lpm"] = s.outflowLpm;
  json["net_consumption_lpm"] = s.netConsumptionLpm;
  json["autonomy_h"] = s.autonomyHours;
  json["consumed_l"] = s.consumedLiters;
  json["supplied_l"] = s.suppliedLiters;
  json["alert"] = s.leakSuspected ? "vazamento provável" : "";
  json["temperature_c"] = s.temperatureC;
  json["humidity_percent"] = s.humidityPercent;
  json["level_valid"] = s.levelValid;
  json["environment_valid"] = s.environmentValid;
  json["leak_suspected"] = s.leakSuspected;
  json["pump_requested"] = s.pumpRequested;
  json["pump_enabled"] = s.pumpEnabled;
  String payload;
  serializeJson(json, payload);
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json", payload);
}

void sendMessage(int status, const char* message) {
  JsonDocument json;
  json["message"] = message;
  String payload;
  serializeJson(json, payload);
  server.send(status, "application/json", payload);
}

void sendConfig() {
  const auto& c = controller.config();
  JsonDocument json;
  json["tank_height_cm"] = c.tankHeightCm;
  json["tank_capacity_l"] = c.tankCapacityLiters;
  json["critical_volume_l"] = c.criticalVolumeLiters;
  json["low_level_hysteresis_l"] = c.lowLevelHysteresisLiters;
  json["leak_flow_threshold_lpm"] = c.leakFlowThresholdLpm;
  json["leak_confirmation_ms"] = c.leakConfirmationMs;
  String payload;
  serializeJson(json, payload);
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json", payload);
}

bool readFloatArg(const char* name, float& destination) {
  if (!server.hasArg(name)) return true;
  char* end = nullptr;
  const String value = server.arg(name);
  const float parsed = strtof(value.c_str(), &end);
  if (end == value.c_str() || *end != '\0' || !std::isfinite(parsed)) {
    return false;
  }
  destination = parsed;
  return true;
}

void persistConfig(const simaqua::Config& config) {
  preferences.putFloat("tank_height", config.tankHeightCm);
  preferences.putFloat("tank_capacity", config.tankCapacityLiters);
  preferences.putFloat("critical_volume", config.criticalVolumeLiters);
  preferences.putFloat("low_hysteresis", config.lowLevelHysteresisLiters);
  preferences.putFloat("leak_threshold", config.leakFlowThresholdLpm);
  preferences.putUInt("leak_confirm", config.leakConfirmationMs);
}

void handleConfigRequest() {
  if (strlen(CONTROL_TOKEN) < 8 || !server.hasArg("token") ||
      server.arg("token") != CONTROL_TOKEN) {
    sendMessage(403, "token local inválido ou não configurado");
    return;
  }
  auto config = controller.config();
  if (!readFloatArg("tank_height_cm", config.tankHeightCm) ||
      !readFloatArg("tank_capacity_l", config.tankCapacityLiters) ||
      !readFloatArg("critical_volume_l", config.criticalVolumeLiters) ||
      !readFloatArg("low_level_hysteresis_l", config.lowLevelHysteresisLiters) ||
      !readFloatArg("leak_flow_threshold_lpm", config.leakFlowThresholdLpm) ||
      !server.hasArg("tank_height_cm") || !server.hasArg("tank_capacity_l")) {
    sendMessage(400, "calibração inválida ou incompleta");
    return;
  }
  if (server.hasArg("leak_confirmation_ms")) {
    const long parsed = server.arg("leak_confirmation_ms").toInt();
    if (parsed < 1) {
      sendMessage(400, "tempo de confirmação inválido");
      return;
    }
    config.leakConfirmationMs = static_cast<std::uint32_t>(parsed);
  }
  controller.setConfig(config);
  persistConfig(controller.config());
  sendMessage(200, "calibração salva");
}

void handlePumpRequest() {
  if (strlen(CONTROL_TOKEN) < 8 || !server.hasArg("token") ||
      server.arg("token") != CONTROL_TOKEN) {
    sendMessage(403, "token local inválido ou não configurado");
    return;
  }
  if (!server.hasArg("enabled")) {
    sendMessage(400, "parâmetro enabled ausente");
    return;
  }
  const bool enabled = server.arg("enabled") == "true" ||
                       server.arg("enabled") == "1";
  controller.requestPump(enabled);
  sendMessage(200, enabled ? "pedido de acionamento registrado"
                           : "pedido de desligamento registrado");
}

void startNetwork() {
  bool connected = false;
  if (strlen(WIFI_SSID) > 0) {
    WiFi.mode(WIFI_STA);
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    const std::uint32_t started = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - started < 12'000) {
      delay(250);
    }
    connected = WiFi.status() == WL_CONNECTED;
  }
  if (!connected) {
    WiFi.mode(WIFI_AP);
    WiFi.softAP("SIMAQUA-MVP", AP_PASSWORD);
    Serial.printf("AP SIMAQUA-MVP | http://%s\n",
                  WiFi.softAPIP().toString().c_str());
  } else {
    Serial.printf("Wi-Fi conectado | http://%s\n",
                  WiFi.localIP().toString().c_str());
  }
  server.on("/", HTTP_GET, []() {
    server.send_P(200, "text/html; charset=utf-8", simaqua::web::kDashboardHtml);
  });
  server.on("/api/status", HTTP_GET, sendStatus);
  server.on("/api/config", HTTP_GET, sendConfig);
  server.on("/api/config", HTTP_POST, handleConfigRequest);
  server.on("/api/pump", HTTP_POST, handlePumpRequest);
  server.onNotFound([]() { sendMessage(404, "rota não encontrada"); });
  server.begin();
}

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
  simaqua::Config config;
  config.tankHeightCm = preferences.getFloat("tank_height", config.tankHeightCm);
  config.tankCapacityLiters =
      preferences.getFloat("tank_capacity", config.tankCapacityLiters);
  config.criticalVolumeLiters =
      preferences.getFloat("critical_volume", config.criticalVolumeLiters);
  config.lowLevelHysteresisLiters =
      preferences.getFloat("low_hysteresis", config.lowLevelHysteresisLiters);
  config.leakFlowThresholdLpm =
      preferences.getFloat("leak_threshold", config.leakFlowThresholdLpm);
  config.leakConfirmationMs =
      preferences.getUInt("leak_confirm", config.leakConfirmationMs);
  controller.setConfig(config);
  controller.restoreTotals(preferences.getFloat("consumed", 0.0F),
                           preferences.getFloat("supplied", 0.0F));
  startNetwork();

  Serial.printf("SIMAQUA %s | modo=%s\n", SIMAQUA_VERSION,
                SIMAQUA_SIMULATION ? "simulacao" : "hardware");
  lastSampleMs = millis();
}

void loop() {
  server.handleClient();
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

