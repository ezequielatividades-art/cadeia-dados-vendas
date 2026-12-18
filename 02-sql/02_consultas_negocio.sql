-- ============================================================================
-- FASE 2 — SQL: CONSULTAS DE NEGOCIO
-- Base didatica simulada (Escola DNC): produtos e clientes genericos.
-- Preco/custo/estado vem das dimensoes; totais conferem com a Fase 1:
-- VENDA R$ 7.143.028,44 | MARGEM R$ 4.383.997,21 (61,37%) | 4.999 linhas.
-- Cada consulta responde UMA pergunta nomeada e explica o porque da tecnica.
-- Dialeto: SQLite. Equivalencias: strftime -> EXTRACT/YEAR; || -> CONCAT.
-- ============================================================================


-- ----------------------------------------------------------------------------
-- CONSULTA 01 — Receita e margem por ano: o negocio cresceu de 2022 p/ 2023?
-- Tecnica: GROUP BY com agregacoes e percentual calculado na propria consulta.
-- Por que: e a pergunta de abertura de qualquer relatorio de resultados;
-- margem % ao lado do valor absoluto evita ler crescimento sem rentabilidade.
-- ----------------------------------------------------------------------------
SELECT
    cal.ano,
    COUNT(*) AS linhas,
    SUM(f.qtd) AS qtd_total,
    ROUND(SUM(f.valor_venda), 2) AS receita,
    ROUND(SUM(f.valor_custo), 2) AS custo,
    ROUND(SUM(f.valor_margem), 2) AS margem,
    ROUND(100.0 * SUM(f.valor_margem) / SUM(f.valor_venda), 2) AS margem_pct
FROM fato_vendas f
JOIN dim_calendario cal ON cal.data = f.data
GROUP BY cal.ano
ORDER BY cal.ano;


-- ----------------------------------------------------------------------------
-- CONSULTA 02 — Quais produtos mais geram margem (e quanto concentram)?
-- Tecnica: JOIN fato x dimensao + window functions RANK() e soma acumulada
--           (SUM() OVER) para participacao e concentracao (Pareto).
-- Por que: margem absoluta ordena o esforco comercial; a acumulada mostra
-- quantos SKUs sustentam o resultado.
-- ----------------------------------------------------------------------------
WITH por_produto AS (
    SELECT
        p.codigo_produto,
        p.descricao_produto,
        p.familia_produto,
        SUM(f.qtd) AS qtd_total,
        SUM(f.valor_venda) AS receita,
        SUM(f.valor_margem) AS margem
    FROM fato_vendas f
    JOIN dim_produto p ON p.codigo_produto = f.codigo_produto
    GROUP BY p.codigo_produto, p.descricao_produto, p.familia_produto
)
SELECT
    RANK() OVER (ORDER BY margem DESC) AS posicao,
    codigo_produto,
    descricao_produto,
    familia_produto,
    qtd_total,
    ROUND(receita, 2) AS receita,
    ROUND(margem, 2) AS margem,
    ROUND(100.0 * margem / SUM(margem) OVER (), 2) AS margem_participacao_pct,
    ROUND(100.0 * SUM(margem) OVER (ORDER BY margem DESC)
              / SUM(margem) OVER (), 2) AS margem_acumulada_pct
FROM por_produto
ORDER BY margem DESC;


-- ----------------------------------------------------------------------------
-- CONSULTA 03 — Qual familia cresceu mais de 2022 para 2023?
-- Tecnica: CTE por ano + LAG() para comparar com o ano anterior sem self-join.
-- Por que: crescimento por familia orienta onde investir estoque e campanha;
-- LAG deixa a comparacao legivel e extensivel para mais anos.
-- ----------------------------------------------------------------------------
WITH por_familia_ano AS (
    SELECT
        p.familia_produto,
        cal.ano,
        SUM(f.valor_venda) AS receita,
        SUM(f.valor_margem) AS margem
    FROM fato_vendas f
    JOIN dim_produto p ON p.codigo_produto = f.codigo_produto
    JOIN dim_calendario cal ON cal.data = f.data
    GROUP BY p.familia_produto, cal.ano
)
SELECT
    familia_produto,
    ano,
    ROUND(receita, 2) AS receita,
    ROUND(margem, 2) AS margem,
    ROUND(LAG(receita) OVER (PARTITION BY familia_produto ORDER BY ano), 2)
        AS receita_ano_anterior,
    ROUND(100.0 * (receita - LAG(receita) OVER (PARTITION BY familia_produto ORDER BY ano))
              / LAG(receita) OVER (PARTITION BY familia_produto ORDER BY ano), 2)
        AS crescimento_receita_pct
