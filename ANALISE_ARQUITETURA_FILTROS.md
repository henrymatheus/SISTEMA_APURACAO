# Análise da Arquitetura de Filtros e da Navegação

**Sistema de Apuração de Indicadores & Não Conformidades — v4.0**
Data da análise: 18/12/2026 · Base analisada: `public/index.html` (10.203 linhas, commit `472cf11`) e `REGRAS_DE_APURACAO.md`

> Documento de proposta, escrito antes da implementação. As referências `Lnnnn` apontam para linhas de `public/index.html` **na versão analisada** (commit `472cf11`). O que foi implementado depois está na seção [16. Status da implementação](#16-status-da-implementação).

**Sumário**

1. [Resumo executivo](#1-resumo-executivo)
2. [Diagnóstico da arquitetura atual](#2-diagnóstico-da-arquitetura-atual)
3. [Inventário completo dos filtros por aba](#3-inventário-completo-dos-filtros-por-aba)
4. [Matriz de compartilhamento: filtro × módulo × comportamento](#4-matriz-de-compartilhamento)
5. [Problemas e oportunidades identificados](#5-problemas-e-oportunidades-identificados)
6. [Comparação dos cenários arquiteturais](#6-comparação-dos-cenários-arquiteturais)
7. [Arquitetura recomendada](#7-arquitetura-recomendada)
8. [Proposta visual e funcional](#8-proposta-visual-e-funcional)
9. [Proposta de gerenciamento de estado](#9-proposta-de-gerenciamento-de-estado)
10. [Impactos no desempenho](#10-impactos-no-desempenho)
11. [Riscos de regressão](#11-riscos-de-regressão)
12. [Plano de implementação em etapas](#12-plano-de-implementação-em-etapas)
13. [Estratégia de testes e validação das regras de negócio](#13-estratégia-de-testes-e-validação-das-regras-de-negócio)
14. [Exemplos de uso após a mudança](#14-exemplos-de-uso-após-a-mudança)
15. [Decisões que dependem da área de negócio](#15-decisões-que-dependem-da-área-de-negócio)
16. [Status da implementação](#16-status-da-implementação)

---

## 1. Resumo executivo

**A hipótese de "filtros no cabeçalho" está parcialmente implementada e esse é justamente o problema.** O sistema já tem uma barra de contexto global (`Escopo Executivo`, `Cliente da fiscalização`, `Sensibilidade Aderência`, L548–L572), mas ela só é respeitada por parte das abas. Selecionar **EQTL PA** no cabeçalho filtra a Visão Executiva, parte da Qualidade e as abas de NC, mas **Regionais, Card de Metas, Obras e os Simuladores continuam mostrando todas as distribuidoras**, porque cada um tem o seu próprio seletor de Distribuidora sem ligação com o global. Hoje existem **7 seletores de distribuidora**, com **4 formas diferentes de codificar o valor**.

**Recomendação: Cenário C, "Escopo, Lentes e Parâmetros".** É uma evolução do Cenário B com duas mudanças que fazem diferença:

1. **Classificar cada controle por natureza, e não só por alcance.** Um controle pode ser:
   - um **filtro de escopo**, que restringe quais unidades ou registros aparecem;
   - uma **lente de domínio**, que vale só para um conjunto de módulos, como o Cliente da fiscalização para as NC;
   - um **parâmetro de cálculo**, que muda como algo é calculado: Sensibilidade, Data de corte NC, Mês do Card;
   - um **controle de apresentação**, que só muda a exibição, ou um **recorte de navegação**, que nasce de um clique em gráfico.

   É a natureza que define se o controle pode tocar valores oficiais. O alcance define só onde ele aparece.
2. **Uma única fonte de verdade para o estado dos filtros, com um registro declarativo.** Cada filtro declara a que módulos se aplica e como. Cada módulo declara de que filtros depende. O re-render passa a ser decidido por esses contratos, e não por chamadas espalhadas pelo código.

**Somente a Distribuidora** (e, numa segunda fase, a Regional) deve ser global de fato. Cliente da fiscalização, Data de corte NC e Sensibilidade continuam visíveis no cabeçalho, mas como **lentes e parâmetros com escopo declarado e sinalizado**, e não como filtros que "valem para tudo". O Mês do Card, os filtros de Conciliação e o corte do Gerador **devem continuar locais**: torná-los globais violaria RN-62, RN-53 e a seção 6.1 das regras.

A mudança é segura para os indicadores oficiais porque o código atual já tem uma boa propriedade, que precisa ser preservada e blindada por teste: **filtros de escopo nunca entram no motor de apuração** (`executarApuracaoJS`, L2153). Só a Sensibilidade e o Mês do Card entram. A proposta formaliza essa barreira como regra arquitetural verificável.

---

## 2. Diagnóstico da arquitetura atual

### 2.1 Estrutura da página

| Camada | Elemento | Linhas | Fixo na rolagem? |
|---|---|---|---|
| Cabeçalho | `header.topbar`: marca, testes, importar, snapshot, report, Excel, PDF | L507–L523 | Sim (`top: 0`) |
| Navegação | `nav.nav-bar`: 16 abas em 3 grupos | L525–L546 | Sim (`top: 64px`) |
| Barra de contexto global | `.context-bar`: Distribuidora, Cliente, Sensibilidade + chips de estado | L548–L572 | **Não**: rola e some |
| Barra de filtros NC | `#ncFilterBar`: 13 controles + Limpar, visível só nas abas NC | L574–L598 | Sim (`top: 106px` fixo) |
| Conteúdo | 16 `section.tab-panel` | L625–L1630 | — |
| Modal | Report Executivo (`rpEscopo`) | L1661 | — |

As 16 abas são: Visão Executiva, Regionais, Qualidade & Passivo, Card de Metas, Obras (grupo Indicadores); Panorama NC, Classificação & Pareto, Tratamento & SLA, Parceiros & Fiscalização, Responsabilidade por Área, Explorador de Defeitos (grupo NC); Bases & Importação, Gerador de Notas, Simulador Automático, Simulador e Auditoria & Testes (ferramentas).

### 2.2 Onde o estado dos filtros vive hoje

O estado está distribuído em **três lugares**, sem uma fonte única:

| Local | O que guarda | Exemplo |
|---|---|---|
| Objeto `STATE` (L1990) | `globalDist`, `sensitivityMode`, `monthlyMode`, ordenações, paginação | `STATE.globalDist = "EQTL PA"` |
| Propriedade dinâmica em `STATE` | `globalCli`, **não declarada** no objeto e criada em tempo de execução por `ncAplicarFiltros` (L5327) | `STATE.globalCli = "G:TAT"` |
| Objeto `NC` (L4915) | `filtros` (cópia), `cur`/`curAll` (índices filtrados), `corteDay`, `respEscopo`, `heatMode`, `consNivel`, `expDim`, `expAudit`, `dirty` | `NC.cur = Int32Array[…]` |
| **O próprio DOM** | Todos os filtros locais. As funções de render leem `document.getElementById(id).value` diretamente | `renderRegionaisTable` lê `fRegDist`, `fRegFaixa`… (L3001–L3005) |

Na prática, **o DOM é a fonte de verdade da maioria dos filtros**. `STATE` e `NC` guardam espelhos parciais, e cada handler sincroniza os espelhos à mão.

### 2.3 Fluxo de atualização após uma alteração

| Ação | Função | O que é recalculado | O que é re-renderizado |
|---|---|---|---|
| Distribuidora global | `onGlobalFilterChange` (L4563) | Nada no motor | Executivo e Qualidade (**mesmo que a aba ativa seja outra**) + `ncSyncGlobalDist` → `ncAplicarFiltros` (2 varreduras NC) → aba NC ativa |
| Cliente global | `onGlobalCliChange` (L7110) | Índices NC | Aba NC ativa + extras do Executivo (via `setTimeout`, L5329) |
| Sensibilidade | `setSensitivityMode` (L4571) → `recalcularERenderizar` (L4636) | **Motor inteiro** | Executivo, Regionais, Qualidade, Card, Simulador, Cenários, Auditoria e os **36 autotestes** |
| Mês do Card | `recalcularCardMes` (L3352) | **Motor inteiro** | Só o Card. `STATE.resultados` é substituído **sem o ajuste do Gerador** (D-10) |
| Data de corte NC | `ncOnCorteChange` (L5360) | `ncRecalcularAging` (aging e vencido) + índices NC | Aba NC ativa + extras do Executivo |
| Qualquer filtro da barra NC | `ncOnFilter` (L5334) | `ncAplicarFiltros` (L5315): `NC.cur` e `NC.curAll` | Marca todas as abas NC como "sujas" e renderiza só a ativa (`ncRenderAtivo`, L5383) |
| Filtro local (Regionais, Card, Obras…) | `renderRegionaisTable`, `renderCardTable`, `filtrarObras(1)`… | Filtragem em memória do conjunto já apurado | Só o módulo |
| Troca de aba | `switchTab` (L4552) | — | Abas NC (se sujas), Simulador Automático e Gerador (sempre) |

**Dois padrões convivem.** O módulo NC usa **renderização preguiçosa com flags de "sujo"**, que é eficiente e correto. O grupo Indicadores usa **renderização ansiosa**, que re-renderiza abas ocultas a cada mudança. Generalizar o padrão NC é uma das bases da proposta.

### 2.4 Pontos fortes que devem ser preservados

| Ponto forte | Onde | Por que importa |
|---|---|---|
| **Filtros de escopo não entram no motor** | `executarApuracaoJS` recebe só `sensitivityMode` e `mesReferencia` como entradas variáveis (L4637–L4648) | É o que garante RC-01 e RN-08: filtrar não recalcula indicador oficial. Escolher uma distribuidora seleciona `distIndex.get(...)`, que é um valor já consolidado (L2875). |
| Filtragem NC em arrays tipados | `ncFiltrar` (L5138) sobre `Int32Array`/`Uint8Array` | 82.176 registros filtrados em uma passada, sem objetos intermediários. |
| Renderização isolada | `safeRender` (L4740) | Uma falha num painel não derruba os demais. |
| Ações delegadas com escopo | `act`/`actClear` (L4710) e `ttScope` (L4730) | Evitam vazamento de handlers entre abas. |
| Flags de "sujo" no NC | `NC.dirty` + `ncRenderAtivo` | Modelo a generalizar. |
| Autotestes e gabarito | `executarAutoTestes` (L3987), 36 testes e 596 células | Rede de segurança pronta para os testes de invariância propostos na seção 13. |

---

## 3. Inventário completo dos filtros por aba

Legenda da **natureza**:

| Código | Natureza | Efeito |
|---|---|---|
| **E** | Filtro de escopo | Restringe quais unidades ou registros são exibidos. Não muda valores. |
| **L** | Lente de domínio | Filtro de escopo que vale só para um domínio (NC). |
| **P** | Parâmetro de cálculo | Muda **como** algo é calculado. |
| **A** | Apresentação | Muda só a forma de exibir: ordenação, Top N, modo do gráfico. |
| **R** | Recorte de navegação | Criado por clique em gráfico, KPI ou tabela (drill-down). |

### 3.1 Barra de contexto global (cabeçalho)

| Controle | ID | Natureza | Handler | Estado |
|---|---|---|---|---|
| Escopo Executivo (Distribuidora) | `globalDistFilter` | E | `onGlobalFilterChange` (L4563) | `STATE.globalDist` |
| Cliente da fiscalização | `globalCliFilter` | L (NC) | `onGlobalCliChange` (L7110) | `STATE.globalCli` (não declarado) + `ncfCli` |
| Sensibilidade Aderência | `#sensitivityToggle` (3 botões) | **P** | `setSensitivityMode` (L4571) | `STATE.sensitivityMode` |
| Voltar ao Oficial | `btnResetGlobal` | ação | `resetContextoOficial` (L4581) | — |
| Chips Hash, Ref., GO, NC, Bases | `chip*` | indicadores | `atualizarContextoRibbon` (L4588) | — |

### 3.2 Barra de filtros NC (compartilhada pelas 6 abas NC)

| Controle | ID | Natureza | Observação |
|---|---|---|---|
| Distribuidora | `ncfDist` | E | **Espelho do global.** Alterar aqui altera o global (L5338). |
| Regional | `ncfReg` | E | Depende de `ncfDist` (`ncPopularRegionais`, L5306). Inclui "(Sem regional / não mapeada)". |
| Validade | `ncfVal` | L | Padrão "Somente válidos" (RN-63). Ignorado em `NC.curAll`. |
| Prioridade | `ncfPri` | L | P1/P2/P3. |
| Natureza | `ncfNat` | L | 9 naturezas. |
| Categoria SISCO | `ncfCat` | L | — |
| Fase do Ciclo | `ncfFase` | L | Inclui agregados "Em aberto" e "Resolvidos". |
| Fiscalizadora | `ncfCtr` | L | — |
| Cliente da fiscalização | `ncfCli` | L | **Espelho do global.** Alterar aqui altera o global (L5326). |
| Parceiro | `ncfParc` | L | — |
| Apontamento de / até | `ncfMesIni`, `ncfMesFim` | L | Mês de cadastro ou fiscalização (RN-64). |
| Data de corte | `ncfCorte` | **P** | Recalcula aging e vencimento (L5360). Afeta também o Executivo. |
| Limpar | — | ação | `ncLimparFiltros` (L5370). Ver P-05c. |

### 3.3 Filtros por aba

| # | Aba | Controles próprios | Natureza | Função |
|---:|---|---|---|---|
| 1 | **Visão Executiva** | Modo da série mensal (`base`/`campo`); modo do dumbbell (aderência/qualidade) | A | `setMonthlyMode` (L2656), `setDumbbellMode` (L6540) |
| | | *Herda:* Distribuidora global, Cliente (blocos NC), Sensibilidade, Corte NC (blocos NC) | | `renderExecutivo` (L2873), `renderExecExtras` (L6610) |
| 2 | **Regionais** | Distribuidora (`fRegDist`), Faixa da nota (`fRegFaixa`), Fonte (`fRegFonte`), Gargalo (`fRegGargalo`), Busca (`fRegSearch`), ordenação por coluna | E, E, E, E, E, A | `renderRegionaisTable` (L3000) |
| | | *Herda:* Sensibilidade. **Não herda a Distribuidora global.** | | |
| 3 | **Qualidade & Passivo** | Dimensão do Pareto de P1 (`paretoDimSelect`) | A | `renderQualidadeTab` (L3107) |
| | | *Herda parcialmente* a Distribuidora global: Pareto e ranking de passivo filtram; KPIs "Passivo Total", "Concentração no PA" e "Meta-Solver Grupo" e o gráfico por distribuidora **não** | | |
| 4 | **Card de Metas** | Mês Ref. (`cardMesSelect`), Distribuidora (`fCardDist`, inclui "GRUPO EQUATORIAL"), Status (`fCardStatus`), Busca (`fCardSearch`) | **P**, E, E, E | `recalcularCardMes` (L3352), `renderCardTable` (L3287) |
| | | *Herda:* Sensibilidade. **Não herda a Distribuidora global.** | | |
| 5 | **Obras** | Busca, Origem, Distribuidora, Regional (dependente), Mês, Programa, Safra, Status, Cliente **da obra**, P1, Nota, Faixa de aderência, Auditoria (8 critérios), Linhas por página, ordenação | E (13), A (2) | `filtrarObras` (L3532), `atualizarRegionaisObras` (L3482), `limparFiltrosObras` (L3491) |
| | | **Não herda nada do cabeçalho.** Recebe recortes via `abrirExploradorComFiltro` (L3500), que **zera** os filtros locais antes de aplicar o recorte. | | |
| 6 | **Panorama NC** | Modo do mapa de calor (qtd/%/abertos); nível do consolidado (dist/reg) | A | `ncSetHeatMode` (L5649), `ncSetConsNivel` (L5722) |
| | | *Herda:* barra NC (`NC.cur`; o consolidado e os clientes usam `NC.curAll`, sem validade) | | `renderNCPanorama` (L5491) |
| 7 | **Classificação & Pareto** | Dimensão, Métrica, Top N, Pesos P1/P2/P3 da severidade | A, A, A, **P** (local) | `renderNCPareto` (L5770) |
| 8 | **Tratamento & SLA** | Nenhum | — | `renderNCSla` (L5902), usa `NC.cur` |
| 9 | **Parceiros & Fiscalização** | Mínimo de obras (`ncParcMin`), ordenação | A (limiar) | `renderNCParceiros` (L6051), usa `NC.curAll` |
| 10 | **Responsabilidade por Área** | Escopo (`ncRespEscopo`: estoque aberto / todo o recorte) | E (local) | `ncRespOnEscopo` (L9025), `renderNCResp` (L9027) |
| 11 | **Explorador de Defeitos** | Busca (debounce de 250 ms), Tipo, Prazo, Aging, Status fiscal, Vínculo com obra, Linhas por página, ordenação; recortes `expDim` e `expAudit` | E (6), A (2), R | `ncExpFiltrados` (L6212), `ncExpPage` (L6254) |
| 12 | **Bases & Importação** | Nenhum filtro (só a opção de persistência das bases) | — | — |
| 13 | **Gerador de Notas** | Corte do Gerador (RN-53), **conceito distinto** da Data de corte NC | **P** (local) | `genAlterarCorte` (L9991) |
| 14 | **Simulador Automático** | Escopo (`saEscopo`), Alvo (Meta/Desafio) | E (local), P (local) | `renderSimAutoResultados` (L9537). Usa sempre o modo oficial. |
| 15 | **Simulador (What-if)** | Escopo (`simEscopo`), Regional (`simRegional`), deltas, faixas, pesos | E (local), P (local) | `runSimulador` (L3797). Recebe recorte via `abrirSimuladorPara` (L3712). |
| 16 | **Auditoria & Testes** | Conciliação: Cliente (`concCli`: Todos / Somente Tático) e Janela até (`concCorte`) | E (local), P (local) | `renderConciliacao` (L6691). Ignora os filtros globais **por regra** (RN-62). |
| — | **Report Executivo** (modal) | Escopo (`rpEscopo`), preenchido com o global ao abrir | E (semente) | `abrirModalReport` (L8893), `rpColetarDados` (L8574) |
| — | **Raio-X** (drawer) | Unidade aberta | R | `abrirDrawerUnidade` (L3370) |

**Totais:** 3 controles globais, 13 na barra NC e cerca de 60 locais (contando os do Simulador), além de 9 alternadores de apresentação.

---

## 4. Matriz de compartilhamento

Legenda:

| Símbolo | Significado |
|---|---|
| ● | Filtra os dados exibidos (seleciona unidades ou registros) |
| ◐ | Efeito parcial: alguns blocos filtram, outros não |
| ◇ | Só destaca visualmente (realce) |
| ⚙ | Altera o cálculo |
| ⤳ | Só preenche um valor inicial (semente), depois é independente |
| ○ | **Não afeta por regra de negócio**: preservar |
| — | Não afeta hoje (sem regra que impeça) |

### 4.1 Controles de alcance amplo

| Controle | Exec | Reg | Qual | Card | Obras | 6 abas NC | Bases | Ger | SimAuto | Sim | Audit | Report | Raio-X |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Distribuidora global** | ● KPIs (unidade alvo), ranking, série, histograma, alertas, KPIs NC · ◇ barras, dispersão, scorecard | — | ◐ | — | — | ● (espelho `ncfDist`) | — | — | — | — (⤳ via alertas) | ○ conciliação | ⤳ | — |
| **Cliente da fiscalização** | ● KPIs NC, colunas NC do scorecard, alertas · ○ notas oficiais | ○ | ○ | ○ | ○ (o "Cliente" da obra é **outro campo**) | ● | — | ○ | ○ | ○ | ○ (`concCli` próprio) | ● seções NC | ○ |
| **Sensibilidade** | ⚙ aderência, notas, histograma, série | ⚙ | ○ Qualidade | ⚙ acumulado e mês | ○ (D-22) | ○ | — | ○ (oficial fixo) | ○ (oficial fixo) | ⚙ | ○ autotestes (oficial fixo) | ⚙ com aviso | ⚙ |
| **Data de corte NC** | ⚙ vencidos, alertas, scorecard NC | ○ | ○ | ○ | ○ | ⚙ aging e vencido · ○ fase e validade | — | ⚙ só a condição de prévia | ○ | ○ | ○ (`concCorte` próprio) | ⚙ aging | ○ |
| **Mês do Card** | ○ | ○ | ○ | ⚙ só as colunas mensais | ○ (o `fObMes` é **outro conceito**) | ○ | — | ○ | ○ | ○ | ○ | ○ | ○ |

### 4.2 Filtros contextuais NC × as 6 abas NC

| Filtro | Panorama | Pareto | SLA | Parceiros | Resp. | Explorador | Exec / Report |
|---|---|---|---|---|---|---|---|
| Distribuidora, Regional, Prioridade, Natureza, Categoria, Fase, Fiscalizadora, Parceiro, Período, Cliente | ● | ● | ● | ● | ● | ● | ○ (só Distribuidora e Cliente, pelo escopo global) |
| Validade | ● (KPIs) · ○ consolidado e clientes (`curAll`) | ● | ● | ○ (`curAll`) | ● | ● · ○ nos filtros de auditoria (`curAll`) | ○ |

### 4.3 Classificação proposta para cada controle

| Controle | Nível proposto | Natureza | Justificativa |
|---|---|---|---|
| Distribuidora | **1 — Global** | E | Faz sentido em 13 das 16 abas. Não muda valor oficial: seleciona unidade já consolidada. |
| Regional | **1 — Global (fase 2)** | E | Útil em Regionais, Card, Obras e NC. O Executivo exigiria KPI por regional (hoje só Grupo e distribuidora), por isso fica na fase 2. |
| Cliente da fiscalização | **2 — Lente NC** (visível no cabeçalho) | L | Atravessa Executivo e NC, mas RN-08 proíbe efeito em indicador oficial. Precisa de rótulo "NC" explícito. |
| Sensibilidade | **Parâmetro global** (visível no cabeçalho) | P | Muda o cálculo, não o escopo. Deve ter tratamento visual de alerta (não oficial). |
| Data de corte NC | **Parâmetro da lente NC** (indicador no cabeçalho) | P | Afeta Executivo e NC (seção 9 das regras), mas hoje só aparece na barra NC: no Executivo o usuário não vê qual corte está ativo. |
| Validade, Prioridade, Natureza, Categoria, Fase, Fiscalizadora, Parceiro, Período, Regional NC | **2 — Contextual NC** | L | Têm sentido só nos dados de NC. Já estão bem resolvidos na barra NC. |
| Mês do Card | **3 — Específico** | P | Seção 6.1: afeta só as colunas mensais do Card. Global seria erro. |
| Faixa, Fonte e Gargalo (Regionais); Status (Card); Origem, Programa, Safra, P1, Nota, Faixa de aderência, Auditoria (Obras); filtros do Explorador | **3 — Específico** | E | Dependem de colunas de um único conjunto de dados. |
| Escopo dos Simuladores e do Report | **3 — Específico com semente** | E | Simulação e relatório não podem mudar sozinhos quando o usuário navega. O global só sugere o valor inicial. |
| Cliente e Janela da Conciliação; corte do Gerador | **3 — Isolado** | E / P | RN-62, D-21 e RN-53: regras próprias, não podem herdar o global. |
| Modos de gráfico, Top N, ordenação, pesos de severidade, mínimo de obras | **Apresentação local** | A | Não são filtros: não devem aparecer em chips nem em "Limpar filtros". |

---

## 5. Problemas e oportunidades identificados

### 5.1 Inconsistências funcionais (comportamento observado no código)

| ID | Problema | Evidência | Efeito para o usuário |
|---|---|---|---|
| **P-01** | **Escopo global parcial.** A Distribuidora global não alcança Regionais, Card, Obras nem os Simuladores. | `onGlobalFilterChange` (L4563) renderiza só Executivo, Qualidade e NC. `renderRegionaisTable` lê `fRegDist` (L3001), `renderCardTable` lê `fCardDist` (L3288), `filtrarObras` lê `fObDist` (L3535). | Escolhe PA no cabeçalho, abre Regionais e vê 28 regionais. É a dor relatada. |
| **P-02** | **7 seletores de distribuidora e 4 codificações.** | `globalDistFilter`, `ncfDist`, `fRegDist`, `fCardDist` usam nome canônico; `simEscopo` e `saEscopo` usam o nome normalizado; `fObDist` usa o valor bruto `o.dist` da base; `ncFiltrar` usa o índice em `distribuidoras_ordem` (L5139). | Unificar exige um adaptador por conjunto de dados. Hoje cada tela converte do seu jeito. |
| **P-03** | **Cliente duplicado e homônimo.** `ncfCli` e `globalCliFilter` se sincronizam em dois sentidos por caminhos diferentes (L5326, L7112). O filtro "Cliente" da aba Obras (`fObCli`) é o cliente **da obra**, outro campo com outro significado. | L591, L555, L942 | Risco de o usuário achar que "Cliente" no cabeçalho filtra as obras. |
| **P-04** | **"Limpar" da barra NC zera um filtro global e preserva o outro.** `ncLimparFiltros` limpa `ncfCli` (e, por consequência, o Cliente global e os blocos NC do Executivo), mas não `ncfDist`. | L5371, L5326 | Clicar em "Limpar" numa aba NC muda a Visão Executiva sem aviso. |
| **P-05** | **"Voltar ao Oficial" e "Restaurar base" não sincronizam a barra NC.** `resetContextoOficial` zera `STATE.globalDist` sem chamar `ncSyncGlobalDist`. `restaurarBaseEmbarcada` faz o mesmo, e `ncAplicarFiltros` volta a ler o `ncfDist` antigo do DOM. | L4581–L4586, L4691, L4664 | O cabeçalho mostra "Grupo Equatorial", mas as abas NC continuam filtradas pela distribuidora anterior. |
| **P-06** | **Drill-down com regras diferentes.** Um clique em gráfico NC (`ncAplicarRecorte`) **altera o escopo global** (L5408). Um clique em gráfico de obras (`abrirExploradorComFiltro`) **não altera** e ainda zera os filtros locais (L3501). | L5405, L3500 | Ora o clique muda o contexto de todo o sistema, ora não. |
| **P-07** | **Mês do Card com efeito colateral no estado oficial compartilhado.** `recalcularCardMes` reexecuta o motor e substitui `STATE.resultados` sem `simDeltas` do Gerador. As outras abas não são re-renderizadas e ficam com o resultado antigo; quando forem, usarão o novo sem o ajuste. | L3352–L3366 (D-10) | Um controle local do Card pode alterar silenciosamente o que Executivo e Relatório mostram depois, se o Gerador estiver aplicado. |
| **P-08** | **KPIs da Qualidade ignoram o escopo sem avisar.** "Passivo Total", "Concentração no Pará" e "Meta-Solver Grupo" usam sempre o Grupo. | L3109–L3120 | Com EQTL MA no cabeçalho, o KPI mostra o passivo do Grupo. Está na seção 6.1 das regras, mas não na tela. |
| **P-09** | **Seleção local perdida sem aviso.** `popularSelects` recria `fRegDist`, `fCardDist` e `fObDist` sem restaurar o valor. `atualizarRegionaisObras` descarta a regional incompatível em silêncio. | L4613–L4628, L3488 | Após importar uma base, os filtros locais voltam a "Todas" sem indicação. |

### 5.2 Problemas estruturais (manutenção e engenharia)

| ID | Problema | Evidência |
|---|---|---|
| **P-10** | **O DOM como fonte de verdade.** Funções de cálculo e render leem `document.getElementById(...).value` diretamente, o que impede testar a lógica sem a página e espalha o conhecimento de IDs por todo o código. | `ncLerFiltros` (L5131), `filtrarObras` (L3533–L3545), `renderCardTable` (L3288–L3291), `recalcularERenderizar` (L4637) |
| **P-11** | **Estado não declarado.** `STATE.globalCli` surge em tempo de execução. `NC.dirty.exec` é gravado e nunca lido. | L5327, L5314 |
| **P-12** | **Mutação temporária de estado global como atalho.** `rpColetarDados` troca `STATE.globalDist` para reaproveitar `gerarInsights` e depois restaura. | L8597–L8600 |
| **P-13** | **Acoplamento por ordem de carga.** A aba Responsabilidade entra em `NC_TABS` por um *patch* no fim do arquivo. | L9005 |
| **P-14** | **Sincronização manual de espelhos espalhada.** A ligação entre global e NC está em 5 funções: `onGlobalFilterChange`, `ncOnFilter`, `ncSyncGlobalDist`, `ncAplicarFiltros`, `ncAplicarRecorte`. Cada bug de P-04 e P-05 é uma ponta esquecida. | L4563, L5334, L5349, L5315, L5405 |
| **P-15** | **Orquestração de render mista.** Indicadores renderizam abas ocultas; NC usa flags de "sujo". | L4563–L4569, L4649–L4657 vs. L5383 |
| **P-16** | **A barra global some na rolagem e a NC não.** `.context-bar` não é fixa; `.nc-filterbar` é fixa com `top: 106px` codificado. A hierarquia visual se inverte, e o deslocamento quebra se a navegação ocupar duas linhas. | CSS L147, L429–L431 |
| **P-17** | **Sem persistência nem link direto.** Recarregar a página perde aba e filtros; não há como compartilhar "PA + Tático + aba SLA". | Nenhum uso de `location.hash` ou `sessionStorage` para filtros |

### 5.3 Conceitos parecidos que não devem ser unificados

| Família | Conceitos distintos | Por que não unificar |
|---|---|---|
| **Mês** | Mês do Card (`cardMesSelect`, referência das colunas mensais) · Mês de conclusão da obra (`fObMes`) · Período de apontamento NC (`ncfMesIni`/`Fim`) | Bases e datas diferentes. RC-14 usa a conclusão; RN-64 usa o cadastro ou a fiscalização. |
| **Corte** | Data de corte NC (aging e vencimento, RN-42) · Janela da Conciliação (RN-62) · Corte do Gerador (ano de apuração, RN-53) | Cada um tem semântica e valor padrão próprios. Unificar mudaria resultados do Gerador e da Conciliação. |
| **Cliente** | Cliente da fiscalização (NC, RN-44 a RN-46) · Cliente da obra (`fObCli`) · Cliente da Conciliação (Todos ou Tático, RN-62) | Campos de origem diferentes. A Conciliação tem regra oficial própria. |
| **Distribuidora** | Escopo de visualização · Escopo de simulação · Escopo de relatório | A simulação e o relatório precisam ser estáveis e reproduzíveis, sem mudar por navegação. |

### 5.4 Diferença entre o documento de regras e o código

A seção 6.1 de `REGRAS_DE_APURACAO.md` diz que a Sensibilidade afeta a "aderência por obra, histograma e What-if". No código, o modo entra em `executarApuracaoJS` (L2176–L2180). Por isso **todo resultado de aderência do motor muda**: regionais, distribuidoras, Grupo, notas consolidadas, Card (acumulado e mês), Raio-X e Relatório. Ficam de fora a Qualidade, o controle GO, o Simulador Automático, o Gerador, os autotestes, o Explorador e os Paretos de obras (D-22). Não é erro de cálculo; a matriz da seção 4.1 registra o alcance real. Sugere-se ajustar a redação da seção 6.1 numa revisão futura das regras.

### 5.5 Oportunidades

- **Generalizar o padrão NC** (índices em cache e render preguiçoso) para todos os módulos.
- **Transformar a barreira "filtro não entra no motor" em regra verificada por teste.**
- **Uma linguagem visual única para chips de filtro**, com nível e origem visíveis.
- **Link direto** (URL com hash) para reabrir ou compartilhar uma análise.
- **Corrigir P-04, P-05 e P-07 como efeito colateral da centralização**, e não com remendos pontuais.

---

## 6. Comparação dos cenários arquiteturais

### 6.1 Descrição

**Cenário A — Filtros globais no cabeçalho.** Distribuidora, Regional, Cliente, Sensibilidade, Corte e Período sobem para o cabeçalho e valem para todas as abas compatíveis. As abas mantêm só filtros exclusivos.

**Cenário B — Globais + contextuais.** O cabeçalho tem o escopo geral (Distribuidora, Regional). Cada módulo tem filtros complementares, independentes ou subordinados. A barra NC permanece como contexto do domínio NC.

**Cenário C — Escopo, Lentes e Parâmetros (recomendado).** É o Cenário B com:

- **dois eixos de classificação**: alcance (global, contextual, local) × natureza (escopo, lente, parâmetro, apresentação, recorte);
- **um estado único** (*store*) com fatias `escopo`, `lentes`, `parametros`, `local.<aba>` e `recortes`;
- **um registro declarativo**: cada filtro declara onde se aplica e como (filtra, destaca, semente, ignora por regra); cada módulo declara suas dependências;
- **uma barreira explícita** entre filtros e motor de apuração;
- **render preguiçoso guiado por dependências**;
- **recortes de navegação** tratados como camada própria, temporária e removível.

### 6.2 Avaliação (1 = pior, 5 = melhor)

| Critério | A | B | C | Comentário |
|---|:-:|:-:|:-:|---|
| Facilidade de uso | 3 | 4 | **5** | A é simples à primeira vista, mas o usuário perde a noção de onde cada filtro vale. C mostra o escopo de cada seleção. |
| Organização visual | 2 | 4 | **5** | A lota o cabeçalho com 6 ou mais controles, inclusive alguns que não valem na aba aberta. |
| Manutenção do código | 2 | 3 | **5** | Em A e B, sem um registro, as condições "este filtro vale aqui?" continuam espalhadas. C as concentra num lugar. |
| Reutilização de componentes | 3 | 3 | **5** | C usa um único componente de chip, de seletor ligado ao estado e de "limpar". |
| Desempenho | 2 | 3 | **5** | A tende a re-renderizar tudo a cada mudança. C atualiza só o que depende do que mudou. |
| Escalabilidade (novas abas e filtros) | 2 | 3 | **5** | Em C, uma aba nova declara dependências; um filtro novo declara aplicabilidade. |
| Risco de inconsistência | **1** | 3 | **5** | A é o de maior risco: tende a aplicar Cliente e Corte onde as regras proíbem (RN-08, RN-62). |
| Complexidade de implementação | 4 | 3 | 2 | C exige uma pequena infraestrutura de estado (cerca de 300 linhas de JS sem biblioteca) e migração gradual. |
| **Preservação das regras de negócio** | **1** | 4 | **5** | Só C torna a proteção verificável por teste. |

### 6.3 Por que não A

Ter um filtro no cabeçalho cria a expectativa de que ele "vale para tudo". Neste sistema, a maioria dos controles amplos **não pode** valer para tudo:

- Cliente: RN-08 e conciliação RN-62.
- Corte NC: altera aging, não fase.
- Sensibilidade: não altera Qualidade, GO, Simulador Automático nem Gerador.
- Mês do Card: só as colunas mensais.

O Cenário A ou violaria as regras ou precisaria de exceções invisíveis, o que é pior que o problema atual.

### 6.4 Por que C e não só B

B resolve a organização visual, mas **não resolve a causa dos bugs P-04 a P-07 e P-14**: a sincronização manual entre vários estados. Sem o registro e o estado único, cada nova ligação entre global e local volta a ser escrita à mão em vários handlers. O custo extra de C sobre B é pequeno e se paga já na primeira etapa, ao eliminar esses bugs por construção.

---

## 7. Arquitetura recomendada

### 7.1 Princípios

1. **Escopo seleciona, não recalcula.** Filtros de escopo escolhem unidades já apuradas (`distIndex`, `regionais`) ou registros. Nunca passam obras filtradas ao motor oficial.
2. **Barreira do motor.** `executarApuracaoJS` só recebe do estado de filtros a **lista fechada** `{ sensitivityMode, mesReferencia }`. Qualquer outro campo é erro de arquitetura, verificado por autoteste (seção 13).
3. **Aplicabilidade declarada.** Todo filtro declara, para cada módulo, um destes comportamentos: `filtra`, `destaca`, `semente`, `ignora-por-regra` ou `nao-se-aplica`. O que não estiver declarado não se aplica.
4. **Uma fonte de verdade.** O estado vive no *store*. O DOM só reflete o estado; não é lido pelas funções de cálculo.
5. **Hierarquia estrita de refinamento.** Um filtro local só pode **restringir** o escopo global, nunca ampliá-lo em silêncio. Quando precisar sair do escopo (Simuladores, Report, Conciliação), isso é declarado e sinalizado.
6. **Recortes são temporários e visíveis.** Um drill-down cria um recorte, mostrado como chip removível, que não altera o escopo global sem ação explícita do usuário.
7. **Render preguiçoso.** Uma mudança marca como "sujos" os módulos dependentes; só a aba visível é renderizada na hora.

### 7.2 Modelo de níveis (ajuste da hipótese de 3 níveis)

A hipótese de 3 níveis funciona para o **alcance**. A análise acrescenta a **natureza**, que é o que protege as regras:

| | Escopo (E) | Lente (L) | Parâmetro (P) | Apresentação (A) | Recorte (R) |
|---|---|---|---|---|---|
| **Nível 1 — Global** | Distribuidora; Regional (fase 2) | — | Sensibilidade | — | — |
| **Nível 2 — Contextual (domínio NC)** | Regional NC | Cliente, Validade, Prioridade, Natureza, Categoria, Fase, Fiscalizadora, Parceiro, Período | Data de corte NC | — | — |
| **Nível 3 — Específico** | Filtros de Regionais, Card, Obras e Explorador; escopo de Simuladores e Report (semente); Conciliação (isolado) | Escopo de Responsabilidade | Mês do Card; pesos da severidade; alvo do Simulador Automático; corte do Gerador; janela da Conciliação | Modos de gráfico, Top N, ordenação, mínimo de obras | Cliques em gráficos, KPIs e tabelas |

O Cliente da fiscalização e a Data de corte NC são de nível 2, mas **também aparecem no cabeçalho**, com selo "NC", porque afetam blocos NC da Visão Executiva e do Report. Ficar só na barra NC esconde do usuário do Executivo qual recorte de NC ele está vendo.

### 7.3 Comportamento por módulo após a mudança

| Módulo | Distribuidora global | Regional global (fase 2) | Observação |
|---|---|---|---|
| Visão Executiva | Seleciona a unidade-alvo (como hoje) | Mostra a distribuidora da regional e destaca a regional | KPIs de regional exigiriam novos cartões; fica para decisão (seção 15) |
| Regionais | **Filtra** (novo) | Destaca a linha | `fRegDist` vira indicador herdado |
| Qualidade | Filtra o que já filtra; **KPIs do Grupo ganham selo "Grupo (referência)"** ou passam a usar a unidade selecionada | Filtra Pareto e ranking | Decisão de negócio (seção 15) |
| Card de Metas | **Filtra** (novo): distribuidora selecionada + suas regionais, com a linha do Grupo fixa como referência | Filtra | `fCardDist` vira indicador herdado |
| Obras | **Filtra** (novo) | Filtra | GO: estado vazio explicativo (RN-30) |
| 6 abas NC | Filtra (como hoje) | Filtra (substitui `ncfReg` como fonte) | `ncfDist` vira indicador herdado |
| Simuladores | Semente ao abrir a aba pela primeira vez ou ao usar "Usar escopo atual" | Semente | Nunca muda sozinho depois |
| Report | Semente (como hoje) | Semente | — |
| Auditoria (Conciliação) | **Ignora por regra**, com aviso "Esta seção não segue os filtros globais (RN-62)" | Ignora | — |
| Bases, Gerador | Não se aplica: o controle aparece esmaecido | — | — |

---

## 8. Proposta visual e funcional

### 8.1 Layout

```text
┌──────────────────────────────────────────────────────────────────────────────────┐
│ EQ3  Sistema de Apuração…  v4.0          [Testes ✓] [Importar] [Report] [Excel]  │  topbar (fixa)
├──────────────────────────────────────────────────────────────────────────────────┤
│ Indicadores: Executiva · Regionais · Qualidade · Card · Obras │ NC: Panorama · … │  nav (fixa)
├──────────────────────────────────────────────────────────────────────────────────┤
│ 🌐 ESCOPO  Distribuidora [EQTL PA ▾]  Regional [Todas ▾]                         │
│ 🔎 LENTE NC  Cliente [◆ Tático ▾]   Corte NC 02/12/2026 ✎                        │  barra de escopo
│ ⚙ CÁLCULO  (●Oficial) ( Sem zeros ) ( Sem fallback )                             │  (FIXA, nova)
│ Ativos: [🌐 EQTL PA ×] [NC Cliente: Tático ×]                [Limpar escopo] [↺] │
├──────────────────────────────────────────────────────────────────────────────────┤
│ FILTROS NC · valem para as 6 abas de NC                                          │  barra contextual
│ Validade [Válidos▾] Prioridade [▾] Natureza [▾] Fase [▾] … Período [▾]–[▾]       │  (fixa, só em NC)
│ Herdados: 🌐 EQTL PA · NC Cliente: Tático            [Limpar filtros NC] 48.069  │
└──────────────────────────────────────────────────────────────────────────────────┘
  Conteúdo da aba
  ┌ Card "Apuração por Regional" ─────────────────────────────────────────────────┐
  │ Filtros desta tabela: Faixa [▾] Fonte [▾] Gargalo [▾] Busca [   ]  [Limpar]    │
  │ Escopo aplicado: 🌐 EQTL PA · 5 de 28 regionais                                │
```

### 8.2 Respostas às perguntas da seção 5 do pedido

| Pergunta | Proposta |
|---|---|
| **O cabeçalho deve ficar fixo?** | Sim, mas **compacto**. Topbar, navegação e barra de escopo ficam fixas. Os deslocamentos de `sticky` passam a ser calculados por variável CSS ajustada por `ResizeObserver`, e não por valores fixos como `top: 106px` (P-16). Em telas baixas (< 760 px), a barra de escopo recolhe para uma linha de chips com botão "Editar". |
| **Como indicar filtros ativos?** | Uma **faixa de chips** na barra de escopo e na barra NC. Cada chip mostra o ícone do nível (🌐 global, NC contextual, ⚙ parâmetro), o rótulo, o valor e um "×". Seletores com valor diferente do padrão ganham borda colorida. Uma contagem de registros no recorte, que já existe em `ncFilterCount`, aparece também nas abas de indicadores. |
| **Como limpar filtros?** | Três ações com alcance explícito: **"Limpar escopo"** (nível 1), **"Limpar filtros NC"** (nível 2, **sem** tocar no nível 1, corrigindo P-04), **"Limpar"** em cada card (nível 3). **"↺ Voltar ao oficial"** limpa níveis 1 e 2 e restaura os parâmetros padrão (Oficial, corte padrão). O "×" de cada chip limpa só aquele filtro. |
| **Como evitar confundir global e local?** | (a) Cores e ícones fixos por nível. (b) Filtros locais ficam **dentro do card** que afetam, nunca em barras. (c) O que é herdado aparece como chip **somente leitura** no contexto local ("Herdado: 🌐 EQTL PA"), em vez de um segundo seletor editável. (d) Rótulos sem ambiguidade: "Cliente da obra" em Obras, "Cliente da fiscalização (NC)" no cabeçalho, "Cliente da conciliação" na Auditoria. |
| **Filtros incompatíveis ou sem opções** | (a) Opções com contagem e desativadas quando zeradas, por exemplo "EQTL GO (0 obras individuais)". (b) Quando uma mudança global invalida um filtro local (Regional "Norte" ao trocar para EQTL GO), o filtro local é removido com **aviso visível**: "Regional 'Norte' não existe em EQTL GO: filtro removido" (corrige P-09). (c) Estados vazios explicativos, como Obras com EQTL GO: "Goiás é apurado pelo controle próprio (RN-30); não há obras individuais na base embarcada." (d) Em abas onde o filtro global não se aplica (Bases, Gerador), o controle fica esmaecido com dica "Não se aplica a esta aba". |
| **Preservar filtros ao navegar** | O estado vive no *store* e não depende da aba. Filtros locais de cada aba são preservados por aba durante a sessão. **Opcional:** escopo, lentes e aba vão para o hash da URL (`#aba=ncsla&dist=EQTL%20PA&cli=G:TAT`), o que permite recarregar e compartilhar. Funciona offline e em `file://`. |
| **Identificar rapidamente o escopo de cada seleção** | Cada card com dados mostra uma **linha de escopo aplicado** ("Escopo: 🌐 EQTL PA · NC Cliente: Tático · 1.565 obras"). Cards que **não** seguem um filtro ativo mostram um selo âmbar, por exemplo "Grupo (referência): não segue o escopo" nos KPIs da Qualidade. Ao passar o mouse sobre um chip do cabeçalho, aparece **onde ele vale** na aba atual, gerado do próprio registro. |

### 8.3 Tratamento visual de parâmetros que tiram o sistema do modo oficial

A Sensibilidade fora de "Oficial" já mostra um banner âmbar (L4600–L4607). A proposta mantém o banner e acrescenta:

- um chip ⚙ âmbar permanente na barra de escopo;
- o selo "NÃO OFICIAL" no título de cada card cujo cálculo depende da sensibilidade (pela matriz da seção 4.1);
- **o modo de sensibilidade nunca é persistido entre sessões.** A página sempre abre em Oficial, por governança.

---

## 9. Proposta de gerenciamento de estado

### 9.1 Visão geral (JavaScript puro, sem framework)

A stack é um único HTML offline, sem *build*. **Não se recomenda React, Vue, Redux ou similar:** acrescentariam dependência externa, exigiriam etapa de *build* ou CDN (o sistema funciona offline) e reescreveriam renderizações que hoje funcionam. O necessário é pequeno: um *store* observável, um registro e seletores com cache.

```text
 Controles (DOM) ──acao──▶ Filtros.set(caminho, valor, origem)
                                │
                                ▼
                     ┌────────────────────┐
                     │  Store (fonte única)│  escopo · lentes · parametros · local.<aba> · recortes
                     └────────┬───────────┘
              diff das chaves │
           ┌──────────────────┼────────────────────────┐
           ▼                  ▼                        ▼
   sincronizarControles   marcarSujos(deps)      persistirHash (opcional)
   (estado → DOM)         (registro de módulos)
                              │
                              ▼
                   renderizar somente a aba ativa
                   (as demais na próxima visita)
                              │
                              ▼
          Seletores com cache ── dados ──▶ funções de render (recebem dados, não leem DOM)
```

### 9.2 Forma do estado

```js
// Forma proposta. Valores canônicos: distribuidora pelo nome de distribuidoras_ordem.
const ESTADO_INICIAL = {
  escopo:     { dist: "", reg: "" },                       // Nível 1
  lentes:     { nc: { cli: "", val: "V", pri: "", nat: "", cat: "", fase: "",
                      ctr: "", parc: "", mesIni: "", mesFim: "", reg: "" } }, // Nível 2
  parametros: { sens: "oficial", corteNC: null /* padrão RN-42 */, mesCard: null /* RN-69 */ },
  local: {
    regionais: { faixa: "", fonte: "", gargalo: "", busca: "" },
    card:      { status: "", busca: "" },
    obras:     { busca: "", orig: "", reg: "", mes: "", prog: "", safra: "", status: "",
                 cliObra: "", p1: "", nota: "", adFaixa: "", audit: "" },
    ncexp:     { busca: "", tipo: "", prazo: "", aging: "", sf: "", link: "" },
    ncresp:    { escopo: "ABE" },
    conciliacao: { cli: "", janelaAte: "2026-10-25" },  // isolado (RN-62)
    simulador: { escopo: null }, simauto: { escopo: null }, report: { escopo: null }, // semente
  },
  recortes: [],   // [{ origem: "grafico-aging", rotulo: "Aging 91–180 · P1", destino: "ncexplorer", cfg: {...} }]
};
```

Apresentação (ordenações, Top N, modos de gráfico, paginação) **fica fora** do *store* de filtros. Pode continuar em `STATE` e `NC`, porque não participa de chips, de "limpar" nem de link.

### 9.3 Registro declarativo de filtros

```js
const FILTROS_DEF = {
  "escopo.dist": {
    rotulo: "Distribuidora", nivel: 1, natureza: "escopo", padrao: "",
    opcoes: ctx => ctx.distribuidorasOrdem,                     // canônico
    adaptadores: {                                              // resolve P-02
      nc:    v => v ? RAW_EMBEDDED.distribuidoras_ordem.indexOf(v) : -2,
      sim:   v => v ? normalizarTexto(v) : "ALL",
      obras: v => v,                                            // compara por dist_norm
    },
    aplica: {
      executivo: "seleciona-unidade", regionais: "filtra", qualidade: "parcial",
      card: "filtra", obras: "filtra", nc: "filtra",
      simulador: "semente", simauto: "semente", report: "semente",
      conciliacao: "ignora-por-regra:RN-62", bases: "nao-se-aplica", gerador: "nao-se-aplica",
    },
  },
  "lentes.nc.cli": {
    rotulo: "Cliente da fiscalização", nivel: 2, natureza: "lente", dominio: "NC", padrao: "",
    aplica: { executivo: "filtra-blocos-nc", nc: "filtra", report: "filtra-secoes-nc",
              regionais: "ignora-por-regra:RN-08", card: "ignora-por-regra:RN-08",
              obras: "ignora-por-regra:RN-08", qualidade: "ignora-por-regra:RN-08",
              conciliacao: "ignora-por-regra:RN-62" },
  },
  "parametros.sens": {
    rotulo: "Sensibilidade", nivel: 1, natureza: "parametro", padrao: "oficial",
    entraNoMotor: true, persistir: false,                       // governança
    aplica: { executivo: "calculo", regionais: "calculo", card: "calculo",
              simulador: "calculo", report: "calculo",
              qualidade: "ignora-por-regra:RN-34", simauto: "ignora-por-regra",
              gerador: "ignora-por-regra", obras: "ignora (D-22)" },
  },
  "parametros.mesCard": {
    rotulo: "Mês do Card", nivel: 3, natureza: "parametro", entraNoMotor: true,
    aplica: { card: "calculo-colunas-mensais" },               // seção 6.1
  },
  // … demais filtros
};
```

O registro tem três usos: gerar chips e dicas, decidir o re-render e **gerar testes automaticamente** (para cada `ignora-por-regra`, há um teste de invariância).

### 9.4 Registro de módulos e render preguiçoso

```js
const MODULOS = {
  executivo:  { deps: ["escopo.dist", "lentes.nc.cli", "parametros.sens", "parametros.corteNC", "@resultados", "@nc"],
                render: renderExecutivo },
  regionais:  { deps: ["escopo.*", "parametros.sens", "local.regionais.*", "@resultados"], render: renderRegionaisTable },
  card:       { deps: ["escopo.*", "parametros.sens", "parametros.mesCard", "local.card.*", "@resultados"], render: renderCardTable },
  obras:      { deps: ["escopo.*", "local.obras.*", "@obras", "@nc"], render: () => filtrarObras(1) },
  ncpanorama: { deps: ["escopo.*", "lentes.nc.*", "parametros.corteNC", "@nc"], render: renderNCPanorama },
  // …
  conciliacao:{ deps: ["local.conciliacao.*", "@nc", "@resultados"], render: renderConciliacao }, // sem escopo: RN-62
};

function aoMudarFiltros(chavesAlteradas) {
  for (const [id, m] of Object.entries(MODULOS))
    if (m.deps.some(d => casa(d, chavesAlteradas))) SUJO[id] = true;
  renderizarAbaAtivaSeSuja();      // o mesmo padrão de ncRenderAtivo, generalizado
}
```

Os pseudo-campos `@resultados`, `@obras` e `@nc` representam dados (reimportação, Gerador aplicado). Assim, um recálculo do motor também marca dependentes como sujos, em vez de renderizar 8 módulos imediatamente.

### 9.5 Seletores com cache (reaproveitamento de filtragem)

```js
// Cache por assinatura: evita varrer 82.176 registros várias vezes por render.
const selNC = memo(
  (dist, reg, nc, corteVer) => ({ cur: ncFiltrar({...}, false), curAll: ncFiltrar({...}, true) }),
  (dist, reg, nc, corteVer) => JSON.stringify([dist, reg, nc, corteVer])
);
const selNCEscopoExec = memo((dist, cli, corteVer) => ncFiltrar({ dist, cli, /* demais vazios */ }, true));
const selObrasEscopo  = memo((dist, reg, dadosVer) => STATE.obras.filter(o => ...));
```

`corteVer` e `dadosVer` são contadores incrementados quando o corte muda ou uma base é importada. Assim o cache nunca serve dados velhos.

### 9.6 Barreira do motor

```js
const CHAVES_DO_MOTOR = Object.freeze(["sensitivityMode", "mesReferencia"]);
function opcoesDoMotor(estado) {
  return { sensitivityMode: estado.parametros.sens,
           mesReferencia: estado.parametros.mesCard || STATE.meta.mes_referencia };
}
// Autoteste F-01: nenhuma outra chave do estado de filtros chega a executarApuracaoJS.
```

### 9.7 Princípios de engenharia atendidos

| Princípio | Como a proposta atende |
|---|---|
| Fonte única de verdade | O *store* substitui `STATE.globalDist`, `STATE.globalCli`, `NC.filtros` e a leitura do DOM. |
| Separação global, contextual e local | Fatias distintas no estado; níveis no registro. |
| Responsabilidade única | Controle → ação; *store* → estado; seletor → dados; render → HTML. |
| Reuso | Um componente de chip, um *binding* seletor ↔ estado, um "limpar" por fatia. |
| Baixo acoplamento | Módulos não chamam renders de outros módulos (hoje `ncAplicarFiltros` chama `renderExecExtras`, L5329); reagem a mudanças de estado. |
| Lógica de filtragem separada da renderização | Predicados puros (`ncFiltrar`, `filtrarObrasPuro`) recebem objetos, não IDs de DOM, e podem ser testados. |
| Sem condições espalhadas | A pergunta "este filtro vale aqui?" tem uma única resposta, no registro. |
| DOM eficiente | Só a aba visível é renderizada; abas ocultas, na próxima visita. |
| Testabilidade | Estado, seletores e registro são testáveis dentro de `executarAutoTestes`, sem navegador externo. |

---

## 10. Impactos no desempenho

### 10.1 Volume de dados

| Conjunto | Registros | Estrutura |
|---|---:|---|
| NC (Relatório de Não Conformidades) | 82.176 | Arrays tipados por coluna |
| Obras granulares | 8.688 | Array de objetos (GO fica fora: RN-30) |
| Regionais / distribuidoras / Card | 28 / 7 / 35 | Pré-apurados em `STATE.resultados` |

### 10.2 Custo atual por ação (análise do código)

| Ação | Varreduras completas da NC | Execuções do motor | Módulos renderizados |
|---|---:|---:|---|
| Distribuidora global | 2 (`ncAplicarFiltros`) + cerca de 6 no Executivo (`ncIdxEscopo` em `montarLinhasScorecard` ×2, `renderExecNCKpis`, `renderExecExtras` ×2, `gerarInsights`) | 0 | Executivo + Qualidade (mesmo ocultos) + NC ativa |
| Cliente global | 2 + cerca de 6 (extras do Executivo) | 0 | NC ativa + extras do Executivo |
| Sensibilidade | ~6 (Executivo) | 1 + as do conjunto de autotestes | 8 módulos + 36 autotestes |
| Mês do Card | 0 | **1 (motor inteiro)** | Card |
| Troca de página no Explorador | 1 (refiltra a cada página) | 0 | Explorador |

Cada varredura NC é linear sobre arrays tipados e aloca um `Int32Array(82.176)` (cerca de 330 KB). Estima-se alguns milissegundos por varredura num computador corporativo comum. **O custo total hoje é aceitável**, mas cresce linearmente com cada nova aba ou KPI que chame `ncIdxEscopo`. Os números são estimativas pela leitura do código e devem ser medidos na Etapa 0 com `performance.now()`.

### 10.3 Ganhos esperados com a arquitetura recomendada

| Otimização | Efeito |
|---|---|
| Cache de `selNCEscopoExec(dist, cli, corteVer)` | As cerca de 6 varreduras do Executivo caem para **1** por combinação de filtros. |
| Cache do resultado filtrado do Explorador por assinatura | Paginar e ordenar deixam de refiltrar 82 mil registros. |
| Render preguiçoso guiado por dependências | Mudar a Distribuidora na aba Obras renderiza só Obras; Executivo e Qualidade ficam marcados como sujos. |
| Autotestes fora do caminho da Sensibilidade | Hoje cada clique de sensibilidade roda os 36 testes, que usam sempre o modo oficial e por isso dão o mesmo resultado. Basta rodá-los quando os **dados** mudam. |
| Mês do Card sem motor inteiro (etapa opcional) | Calcular só as colunas mensais elimina um recálculo completo e o efeito colateral D-10. |

**Propagar a Distribuidora global para Regionais, Card e Obras não piora o desempenho:** essas abas filtram conjuntos pequenos (28, 35 e 8.688 itens) e, com render preguiçoso, só são processadas quando visitadas.

### 10.4 Consistência das combinações de filtros

- **Combinações vazias** (Regional sem NC, cliente sem registros na distribuidora): estado vazio explicativo, nunca KPI "0%" que pareça resultado.
- **Escopo × recorte:** um recorte de gráfico é sempre interseção com o escopo atual. Se o clique apontar para fora do escopo (barra de CEA com escopo PA no gráfico de destaque), o sistema pergunta "Mudar o escopo para CEA?" e oferece desfazer, em vez de mudar sozinho (resolve P-06).
- **Navegação entre abas** não recalcula nada: o cache é reaproveitado enquanto a assinatura do estado não muda.

---

## 11. Riscos de regressão

| # | Risco | Prob. | Impacto | Mitigação |
|---:|---|:-:|:-:|---|
| R-01 | Um filtro de escopo passar a alterar valores oficiais (por exemplo, filtrar obras antes do motor) | Baixa | **Crítico** | Barreira do motor (9.6) + autoteste F-01 + comparação do gabarito de 596 células sob combinações de filtros |
| R-02 | Cliente da fiscalização vazar para indicadores oficiais ou para a Conciliação | Média | **Crítico** | Registro com `ignora-por-regra:RN-08/RN-62` + testes F-03 e F-08 |
| R-03 | Data de corte NC passar a alterar fase ou validade | Baixa | Alto | Teste F-04: os arrays `NC.fase` e `NC.val` ficam idênticos byte a byte |
| R-04 | Mês do Card deixar de refletir RN-18 (GO só no mês do controle) | Baixa | Alto | Teste F-05 com mês ≠ `2026-10`: GO mensal vazio com 0 obras |
| R-05 | Sensibilidade começar a afetar Qualidade, GO, Simulador Automático ou Gerador | Baixa | Alto | Teste F-06 com os valores do Anexo A.2 |
| R-06 | Drill-downs existentes deixarem de levar ao recorte esperado | Média | Médio | Inventário dos chamadores de `ncAplicarRecorte` e `abrirExploradorComFiltro` com teste por chamador (contagem esperada de linhas) |
| R-07 | Escopo herdado esvaziar Obras para GO e o usuário achar que é erro | Alta | Médio | Estado vazio explicativo (RN-30) |
| R-08 | Card filtrado perder a linha do Grupo, usada como referência | Média | Baixo | Linha do Grupo fixa e sinalizada como referência |
| R-09 | Usuários habituados aos seletores locais de distribuidora estranharem | Média | Baixo | Manter o seletor local como chip herdado clicável ("Alterar escopo"); nota de versão |
| R-10 | Link ou persistência reabrir a página em modo não oficial | Baixa | Alto | `persistir: false` para Sensibilidade; banner obrigatório |
| R-11 | Cache servir dados velhos após importar uma base ou aplicar o Gerador | Média | Alto | Contadores `dadosVer` e `corteVer` na chave do cache; teste após cada importação |
| R-12 | Migração gradual deixar duas fontes de verdade ao mesmo tempo | Média | Médio | Etapas com adaptador: na transição, os IDs antigos leem e escrevem no *store*, e nunca o contrário |

---

## 12. Plano de implementação em etapas

Cada etapa é entregável e reversível isoladamente, e só começa com a anterior validada. **Nenhuma etapa altera fórmulas, regras ou dados embarcados.**

| Etapa | Escopo | Entregas | Critério de aceite | Esforço relativo |
|---|---|---|---|:-:|
| **0 — Rede de segurança** | Testes antes de mudar | Autotestes F-01 a F-10 (seção 13) rodando sobre o código **atual**; medição com `performance.now()` das ações da tabela 10.2; registro dos valores do Anexo A como referência | Todos os testes passam no código atual, exceto os que documentam P-04, P-05 e P-07, marcados como "falha conhecida" | P |
| **1 — Store e registro (sem mudança visual)** | Infraestrutura | Módulo `Filtros` (estado, `set`, `subscribe`, diff); `FILTROS_DEF` e `MODULOS`; `globalDist`, `globalCli` e `sensitivityMode` migrados; `STATE.globalCli` declarado; `gerarInsights(escopo)` com parâmetro em vez da mutação em `rpColetarDados` (P-12); `NC_TABS` declarado completo (P-13) | A interface é idêntica; P-04 e P-05 passam a ser corrigidos por construção; testes da Etapa 0 verdes | M |
| **2 — Render guiado por dependências e cache** | Desempenho | `marcarSujos` generalizado; seletores com cache (`selNC`, `selNCEscopoExec`, `selObrasEscopo`); autotestes fora do caminho da Sensibilidade; cache do Explorador | Menos varreduras medidas; resultado visual idêntico | M |
| **3 — Propagação do escopo global** | Funcional | Distribuidora global aplicada a Regionais, Card e Obras; `fRegDist`, `fCardDist`, `fObDist` e `ncfDist` viram chips herdados ligados ao *store*; Regional local em cascata com aviso de remoção; estado vazio para GO em Obras; selo "Grupo (referência)" na Qualidade (ou o comportamento definido pelo negócio) | Exemplos da seção 14 funcionando; testes F-01 a F-10 verdes | M |
| **4 — Barra de escopo e linguagem visual** | Visual | Barra de escopo fixa com zonas Escopo, Lente NC e Cálculo; chips; três ações de limpar com alcance explícito; linha "Escopo aplicado" nos cards; controles esmaecidos onde não se aplicam; `sticky` com deslocamento dinâmico (P-16); rótulos sem ambiguidade de Cliente, Mês e Corte | Revisão com usuários-chave; teste de impressão (a barra some no PDF, como hoje a `nc-filterbar`) | M |
| **5 — Recortes e persistência** | Navegação | Camada `recortes` com chips removíveis; regra única de drill-down (P-06); hash da URL para aba, escopo e lentes (opcional) | Todos os chamadores de drill-down testados (R-06) | P–M |
| **6 — Regional global (opcional)** | Funcional | Regional no nível 1 com cascata; comportamento do Executivo conforme decisão de negócio | Decisão D-F2 tomada | M |
| **7 — Mês do Card isolado (opcional; toca a chamada do motor)** | Correção D-10 | Colunas mensais calculadas sem substituir `STATE.resultados` **ou** reexecução preservando `simDeltas` do Gerador | Gabarito de 596 células idêntico; teste F-05 com Gerador aplicado | P |

P = pequeno, M = médio. As Etapas 1 e 2 já entregam a maior parte do valor de engenharia sem mudança visível; a Etapa 3 entrega o valor percebido pelo usuário.

---

## 13. Estratégia de testes e validação das regras de negócio

### 13.1 Testes de invariância (novos, dentro de `executarAutoTestes`)

Convenção: `H(x)` é uma assinatura determinística (a FNV-1a já existe em `computeChecksum`) dos campos oficiais de `STATE.resultados`: aderência, qualidade, notas e Card acumulado de Grupo, distribuidoras e regionais.

| ID | Invariante | Regra protegida | Como testar |
|---|---|---|---|
| **F-01** | Só `sensitivityMode` e `mesReferencia` chegam ao motor | Barreira do motor, RC-01 | Envolver `executarApuracaoJS` num espião durante uma sequência de ações e conferir as chaves recebidas |
| **F-02** | `H(resultados)` não muda com qualquer combinação de escopo, lentes NC e filtros locais (Sensibilidade = Oficial, Mês = referência) | RN-08, 6.1 | Sequência pseudoaleatória com semente fixa de 200 ações; comparar `H` com a referência |
| **F-03** | O Cliente da fiscalização não altera notas, aderência, qualidade nem Card | RN-08 | Para cada grupo de cliente: `H` igual à referência |
| **F-04** | A Data de corte NC altera só `NC.age` e `NC.venc`; `NC.fase` e `NC.val` ficam idênticos byte a byte | 6.1, RN-41, RN-42 | Trocar o corte para 3 datas e comparar arrays |
| **F-05** | O Mês do Card altera só `aderencia_mes`, `obras_mes` e o Δ; acumulados e notas ficam idênticos; GO mensal vazio fora de `2026-10`; com o Gerador aplicado, o ajuste de obras sem P1 continua em vigor depois da troca de mês | 6.1, RN-18, D-10 | Comparar campos antes e depois |
| **F-06** | A Sensibilidade não muda Qualidade, GO, Simulador Automático nem Gerador; Grupo igual ao Anexo A.2 (90,984% / 92,283% / 91,097%) | RN-34, A.2 | Valores de controle |
| **F-07** | Filtros NC não alteram KPIs oficiais do Executivo; a taxa de invalidação ignora a Validade | RN-63 | Comparar KPIs oficiais e taxa de invalidação com Validade em V, I e Todos |
| **F-08** | A Conciliação ignora o Cliente e a Distribuidora globais | RN-62 | Resultado da Conciliação igual com e sem filtros globais |
| **F-09** | Depois de qualquer ação, todo controle espelho mostra o valor do *store* | Consistência (P-04, P-05) | Na mesma sequência de F-02, comparar `select.value` com o estado |
| **F-10** | Todo recorte de drill-down é subconjunto do escopo atual (ou o escopo mudou com confirmação) | P-06 | Para cada chamador de drill-down: índices do recorte ⊆ índices do escopo |

### 13.2 Valores de controle (regressão numérica)

- Gabarito oficial de 596 células com tolerância 1e-10 (já existente), rodado **depois** de uma sequência de mudanças de filtro e do "Voltar ao oficial".
- Anexo A.1 (Grupo: Consolidada **6,95**; PA **2,25**; MA **13,04**), Anexo A.2 (sensibilidade) e Anexo A.4 (NC com corte 02/12/2026: 82.176 / 63.514 / 18.662; vencidos 43.137).
- Novo: valores do Anexo A.4 com **escopo EQTL PA**, registrados na Etapa 0 a partir do código atual, como referência de que a migração não muda o recorte.

### 13.3 Roteiro de validação manual (usuário-chave)

| # | Cenário | Resultado esperado |
|---:|---|---|
| 1 | Selecionar EQTL PA no cabeçalho e percorrer as 16 abas | Regionais: 5 linhas. Card: PA + 5 regionais + Grupo como referência. Obras: só PA. NC: só PA. Simuladores: escopo inalterado até "Usar escopo atual". Auditoria (Conciliação): aviso "não segue filtros globais". |
| 2 | Com PA, conferir a Nota Consolidada de PA no Executivo, em Regionais (consolidado) e no Report | 2,25 nos três: o mesmo valor oficial, sem recálculo |
| 3 | Selecionar Cliente "Tático" | Blocos NC mudam; nota, aderência e qualidade não mudam; selo "NC" visível |
| 4 | Mudar a Data de corte NC para 25/10/2026 | Aging e vencidos mudam; as quantidades por fase no Panorama ficam idênticas |
| 5 | Mudar o Mês do Card para 2026-09 | Só as colunas mensais mudam; GO mensal vazio; ao voltar ao Executivo, nenhum valor mudou |
| 6 | Sensibilidade "Sem zeros" | Banner + chip ⚙ âmbar + selo "NÃO OFICIAL" nos cards dependentes; Qualidade inalterada |
| 7 | "Limpar filtros NC" com PA e Tático ativos | Filtros NC de nível 2 voltam ao padrão (Válidos); **PA e Tático permanecem** (o cliente fica porque é lente do cabeçalho) |
| 8 | "Voltar ao oficial" | Todos os níveis limpos; barra NC sincronizada; Sensibilidade Oficial |
| 9 | Selecionar EQTL GO e abrir Obras | Estado vazio explicativo citando RN-30 |
| 10 | Clicar numa barra do gráfico de Aging (SLA) | Explorador aberto com chip de recorte removível; escopo global inalterado |

---

## 14. Exemplos de uso após a mudança

**Exemplo 1 — Gestor regional do Pará.**
Abre o sistema e escolhe **EQTL PA** na barra de escopo. Aparece o chip "🌐 EQTL PA". Na Visão Executiva vê a Nota Consolidada do PA (2,25) e os blocos NC do PA. Clica em **Regionais**: a tabela já mostra só as 5 regionais do PA, com a linha "Escopo aplicado: 🌐 EQTL PA · 5 de 28 regionais". Filtra a Faixa "Crítica", um filtro local dentro do card. Vai para **Tratamento & SLA**: os dados já são do PA, sem precisar reconfigurar nada. Ao voltar para Regionais, o filtro "Crítica" continua lá.

**Exemplo 2 — Analista de NC focado no cliente Tático.**
Escolhe **Cliente: ◆ Tático** na zona "Lente NC" do cabeçalho. Ao passar o mouse no chip, lê: "Vale para: blocos NC da Visão Executiva, 6 abas NC e seções NC do Report. Não altera notas oficiais (RN-08)." Na barra NC, escolhe **Prioridade P1** e **Fase: Em aberto**. Clica em "Limpar filtros NC": Prioridade e Fase são limpas, e o Cliente Tático permanece, porque pertence ao cabeçalho.

**Exemplo 3 — Conferência oficial antes da divulgação.**
Com PA e Tático ativos, o analista abre **Auditoria → Conciliação**. A seção mostra o aviso "Esta seção não segue os filtros globais (RN-62). Cliente da conciliação: Todos". O resultado é o mesmo de sempre. Ele gera o **Report**: o escopo vem preenchido com PA, e a página informa "Cliente NC: Tático (afeta só as seções de NC)".

**Exemplo 4 — Análise de sensibilidade.**
Ativa "Sem zeros". O chip ⚙ fica âmbar, o banner aparece e os cards de aderência ganham o selo "NÃO OFICIAL". A aba Qualidade não muda. No dia seguinte, ao reabrir a página pelo mesmo link, o escopo PA é restaurado, mas a sensibilidade volta para **Oficial**.

**Exemplo 5 — Drill-down.**
Na Visão Executiva (escopo PA), clica na faixa "50–85%" do histograma de aderência. Abre a aba Obras com o chip "Recorte: aderência 50–85% (do histograma)", e o escopo PA continua aplicado. Fechar o chip remove só o recorte.

---

## 15. Decisões que dependem da área de negócio

| ID | Pergunta | Opções | Recomendação técnica |
|---|---|---|---|
| **D-F1** | Os KPIs "Passivo Total", "Concentração no PA" e "Meta-Solver Grupo" da Qualidade devem seguir o escopo? | (a) Manter Grupo com selo "referência"; (b) usar os valores oficiais da unidade selecionada (`distIndex`, sem recálculo), com "Concentração" reinterpretada como "participação do escopo no passivo do Grupo" | (b), por coerência. Exige atualizar a seção 6.1 das regras. |
| **D-F2** | A Regional deve ser global (nível 1)? Se sim, o que o Executivo mostra com uma regional selecionada? | (a) Só destacar; (b) KPIs da regional, usando os valores já apurados em `regionais` | Começar com (a) na Etapa 6 e avaliar (b) depois |
| **D-F3** | Clique em gráfico fora do escopo atual | (a) Pedir confirmação e oferecer desfazer; (b) mudar sem perguntar, como o NC faz hoje; (c) bloquear | (a) |
| **D-F4** | O Card filtrado mantém a linha do Grupo? | Sim, como referência / Não | Sim, sinalizada |
| **D-F5** | Persistir escopo e lentes no link e ao recarregar? | Sim / Não | Sim para escopo e lentes; **nunca** para a Sensibilidade |
| **D-F6** | A Conciliação deve continuar isolada dos filtros globais? | Sim (RN-62) / Herdar a distribuidora | Sim. O valor padrão "Todos" é tema de D-21, já em aberto. |
| **D-F7** | Os Simuladores devem herdar o escopo automaticamente? | Semente na primeira abertura / Herdar sempre / Nunca | Semente + botão "Usar escopo atual" |

---

## Recomendação final

**Adotar o Cenário C, "Escopo, Lentes e Parâmetros", com estado único e registro declarativo, implantado em etapas, começando pela rede de testes.**

**Por que é superior:**

1. **Resolve a dor relatada.** Uma Distribuidora escolhida uma vez vale em Executivo, Regionais, Qualidade, Card, Obras e NC.
2. **Não promete o que as regras proíbem.** Cliente, Corte, Sensibilidade e Mês do Card ganham alcance declarado e visível, em vez de "valer para tudo" como no Cenário A.
3. **Elimina por construção** os bugs de sincronização encontrados (P-04 a P-07), que a abordagem B, sem fonte única, tende a repetir.
4. **Usa a stack atual.** JavaScript puro, sem framework e sem *build*, generalizando um padrão que o módulo NC já usa bem (índices em cache e render preguiçoso).
5. **Torna a proteção dos indicadores verificável:** a barreira do motor e os testes F-01 a F-10 transformam "filtros não alteram a apuração oficial" de convenção em regra testada.

**Cuidados indispensáveis:**

- **A Etapa 0 (testes de invariância e valores de referência) vem antes de qualquer refatoração.**
- Nenhum filtro de escopo pode filtrar obras antes do motor. Escopo **seleciona** unidades já apuradas.
- Cliente da fiscalização, Corte NC e Mês do Card mantêm exatamente os alcances da seção 6.1 das regras e da matriz 4.1.
- Conciliação e Gerador continuam isolados (RN-62, RN-53).
- A Sensibilidade nunca é persistida e sempre exibe a sinalização "não oficial".
- O gabarito de 596 células e os valores dos Anexos A.1, A.2 e A.4 são conferidos ao fim de cada etapa.

---

## 16. Status da implementação

Implementação em 18/12/2026, em `public/index.html`. Fórmulas, regras de apuração e dados embarcados não foram alterados.

### 16.1 O que foi feito

| Etapa | Situação | O que mudou |
|---|---|---|
| 0 — Rede de segurança | Feita | 8 autotestes novos (F-01, F-02, F-04 a F-09) na suíte existente, que passou de 36 para 44 testes. Todos passam com a base embarcada. |
| 1 — Estado único | Feita | Objeto `FILTROS` (escopo, lente NC, sensibilidade). `STATE.globalDist`, `globalCli` e `sensitivityMode` viraram acessores desse objeto. Setters `setEscopoDist`, `setLenteCli`, `setSensibilidade` e a orquestração `aoMudarFiltros`. A barra NC lê Distribuidora e Cliente do estado, e não do DOM. `opcoesDoMotor` é a única montagem das opções do motor. `gerarInsights(escDist)` recebe o escopo como parâmetro. `NC_TABS` declarado completo. |
| 2 — Render preguiçoso e cache | Feita | Abas de indicadores marcadas como "sujas" e renderizadas só quando visíveis (`IND_SUJO`). Cache dos índices NC do escopo (`ncIdxEscopo`) e do resultado do Explorador de Defeitos. |
| 3 — Propagação do escopo | Feita | A Distribuidora global vale em Regionais, Card (com a linha do Grupo fixa como referência) e Obras. Os seletores locais de Distribuidora espelham o escopo global. Regional incompatível é removida com aviso. GO em Obras mostra o aviso da RN-30. Qualidade sinaliza os KPIs do Grupo como referência. Simuladores recebem o escopo só na primeira visita, com botão "Usar escopo do cabeçalho". |
| 4 — Barra de escopo | Feita | Cabeçalho em três zonas (🌐 Escopo, 🔎 Lente NC com o chip do Corte NC, ⚙ Cálculo), fixo na rolagem com deslocamentos calculados. Chips dos filtros ativos com "×". Zonas esmaecidas onde não se aplicam, com a explicação na dica. Linha "Escopo aplicado" em Regionais, Card e Obras. Selo RN-62 na Conciliação. |
| 5 — Recortes e endereço | Parcial | Um recorte de gráfico só muda o escopo global quando aponta para outra distribuidora, e então mostra "Desfazer". O endereço guarda aba, distribuidora e grupo de cliente. A camada formal de chips de recorte (seção 9.2) não foi feita. |
| 6 — Regional global | Não feita | Depende da decisão D-F2. |
| 7 — Mês do Card | Feita (correção mínima) | `recalcularCardMes` usa `opcoesDoMotor`: o ajuste do Gerador aplicado não se perde mais ao trocar o mês (D-10). O motor continua sendo reexecutado inteiro. |

### 16.2 Decisões adotadas por padrão

A seção 15 previa decisões da área de negócio. Foram adotadas as opções mais conservadoras:

| ID | Opção adotada |
|---|---|
| D-F1 | (a) KPIs do Grupo na Qualidade mantidos, com selo "Grupo · referência" e aviso. |
| D-F3 | (a) Recorte que muda o escopo avisa e oferece desfazer. |
| D-F4 | Linha do Grupo fixa no Card, marcada como referência. |
| D-F5 | Escopo e grupo de cliente no endereço. Sensibilidade e cliente individual (`C:`) nunca são gravados. |
| D-F6 | Conciliação isolada. |
| D-F7 | Semente na primeira visita + botão "Usar escopo do cabeçalho". |

### 16.3 Mudanças de comportamento visíveis

- "Limpar filtros NC" não limpa mais o Cliente da fiscalização (corrige P-04).
- "Voltar ao Oficial" limpa também os filtros NC e restaura a data de corte padrão, e a barra NC fica sincronizada (corrige P-05).
- O seletor de Distribuidora do Card perdeu a opção "GRUPO EQUATORIAL", porque a linha do Grupo passou a aparecer sempre.
- Os autotestes continuam rodando a cada troca de sensibilidade (a otimização da seção 10.3 não foi aplicada, para não mudar o momento em que o selo de testes é atualizado).

### 16.4 Validação

Roteiro automatizado executado no Edge sem interface, com a base embarcada:

| Verificação | Resultado |
|---|---|
| Autotestes | 44/44 |
| Nota Consolidada do Grupo | 6,9534 (Anexo A.1: 6,95) |
| Aderência do Grupo em "Sem zeros" | 92,283% (Anexo A.2) |
| Escopo EQTL PA | Regionais 5 linhas; Card 7 (PA, 5 regionais e Grupo); Obras 1.565 (Anexo A.1); NC 28.577 registros, todos do PA |
| Assinatura dos resultados oficiais | Idêntica após escopo, cliente, corte NC, mês do Card, "Voltar ao Oficial" e retorno ao modo Oficial |
| Link `#aba=ncsla&dist=EQTL%20PI&cli=G:TAT` | Abre a aba SLA com PI e Tático aplicados |
| Erros de JavaScript | Nenhum |

### 16.5 Documentação a atualizar

- `REGRAS_DE_APURACAO.md` 8.4 cita 36 autotestes; agora são 44.
- `REGRAS_DE_APURACAO.md` 6.1 descreve o alcance da Sensibilidade de forma mais estreita que o código (seção 5.4 deste documento).
- `REGRAS_DE_APURACAO.md` D-10 foi corrigido no código.

