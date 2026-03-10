Scapy DHCP Sentinel
Aplicacao local para deteccao proativa de servidores DHCP rogue em redes corporativas, com sensor host-side baseado em Scapy, core web em FastAPI, persistencia local em SQLite e dashboard operacional servido localmente.

**Visao Geral**
O projeto foi desenhado para monitorar respostas DHCP na rede local e identificar rapidamente servidores nao autorizados antes que causem indisponibilidade, erro de enderecamento, desvio de trafego ou risco de auditoria. A solucao adota uma arquitetura hibrida: o sensor roda nativamente no host para ter acesso real a Scapy e BPF no macOS, enquanto o core da aplicacao roda em Docker para simplificar bootstrap, persistencia e distribuicao.

O fluxo de negocio principal e simples:
- o sensor envia um `DHCPDISCOVER` em broadcast;
- servidores DHCP ativos respondem com `DHCPOFFER`;
- o sensor extrai metadados tecnicos e envia o resultado ao core;
- o core compara os respondentes contra uma whitelist;
- respostas sao classificadas como `trusted`, `suspect` ou `anomaly`;
- execucoes, respostas e eventos ficam persistidos localmente e visiveis na UI.

**Arquitetura**
```
[Browser / UI local]
   |
   | GET /api/v1/dashboard
   | POST http://127.0.0.1:8999/scan
   v
[detector-core - FastAPI + SQLite + UI]
   ^
   | POST /api/v1/ingest
   |
[dhcp-sensor-host - FastAPI + Scapy + Watchdog + Spool]
   |
   | DHCPDISCOVER / captura DHCPOFFER
   v
[Rede local]
```

**Stack Tecnologico**
| Componente | Tecnologia | Versao | Observacoes |
| --- | --- | --- | --- |
| Linguagem | Python | 3.11 no container | Runtime principal do core |
| API Core | FastAPI | 0.115.12 | Endpoints de ingestao, dashboard e health |
| API Sensor | FastAPI | 0.115.12 | Controle local de scans e watchdog |
| Servidor ASGI | Uvicorn | 0.34.0 | Execucao de core e sensor |
| Modelagem e validacao | Pydantic | 2.10.6 | Schemas de configuracao e payloads |
| Configuracao | PyYAML | 6.0.2 | Leitura do `detector.yml` |
| Sensor de rede | Scapy | 2.5.0 | DHCPDISCOVER, sniffing e parsing DHCP |
| Transporte HTTP | Requests | 2.32.3 | Envio local do sensor para o core |
| Persistencia | SQLite | modulo padrao | Banco local em arquivo |
| UI | HTML + CSS + JavaScript vanilla | n/a | Dashboard estatico servido pelo core |
| Containerizacao | Docker / Docker Compose | n/a | Apenas o core e containerizado |
| Testes | Pytest + httpx | 8.3.5 / 0.28.1 | Testes de classificacao, ingestao e watchdog |

**Modulos Principais**
| Modulo | Responsabilidade | Principais Arquivos |
| --- | --- | --- |
| Core API | Inicializacao do estado, endpoints HTTP, dashboard e static files | `core/app/main.py` |
| Configuracao | Schema da configuracao, validacao e snapshot local | `core/app/config.py` |
| Classificacao | Comparacao de respostas contra a whitelist | `core/app/classifier.py` |
| Persistencia | Gravacao de runs, respostas, eventos e metricas | `core/app/repository.py`, `core/app/database.py` |
| Modelos | Contratos Pydantic para ingestao, dashboard e dominio | `core/app/models.py` |
| Logging | Log estruturado em JSON line | `core/app/logging_utils.py` |
| Sensor API | Endpoints do sensor e traducao de erros HTTP | `sensor/app/service.py` |
| Runtime do sensor | Locks, watchdog, ciclo de vida e flush de spool | `sensor/app/runtime.py` |
| Scanner DHCP | Montagem do DHCPDISCOVER, sniffer Scapy e extracao de DHCPOFFER | `sensor/app/scanner.py` |
| Transporte e spool | POST para o core, armazenamento temporario e reenvio | `sensor/app/transport.py` |
| Dashboard | Interface local, i18n, metricas e controle de operacao | `core/static/index.html`, `core/static/app.js`, `core/static/base.css`, `core/static/dashboard.css` |
| Operacao local | Bootstrap, disparo de scan e parada do sensor | `scripts/bootstrap.sh`, `scripts/run-scan.sh`, `scripts/stop-sensor.sh` |