FROM por_familia_ano
ORDER BY familia_produto, ano;


-- ----------------------------------------------------------------------------
-- CONSULTA 04 — Quem sao os clientes mais relevantes e ha concentracao?
-- Tecnica: CTE + CASE para faixa de relevancia + acumulada com window.
-- Por que: concentracao em poucos clientes e risco comercial; a faixa
-- transforma percentual em leitura executiva (estrategico/relevante/base).
-- ----------------------------------------------------------------------------
WITH por_cliente AS (
    SELECT
        f.cliente,
        ce.estado,
        COUNT(*) AS linhas,
        SUM(f.valor_venda) AS receita,
        SUM(f.valor_margem) AS margem
    FROM fato_vendas f
    JOIN dim_cliente_estado ce ON ce.cliente = f.cliente
    GROUP BY f.cliente, ce.estado
)
SELECT
    RANK() OVER (ORDER BY receita DESC) AS posicao,
    cliente,
    estado,
    linhas,
    ROUND(receita, 2) AS receita,
    ROUND(margem, 2) AS margem,
    ROUND(100.0 * receita / SUM(receita) OVER (), 2) AS participacao_pct,
    ROUND(100.0 * SUM(receita) OVER (ORDER BY receita DESC)
              / SUM(receita) OVER (), 2) AS participacao_acumulada_pct,
    CASE
        WHEN 100.0 * receita / SUM(receita) OVER () >= 10 THEN 'estrategico'
        WHEN 100.0 * receita / SUM(receita) OVER () >= 5  THEN 'relevante'
        ELSE 'base'
    END AS faixa
FROM por_cliente
ORDER BY receita DESC;


-- ----------------------------------------------------------------------------
-- CONSULTA 05 — Qual estado tem o maior ticket medio por registro?
-- Tecnica: JOIN com dimensao cliente/estado + agregacao com medias.
-- Por que: ticket por registro e por unidade separam "vende muito" de
-- "vende caro"; como cada cliente mora num estado, leia junto da consulta 04.
-- ----------------------------------------------------------------------------
SELECT
    ce.estado,
    COUNT(DISTINCT f.cliente) AS clientes,
    COUNT(*) AS linhas,
    SUM(f.qtd) AS qtd_total,
    ROUND(SUM(f.valor_venda), 2) AS receita,
    ROUND(SUM(f.valor_venda) / COUNT(*), 2) AS ticket_por_registro,
    ROUND(SUM(f.valor_venda) / SUM(f.qtd), 2) AS preco_medio_unidade,
    ROUND(100.0 * SUM(f.valor_margem) / SUM(f.valor_venda), 2) AS margem_pct
FROM fato_vendas f
JOIN dim_cliente_estado ce ON ce.cliente = f.cliente
GROUP BY ce.estado
ORDER BY ticket_por_registro DESC;


