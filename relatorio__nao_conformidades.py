/* =====================================================================
   RELATÓRIO DE FISCALIZAÇÃO - SISCO
   Grão: 1 linha por fiscalização (OBRAS_FISCALIZACAO.OBRAS_FISCALIZACAO_ID)
   Observação: nas tabelas filhas (TIMELINE_FISCALIZACAO, DEFEITOS_OBRA,
   MATERIAIS_OBRA) a coluna OBRA_ID guarda o OBRAS_FISCALIZACAO_ID.
   ===================================================================== */

WITH

/* ---------------------------------------------------------------------
   1. DIMENSÕES / DE-PARA
   --------------------------------------------------------------------- */
distribuidora AS (   -- a tabela SISCO.EMPRESA está vazia, então o de-para fica aqui
    SELECT column1 AS empresa_id, column2 AS distribuidora
    FROM VALUES
        (2, 'EQUATORIAL GOIAS'),
        (4, 'EQUATORIAL MARANHAO'),
        (5, 'EQUATORIAL PARA'),
        (6, 'EQUATORIAL PIAUI'),
        (7, 'EQUATORIAL ALAGOAS'),
        (8, 'EQUATORIAL R. G. DO SUL'),
        (9, 'EQUATORIAL AMAPA')
),

usuario AS (         -- a tabela guarda snapshots: fica só o mais recente de cada usuário
    SELECT usuario_id, usu_nome
    FROM EQTLINFO_RAW.SISCO.USUARIO
    QUALIFY ROW_NUMBER() OVER (PARTITION BY usuario_id ORDER BY data_dados DESC) = 1
),

municipio AS (
    SELECT municipio_id, empresa_id, regional_id, mn_nome
    FROM EQTLINFO_RAW.SISCO.MUNICIPIO
    QUALIFY ROW_NUMBER() OVER (PARTITION BY municipio_id, empresa_id ORDER BY data_dados DESC) = 1
),

regional AS (
    SELECT regional_id, empresa_id, ute_nome
    FROM EQTLINFO_RAW.SISCO.REGIONAL
    QUALIFY ROW_NUMBER() OVER (PARTITION BY regional_id, empresa_id ORDER BY data_dados DESC) = 1
),

/* ---------------------------------------------------------------------
   2. BASE: fiscalizações com contrato de fiscalização
      (exclui status 1000 = "Retirado da Fiscalização por processo Manual")
   --------------------------------------------------------------------- */
fiscalizacao AS (
    SELECT *
    FROM EQTLINFO_RAW.SISCO.OBRAS_FISCALIZACAO
    WHERE contrato_fiscalizacao_id IS NOT NULL
      AND status_sisco_fiscalizacao_id <> 1000
),

/* ---------------------------------------------------------------------
   3. DATAS DO PROCESSO (timeline da fiscalização: 1ª entrada em cada status)
      30 Em Roteirização | 35 Roteirizado | 37 Devolvido de Campo
      41 Contestação Parceira | 69 Concluído | 90 Capitalização
      Obras antigas/migradas não têm timeline completa: no SELECT final as
      colunas de data da própria OBRAS_FISCALIZACAO entram como fallback.
   --------------------------------------------------------------------- */
datas_fiscalizacao AS (
    SELECT
        obra_id                                                AS obras_fiscalizacao_id,
        MIN(IFF(status_id_atual = 30, tln_data, NULL))         AS dt_em_roteirizacao,
        MIN(IFF(status_id_atual = 35, tln_data, NULL))         AS dt_despacho_fiscal,
        MIN(IFF(status_id_atual = 37, tln_data, NULL))         AS dt_conclusao_campo,
        MIN(IFF(status_id_atual IN (41, 69, 90), tln_data, NULL)) AS dt_conclusao_fiscalizacao
    FROM EQTLINFO_RAW.SISCO.TIMELINE_FISCALIZACAO
    GROUP BY obra_id
),

/* ---------------------------------------------------------------------
   4. DATAS DO TRATAMENTO DE NÃO CONFORMIDADES (timeline dos defeitos: última ação)
   --------------------------------------------------------------------- */