**Fluxos Tecnicos**
1. `Live Scan`: a UI ou o script `run-scan.sh live` chama `POST /scan`, o sensor executa uma varredura real com Scapy, encaminha o payload ao core e o core persiste o resultado no SQLite.
2. `Watchdog`: a UI ou `POST /watchdog/start` inicia uma thread daemon no sensor que repete `live scans` no intervalo configurado em `sensor.watchdog_interval_seconds`.
3. Classificacao: cada resposta recebida e comparada com a lista `trusted_dhcp_servers`; em `strict`, a correspondencia precisa ser completa; em `lenient`, basta algum identificador coincidente.
4. Geracao de evento: respostas classificadas como `suspect` produzem evento `rogue_dhcp_detected` com severidade e payload persistidos na tabela `events`.
5. Modo degradado com spool: se o core estiver indisponivel, o sensor grava o scan bruto em `data/state/spool`; no proximo envio bem-sucedido ou startup, tenta reenviar os arquivos pendentes.
6. Dashboard: a UI consulta `GET /api/v1/dashboard` para exibir metricas, whitelist, historico de execucoes, eventos recentes e resumo de configuracao.
7. Operacao local: `bootstrap.sh` cria a venv do sensor, sobe o core em Docker, sobe o sensor em background e valida ambos por healthcheck.

**Operacao, Permissoes e Controles**
- A V1 foi pensada para uso local em `localhost`.
- Nao ha autenticacao entre UI, sensor e core.
- O core usa CORS aberto, aceitavel para o escopo local, mas nao endurecido para exposicao remota.
- O sensor no macOS pode precisar de `sudo` para abrir `/dev/bpf*` e executar `Live Scan` ou `Watchdog` reais.
- O processo que precisa de privilegio elevado e o sensor, nao o core nem a UI.
- O endpoint do sensor fica em `127.0.0.1:8999` e o core em `127.0.0.1:8000`.

**Banco de Dados**
| Entidade | Campos-chave | Observacoes |
| --- | --- | --- |
| `runs` | `id`, `started_at`, `completed_at`, `status`, `interface_name`, `transaction_id`, `trusted_count`, `suspect_count`, `anomaly_count`, `duration_ms` | Resume cada execucao de scan |
| `responses` | `run_id`, `source_ip`, `source_mac`, `server_identifier`, `message_type`, `offered_ip`, `classification`, `reason`, `matched_trusted_server` | Guarda cada DHCPOFFER observado e classificado |
| `events` | `run_id`, `response_id`, `event_type`, `severity`, `interface_name`, `payload_json` | Registra incidentes `rogue_dhcp_detected` |

Regras e automatizacoes
- `Repository.store_run()` grava a execucao, cada resposta classificada e eventos derivados.
- `fetch_metrics()` agrega total de execucoes, suspeitos, confiaveis, anomalias e duracao media.
- Integridade referencial e mantida com `FOREIGN KEY` e `ON DELETE CASCADE`.
- O schema e criado automaticamente via `init_db()` no startup do core.

Persistencia local
- `data/state/detector.db`: banco SQLite principal.
- `data/state/config-snapshot.json`: snapshot serializado da configuracao carregada.
- `data/logs/dhcp-detector.log`: log estruturado do core.
- `data/logs/sensor-service.log`: stdout/stderr do sensor em background.
- `data/state/spool/`: scans nao entregues ao core por indisponibilidade temporaria.

**API**
Formato de resposta
- O core e o sensor retornam JSON direto, sem envelope unico global para todas as rotas.
- O endpoint de dashboard retorna um envelope consolidado com metricas, runs, eventos, trusted servers e config summary.
- Em erros, FastAPI devolve `detail` com status HTTP coerente com a falha.

Core
| Metodo | Rota | Descricao |
| --- | --- | --- |
| GET | `/api/v1/health` | Healthcheck do core, modo de validacao e total de trusted servers |
| GET | `/api/v1/config` | Resumo da configuracao carregada |
| POST | `/api/v1/ingest` | Recebe um scan do sensor, classifica e persiste |
| GET | `/api/v1/dashboard` | Envelope consolidado para a UI |
| GET | `/api/v1/events` | Lista eventos recentes |
| GET | `/api/v1/runs` | Lista execucoes recentes |
| GET | `/` | Entrega a UI HTML com cache-control desabilitado |

Sensor
| Metodo | Rota | Descricao |
| --- | --- | --- |
| GET | `/health` | Healthcheck do sensor com estado do watchdog |
| GET | `/watchdog/status` | Snapshot do scheduler recorrente |
| POST | `/watchdog/start` | Inicia o watchdog |
| POST | `/watchdog/stop` | Para o watchdog |
| POST | `/scan` | Executa `live`, `fixture` ou inicia `watchdog` conforme o modo |

Codigos e comportamentos relevantes
- `409`: `scan_in_progress` quando ja existe scan rodando.
- `403`: `fixture_mode_disabled` quando o fixture foi desabilitado no config.
- `503`: `sensor_not_ready` ou `core_not_ready` em componentes ainda nao inicializados.
- `500`: falhas nao tratadas, inclusive erros de permissao do Scapy/BPF.

**Scanner DHCP**
- O scanner gera `client_mac` aleatorio local-administrado.
- O `transaction_id` tambem e aleatorio para correlacionar apenas ofertas referentes a esse discover.
- O sniffer usa filtro `udp and (port 67 or port 68)`.
- Apenas pacotes com DHCP OFFER e `xid` correspondente entram no payload final.
- O modo `fixture` le `sensor/fixtures/sample-scan.json` para demonstracao e testes.
- O campo `retries` ja existe no payload e na configuracao, mas ainda nao produz repeticao real do scan na implementacao atual.