-- ----------------------------------------------------------------------------
-- CONSULTA 06 — Quais sao os meses de pico dentro de cada ano?
-- Tecnica: LEFT JOIN com dim_calendario (mes sem venda aparece zerado),
--           RANK() particionado por ano e media movel de 3 meses (window
--           com ROWS BETWEEN) para separar pico de tendencia.
-- Por que: sazonalidade orienta estoque, escala e campanha; a media movel
-- evita reagir a um mes isolado.
-- ----------------------------------------------------------------------------
WITH por_mes AS (
    SELECT
        cal.ano,
        cal.mes,
        cal.nome_mes,
        cal.ano_mes,
        COUNT(f.id_venda) AS linhas,
        COALESCE(SUM(f.valor_venda), 0) AS receita
    FROM dim_calendario cal
    LEFT JOIN fato_vendas f ON f.data = cal.data
    GROUP BY cal.ano, cal.mes, cal.nome_mes, cal.ano_mes
)
SELECT
    ano,
    mes,
    nome_mes,
    linhas,
    ROUND(receita, 2) AS receita,
    RANK() OVER (PARTITION BY ano ORDER BY receita DESC) AS posicao_no_ano,
    ROUND(AVG(receita) OVER (
        ORDER BY ano_mes
        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
    ), 2) AS media_movel_3_meses
FROM por_mes
ORDER BY ano, mes;


-- ----------------------------------------------------------------------------
-- CONSULTA 07 — Qual o impacto das linhas sinalizadas (QTD=0 e duplicadas)?
-- Tecnica: agregacao condicional com CASE/SUM e cenario "sem a copia extra"
--           usando ROW_NUMBER() para identificar a 2a ocorrencia de cada par.
-- Por que: decisao de qualidade precisa de tamanho. QTD=0 nao move dinheiro;
-- duplicada move. Quantificar evita tanto panico quanto descuido.
-- ----------------------------------------------------------------------------
WITH numeradas AS (
    SELECT
        f.*,
        ROW_NUMBER() OVER (
            PARTITION BY f.data, f.codigo_produto, f.cliente, f.qtd
            ORDER BY f.id_venda
        ) AS ocorrencia
    FROM fato_vendas f
)
SELECT
    COUNT(*) AS linhas_total,
    SUM(flag_qtd_zero) AS linhas_qtd_zero,
    ROUND(SUM(CASE WHEN flag_qtd_zero = 1 THEN valor_venda ELSE 0 END), 2)
        AS receita_linhas_qtd_zero,
    SUM(flag_duplicada_exata) AS linhas_em_duplicidade,
    SUM(CASE WHEN flag_duplicada_exata = 1 AND ocorrencia > 1 THEN 1 ELSE 0 END)
        AS copias_extras,
    ROUND(SUM(CASE WHEN flag_duplicada_exata = 1 AND ocorrencia > 1
                   THEN valor_venda ELSE 0 END), 2) AS receita_copias_extras,
    ROUND(SUM(valor_venda), 2) AS receita_total,
    ROUND(SUM(valor_venda)
          - SUM(CASE WHEN flag_duplicada_exata = 1 AND ocorrencia > 1
                     THEN valor_venda ELSE 0 END), 2)
        AS receita_sem_copias_extras,
    ROUND(100.0 * SUM(CASE WHEN flag_duplicada_exata = 1 AND ocorrencia > 1
                           THEN valor_venda ELSE 0 END)
              / SUM(valor_venda), 4) AS impacto_duplicadas_pct
FROM numeradas;


-- ----------------------------------------------------------------------------
-- CONSULTA 08 — Como cada produto performou ano a ano (visao pivot)?
-- Tecnica: agregacao condicional com CASE dentro do SUM (pivot manual,
--           portavel entre bancos; SQL Server teria PIVOT, Postgres crosstab).
-- Por que: comparativo lado a lado e o formato que gestor le sem esforco;
-- variacao % ao lado mostra direcao, nao so tamanho.
-- ----------------------------------------------------------------------------
SELECT
    p.codigo_produto,
    p.descricao_produto,
    p.familia_produto,
    ROUND(SUM(CASE WHEN cal.ano = 2022 THEN f.valor_venda ELSE 0 END), 2)
        AS receita_2022,
    ROUND(SUM(CASE WHEN cal.ano = 2023 THEN f.valor_venda ELSE 0 END), 2)
        AS receita_2023,
    ROUND(100.0 * (SUM(CASE WHEN cal.ano = 2023 THEN f.valor_venda ELSE 0 END)
                 - SUM(CASE WHEN cal.ano = 2022 THEN f.valor_venda ELSE 0 END))
              / NULLIF(SUM(CASE WHEN cal.ano = 2022 THEN f.valor_venda ELSE 0 END), 0), 2)
        AS variacao_receita_pct,
    ROUND(SUM(CASE WHEN cal.ano = 2022 THEN f.valor_margem ELSE 0 END), 2)
        AS margem_2022,
    ROUND(SUM(CASE WHEN cal.ano = 2023 THEN f.valor_margem ELSE 0 END), 2)
        AS margem_2023
