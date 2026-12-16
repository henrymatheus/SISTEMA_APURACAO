# Mapeamento completo do sistema

**Levantamento estático do código:** 15/12/2026  
**Escopo:** análise e documentação. Nenhuma funcionalidade, configuração ou dado foi alterado; o aplicativo não foi executado e nenhum arquivo de base foi importado.

> **Conclusão executiva: NÃO APTO PARA DEPLOY público no estado atual.** A interface pode ser servida como conteúdo estático, mas o HTML contém dados operacionais completos e não há autenticação ou controle de acesso. Publicá-lo sem uma barreira de acesso exporia as bases a qualquer pessoa com acesso ao arquivo. A preparação de deploy não foi realizada.

## 1. Visão geral do sistema

O projeto é o **Sistema de Apuração de Indicadores & Não Conformidades v4.0**, uma aplicação de navegador em português para análise da fiscalização de obras do Grupo Equatorial. Compara resultados oficiais de aderência e qualidade (dados SISCO/PROGEO) e permite analisar defeitos/Não Conformidades (NC) do SISCO, importar bases locais, simular cenários e gerar relatórios.

O sistema está integralmente concentrado em um arquivo HTML de aproximadamente 2,39 MB, contendo CSS, JavaScript, interface, dados da apuração e um payload NC comprimido. Não há estrutura de aplicação backend/frontend separada.

### Escopo e método

- Inventariados todos os itens visíveis na raiz e pesquisado o conteúdo do único arquivo de projeto encontrado.
- O levantamento é estático: descreve o código presente, não confirma a execução em navegadores, a exatidão dos resultados para bases futuras ou a configuração de qualquer conta Vercel.
- O conjunto de dados embarcado declara referência **2026-10**, data-base **19/11/2026**, 8.688 obras compactadas, sete distribuidoras, 28 combinações distribuidora/regional e 82.176 registros NC. Estes números são os declarados no payload do arquivo, não resultados recalculados nesta análise.
- As informações de credenciais, tokens ou valores secretos não foram incluídas neste documento.

## 2. Objetivo e escopo

O código cobre:

- Apuração e apresentação de indicadores de obras, qualidade, aderência, passivo, metas e comparações.
- Importação de planilhas, CSV e snapshots JSON diretamente no navegador.
- Análise de NC com classificação, fluxo, prazos, responsáveis, parceiros, fiscalização e cruzamentos.
- Cenários de simulação, auditoria, validação e geração de relatórios para exportação.

Não foram encontrados no projeto: API própria, aplicação de servidor, serviço de autenticação, rotina de implantação, processamento remoto, banco de dados de servidor ou interface com endpoint de negócio.

## 3. Stack tecnológica

| Camada | Tecnologia identificada | Evidência |
|---|---|---|
| Interface | HTML5 sem framework; CSS próprio embutido | `sistema_apuracao_indicadores_equatorial_v4_0.html`, `<style>` e marcação HTML |
| Lógica | JavaScript executado no navegador, sem módulos ou compilação identificados | `<script>` embutido; estado `STATE`, `NC`, `SA` e `GEN` |
| Gráficos | SVG gerado pelo próprio código | `render*`, `svgOpen`, módulos de gráficos |
| Leitura/gravação XLSX | SheetJS 0.20.3 carregado de CDN; leitor/gravador `MiniXLSX` incorporado como alternativa | linha 1697; bloco `MiniXLSX` a partir da linha 7298 |
| Persistência | `localStorage` para preferência e IndexedDB para bases/histórico no navegador | `persistenciaAtiva`, `idbAbrir`, linhas 7603–7625 |
| Arquivos | `FileReader`, `Blob`, links de download e impressão do navegador | módulos de importação/exportação |
| Implantação atual | Não identificada | Não há manifestos ou configurações de infraestrutura na raiz |

O arquivo declara `lang="pt-BR"`, codificação UTF-8, metadados de viewport e CSS responsivo próprio. Não foram localizados TypeScript, React, Vue, Angular, Node.js, Python ou outro runtime de servidor.

## 4. Arquitetura geral

### Modelo de execução

1. O navegador recebe o HTML e interpreta CSS e JavaScript.
2. O script lê o JSON do elemento `embedded-data`, expande as obras compactadas e prepara a base NC gzip/base64.
3. O motor de apuração calcula agregações e pontuações localmente.
4. As abas são renderizadas no DOM; a navegação é feita pela função `switchTab`, sem rotas de URL.
5. Arquivos selecionados pelo usuário são lidos e processados na memória do navegador.
6. Conforme a preferência local, cópias das bases e do histórico do gerador podem ser guardadas em IndexedDB.
7. Exportações são criadas no cliente como CSV, JSON, XLSX, HTML, EML, PNG ou conteúdo para impressão/PDF.

### Componentes de alto nível

- **Interface:** cabeçalho, navegação por abas, filtros globais, paineis, modal de relatório e drawer de raio-X.
- **Dados-base:** `RAW_EMBEDDED`, com hierarquia, parâmetros, gabaritos, regras, dicionários e registros compactados.
- **Estado da apuração:** `STATE`, incluindo bases de obra, parâmetros, resultados, filtros, auditoria e cenários.
- **Motor de indicadores:** `executarApuracaoJS`, `calcularNota`, `calcularQualidade`, `calcularMetaSolver`.
- **Motor de NC:** `NC`, `ncPrepararBase`, `ncFiltrar`, `ncAgrupar` e renderizadores.
- **Importação/persistência:** `BASES_DEF`, `importarArquivos`, `ingerirIndicador`, `idbSalvar`.
- **Módulos analíticos auxiliares:** `SA` (simulador automático), `GEN` (gerador automático de notas) e `RP` (report).

### Fluxo de inicialização

No final do HTML, o código chama `restaurarBaseEmbarcada(false)`, `ncBoot()` e `iniciarCentralBases()`. `ncBoot()` descompacta/prepara a base NC sem bloquear a apuração principal e, em seguida, tenta reaplicar bases salvas no navegador. A importação central também registra eventos de `drop` na página. Esses caminhos foram lidos no código; não foram executados nesta etapa.

## 5. Estrutura de diretórios

Estrutura observada na raiz:

```text
SISTEMA_FISCALIZACAO\
├── sistema_apuracao_indicadores_equatorial_v4_0.html
└── MAPEAMENTO_COMPLETO_SISTEMA.md   (este documento)
```

