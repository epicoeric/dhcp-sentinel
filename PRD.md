# PRD — Detector de DHCP Rogue com Scapy

## 1. Resumo executivo

Este projeto tem como objetivo detectar **servidores DHCP não autorizados (rogue DHCP)** em uma rede local por meio de uma sondagem ativa feita com **Scapy** e da comparação das respostas recebidas com uma **lista de verdade** contendo os servidores DHCP oficiais/confiáveis.

A solução será **autohospedada na máquina do cliente**, com foco inicial em **macOS**, e empacotada para operação simplificada. Para viabilizar isso de forma confiável, a arquitetura da V1 será **híbrida**:

* **core da aplicação containerizado com Docker**;
* **sensor de rede rodando nativamente no host macOS**.

O sensor enviará uma sondagem DHCP na rede, capturará as respostas dos servidores DHCP e encaminhará os metadados ao core da aplicação. O core validará os respondentes contra a lista de verdade e gerará logs/eventos quando houver resposta de um servidor não confiável.

---

## 2. Contexto e problema

Em ambientes corporativos ou gerenciados, a presença de um servidor DHCP não autorizado pode causar:

* distribuição incorreta de IP, gateway e DNS;
* indisponibilidade parcial da rede;
* redirecionamento indevido de tráfego;
* dificuldade de diagnóstico operacional;
* riscos de segurança e auditoria.

Nem sempre a equipe consegue identificar rapidamente quando um servidor indevido entrou na rede. É necessário um mecanismo simples, auditável e operacionalmente leve para detectar esse tipo de ocorrência.

---

## 3. Objetivo do produto

Construir uma aplicação que:

1. envie uma sondagem DHCP forjada na rede local;
2. receba respostas de servidores DHCP ativos;
3. compare os servidores respondentes com uma lista oficial de confiança;
4. gere logs e eventos quando um respondente não estiver autorizado.

---

## 4. Decisão técnica central

Embora o objetivo inicial mencione um **DHCP Request forjado** para receber **DHCP Offers**, a implementação recomendada para detecção será baseada em **DHCPDISCOVER**, porque este é o fluxo aderente ao protocolo para receber **DHCPOFFER**.

Fluxo usado na solução:

* **DHCPDISCOVER** → **DHCPOFFER**

Portanto, para fins de produto, o objetivo de negócio permanece o mesmo, mas a execução da sondagem será feita por **DHCPDISCOVER**.

---

## 5. Escopo

### Incluído na V1

* envio ativo de sondagem DHCP via Scapy;
* captura de respostas DHCP na rede local;
* comparação contra whitelist/lista de verdade;
* geração de log estruturado e evento local;
* empacotamento do core em Docker;
* startup simplificado da solução;
* operação autohospedada em macOS;
* persistência local de logs e configuração.

### Fora do escopo da V1

* bloqueio automático de rogue DHCP;
* remediação automática em switches, firewalls ou NAC;
* dashboard web completo;
* suporte multi-site distribuído;
* correlação com SIEM na primeira versão;
* execução integral do sensor dentro de container no macOS.

---

## 6. Usuários-alvo

### Usuários primários

* analistas de infraestrutura;
* analistas de redes;
* times de segurança;
* NOC/SOC.

### Usuários secundários

* administradores de sistemas;
* engenheiros de plataforma responsáveis por ambientes on-premises.

---

## 7. Proposta de valor

A solução entrega:

* detecção ativa de DHCP rogue;
* padronização operacional de execução;
* logs auditáveis para investigação posterior;
* facilidade de instalação e startup em ambiente do cliente;
* base arquitetural pronta para evolução futura.

---

## 8. Arquitetura de implantação

### 8.1 Visão geral

A V1 terá arquitetura **híbrida**, composta por dois blocos principais.

#### A. Sensor host-side (`dhcp-sensor-host`)

Componente executado nativamente no macOS responsável por:

* enviar DHCPDISCOVER;
* capturar DHCPOFFER;
* extrair IP, MAC, `server_identifier`, interface, transaction ID e opções relevantes;
* normalizar os dados observados;
* encaminhar o resultado ao core da aplicação.

#### B. Core containerizado (`detector-core`)

Componente executado em Docker responsável por:

