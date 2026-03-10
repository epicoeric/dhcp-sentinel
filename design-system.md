# Design System — UI do Detector de DHCP Rogue

## 1. Visão do sistema

Este design system traduz a identidade da **Q7 OPS™** para a interface do projeto de detecção de rogue DHCP.

A direção visual parte de cinco pilares da marca:

* **Minimalismo**
* **Comunicação clara**
* **Flexibilidade**
* **Autoridade técnica**
* **Estética brutalista + tech**

A UI deve parecer menos um “site bonito” e mais um **painel operacional confiável**, com contraste forte, leitura rápida e foco em decisão.

---

## 2. Princípios de produto

### 2.1 Clareza primeiro

Cada tela deve responder rapidamente:

* o que está acontecendo;
* o que exige atenção;
* o que é confiável;
* o que precisa ser tratado.

### 2.2 Interface de campo

A sensação deve ser de ferramenta usada por quem está na operação, não por quem só apresenta slide.

### 2.3 Pouco ornamento, muita função

Todo elemento visual precisa ter função:

* hierarquia;
* feedback;
* leitura;
* ação.

### 2.4 Tensão controlada

O amarelo deve ser usado para gerar energia, atenção e prioridade. O preto estrutura a interface e passa solidez.

### 2.5 Modularidade

A UI deve ser pensada em blocos reaproveitáveis, como peças de um painel técnico.

---

## 3. Personalidade visual

### 3.1 Território visual

**Brutalista + Tech + Operacional**

### 3.2 Sensação desejada

A interface deve comunicar:

* precisão;
* resposta rápida;
* solidez;
* pragmatismo;
* controle.

### 3.3 Tradução da marca para a UI

A marca fala como “resolvedor técnico no campo de batalha”. Na interface, isso vira:

* layout sem excesso de decoração;
* cabeçalhos objetivos;
* nomenclatura direta;
* destaque agressivo para risco e incidente;
* foco em dados, eventos e estado atual.

---

## 4. Tokens de marca

## 4.1 Paleta principal

### Core

* `brand.yellow.500` → `#FFD400`
* `brand.yellow.600` → `#E5BE00`
* `brand.black` → `#0A0A0A`
* `brand.white` → `#FFFFFF`
* `brand.gray.050` → `#F5F5F5`
* `brand.gray.100` → `#E9E9E9`
* `brand.gray.300` → `#B8B8B8`
* `brand.gray.500` → `#6B6B6B`
* `brand.gray.700` → `#2A2A2A`
* `brand.gray.900` → `#141414`

## 4.2 Cores semânticas

### Status

* `success.500` → `#19C37D`
* `warning.500` → `#FFB020`
* `danger.500` → `#FF4D4F`
* `info.500` → `#2F80ED`

### Mapeamento de uso

* **Confiável** → verde
* **Suspeito / rogue** → vermelho
* **Atenção / validação parcial** → amarelo
* **Informação técnica** → azul

### Regra importante

O **amarelo da marca não substitui vermelho de incidente**. O amarelo é cor de energia, destaque e ação. Incidente confirmado usa vermelho.

---

## 5. Tema visual

### 5.1 Tema padrão

**Dark-first**.

Esse projeto funciona melhor como interface escura porque:

* reforça a base preta da marca;
* destaca melhor alertas e status;
* aproxima a experiência de painel técnico;
* favorece longos períodos de observação.

### 5.2 Estrutura de superfícies

* `bg.canvas` → `#0A0A0A`
* `bg.surface.1` → `#141414`
* `bg.surface.2` → `#1A1A1A`
* `bg.surface.3` → `#222222`
* `bg.highlight` → `#FFD400`

### 5.3 Bordas

* `border.default` → `#2A2A2A`
* `border.strong` → `#B8B8B8`
* `border.brand` → `#FFD400`
* `border.danger` → `#FF4D4F`

---

## 6. Tipografia

## 6.1 Direção tipográfica

A tipografia deve ser:

* sem serifa;
* compacta;
* forte;
* legível em dashboard;
* com cara de interface técnica.

## 6.2 Sugestão de famílias

### Primária

* **Inter** ou **Manrope** para UI geral

### Secundária de impacto

* **Space Grotesk** ou **Archivo** para títulos, labels de destaque e números-chave

## 6.3 Escala tipográfica

* `display.lg` → 48 / 56 / 700
* `display.md` → 40 / 48 / 700
* `heading.xl` → 32 / 40 / 700
* `heading.lg` → 24 / 32 / 700
* `heading.md` → 20 / 28 / 700
* `heading.sm` → 16 / 24 / 700
* `body.lg` → 16 / 24 / 400
* `body.md` → 14 / 20 / 400
* `body.sm` → 12 / 18 / 400
* `label.md` → 12 / 16 / 600
* `label.sm` → 11 / 14 / 700
* `mono.md` → 13 / 18 / 500

## 6.4 Uso recomendado

* títulos de tela: fortes, curtos, sem subtítulo excessivo;
* labels: caixa alta opcional apenas em badges e pequenos blocos;
* dados técnicos: fonte mono para IP, MAC, IDs, portas, hashes e timestamps.

### Fonte mono sugerida

* **JetBrains Mono** ou **IBM Plex Mono**

---

## 7. Grid e espaçamento

## 7.1 Unidade base

Base de espaçamento: **8 px**

## 7.2 Escala

* `space.1` → 4
* `space.2` → 8
* `space.3` → 12
* `space.4` → 16
* `space.5` → 20
* `space.6` → 24
* `space.8` → 32
* `space.10` → 40
* `space.12` → 48
* `space.16` → 64

## 7.3 Grid

* desktop: grid de 12 colunas
* tablet: 8 colunas
* mobile: 4 colunas
* largura máxima de conteúdo: 1440 px

## 7.4 Regra de composição

Os cards devem parecer **blocos técnicos**, com respiro interno bom, mas pouco “ar decorativo”.

---

## 8. Raios, bordas e sombras

## 8.1 Radius

A linguagem brutalista favorece cantos menos arredondados.

* `radius.none` → 0
* `radius.sm` → 4
* `radius.md` → 8
* `radius.lg` → 12

### Regra

* tabelas, painéis, badges de status: `4` ou `8`
* modais e drawers: `8` ou `12`
* evitar interface “fofa” com arredondamento excessivo

## 8.2 Bordas

Borda é parte importante da linguagem.

* espessura padrão: `1px`
* espessura forte: `2px`
* borda em amarelo apenas para foco, destaque ou bloco estratégico

## 8.3 Sombras

Sombras devem ser discretas.

* usar pouco blur;
* preferir contraste de superfície + borda;
* sensação mais “painel” do que “glassmorphism”.

---

## 9. Iconografia e grafismos

## 9.1 Estilo de ícones

* traço simples;
* geométrico;
* técnico;
* sem ornamentos.

### Biblioteca sugerida

* **Lucide** ou **Phosphor** em variação regular/semi-bold

## 9.2 Ícones principais do produto

* escudo
* radar
* servidor
* alerta triangular
* atividade
* rede
* terminal
* log
* filtro
* relógio
* play / pause de monitoramento

## 9.3 Grafismos auxiliares

Inspirados em:

* engrenagens;
* pás de moinho;
* círculos segmentados;
* grades técnicas;
* linhas de varredu
