# SIMAQUA no Wokwi

Projeto gerado automaticamente por `gerar_esquematico_wokwi.ipynb`.

## Como executar

1. Na raiz do projeto, compile: `pio run -e esp32-c3-devkitm-1`.
2. Abra esta pasta no VS Code com a extensao Wokwi instalada.
3. Selecione `wokwi.toml` e execute `Wokwi: Start Simulator`.
4. Como alternativa, copie `diagram.json` para um projeto ESP32-C3 em wokwi.com.

## Equivalencias de simulacao

- O HC-SR04 representa o JSN-SR04T, pois ambos usam TRIG/ECHO.
- Os geradores de clock representam YF-S201 calibrados em 450 pulsos/L.
- A entrada inicia em 4 L/min (30 Hz).
- A saida inicia em 2 L/min (15 Hz).
- O LED azul representa somente o estado eletrico da bomba.

## Seguranca do circuito fisico

O diagrama Wokwi e uma simulacao logica. Na montagem real, a bomba deve usar fonte externa dimensionada, isolamento, fusivel, diodo de flyback ou snubber conforme a carga, aterramento e separacao fisica entre potencia, logica e agua. Nunca alimente a bomba pelo pino 5 V do ESP32. O ECHO de 5 V do sensor ultrassonico deve passar pelo divisor resistivo antes do GPIO0.