* carregar e validar configuração;
* manter e consultar a lista de verdade;
* classificar respostas como confiáveis ou suspeitas;
* gerar logs estruturados e eventos;
* persistir dados localmente;
* expor interface CLI e base para API futura.

### 8.2 Justificativa da arquitetura

No macOS, a parte de rede de baixo nível será executada no host, enquanto o restante da aplicação ficará containerizado. Isso preserva a facilidade de build e startup via Docker sem comprometer a capacidade real de enviar/capturar pacotes DHCP na rede local.

---

## 9. Objetivos do produto

### 9.1 Objetivos funcionais

* detectar servidores DHCP ativos na rede local;
* identificar quais servidores pertencem à lista oficial de confiança;
* sinalizar servidores não autorizados;
* registrar evidências suficientes para investigação.

### 9.2 Objetivos operacionais

* simplificar instalação e startup;
* manter build reproduzível;
* permitir autohospedagem local no equipamento do cliente;
* reduzir esforço operacional para uso recorrente.

---

## 10. Requisitos funcionais

### RF-01 — Lista de verdade

A aplicação deve permitir definir uma lista de servidores DHCP confiáveis.

A lista poderá conter um ou mais dos seguintes identificadores:

* IP do servidor DHCP;
* MAC address;
* `server_identifier` da opção DHCP;
* nome lógico/alias do servidor.

### RF-02 — Sondagem DHCP

O sensor deve enviar uma sondagem DHCP na rede local usando Scapy.

Implementação esperada:

* uso de **DHCPDISCOVER**;
* MAC cliente aleatório ou configurável;
* envio em broadcast na interface definida.

### RF-03 — Captura de respostas

O sensor deve capturar as respostas DHCP recebidas após a sondagem, dentro de uma janela de tempo configurável.

### RF-04 — Extração de metadados

Para cada resposta recebida, o sistema deve extrair ao menos:

* timestamp;
* interface;
* IP de origem;
* MAC de origem;
* tipo da mensagem DHCP;
* `server_identifier`;
* transaction ID;
* opções relevantes recebidas.

### RF-05 — Validação contra whitelist

O core deve comparar cada servidor respondente com a lista de verdade.

### RF-06 — Classificação

Cada resposta deve ser classificada como:

* **confiável**;
* **suspeita/não confiável**;
* **anomalia técnica** quando os dados forem insuficientes ou malformados.

### RF-07 — Geração de evento

Quando um servidor DHCP não confiável for detectado, a aplicação deve gerar um evento estruturado.

### RF-08 — Persistência local

A aplicação deve persistir localmente:

* logs de execução;
* eventos detectados;
* configuração carregada;
* status resumido da execução.

### RF-09 — Execução manual

O operador deve conseguir executar uma checagem sob demanda.

### RF-10 — Execução recorrente

A solução deve suportar execução recorrente por agendador externo.

### RF-11 — Empacotamento em Docker

O projeto deve ser distribuído com Docker para facilitar build, versionamento e startup do core.

### RF-12 — Orquestração simplificada

A solução deve poder ser iniciada com um fluxo simples, preferencialmente com `docker compose`.

### RF-13 — Sensor nativo no host

Na V1 para macOS, a captura e injeção de pacotes DHCP deve ocorrer no host, fora do container.

### RF-14 — Comunicação local entre sensor e core

O sensor deve encaminhar os resultados ao core por mecanismo local seguro e simples, como:

* HTTP local;
* Unix socket;
* fila/arquivo spool local.

### RF-15 — Bootstrap único

A solução deve oferecer um fluxo de bootstrap que:

* valide pré-requisitos;
* suba os containers do core;
* inicie o sensor host-side;
* valide saúde mínima do ambiente.

---

## 11. Requisitos não funcionais

### RNF-01 — Compatibilidade inicial com macOS

A V1 deve funcionar em máquina do cliente com macOS.

### RNF-02 — Build reproduzível

O build do core deve ser reproduzível via Docker.

### RNF-03 — Simplicidade operacional

A instalação e inicialização devem exigir o mínimo possível de passos manuais.

### RNF-04 — Auditabilidade

Toda execução e toda detecção devem deixar rastros claros em log estruturado.

### RNF-05 — Configurabilidade