No momento do inventário, a raiz continha somente o HTML. Não foram encontrados subdiretórios do projeto. Dependências de build, arquivos `.env`, migrações, diretórios de upload, testes externos ou arquivos de configuração Vercel não foram identificados. A configuração Vercel não foi criada.

### Organização interna do HTML

| Trecho aproximado | Conteúdo |
|---|---|
| Linhas 1–503 | Metadados e CSS |
| Linhas 505–1685 | Cabeçalho, filtros, 16 paineis, modal e drawer |
| Linha 1690 | JSON da apuração embarcada |
| Linha 1693 | NC embarcada em gzip/base64 |
| Linha 1697 | Script CDN opcional SheetJS 0.20.3 |
| Linhas 1699–10201 | JavaScript da aplicação, motores, importação, persistência e relatórios |

Os números são referências de leitura do arquivo e podem mudar se o conteúdo for editado.

## 6. Mapeamento de módulos

| Módulo/código | Responsabilidade |
|---|---|
| Utilitários, aproximadamente linhas 1702–1970 | Escape HTML, normalização, parse numérico/data, aliases, cálculo de nota e formatação |
| Estado e apuração, linhas 1972–2515 | `RAW_EMBEDDED`, `STATE`, cálculo por regional/distribuidora/grupo, Card e série mensal |
| Visualizações de indicadores, linhas 2516–4130 | Executivo, regionais, qualidade, Card, obras, simulador What-if, auditoria |
| Importação e exportação básica, linhas 4131–4703 | Leitura CSV/XLSX/JSON e geração de CSV/snapshot/Excel |
| Renderização protegida, linhas 4704–4822 | Ações delegadas, tooltips, `safeRender`, logging e fallback gzip |
| Não Conformidades, linhas 4823–7292 | Classificação, dados, filtros, Pareto, SLA, parceiros, scorecard, conciliação e testes |
| Leitor/gravação XLSX, linhas 7293–7582 | `MiniXLSX`, parser ZIP/XML e exportação XLSX simplificada |
| Central de importação, linhas 7583–8507 | Identificação de bases, validação, fusão, IndexedDB e histórico |
| Report executivo, linhas 8508–8971 | Relatório HTML, impressão/PDF, e-mail `.eml` e clipboard |
| Responsabilidade por área, linhas 8972–9211 | Agrupamento de status fiscal por área |
| Raio-X, linhas 9212–9368 | Exportação de ficha para PNG e HTML imprimível |
| Simulador automático, linhas 9369–9625 | Planos e alavancas físicas por regional |
| Gerador automático, linhas 9626–10200 | Recalcular marcações com as bases NC/fiscalização e série histórica |

Não existem classes, controllers, services ou models organizados em arquivos separados. As entidades são objetos e arrays JavaScript.

## 7. Funcionalidades identificadas

**Contagem:** 16 abas principais mais dois recursos transversais listados abaixo = **18 grupos funcionais**. As funções citadas estão no arquivo HTML indicado acima. O código não implementa autorização por funcionalidade; todas as funções são acessíveis a quem abre a página.

### 7.1 Visão Executiva — `tab-executivo`

- **Objetivo/como funciona:** sumariza notas, indicadores, distribuidoras/regionais, evolução, ranking, alertas e KPIs de NC. Funções representativas: `renderExecutivo`, `renderInsights`, `renderRanking`, `renderExecNCKpis`, `renderDumbbell`.
- **Entrada/processamento:** estado atual da apuração, parâmetros, filtro global de distribuidora/cliente, NC e data de corte; reúne agregações e identifica situações de atenção.
- **Saída/dependências:** cards, tabelas, gráficos SVG, alertas clicáveis, scorecard (`renderScorecard`) e navegação para detalhamentos, simulador e abas NC.
- **Regras/validação/erros:** cores e classificações seguem limites da apuração e do scorecard; NC indisponível gera aviso. Não exige permissão ou login. Falhas de renderização passam por `safeRender` e entram no log.
- **Limitações:** depende das bases carregadas; cliente da fiscalização afeta as métricas NC, não os indicadores oficiais.

### 7.2 Regionais — `tab-regionais`

- **Objetivo/como funciona:** ordena, filtra e compara as 28 unidades da hierarquia oficial. Funções: `renderRegionaisTable`, `sortRegionais`.
- **Entrada/processamento:** resultados do motor e filtro por distribuidora/regional.
- **Saída/dependências:** tabela de notas e indicadores; aciona drawer/raio-X, explorador e simuladores.
- **Regras/validação/erros:** hierarquia de referência vem de `RAW_EMBEDDED.hierarquia`; unidades sem resultado podem não ter nota. Sem permissão específica. Erros de render são registrados.
- **Limitações:** filtros refletem somente a base atualmente em memória.

### 7.3 Qualidade & Passivo — `tab-qualidade`

- **Objetivo/como funciona:** acompanha percentual sem P1, defeitos apontados/tratados/pendentes e dimensões Pareto. Função: `renderQualidadeTab`.
- **Entrada/processamento:** totais por regional e complementos de defeitos.
- **Saída/dependências:** KPIs, tabelas e acesso ao raio-X, explorador e simulador.
- **Regras/validação/erros:** qualidade combina percentual sem P1 e percentual de defeitos tratados conforme pesos ativos; passivo não fica abaixo de zero no cálculo apresentado. Sem permissão específica.
- **Limitações:** defeitos dependem de complementos importados ou embarcados, não de uma API atualizada.

### 7.4 Card de Metas — `tab-card`

- **Objetivo/como funciona:** exibe os 35 indicadores do Card com aderência acumulada e mensal, cobertura e status. Funções: `renderCardTable`, `recalcularCardMes`.
- **Entrada/processamento:** `STATE.resultados.card_de_metas`, mês selecionado, distribuidora, status e texto de pesquisa.
- **Saída/dependências:** tabela e filtro global/local.
- **Regras/validação/erros:** status usa mínimo/meta/desafio da aderência. Para GO, o dado mensal só é apresentado quando existe override compatível com o mês; caso contrário sinaliza ausência.
- **Limitações:** dependência explícita de dado de origem para Goiás em meses sem override; não infere valor faltante.

### 7.5 Explorador de Obras — `tab-obras`

- **Objetivo/como funciona:** pesquisa, filtra, pagina, ordena e exporta recortes de obras. Funções: `filtrarObras`, `sortObras`, `abrirExploradorComFiltro`.
- **Entrada/processamento:** origem, PEP/texto, distribuidora, regional, mês, programa, safra, status, cliente, P1, nota, faixa de aderência e filtro de auditoria.
- **Saída/dependências:** tabela granular e CSV do recorte; permite abrir pelo drawer e por outros paineis.
- **Regras/validação/erros:** filtros são aplicados em memória; página padrão de 50 linhas. Sem controle de acesso.
- **Limitações:** quantidade de filtros e resultado dependem das colunas reconhecidas na importação.

