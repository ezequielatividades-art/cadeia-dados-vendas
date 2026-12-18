-- ============================================================================
-- FASE 2 — SQL: MODELAGEM E CARGA
-- Projeto: cadeia de dados DNC (Excel -> SQL -> Python -> Power BI -> HTML)
-- Base: conjunto Vendas da formacao Analista de BI (Escola DNC).
-- ATENCAO: base DIDATICA E SIMULADA. Produtos (PRODUTO_1...) e clientes
-- (CLIENTE_1...) sao genericos; nao e dado real de empresa alguma.
--
-- Dialeto: SQLite (executavel localmente, sem servidor).
-- Como executar (a partir da pasta fase2-sql/):
--     sqlite3 vendas.db < 01_modelagem_e_carga.sql
-- Os comandos comecados por ponto (.mode, .import) sao do cliente sqlite3,
-- nao SQL padrao; eles leem os CSVs de dados/ gerados dos XLSX brutos.
--
-- Equivalencias rapidas:
--   SQLite TEXT p/ data ISO 'AAAA-MM-DD' -> DATE no Postgres/SQL Server.
--   REAL p/ dinheiro aqui e simplificacao didatica -> NUMERIC(12,2) /
--   DECIMAL(12,2) em producao (evita erro de ponto flutuante).
--   INTEGER PRIMARY KEY (rowid) -> IDENTITY / SERIAL / GENERATED AS IDENTITY.
--   strftime('%Y', data) -> EXTRACT(YEAR FROM data) / YEAR(data).
--
-- Regras herdadas da Fase 1 (Excel), preservadas aqui:
--   * preco, custo e estado vem das DIMENSOES, nunca da base consolidada
--     BASE_VENDAS (que tinha preco/custo/estado aleatorios por linha);
--   * as 24 linhas com QTD = 0 e as 3 duplicidades exatas sao MANTIDAS
--     e sinalizadas com flags, nao removidas sem criterio.
-- ============================================================================

PRAGMA foreign_keys = ON;

-- Recria tudo do zero: o script e idempotente e reproduzivel.
DROP VIEW  IF EXISTS vw_qualidade_dados;
DROP VIEW  IF EXISTS vw_vendas_detalhe;
DROP TABLE IF EXISTS fato_vendas;
DROP TABLE IF EXISTS dim_calendario;
DROP TABLE IF EXISTS dim_cliente_estado;
DROP TABLE IF EXISTS dim_produto;
DROP TABLE IF EXISTS stg_vendas;
DROP TABLE IF EXISTS stg_produto;
DROP TABLE IF EXISTS stg_cliente_estado;

-- ----------------------------------------------------------------------------
-- 1) STAGING: espelho fiel dos CSVs brutos, tudo como texto.
--    Por que: separar "o que chegou" de "o que modelamos". Se a carga quebrar,
--    da para auditar a origem sem reler o XLSX.
-- ----------------------------------------------------------------------------
CREATE TABLE stg_vendas (
    data              TEXT,
    dia               TEXT,
    mes               TEXT,
    ano               TEXT,
    codigo_produto    TEXT,
    descricao_produto TEXT,
    familia_produto   TEXT,
    qtd               TEXT,
    cliente           TEXT
    -- arquivo_origem entra via ALTER TABLE apos o primeiro .import,
    -- para o CSV (9 colunas) casar com a tabela sem avisos do cliente.
);

CREATE TABLE stg_produto (
    codigo_produto TEXT,
    preco          TEXT,
    custo_unit     TEXT
);

CREATE TABLE stg_cliente_estado (
    cliente TEXT,
    estado  TEXT
);

.mode csv
.import --skip 1 dados/vendas_2022.csv stg_vendas
-- Coluna de rastreabilidade: marca a origem antes de importar o outro ano.
ALTER TABLE stg_vendas ADD COLUMN arquivo_origem TEXT;
UPDATE stg_vendas SET arquivo_origem = 'BASE_2022' WHERE arquivo_origem IS NULL;
-- O segundo ano entra por tabela temporaria (9 colunas, como o CSV) e e
-- anexado ja com a origem marcada.
CREATE TEMP TABLE stg_vendas_2023 AS SELECT * FROM stg_vendas WHERE 0;
ALTER TABLE stg_vendas_2023 DROP COLUMN arquivo_origem;
.import --skip 1 dados/vendas_2023.csv stg_vendas_2023
INSERT INTO stg_vendas
SELECT *, 'BASE_2023' FROM stg_vendas_2023;
DROP TABLE stg_vendas_2023;
.import --skip 1 dados/produto.csv stg_produto
.import --skip 1 dados/cliente_estado.csv stg_cliente_estado

-- ----------------------------------------------------------------------------
-- 2) DIMENSOES
-- ----------------------------------------------------------------------------

