# SIMAQUA

MVP embarcado para monitoramento de reservatórios com ESP32-C3. O sistema mede
nível, vazão de entrada e saída e condições ambientais, calcula autonomia,
detecta vazamento provável e impede o acionamento da bomba em condições
inseguras.

## Documentação e arquivos 3D

A documentação visual, os diagramas, os modelos 3D e as vistas renderizadas
estão no [guia do projeto](docs/README.md).

## Estrutura

- `src/core/`: regras de domínio independentes do Arduino;
- `src/main.cpp`: aquisição, persistência, rede e atuação no ESP32-C3;
- `include/simaqua/Dashboard.h`: dashboard web embarcado;
- `test/native/`: testes executáveis no computador;
- `output/pdf/`: documentação técnica e checklist da entrega;
- `3d/`: modelos físicos de referência.

## Testes no computador

```bash
cmake -S . -B build
cmake --build build
ctest --test-dir build --output-on-failure
node tools/check_dashboard.mjs
```

## Configuração do ESP32-C3

1. Instale o [PlatformIO](https://platformio.org/).
2. Copie `include/secrets.example.h` para `include/secrets.h`.
3. Defina Wi-Fi, senha do ponto de acesso e um token de controle com pelo menos
   oito caracteres.
4. Compile o modo físico com `pio run -e esp32-c3-devkitm-1`.
5. Para demonstração sem sensores, use `pio run -e esp32-c3-sim`.

Sem credenciais de Wi-Fi, o dispositivo cria a rede `SIMAQUA-MVP`. O endereço é
impresso no monitor serial. O comando da bomba permanece bloqueado quando o
token não está configurado ou quando o núcleo detecta nível baixo/falha do
sensor.

## Pinagem proposta

| Função | GPIO | Observação |
|---|---:|---|
| JSN-SR04T ECHO | 0 | divisor para 3,3 V |
| JSN-SR04T TRIG | 1 | saída |
| Vazão de entrada | 3 | interrupção e pull-up 3,3 V |
| Vazão de saída | 4 | interrupção e pull-up 3,3 V |
| DHT22 | 5 | pull-up de 10 kΩ |
| Driver do relé | 6 | transistor/optoacoplador |
| LED/buzzer | 7 | driver conforme a carga |

> Não conecte sinais de 5 V diretamente aos GPIO. A bomba deve usar circuito de
> potência e proteção dimensionados, separados da lógica de baixa tensão.
