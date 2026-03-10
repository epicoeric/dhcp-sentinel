# DHCP Sentinel

Local rogue DHCP detection for corporate networks.

## English

### Overview

DHCP Sentinel is a local-first application designed to detect unauthorized DHCP servers on a network before they create operational or security impact.

The project uses a hybrid architecture:

- a host-side sensor built with Scapy to send and capture DHCP traffic
- a Dockerized core to classify results, persist evidence, and expose a web UI

This repository was built to demonstrate product thinking, infrastructure awareness, and pragmatic software engineering around a real network security problem.

**Powered by Eric Barros**

Visit my personal page to explore other projects, social links, and contact details:
[https://eric.epico.gold](https://eric.epico.gold)

### Why it matters

A rogue DHCP server can cause:

- wrong IP, gateway, or DNS delivery
- partial network outages
- traffic misdirection
- hard-to-debug connectivity issues
- security and audit risks

Instead of waiting for users to complain, DHCP Sentinel actively probes the network, identifies DHCP responders, compares them against a trusted list, and highlights suspicious behavior in a local dashboard.

### What the application does

1. The sensor sends a DHCP probe on the local network.
2. Active DHCP servers answer with offers.
3. The core compares each responder against a trusted list.
4. Each response is classified as trusted, suspect, or anomaly.
5. Logs, events, and execution history are stored locally.

### Architecture

#### Components

- `detector-core`
  - runs in Docker
  - exposes the local API
  - stores data in SQLite
  - serves the web UI
  - classifies DHCP responses

- `dhcp-sensor-host`
  - runs directly on macOS
  - uses Scapy to send `DHCPDISCOVER` and capture `DHCPOFFER`
  - forwards results to the core
  - supports manual scans and recurring watchdog mode

#### High-level flow

```text
User / UI
   |
   | triggers Live Scan or Watchdog
   v
Host-side Sensor (Scapy)
   |
   | DHCPDISCOVER -> local network
   | DHCPOFFER <- DHCP servers
   v
Dockerized Core
   |
   | validates against trusted list
   | classifies results
   | stores logs and events
   v
Dashboard + SQLite + local files
```

### Key features

- active rogue DHCP detection
- trusted DHCP allowlist based on IP, MAC, and `server_identifier`
- local dashboard for operational visibility
- manual `Live Scan`
- recurring `Watchdog` mode
- local persistence for logs, events, and configuration snapshots
- simple hybrid deployment model for macOS

### Tech stack

- Python
- FastAPI
- Scapy
- SQLite
- Docker / Docker Compose
- static web UI served by the core

### Requirements

Before running the project, make sure you have:

- macOS
- Docker Desktop running
- Python 3 installed
- access to the target local network
- admin privileges for real packet capture in `Live Scan` or `Watchdog`

### Quick start

#### 1. Clone the repository

```bash
git clone <REPOSITORY_URL>
cd scapy-dhcp
```

#### 2. Bootstrap the application

```bash
./scripts/bootstrap.sh
```

This starts:

- core and UI at `http://127.0.0.1:8000`
- sensor at `http://127.0.0.1:8999`

#### 3. Open the UI

```text
http://127.0.0.1:8000
```

### Important macOS permission note

Real DHCP packet injection and capture on macOS requires access to `/dev/bpf*`.

That means:

- the UI can open without elevated privileges
- the Dockerized core can run without elevated privileges
- the host-side sensor must run with the proper permissions for real `Live Scan` and `Watchdog`

If you hit a `/dev/bpf0` permission error, restart only the sensor with `sudo`.

#### Restart the sensor with elevated privileges

First stop the existing sensor:

```bash
./scripts/stop-sensor.sh
```

Then start it with `sudo`:

```bash
sudo "$PWD/.venv-sensor/bin/python" \
  -m uvicorn \
  --app-dir "$PWD" \
  sensor.app.service:app \
  --host 127.0.0.1 \
  --port 8999
```

Keep that terminal open while the sensor is running.

### How to use the UI

#### Live Scan

Use `Live Scan` when you want a one-time check.

1. Open the UI.
2. Select `Live Scan` in `Execution mode`.
3. Click the main action button.
4. Wait for the scan to finish.
5. Review results in `Threat feed`, `Execution ledger`, and `Operational console`.

#### Watchdog

Use `Watchdog` when you want recurring monitoring.

1. Open the UI.
2. Select `Watchdog` in `Execution mode`.
3. Click the main action button to start it.
4. The sensor will run recurring live scans using the configured interval.
5. Click again to stop it.

The side panel shows:

- watchdog state
- configured interval
- last cycle
- next scheduled cycle
- last observed error, if any

### Configuration

The active configuration file is:

[detector.yml](data/config/detector.yml)

#### Example

```yaml
interface: en0
timeout_seconds: 5
retries: 1
validation_mode: strict
trusted_list_version: "2026-03-10"
trusted_dhcp_servers:
  - name: dhcp-core-01
    ip: 192.168.1.10
    mac: "00:11:22:33:44:55"
    server_identifier: 192.168.1.10
logging:
  level: info
  format: json
  path: ./data/logs/dhcp-detector.log
transport:
  mode: http
  endpoint: http://127.0.0.1:8000/api/v1/ingest
sensor:
  host: 127.0.0.1
  port: 8999
  allow_fixture_mode: true
  default_mode: live
  watchdog_interval_seconds: 60
  watchdog_autostart: false
storage:
  database_path: ./data/state/detector.db
  snapshot_path: ./data/state/config-snapshot.json
```

#### Field summary

| Field | Purpose |
|---|---|
| `interface` | Network interface to monitor, such as `en0` |
| `timeout_seconds` | How long the sensor waits for DHCP replies |
| `retries` | Reserved for future retry behavior |
| `validation_mode` | `strict` requires stronger matching; `lenient` accepts partial matching |
| `trusted_dhcp_servers` | List of authorized DHCP servers |
| `logging.path` | Local structured log file |
| `transport.endpoint` | Local endpoint used by the sensor to send results to the core |
| `sensor.default_mode` | Default mode used by the UI and `/scan` endpoint |
| `sensor.watchdog_interval_seconds` | Interval between watchdog cycles |
| `sensor.watchdog_autostart` | Starts watchdog automatically when the sensor boots |
| `storage.database_path` | Local SQLite database path |

### What happens after editing `detector.yml`

You do not need to rebuild the Docker image.

However, configuration changes are not hot-reloaded in the current version.

Practical rule:

- if you changed core-related settings, restart the core
- if you changed sensor-related settings, restart the sensor
- if you want full consistency, restart both

In short:

- rebuild: no
- restart: yes

### Local persistence

All persisted data lives under `data/`.

Main files:

- active config: `data/config/detector.yml`
- config snapshot: `data/state/config-snapshot.json`
- local database: `data/state/detector.db`
- structured logs: `data/logs/dhcp-detector.log`
- temporary spool when the core is unavailable: `data/state/spool/`

### Useful commands

#### Run a manual live scan

```bash
./scripts/run-scan.sh live
```

#### Start watchdog from the terminal

```bash
./scripts/run-scan.sh watchdog
```

#### Stop watchdog from the terminal

```bash
curl -fsS -X POST http://127.0.0.1:8999/watchdog/stop
```

#### Stop the background sensor

```bash
./scripts/stop-sensor.sh
```

### Project structure

```text
core/
  app/        API, persistence, classification
  static/     web UI
sensor/
  app/        host-side service and sensor runtime
config/       example configuration
data/         persisted state, logs, database
scripts/      bootstrap and operational helpers
tests/        automated tests
```

### Current V1 limitations

- focused on macOS first
- detects rogue DHCP, but does not block it automatically
- real packet capture still depends on elevated host permissions
- configuration changes still require service restart
- no direct integration with switches, firewalls, NAC, or SIEM in V1

### Tests

```bash
python3 -m venv .venv-test
. .venv-test/bin/activate
pip install -r core/requirements.txt -r sensor/requirements.txt -r requirements-dev.txt
PYTHONPATH=. pytest
```

### Why this project may be interesting to CTOs and Hiring Managers

This repository showcases:

- practical productization of a real infrastructure and security problem
- clear separation between low-level sensing and business classification
- pragmatic architecture decisions based on macOS constraints
- local-first operational design
- a technical interface with product-level presentation quality

---

## PT-BR

### Visão geral

DHCP Sentinel é uma aplicação local voltada para detectar servidores DHCP não autorizados antes que eles gerem impacto operacional ou de segurança.

O projeto usa uma arquitetura híbrida:

- um sensor host-side com Scapy para enviar e capturar tráfego DHCP
- um core containerizado para classificar os resultados, persistir evidências e servir a interface web

Este repositório foi construído para demonstrar visão de produto, entendimento de infraestrutura e engenharia pragmática em torno de um problema real de redes e segurança.

**Powered by Eric Barros**

Visite minha personal page para conhecer outros projetos, redes sociais e formas de contato:
[https://eric.epico.gold](https://eric.epico.gold)

### Por que isso importa

Um servidor DHCP rogue pode causar:

- entrega incorreta de IP, gateway ou DNS
- indisponibilidade parcial da rede
- desvio de tráfego
- problemas de conectividade difíceis de diagnosticar
- riscos de segurança e auditoria

Em vez de esperar usuários reclamarem, o DHCP Sentinel sonda a rede ativamente, identifica quem responde como servidor DHCP, compara com uma lista confiável e destaca comportamentos suspeitos em um dashboard local.

### O que a aplicação faz

1. O sensor envia uma sondagem DHCP na rede local.
2. Os servidores DHCP ativos respondem com ofertas.
3. O core compara cada respondente com uma lista confiável.
4. Cada resposta é classificada como confiável, suspeita ou anômala.
5. Logs, eventos e histórico de execução são gravados localmente.

### Arquitetura

#### Componentes

- `detector-core`
  - roda em Docker
  - expõe a API local
  - persiste dados em SQLite
  - entrega a interface web
  - classifica respostas DHCP

- `dhcp-sensor-host`
  - roda diretamente no macOS
  - usa Scapy para enviar `DHCPDISCOVER` e capturar `DHCPOFFER`
  - encaminha os resultados para o core
  - suporta modo manual e modo recorrente

#### Fluxo de alto nível

```text
Usuário / UI
   |
   | aciona Live Scan ou Watchdog
   v
Sensor host-side (Scapy)
   |
   | DHCPDISCOVER -> rede local
   | DHCPOFFER <- servidores DHCP
   v
Core em Docker
   |
   | valida contra a whitelist
   | classifica os resultados
   | grava logs e eventos
   v
Dashboard + SQLite + arquivos locais
```

### Principais capacidades

- detecção ativa de DHCP rogue
- whitelist de DHCP confiável baseada em IP, MAC e `server_identifier`
- dashboard local para visibilidade operacional
- modo manual `Live Scan`
- modo recorrente `Watchdog`
- persistência local de logs, eventos e snapshots de configuração
- modelo híbrido simples para operação em macOS

### Stack utilizada

- Python
- FastAPI
- Scapy
- SQLite
- Docker / Docker Compose
- UI estática servida pelo core

### Requisitos

Antes de rodar o projeto, garanta que você tenha:

- macOS
- Docker Desktop em execução
- Python 3 instalado
- acesso à rede local que será inspecionada
- permissão administrativa para captura real de pacotes em `Live Scan` ou `Watchdog`

### Início rápido

#### 1. Clonar o repositório

```bash
git clone <URL_DO_REPOSITORIO>
cd scapy-dhcp
```

#### 2. Subir a aplicação

```bash
./scripts/bootstrap.sh
```

Isso inicia:

- core e UI em `http://127.0.0.1:8000`
- sensor em `http://127.0.0.1:8999`

#### 3. Abrir a interface

```text
http://127.0.0.1:8000
```

### Observação importante sobre permissões no macOS

Captura e injeção reais de pacotes DHCP no macOS exigem acesso a `/dev/bpf*`.

Isso significa que:

- a UI pode abrir normalmente sem privilégios elevados
- o core em Docker pode rodar sem privilégios elevados
- o sensor host-side precisa estar com a permissão correta para que `Live Scan` e `Watchdog` funcionem de verdade

Se aparecer erro ligado a `/dev/bpf0`, reinicie apenas o sensor com `sudo`.

#### Reiniciar o sensor com permissão elevada

Primeiro, pare o sensor atual:

```bash
./scripts/stop-sensor.sh
```

Depois, suba o sensor com `sudo`:

```bash
sudo "$PWD/.venv-sensor/bin/python" \
  -m uvicorn \
  --app-dir "$PWD" \
  sensor.app.service:app \
  --host 127.0.0.1 \
  --port 8999
```

Esse terminal deve permanecer aberto enquanto o sensor estiver ativo.

### Como usar a interface

#### Live Scan

Use `Live Scan` quando quiser uma verificação pontual.

1. Abra a UI.
2. Em `Execution mode`, selecione `Live Scan`.
3. Clique no botão principal.
4. Aguarde o fim do processamento.
5. Consulte o resultado em `Threat feed`, `Execution ledger` e `Operational console`.

#### Watchdog

Use `Watchdog` quando quiser monitoramento recorrente.

1. Abra a UI.
2. Em `Execution mode`, selecione `Watchdog`.
3. Clique no botão principal para iniciar.
4. O sensor passará a executar varreduras recorrentes no intervalo configurado.
5. Clique novamente para interromper.

O painel lateral mostra:

- estado do watchdog
- intervalo configurado
- último ciclo executado
- próximo ciclo agendado
- último erro observado, se existir

### Configuração

O arquivo de configuração ativa é:

[detector.yml](data/config/detector.yml)

#### Exemplo

```yaml
interface: en0
timeout_seconds: 5
retries: 1
validation_mode: strict
trusted_list_version: "2026-03-10"
trusted_dhcp_servers:
  - name: dhcp-core-01
    ip: 192.168.1.10
    mac: "00:11:22:33:44:55"
    server_identifier: 192.168.1.10
logging:
  level: info
  format: json
  path: ./data/logs/dhcp-detector.log
transport:
  mode: http
  endpoint: http://127.0.0.1:8000/api/v1/ingest
sensor:
  host: 127.0.0.1
  port: 8999
  allow_fixture_mode: true
  default_mode: live
  watchdog_interval_seconds: 60
  watchdog_autostart: false
storage:
  database_path: ./data/state/detector.db
  snapshot_path: ./data/state/config-snapshot.json
```

#### Resumo dos campos

| Campo | Função |
|---|---|
| `interface` | Interface de rede monitorada, como `en0` |
| `timeout_seconds` | Tempo de espera por respostas DHCP |
| `retries` | Campo reservado para evolução futura de tentativas |
| `validation_mode` | `strict` exige correspondência mais forte; `lenient` aceita correspondência parcial |
| `trusted_dhcp_servers` | Lista de servidores DHCP autorizados |
| `logging.path` | Arquivo local de log estruturado |
| `transport.endpoint` | Endpoint local usado pelo sensor para enviar resultados ao core |
| `sensor.default_mode` | Modo padrão usado pela UI e pelo endpoint `/scan` |
| `sensor.watchdog_interval_seconds` | Intervalo entre os ciclos do watchdog |
| `sensor.watchdog_autostart` | Inicia o watchdog automaticamente quando o sensor sobe |
| `storage.database_path` | Caminho do banco SQLite local |

### O que acontece depois de editar o `detector.yml`

Você não precisa reconstruir a imagem Docker.

Mas as mudanças ainda não são aplicadas automaticamente em runtime na versão atual.

Regra prática:

- se mudou configuração do core, reinicie o core
- se mudou configuração do sensor, reinicie o sensor
- se quiser consistência total, reinicie ambos

Em resumo:

- rebuild: não
- restart: sim

### Persistência local

Todos os dados persistidos ficam em `data/`.

Arquivos principais:

- configuração ativa: `data/config/detector.yml`
- snapshot da configuração: `data/state/config-snapshot.json`
- banco local: `data/state/detector.db`
- logs estruturados: `data/logs/dhcp-detector.log`
- spool temporário quando o core está indisponível: `data/state/spool/`

### Comandos úteis

#### Executar um live scan manual

```bash
./scripts/run-scan.sh live
```

#### Iniciar watchdog pelo terminal

```bash
./scripts/run-scan.sh watchdog
```

#### Parar watchdog pelo terminal

```bash
curl -fsS -X POST http://127.0.0.1:8999/watchdog/stop
```

#### Parar o sensor em background

```bash
./scripts/stop-sensor.sh
```

### Estrutura do projeto

```text
core/
  app/        API, persistência e classificação
  static/     interface web
sensor/
  app/        serviço host-side e runtime do sensor
config/       configuração de exemplo
data/         estado persistido, logs e banco local
scripts/      bootstrap e utilitários operacionais
tests/        testes automatizados
```

### Limitações atuais da V1

- foco inicial em macOS
- detecta DHCP rogue, mas não bloqueia automaticamente
- captura real de pacotes ainda depende de privilégios elevados no host
- mudanças de configuração ainda exigem restart dos serviços
- não há integração direta com switches, firewalls, NAC ou SIEM na V1

### Testes

```bash
python3 -m venv .venv-test
. .venv-test/bin/activate
pip install -r core/requirements.txt -r sensor/requirements.txt -r requirements-dev.txt
PYTHONPATH=. pytest
```

### Por que este projeto pode interessar a CTOs e Hiring Managers

Este repositório demonstra:

- productização prática de um problema real de infraestrutura e segurança
- separação clara entre sensor de baixo nível e classificação de negócio
- decisões arquiteturais pragmáticas baseadas nas restrições do macOS
- desenho local-first com foco operacional
- uma interface técnica com apresentação de produto