### 7.6 Panorama NC — `tab-ncpanorama`

- **Objetivo/como funciona:** apresenta ciclo de vida, totais, evolução, mapas e cortes de NC. Funções: `renderNCPanorama`, `ncTotal`, `ncAgrupar`.
- **Entrada/processamento:** registros NC, filtros partilhados de distribuidora, regional, validade, prioridade, natureza, categoria, fase, cliente, parceiro, fiscalizadora e período.
- **Saída/dependências:** KPIs e gráficos que levam a recortes no explorador; compartilha o filtro de cliente com o Executivo.
- **Regras/validação/erros:** separa registros válidos/inválidos e resolvidos/abertos segundo as fases definidas no módulo NC.
- **Limitações:** precisa da base NC; cliente só é habilitado após carregar/cruzar a base de fiscalização.

### 7.7 Classificação & Pareto — `tab-ncpareto`

- **Objetivo/como funciona:** agrupa NC por dimensão e métrica, produz Pareto e classes ABC. Funções: `renderNCPareto`, `ncPareto`, `classificarNaturezaIdx`.
- **Entrada/processamento:** filtros NC, dimensão selecionada, métrica, limites de exibição e pesos P1/P2/P3 ajustáveis.
- **Saída/dependências:** gráfico, tabela, matriz categoria × prioridade, top tipos e atalhos para explorador.
- **Regras/validação/erros:** ordenação decrescente; classe A até 80% acumulados, B até 95%, C restante; classificação de natureza usa regras ordenadas e fallback para Equipamentos/Padrão de Entrada.
- **Limitações:** a classificação textual depende de palavras-chave e prioridade/categoria nos dados.

### 7.8 Tratamento & SLA — `tab-ncsla`

- **Objetivo/como funciona:** mostra estoque aberto, vencimentos, aging, fluxo, ciclo e distribuição regional. Funções: `renderNCSla`, `ncRecalcularAging`.
- **Entrada/processamento:** datas de cadastro/fiscalização, vencimento, liberação, situação e data de corte selecionada.
- **Saída/dependências:** KPIs, faixas de aging, tabela por regional e recortes para o explorador.
- **Regras/validação/erros:** SLA de 30/60/90 dias para P1/P2/P3; vencido quando em aberto com vencimento anterior à data de corte; aging usa cadastro ou, se ausente, fiscalização. Resolvidos usam data de liberação quando existente.
- **Limitações:** registros sem datas não entram em todas as métricas de duração; a data de corte altera os indicadores derivados.

### 7.9 Parceiros & Fiscalização — `tab-ncparceiros`

- **Objetivo/como funciona:** compara parceiros e empresas fiscalizadoras por volume, densidade, resolução e invalidação. Funções: `renderNCParceiros`, `ncSortParc`.
- **Entrada/processamento:** parceiro, fiscalizadora, PEP, validade, fase e NC filtradas.
- **Saída/dependências:** KPIs, dispersão, tabelas e links para recortes no explorador.
- **Regras/validação/erros:** volume mínimo configurável para exibição; alguns indicadores de destaque consideram amostras mínimas (por exemplo, 30 obras para densidade e 50 registros para um corte de fiscalizadora).
- **Limitações:** métricas são descritivas e não implementam avaliação contratual ou decisão automática.

### 7.10 Responsabilidade por Área — `tab-ncresp`

- **Objetivo/como funciona:** agrega o status fiscal em áreas responsáveis. Funções: `ncAreaDoStatus`, `ncArea`, `renderNCResp`.
- **Entrada/processamento:** `IDSTATUSFISCAL` e escopo (estoque aberto ou recorte).
- **Saída/dependências:** contagens e detalhes por área, com atalhos para explorar.
- **Regras/validação/erros:** mapa estático `NC_SF_AREA`; status vazio ou desconhecido vai para “Não mapeado”.
- **Limitações:** o mapa foi anotado no código como definido pela gestão em 09/12/2026; alterações futuras do SISCO exigem revisão manual.

### 7.11 Explorador de Defeitos — `tab-ncexplorer`

- **Objetivo/como funciona:** busca e pagina os registros NC com filtros e detalhes. Funções: `ncExpFiltrados`, `ncExpPage`, `ncAbrirDrawerDefeito`, `ncAbrirDrawerObra`.
- **Entrada/processamento:** filtros NC e texto livre, dimensões, datas/aging, prioridade e vinculação PEP.
- **Saída/dependências:** lista detalhada e drawer com dados do defeito/obra; exportação CSV.
- **Regras/validação/erros:** filtro padrão de validade e recortes disparados por gráficos são preservados conforme ação.
- **Limitações:** depende de NC preparada e da associação da obra ao PEP; PEP não encontrado pode ficar fora do universo de indicador.

### 7.12 Bases & Importação — `tab-bases`

- **Objetivo/como funciona:** importa e valida bases IND, ANT, NC e FISC, expõe histórico e permite restaurar dados embarcados. Funções: `importarArquivos`, `detectarTipoBase`, `ingerirIndicador`, `ncConstruirPayloadDeLinhas`, `ncMontarFiscPayload`.
- **Entrada/processamento:** XLSX/XLSM, CSV/TXT e snapshot JSON. Os arquivos são lidos no navegador; o código não os envia a um servidor próprio.
- **Saída/dependências:** atualiza estado, executa nova apuração, registra resultados/avisos e opcionalmente persiste IndexedDB.
- **Regras/validação/erros:** reconhece bases pelo conteúdo/cabeçalhos; arquivo XLS legado `.xls` é rejeitado; importação FISC requer NC carregada; ordem de processamento é IND → ANT → NC → FISC; duplicidades NC mantêm a última ocorrência por ID; PEP duplicado em obras prioriza SISCO e, depois, data mais recente.
- **Permissões:** sem autenticação/autorização. O usuário do navegador pode importar/restaurar dados.
- **Limitações:** layouts novos podem não ser reconhecidos; bases parciais podem mesclar distribuidoras e meses diferentes; dados salvos dependem daquele navegador/origem.

### 7.13 Gerador Automático de Notas — `tab-gerador`

