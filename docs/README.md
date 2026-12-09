# Documentação do SIMAQUA

O SIMAQUA é um MVP embarcado para monitoramento local de reservatórios de água.
O ESP32-C3 processa as leituras de nível, vazão e ambiente, calcula autonomia,
detecta vazamento provável e mantém a bomba bloqueada quando uma condição de
segurança não é satisfeita.

## Visão geral

| Área | Conteúdo |
|---|---|
| Firmware | Aquisição, regras de segurança, persistência e dashboard local |
| Hardware | ESP32-C3, ultrassom, dois sensores de vazão, DHT22 e driver de relé |
| Modelos 3D | Caixa, reservatório IBC, montagem e sistema hidráulico |
| Validação | Testes nativos, simulação e documentação técnica em PDF |

## Arquitetura

![Arquitetura do sistema](images/diagrama_arquitetura.png)

O caminho crítico é local: sensores → aquisição → regras de segurança → driver.
O Wi-Fi e o dashboard apenas consomem o estado; portanto, a proteção da bomba
não depende da conexão de rede.

Diagramas editáveis em Mermaid:

- [Arquitetura](mermaid/diagrama_arquitetura.mmd)
- [Conceitual](mermaid/diagrama_conceitual.mmd)
- [Submódulos](mermaid/diagrama_submodulos.mmd)
- [Fluxograma de dados](mermaid/fluxograma_dados.mmd)

## Firmware e dashboard

O código principal está organizado assim:

- [`src/core/`](../src/core/) contém as regras de domínio independentes do Arduino;
- [`src/main.cpp`](../src/main.cpp) integra sensores, Wi-Fi, persistência e relé;
- [`include/simaqua/Dashboard.h`](../include/simaqua/Dashboard.h) contém o painel web embarcado;
- [`test/native/`](../test/native/) contém os testes do núcleo.

Para executar a validação no computador:

```bash
cmake -S . -B build
cmake --build build
ctest --test-dir build --output-on-failure
node tools/check_dashboard.mjs
```

Para compilar o firmware, consulte as instruções no [README principal](../README.md).

## Modelos 3D

Os arquivos de origem estão em [`3d/`](../3d/) e as vistas renderizadas em
[`vistas_3d/`](../vistas_3d/). Os modelos são referências de prototipagem; a
caixa definitiva deve ser ajustada após a medição dos conectores, prensa-cabos
e módulo de relé.

### Caixa eletrônica

![Vista isométrica da caixa](../vistas_3d/case/case/isometrica.png)

- [Modelo GLB da caixa](../3d/case/case.glb)
- [Todas as vistas da caixa](../vistas_3d/case/case/)

### Montagem do protótipo

![Montagem texturizada](../vistas_3d/prototipo_montagem/simulacao-montagem-textura/isometrica.png)

- [Montagem texturizada em GLB](../3d/prototipo_montagem/simulacao-montagem-textura.glb)
- [Montagem sem textura em GLB](../3d/prototipo_montagem/simulacao-montagem.glb)
- [Vistas renderizadas da montagem](../vistas_3d/prototipo_montagem/)

### Reservatório IBC de 1.250 L

![Reservatório IBC](../vistas_3d/water_tank/ibc_water_tank_1250l/isometrica.png)

- [Modelo OBJ](../3d/water_tank/ibc+water+tank+1250l.obj)
- [Modelo STL](../3d/water_tank/ibc+water+tank+1250l.stl)
- [Vistas renderizadas do reservatório](../vistas_3d/water_tank/ibc_water_tank_1250l/)

### Sistema hidráulico

![Sistema hidráulico](../vistas_3d/sistema_hidraulico/sistema_bomba/isometrica.png)

- [Modelo GLB do sistema hidráulico](../3d/sistema_hidraulico/sistema_bomba.glb)
- [Vistas renderizadas do sistema](../vistas_3d/sistema_hidraulico/sistema_bomba/)

### Placa ESP32-C3

- [Arquivo STEP da placa](../3d/esp32-c3-mini-devkit-1.snapshot.4/esp32-c3-devkit.step)
- [Referência visual da placa](../3d/esp32-c3-mini-devkit-1.snapshot.4/esp32-c3-mini-devkit.PNG)

## Documentação técnica

- [Relatório final em PDF](../output/pdf/SIMAQUA_documentacao_final.pdf)
- [Checklist de submissão](../output/pdf/CHECKLIST_SUBMISSAO.md)
- [Diagrama conceitual em PDF](../diagrama_conceitual.pdf)

## Segurança de montagem

- Não conecte sinais de 5 V diretamente aos GPIO do ESP32-C3.
- Use divisor de tensão no ECHO do sensor ultrassônico.
- Separe fisicamente a carga da bomba da lógica de baixa tensão.
- Use relé/driver dimensionado, fusível e proteção contra transientes.
- Faça os ensaios de bancada antes de testar a instalação próxima à água.