-- Produto: preco e custo unitario sao atributos da dimensao (regra da Fase 1).
-- Descricao e familia vem da fato bruta, onde sao consistentes por codigo
-- (conferido na Fase 1: cada CODIGO_PRODUTO tem 1 descricao e 1 familia).
CREATE TABLE dim_produto (
    codigo_produto    TEXT PRIMARY KEY,
    descricao_produto TEXT NOT NULL,
    familia_produto   TEXT NOT NULL,
    preco             REAL NOT NULL CHECK (preco >= 0),
    custo_unit        REAL NOT NULL CHECK (custo_unit >= 0),
    margem_unitaria   REAL GENERATED ALWAYS AS (preco - custo_unit) VIRTUAL
);

INSERT INTO dim_produto (codigo_produto, descricao_produto, familia_produto, preco, custo_unit)
SELECT
    p.codigo_produto,
    (SELECT MIN(v.descricao_produto) FROM stg_vendas v
      WHERE v.codigo_produto = p.codigo_produto),
    (SELECT MIN(v.familia_produto) FROM stg_vendas v
      WHERE v.codigo_produto = p.codigo_produto),
    CAST(p.preco AS REAL),
    CAST(p.custo_unit AS REAL)
FROM stg_produto p;

-- Cliente -> estado: cada cliente pertence a um unico estado (dimensao).
-- Dois clientes podem dividir o mesmo estado (ex.: AMAPA), por isso a chave
-- e o cliente, nao o estado.
CREATE TABLE dim_cliente_estado (
    cliente TEXT PRIMARY KEY,
    estado  TEXT NOT NULL
);

INSERT INTO dim_cliente_estado (cliente, estado)
SELECT cliente, estado FROM stg_cliente_estado;

-- Calendario: faixa completa 2022-2023 (nao so datas com venda), para as
-- analises mensais nao "pularem" meses sem movimento.
-- A CTE recursiva gera um dia por vez; no Postgres seria generate_series,
-- no SQL Server uma tabela de datas ou CTE recursiva equivalente.
CREATE TABLE dim_calendario (
    data      TEXT PRIMARY KEY,             -- ISO 'AAAA-MM-DD'
    dia       INTEGER NOT NULL,
    mes       INTEGER NOT NULL CHECK (mes BETWEEN 1 AND 12),
    ano       INTEGER NOT NULL,
    ano_mes   TEXT NOT NULL,                -- 'AAAA-MM', chave de agrupamento
    trimestre INTEGER NOT NULL CHECK (trimestre BETWEEN 1 AND 4),
    nome_mes  TEXT NOT NULL
);

WITH RECURSIVE dias(d) AS (
    SELECT DATE('2022-01-01')
    UNION ALL
    SELECT DATE(d, '+1 day') FROM dias WHERE d < DATE('2023-12-31')
)
INSERT INTO dim_calendario (data, dia, mes, ano, ano_mes, trimestre, nome_mes)
SELECT
    d,
    CAST(strftime('%d', d) AS INTEGER),
    CAST(strftime('%m', d) AS INTEGER),
    CAST(strftime('%Y', d) AS INTEGER),
    strftime('%Y-%m', d),
    (CAST(strftime('%m', d) AS INTEGER) - 1) / 3 + 1,
    CASE CAST(strftime('%m', d) AS INTEGER)
        WHEN 1 THEN 'janeiro'   WHEN 2 THEN 'fevereiro' WHEN 3 THEN 'marco'
        WHEN 4 THEN 'abril'     WHEN 5 THEN 'maio'      WHEN 6 THEN 'junho'
        WHEN 7 THEN 'julho'     WHEN 8 THEN 'agosto'    WHEN 9 THEN 'setembro'
        WHEN 10 THEN 'outubro'  WHEN 11 THEN 'novembro' WHEN 12 THEN 'dezembro'
    END
FROM dias;

-- ----------------------------------------------------------------------------
-- 3) FATO
-- Uma linha = um registro de venda da base bruta (sem chave de pedido na
-- origem; id_venda e chave substituta gerada na carga).
-- valor_venda / valor_custo / valor_margem sao gravados na carga a partir
-- das dimensoes (foto do preco vigente na modelagem), como na Fase 1:
--     VENDA = QTD * PRECO | CUSTO = QTD * CUSTO_UNIT | MARGEM = VENDA - CUSTO
-- Flags de qualidade preservam as decisoes da Fase 1: manter e sinalizar.
-- ----------------------------------------------------------------------------
CREATE TABLE fato_vendas (
    id_venda            INTEGER PRIMARY KEY,
    data                TEXT NOT NULL REFERENCES dim_calendario (data),
    codigo_produto      TEXT NOT NULL REFERENCES dim_produto (codigo_produto),
    cliente             TEXT NOT NULL REFERENCES dim_cliente_estado (cliente),
    qtd                 INTEGER NOT NULL CHECK (qtd >= 0),
    valor_venda         REAL NOT NULL,
    valor_custo         REAL NOT NULL,
    valor_margem        REAL NOT NULL,
    flag_qtd_zero       INTEGER NOT NULL DEFAULT 0 CHECK (flag_qtd_zero IN (0, 1)),
    flag_duplicada_exata INTEGER NOT NULL DEFAULT 0 CHECK (flag_duplicada_exata IN (0, 1)),
    arquivo_origem      TEXT NOT NULL
);