- **Objetivo/como funciona:** reavalia defeitos do universo mestre conforme NC e fiscalização atuais, calcula impacto nos indicadores e mantém série histórica local. Funções: `genGerar`, `genCiclo`, `genRegistrarPonto`, `genAplicarNoSistema`.
- **Entrada/processamento:** base mestre com marcações, NC, relatório de fiscalização e, quando aplicável, status SAP e datas.
- **Saída/dependências:** contagem de defeitos que entram/saem/tratam, notas geradas, tendências e CSV; pode aplicar resultado no `STATE`.
- **Regras/validação:** o código exige base mestre com universo de defeitos; considera validade, cliente Tático, vencimento anual, situação corrigida/justificada, devolução de campo e status SAP. Os prazos são 30/60/90 dias por prioridade; conclusão e status podem vir do relatório de fiscalização. ID de NC acima do maior ID mestre pode ser avaliado como novo.
- **Limitações/erros:** relatório NC anterior ao corte da base mestre gera prévia; sem fiscalização alguns registros não são avaliados; erro é registrado no log. O histórico tem limite de 120 pontos e é armazenado localmente.

### 7.14 Simulador Automático — `tab-simauto`

- **Objetivo/como funciona:** calcula esforço estimado por regional para meta/desafio e aplica planos automáticos ou ajuste manual. Funções: `saNecessidade`, `saAplicarPlano`, `saRodar`.
- **Entrada/processamento:** resultados oficiais e ajustes de defeitos tratados, obras com aderência corrigida a 100% e obras adicionais sem P1.
- **Saída/dependências:** notas simuladas, esforço por alavanca, potencial de retorno e CSV.
- **Regras/validação:** usa o mesmo motor oficial; alavancas limitadas a pendentes, obras corrigíveis e obras com P1; informa quando a meta é inviável apenas com as alavancas disponíveis.
- **Limitações:** é simulação, não altera os dados-fonte; uma nova importação recria o simulador do zero.

### 7.15 Simulador What-if e Cenários — `tab-simulador`

- **Objetivo/como funciona:** varia percentuais de defeitos tratados, obras sem P1 e aderência por escopo; permite presets e até três cenários no comparador. Funções: `obterResultadoSimulacaoAtual`, `runSimulador`, `salvarCenarioSim`.
- **Entrada/processamento:** escopo, regional, deltas, faixas e pesos ajustáveis.
- **Saída/dependências:** resultados oficiais versus simulados por distribuidora/grupo e cenários guardados na memória da sessão.
- **Regras/validação:** exige mínimo < meta < desafio para cada eixo; as alterações são limitadas ao intervalo 0–100% pelo motor.
- **Limitações:** cenários salvos não são enviados a servidor e não são persistidos pelo IndexedDB.

### 7.16 Auditoria & Testes — `tab-auditoria`

- **Objetivo/como funciona:** apresenta anomalias, log da sessão, regras, cascatas e auto-testes. Funções: `renderAuditoriaERegras`, `executarAutoTestes`, `ncMontarQualidadeDados`.
- **Entrada/processamento:** bases e cálculos correntes.
- **Saída/dependências:** alertas por severidade, inconsistências, testes e trilha de eventos local.
- **Regras/validação:** os testes verificam regras de pontuação, parsers, datas, escapes HTML, invariantes, reconciliações e módulos NC/cliente.
- **Limitações:** log é em memória e limitado a 100 eventos; não é trilha de auditoria central, imutável nem compartilhada. Testes internos não equivalem a suíte externa ou teste de segurança.

### 7.17 Relatório Executivo (recurso transversal)

- **Objetivo/como funciona:** compõe relatório para Grupo ou distribuidora e permite escolher seções. Funções: `rpColetarDados`, `gerarReportHTML`, `gerarEmailHTML`, `rpBaixarHTML`, `rpBaixarEML`, `rpVisualizar`.
- **Entrada/processamento:** estado atual, filtros/escopo, comentário, saudação, destinatários e seções.
- **Saída/dependências:** HTML, impressão/Salvar como PDF, rascunho `.eml` com anexo HTML e corpo HTML copiado.
- **Regras/validação:** exige ao menos uma seção e avisa quando modo de sensibilidade está ativo; não envia e-mail.
- **Limitações:** impressão depende do navegador/pop-ups; destinatários são metadados do arquivo EML local, sem serviço de envio.

### 7.18 Raio-X Auditável (recurso transversal)

- **Objetivo/como funciona:** exporta o conteúdo do drawer em PNG ou documento HTML imprimível. Funções: `rxMontarFicha`, `rxGerarPNG`, `rxExportarPNG`, `rxExportarPDF`.
- **Entrada/processamento:** drawer selecionado, contexto e resultados da apuração.
- **Saída/dependências:** PNG baixável/copiável ou HTML para imprimir/salvar em PDF.
- **Regras/validação:** exige drawer aberto; remove botões/ações do conteúdo exportado.
- **Limitações:** PNG depende de SVG `foreignObject`, Canvas e capacidades do navegador; PDF é via janela/impressão, não geração de PDF no servidor.

### Recursos transversais adicionais

O cabeçalho oferece snapshot JSON, Excel e impressão da página. A Central de Importação oferece exportações CSV e permite restaurar dados embarcados. Não foi identificada exportação ou upload para armazenamento remoto.

## 8. Regras de negócio

### 8.1 Implementadas no código

