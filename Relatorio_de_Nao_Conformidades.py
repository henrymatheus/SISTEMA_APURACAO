SB_TATICO_PA.OBRAS.VW_DEFEITOS_FISCALIZACAOCREATE OR REPLACE VIEW SB_TATICO_PA.OBRAS.VW_DEFEITOS_FISCALIZACAO AS
    SELECT
        dfo.id_defeito                                   AS DEFEITO_ID,
        td.tb_codigo                                     AS CODIGO,
        os.cod_nota                                      AS NOTA,
        LPAD(dfo.mslink::varchar, 8, '0')                AS BARRAMENTO,      -- aproximação: MSLINK do SISCO
        SUBSTR(os.cod_pep, 10, 3)                        AS SIGLA,
        os.parc_responsavel                              AS PARCEIRO,
        os.parc_responsavel                              AS IDPARCEIROS,
        CASE os.empresa_id                               -- tabela EMPRESA está vazia no RAW
            WHEN 2 THEN 'EQUATORIAL GOIAS'
            WHEN 4 THEN 'EQUATORIAL MARANHAO'
            WHEN 5 THEN 'EQUATORIAL PARA'
            WHEN 6 THEN 'EQUATORIAL PIAUI'
            WHEN 7 THEN 'EQUATORIAL ALAGOAS'
            WHEN 8 THEN 'EQUATORIAL R. G. DO SUL'
            WHEN 9 THEN 'EQUATORIAL AMAPA'
        END                                              AS EMPRESA,
        os.empresa_id                                    AS IDEMPRESA,
        r.ute_nome                                       AS REGIONAL,
        os.regional_id                                   AS IDREGIONAL,
        os.cod_pep                                       AS PEP,
        dfo.tb_defeito_id                                AS TB_DFM_ID,
        td.tdf_grupo_material                            AS TB_TP_DESCRICAO,
        td.tb_defeito_descricao                          AS TB_DFM_DESCRICAO,
        td.tdf_prioridade                                AS PRI_DESCRICAO,
        td.tb_recomendacao                               AS RECOMENDACAO,
        TO_CHAR(os.data_da_fiscalizacao, 'DD/MM/YYYY')   AS DATA_FISCALIZACAO,
        TO_CHAR(os.data_atribuicao_fiscal, 'DD/MM/YYYY') AS DATA_CADASTRO,
        NULL                                             AS DATA_VENCIMENTO, -- vazio no Excel
        TO_CHAR(dfo.df_data_contestacao, 'DD/MM/YYYY')   AS DATA_CONTESTACAO,
        TO_CHAR(dfo.df_data_replica, 'DD/MM/YYYY')       AS DATA_REPLICA,
        TO_CHAR(dfo.df_data_juizado, 'DD/MM/YYYY')       AS DATA_JUIZADO,
        TO_CHAR(dfo.df_data_liberacao, 'DD/MM/YYYY')     AS DATA_LIBERACAO,
        IFF(dfo.df_status = 9, 'Não', 'Sim')             AS DEFEITO_VALIDO,
        IFF(dfo.df_status = 8, 'Sim', 'Não')             AS DEFEITO_RESOLVIDO,
        IFF(dfo.df_status = 9, 'Sim', 'Não')             AS DEFEITO_REPROVADO,
        CASE dfo.df_status                               -- tabela STATUS_DEFEITO está vazia no RAW
            WHEN 1 THEN 'TRATAMENTO DE DEFEITOS'
            WHEN 2 THEN 'FISCALIZADORA'
            WHEN 3 THEN 'JUIZADO'
            WHEN 4 THEN 'CORRIGIR'
            WHEN 5 THEN 'JUSTIFICAR'
            WHEN 8 THEN 'CAPITALIZADO'
            WHEN 9 THEN 'DEFEITO INVÁLIDO/CANCELADO/REJEITADO'
            ELSE 'CONTESTAÇÃO PARCEIRA'
        END                                              AS STATUS_DEFEITO,
        os.status_sisco_fiscalizacao_id                  AS ID_STATUS_SISCO,
        ts.status_descricao                              AS STATUS,
        cf.contrato_fiscalizacao_descricao               AS CONTRATO,
        m.mn_nome                                        AS MUNICIPIO,
        CASE
            WHEN dfo.df_status = 9 THEN 'DEFEITO INVÁLIDO/CANCELADO/REJEITADO'
            ELSE COALESCE(NULLIF(TRIM(dfo.situacao_correcao), ''), 'Não Corrigido')
        END                                              AS SITUACAO_CORRECAO,
        dfo.observacao_parceira                          AS OBS_PARCEIRA,
        dfo.observacao_fiscalizador                      AS OBS_FISCALIZADOR,
        dfo.observacao_campo                             AS OBS_CAMPO,
        os.equipe                                        AS IDFISCAL,
        sf.descricao                                     AS IDSTATUSFISCAL,
        os.tipo_fiscalizacao                             AS CLIENTE
    FROM EQTLINFO_RAW.SISCO.DEFEITOS_OBRA dfo
    LEFT JOIN EQTLINFO_RAW.SISCO.OBRAS_FISCALIZACAO os      ON os.obras_fiscalizacao_id = dfo.obra_id
    LEFT JOIN EQTLINFO_RAW.SISCO.TIPO_DEFEITO td            ON td.tb_defeito_id = dfo.tb_defeito_id
    LEFT JOIN EQTLINFO_RAW.SISCO.REGIONAL r                 ON r.regional_id = os.regional_id AND r.empresa_id = os.empresa_id
    LEFT JOIN EQTLINFO_RAW.SISCO.MUNICIPIO m                ON m.municipio_id = os.municipio_id AND m.empresa_id = os.empresa_id
    LEFT JOIN EQTLINFO_RAW.SISCO.STATUS_SISCO sf            ON sf.status_id = os.status_sisco_fiscalizacao_id
    LEFT JOIN EQTLINFO_RAW.SISCO.TIPO_STATUS ts             ON ts.statatus_id = os.status_usuario_id * 100  -- IDs dessa tabela estão x100
    LEFT JOIN EQTLINFO_RAW.SISCO.CONTRATOS_FISCALIZACAO cf  ON cf.contrato_fiscalizacao_id = os.contrato_fiscalizacao_id
    ORDER BY dfo.id_defeito DESC    ;