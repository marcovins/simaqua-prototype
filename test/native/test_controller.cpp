#include "simaqua/Controller.h"

#include <cmath>
#include <cstdlib>
#include <iostream>
#include <string>

namespace {
int failures = 0;

void check(bool condition, const std::string& message) {
  if (!condition) {
    ++failures;
    std::cerr << "FALHOU: " << message << '\n';
  }
}

void checkNear(float actual, float expected, float tolerance,
               const std::string& message) {
  check(std::fabs(actual - expected) <= tolerance,
        message + " (obtido=" + std::to_string(actual) +
            ", esperado=" + std::to_string(expected) + ")");
}

simaqua::Measurements valid(float distanceCm, float in = 0.0F,
                             float out = 0.0F) {
  simaqua::Measurements m;
  m.distanceCm = distanceCm;
  m.inflowLpm = in;
  m.outflowLpm = out;
  m.levelValid = true;
  m.environmentValid = true;
  m.temperatureC = 26.0F;
  m.humidityPercent = 60.0F;
  return m;
}

void testVolumeConversion() {
  simaqua::Controller c;
  auto s = c.update(valid(20.0F), 1000);
  checkNear(s.volumeLiters, 1000.0F, 0.1F, "converte distância em volume");
  checkNear(s.levelPercent, 80.0F, 0.1F, "calcula percentual do nível");
}

void testLowLevelInterlockAndHysteresis() {
  simaqua::Controller c;
  c.requestPump(true);
  auto s = c.update(valid(85.0F), 1000);
  check(s.state == simaqua::SystemState::LowLevel, "entra em nível baixo");
  check(!s.pumpEnabled, "bloqueia bomba em nível baixo");
  s = c.update(valid(77.0F), 1000);  // 287,5 L, ainda dentro da histerese
  check(s.state == simaqua::SystemState::LowLevel, "mantém histerese");
  s = c.update(valid(74.0F), 1000);  // 325 L
  check(s.state == simaqua::SystemState::Normal, "libera após histerese");
  check(s.pumpEnabled, "atende pedido após condição segura");
}

void testSensorFault() {
  simaqua::Config cfg;
  cfg.invalidLevelLimit = 3;
  simaqua::Controller c(cfg);
  c.requestPump(true);
  c.update(valid(30.0F), 1000);
  simaqua::Measurements invalid;
  c.update(invalid, 1000);
  c.update(invalid, 1000);
  auto s = c.update(invalid, 1000);
  check(s.state == simaqua::SystemState::SensorFault,
        "entra em falha após leituras inválidas");
  check(!s.pumpEnabled, "falha de sensor bloqueia bomba");
}

void testLeakConfirmation() {
  simaqua::Config cfg;
  cfg.leakConfirmationMs = 5000;
  cfg.leakFlowThresholdLpm = 2.0F;
  simaqua::Controller c(cfg);
  c.update(valid(30.0F, 0.0F, 3.0F), 3000);
  auto s = c.update(valid(30.0F, 0.0F, 3.0F), 2000);
  check(s.leakSuspected, "confirma vazamento pelo tempo configurado");
  check(s.state == simaqua::SystemState::LeakSuspected,
        "publica estado de vazamento provável");
  s = c.update(valid(30.0F, 0.0F, 0.5F), 1000);
  check(!s.leakSuspected, "limpa alerta quando condição termina");
}

void testTotalsAndAutonomy() {
  simaqua::Config cfg;
  cfg.trendAlpha = 1.0F;
  simaqua::Controller c(cfg);
  auto s = c.update(valid(20.0F, 1.0F, 3.0F), 60'000);
  checkNear(s.suppliedLiters, 1.0F, 0.01F, "acumula entrada");
  checkNear(s.consumedLiters, 3.0F, 0.01F, "acumula saída");
  checkNear(s.autonomyHours, 1000.0F / 120.0F, 0.02F,
            "estima autonomia pela tendência líquida");
}
}  // namespace

int main() {
  testVolumeConversion();
  testLowLevelInterlockAndHysteresis();
  testSensorFault();
  testLeakConfirmation();
  testTotalsAndAutonomy();
  if (failures == 0) {
    std::cout << "Todos os testes do núcleo SIMAQUA passaram.\n";
    return EXIT_SUCCESS;
  }
  std::cerr << failures << " teste(s) falharam.\n";
  return EXIT_FAILURE;
}