1. **Notas por faixa:** `calcularNota` retorna nulo para dado ausente; abaixo do mínimo retorna 0; mínimo até meta interpola de 1 a 10; meta até desafio interpola de 10 a 15; no/ acima do desafio limita em 15. Exige `mínimo < meta < desafio`.
2. **Parâmetros embarcados:** aderência 85%/90%/98%; qualidade 60%/70%/80%; qualidade usa 60% sem P1 + 40% defeitos tratados; nota consolidada usa 50% nota aderência + 50% nota qualidade. Importações podem carregar outros pesos/faixas.
3. **Aderência elegível:** obras SISCO com NOTA preenchida e valor de aderência não nulo. Não inclui PROGEO no denominador de aderência. Modos de sensibilidade podem excluir zeros ou fallback de 15/10, explicitamente não oficiais.
4. **Deduplicação de obra:** por PEP, prioriza origem SISCO sobre PROGEO; dentro da mesma prioridade escolhe data mais recente.
5. **Normalização:** texto em maiúsculas sem diacríticos; aliases de distribuidora são aplicados. Programa/safra podem ser extraídos do PEP por padrão textual.
6. **Sem defeitos apontados:** em regional sem obras, qualidade é nula; na regra regional de qualidade, se existem obras e nenhum defeito apontado, percentual de defeitos tratados é 100%. Nos consolidados, o cálculo passa `regraZeroDef100=false`, podendo não produzir qualidade quando não há apontados.
7. **Hierarquia oficial:** cálculos percorrem as 28 combinações embarcadas; sete distribuidoras são consolidadas, depois o Grupo. Aderência consolidada é média ponderada por número de obras elegíveis, não média simples das médias regionais.
8. **Overrides:** há override específico de Goiás e override de aderência mensal do Card para alguns meses. O código preserva aviso/ausência se não existir valor compatível.
9. **Card de Metas:** apresenta cobertura (obras elegíveis / SISCO), aderência acumulada e mensal; mês e status são filtráveis.
10. **Cliente NC:** vínculo primário por NOTA do defeito = NOTA PROJ da fiscalização; reserva por PEP só quando há um único cliente para aquele PEP. Notas duplicadas usam a linha de fiscalização com conclusão mais recente. Grafias novas de cliente são agrupadas como Outros e sinalizadas.
11. **Fases NC:** validade e status classificam defeito inválido; corrigido/capitalizado ou justificado são resolvidos; juizado, fiscalizadora e contestação têm fases próprias; demais estados intermediários contam como tratamento em aberto.
12. **SLA NC:** 30/60/90 dias para P1/P2/P3; a data de corte controla aging e vencimento. Faixas de aging: 0–30, 31–60, 61–90, 91–180 e acima de 180 dias.
13. **Natureza de defeito:** classificador ordenado por regras de texto/categoria, com oito grupos e fallback para equipamento/padrão.
14. **Pareto:** classe ABC usa acumulados de 80% e 95%; pesos padrão configurados no formulário são 5/3/1/0 para P1/P2/P3/N-I.
15. **Cenários:** o What-if limita percentuais simulados a 0–100 e valida ordenação das faixas; simulador automático limita alavancas a quantidades calculadas disponíveis.
16. **Importação:** base parcial de obras substitui distribuidoras identificadas e mantém as demais; essa composição pode combinar meses. Snapshots não incluem as linhas NC, que precisam ser reimportadas.

### 8.2 Parcialmente implementadas ou com ressalvas

- A trilha de auditoria e assinaturas são locais. Checksum FNV-1a é determinístico, mas amostra no máximo cerca de 400 obras e não é hash criptográfico nem prova de autenticidade.
- Existem testes internos e comparações contra gabarito; não há execução CI, cobertura de código ou teste de ponta a ponta encontrado.
- Persistência local é opcional, mas habilitada por padrão quando a preferência não pode ser lida; disponibilidade e retenção dependem do navegador.
- Validação de importação identifica cabeçalhos, alerta colunas ausentes e audita várias anomalias, mas não constitui contrato de schema versionado nem validação no servidor.
- O relatório informa “confidencial/uso interno”, mas isso não protege os dados publicados ou baixados.

### 8.3 Regras/controles necessários, mas não implementados neste projeto

Não foram encontrados mecanismos para autenticação, contas, recuperação de senha, perfis, autorização por papel, controle de tenant, validação server-side, persistência compartilhada, trilha centralizada ou gestão de sessões. Não é possível confirmar requisitos corporativos/de negócio que não estejam descritos no código; esses itens são pendências de arquitetura para disponibilização segura, não regras atuais do aplicativo.

Não foram identificadas regras financeiras.

Não há fluxo CRUD de usuários ou registros no servidor. As alterações da base ocorrem por importação/substituição, merge parcial, aplicação temporária de resultados do gerador ou restauração dos dados embarcados/salvos; os cenários do What-if são estado de sessão.

## 9. Fluxos operacionais

### Abertura

Carrega obras e parâmetros embarcados → inicializa o motor de indicadores → inicia a leitura assíncrona de NC → lê preferências e tenta recuperar bases IndexedDB → atualiza abas e status. Falha de NC não necessariamente impede a apuração oficial; a interface exibe indisponibilidade.

### Importação em lote

Selecionar/arrastar arquivos → abrir por extensão/conteúdo → classificar tipo → ordenar IND, ANT, NC, FISC → validar/importar cada um → recalcular e renderizar → salvar slot local, se habilitado → relatar sucesso/falhas na aba Bases. FISC exige NC já carregada; o ordenamento do lote procura respeitar essa dependência.

### Atualização de apuração

Normalizar/deduplicar obras → conferir qualidade e hierarquia → agrupar regionalmente → calcular percentuais, notas, consolidados e Card → renderizar → executar auto-testes e registrar eventos em memória.

### Exportação

Selecionar função de exportação → gerar blob/HTML/arquivo no navegador → baixar ou abrir janela de impressão. O EML é rascunho; não há envio automático. CSV é gerado localmente.

### Gerador de notas

Importar base mestre com universo de defeitos → importar NC e relatório de fiscalização → recalcular estados e datas → comparar com marcações oficiais → visualizar prévia/resultado → aplicar ou não o cenário à apuração → opcionalmente gravar ponto histórico local.

## 10. Rotas e endpoints

- **Rotas de aplicação:** não há roteador nem rotas HTTP internas. As “páginas” são 16 seções no mesmo documento, identificadas por `tab-*`; `switchTab(tabId)` alterna visibilidade.
- **Endpoints backend/API:** nenhum encontrado.
- **Chamadas de dados externas:** nenhuma API `fetch`, XHR, WebSocket ou `sendBeacon` identificada.
- **Dependência remota:** uma tag `<script async>` para SheetJS 0.20.3 em `https://cdn.sheetjs.com/xlsx-0.20.3/package/dist/xlsx.full.min.js` (linha 1697). Trata-se de carregamento de biblioteca, não de API de negócio.
- **Email:** `.eml` é gerado localmente; o código não envia mensagem.
- **Serviços externos não verificados:** não há configuração de CRM, SISCO ou PROGEO no código. Os dados desses sistemas entram por planilhas fornecidas localmente.

## 11. Estrutura do banco de dados

### Banco relacional/servidor

Nenhum foi identificado. Não há SQL, ORM, migrations, esquema relacional, chaves estrangeiras, índices de banco ou consultas SQL. Portanto, esses itens são **não aplicáveis ao código encontrado**.

### Persistência no navegador