-- A CTE conta quantas linhas identicas existem (mesma data, produto, cliente
-- e quantidade; descricao/familia sao deterministicas pelo produto).
-- Linhas de um par duplicado recebem flag = 1 (as duas), como no Excel.
WITH contagem AS (
    SELECT
        data, codigo_produto, cliente, qtd,
        COUNT(*) AS repeticoes
    FROM stg_vendas
    GROUP BY data, codigo_produto, cliente, qtd
)
INSERT INTO fato_vendas (
    data, codigo_produto, cliente, qtd,
    valor_venda, valor_custo, valor_margem,
    flag_qtd_zero, flag_duplicada_exata, arquivo_origem
)
SELECT
    v.data,
    v.codigo_produto,
    v.cliente,
    CAST(v.qtd AS INTEGER),
    CAST(v.qtd AS INTEGER) * p.preco,
    CAST(v.qtd AS INTEGER) * p.custo_unit,
    CAST(v.qtd AS INTEGER) * (p.preco - p.custo_unit),
    CASE WHEN CAST(v.qtd AS INTEGER) = 0 THEN 1 ELSE 0 END,
    CASE WHEN c.repeticoes > 1 THEN 1 ELSE 0 END,
    v.arquivo_origem
FROM stg_vendas v
JOIN dim_produto p
  ON p.codigo_produto = v.codigo_produto
JOIN contagem c
  ON c.data = v.data
 AND c.codigo_produto = v.codigo_produto
 AND c.cliente = v.cliente
 AND c.qtd = v.qtd;

-- Indices para os joins e agrupamentos mais comuns das consultas.
CREATE INDEX idx_fato_data    ON fato_vendas (data);
CREATE INDEX idx_fato_produto ON fato_vendas (codigo_produto);
CREATE INDEX idx_fato_cliente ON fato_vendas (cliente);

-- ----------------------------------------------------------------------------
-- 4) VIEWS DE APOIO
-- ----------------------------------------------------------------------------

-- Detalhe desnormalizado: fato + dimensoes, pronto para consulta exploratoria
-- e para a Fase 4 (Power BI) consumir o mesmo grao.
CREATE VIEW vw_vendas_detalhe AS
SELECT
    f.id_venda,
    f.data,
    cal.ano,
    cal.mes,
    cal.ano_mes,
    cal.trimestre,
    f.codigo_produto,
    p.descricao_produto,
    p.familia_produto,
    p.preco,
    p.custo_unit,
    f.cliente,
    ce.estado,
    f.qtd,
    f.valor_venda,
    f.valor_custo,
    f.valor_margem,
    f.flag_qtd_zero,
    f.flag_duplicada_exata,
    f.arquivo_origem
FROM fato_vendas f
JOIN dim_produto p        ON p.codigo_produto = f.codigo_produto
JOIN dim_cliente_estado ce ON ce.cliente = f.cliente
JOIN dim_calendario cal   ON cal.data = f.data;

-- Qualidade: resumo das flags herdadas da Fase 1.
CREATE VIEW vw_qualidade_dados AS
SELECT
    COUNT(*)                                   AS linhas_total,
    SUM(flag_qtd_zero)                         AS linhas_qtd_zero,
    SUM(flag_duplicada_exata)                  AS linhas_em_duplicidade,
    SUM(flag_duplicada_exata) / 2              AS pares_duplicados
FROM fato_vendas;

-- ----------------------------------------------------------------------------
-- 5) CONFERENCIA DE CARGA (deve bater com a Fase 1)
-- Esperado: 4.999 linhas | VENDA R$ 7.143.028,44 | MARGEM R$ 4.383.997,21
--           2022: R$ 3.516.534,93 | 2023: R$ 3.626.493,51
-- ----------------------------------------------------------------------------
SELECT
    cal.ano,
    COUNT(*)                  AS linhas,
    SUM(f.qtd)                AS qtd_total,
    ROUND(SUM(f.valor_venda), 2)  AS venda,
    ROUND(SUM(f.valor_custo), 2)  AS custo,
    ROUND(SUM(f.valor_margem), 2) AS margem
FROM fato_vendas f
JOIN dim_calendario cal ON cal.data = f.data
GROUP BY cal.ano
ORDER BY cal.ano;

SELECT * FROM vw_qualidade_dados;