datas_nao_conformidade AS (
    SELECT
        d.obra_id                                                                         AS obras_fiscalizacao_id,
        MAX(IFF(t.acao ILIKE '%PELO PARCEIRA',                    t.data_acao, NULL))     AS dt_analise_executor,
        MAX(IFF(t.acao ILIKE '%PELO FISCALIZADORA',               t.data_acao, NULL))     AS dt_analise_regional,
        MAX(IFF(t.fase = 'JUIZADO' OR t.acao ILIKE 'JU%ZADO%',    t.data_acao, NULL))     AS dt_analise_juizado,
        MAX(IFF(t.fase IN ('CORRIGIR', 'JUSTIFICAR'),             t.data_acao, NULL))     AS dt_tratamento_nc,
        MAX(IFF(t.acao ILIKE 'CORRE%PELA VALIDA%',                t.data_acao, NULL))     AS dt_validacao_tratamento,
        MAX(IFF(t.acao ILIKE 'JUSTIFICATIVA%PELA VALIDA%',        t.data_acao, NULL))     AS dt_validacao_justificativa
    FROM EQTLINFO_RAW.SISCO.TIMELINE_DEFEITOS_OBRA t
    JOIN EQTLINFO_RAW.SISCO.DEFEITOS_OBRA          d ON d.id_defeito = t.id_defeito
    GROUP BY d.obra_id
),

/* ---------------------------------------------------------------------
   5. QUANTIDADES DE NÃO CONFORMIDADES
      DF_STATUS 9 = invalidado (aceito pela fiscalizadora) | 8 = tratado
   --------------------------------------------------------------------- */
qtd_nao_conformidade AS (
    SELECT
        d.obra_id                                              AS obras_fiscalizacao_id,
        COUNT(*)                                               AS nc_apontadas,
        COUNT_IF(d.df_status <> 9)                             AS nc_validas,
        COUNT_IF(d.df_status =  9)                             AS nc_invalidadas,
        COUNT_IF(d.situacao_correcao = 'JUSTIFICADO')          AS nc_justificadas,
        COUNT_IF(d.df_status =  8)                             AS nc_tratadas,
        COUNT_IF(d.df_status NOT IN (8, 9))                    AS nc_pendentes,
        COUNT_IF(td.tdf_prioridade = 'P1')                     AS p1,
        COUNT_IF(td.tdf_prioridade = 'P2')                     AS p2,
        COUNT_IF(td.tdf_prioridade = 'P3')                     AS p3
    FROM EQTLINFO_RAW.SISCO.DEFEITOS_OBRA     d
    LEFT JOIN EQTLINFO_RAW.SISCO.TIPO_DEFEITO td ON td.tb_defeito_id = d.tb_defeito_id
    GROUP BY d.obra_id
),

/* ---------------------------------------------------------------------
   6. QUANTIDADES DE MATERIAIS (as built da fiscalização)
      ID_TIPO_ATIVO: 1 POSTE | 2 CONDUTOR | 3 INSTALAÇÃO TRANSFORMADORA
   --------------------------------------------------------------------- */
materiais_classificados AS (
    SELECT
        obra_id AS obras_fiscalizacao_id,
        qtde_fiscalizacao,
        CASE
            WHEN id_tipo_ativo = 1                THEN 'POSTE'
            WHEN id_tipo_ativo = 3                THEN 'TRAFO'
            WHEN mat_descricao ILIKE '%MEDIDOR%'  THEN 'MEDIDOR'
            WHEN mat_descricao ILIKE 'CHAVE%'     THEN 'CHAVE'
            WHEN id_tipo_ativo = 2                THEN 'CONDUTOR'
            ELSE 'DEMAIS'
        END AS categoria
    FROM EQTLINFO_RAW.SISCO.MATERIAIS_OBRA
),

qtd_materiais AS (
    SELECT
        obras_fiscalizacao_id,
        SUM(IFF(categoria = 'POSTE',   qtde_fiscalizacao, 0)) AS fisc_poste,
        SUM(IFF(categoria = 'MEDIDOR', qtde_fiscalizacao, 0)) AS fisc_medidor,
        SUM(IFF(categoria = 'CHAVE',   qtde_fiscalizacao, 0)) AS fisc_chave,
        SUM(IFF(categoria = 'TRAFO',   qtde_fiscalizacao, 0)) AS fisc_trafo,
        SUM(IFF(categoria = 'DEMAIS',  qtde_fiscalizacao, 0)) AS fisc_demais
    FROM materiais_classificados
    GROUP BY obras_fiscalizacao_id
)