- `localStorage`: chave `eqtl_persist`, com valor textual `"0"` ou `"1"` para preferência de persistência.
- IndexedDB: banco `eqtl_apuracao_v3`, versão 1, object store `bases`, chave `slot`.
- Slots usados: `IND`, `ANT`, `NC`, `FISC` e `GENHIST`. Os valores incluem dados serializados das bases e registros de salvamento; não formam tabelas relacionais nem sincronizam entre usuários.
- `idbSalvar`, `idbLer`, `idbApagar`, `idbLimpar` encapsulam operações. Erros de gravação podem entrar no log; algumas operações de leitura/exclusão/limpeza retornam nulo ou ignoram a falha.

### Estruturas de dados de negócio

**Obras (`STATE.obras`):** objetos com origem, PEP, programa, safra, distribuidora e forma normalizadas, regional e forma normalizada, status, cliente, data/mês, quantidade/flag P1, marca de nota preenchida, aderência e indicação de fallback. O payload de origem é compacto e usa dicionários (`origens`, `dists`, `regs`, `status`, `clientes`).

| Entidade/atributo | Tipo lógico no estado preparado |
|---|---|
| Obra: `origem`, `pep`, `programa`, `safra`, `dist`, `reg`, `status`, `cliente` | Texto |
| Obra: `data`, `anomes` | Texto ISO `YYYY-MM-DD` / `YYYY-MM` ou texto vazio |
| Obra: `qtd_p1` | Inteiro |
| Obra: `sem_p1`, `nota_preenchida`, `aderencia_15_10` | Booleano |
| Obra: `aderencia` | Número ou nulo (proporção 0–1 após normalização) |
| NC: `id` | Inteiro; o índice preparado `NC.id` é `Int32Array` |
| NC: `cod`, `nota`, `sigla`, `parc`, `emp`, `reg`, `pep`, `sd`, `sf`, `sap`, `ctr`, `mun`, `sit`, `fis`, `obp`, `obf`, `obc` | Índices inteiros em dicionários de texto; payload serializado usa arrays e estado mantém `NC.D` |
| NC: `dfi`, `dca`, `dve`, `dco`, `dre`, `dju`, `dli` | Dias inteiros desde a época definida em `NC_EPOCH_UTC`; zero significa ausência |
| NC: `val`, `res` | Indicadores booleanos representados numericamente |
| NC derivado: `dist`, `reg`, `codI`, `nat`, `pri`, `catI`, `fase`, `mes`, `age`, `venc` | Índices/flags em arrays tipados (`Int8Array`, `Int16Array`, `Uint8Array`, `Uint16Array` ou `Int32Array`, conforme o campo) |

O importador declara os aliases de origem no método `ncConstruirPayloadDeLinhas`: `dfi` = `DATA_FISCALIZACAO`; `dca` = `DATA_CADASTRO`; `dve` = `DATA_VENCIMENTO`; `dco` = `DATA_CONTESTACAO`; `dre` = `DATA_REPLICA`; `dju` = `DATA_JUIZADO`; `dli` = `DATA_LIBERACAO`; `val` = `DEFEITO_VALIDO`; `res` = `DEFEITO_RESOLVIDO`; `sd` = `STATUS_DEFEITO`; `sap` = `STATUS`; `ctr` = `CONTRATO`; `sit` = `SITUACAO_CORRECAO`; `fis` = `IDFISCAL`; `sf` = `IDSTATUSFISCAL`. O cabeçalho exige DEFEITO_ID, CODIGO, TB_DFM_DESCRICAO, PRI_DESCRICAO, EMPRESA, REGIONAL, PEP, DEFEITO_VALIDO, STATUS_DEFEITO, SITUACAO_CORRECAO e DATA_CADASTRO.

`NC.D` mantém os dicionários textuais. O arquivo embarcado usa JSON compacto e gzip/base64; em memória há arrays tipados e índices, não tipos SQL.

**Resultados:** `STATE.resultados` contém regionais, distribuidoras, Grupo, Card de Metas e série mensal. `NC` contém índices derivados para filtros, aging, fase, validade, prioridade, vínculos e agregações.

### Integridade e armazenamento de arquivos

- Validação de PEP único após importação e checagens de soma entre regionais, distribuidoras e grupo.
- Auditoria de divergências sem P1, aderência fora de faixa, regional fora da hierarquia e estados NC.
- Não há armazenamento de uploads no servidor; arquivos exportados são baixados pelo navegador. Persistência dos dados importados, se ligada, fica no IndexedDB.
- Os dados embarcados podem ser lidos pelo cliente porque estão no próprio HTML/JavaScript.

## 12. Relacionamentos entre entidades

Não há chaves estrangeiras implementadas. Os vínculos são relacionais em memória:

- **Obra → distribuidora/regional:** texto normalizado associado à hierarquia fixa.
- **Obra → defeitos NC:** PEP (`ncVincularObras`), permitindo mostrar defeitos por obra.
- **NC → empresa/regional:** índices de dicionário convertidos para distribuidora/regional canônica; normalização especial de sufixos e casos de Goiás.
- **NC → código/natureza/categoria/prioridade:** índice de código aponta ao dicionário de metadados do defeito.
- **NC → fiscalização/cliente:** NOTA igual à NOTA PROJ; fallback por PEP somente com cliente único.
- **IND → ANT:** complementos de aderência/qualidade anterior por regional e consolidação.
- **NC/FISC → GEN:** defeitos presentes na base mestre são atualizados com status/data atuais e recalculados.

## 13. Autenticação e permissões

Não foram encontrados login, autenticação, autorização, roles, perfis, sessão, cookie, token, recuperação de senha ou proteção de rota. Não há variável ou serviço de identidade identificado. A permissão efetiva é simplesmente ter acesso ao HTML em um navegador; recursos e dados estão no cliente.

Filtros, abas e modos não são controles de acesso. Restringir uma seção visualmente não impediria a leitura do código ou dos dados baixados.

## 14. Integrações externas

| Integração | Uso observado | Requisito/limitação |
|---|---|---|
| CDN SheetJS 0.20.3 | Leitura/gravação XLSX quando disponível | Depende de acesso à CDN; sem ela, o código inclui `MiniXLSX` para leitura/gravação básica |
| SISCO | Fonte de dados importada (NC, fiscalização, obras) | Integração por arquivo, sem API |
| PROGEO | Fonte representada nos dados e nas apurações | Integração por arquivo/dados embarcados, sem API |
| Excel/CSV | Entrada e saída | `.xls` antigo é explicitamente não suportado; precisa ser convertido para `.xlsx` |
| Email, Teams, clipboard e impressão | Exportação/compartilhamento iniciado pelo usuário | Não há integração de envio automático; funcionalidades dependem do navegador/cliente de e-mail |