**Dashboard e Interface**
- A UI e servida diretamente pelo core, sem pipeline separado de build frontend.
- O dashboard apresenta metricas agregadas, eventos recentes, execution ledger, whitelist, console operacional e estado do watchdog.
- O botao principal suporta `hover`, `microinteracao` de clique e estados de execucao.
- A interface possui seletor de idioma `PT-BR` / `EN` com persistencia em `localStorage`.
- O credito `Powered by Eric Barros` aponta para `https://eric.epico.gold`.
- O frontend consome o sensor em `http://127.0.0.1:8999` e o core em `/api/v1`.

**Configuracao**
Arquivo principal
- `data/config/detector.yml`

Exemplo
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

Resumo dos campos
| Campo | Funcao |
| --- | --- |
| `interface` | Interface de rede usada pelo sensor |
| `timeout_seconds` | Janela de captura apos o discover |
| `retries` | Campo reservado para evolucao de tentativas |
| `validation_mode` | `strict` ou `lenient` |
| `trusted_list_version` | Versao logica da whitelist |
| `trusted_dhcp_servers` | Lista de servidores DHCP oficiais |
| `transport.endpoint` | URL local do core para ingestao |
| `sensor.default_mode` | Modo default do endpoint `/scan` |
| `sensor.watchdog_interval_seconds` | Intervalo entre ciclos recorrentes |
| `sensor.watchdog_autostart` | Inicia o watchdog automaticamente |
| `storage.database_path` | Caminho do banco SQLite |
| `storage.snapshot_path` | Caminho do snapshot da configuracao |

Comportamento apos editar o arquivo
- Nao e necessario rebuild da imagem Docker.
- Tambem nao existe hot reload no runtime atual.
- E necessario reiniciar o core, o sensor ou ambos dependendo do campo alterado.

**Scripts**
- `./scripts/bootstrap.sh`: prepara a venv do sensor, sobe o core, sobe o sensor e valida healthchecks.
- `./scripts/run-scan.sh live`: executa um live scan manual via API do sensor.
- `./scripts/run-scan.sh watchdog`: inicia watchdog pelo endpoint `/scan`.
- `./scripts/stop-sensor.sh`: encerra o processo do sensor em background por PID file.

**Estrutura**
```
core/
  app/        API, configuracao, persistencia e classificacao
  static/     interface web local
sensor/
  app/        API do sensor, runtime, scanner e transporte
  fixtures/   payload de demonstracao
config/       exemplo de configuracao
data/         configuracao ativa, logs, banco e spool
scripts/      bootstrap e utilitarios operacionais
tests/        testes automatizados
```

**Observabilidade**
- `append_json_log()` grava eventos estruturados no log do core.
- `GET /api/v1/health` e `GET /health` servem como healthchecks minimos.
- O dashboard da UI atua como painel operacional local.
- O banco SQLite funciona como trilha auditavel de execucoes e incidentes.
- O spool em disco permite diagnosticar falhas de entrega entre sensor e core.

**Seguranca**
- Nao ha autenticacao ou autorizacao entre os componentes na V1.
- A superficie de exposicao parte do pressuposto de operacao local em `localhost`.
- A whitelist e um ativo critico: configuracao incorreta afeta diretamente a classificacao.
- O uso de Scapy exige atencao operacional porque o sensor pode rodar com privilegios elevados.
- O projeto separa corretamente o runtime privilegiado do sensor do runtime containerizado do core.

**Deploy**
1. Garanta `Docker`, `python3` e `curl` instalados no host.
2. Ajuste `data/config/detector.yml` conforme a interface e os servidores confiaveis.
3. Execute `./scripts/bootstrap.sh`.
4. Abra `http://127.0.0.1:8000` para acessar a UI.
5. Se houver erro de permissao em `/dev/bpf0`, reinicie apenas o sensor com `sudo`.

**Problemas Comuns**
- `Permission denied: could not open /dev/bpf0`: o sensor nao esta com permissao suficiente para Scapy no macOS.
- `Cannot connect to the Docker daemon`: o Docker Desktop/daemon nao esta ativo.
- UI sem trocar idioma: navegador carregando asset antigo; reiniciar o core e fazer hard refresh resolve.
- `scan_in_progress`: ja existe um scan manual ou watchdog rodando no sensor.
- Sem eventos no dashboard: o scan pode ter retornado `no_response`, a whitelist pode estar correta ou o sensor pode nao estar capturando na interface certa.
- Mudancas em `detector.yml` nao refletidas: e necessario restart, pois a configuracao nao e recarregada automaticamente.

**Limites Atuais da V1**
- foco inicial em macOS;
- sem bloqueio automatico de servidores rogue;
- sem autenticacao entre componentes;
- sem migracoes formais de schema do banco;
- sem uso real de `retries` no scanner;
- sem integracao nativa com SIEM, NAC, switch ou firewall;
- sem reload dinamico da configuracao.