/* ---------------------------------------------------------------------
   7. RELATÓRIO FINAL
   --------------------------------------------------------------------- */
SELECT
    -- IDENTIFICAÇÃO SISCO
    f.obras_fiscalizacao_id                                   AS "ID",
    f.origem_carga                                            AS "ORIGEM_CARGA",

    -- DADOS DA OBRA/SERVIÇO
    dis.distribuidora                                         AS "DISTRIBUIDORA",
    reg.ute_nome                                              AS "REGIONAL",
    mun.mn_nome                                               AS "MUNICIPIO",
    UPPER(TRIM(f.zona))                                       AS "ZONA",
    -- coordenadas vêm gravadas sem o ponto decimal (ex.: -301343250041,00 = -30.1343250041)
    TRY_TO_DOUBLE(REPLACE(f.latitude,  ',', '.')) / 1e10      AS "LATITUDE",
    TRY_TO_DOUBLE(REPLACE(f.longitude, ',', '.')) / 1e10      AS "LONGITUDE",
    f.cod_nota                                                AS "NOTA PROJ",
    f.cod_pep                                                 AS "PEP",
    f.desc_projeto                                            AS "DESCRICAO PEP",
    tp.tipo_projeto_descricao                                 AS "TIPO DE OBRA(PI)",
    tp.tipo_descricao_completo                                AS "DESCRIÇÃO TIPO DE OBRA(PI)",
    COALESCE(f.parc_responsavel, peo.nome_empresa_parceira)  AS "EXECUTOR DA OBRA",
    st_usu.status_descricao || '-' || st_sis.status_descricao AS "STATUS DA OBRA SAP(ATUALIZADO)",

    -- INFORMAÇÕES DO PROCESSO DE FISCALIZAÇÃO
    f.tipo_fiscalizacao                                       AS "CLIENTE DA FISCALIZACAO",
    TRIM(cf.contrato_fiscalizacao_descricao)                  AS "EMPRESA FISCALIZADORA",
    f.equipe                                                  AS "MATRÍCULA DO FISCAL",
    usu.usu_nome                                              AS "NOME DO FISCAL",
    f.visita                                                  AS "VISITA",
    ss_fisc.descricao                                         AS "STATUS SISCO",
    ss_obra.descricao                                         AS "STATUS_OBRA CAMPO",

    -- GESTÃO DE DATAS DA FISCALIZAÇÃO
    COALESCE(df.dt_em_roteirizacao::DATE, f.data_inicio::DATE)                 AS "INSERÇÃO DA DEMANDA NO SISCO FISCALIZAÇÃO",
    COALESCE(df.dt_em_roteirizacao::DATE, f.data_inicio::DATE)                 AS "ENVIO PARA EMPRESA FISCALIZADORA",
    COALESCE(f.data_atribuicao_fiscal, df.dt_despacho_fiscal::DATE)            AS "DESPACHO PARA FISCAL DE CAMPO",
    COALESCE(f.data_da_fiscalizacao, df.dt_conclusao_campo::DATE)              AS "CONCLUSÃO DA FISCALIZACAO EM CAMPO",
    COALESCE(f.data_entrega_relatorio_campo, df.dt_conclusao_fiscalizacao::DATE) AS "CONCLUSÃO DA FISCALIZACAO",

    -- GESTÃO DE DATAS - TRATAMENTO DE NÃO CONFORMIDADES
    dnc.dt_analise_executor::DATE                             AS "ANÁLISE EXECUTOR DA OBRA",
    dnc.dt_analise_regional::DATE                             AS "ANÁLISE REGIONAL",
    dnc.dt_analise_juizado::DATE                              AS "ANÁLISE JUIZADO",
    dnc.dt_tratamento_nc::DATE                                AS "TRATAMENTO NÃO CONFORMIDADES",
    dnc.dt_validacao_tratamento::DATE                         AS "VALIDAÇÃO DO TRATAMENTO DAS NÃO CONFORMIDADES",
    dnc.dt_validacao_justificativa::DATE                      AS "VALIDAÇÃO DA JUSTIFICATIVA NÃO CONFORMIDADES",

    -- QUANTIDADES - VERSÃO AS BUILT DA FISCALIZAÇÃO
    COALESCE(qm.fisc_poste,   0)                              AS "FISC POSTE RD",
    COALESCE(qm.fisc_medidor, 0)                              AS "FISC MEDIDOR",
    COALESCE(qm.fisc_chave,   0)                              AS "FISC CHAVE",
    COALESCE(qm.fisc_trafo,   0)                              AS "FISC TRAFO",
    COALESCE(qm.fisc_demais,  0)                              AS "FISC DEMAIS EQUIPAMENTOS",

    -- QUANTIDADES - TRATAMENTO DE NÃO CONFORMIDADES
    COALESCE(qnc.nc_apontadas,    0)                          AS "NÃO CONFORMIDADES APONTADAS",
    COALESCE(qnc.nc_validas,      0)                          AS "NÃO CONFORMIDADES VÁLIDAS",
    COALESCE(qnc.nc_invalidadas,  0)                          AS "NÃO CONFORMIDADES INVALIDADOS",
    COALESCE(qnc.nc_justificadas, 0)                          AS "NÃO CONFORMIDADES JUSTIFICADOS",
    COALESCE(qnc.nc_tratadas,     0)                          AS "NÃO CONFORMIDADES RETIRADAS/TRATADAS",
    COALESCE(qnc.nc_pendentes,    0)                          AS "NÃO CONFORMIDADES PENDENTES DE TRATAMENTO",

    -- QUANTIDADES - TIPOS DE NÃO CONFORMIDADES
    COALESCE(qnc.p1, 0)                                       AS "P1",
    COALESCE(qnc.p2, 0)                                       AS "P2",
    COALESCE(qnc.p3, 0)                                       AS "P3",

    -- NOTAS (gravadas pelo SISCO na fiscalização)
    f.nota_tecnica                                            AS "QUALIDADE TECNICA",
    f.nota_aderencia_fisica                                   AS "ADERENCIA FISICA",
    f.nota_aderencia_contabil                                 AS "ADERENCIA CONTABIL"