O script SheetJS é carregado remotamente em páginas online. A implementação não declara política CSP, Subresource Integrity ou configuração de cabeçalhos no projeto.

## 15. Variáveis de ambiente

| Nome | Finalidade | Obrigatória? | Configurar no Vercel? |
|---|---|---|---|
| Nenhuma encontrada | Não há leitura de `process.env`, `import.meta.env`, `Deno.env`, `Bun.env` ou equivalente no projeto inventariado | Não aplicável | Não há variável necessária identificada |

`eqtl_persist` é uma preferência de `localStorage`, não variável de ambiente nem credencial.

## 16. Dependências

- **Dependência externa identificada:** SheetJS/XLSX **0.20.3**, via CDN no HTML (não há manifesto de pacote para fixar/instalar essa dependência).
- **Alternativa incorporada:** `MiniXLSX`, parser e gerador XLSX baseado em ZIP/XML no próprio arquivo.
- **APIs do navegador utilizadas:** DOM, SVG, `FileReader`, `Blob`, `URL.createObjectURL`, `TextEncoder/Decoder`, `DecompressionStream` quando disponível, Canvas, Clipboard API, `window.print`, IndexedDB e localStorage.
- **Fontes:** pilhas de fontes do sistema; não há fonte hospedada detectada.
- Não há `package.json`, lockfile, `requirements.txt`, `pyproject.toml` ou lista equivalente. Não foi possível avaliar versão mínima de navegador, dependências transitivas ou compatibilidade de pacotes.

## 17. Configurações de execução

- Abrir/servir o arquivo HTML em navegador moderno; o projeto não define servidor de desenvolvimento.
- Não há comando de instalação, dev, build, preview, start ou produção.
- O carregamento XLSX pode usar CDN; CSV e JSON são processados localmente. O código inclui fallback XLSX para operação sem CDN.
- Navegadores devem suportar APIs modernas usadas pelo código; compatibilidade exata não foi declarada nem testada.
- A base embarcada é uma fotografia de dados; atualizar o conteúdo exige atualizar o artefato HTML/dados.
- O tratamento de persistência depende do origin do navegador. Migrar de `file://` para domínio Vercel, ou entre domínios, não transfere o IndexedDB existente.

## 18. Testes existentes

### Testes internos

- `executarAutoTestes` descreve 22 verificações do motor principal, incluindo faixas de nota, qualidade, parse PT-BR, datas Excel, escape HTML, aliases, PEP, invariantes, reconciliação com gabarito e caos/base vazia.
- `ncAutoTestes` define NC-01 a NC-11 para classificador, gzip, schema/IDs, partições de estados, SLA, mapeamento regional, Pareto e aging.
- `ncAutoTestesCliente` verifica canonicalização e cruzamento de cliente; parte das verificações depende de NC e fiscalização carregadas.
- A suíte é apresentada na aba Auditoria e disparada na inicialização/reconstrução. Total visível depende do estado e pode variar quando os módulos não estão carregados.

### Limites da evidência de qualidade

- Nenhum teste foi executado neste levantamento para evitar iniciar a aplicação, que tenta gravar/restaurar dados do navegador.
- Não foram encontrados arquivos de teste externos, runner, cobertura, CI ou teste de browser.
- A execução de auto-testes está no cliente e verifica casos selecionados; não demonstra segurança, desempenho para qualquer base ou correção de layouts não cobertos.
- `safeRender` captura erros por painel, registra no console/log e exibe erro no container. Importações também exibem mensagens e registram falhas. Algumas funções de persistência ignoram falhas de leitura/exclusão.

## 19. Análise de segurança

### Controles observados

- `escapeHtml` escapa `&`, `<`, `>`, aspas simples/duplas; há teste interno correspondente.
- `normalizarTexto` remove diacríticos e normaliza espaços/caixa para comparação.
- O módulo `ACT_MAP` encaminha ações dinâmicas sem interpolar funções no atributo do elemento para essas ações; `safeRender` isola erros de visualização.
- O app declara execução offline-first/local para grande parte das funcionalidades.

### Riscos antes de disponibilizar

1. **Exposição de dados embarcados (alto):** obras e 82.176 NC estão no HTML como JSON/gzip-base64. Um visitante pode obter o arquivo e inspecionar os dados sem usar a interface. O payload inclui identificadores de obra/PEP, localização organizacional, descrições de defeito, status, datas, parceiros/fiscais/clientes e dados operacionais. A classificação e autorização para publicação não foram verificadas.
2. **Sem autenticação/autorização (alto):** não existe login ou barreira de acesso no código. Publicação pública exporia interface, dados e lógica.
3. **Persistência local sem proteção da aplicação:** dados importados/histórico podem permanecer em IndexedDB na origem; não há criptografia implementada pelo aplicativo, política de retenção nem sincronização controlada.
4. **Dependência de script remoto:** SheetJS vem de CDN; isso adiciona dependência de disponibilidade e cadeia de fornecimento ao cliente. Não há SRI/CSP definida no projeto.
5. **HTML/JS inline:** a página usa JavaScript inline e atributos de evento em diversas partes, o que torna mais restritiva uma CSP estrita sem alterações futuras.
6. **Exportação de dados:** snapshots, CSV, XLSX, HTML, EML e imagens podem carregar informações operacionais para fora do navegador; a aplicação não implementa classificação/controle de compartilhamento.
7. **Integridade não criptográfica:** checksum é FNV-1a e pode ser recalculado; não substitui assinatura, controle de origem ou trilha inviolável.
8. **Validação limitada ao cliente:** validações não podem impor política de acesso ou integridade confiável contra um cliente que controla o próprio navegador.

Não foram observadas senhas, tokens ou chaves de API no projeto. A análise estática não é pentest nem certificação; os riscos acima devem ser tratados antes de qualquer publicação externa.

## 20. Compatibilidade com Vercel

### Compatibilidade técnica

- **Frontend:** pode ser servido como conteúdo estático; o arquivo não requer renderização de servidor para executar suas funções.
- **Backend/serverless:** não existe backend para portar. Não há endpoints, cron ou tarefas de longa duração.
- **Processo contínuo/tarefas agendadas:** não encontrados. `setTimeout`/debounce são operações pontuais de UI, não workers.
- **Arquivos locais/persistentes:** não grava arquivos no filesystem do host; gera downloads e salva bases no IndexedDB do navegador.
- **Banco atual:** não há banco de servidor a manter. IndexedDB é local por navegador/origin e não é banco compartilhado da aplicação.
- **Integrações:** as funcionalidades locais continuam no navegador; XLSX usa CDN SheetJS opcional e fallback embarcado.
- **Rota inicial:** o HTML tem nome específico e não se chama `index.html`; o projeto não define rewrites/entrypoint. O acesso pelo URL raiz do deploy não está comprovado sem configuração ou ajuste posterior.
- **Tamanho/carga:** o HTML tem aproximadamente 2,39 MB e inclui dezenas de milhares de registros compactados/descompactados no navegador; tempo de inicialização e uso de memória não foram medidos.