Interface, timeout, número de tentativas, identificadores confiáveis, destino dos logs e modo de validação devem ser configuráveis sem alteração de código.

### RNF-06 — Resiliência

A aplicação deve tratar falhas de permissão, timeout, configuração inválida e pacotes malformados sem encerramento abrupto.

### RNF-07 — Separação de responsabilidades

A lógica de rede de baixo nível deve permanecer isolada da lógica de classificação e persistência.

### RNF-08 — Persistência local

Logs, eventos e configuração devem sobreviver a reinicializações dos containers.

---

## 12. Regras de negócio

### RB-01

Um servidor DHCP será considerado confiável apenas se corresponder à política de validação definida.

### RB-02

O sistema deve suportar dois modos de validação:

* **leniente**: basta um identificador compatível;
* **estrito**: exige combinação dos identificadores configurados.

### RB-03

Qualquer resposta DHCP fora da whitelist deve gerar evento.

### RB-04

Ausência de resposta não caracteriza incidente automaticamente; deve ser registrada como resultado operacional da execução.

### RB-05

Pacotes malformados ou incompletos devem ser registrados como anomalias técnicas e não como rogue DHCP confirmado.

---

## 13. Fluxo principal

1. operador inicia a solução;
2. bootstrap valida pré-requisitos;
3. core sobe em Docker;
4. sensor host-side inicia no macOS;
5. sensor envia DHCPDISCOVER;
6. sensor captura DHCPOFFER;
7. sensor extrai e normaliza metadados;
8. sensor envia o resultado ao core;
9. core compara o respondente com a lista de verdade;
10. core classifica o resultado;
11. core registra log e, se necessário, evento;
12. operador consulta o sumário da execução.

### Fluxos alternativos

* nenhuma resposta recebida no timeout;
* múltiplos servidores respondem;
* identificadores insuficientes para validação;
* falha de permissão no sensor;
* configuração inválida;
* indisponibilidade do core no momento do envio do resultado.

---

## 14. Configuração

A solução deve aceitar configuração por arquivo local montado/persistido.

Campos mínimos esperados:

* interface de rede;
* timeout de captura;
* quantidade de tentativas;
* modo de validação;
* lista de servidores confiáveis;
* formato de log;
* caminho/volume de persistência.

### Exemplo conceitual

```yaml
interface: en0
timeout_seconds: 5
retries: 2
validation_mode: strict
trusted_dhcp_servers:
  - name: dhcp-core-01
    ip: 192.168.1.10
    mac: "00:11:22:33:44:55"
    server_identifier: 192.168.1.10
  - name: dhcp-core-02
    ip: 192.168.1.11
    mac: "00:11:22:33:44:66"
    server_identifier: 192.168.1.11
logging:
  level: info
  format: json
  path: ./data/logs/dhcp-detector.log
transport:
  mode: http
  endpoint: http://localhost:8080/events
```

---

## 15. Modelo de evento

Quando houver detecção de servidor não confiável, o evento deve conter no mínimo:

* tipo do evento;
* severidade;
* timestamp;
* interface de rede;
* identificadores do servidor detectado;
* tipo da mensagem DHCP;
* transaction ID;
* motivo da classificação;
* referência da política/lista de verdade;
* presença de evidência bruta ou opções capturadas.

### Exemplo conceitual

```json
{
  "event_type": "rogue_dhcp_detected",
  "severity": "high",
  "timestamp": "2026-03-10T14:30:00Z",
  "interface": "en0",
  "detected_server": {
    "ip": "192.168.1.200",
    "mac": "AA:BB:CC:DD:EE:FF",
    "server_identifier": "192.168.1.200"
  },
  "dhcp_message_type": "offer",
  "transaction_id": "0x12345678",
  "reason": "server_not_in_trusted_list",
  "trusted_list_version": "2026-03-10",
  "raw_options_present": true
}
```

---

## 16. Distribuição e operação

### 16.1 Forma de entrega

A entrega da V1 deve incluir:

* imagem(ns) Docker do core;
* `docker-compose.yml` ou equivalente;
* binário/script do sensor host-side;
* script único de bootstrap;
* documentação operacional.

### 16.2 Operação esperada

O usuário deve conseguir:

* subir o core facilmente;
* iniciar o sensor com o mesmo fluxo operacional;
* verificar logs e eventos persistidos localmente;
* atualizar o core por troca de imagem;
* atualizar o sensor por substituição controlada do binário/script.

---

## 17. Critérios de sucesso

O produto será considerado bem-sucedido na V1 se:

* detectar respostas DHCP reais na rede local;
* identificar corretamente servidores fora da whitelist;
* gerar logs e eventos confiáveis;
* operar de forma reproduzível em macOS com startup simplificado;
* manter separação clara entre sensor e core.

---

## 18. Critérios de aceite

### CA-01

Em um ambiente contendo apenas DHCP confiável, a solução não deve gerar evento de rogue DHCP.

### CA-02

Em um ambiente contendo ao menos um DHCP não autorizado, a solução deve gerar evento classificando o respondente como suspeito/não confiável.

### CA-03

Se nenhum servidor responder no intervalo configurado, a execução deve terminar sem erro fatal e registrar o resultado.

### CA-04

Se a configuração for inválida, a solução deve falhar de forma explicativa.

### CA-05

Os logs devem conter timestamp, interface, identificadores do servidor e resultado da validação.

### CA-06

No macOS, o core deve subir em Docker e o sensor deve iniciar no host com fluxo operacional documentado.

### CA-07

Logs e eventos devem permanecer disponíveis após reinício dos containers.

### CA-08

O bootstrap deve conseguir validar saúde mínima do ambiente e indicar falhas operacionais essenciais.

---

## 19. Métricas

### Métricas operacionais

* quantidade de execuções realizadas;
* quantidade de respostas DHCP por execução;
* quantidade de eventos rogue por período;
* tempo médio de execução;
* taxa de falhas por configuração/permissão.

### Métricas de qualidade

* taxa de falso positivo;
* taxa de falso negativo em ambiente controlado;
* completude dos logs e eventos.

---

## 20. Riscos e mitigação

### Risco 1 — Limitação de runtime no macOS

Executar a sondagem DHCP integralmente dentro de container no macOS pode ser inviável para a V1.

**Mitigação:** arquitetura híbrida com sensor no host e core containerizado.

### Risco 2 — Falsos positivos por relay ou virtualização

Ambientes com DHCP relay, NAT, bridge ou virtualização podem distorcer identificadores observados.

**Mitigação:** suportar validação por múltiplos identificadores e modo estrito/leniente.

### Risco 3 — Permissões elevadas

A captura e envio de pacotes podem exigir permissões especiais no host.

**Mitigação:** documentar pré-requisitos e validar permissões no bootstrap.

### Risco 4 — Ruído em produção

Execuções frequentes podem gerar ruído operacional na rede.

**Mitigação:** limitar frequência, número de tentativas e timeout.

### Risco 5 — Classificação incompleta

Pacotes malformados ou respostas parciais podem dificultar a validação.

**Mitigação:** registrar anomalias técnicas separadamente.

---

## 21. Dependências

* Python;
* Scapy;
* Docker e Docker Compose;
* permissões adequadas no host para o sensor;
* arquivo local com lista oficial de servidores DHCP confiáveis;
* ambiente macOS como alvo inicial da autohospedagem.

---

## 22. Roadmap sugerido

### V1

* arquitetura híbrida;
* core em Docker;
* sensor host-side para macOS;
* execução manual via bootstrap;
* logs JSON persistidos;
* validação por IP/MAC/`server_identifier`.

### V1.1

* integração com webhook ou syslog;
* modo recorrente/daemon;
* healthcheck mais completo;
* exportação estruturada para integração externa.

### V2

* dashboard web;
* integração com SIEM;
* suporte ampliado a Linux full-container;
* baseline histórico de servidores observados;
* suppressions e políticas mais avançadas.

---

## 23. Resumo final da decisão de produto

A solução será um detector de rogue DHCP baseado em Scapy, autohospedado no ambiente do cliente, com foco inicial em macOS. Para equilibrar viabilidade técnica e simplicidade operacional, a V1 adotará arquitetura híbrida: o **sensor de rede** rodará no host e o **core da aplicação** será entregue em Docker.

Essa abordagem preserva o objetivo funcional do produto, facilita build e startup, melhora a portabilidade do core e reduz o risco de incompatibilidade no ambiente inicial de implantação.
