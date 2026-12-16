# Estudo de Viabilidade — Integração com Snowflake

**Data:** 16/12/2026
**Escopo:** substituir a importação manual do Relatório de Não Conformidades (NC) e do Relatório de Fiscalização (FISC) por consultas ao Snowflake.

**Como ler as afirmações**

| Marca | Significado |
|---|---|
| **[Fato]** | Verificado no código, nas consultas SQL ou por teste com a base embarcada. |
| **[Hipótese]** | Conclusão provável, ainda sem comprovação. |
| **[Validar]** | Depende de acesso ao Snowflake, de um arquivo ou de uma decisão. |

Afirmações sobre Render e Snowflake vêm da documentação listada no [Anexo C](#anexo-c--fontes-externas).

---

## 1. Resumo executivo

**A integração é viável, mas as consultas ainda não podem substituir os arquivos.** Do lado técnico, o sistema já aceita os dados no formato que o SQL devolve. O que falta é corrigir ou confirmar quatro pontos nas consultas.

### Recomendação

Criar **um backend próprio na Render** que:

1. consulta o Snowflake em horários definidos ou por botão;
2. guarda o último resultado válido (snapshot);
3. entrega o frontend atual e esse snapshot somente a usuários autenticados.

O navegador nunca acessa o Snowflake, e abrir o sistema não aciona o Warehouse.

### O que precisa ser resolvido antes

| # | Ponto | Efeito se ignorado |
|---|---|---|
| 1 | A consulta de NC devolve `DATA_VENCIMENTO` sempre vazia. No relatório real ela está preenchida em 81.616 de 82.176 linhas. | **Os defeitos vencidos caem de 43.137 para 0**, e o painel passa a mostrar verde. A importação não acusa erro. |
| 2 | O status SAP sai como `CONC-LIB`; o Gerador de Notas espera `LIB//CONC`. | O Gerador **rejeita todo defeito novo** cujo PEP tenha status. |
| 3 | A consulta de NC une `REGIONAL` e `MUNICIPIO` sem escolher o registro mais recente. A de FISC escolhe, porque essas tabelas guardam versões repetidas. | Linhas multiplicadas, mais custo e nome de regional possivelmente antigo. |
| 4 | O sistema e o repositório não têm login. | Dados operacionais e pessoais ficam expostos. |

### O que a integração não elimina

Continuam manuais a **base do indicador** (obras) e a **apuração anterior**. As notas oficiais dependem delas, e não de NC ou FISC. **[Fato]** Nos testes com NC e FISC alterados, a nota do Grupo permaneceu em 6,95.

---

## 2. Diagnóstico da arquitetura atual

### 2.1 Visão geral

- **[Fato]** O sistema é um único arquivo, `public/index.html` (2,4 MB), executado no navegador, sem backend e sem login.
- **[Fato]** As bases iniciais estão **dentro do HTML**: obras do indicador e, compactados, NC e FISC.
- **[Fato]** Não há chamadas a APIs. A única dependência externa é a biblioteca de leitura de Excel, carregada por CDN.
- **[Fato]** As bases importadas ficam no IndexedDB do navegador de cada usuário. Duas pessoas podem, portanto, ver dados diferentes.

### 2.2 Importação atual de NC e FISC

```mermaid
flowchart LR
  A[Excel ou CSV] --> B[Reconhece a base pelos cabeçalhos]
  B --> C[NC: valida colunas e remove IDs repetidos]
  C --> D[Classifica fase, natureza, regional e aging]
  B --> E[FISC: lê 6 colunas e remove notas repetidas]
  D --> F[Cruza NOTA com NOTA PROJ]
  E --> F
  F --> G[Atualiza telas e salva no navegador]
  G --> H[Recalcula o Gerador de Notas, se houver base mestre]
```

| Etapa | Função | Linha |
|---|---|---:|
| Orquestração | `importarArquivos` | 8095 |
| Montagem da NC | `ncConstruirPayloadDeLinhas` | 6897 |
| Preparação e classificação da NC | `ncPrepararBase` | 4930 |
| Leitura da FISC | `ncLinhasFiscDeMatriz`, `ncMontarFiscPayload` | 7229 e 7246 |
| Cruzamento | `ncCruzarFiscalizacao` | 7024 |
| Restauração ao abrir | `restaurarBasesSalvas` | 8251 |

### 2.3 Dependência entre NC e FISC

- **[Fato]** A FISC só é aceita com a NC carregada. A ordem NC → FISC é obrigatória.
- **[Fato]** Uma nova NC é recruzada automaticamente com a FISC que estiver em memória.
- **[Fato]** Cada base é salva separadamente. Se só uma atualizar, o sistema passa a combinar datas diferentes.

**Consequência:** a integração deve publicar NC e FISC **juntas**, como uma única versão.

### 2.4 Ponto favorável

**[Fato]** As funções que aplicam as regras recebem linhas em formato tabular e não dependem do Excel. Transformei a NC embarcada em 82.176 linhas com os nomes de coluna do SQL e as passei por essas funções. Os totais, as fases, o aging, os vencidos e as naturezas ficaram idênticos (seção 14.1).

---

## 3. Análise das duas consultas SQL

### 3.1 Identificação

**[Fato]** Os nomes dos arquivos não correspondem bem ao conteúdo:

| Arquivo | Conteúdo real |
|---|---|
| `Relatorio_de_Nao_Conformidades.py` | View de **Não Conformidades** |
| `relatorio__nao_conformidades.py` | Consulta de **Fiscalização** |

Os dois contêm SQL, apesar da extensão `.py`, e ainda não estão versionados no Git.

### 3.2 Consulta de Não Conformidades

**[Fato]**

| Aspecto | Situação |
|---|---|
| Tipo | `CREATE OR REPLACE VIEW SB_TATICO_PA.OBRAS.VW_DEFEITOS_FISCALIZACAO` |
| Granularidade pretendida | Uma linha por defeito (`id_defeito`) |
| Colunas | 39, das quais o sistema usa 32 |
| Filtros | **Nenhum**, nem de data |
| Ordenação | `id_defeito DESC` |

| Tabela (`EQTLINFO_RAW.SISCO`) | Ligação |
|---|---|
| `DEFEITOS_OBRA` | Tabela principal |
| `OBRAS_FISCALIZACAO` | `obras_fiscalizacao_id = obra_id` |
| `TIPO_DEFEITO` | `tb_defeito_id` |
| `REGIONAL` | `regional_id` + `empresa_id` |
| `MUNICIPIO` | `municipio_id` + `empresa_id` |
| `STATUS_SISCO` | `status_id` |
| `TIPO_STATUS` | `status_usuario_id × 100` |
| `CONTRATOS_FISCALIZACAO` | `contrato_fiscalizacao_id` |

**Problemas identificados**

| ID | Problema | Classificação |
|---|---|---|
| **S1** | `DATA_VENCIMENTO` é `NULL` fixo, com o comentário "vazio no Excel". O relatório embarcado contradiz o comentário. | **[Fato]** Crítico |
| **S2** | `REGIONAL` e `MUNICIPIO` são unidas sem escolher a versão mais recente. Se houver *r* versões da regional e *m* do município, cada defeito vira *r × m* linhas. | **[Fato]** a ausência do tratamento; **[Validar]** a quantidade |
| **S3** | A primeira linha do arquivo traz o nome da view colado ao `CREATE` (`...FISCALIZACAOCREATE OR REPLACE`). Executado como está, o texto é inválido. | **[Fato]** |
| **S4** | É um comando de criação, não uma leitura. Um usuário somente leitura não pode executá-lo; deve apenas consultar a view já criada. | **[Fato]** |
| **S5** | Qualquer `df_status` fora de 1, 2, 3, 4, 5, 8 e 9, inclusive nulo, vira "CONTESTAÇÃO PARCEIRA". Um status novo entraria ali sem aviso. | **[Fato]** |
| **S6** | `df_status` nulo resulta em `DEFEITO_VALIDO = 'Sim'`. | **[Fato]** |
| **S7** | Empresas fora da lista (2, 4 a 9) ficam com `EMPRESA` nula e saem dos agrupamentos por distribuidora. | **[Fato]** |
| **S8** | `ORDER BY` dentro da view tem custo de ordenação e não garante a ordem de quem a consulta. | **[Fato]** |

### 3.3 Consulta de Fiscalização

**[Fato]**

| Aspecto | Situação |
|---|---|
| Tipo | `SELECT` com 10 blocos auxiliares (CTEs) |
| Granularidade | Uma linha por fiscalização (`obras_fiscalizacao_id`) |
| Colunas | 50, das quais o sistema usa **6** |
| Filtros | Contrato de fiscalização preenchido e status diferente de 1000 (retirado manualmente) |
| Filtro de data | **Nenhum**: traz o histórico completo |

Tabelas de `EQTLINFO_RAW.SISCO`: `OBRAS_FISCALIZACAO`, `DEFEITOS_OBRA`, `TIPO_DEFEITO`, `TIMELINE_FISCALIZACAO`, `TIMELINE_DEFEITOS_OBRA`, `MATERIAIS_OBRA`, `REGIONAL`, `MUNICIPIO`, `USUARIO`, `TIPO_DE_PROJETO`, `EMPRESA_PARCEIRA_EXEC_OBRA`, `TIPO_STATUS`, `STATUS_SISCO` e `CONTRATOS_FISCALIZACAO`.

**Problemas identificados**

| ID | Problema | Classificação |
|---|---|---|
| **S9** | O status SAP é montado como usuário + `-` + sistema. O resultado não atende ao formato esperado pelo Gerador (seção 4.4). | **[Fato]** |
| **S10** | Se uma das duas partes do status for nula, o resultado inteiro é nulo. | **[Fato]** |
| **S11** | Os filtros de contrato e status não existem na consulta de NC. Defeitos de fiscalizações excluídas chegam sem fiscalização correspondente. | **[Fato]** |
| **S12** | Processa materiais, histórico de defeitos, quantidades e usuários, que o sistema não usa. | **[Fato]** |
| **S13** | `EMPRESA_PARCEIRA_EXEC_OBRA` está fixada em `empresa_id = 5`. Afeta o executor das demais empresas, coluna não usada hoje. | **[Fato]** |
| **S14** | Traz matrícula e nome do fiscal, sem uso nessa base. | **[Fato]** |

### 3.4 Volume

As consultas **não foram executadas**. A referência é o relatório embarcado.

| Base | Referência **[Fato]** | Expectativa |
|---|---:|---|
| NC | 82.176 linhas | Maior, pelo tempo decorrido e por S2 **[Hipótese]** |
| FISC | 13.819 linhas, 13.817 notas | Próxima, com diferenças de filtro e período **[Hipótese]** |

- **[Fato]** Entre maio e novembro de 2026, a média foi de cerca de 11 mil NC por mês, pela data de fiscalização. Mantido o ritmo, seriam em torno de 135 mil por ano **[Hipótese]**.
- **[Fato]** As fiscalizações do relatório começam em março de 2026.
- **[Validar]** Como não há filtro de data, o SQL pode trazer registros anteriores que não constam no arquivo.

### 3.5 Oportunidades de otimização

São recomendações; nenhuma consulta foi alterada.

| Oportunidade | Benefício |
|---|---|
| Criar uma versão reduzida da FISC com as 6 colunas necessárias | Dispensa materiais, histórico de defeitos e usuários |
| Escolher a versão mais recente de `REGIONAL` e `MUNICIPIO` na NC, como já feito na FISC | Elimina a multiplicação de linhas |
| Remover o `ORDER BY` da view | Evita ordenação desnecessária |
| Não trazer colunas não usadas | Menos tráfego e menos dados pessoais |
| Ler as duas consultas no mesmo instante de referência (Time Travel) | Evita combinar momentos diferentes **[Validar]** a retenção |

Não recomendo carga incremental na primeira versão. O volume é baixo, e defeitos antigos mudam de status, o que exigiria uma coluna confiável de última alteração. **[Validar]**

---

## 4. Mapeamento entre os campos SQL e os do sistema

### 4.1 Não Conformidades

**Nomes:** **[Fato]** as 32 colunas lidas pelo sistema existem na view **com o mesmo nome**, inclusive as 11 obrigatórias. Não é preciso renomear nada.

| Coluna | Uso no sistema | Origem no SQL | Equivalência |
|---|---|---|---|
| `DEFEITO_ID` * | Chave | `id_defeito` | Compatível |
| `CODIGO` * | Tipo de defeito | `tb_codigo` | **[Validar]** código único por tipo |
| `NOTA` | Cruzamento com FISC | `cod_nota` | Mesma origem nas duas consultas |
| `SIGLA` | Exibição | `SUBSTR(cod_pep, 10, 3)` | **[Validar]** |
| `PARCEIRO` | Parceiros | `parc_responsavel` | **[Validar]** grafias |
| `EMPRESA` * | Distribuidora | De-para fixo | Os 7 textos são iguais aos do relatório **[Fato]** |
| `REGIONAL` * | Regional oficial | `ute_nome` | **[Validar]** grafia e versão (S2) |
| `PEP` * | Vínculo com obra | `cod_pep` | Compatível |
| `TB_DFM_ID` | Referência | `tb_defeito_id` | Compatível |
| `TB_TP_DESCRICAO` | Natureza | `tdf_grupo_material` | **[Validar]** deve trazer as 17 categorias atuais |
| `TB_DFM_DESCRICAO` * | Natureza e Pareto | `tb_defeito_descricao` | **[Validar]** texto igual |
| `PRI_DESCRICAO` * | Prioridade | `tdf_prioridade` | Esperado P1, P2, P3 |
| `RECOMENDACAO` | Natureza | `tb_recomendacao` | **[Validar]** texto igual |
| `DATA_FISCALIZACAO` | Aging, mês | `data_da_fiscalizacao` | **[Validar]** |
| `DATA_CADASTRO` * | **Início do aging e do prazo** | `data_atribuicao_fiscal` | **[Validar]** ver 4.3 |
| `DATA_VENCIMENTO` | **Vencidos** | **`NULL`** | **Não equivalente** |
| `DATA_CONTESTACAO`, `DATA_REPLICA`, `DATA_JUIZADO`, `DATA_LIBERACAO` | Ciclo e corte | Campos `df_data_*` | **[Validar]** |
| `DEFEITO_VALIDO` * | Validade | Status ≠ 9 | Coerente com o relatório |
| `DEFEITO_RESOLVIDO` | Conferência | Status = 8 | Coerente |
| `STATUS_DEFEITO` * | Fase | De-para fixo | Os 8 textos são iguais **[Fato]**; ver S5 |
| `SITUACAO_CORRECAO` * | Corrigido ou justificado | `situacao_correcao` | Textos compatíveis |
| `STATUS` | Exibição | Status de usuário SAP | **[Validar]** |
| `CONTRATO` | Fiscalizadora | Descrição do contrato | **[Validar]** grafia |
| `MUNICIPIO` | Filtro | `mn_nome` | **[Validar]** |
| `IDFISCAL` | Fiscal | `equipe` | **[Validar]** |
| `IDSTATUSFISCAL` | Responsabilidade por área e Gerador | `STATUS_SISCO.descricao` | **[Validar]** deve trazer os 9 textos atuais |
| `OBS_PARCEIRA`, `OBS_FISCALIZADOR`, `OBS_CAMPO` | Detalhe e busca | Campos `observacao_*` | Compatível; texto livre |

\* Coluna obrigatória na importação.

**Colunas do SQL não usadas pelo sistema:** `BARRAMENTO`, `IDPARCEIROS`, `IDEMPRESA`, `IDREGIONAL`, `DEFEITO_REPROVADO`, `ID_STATUS_SISCO` e `CLIENTE`.

> `DATA_VENCIMENTO` não está entre as colunas obrigatórias. Por isso, o valor vazio passa pela importação **sem erro**.

### 4.2 Fiscalização

| Coluna | Uso | Equivalência |
|---|---|---|
| `NOTA PROJ` * | Cruzamento com NC | Compatível |
| `CLIENTE DA FISCALIZACAO` * | Cliente | **[Validar]** grafias, comparando com as 15 atuais |
| `PEP` | Cruzamento reserva e Gerador | Compatível |
| `CONCLUSÃO DA FISCALIZACAO` | Escolha entre notas repetidas e Gerador | **[Validar]**: o SQL usa a entrega do relatório ou, na falta, o histórico |
| `STATUS DA OBRA SAP(ATUALIZADO)` | Gerador | **Formato incompatível** (4.4) |
| `INSERÇÃO DA DEMANDA NO SISCO FISCALIZAÇÃO` | Escolha do status mais recente por PEP | **[Validar]** |

**[Fato]** O sistema reconheceu os seis cabeçalhos do SQL sem alteração. A FISC embarcada guarda apenas nota, PEP e cliente; por isso, datas e status **não puderam ser comparados** com dados reais.

### 4.3 Datas de cadastro e vencimento

**[Fato] no relatório embarcado:**

- Em **todas** as 81.616 linhas com vencimento, `vencimento = cadastro + 30, 60 ou 90 dias`, conforme a prioridade.
- As 560 linhas sem vencimento também não têm cadastro.
- Calculando o vencimento por essa regra, os 43.137 vencidos são reproduzidos exatamente.

O vencimento, portanto, pode ser recuperado por fórmula, **desde que a data de cadastro seja a mesma**. O SQL usa a data de atribuição ao fiscal. No relatório, o cadastro é anterior à fiscalização em 81.361 linhas e é praticamente único por nota, o que é coerente com essa origem, mas não a comprova. **[Hipótese]**

### 4.4 Status SAP

**[Fato]** Resultado da função do sistema (`genStatusOk`) para cada formato:

| Texto | Aceito? |
|---|---|
| `LIB//CONC` | Sim |
| `LIB/CONC` | Sim |
| `CONC-LIB` (formato do SQL) | **Não** |
| `LIB-CONC` | **Não** |

Além do separador, a ordem está invertida: o sistema examina a **última** parte, que deve ser o status de usuário. Trocar apenas `-` por `/` colocaria o status de sistema nessa posição e daria resultado errado.

Na prática, o Gerador deixaria de promover defeitos cujo status passou a atender e recusaria os defeitos novos de qualquer PEP com status informado. **[Validar]** Se o arquivo Excel atual também usa `-`, o problema já existe hoje.

### 4.5 Cliente

- **[Fato]** A view de NC já traz `CLIENTE`, ligado diretamente à fiscalização do defeito. O sistema não usa essa coluna; ele cruza pela nota.
- **[Fato]** Os caminhos podem divergir quando uma nota tem mais de uma fiscalização, pois o sistema fica com a conclusão mais recente.
- **Recomendação:** manter o cruzamento atual e usar `CLIENTE` somente como conferência.

### 4.6 Duplicidades e ordem das linhas

| Situação | Regra do sistema | Risco com SQL |
|---|---|---|
| `DEFEITO_ID` repetido | Fica a última linha | Com S2, a "última" não tem ordem garantida: a regional pode mudar entre execuções |
| `CODIGO` com descrições diferentes | Vale a primeira ocorrência | O SQL inverte a ordem. No relatório atual há 393 códigos e 393 tipos, sem efeito **[Fato]** |
| Nota repetida na FISC | Conclusão mais recente; no empate, a última linha | A ordem do SQL pode alterar empates; hoje são 2 casos |

---

## 5. Módulos e indicadores impactados

| Módulo | Depende de | Impacto se as consultas forem usadas sem ajuste |
|---|---|---|
| Notas oficiais, Regionais, Qualidade, Card | Base do indicador | **Nenhum**, salvo com o Gerador aplicado |
| Visão Executiva (alertas e Scorecard) | NC | **Alto**: vencidos ficam em 0% e verdes |
| Panorama NC | NC, FISC | **Alto**: vencidos; médio: cliente |
| Classificação & Pareto | NC | **Alto** na métrica "vencidos"; as demais dependem de textos iguais |
| Tratamento & SLA | NC | **Alto**: vencidos e conformidade de prazo |
| Parceiros & Fiscalização | NC | Baixo, se as grafias forem iguais |
| Responsabilidade por Área | NC | **Alto** nos vencidos; médio se surgir status novo |
| Explorador de Defeitos | NC, FISC | **Alto** no filtro de prazo |
| Explorador de Obras | NC (vínculo por PEP) | Baixo |
| Gerador de Notas | Base mestre, NC, FISC | **Alto**: status SAP |
| Simuladores | Base do indicador e, se aplicado, Gerador | Indireto |
| Auditoria & Testes | NC, FISC | Testes NC-07, NC-09, NC-13 e NC-14 servem de alerta |
| Relatório Executivo | Todos | Herda os erros de vencidos |
| Filtro de cliente | FISC | Médio |

### Regras que devem ser preservadas

- NC sempre antes da FISC, e as duas na mesma versão.
- Remoção de duplicidades, classificação de fase e natureza e prazos 30/60/90.
- Cruzamento por nota, com PEP como reserva apenas quando houver um único cliente.
- Cliente da fiscalização não altera os indicadores oficiais.
- O Gerador continua dependendo da base mestre manual.

As regras completas estão em `REGRAS_DE_APURACAO.md`.

### Efeitos novos da atualização automática

**[Fato]** Comportamentos atuais que precisam de tratamento:

- A data de corte é a maior data encontrada na NC. Com dados diários, **aging e vencidos mudam todo dia**, e o corte escolhido pelo usuário é redefinido a cada carga.
- Recarregar a NC refaz as listas de filtros; a FISC limpa o filtro de cliente. Isso interromperia quem está analisando.
- Se o Gerador estiver aplicado, é recalculado e **reaplicado automaticamente**, alterando as notas exibidas.
- O histórico do Gerador guarda 120 pontos. Atualizações frequentes o preencheriam rapidamente.
- Uma importação antiga salva no navegador pode se sobrepor ao dado novo, se não houver comparação de datas.

---

## 6. Avaliação da conexão com o Snowflake

### 6.1 Por que o navegador não pode conectar diretamente

O HTML e o JavaScript são visíveis a qualquer usuário. Uma credencial ali estaria exposta, mesmo ofuscada. **É necessário um backend.**

### 6.2 Autenticação e permissões

| Item | Recomendação |
|---|---|
| Usuário | Conta técnica `TYPE = SERVICE`, exclusiva do sistema |
| Autenticação | **Par de chaves**. A documentação do Snowflake prevê o bloqueio de senha para usuários de serviço entre agosto e outubro de 2026, com data variável por conta |
| Permissão | Somente leitura em **duas views**; sem acesso direto às tabelas brutas |
| Rede | Política de rede limitada aos IPs do backend |
| Warehouse | Uso permitido em um único, pequeno e com limite de créditos |
| Sessão | Tempo máximo por consulta e etiqueta de identificação (`QUERY_TAG`) |

Publicar também a FISC como view permite conceder acesso apenas a ela. **[Validar]** quem será o dono das views e se `SB_TATICO_PA` é um ambiente adequado para produção.

### 6.3 Processo de atualização

1. Impedir que duas atualizações ocorram ao mesmo tempo.
2. Consultar NC e, em seguida, FISC.
3. Validar o resultado (seção 6.4).
4. Gravar as duas bases como uma nova versão.
5. Só então substituir a versão publicada.

Havendo falha em qualquer etapa, **a última versão válida continua no ar**, com a data visível.

### 6.4 Verificações antes de publicar

| Verificação | Ação |
|---|---|
| Colunas obrigatórias ou `DATA_VENCIMENTO` ausentes ou vazias | Bloquear |
| `DEFEITO_ID` repetido | Bloquear |
| Quantidade de linhas com queda anormal | Bloquear |
| Empresa ou regional não mapeada acima de 0,1% | Alertar |
| Menos de 99% das NC localizadas na FISC | Alertar |
| Status, cliente ou área desconhecidos | Alertar |

### 6.5 Erros e indisponibilidade

| Situação | Comportamento |
|---|---|
| Snowflake fora do ar | Manter a última versão e mostrar aviso |
| Consulta lenta | Encerrar no limite, tentar de novo com espera crescente e número máximo de tentativas |
| Credencial inválida | Não insistir; alertar o responsável |
| Backend fora do ar | Usar a base salva no navegador ou a importação manual |

### 6.6 Grandes volumes, cache e monitoramento

- Ler o resultado em lotes no backend. Não é necessário paginar para o navegador: a NC completa compactada tem cerca de 2 MB (seção 10.1).
- O snapshot é o cache principal. O Snowflake também reaproveita resultados idênticos por 24 horas quando os dados não mudaram, mas não convém depender disso.
- Registrar por atualização: início, duração, linhas, versão, identificador da consulta, origem (automática ou botão) e erro.

---

## 7. Arquitetura recomendada

```mermaid
flowchart LR
  U[Usuário] -->|login corporativo| W
  subgraph R[Render — um Web Service]
    W[Frontend atual + API]
    J[Atualização agendada ou por botão]
    S[(Última versão válida)]
    J --> S --> W
  end
  J -->|par de chaves, somente leitura| V
  subgraph F[Snowflake]
    V[2 views] --- T[Tabelas SISCO]
  end
```

### 7.1 Decisões

| Decisão | Motivo |
|---|---|
| **Um serviço para frontend e API** | O login protege também o HTML, que contém dados. Mesma origem, sem necessidade de CORS |
| **Snapshot, e não consulta por usuário** | Abrir o sistema não consome Warehouse, e todos veem a mesma versão |
| **Regras continuam no frontend** | O backend entrega linhas; as funções atuais aplicam as regras. Evita duas implementações divergentes |
| **Python com FastAPI** | O conector Snowflake é maduro em Python. Node.js também atenderia; a escolha depende da equipe |
| **Importação manual mantida** | Serve de contingência e de base para comparação |

### 7.2 API proposta

| Rota | Função |
|---|---|
| `GET /api/status` | Disponibilidade, versão, data da consulta e se há atualização em curso |
| `GET /api/bases/atual` | NC e FISC da mesma versão, compactadas |
| `POST /api/atualizar` | Solicita atualização; perfil autorizado e intervalo mínimo |

A API não deve aceitar SQL nem parâmetros livres.

### 7.3 Fluxo para o usuário

1. O sistema abre com a última versão disponível, sem esperar o Snowflake.
2. Consulta `/api/status` e baixa os dados **somente se a versão for nova**.
3. Processa NC, depois FISC, e recalcula o Gerador quando aplicável.
4. Mostra: **"Dados do SISCO até … · Consultado em …"**. São duas datas: a da carga no Snowflake e a da consulta.
5. Se surgir versão nova durante o uso, aparece "Nova atualização disponível — aplicar", sem perder filtros.

### 7.4 Frequência

| Forma | Recomendação |
|---|---|
| Automática | Começar com 2 a 4 vezes por dia útil |
| Botão | Intervalo mínimo de 15 a 30 minutos, compartilhado entre todos |

**[Validar]** A frequência de carga de `EQTLINFO_RAW`. Se ela for diária, consultar mais de uma vez por dia não traz dado novo.

### 7.5 Alterações futuras no frontend

O visual e os cálculos permanecem. Será necessário:

- separar o trecho de `importarArquivos` que aplica NC e FISC, para que arquivo e API usem o mesmo caminho;
- criar a verificação de versão, o aviso e o botão;
- definir a precedência entre API, importação manual e base salva;
- preservar filtros e data de corte;
- retirar as bases embarcadas do HTML quando a API estiver estável.

---

## 8. Compatibilidade com a Render

| Pergunta | Resposta |
|---|---|
| O site estático pode ser mantido? | **Tecnicamente, sim.** Não recomendo: o HTML, com dados embarcados, seria público. A documentação consultada não mostrou login nativo para Static Site **[Validar]** |
| É necessário backend? | **Sim** |
| Qual serviço? | **Web Service** pago, entregando frontend e API |
| E a opção gratuita? | Inadequada: suspende após 15 minutos sem acesso e leva cerca de 1 minuto para voltar |
| É preciso Docker? | Não; a Render executa Python ou Node diretamente |

### 8.1 Onde agendar a atualização

| Opção | Avaliação |
|---|---|
| **Dentro do Web Service** | Mais simples. Exige uma única instância e trava contra execução dupla |
| **Cron Job da Render** | Agendamento separado, mínimo de US$ 1 por mês. Não acessa disco persistente; deve acionar a API ou gravar em armazenamento externo |

### 8.2 Onde guardar o snapshot

Um disco persistente atende ao início. Ele limita o serviço a uma instância e provoca alguns segundos de indisponibilidade a cada publicação. Para crescer, usar banco ou armazenamento de objetos.

### 8.3 Variáveis de ambiente

| Variável | Sensível |
|---|:---:|
| `SNOWFLAKE_ACCOUNT`, `SNOWFLAKE_USER`, `SNOWFLAKE_ROLE` | Interna |
| `SNOWFLAKE_WAREHOUSE`, `SNOWFLAKE_DATABASE`, `SNOWFLAKE_SCHEMA` | Interna |
| `SNOWFLAKE_PRIVATE_KEY_PASSPHRASE` | **Sim** |
| Credenciais do login corporativo e segredo de sessão | **Sim** |
| Horários, intervalo mínimo e tempo limite | Não |

A chave privada deve ficar em **Secret File** (`/etc/secrets/`), nunca no repositório ou em `render.yaml`.

### 8.4 Limitações relevantes

- **Região:** a Render lista Oregon, Ohio, Virgínia, Frankfurt e Singapura, sem opção no Brasil. Os dados sairiam do país, o que exige avaliação de LGPD e Segurança da Informação.
- **IP de saída:** por padrão, as faixas são compartilhadas com outros clientes. IP dedicado exige plano Pro ou superior e tem custo adicional.
- **Conectividade:** se o Snowflake da empresa só aceitar rede privada ou VPN, a Render pode não conseguir conectar. **[Validar]**

---

## 9. Análise de segurança

### 9.1 Situação atual

| Risco | Evidência |
|---|---|
| Dados dentro do HTML | **[Fato]** NC, FISC e obras estão embarcadas |
| Sem controle de acesso | **[Fato]** Não existe login no sistema |
| Dados pessoais | **[Fato]** Há identificação de fiscais (90 códigos) e observações em texto livre |
| Repositório | Estava **público** em verificação anterior. **[Validar]** a situação atual |

Se esteve público, torná-lo privado não apaga cópias nem o histórico. O caso deve ser levado à Segurança da Informação.

### 9.2 Controles necessários

| Controle | Prioridade |
|---|:---:|
| Repositório privado e histórico avaliado | Antes de iniciar |
| Login corporativo (por exemplo, Microsoft Entra ID) no frontend **e** na API | Obrigatório |
| Autenticação por par de chaves, com rotação | Obrigatório |
| Permissão somente leitura em duas views | Obrigatório |
| Política de rede no Snowflake | Obrigatório |
| Não buscar nome e matrícula do fiscal na FISC, pois não são usados | Obrigatório |
| Registros sem credenciais e sem dados pessoais | Obrigatório |
| Atualização por botão restrita a perfis autorizados | Recomendado |
| Avaliar a necessidade de `IDFISCAL` e das observações na NC | Recomendado |

As observações e o fiscal são usados em telas atuais. Retirá-los reduziria a exposição, mas também funcionalidades; é uma decisão de negócio.

### 9.3 Dados no navegador

O sistema grava as bases no IndexedDB. Com a API, convém definir prazo de validade e limpeza ao sair, sobretudo em computadores compartilhados.

---

## 10. Desempenho e custos

### 10.1 Medições **[Fato]**

Com as 82.176 NC reais, em uma estação de trabalho:

| Medida | Resultado |
|---|---:|
| NC em linhas, formato JSON | 32,7 MB |
| A mesma NC compactada | **2,0 MB** |
| Formato otimizado já usado pelo sistema, NC + FISC | 7,9 MB; 0,9 MB compactado |
| Processar NC e atualizar as telas | **1,2 a 1,8 s** |

O volume é adequado ao navegador. O ponto de atenção é o processamento travar a tela por cerca de 1 a 2 segundos; por isso, a versão nova deve ser aplicada com ação do usuário.

**Não medido:** tempo das consultas no Snowflake, créditos consumidos e memória do backend.

### 10.2 Custo do Snowflake

O Warehouse cobra por segundo, com mínimo de 60 segundos a cada ativação. O X-Small consome 1 crédito por hora.

```text
Créditos por mês ≈ atualizações por mês × minutos ativos ÷ 60 × créditos por hora
```

Simulação com **3 minutos ativos por atualização**, valor ilustrativo **[Hipótese]**, e X-Small:

| Modelo | Atualizações por mês | Créditos por mês |
|---|---:|---:|
| Snapshot, 4 vezes por dia útil | 88 | 4,4 |
| Snapshot, de hora em hora, todos os dias | 720 | 36 |
| Consulta a cada abertura: 20 usuários, 5 vezes por dia útil | 2.200 | 110 |

No último caso, aberturas simultâneas podem compartilhar o Warehouse e reduzir o total. O valor em reais depende do contrato da empresa. **[Validar]**

Controles: suspensão automática em cerca de 60 segundos, limite mensal de créditos e tempo máximo por consulta.

### 10.3 Custo da Render

| Item | Referência encontrada |
|---|---:|
| Web Service, 0,5 CPU e 512 MB | US$ 7 por mês |
| Web Service, 1 CPU e 2 GB | US$ 25 por mês |
| Cron Job, se usado | a partir de US$ 1 por mês |
| Conjunto de IPs dedicados | US$ 100 por mês, além do plano Pro |
| Disco persistente | Por GB; valor não confirmado |

Os preços vêm de páginas da própria Render, mas **não foram confirmados na tabela oficial**; confira antes de orçar. Recomendo começar com 2 GB: 82 mil linhas com textos podem ultrapassar 512 MB em Python, conforme a implementação. **[Hipótese]** O IP dedicado, se exigido, será o maior custo.

---

## 11. Comparação dos cenários

| Critério | 1. Manter Excel | 2. Estático + API com consulta direta | **3. Serviço único com snapshot** | 4. Aplicação dentro do Snowflake ou da rede corporativa |
|---|---|---|---|---|
| **Implementação** | Nenhuma | Média | Média | Média a alta |
| **Segurança** | Baixa: sem login, arquivos circulando | Média: o HTML estático continua público | **Alta**, com login e chave | **Muito alta**: os dados não saem do ambiente |
| **Desempenho** | Depende do arquivo e do usuário | Espera a consulta a cada uso | **Rápido e previsível** | Rápido, se usar snapshot |
| **Custo operacional** | Só trabalho manual | Maior consumo de Warehouse | **Baixo e previsível** | **[Validar]** |
| **Manutenção** | Repetitiva, sujeita a erro | Dois serviços | **Um serviço** | Depende da TI |
| **Escalabilidade** | Baixa | Limitada pelo Warehouse | **Boa** | Boa |
| **Impacto no sistema** | Nenhum | Baixo | **Baixo** | Baixo a médio |
| **Falha do Snowflake** | Não afeta | Interrompe a atualização e a leitura | **Mantém a última versão** | Afeta, se hospedado nele |

- **Cenário 3 é o recomendado** para a Render.
- **Cenário 4 é o plano B**, caso a empresa não autorize dados fora do país ou acesso externo ao Snowflake. O Snowpark Container Services permite publicar aplicações web, mas exige que cada usuário tenha acesso ao Snowflake.
- **Cenário 1** deve continuar como contingência durante a transição.

---

## 12. Riscos e limitações

| ID | Risco | Probabilidade | Impacto | Mitigação |
|---|---|:---:|:---:|---|
| R1 | Vencidos zerados por `DATA_VENCIMENTO` nula | **Certa**, sem ajuste | **Alto** | Corrigir a origem e bloquear a publicação se vier vazia |
| R2 | Gerador recusa defeitos novos pelo status SAP | **Alta** | **Alto** | Ajustar o formato e testar com base mestre real |
| R3 | Linhas multiplicadas na NC | Média | Alto | Validar V1 e V2 (Anexo A) |
| R4 | Data de cadastro diferente da do Excel | Média | **Alto** | Comparar linha a linha |
| R5 | Exposição de dados | Alta, na situação atual | **Alto** | Login, repositório privado e view reduzida |
| R6 | Segurança não autoriza Render ou acesso externo | Média | **Alto** | Consultar antes; plano B no cenário 4 |
| R7 | NC sem fiscalização correspondente (S11) | Alta | Baixo a médio | Alinhar filtros |
| R8 | Carga atrasada ou incompleta em `EQTLINFO_RAW` | Média | Médio | Mostrar a data da carga e verificar volume |
| R9 | Mudança de estrutura nas tabelas do SISCO | Média | Médio | Views como contrato e verificação de colunas |
| R10 | Status novo classificado como contestação (S5) | Média | Médio | Alertar valores não previstos |
| R11 | Atualização altera notas durante o uso (Gerador aplicado) | Média | Médio | Aplicar somente com confirmação |
| R12 | Views em ambiente sem garantia de continuidade | **[Validar]** | Médio | Definir dono e ambiente de produção |

### Limitações deste estudo

- Não houve acesso ao Snowflake: as consultas foram analisadas pelo texto, sem execução.
- A comparação usou o relatório NC embarcado. Não havia Excel da FISC com datas e status.
- O Gerador não foi executado com base mestre real; apenas sua regra de status foi testada.

---

## 13. Plano de implementação

| Etapa | Conteúdo | Critério para avançar |
|---|---|---|
| **0. Decisões e segurança** | Repositório privado; aprovação da Segurança e LGPD; dono das views; acesso de rede | Autorizações registradas |
| **1. Validação das consultas** | Executar as verificações do Anexo A; resolver S1, S2, S9 e S11 | Nenhum ponto crítico aberto |
| **2. Prova de equivalência** | Comparar SQL e Excel extraídos no mesmo momento | Critérios da seção 14 atendidos |
| **3. Acesso técnico** | Usuário de serviço, chave, permissões, Warehouse e limites | Leitura apenas nas duas views |
| **4. Backend** | Consulta, verificações, snapshot, API, login e registros | Falha simulada mantém a versão anterior |
| **5. Frontend** | Caminho único de ingestão, aviso, botão e data de atualização | Mesmos resultados da importação manual |
| **6. Operação paralela** | Excel e Snowflake lado a lado por ao menos um ciclo mensal | Diferenças zeradas ou explicadas |
| **7. Virada** | Snowflake como fonte principal; Excel como contingência | Aprovação da área responsável |

As etapas 0 a 2 não exigem desenvolvimento e respondem se vale seguir. **Recomendo não iniciar a etapa 4 antes de concluí-las.**

---

## 14. Testes de equivalência

### 14.1 Testes já realizados **[Fato]**

A NC embarcada foi convertida em linhas com os nomes de coluna do SQL e processada pelas funções reais, em uma cópia de teste:

| Cenário simulado | Resultado |
|---|---|
| Mesmos dados, formato do SQL | Todos os totais idênticos |
| Ordem invertida, como no SQL | Idênticos |
| Datas no formato ISO | Idênticos |
| Cada linha duplicada | Idênticos; 82.176 repetições removidas |
| **Vencimento vazio, como no SQL** | **Vencidos: 43.137 → 0. P1 vencidos: 11.575 → 0. O teste NC-07 falha** |
| Vencimento calculado por cadastro + prazo | Idênticos: 43.137 vencidos |
| FISC com cabeçalhos do SQL | Cruzamento idêntico |
| FISC sem as 8 notas que não têm contrato na NC | 76 NC sem fiscalização localizada; grupo Corporativo perde 56 |

No teste de duplicação, as cópias eram iguais. Se a regional variar entre as cópias, o resultado pode mudar.

O último teste supõe que contrato vazio na NC significa contrato nulo no SISCO. **[Hipótese]**

> O código de verificação (hash) exibido pelo sistema **não serve** para comparar as fontes: ele mudou mesmo com dados idênticos, porque depende da ordem dos códigos.

### 14.2 Comparação Excel × Snowflake

Extrair os dois no **mesmo momento** e comparar:

| Nível | O que comparar | Critério |
|---|---|---|
| Chaves | `DEFEITO_ID` e `NOTA PROJ` presentes em um só lado | Zero, ou cada caso explicado |
| Unicidade | IDs repetidos | Zero |
| Campos | Todas as colunas da seção 4, linha a linha | Zero diferença em chaves, datas, validade, status e prioridade |
| Totais | Válidos, inválidos, resolvidos, abertos, vencidos, P1 | Iguais |
| Recortes | Por distribuidora, regional, natureza, fase, área e cliente | Iguais |
| Aging | Com a mesma data de corte | Igual |
| Gerador | Apontados, tratados, novos e nota | Iguais |
| Notas oficiais | Antes e depois da carga | Inalteradas, sem Gerador aplicado |

### 14.3 Testes de operação

- Snowflake indisponível, consulta lenta e credencial inválida.
- NC atualizada e FISC com falha: nada deve ser publicado.
- Dois pedidos de atualização simultâneos: apenas uma consulta.
- Acesso sem login ao HTML e à API: negado.
- Usuário com filtros ativos recebe nova versão: filtros preservados.
- Importação manual continua funcionando.

---

## 15. Parecer final de viabilidade

**Parecer: viável com condicionantes.**

**1. É tecnicamente viável eliminar a importação manual dessas duas bases?**
Sim. Os nomes das colunas coincidem, o volume é adequado e as funções atuais processam os dados nesse formato. A eliminação só deve ocorrer após a prova de equivalência. A base do indicador e a apuração anterior continuam manuais.

**2. É possível manter o frontend atual?**
Sim. Visual, cálculos e módulos permanecem. São necessários ajustes pontuais na entrada dos dados.

**3. Precisaremos de um backend?**
Sim, obrigatoriamente. Sem ele, a credencial do Snowflake ficaria exposta.

**4. Qual arquitetura você recomenda para a Render?**
Um Web Service pago, com login corporativo, que entrega o frontend e a API e mantém um snapshot atualizado em horários definidos ou por botão.

**5. Quais são os principais riscos?**
Vencidos zerados, status SAP incompatível, linhas multiplicadas na NC, data de cadastro sem equivalência comprovada e exposição de dados.

**6. O que precisa ser resolvido antes de iniciar a implementação?**

- Definir a origem de `DATA_VENCIMENTO`.
- Definir o formato do status SAP.
- Confirmar a unicidade das linhas da NC.
- Confirmar que `DATA_CADASTRO` é a mesma do Excel.
- Alinhar os filtros entre NC e FISC.
- Obter autorização de Segurança e LGPD para hospedar na Render.
- Tornar o repositório privado.

**7. Existe algum impedimento que inviabilize a proposta?**
Não há impedimento técnico identificado. O único ponto que pode inviabilizar a **hospedagem na Render** é a política da empresa sobre dados fora do país e acesso externo ao Snowflake. Nesse caso, a solução continua possível no cenário 4.

---

## Anexo A — Verificações a executar no Snowflake

São somente leitura e usam apenas objetos e colunas citados nas consultas do projeto. V3 a V5 supõem a view já criada.

```sql
-- V1. Versões repetidas em REGIONAL e MUNICIPIO (esperado para não multiplicar: nenhuma linha)
SELECT regional_id, empresa_id, COUNT(*) AS versoes
FROM EQTLINFO_RAW.SISCO.REGIONAL
GROUP BY 1, 2 HAVING COUNT(*) > 1 ORDER BY versoes DESC LIMIT 20;

SELECT municipio_id, empresa_id, COUNT(*) AS versoes
FROM EQTLINFO_RAW.SISCO.MUNICIPIO
GROUP BY 1, 2 HAVING COUNT(*) > 1 ORDER BY versoes DESC LIMIT 20;

-- V2. DEFEITOS_OBRA também guarda versões? (esperado: valores iguais)
SELECT COUNT(*) AS linhas, COUNT(DISTINCT id_defeito) AS defeitos
FROM EQTLINFO_RAW.SISCO.DEFEITOS_OBRA;

-- V3. A view tem uma linha por defeito? (esperado: valores iguais)
SELECT COUNT(*) AS linhas, COUNT(DISTINCT DEFEITO_ID) AS defeitos
FROM SB_TATICO_PA.OBRAS.VW_DEFEITOS_FISCALIZACAO;

-- V4. Datas disponíveis e período
SELECT COUNT(DATA_CADASTRO) AS com_cadastro, COUNT(DATA_VENCIMENTO) AS com_vencimento,
       MIN(TO_DATE(DATA_FISCALIZACAO, 'DD/MM/YYYY')) AS primeira,
       MAX(TO_DATE(DATA_FISCALIZACAO, 'DD/MM/YYYY')) AS ultima
FROM SB_TATICO_PA.OBRAS.VW_DEFEITOS_FISCALIZACAO;

-- V5. Valores usados nas classificações
SELECT PRI_DESCRICAO, STATUS_DEFEITO, IDSTATUSFISCAL, COUNT(*) AS linhas
FROM SB_TATICO_PA.OBRAS.VW_DEFEITOS_FISCALIZACAO
GROUP BY 1, 2, 3 ORDER BY linhas DESC;

-- V6. Status de defeito fora do de-para (esperado: nenhum sem explicação)
SELECT df_status, COUNT(*) AS linhas
FROM EQTLINFO_RAW.SISCO.DEFEITOS_OBRA
WHERE df_status IS NULL OR df_status NOT IN (1, 2, 3, 4, 5, 8, 9)
GROUP BY 1;

-- V7. Defeitos cuja fiscalização é excluída pela consulta de FISC
SELECT COUNT(*) AS defeitos
FROM EQTLINFO_RAW.SISCO.DEFEITOS_OBRA d
JOIN EQTLINFO_RAW.SISCO.OBRAS_FISCALIZACAO f ON f.obras_fiscalizacao_id = d.obra_id
WHERE f.contrato_fiscalizacao_id IS NULL
   OR f.status_sisco_fiscalizacao_id = 1000
   OR f.status_sisco_fiscalizacao_id IS NULL;

-- V8. Notas com mais de uma fiscalização ou mais de um cliente
SELECT cod_nota, COUNT(*) AS fiscalizacoes, COUNT(DISTINCT tipo_fiscalizacao) AS clientes
FROM EQTLINFO_RAW.SISCO.OBRAS_FISCALIZACAO
WHERE contrato_fiscalizacao_id IS NOT NULL AND status_sisco_fiscalizacao_id <> 1000
GROUP BY 1 HAVING COUNT(*) > 1 ORDER BY fiscalizacoes DESC;

-- V9. Códigos de defeito com mais de uma definição (esperado: nenhuma linha)
SELECT tb_codigo, COUNT(DISTINCT tb_defeito_id) AS tipos, COUNT(DISTINCT tdf_prioridade) AS prioridades
FROM EQTLINFO_RAW.SISCO.TIPO_DEFEITO
GROUP BY 1 HAVING COUNT(DISTINCT tb_defeito_id) > 1 OR COUNT(DISTINCT tdf_prioridade) > 1;
```

Registrar também a duração, os dados lidos e os créditos de cada consulta completa, além da frequência de carga das tabelas.

Para a FISC, atenção a fiscalizações com status **nulo**: a condição `<> 1000` também as exclui, o que a V7 contabiliza.

## Anexo B — Referência para a comparação

Relatório NC embarcado, corte 02/12/2026:

| Medida | Valor |
|---|---:|
| Linhas / válidas / inválidas | 82.176 / 63.514 / 18.662 |
| Resolvidas / abertas | 7.742 / 55.772 |
| Vencidas / P1 vencidas | 43.137 / 11.575 |
| P1 válidas | 14.260 |
| Com cadastro e vencimento | 81.616 |
| Notas / PEPs distintos preenchidos | 7.990 / 7.932 |
| Códigos de defeito / categorias | 393 / 17 |
| NC por cliente: Tático / Corporativo / Outros / Não identificado | 32.769 / 37.219 / 9.941 / 2.247 |
| NC localizadas pela nota na FISC | 100% |

## Anexo C — Fontes externas

Consultadas em 16/12/2026. Preços e prazos podem mudar.

**Snowflake**
- [Fim do acesso por senha](https://docs.snowflake.com/en/user-guide/security-mfa-rollout)
- [Reaproveitamento de resultados](https://docs.snowflake.com/en/user-guide/querying-persisted-results)
- [Custo de processamento](https://docs.snowflake.com/en/user-guide/cost-understanding-compute) e [uso do Warehouse](https://docs.snowflake.com/en/user-guide/warehouses-considerations)
- [Snowpark Container Services](https://docs.snowflake.com/en/developer-guide/snowpark-container-services/working-with-services)

**Render**
- [Perguntas frequentes (suspensão do plano gratuito)](https://render.com/docs/faq)
- [Planos de processamento](https://render.com/docs/compute-plans), [preços](https://render.com/pricing), [hospedagem de APIs](https://render.com/hosting/apis) e [comparativo com preços](https://render.com/articles/render-vs-digitalocean-app-platform)
- [Cron Jobs](https://render.com/docs/cronjobs) e [discos persistentes](https://render.com/docs/disks)
- [Variáveis de ambiente e arquivos secretos](https://render.com/docs/configure-environment-variables)
- [Regiões](https://render.com/docs/regions)
- [IPs de saída](https://render.com/docs/outbound-ip-addresses), [IPs dedicados](https://render.com/docs/dedicated-ips) e [preço de lançamento](https://render.com/blog/dedicated-ips-for-your-services-on-render)