### Parecer

**Compatível como site estático em princípio, condicionado a disponibilização de rota/saída adequada. Não requer Vercel Functions para o código atual. Não está apto para publicação pública devido a conteúdo de dados e ausência de controle de acesso.** “Compatível com hospedagem estática” não equivale a “seguro para deploy público”.

### Alternativas preservando o sistema

1. **Acesso restrito ao site estático:** usar proteção de acesso corporativa no nível de plataforma/identidade e confirmar que a proteção cobre também o arquivo estático; avaliar plano/licença e testar acesso anônimo antes de liberar. Isso ainda deixa dados disponíveis a todos os usuários autorizados.
2. **Dados confidenciais por usuário/perfil:** separar dados do HTML e movê-los para serviço/API autenticado, com autorização server-side, auditoria e armazenamento aprovado pela organização; o navegador receberia somente o recorte autorizado. Isso exige uma segunda etapa de projeto/implementação, não executada.
3. **Publicação sem dados confidenciais:** manter app estático, remover/substituir datasets sensíveis e incluir dados demonstrativos aprovados; não tratar filtros ou ofuscação como controle de acesso.
4. **Hospedagem interna:** se a política corporativa exigir perímetro de rede/SSO não atendido pelo site estático escolhido, manter a página em hospedagem corporativa restrita ou servir um backend protegido em infraestrutura aprovada.

## 21. Problemas identificados

- Conteúdo operacional embarcado no artefato publicável e falta de autenticação.
- Entry point sem `index.html` e sem configuração de roteamento/build declarada.
- Dependência de CDN para SheetJS apesar de fallback; nenhum lockfile ou teste de compatibilidade de versão.
- Sem build/testes automatizados externos e sem matriz de navegadores.
- Persistência isolada por navegador/origin, sem política de expiração ou sincronização.
- Carga de NC grande no cliente; desempenho em hardware/bases diferentes não medido.
- Importação de base parcial pode combinar períodos e requer atenção explícita do operador.
- Snapshot JSON não inclui as linhas NC completas; exige reimportação NC para restaurar o conjunto de análises.
- Algumas operações de persistência tratam falha com retorno nulo/ignorado, reduzindo visibilidade de problemas.
- O código contém caminhos legados e nomenclaturas internas com versões distintas (por exemplo, rótulos v2/v3 em alguns exports/report) apesar de a interface indicar v4.0; revisar consistência em etapa posterior, sem mudança nesta análise.

## 22. Pendências para produção

1. Classificar formalmente os dados embarcados e obter aprovação de publicação/compartilhamento.
2. Definir público, identidade corporativa, autenticação, autorização e política de acesso.
3. Decidir se o modelo é site estático protegido ou aplicação com API e armazenamento central.
4. Definir como atualizar dados de produção e evitar embutir dados não autorizados no artefato público.
5. Definir persistência, retenção, backup, auditoria, separação por usuário e limpeza de dados locais.
6. Definir estratégia para a dependência SheetJS (CDN, hospedagem versionada ou fallback aprovado) e política de segurança de conteúdo.
7. Definir o entrypoint/rota, navegador mínimo e testes de aceitação em ambiente restrito.
8. Medir carga inicial, memória e processamento da base real aprovada.
9. Validar exportações e fluxo de e-mail/impressão com dados anonimizados e navegadores suportados.
10. Formalizar processo de atualização/rollback do dataset e do HTML.

## 23. Plano recomendado de implantação (etapa futura)

Este plano é uma recomendação; nenhuma etapa de deploy foi executada.

1. **Gate de dados:** aprovar a classificação do conteúdo; bloquear publicação enquanto a decisão estiver pendente.
2. **Escolha de arquitetura:** se somente usuários corporativos acessam, selecionar e validar proteção de identidade no nível de hospedagem. Se forem necessárias permissões por usuário/regional, manter UI estática e criar API/identidade/armazenamento seguros.
3. **Preparação do artefato:** decidir o entrypoint e a forma de fornecer dataset aprovado; adicionar configuração somente com autorização para a segunda fase.
4. **Ambiente de validação privado:** publicar primeiro em preview com acesso restrito, nenhum dado real não autorizado e sem indexação pública.
5. **Testes de aceitação:** validar carregamento/recuperação, abas, importação/exportação, fallbacks, compatibilidade de navegador, desempenho e fluxo de acesso anônimo/usuário autorizado.
6. **Controles operacionais:** registrar responsáveis por dados e implantação, processo de atualização, rollback, monitoramento e retenção.
7. **Liberação controlada:** somente após aprovação de segurança/dados e confirmação de que arquivos/datasets não podem ser acessados sem autenticação.

## 24. Checklist de deploy

### Bloqueadores de publicação

- [ ] Classificação e autorização formal dos dados embarcados concluídas.
- [ ] Decidido se usuários anônimos podem acessar o sistema; com os dados atuais, a recomendação é **não**.
- [ ] Controle de acesso verificado para HTML, datasets e arquivos exportáveis.
- [ ] Se requerido, dados movidos a API autenticada com autorização server-side.
- [ ] Entry point/URL inicial resolvido sem alterar as funcionalidades.
- [ ] Estratégia de dependência XLSX/CDN definida e testada.

### Verificações técnicas

- [ ] Build/saída estática e URL raiz testados em preview privado.
- [ ] Navegadores e APIs mínimas documentados e testados.
- [ ] Importação IND, ANT, NC e FISC validada com cópias não produtivas.
- [ ] IndexedDB, restauração, atualização de origem e comportamento de falha testados.
- [ ] CSV, snapshot JSON, XLSX, HTML, EML, impressão/PDF, PNG/clipboard testados.
- [ ] Auto-testes internos aprovados e testes externos/aceitação definidos.
- [ ] Desempenho de carga das bases medido.
- [ ] Política de retenção/limpeza, monitoramento, rollback e atualização de dados definida.
- [ ] Exportações e cópias de bases tratadas conforme confidencialidade.

**Estado nesta análise:** checklist não executado; não houve preparação nem deploy.