FROM fiscalizacao f
LEFT JOIN distribuidora                                  dis     ON dis.empresa_id = f.empresa_id
LEFT JOIN municipio                                      mun     ON mun.municipio_id = f.municipio_id
                                                                AND mun.empresa_id   = f.empresa_id
LEFT JOIN regional                                       reg     ON reg.regional_id  = f.regional_id
                                                                AND reg.empresa_id   = f.empresa_id
LEFT JOIN EQTLINFO_RAW.SISCO.TIPO_DE_PROJETO             tp      ON tp.tipo_projeto_id = f.tipo_projeto_id
LEFT JOIN EQTLINFO_RAW.SISCO.EMPRESA_PARCEIRA_EXEC_OBRA  peo     ON peo.empresa_parceira_obra_id = f.id_empresa_exec_obra_fisc
                                                                AND peo.empresa_id = 5   -- mesmo critério da query_fiscalização
LEFT JOIN EQTLINFO_RAW.SISCO.TIPO_STATUS                 st_sis  ON st_sis.statatus_id = f.status_sistema_id * 100
LEFT JOIN EQTLINFO_RAW.SISCO.TIPO_STATUS                 st_usu  ON st_usu.statatus_id = f.status_usuario_id * 100
LEFT JOIN EQTLINFO_RAW.SISCO.CONTRATOS_FISCALIZACAO      cf      ON cf.contrato_fiscalizacao_id = f.contrato_fiscalizacao_id
LEFT JOIN usuario                                        usu     ON usu.usuario_id = f.equipe
LEFT JOIN EQTLINFO_RAW.SISCO.STATUS_SISCO                ss_fisc ON ss_fisc.status_id = f.status_sisco_fiscalizacao_id
LEFT JOIN EQTLINFO_RAW.SISCO.STATUS_SISCO                ss_obra ON ss_obra.status_id = f.status_sisco_id
LEFT JOIN datas_fiscalizacao                             df      ON df.obras_fiscalizacao_id  = f.obras_fiscalizacao_id
LEFT JOIN datas_nao_conformidade                         dnc     ON dnc.obras_fiscalizacao_id = f.obras_fiscalizacao_id
LEFT JOIN qtd_nao_conformidade                           qnc     ON qnc.obras_fiscalizacao_id = f.obras_fiscalizacao_id
LEFT JOIN qtd_materiais                                  qm      ON qm.obras_fiscalizacao_id  = f.obras_fiscalizacao_id
ORDER BY f.obras_fiscalizacao_id DESC;
