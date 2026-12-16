# Regras de Apuração — Sistema de Fiscalização de Obras

Este documento descreve as regras de negócio, de cálculo e de validação aplicadas pelo sistema para apurar os indicadores de fiscalização de obras. O objetivo é permitir que outra pessoa reproduza os resultados sem consultar o código.

**Sumário**

1. [Objetivo e escopo](#1-objetivo-e-escopo)
2. [Conceitos e definições](#2-conceitos-e-definições)
3. [Regras gerais de apuração](#3-regras-gerais-de-apuração)
4. [Regras específicas por indicador](#4-regras-específicas-por-indicador)
5. [Fórmulas e critérios de cálculo](#5-fórmulas-e-critérios-de-cálculo)
6. [Filtros e agrupamentos](#6-filtros-e-agrupamentos)
7. [Tratamento de dados inconsistentes, nulos e duplicados](#7-tratamento-de-dados-inconsistentes-nulos-e-duplicados)
8. [Validação e exceções](#8-validação-e-exceções)
9. [Dependências entre indicadores](#9-dependências-entre-indicadores)
10. [Divergências e pontos que precisam de esclarecimento](#10-divergências-e-pontos-que-precisam-de-esclarecimento)

Anexos: [A — Valores de controle](#anexo-a--valores-de-controle) · [B — Cobertura por aba e módulo](#anexo-b--cobertura-por-aba-e-módulo)

---

## 1. Objetivo e escopo

### 1.1 O que está documentado

- Os indicadores oficiais: **Aderência Física**, **Qualidade** e **Nota Consolidada**, por regional, distribuidora e Grupo, além do **Card de Metas**.
- Os indicadores de **Não Conformidades (NC)**: volume, validade, resolução, vencimento, aging, Pareto, parceiros e responsabilidade por área.
- As regras do **Gerador Automático de Notas**, dos **simuladores**, da **importação de bases** (quando alteram o resultado) e das **conciliações e testes**.

Ficam de fora o layout, a navegação, a exportação e a estrutura técnica sem efeito na apuração.

### 1.2 Fontes e precedência

| Fonte | Uso |
|---|---|
| `public/index.html` | Fonte principal. Os números após `L` (ex.: `L1850`) são linhas deste arquivo. |
| `MAPEAMENTO_COMPLETO_SISTEMA.md` | Apoio. Havendo conflito, prevalece o código, e a diferença está na seção 10. |
| Premissas gravadas na base embarcada (`regras`) | Texto informativo sobre como a planilha foi preparada. **O sistema não as executa.** |

### 1.3 Como ler as regras

| Prefixo | Tipo | Significado |
|---|---|---|
| **RN** | Regra de negócio | Define o que conta, o que não conta e como se classifica. |
| **RC** | Regra de cálculo | Define fórmula, peso, agregação ou arredondamento. |
| **RV** | Regra de validação | Verifica, sinaliza, bloqueia ou corrige dados. |

A numeração identifica a regra e pode ter intervalos. Regras sem marcação foram confirmadas no código. As demais trazem uma destas marcas:

- **[Declarada]**: consta no texto de premissas da base, mas é aplicada antes da importação, fora do sistema.
- **[Pendente de validação]**: não pode ser confirmada pelo código ou depende de decisão da área de negócio.

### 1.4 O que foi verificado

- As fórmulas das seções 4 e 5 foram refeitas em programa independente e comparadas com o sistema: 360 células de indicadores, com diferença máxima de 1,4 × 10⁻¹⁴. Totais de NC, fases, aging, vencidos, severidade e áreas também coincidiram.
- Os 36 autotestes do sistema passaram com a base embarcada.
- Casos-limite (empate de duplicidade, zero defeito, valor fora da faixa, origem desconhecida) foram executados no próprio sistema.
- **Não foram testados com arquivos reais** a importação de planilhas e o Gerador de Notas. Essas regras vêm da leitura do código e do teste isolado de algumas funções.

---

## 2. Conceitos e definições

### 2.1 Termos

| Termo | Definição no sistema |
|---|---|
| **Obra** | Registro identificado pelo PEP. Após a higienização há uma única obra por PEP. |
| **PEP** | Código da obra. Chave de deduplicação e de vínculo com as NC. |
| **SISCO / PROGEO** | Origens das obras. Só SISCO entra na aderência; ambas entram na qualidade. |
| **P1, P2, P3** | Prioridades do defeito. P1 é a mais grave. |
| **Obra sem P1** | Obra marcada como sem defeito P1. É a marca da planilha que vale, não a quantidade (RN-13). |
| **NOTA preenchida** | Indicação de que a obra SISCO tem nota de fiscalização. Condição para entrar na aderência. |
| **Aderência física** | Percentual de 0 a 1 por obra. |
| **Defeito apontado / tratado** | Quantidades por regional usadas na Qualidade. |
| **Passivo (pendentes)** | `máx(0, apontados − tratados)`. |
| **Complementos** | Dados por regional que não vêm das obras: defeitos apontados e tratados, valores da apuração anterior e, para Goiás, os totais do controle próprio. |
| **Controle GO** | Dados prontos de Goiás, usados no lugar do cálculo por obra. |
| **Mês de referência** | Mês (`aaaa-mm`) usado no Card. Na base embarcada, `2026-10`. |
| **NC** | Não conformidade: um defeito do Relatório de Não Conformidades, identificado por `DEFEITO_ID`. |
| **Data de corte NC** | Data usada como "hoje" para aging e vencimento. |
| **Aging** | Idade do defeito em dias. |
| **p.p.** | Ponto percentual. |

### 2.2 Hierarquia oficial

São 7 distribuidoras e 28 regionais. Só elas entram em regionais, distribuidoras e Grupo.

| Distribuidora | Regionais |
|---|---|
| CEA | Metropolitana |
| CEEE-D | Norte, Sul |
| EQTL AL | Leste, Oeste |
| EQTL GO | Anápolis, Centro, Formosa, Iporá, Luziânia, Montes Belos, Morrinhos, Rio Verde, Uruaçu |
| EQTL MA | Centro, Leste, Noroeste, Norte, Sul |
| EQTL PA | Centro, Nordeste, Norte, Oeste, Sul |
| EQTL PI | Floriano, Metropolitana, Parnaíba, Picos |

### 2.3 Parâmetros vigentes na base embarcada

| Parâmetro | Mínimo | Meta | Desafio |
|---|---:|---:|---:|
| Aderência | 85% | 90% | 98% |
| Qualidade | 60% | 70% | 80% |

| Peso | Valor |
|---|---:|
| Qualidade: % de obras sem P1 | 0,60 |
| Qualidade: % de defeitos tratados | 0,40 |
| Consolidada: nota de aderência | 0,50 |
| Consolidada: nota de qualidade | 0,50 |

Esses valores podem ser substituídos pelos da planilha importada (RN-74).

### 2.4 Campos usados por obra

| Campo | Conteúdo | Uso |
|---|---|---|
| `pep` | PEP | Chave única |
| `origem_norm` | SISCO ou PROGEO | Elegibilidade e contagem |
| `dist_norm`, `reg_norm` | Distribuidora e regional normalizadas | Agrupamento |
| `data`, `anomes` | Data de conclusão e seu mês | Desempate, Card mensal e série |
| `qtd_p1`, `sem_p1` | Quantidade de P1 e marca "sem P1" | Qualidade |
| `nota_preenchida` | Sim/Não | Elegibilidade da aderência |
| `aderencia` | 0 a 1, ou vazio | Aderência |
| `aderencia_15_10` | Valor recuperado da base de 15/10 | Modo de sensibilidade |
| `status`, `cliente` | Textos | Filtros |
| `safra`, `programa` | Extraídos do PEP | Filtros e Pareto |

---

## 3. Regras gerais de apuração

### 3.1 Sequência da apuração

1. Ler as obras e normalizar textos, números, datas e nomes de distribuidoras.
2. Deduplicar por PEP e registrar anomalias.
3. Agrupar as obras por distribuidora e regional.
4. Calcular as 28 regionais, usando o controle próprio em Goiás.
5. Consolidar as 7 distribuidoras a partir das regionais.
6. Consolidar o Grupo a partir das distribuidoras.
7. Montar o Card de Metas e a série mensal.

Implementação: `higienizarEAuditarObras` (L2050) e `executarApuracaoJS` (L2153).

### 3.2 Regras de negócio gerais

| ID | Regra |
|---|---|
| **RN-01** | Cada PEP conta uma única vez. |
| **RN-02** | Somente as 28 combinações de distribuidora e regional da seção 2.2 entram nos indicadores. |
| **RN-03** | A aderência usa apenas obras SISCO. A qualidade usa SISCO e PROGEO. |
| **RN-04** | Uma obra é elegível à aderência somente se: origem = SISCO **e** NOTA preenchida = Sim **e** aderência não vazia. |
| **RN-05** | Aderência igual a 0% **conta** na média. Aderência vazia não conta. |
| **RN-06** | Os defeitos da Qualidade vêm dos complementos por regional, não da soma dos defeitos das obras nem do Relatório NC. |
| **RN-07** | Goiás usa o controle próprio, e não as obras da base (seção 4.7). |
| **RN-08** | O filtro de cliente da fiscalização afeta somente as métricas de NC. Não altera os indicadores oficiais. |
| **RN-09** | O sistema apura todas as obras carregadas, sem recorte de período. O período é definido na preparação da planilha (seção 3.4). |

### 3.3 Regras de cálculo gerais

| ID | Regra |
|---|---|
| **RC-01** | As notas de distribuidora e Grupo são recalculadas sobre os percentuais consolidados. **Não** são média das notas das regionais. |
| **RC-02** | Os cálculos usam precisão completa. O arredondamento ocorre só na exibição. |
| **RC-03** | Variação contra a apuração anterior = `(atual − anterior) × 100`, em p.p. Fica vazia se faltar um dos valores. |

### 3.4 Premissas oficiais aplicadas antes da importação

Estas regras constam na base embarcada, mas **o sistema não as executa** ao receber uma base "Obras do indicador" já filtrada. Se a planilha vier com obras que deveriam ter sido excluídas, elas serão contadas.

| ID | Premissa | Situação |
|---|---|---|
| **RN-10a** | Fontes: BASE FISC SISCO e BASE FISC PROGEO da Base Completa de 06/11/2026. | [Declarada] |
| **RN-10b** | SISCO: somente cliente Tático, em todas as grafias, inclusive "TATICO DE PROJETOS". | [Declarada] |
| **RN-10c** | SISCO: status SAP a partir de `LIB//CONC`. Excluem-se ABER, LOG, ATEC, ENER, CANC e obras sem status. | [Declarada] |
| **RN-10d** | SISCO: conclusão entre 01/01/2026 e 31/10/2026. PEP com mais de uma linha usa a mais recente. | [Declarada] |
| **RN-10e** | PROGEO: todas as obras (Empresa de Referência e GSTC), de janeiro a março de 2026. A visita 2 substitui a visita 1. | [Declarada] |
| **RN-10f** | PEP presente em PROGEO e SISCO conta só em SISCO (74 casos). | [Declarada]; a prioridade SISCO também existe no código (RN-60) |
| **RN-10g** | Obra sem P1: no SISCO, P1 = 0. No PROGEO, cruzamento do PEP com P1 válido na base de defeitos. O campo `QtdPrioridade1` não é usado. | [Declarada] |
| **RN-10h** | Obras de incorporação são excluídas: 47 no SISCO (INC/INR) e 112 no PROGEO. | [Declarada] |
| **RN-10i** | SISGB foi removido da apuração. | [Declarada] |
| **RN-10j** | Aderência: somente SISCO, percentual calculado de AIC + AIS por PEP, com NOTA preenchida. Vazio ou zero em 06/11 com valor maior que zero em 15/10 recebe o valor de 15/10. | [Declarada]; a NOTA é exigida também no código |
| **RN-10k** | A NOTA é exigida porque, sem ela, 442 obras do RS (101 com 0%) levariam a distribuidora a cerca de 79%. | [Declarada] |
| **RN-10l** | O campo "Aderencia Fisica" do SISCO é a pontuação (2,0 / 1,6), não o percentual. | [Declarada] |
| **RN-10m** | Defeitos: `DEFEITO_VALIDO` = Sim; `DATA_FISCALIZACAO` de 11/09/2025 a 25/10/2026; `STATUS_DEFEITO` em lista de 11 itens; `IDSTATUSFISCAL` vazio ou em lista de 8 itens; cliente Tático (vazio é preenchido pelo mesmo PEP na BASE FISC SISCO). Contagem por `DEFEITO_ID` distinto, na regional do próprio defeito, sem depender do universo de obras. | [Declarada]. **As listas de 11 e 8 itens não estão enumeradas: [Pendente de validação]** |
| **RN-10n** | Defeito tratado: situação "Corrigido" ou "Justificado". | [Declarada] |
| **RN-10o** | Goiás: dados do controle GO de 21/10/2026. Centro = média simples de Goiânia e Metropolitana. | [Declarada] |

Quantidades declaradas em cada etapa do filtro:

| Origem | Cascata |
|---|---|
| SISCO | 15.086 → cliente Tático 9.823 → sem incorporação 9.776 → status a partir de CONC 9.567 → jan–out 6.768 → com regional 6.768 → sem GO **5.462** |
| PROGEO | 3.412 → menos 112 de incorporação → menos 74 presentes no SISCO → **3.226** |

---

## 4. Regras específicas por indicador

### 4.1 Aderência Física

| ID | Regra |
|---|---|
| **RN-11** | Numerador e denominador usam só obras elegíveis (RN-04). |
| **RC-04** | Regional: média **simples** das aderências das obras elegíveis. |
| **RC-05** | Distribuidora: média das regionais **ponderada pelas obras elegíveis**, equivalente à média de todas as obras. Exceção: Goiás (RN-28). |
| **RC-06** | Grupo: média das 7 distribuidoras ponderada pelas obras elegíveis. |
| **RN-12** | Sem obra elegível, a aderência é vazia. Não é tratada como zero. |

### 4.2 Percentual de obras sem P1

| ID | Regra |
|---|---|
| **RC-07** | `obras sem P1 ÷ total de obras`, com total = SISCO + PROGEO. |
| **RN-13** | Conta a marca `sem_p1` da obra. Se divergir de `qtd_p1 = 0`, o sistema sinaliza, mas usa a marca. |
| **RC-08** | Distribuidora e Grupo: soma dos numeradores ÷ soma dos denominadores. |

### 4.3 Percentual de defeitos tratados

| ID | Regra |
|---|---|
| **RC-09** | `defeitos tratados ÷ defeitos apontados`. Distribuidora e Grupo usam as somas. |
| **RN-14** | **Regional sem defeito apontado: 100% tratado.** |
| **RN-15** | **Distribuidora ou Grupo sem defeito apontado: valor vazio**, o que deixa Qualidade e Consolidada vazias. Ver D-04. |

### 4.4 Qualidade

| ID | Regra |
|---|---|
| **RC-10** | `0,60 × % sem P1 + 0,40 × % defeitos tratados`. |
| **RN-16** | Sem obras (total ≤ 0), a qualidade é vazia, mesmo que existam defeitos. |

### 4.5 Notas

| ID | Regra |
|---|---|
| **RC-11** | Aderência e Qualidade viram nota de 0 a 15 pela régua mínimo/meta/desafio (seção 5.2). |
| **RC-12** | Nota Consolidada = `0,50 × nota de aderência + 0,50 × nota de qualidade`. |
| **RN-17** | Se uma das notas for vazia, a Consolidada é vazia. Não há redistribuição de peso. |

Classificação da nota:

| Faixa | Classificação |
|---|---|
| ≥ 13 | Excelência |
| ≥ 10 e < 13 | Na meta |
| ≥ 5 e < 10 | Atenção |
| < 5 | Crítica |
| Vazia | Sem nota |

### 4.6 Card de Metas

São 35 indicadores de aderência, na ordem oficial: o Grupo, as distribuidoras e as regionais. A CEA aparece só como distribuidora.

| ID | Regra |
|---|---|
| **RC-13** | **Acumulado**: a aderência da unidade (seção 4.1). |
| **RC-14** | **Mês**: média simples das obras elegíveis cujo mês de conclusão é o mês selecionado. Distribuidora: soma das aderências ÷ obras do mês. |
| **RN-18** | **Goiás no mês**: só há valor se o mês selecionado for o mês do controle GO (embarcado: `2026-10`). Nos demais, vazio com 0 obras. |
| **RC-15** | **Grupo no mês**: média das distribuidoras ponderada pelas obras do mês. Distribuidora sem dado não entra no peso. |
| **RC-16** | **Cobertura**: `obras elegíveis ÷ obras SISCO`. |
| **RC-17** | **Δ mês × acumulado**: `(mês − acumulado) × 100`, em p.p. |
| **RN-19** | O **status** usa a aderência **acumulada**: Desafio (≥ desafio), Na Meta (≥ meta), Atenção (≥ mínimo), Abaixo do Mínimo, Sem Dados. |

Valores mensais de Goiás embarcados para out/2026:

| Unidade | Aderência | Obras |
|---|---:|---:|
| Consolidado | 96,14% | 121 |
| Anápolis | 85,88% | 14 |
| Centro | 87,56% | 9 |
| Formosa | — | 0 |
| Iporá | 100% | 4 |
| Luziânia | 95,24% | 7 |
| Montes Belos | 97,94% | 53 |
| Morrinhos | 99,65% | 26 |
| Rio Verde | 99,27% | 8 |
| Uruaçu | — | 0 |

### 4.7 Exceção de Goiás

| ID | Regra |
|---|---|
| **RN-26** | Regional com a marca `override_go` usa do controle: obras SISCO, obras PROGEO, obras sem P1, aderência, obras de aderência e defeitos. |
| **RN-27** | Essa marca é removida quando uma Base Completa importada traz os defeitos da regional. Nesse caso, valem as obras importadas. |
| **RN-28** | A aderência consolidada de GO é a informada pelo controle: **0,9427747896918027**, com **1.286 obras**. Ela **não** é recalculada das regionais. A média ponderada das regionais resultaria em 0,94668. |
| **RN-29** | Se o arquivo importado contém obras de GO, o consolidado fixo é descartado. Se não contém, o valor embarcado só é usado quando o mês de referência é `2026-10`. |
| **RN-30** | Na base embarcada, as obras de GO não existem individualmente. Por isso não aparecem no Explorador, na série mensal, no histograma nem nos Paretos de obras. |

### 4.8 Meta-Solver e gargalo dominante

Calcula quantos defeitos a mais precisam ser tratados para a Qualidade chegar à meta e ao desafio. Fórmulas na seção 5.4.

| ID | Regra |
|---|---|
| **RN-31** | Qualidade vazia ou já no alvo: considera-se **atingido**, com zero defeito adicional. |
| **RN-32** | Sem defeito apontado, ou com peso de defeitos zero: impossível apenas tratando defeitos. |
| **RN-33** | Se nem 100% de tratamento basta, informa todos os pendentes e quantos p.p. faltam em "sem P1". |

Gargalo dominante, na ordem de avaliação:

| Condição | Gargalo |
|---|---|
| Consolidada vazia | Sem Aderência |
| Consolidada < 10, nota de qualidade ≤ nota de aderência e % tratados < % sem P1 | Defeitos tratados |
| Consolidada < 10, nota de qualidade ≤ nota de aderência, demais casos | Obras com P1 |
| Consolidada < 10, nota de qualidade > nota de aderência | Aderência física |
| Consolidada ≥ 13 | Excelência |
| Demais | Na Meta |

Nas comparações de percentuais, valor vazio é tratado como 100%.

### 4.9 Modos de sensibilidade (não oficiais)

| Modo | O que muda |
|---|---|
| **Oficial** | Regra RN-04. |
| **Sem zeros** | Retira obras com aderência exatamente 0%. |
| **Sem fallback 15/10** | Retira obras com valor recuperado da base de 15/10. |

**RN-34.** Afetam só a aderência calculada por obra. Não mudam a Qualidade nem os valores do controle GO.

### 4.10 Volume mensal de obras

| ID | Regra |
|---|---|
| **RC-18** | Para cada mês de conclusão: obras SISCO, obras PROGEO, % sem P1 e aderência média das elegíveis. |
| **RN-35** | Obras sem data são ignoradas. Obras fora da hierarquia **entram** na série, embora não entrem nas regionais. |
| **RN-36** | Origem diferente de PROGEO é somada como SISCO na série. |
| **RN-37** | A série "campo" é um acompanhamento **digitado no código**, sem efeito nas notas: Mar 20, Abr 414, Mai 1.194, Jun 1.349, Jul 2.100, Ago 1.831, Set 1.671, Out 2.431, Nov 2.542 (2026). |

### 4.11 Indicadores de Não Conformidades

#### Classificação por fase

A primeira condição atendida define a fase (`ncFaseDe`, L4871):

| Ordem | Condição | Fase | Grupo |
|---:|---|---|---|
| 1 | `DEFEITO_VALIDO` ≠ Sim, ou status iniciado por "DEFEITO INVALIDO" | Inválido | Inválido |
| 2 | Situação = Justificado | Justificado | Resolvido |
| 3 | Status = CAPITALIZADO, ou situação = Corrigido | Corrigido | Resolvido |
| 4 | Status = JUIZADO | Juizado | Aberto |
| 5 | Status = FISCALIZADORA | Análise da fiscalizadora | Aberto |
| 6 | Status iniciado por CONTESTACAO | Contestação da parceira | Aberto |
| 7 | Demais | Em tratamento | Aberto |

Consequências: `CAPITALIZADO` com situação "Não Corrigido" conta como corrigido. `JUIZADO` com situação "Justificado" conta como justificado.

#### Prioridade, prazo e aging

| ID | Regra |
|---|---|
| **RN-38** | Prazo de tratamento: P1 = 30, P2 = 60, P3 = 90 dias. |
| **RN-39** | A prioridade vem do dicionário de códigos de defeito, não de cada linha (RN-68). |
| **RC-19** | Data-base do aging: cadastro; se ausente, fiscalização. |
| **RC-20** | Aging do aberto: `máx(0, corte − data-base)`. |
| **RC-21** | Aging do resolvido: `máx(0, liberação − data-base)`. Sem liberação ou sem data-base, não é calculado. |
| **RN-40** | Inválidos não têm aging. |
| **RN-41** | **Vencido**: defeito aberto, com data de vencimento informada e **anterior** à data de corte. Vencimento igual ao corte não é vencido. |
| **RC-22** | Faixas de aging: 0–30, 31–60, 61–90, 91–180 e acima de 180 dias. |
| **RN-42** | Corte padrão: a maior data entre cadastro, fiscalização, liberação, contestação, réplica e juizado. Pode ser alterada na tela. |

#### Natureza do defeito

A classificação testa os grupos nesta ordem e fica com o primeiro que atender. Textos são comparados em maiúsculas e sem acento. "Desc." é a descrição; "Rec.", a recomendação; "Cat.", a categoria. Trechos são buscados em qualquer posição do texto (`L4826`).

| Ordem | Natureza | Critério |
|---:|---|---|
| 1 | **Documental** | Desc. ou Rec. contém `AS BUILT`, `CADASTRO`, `DIVERGENCIA`, `JUSTIFICAR DIVERG` |
| 2 | **Obra inacabada** | Desc. **sem** `FERRAMENTA`, e Desc. ou Rec. contém `PARALISAD`, `NAO CONCLUID`, `NAO EXECUTAD`, `NAO INSTALAD`, `SOBRA DE MATERIAL`, `EXCEDENTE`, `DESATIVADO NAO RETIRADO`, `NAO SUBSTITUIDO`, `NAO REALIZADA`, `RECOLHER MATERIAL` |
| 3 | **Segurança / risco elétrico** | Cat. `ATERRAMENTO` ou `PARA-RAIO`; ou Desc. contém `ATERRA`, `CERCA`, `PARA-RAIO`, `PARA RAIO`, `ISOLACAO`, `VAO BAIXO`, `VAO LONGO`, `EDIFICACAO`, `PERIGO GRAVE`, `PLACA DE PERIGO` |
| 4 | **Vegetação / faixa** | Cat. `ACESSO / FAIXA`; ou Desc. ou Rec. contém `ARVORE`, `PODA`, `FAIXA`, `MATO` |
| 5 | **Civil / fundação** | Cat. `BASE`; ou Desc. contém `ENGASTA`, `CONCRET`, `EROSAO`, `CALCADA`, `CAVA`, `BASE ` (com espaço) |
| 6 | **Identificação / sinalização** | Cat. `SINALIZACAO`; ou Desc. contém `PLACA`, `NUMERA`, `ETIQUETA`, `SELO` |
| 7 | **Condutores / conexões** | Desc. **sem** `ESTAI`, `PARAFUSO`, `CRUZETA`, e: Cat. `CONDUTOR`, `CONEXAO` ou `CABO`, ou Desc. contém `AMARRA`, `CONECT`, `RABICHO`, `COXIM`, `TENSION`, `CONDUTOR`, `CABO`, `EMENDA`, `JUMPER` |
| 8 | **Montagem / estrutura** | Cat. `ESTRUTURA`, `POSTE` ou `ISOLADOR/CADEIA`; ou Desc. contém `PARAFUSO`, `ESTAI`, `CRUZETA`, `ARMACAO`, `MANILHA`, `ESTRUTURA`, `POSTE`, `PINO`, `GANCHO` |
| 9 | **Equipamentos / padrão de entrada** | Todos os demais |

#### Responsabilidade por área

Baseada em `IDSTATUSFISCAL` (`L8986`). A tabela está anotada no código como definida pela gestão em 09/12/2026.

| Área | Status fiscal |
|---|---|
| Executora | Contestação Parceira; Tratamento de Defeito(s) |
| Fiscalizadora | Devolvido de Campo; Roteirizado |
| Regional | Contestação Fiscalização; Validação da Justificativa; Validação de Correção |
| Tático | Juizado |
| Capitalização | Capitalização |
| Não mapeado | Vazio ou qualquer outro |

**RN-43.** O escopo padrão é o estoque aberto; pode-se escolher todo o recorte. Aging mediano considera só abertos. Na tabela de parceiros (15 maiores com ao menos 1 defeito na executora), a coluna "Tático/Capitalização" reúne todas as outras áreas, inclusive "Não mapeado". Alerta quando a executora concentra mais de 80%.

#### Cliente da fiscalização

| ID | Regra |
|---|---|
| **RN-44** | O cliente é obtido cruzando a `NOTA` do defeito com a `NOTA PROJ` do Relatório de Fiscalização. |
| **RN-45** | Nota não encontrada, ou encontrada sem cliente: usa o PEP, **somente** se ele tiver um único cliente canônico. |
| **RN-46** | Sem resultado: "(Cliente não informado na fiscalização)" se a nota existe; "(Fiscalização não localizada)" se não existe. |

Agrupamento por grafia (maiúsculas, sem acento):

| Grupo | Clientes |
|---|---|
| Tático | Tático de Projetos (e Fiscalização); Tático de Obras (e Fiscalização); qualquer texto iniciado por "TATICO" |
| Corporativo | Corporativo de Fiscalização; de Ativos; outras grafias iniciadas por CORP, COPR ou CORPORATIVO |
| Outros | Incorporação (de Redes); Comissionamento; BDGD; Auditoria; Encerramento; grafias não previstas (sinalizadas) |
| Não identificado | Vazio, "-" ou "N/A" |

### 4.12 Indicadores de parceiros e fiscalizadoras

| ID | Regra |
|---|---|
| **RC-23** | Densidade do parceiro: `defeitos válidos ÷ PEPs distintos`. Densidade da fiscalizadora: `todos os apontamentos ÷ PEPs distintos`. |
| **RN-47** | Mínimo padrão para o parceiro aparecer na análise: 5 obras (ajustável). |
| **RN-48** | Destaque de maior densidade exige ao menos 30 obras. Destaque de fiscalizadora exige ao menos 50 registros. |
| **RN-49** | Parceiro crítico no gráfico de dispersão: densidade ≥ mediana **e** resolução ≤ mediana. |
| **RN-50** | Fiscalizadora "Calibrar apontamento": ≥ 100 registros e % inválidos > `máx(30%, 1,5 × média)`. |
| **RN-51** | Fiscalizadora "Referência": ≥ 100 registros e % inválidos < `0,5 × média`. |

### 4.13 Gerador Automático de Notas

Estima a nota atual atualizando os defeitos da base mestre com os relatórios NC e de Fiscalização. Depende de uma planilha-mestre com a aba de defeitos; **não funciona com a base embarcada**.

#### Universo e datas

| ID | Regra |
|---|---|
| **RN-52** | Entram defeitos da base mestre com ID e com regional dentro das 28 oficiais. |
| **RN-53** | **Corte**: a primeira data após a palavra "corte" na aba de regras; se não houver, a conclusão mais recente entre os apontados do SISCO. Pode ser alterado. O **ano de apuração** é o ano do corte. |
| **RN-54** | Um defeito **vence** no ano quando: não está "Devolvido de Campo"; a conclusão é ≤ corte; e `conclusão + prazo` (30/60/90 dias; 90 se a prioridade for desconhecida) cai no ano de apuração. Sem conclusão, usa-se `DATA_VENCIMENTO` (legado); sem nenhuma das duas, não vence. |

#### Apontado e tratado

| ID | Regra |
|---|---|
| **RN-55** | **Apontado** = válido **e** cliente Tático **e** vence no ano **e** status SAP diferente de "não". Status desconhecido é **aceito**. |
| **RN-56** | **Tratado** = apontado **e** situação "Corrigido" ou "Justificado". |
| **RN-57** | O status SAP atende quando o texto tem ao menos duas partes separadas por `/` e a última não é ABER, LOG, ATEC, ENER nem CANC. Exemplos: `LIB//CONC` atende; `LIB-CONC`, `CONC` e `LIB/ENER` não atendem. Ver D-06. |

#### Atualização com os relatórios

- Somente linhas SISCO encontradas por `DEFEITO_ID` na NC são atualizadas (validade, situação, status fiscal e prioridade).
- PROGEO, legado, base complementar de GO e SISCO não encontrado mantêm as marcas originais.
- Conclusão ausente é preenchida com a primeira conclusão do PEP igual ou posterior à data de fiscalização.
- Um status SAP que não atendia pode passar a atender. O contrário nunca ocorre.
- **Defeito novo** entra se: ID maior que o maior da base mestre; válido; Relatório de Fiscalização disponível; regional presente no universo; cliente do grupo Tático; e atende ao vencimento. Prioridade não informada é tratada como P3.
- **Obras sem P1** por regional:
  - **+1** se a obra tinha P1, a base mestre registrava P1 válido, a quantidade da obra não supera esse registro e hoje não há P1 válido.
  - **−1** se a obra estava sem P1, a base mestre não registrava P1 válido e hoje há.
  - Obras de fora do SISCO são ignoradas.
- Tratados nunca superam apontados. O número de obras e a aderência **não mudam**. O cálculo final usa o mesmo motor oficial.

#### Prévia, aplicação e histórico

- O resultado é **prévia** quando o corte da NC é anterior, por mais de 2 dias, à data de fiscalização mais recente da base mestre.
- O Relatório de Fiscalização não é usado se a última conclusão for anterior a essa mesma data por mais de 7 dias.
- Prévia não entra automaticamente no histórico, que guarda até 120 pontos, preserva o primeiro e só registra resultado diferente.
- "Aplicar" substitui defeitos e obras sem P1 em todo o sistema. É reversível, e a base salva mantém sempre os valores oficiais.
- Motivos de **saída** informados: invalidado, devolvido de campo, vencimento, status. De **entrada**: validado, retorno de campo, vencimento, status.

### 4.14 Simulador Automático

| ID | Regra |
|---|---|
| **RC-24** | Alavancas: tratar defeitos (até os pendentes), eliminar P1 (até as obras com P1) e corrigir obras para 100% de aderência (até as elegíveis abaixo de 100%). |
| **RC-25** | A correção de aderência começa pelas **piores** obras. |
| **RN-58** | Planos: atingir a meta; atingir o desafio; meta só com defeitos; zerar. Se os defeitos não bastam, o plano trata todos e calcula as obras sem P1 necessárias. |
| **RN-59** | Regional sem obras individuais (Goiás) é **inviável** na aderência quando está abaixo do alvo. Na base embarcada: Anápolis e Luziânia. |
| **RC-26** | Retorno por esforço: para cada regional, isoladamente, simula tratar `mín(100, pendentes)` defeitos. Ordena pelo ganho da nota do Grupo por defeito, depois pelo ganho da regional. Mostra 10. |

Usa sempre o modo oficial de aderência, parte dos valores do Gerador quando estes estão aplicados e recomeça do zero a cada importação.

### 4.15 Simulador What-if

| ID | Regra |
|---|---|
| **RC-27** | Os deltas são somados em p.p. a % sem P1, % tratados e aderência, limitados a 0–100%. Quantidades de obras e defeitos são arredondadas para inteiro antes do cálculo. |
| **RC-28** | Escopo Grupo, distribuidora ou regional. O consolidado de GO recebe o delta inteiro no escopo Grupo ou GO; simulando só uma regional de GO, recebe `delta × obras da regional ÷ obras do consolidado`. |
| **RV-01** | Exige mínimo < meta < desafio. Os pesos são complementares (somam 100%). |
| **RC-29** | Guarda até 3 cenários; ao salvar o quarto, o mais antigo sai. |

Cenários prontos:

| Cenário | Alteração |
|---|---|
| Pará | +40 p.p. em defeitos tratados |
| Piauí | +30 p.p. em defeitos, +10 p.p. em sem P1, +3,2 p.p. em aderência |
| Grupo | +19 p.p. em defeitos tratados |
| Zeros | +1,6 p.p. em aderência |

---

## 5. Fórmulas e critérios de cálculo

### 5.1 Percentuais

```text
% sem P1            = obras sem P1 / (obras SISCO + obras PROGEO)
% defeitos tratados = defeitos tratados / defeitos apontados
                      apontados = 0 → regional: 1 ; distribuidora e Grupo: vazio
Qualidade           = 0,60 × % sem P1 + 0,40 × % defeitos tratados

Aderência regional      = Σ aderência das obras elegíveis / nº de obras elegíveis
Aderência distribuidora = Σ (aderência_r × elegíveis_r) / Σ elegíveis_r       (GO: valor do controle)
Aderência Grupo         = Σ (aderência_d × elegíveis_d) / Σ elegíveis_d
```

### 5.2 Nota (`calcularNota`, L1850)

```text
v vazio               → nota vazia
v < mínimo            → 0
mínimo ≤ v < meta     → 1 + 9 × (v − mínimo) / (meta − mínimo)
meta ≤ v < desafio    → 10 + 5 × (v − meta) / (desafio − meta)
v ≥ desafio           → 15
```

Há um degrau no mínimo: imediatamente abaixo a nota é 0; exatamente no mínimo, é 1.

| | Aderência | Qualidade | Nota |
|---|---:|---:|---:|
| Abaixo do mínimo | 84,99% | 59,99% | 0 |
| Mínimo | 85% | 60% | 1 |
| Meio do caminho até a meta | 87,5% | 65% | 5,5 |
| Meta | 90% | 70% | 10 |
| Meio do caminho até o desafio | 94% | 75% | 12,5 |
| Desafio | 98% | 80% | 15 |

### 5.3 Nota consolidada

```text
Consolidada = 0,50 × nota de aderência + 0,50 × nota de qualidade
              (vazia se qualquer uma for vazia)
```

**Exemplo completo — Grupo, base embarcada**

```text
% sem P1     = 8.204 / 10.307                      = 79,596%
% tratados   = 12.932 / 34.978                     = 36,972%
Qualidade    = 0,60 × 79,596% + 0,40 × 36,972%     = 62,547%
Nota Qual.   = 1 + 9 × (0,62547 − 0,60) / 0,10     = 3,29
Aderência    = 90,984% em 6.037 obras
Nota Ader.   = 10 + 5 × (0,90984 − 0,90) / 0,08    = 10,61
Consolidada  = 0,50 × 10,615 + 0,50 × 3,292        = 6,95
```

### 5.4 Meta-Solver (`calcularMetaSolver`, L1870)

```text
% tratado necessário = (alvo − 0,60 × % sem P1) / 0,40

se ≤ 1:
  defeitos adicionais = máx(0, teto(% necessário × apontados − 1e-9) − tratados)

se > 1 (tolerância 1e-12):
  defeitos adicionais = todos os pendentes
  qualidade máxima    = 0,60 × % sem P1 + 0,40
  falta em sem P1     = (alvo − qualidade máxima) / 0,60 × 100   (p.p.)

Falta em aderência   = máx(0, alvo − aderência) × 100            (p.p.)
```

### 5.5 Simulador Automático

```text
Ganho da obra           = máx(0, 1 − aderência)
Aderência com n obras   = (Σ aderências + Σ ganhos das n piores) / N
Obras necessárias       = menor n em que Σ ganhos ≥ alvo × N − Σ aderências  (tolerância 1e-12)
Obras sem P1 adicionais = teto((alvo − qualidade máxima) / 0,60 × total de obras − 1e-9)
```

### 5.6 Indicadores de NC

"Válidos" são os registros cuja fase não é Inválido.

| Indicador | Fórmula |
|---|---|
| Taxa de resolução | (corrigidos + justificados) ÷ válidos |
| Taxa de invalidação | inválidos ÷ total |
| Taxa de contestação | (contestação da parceira + análise da fiscalizadora) ÷ válidos |
| % vencidos | vencidos ÷ abertos |
| Densidade | válidos ÷ PEPs distintos |
| Apontamentos por obra | total ÷ PEPs distintos |
| Aging médio | média do aging dos abertos |
| Severidade | 5 × P1 + 3 × P2 + 1 × P3 (não informada = 0); pesos ajustáveis |
| Mediana e P90 | interpolação linear, posição `(n − 1) × p` |

**RN-61.** A severidade soma também os inválidos presentes no recorte. Com o filtro padrão (somente válidos), eles não aparecem.

### 5.7 Pareto e curva ABC

| ID | Regra |
|---|---|
| **RC-30** | Métricas: quantidade, severidade, abertos, P1 e vencidos. Só entram itens com valor > 0, em ordem decrescente; empate por nome. |
| **RC-31** | Classe pelo acumulado **antes** do item: < 80% → A; < 95% → B; demais → C. Assim, o item que cruza os 80% ainda é A. |
| **RC-32** | Exibição: 15 itens no gráfico por padrão e até 500 na tabela. Não altera a classificação. |

### 5.8 Evolução mensal de NC

- Entradas usam o mês de cadastro ou, se ausente, o de fiscalização. Meses anteriores a 2026 são agrupados em "Anteriores".
- O mês da resolução é o da liberação; se ausente, o da fiscalização; depois, o do cadastro.
- Estoque = acumulado de entradas menos acumulado de resoluções.

### 5.9 Conciliação NC × indicador

```text
Desvio = (quantidade na NC − quantidade no indicador) / quantidade no indicador
|desvio| ≤ 10% → Aderente ; ≤ 30% → Atenção ; acima → Divergente ; indicador = 0 → Sem base
```

**RN-62.** Considera NC válidas, com regional oficial e fiscalização entre **11/09/2025** (fixo no código) e a data escolhida (padrão 25/10/2026). O cliente padrão é "Todos"; existe a opção "Somente Tático". A conciliação **não altera** o indicador.

---

## 6. Filtros e agrupamentos

### 6.1 Escopo dos filtros

| Filtro | Afeta | Não afeta |
|---|---|---|
| Distribuidora (global) | Visões por distribuidora, regionais, obras e NC | Os valores calculados; alguns KPIs do Grupo na aba Qualidade (passivo, concentração do PA) e o gráfico por distribuidora |
| Cliente da fiscalização (global) | NC, Panorama e Scorecard | Indicadores oficiais |
| Sensibilidade | Aderência por obra, histograma e What-if | Qualidade, controle GO, Simulador Automático, Explorador e Paretos de obras |
| Mês do Card | Colunas mensais do Card | Acumulados e notas |
| Data de corte NC | Aging e vencimento | Fase e validade |

### 6.2 Executivo

- KPIs coloridos: % sem P1, verde ≥ 80% e âmbar ≥ 70%; % tratados, ≥ 60% e ≥ 45%; aderência e qualidade, pela meta e pelo mínimo.
- Histograma de aderência das obras elegíveis: 0%; > 0 a < 50; 50 a < 85; 85 a < 90; 90 a < 98; 98 a < 100; ≥ 100%. Respeita distribuidora e sensibilidade.
- O gráfico de dispersão só mostra regionais com aderência **e** qualidade.
- Ranking: 5 melhores e 5 piores regionais com nota.
- Comparativo com a apuração anterior: variação menor que 0,005 p.p. é mostrada como zero.

### 6.3 Regionais e Qualidade

- **Regionais**: filtros por distribuidora, faixa de nota, fonte, gargalo e texto. Os KPIs somam o recorte; unidades sem nota ficam por último na ordenação.
- **Pareto de obras com P1**: por programa, safra, status, cliente ou origem. Usa as obras individuais, portanto sem Goiás na base embarcada. Ordenado pelo total de obras com P1.

### 6.4 Programa e safra

Extraídos do PEP (`L1805`): `2 letras + 2 dígitos (safra) + 5 dígitos + 2 ou 3 letras (programa)`.
Fora do padrão, o programa é "OUTROS"; a safra vem dos dois dígitos após as letras iniciais ou fica "N/I".

### 6.5 Explorador de Obras

Os filtros são combinados por "E": origem, distribuidora, regional, mês, programa, safra, status, cliente, P1, nota, faixa de aderência, texto e auditoria.

| Filtro de auditoria | Critério |
|---|---|
| Nota sem aderência | SISCO, nota preenchida, aderência vazia |
| Aderência zero | SISCO, nota preenchida, aderência = 0 |
| Fallback 15/10 | SISCO, nota preenchida, valor recuperado |
| CEEE-D no mês | CEEE-D, mês de referência, sem nota |
| SISCO sem nota | SISCO, nota não preenchida |
| Elegível | RN-04 |
| P1 divergente da NC | SISCO com PEP na NC e existência de P1 diferente entre as bases |
| Com NC aberta | PEP com ao menos uma NC aberta |

Filtro P1: sem P1, com P1 ou com 3 ou mais. Os KPIs são recalculados no recorte, sempre pela regra oficial.

### 6.6 Módulo NC

- Filtros: distribuidora, regional, validade, prioridade, natureza, categoria, fase (ou resolvidos/abertos), fiscalizadora, cliente, parceiro e período.
- **RN-63.** Validade padrão: **somente válidos**. Indicadores que exigem o total, como a taxa de invalidação, ignoram este filtro.
- **RN-64.** O período usa o mês de cadastro ou, se ausente, de fiscalização. Com filtro de mês ativo, registros sem data são excluídos.
- O mapa de calor não mostra distribuidora não mapeada.
- Aba SLA: conformidade dos prazos calculada sobre toda a base; tempos de ciclo só com intervalos ≥ 0.
- Explorador de Defeitos: acrescenta tipo, prazo, aging (só abertos), status fiscal, vínculo com obra, texto e auditoria. Os filtros de auditoria ignoram a validade.

### 6.7 Limites do Scorecard (`scClass`, L6401)

| Métrica | Verde | Azul | Âmbar | Vermelho |
|---|---:|---:|---:|---:|
| Nota | ≥ 13 | ≥ 10 | ≥ 5 | < 5 |
| Aderência e Qualidade | ≥ desafio | ≥ meta | ≥ mínimo | < mínimo |
| % sem P1 | ≥ 90% | ≥ 80% | ≥ 70% | < 70% |
| % defeitos tratados | ≥ 80% | ≥ 60% | ≥ 40% | < 40% |
| Taxa de resolução | ≥ 50% | ≥ 30% | ≥ 15% | < 15% |
| % vencidos | ≤ 10% | ≤ 25% | ≤ 50% | > 50% |
| % contestação | ≤ 20% | ≤ 40% | ≤ 60% | > 60% |
| Aging médio (dias) | ≤ 30 | ≤ 60 | ≤ 90 | > 90 |
| % inválidos | ≤ 10% | ≤ 20% | ≤ 30% | > 30% |

As NC do Scorecard usam a base completa, limitada apenas pelo cliente global. No Panorama, os limites são outros: resolvidos ≥ 50% e ≥ 30%; vencidos ≤ 25% e ≤ 50%.

### 6.8 Alertas automáticos (`gerarInsights`, L6476)

| Condição | Gravidade |
|---|---|
| Nota da unidade < 10 | Atenção; crítica se < 5 |
| Qualidade abaixo da meta | Atenção |
| Distribuidoras abaixo de 10 | Atenção; crítica se alguma < 5 |
| Distribuidora com maior passivo | Informativo |
| Contestação > 50% dos válidos | Crítica |
| Vencidos | Crítica > 50%; atenção > 25%; senão, informativo |
| P1 de Segurança em aberto | Crítica |
| Quantidade de tipos na classe A e tipo líder | Informativo |
| Fiscalizadora com ≥ 200 registros e invalidação > 1,3 × média | Atenção |
| Parceiro mais denso com ≥ 30 obras | Atenção |
| Comparativo Tático × Corporativo | Informativo |
| Divergência de P1 entre indicador e NC | Informativo |

São exibidos no máximo 9, dos mais graves aos menos graves.

### 6.9 Relatório Executivo e Raio-X

- Usam os mesmos valores do motor, inclusive a sensibilidade ativa, com aviso.
- Plano de ação: unidades sem nota ou com nota < 10, da pior para a melhor.
- Funil: apontados, inválidos e válidos sobre o total; demais etapas sobre os válidos.
- Até 5 ações sugeridas, conforme: defeitos a tratar para a meta, contestação > 50%, P1 abertos, 3 principais defeitos e aderência abaixo da meta.

---

## 7. Tratamento de dados inconsistentes, nulos e duplicados

### 7.1 Conversões

| Dado | Regra |
|---|---|
| **Texto** | Para comparar: sem espaços extras, sem acento, em maiúsculas. |
| **Sim/Não** | Sim: `SIM`, `S`, `TRUE`, `1`, `YES`, `X` ou verdadeiro. Qualquer outro valor é Não. |
| **Número** | Vazio, `-`, `—`, `n/a` e `null` viram vazio. `%` divide por 100. Aceita separador brasileiro e americano. `1.234` (só ponto) é lido como 1,234. |
| **Aderência em 0–100** | **Texto** maior que 1 e até 100 é dividido por 100 (`"92"` → 0,92). **Célula numérica não é convertida** (`92` permanece 92). Ver D-07. |
| **Inteiro** | Vazio vira 0; decimais são arredondados. |
| **Data** | Aceita data do Excel, número serial entre 20.000 e 80.000, `dd/mm/aaaa`, `dd-mm-aaaa` e `aaaa-mm-dd`. Outros formatos viram vazio. |

### 7.2 Nomes de distribuidoras

| Nome oficial | Variações aceitas |
|---|---|
| CEA | EQTL AP, EQUATORIAL AP, EQUATORIAL AMAPA, AMAPA, CEA EQTL |
| CEEE-D | CEEE, CEEED, CEEE-D EQTL, EQTL RS, RS, EQUATORIAL RS, EQUATORIAL R. G. DO SUL, EQUATORIAL RIO GRANDE DO SUL |
| EQTL AL | AL, ALAGOAS, EQUATORIAL AL, EQUATORIAL ALAGOAS |
| EQTL GO | GO, GOIAS, EQUATORIAL GO, EQUATORIAL GOIAS |
| EQTL MA | MA, MARANHAO, EQUATORIAL MA, EQUATORIAL MARANHAO |
| EQTL PA | PA, PARA, EQUATORIAL PA, EQUATORIAL PARA |
| EQTL PI | PI, PIAUI, EQUATORIAL PI, EQUATORIAL PIAUI |
| GRUPO EQUATORIAL | EQTL ENERGIA, GRUPO |

Outro nome é mantido como veio e fica fora da hierarquia.

Nas regionais da **NC**, o sufixo de UF (`-MA`, `-PA`, `-PI`, `-AL`, `-GO`, `-AP`, `-RS`) é removido, e em Goiás "GOIANIA" e "METROPOLITANA" viram "CENTRO".

### 7.3 Duplicidades

| ID | Regra |
|---|---|
| **RN-60** | **PEP de obra**: SISCO prevalece sobre as demais origens. Na mesma origem, prevalece a data mais recente. Persistindo o empate, fica a **primeira** linha lida. |
| **RN-65** | **`DEFEITO_ID` na NC**: prevalece a **última** linha. |
| **RN-66** | **`NOTA PROJ` na Fiscalização**: prevalece a conclusão mais recente; no empate, a última linha. |
| **RN-67** | **Status SAP por PEP na Fiscalização**: o da inserção mais recente (na falta, da conclusão); no empate, a última linha. |
| **RN-68** | **Código de defeito na NC**: descrição, categoria, prioridade e recomendação vêm da **primeira** ocorrência do código e valem para todas as suas linhas. |

### 7.4 Dados ausentes na importação de obras

| Situação | Tratamento |
|---|---|
| Sem PEP | Linha descartada |
| Sem origem | SISCO |
| Sem quantidade de P1 | 0 |
| Sem a marca "Sem P1" | Deduzida: sem P1 se quantidade = 0 |
| Existe a coluna "Conta como obra fiscalizada" | Só entram linhas "Sim" |
| Coluna NOTA com valor numérico (ex.: `1,8`) | Tratada como nota **não** preenchida |
| Regional sem obras | Contagens zero e indicadores vazios |

### 7.5 Dados inválidos que continuam no cálculo

Parte das anomalias da seção 8.1 descreve correções já feitas: PEP duplicado, escala, nome de distribuidora, espaços e tratados maiores que apontados. As demais **apenas sinalizam**, e o dado continua no cálculo:

- Aderência fora de 0–100% continua na média.
- Divergência entre "Sem P1" e quantidade de P1 não é corrigida.
- Obra de origem desconhecida não soma no total, mas sua marca "sem P1" soma no numerador (D-08).
- Tratados maiores que apontados podem gerar percentual acima de 100%. Há limitação apenas na importação dos defeitos por regional (com apontados > 0), no Gerador e nas simulações.

---

## 8. Validação e exceções

### 8.1 Anomalias das obras

| Código | Gravidade | Condição |
|---|---|---|
| `ADERENCIA_FORA_FAIXA` | Crítico | Aderência < 0 ou > 1 |
| `REGIONAL_FORA_HIERARQUIA` | Crítico | Fora das 28 regionais |
| `DEFEITOS_TRAT_MAIOR_APONT` | Crítico | Na importação: tratados > apontados (com apontados > 0). Tratados é limitado a apontados |
| `PEP_DUPLICADO` | Alerta | PEP repetido, já deduplicado |
| `INCONSISTENCIA_P1` | Alerta | "Sem P1" diverge de quantidade = 0 |
| `SISCO_NOTA_SEM_ADERENCIA` | Alerta | Nota preenchida e aderência vazia |
| `CEEE_D_MES_SEM_NOTA` | Alerta | CEEE-D no mês de referência, sem nota |
| `SISCO_SEM_NOTA_TOTAL` | Informativo | SISCO sem nota |
| `ADERENCIA_ZERO` | Informativo | Elegível com 0% |
| `FALLBACK_15_10` | Informativo | Valor recuperado de 15/10 |
| `WHITESPACE_CLIENTE` | Informativo | Espaços extras no cliente |
| `ESCALA_0_100_CONVERTIDA` | Informativo | Escala convertida |
| `ALIAS_DISTRIBUIDORA` | Informativo | Nome normalizado |

### 8.2 Verificações da base NC

| Verificação | O que confere |
|---|---|
| `DEFEITO_ID_UNICO`, `ID_DUPLICADO_NA_CARGA`, `LINHA_SEM_ID` | Unicidade e presença do ID |
| `VALIDO_X_STATUS` | Validade coerente com o status |
| `RESOLVIDO_X_CAPITALIZADO` | Situação resolvida coerente com capitalização |
| `SLA_DIVERGENTE` | Vencimento coerente com o prazo da prioridade |
| `EMPRESA_NAO_MAPEADA`, `REGIONAL_AUSENTE`, `REGIONAL_FORA_HIERARQUIA` | Mapeamento organizacional |
| `NORMALIZ_SUFIXO_UF`, `NORMALIZ_GO_CENTRO` | Ajustes aplicados em regionais |
| `PEP_AUSENTE`, `PEP_UF_DIVERGENTE` | PEP e UF coerentes com a empresa |
| `CADASTRO_LEGADO` | Cadastro anterior a 2026 |
| `PARCEIRO_AUSENTE`, `FISCALIZADORA_AUSENTE` | Preenchimento |

**Consistência de P1** (`L6628`): entre as obras SISCO cujo PEP está na NC, há divergência quando a existência de P1 válido na NC difere de quantidade de P1 > 0 na obra.

### 8.3 Regras de importação que afetam o resultado

| ID | Regra |
|---|---|
| **RV-02** | Obras exigem PEP, distribuidora e regional. O cabeçalho deve estar nas 15 primeiras linhas. `.xls` é rejeitado. |
| **RV-03** | NC exige: `DEFEITO_ID`, `CODIGO`, `TB_DFM_DESCRICAO`, `PRI_DESCRICAO`, `EMPRESA`, `REGIONAL`, `PEP`, `DEFEITO_VALIDO`, `STATUS_DEFEITO`, `SITUACAO_CORRECAO`, `DATA_CADASTRO`. |
| **RV-04** | A ordem de processamento é: Indicador → Apuração anterior → NC → Fiscalização. A Fiscalização exige NC carregada. |
| **RN-69** | O mês de referência é o mais recente encontrado; na falta, `2026-10`. |
| **RN-70** | Data da obra: coluna de conclusão; na falta, entrega; na falta, outra coluna de data. Regional: prioridade para "Regional (Apuração)". |
| **RN-71** | **Base completa** parte dos complementos embarcados e substitui só o que o arquivo traz. Ver D-05. |
| **RN-72** | **Base parcial** (menos distribuidoras que a atual) substitui apenas as presentes. O Grupo pode então combinar meses diferentes. |
| **RN-73** | Importar um indicador descarta a apuração anterior importada antes. A base anterior altera somente as colunas "anterior" e as variações. |
| **RN-74** | Faixas são aceitas se 0 < valor ≤ 1 e mínimo < meta < desafio; pesos, se no formato `NN%/NN%` com soma 100. Caso contrário, usam-se os embarcados (base completa) ou os atuais (parcial). |
| **RN-75** | Na Base Completa, apontados e tratados são contados pelas linhas "Sim" das colunas "CONTA COMO DEFEITOS APONTADOS" e "CONTA COMO DEFEITOS TRATADOS". A aba de conferência só é usada para defeitos se essas marcas faltarem. |
| **RN-76** | A base complementar fora do SISCO acrescenta obras como PROGEO, sem nota e com P1 igual a 0 ou 1, e soma seus defeitos. Sem a coluna "Obra sem P1", a obra conta como sem P1. |
| **RN-77** | Bases salvas no navegador são reaplicadas ao abrir. Os números exibidos podem não ser os embarcados. |
| **RV-05** | A importação avisa quando a apuração anterior é idêntica à atual (ao menos 5 valores comparáveis, diferença < 1e-7). |

### 8.4 Testes de reconciliação

- O sistema tem 36 autotestes: 22 do motor e 14 de NC.
- Na base embarcada, o resultado é comparado ao gabarito oficial em 596 células, com tolerância 1e-10.
- Em base importada, a comparação ocorre com a aba de conferência, se existir, com tolerância relativa 1e-9.

---

## 9. Dependências entre indicadores

```mermaid
flowchart LR
  O[Obras SISCO] --> SP[% sem P1]
  P[Obras PROGEO] --> SP
  O -->|NOTA e aderência preenchidas| AD[Aderência]
  D[Defeitos por regional] --> DT[% defeitos tratados]
  G[Controle GO] --> SP
  G --> AD
  G --> DT
  SP -->|60%| Q[Qualidade]
  DT -->|40%| Q
  AD --> NA[Nota de aderência]
  Q --> NQ[Nota de qualidade]
  NA -->|50%| NC[Nota consolidada]
  NQ -->|50%| NC
  AD --> C[Card de Metas]
  NC --> MS[Meta-Solver, alertas, simuladores e relatório]
  R[Relatório NC] -.->|Gerador, se aplicado| D
  R -.->|Gerador, se aplicado| SP
  F[Relatório de Fiscalização] -.-> R
```

| Se mudar | Muda também | Não muda |
|---|---|---|
| Aderência de uma obra elegível | Aderência, notas e Card | Qualidade |
| NOTA preenchida | Aderência e cobertura | Qualidade |
| Marca "sem P1" | Qualidade e Consolidada | Aderência |
| Defeitos dos complementos | Qualidade e Consolidada | Aderência e Card |
| Relatório NC | Indicadores de NC | Notas oficiais, salvo se o Gerador for aplicado |
| Relatório de Fiscalização | Cliente das NC e Gerador | Notas oficiais |
| Data de corte NC | Aging, vencidos, alertas, Scorecard e a condição de prévia do Gerador | Notas oficiais |
| Apuração anterior | Variações | Valores atuais |

---

## 10. Divergências e pontos que precisam de esclarecimento

### 10.1 Pontos que podem alterar resultados

| ID | Ponto | Comportamento atual | O que precisa ser definido |
|---|---|---|---|
| **D-01** | Duas regras para defeitos | A apuração oficial de out/2026 declara janela de fiscalização (11/09/2025 a 25/10/2026) e listas de status. O Gerador usa vencimento no ano, conclusão até o corte e status SAP. | Qual regra vale nas próximas apurações? |
| **D-02** | Listas de status não enumeradas | As listas de "11 itens" e "8 itens" só são citadas. | Obter as listas oficiais. Sem elas, os defeitos oficiais não podem ser refeitos a partir da NC. |
| **D-03** | Consolidado de Goiás | Valor do controle: 94,28%. Média ponderada das regionais: 94,67%. | Confirmar que o valor do controle prevalece. |
| **D-04** | Zero defeito apontado | Regional recebe 100%; distribuidora e Grupo ficam sem nota. O Meta-Solver informa "atingido", e o gargalo aparece como "Sem Aderência", embora falte a Qualidade. | A distribuidora também deve receber 100%? |
| **D-05** | Defeitos antigos mantidos | Se a base completa não traz defeitos de uma regional, permanecem os embarcados de out/2026, sem aviso específico. O mesmo ocorre com a apuração anterior. | Deve bloquear, avisar ou zerar? |
| **D-06** | Separador do status SAP | O Gerador exige `/` (`LIB//CONC`). Na base embarcada o status aparece como `CONC-LIB`, e a consulta SQL de fiscalização do projeto também une as partes com `-`, com o status de usuário **antes** do de sistema. Nesse formato, separador e ordem diferem do esperado, e o status seria recusado. | Confirmar o formato do relatório real. |
| **D-07** | Aderência numérica em 0–100 | `92` como número entra como 9.200%, é sinalizado como crítico, mas fica na média. | Deve converter ou bloquear? |
| **D-08** | Origem desconhecida | Fora do total de obras, mas dentro do numerador de "sem P1". | Deve ser excluída dos dois? |
| **D-09** | Premissas não executadas | Cliente, status, período e incorporação não são filtrados em bases já prontas (seção 3.4). | O sistema deve conferir essas premissas? |
| **D-10** | Gerador aplicado e mês do Card | Ao trocar o mês do Card, o motor é reexecutado **sem** o ajuste de obras sem P1 do Gerador (`recalcularCardMes`, L3352). O Card não muda por isso, mas telas e relatório abertos depois podem usar o valor sem ajuste até o próximo recálculo completo. Observado por leitura do código. | Corrigir ou aceitar? |
| **D-11** | Simulador What-if | Não considera o ajuste de obras sem P1 do Gerador. Faixa ou peso igual a 0 volta ao valor padrão. | Confirmar se é o esperado. |
| **D-12** | Base parcial | O Grupo pode misturar distribuidoras de meses diferentes. | Definir se é aceitável para divulgação. |

### 10.2 Diferenças em relação ao mapeamento

| ID | Mapeamento | Código |
|---|---|---|
| **D-13** | Classe A "até 80% acumulados". | Usa o acumulado antes do item; o que cruza os 80% também é A. |
| **D-14** | NC anterior ao **corte** da base mestre gera prévia. | Compara com a **data de fiscalização mais recente** da base mestre, com folga de 2 dias. |
| **D-15** | Duplicidade de PEP: SISCO e data mais recente. | Igual, mas não menciona que, no empate, fica a primeira linha. |
| **D-16** | Aderência mensal de GO informada para "alguns meses". | Suporta **um único mês**. |
| **D-17** | Cita testes NC-01 a NC-11. | Existem NC-01 a NC-14. |
| **D-18** | Oito grupos de natureza e um fallback. | Coincide: 9 no total. Registrado só como esclarecimento. |

### 10.3 Textos e comportamentos que podem confundir

| ID | Ponto |
|---|---|
| **D-19** | Clicar no KPI "Obras sem defeito P1" abre a lista de obras **com** P1 (`L2914`). |
| **D-20** | Alguns textos citam "70%", "90%", "10,00" e "Out/26" de forma fixa, mesmo que as faixas ou o mês mudem. Os cálculos usam as faixas ativas. |
| **D-21** | A data inicial da conciliação (11/09/2025) é fixa, e o cliente padrão é "Todos", embora a regra oficial use só Tático. |
| **D-22** | Os Paretos de obras e o Explorador não seguem a sensibilidade escolhida. |
| **D-23** | Na NC, a validade do painel vem da fase, e o vínculo por PEP usa `DEFEITO_VALIDO`. Na base embarcada não há diferença, mas pode haver em outra. |
| **D-24** | Há funções antigas de importação no código (`L4157–4434`) que não são mais acionadas. Suas regras não valem. |
| **D-25** | O projeto contém consultas SQL de origem dos relatórios. Elas não são executadas pelo sistema e estão fora deste documento. |

---

## Anexo A — Valores de controle

Use estes valores para conferir uma reimplementação. Referem-se à **base embarcada**: out/2026, data-base 19/11/2026, modo oficial, sem bases importadas nem Gerador aplicado.

### A.1 Indicadores oficiais

| Unidade | Obras | Sem P1 | Apontados | Tratados | Qualidade | Aderência | Elegíveis | Nota Ader. | Nota Qual. | Consolidada |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Grupo** | 10.307 | 8.204 | 34.978 | 12.932 | 62,55% | 90,98% | 6.037 | 10,61 | 3,29 | **6,95** |
| CEA | 331 | 178 | 3.047 | 1.144 | 47,28% | 91,72% | 133 | 11,07 | 0,00 | 5,54 |
| CEEE-D | 1.245 | 981 | 3.458 | 1.994 | 70,34% | 90,88% | 283 | 10,55 | 10,17 | 10,36 |
| EQTL AL | 463 | 351 | 2.531 | 1.279 | 65,70% | 93,11% | 316 | 11,94 | 6,13 | 9,04 |
| EQTL GO | 1.619 | 1.361 | 2.424 | 1.165 | 69,66% | 94,28% | 1.286 | 12,67 | 9,70 | 11,19 |
| EQTL MA | 3.620 | 3.271 | 4.442 | 3.403 | 84,86% | 91,73% | 2.352 | 11,08 | 15,00 | 13,04 |
| EQTL PA | 1.565 | 1.093 | 14.383 | 1.998 | 47,46% | 86,94% | 910 | 4,49 | 0,00 | 2,25 |
| EQTL PI | 1.464 | 969 | 4.693 | 1.949 | 56,33% | 86,96% | 757 | 4,53 | 0,00 | 2,26 |

- Obras do Grupo: 7.081 SISCO e 3.226 PROGEO.
- Meta-Solver do Grupo: faltam **6.518** defeitos tratados para a Qualidade chegar a 70%.
- Formosa (GO): sem aderência, nota de qualidade 15 e Consolidada vazia.
- CEEE-D em out/2026: nenhuma obra elegível, aderência mensal vazia.

### A.2 Sensibilidade — Grupo

| Modo | Aderência | Elegíveis | Consolidada |
|---|---:|---:|---:|
| Oficial | 90,984% | 6.037 | 6,95 |
| Sem zeros | 92,283% | 5.952 | 7,36 |
| Sem fallback 15/10 | 91,097% | 5.185 | 6,99 |

### A.3 Anomalias

| Anomalia | Quantidade |
|---|---:|
| SISCO sem nota | 652 |
| Nota preenchida sem aderência | 59 |
| Aderência zero | 85 |
| Fallback 15/10 | 852 |
| CEEE-D no mês sem nota | 29 |
| Espaços no cliente | 155 |

### A.4 Não conformidades (corte 02/12/2026)

| Medida | Valor |
|---|---:|
| Total / válidos / inválidos | 82.176 / 63.514 / 18.662 |
| Resolvidos (corrigidos + justificados) | 7.742 (3.777 + 3.965) |
| Abertos | 55.772 |
| Em tratamento / contestação da parceira | 3.254 / 46.844 |
| Análise da fiscalizadora / Juizado | 5.155 / 519 |
| Vencidos (dos quais P1) | 43.137 (11.575) |
| P1 válidos / P1 abertos | 14.260 / 12.203 |
| PEPs distintos | 7.932 |
| Aging médio dos abertos | ≈ 128,8 dias |
| Severidade dos válidos | 237.880 |
| Tipos válidos no Pareto (classe A / B) | 381 (42 / 72) |
| Abertos por área: Executora / Regional / Fiscalizadora / Tático / Capitalização | 50.051 / 4.042 / 889 / 553 / 237 |
| Consistência de P1: comparadas / coerentes / divergentes | 3.057 / 2.578 / 479 |
| Conciliação padrão: apontados (indicador × NC) | 34.978 × 48.069 |
| Conciliação padrão: tratados (indicador × NC) | 12.932 × 6.954 |

---

## Anexo B — Cobertura por aba e módulo

| Aba ou módulo | Onde está documentado |
|---|---|
| Visão Executiva (inclui Scorecard, alertas e ranking) | 4.1 a 4.10, 6.2, 6.7, 6.8 |
| Regionais | 4.1 a 4.8, 6.3 |
| Qualidade & Passivo | 4.2 a 4.4, 4.8, 6.3 |
| Card de Metas | 4.6, 4.7 |
| Explorador de Obras | 6.4, 6.5 |
| Panorama NC | 4.11, 5.6, 5.8, 6.6 |
| Classificação & Pareto | 4.11, 5.7 |
| Tratamento & SLA | 4.11, 5.6, 6.6 |
| Parceiros & Fiscalização | 4.12 |
| Responsabilidade por Área | 4.11 |
| Explorador de Defeitos | 6.6 |
| Bases & Importação | 7, 8.3 |
| Gerador Automático de Notas | 4.13 |
| Simulador Automático | 4.14, 5.5 |
| Simulador What-if e Cenários | 4.15 |
| Auditoria & Testes (inclui conciliação e consistência de P1) | 5.9, 8.1, 8.2, 8.4 |
| Relatório Executivo | 6.9 |
| Raio-X e Meta-Solver | 4.8, 5.4, 6.9 |