FROM fato_vendas f
JOIN dim_produto p ON p.codigo_produto = f.codigo_produto
JOIN dim_calendario cal ON cal.data = f.data
GROUP BY p.codigo_produto, p.descricao_produto, p.familia_produto
ORDER BY receita_2023 DESC;


-- ----------------------------------------------------------------------------
-- CONSULTA 09 — Quais clientes compram acima da media e com que margem?
-- Tecnica: subquery escalar no HAVING (media de receita por cliente) —
--           o filtro depende de um agregado, nao de um valor fixo digitado.
-- Por que: "acima da media" muda conforme a base; subquery mantem a regra
-- viva sem numero magico no codigo.
-- ----------------------------------------------------------------------------
SELECT
    f.cliente,
    ce.estado,
    COUNT(*) AS linhas,
    ROUND(SUM(f.valor_venda), 2) AS receita,
    ROUND(100.0 * SUM(f.valor_margem) / SUM(f.valor_venda), 2) AS margem_pct
FROM fato_vendas f
JOIN dim_cliente_estado ce ON ce.cliente = f.cliente
GROUP BY f.cliente, ce.estado
HAVING SUM(f.valor_venda) > (
    SELECT AVG(receita_cliente)
    FROM (
        SELECT SUM(valor_venda) AS receita_cliente
        FROM fato_vendas
        GROUP BY cliente
    )
)
ORDER BY receita DESC;


-- ----------------------------------------------------------------------------
-- CONSULTA 10 — Volume x rentabilidade: onde cada produto se posiciona?
-- Tecnica: CTE com medias gerais via subqueries + CASE de quadrante
--           (estrela / volume / nicho rentavel / revisar).
-- Por que: preco e margem unitaria sozinhos enganam; cruzar volume vendido
-- com margem % separa o que sustenta o negocio do que so ocupa catalogo.
-- ----------------------------------------------------------------------------
WITH por_produto AS (
    SELECT
        p.codigo_produto,
        p.descricao_produto,
        p.familia_produto,
        p.preco,
        p.custo_unit,
        SUM(f.qtd) AS qtd_total,
        SUM(f.valor_venda) AS receita,
        SUM(f.valor_margem) AS margem,
        100.0 * SUM(f.valor_margem) / SUM(f.valor_venda) AS margem_pct
    FROM fato_vendas f
    JOIN dim_produto p ON p.codigo_produto = f.codigo_produto
    GROUP BY p.codigo_produto, p.descricao_produto, p.familia_produto,
             p.preco, p.custo_unit
),
medias AS (
    SELECT AVG(qtd_total) AS qtd_media, AVG(margem_pct) AS margem_media_pct
    FROM por_produto
)
SELECT
    pp.codigo_produto,
    pp.descricao_produto,
    pp.familia_produto,
    pp.preco,
    pp.custo_unit,
    pp.qtd_total,
    ROUND(pp.receita, 2) AS receita,
    ROUND(pp.margem, 2) AS margem,
    ROUND(pp.margem_pct, 2) AS margem_pct,
    CASE
        WHEN pp.qtd_total >= m.qtd_media AND pp.margem_pct >= m.margem_media_pct
            THEN 'estrela'
        WHEN pp.qtd_total >= m.qtd_media AND pp.margem_pct < m.margem_media_pct
            THEN 'volume'
        WHEN pp.qtd_total < m.qtd_media AND pp.margem_pct >= m.margem_media_pct
            THEN 'nicho rentavel'
        ELSE 'revisar'
    END AS quadrante
FROM por_produto pp
CROSS JOIN medias m
ORDER BY pp.margem DESC;
