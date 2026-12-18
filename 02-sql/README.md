# Fase 2 — SQL: modelagem e consulta (cadeia de dados DNC)

Segunda camada da série de portfólio **Excel → SQL → Python → Power BI → HTML**:
a mesma base de vendas tratada na Fase 1, agora modelada em banco relacional
e consultada com SQL comentado, pergunta a pergunta.

> **Base didática e simulada** (formação Analista de BI, Escola DNC).
> Produtos (`PRODUTO_1`…) e clientes (`CLIENTE_1`…) são genéricos;
> nenhum dado real de empresa ou de pessoas foi utilizado.

## O que tem aqui

| Arquivo | Conteúdo |
|---|---|
| `01_modelagem_e_carga.sql` | DDL comentado (SQLite), staging, dimensões, fato, views e conferência de carga |
| `02_consultas_negocio.sql` | 10 consultas comentadas, cada uma respondendo uma pergunta de negócio |
| `dados/` | CSVs gerados dos XLSX brutos da DNC, sem alterar valores |
| `resultados/` | Saída de cada consulta em CSV, executada de verdade em SQLite |
| `vendas.db` | Banco já carregado, para reprodução imediata |

## Modelo

Esquema estrela simples: uma fato, três dimensões.

```mermaid
erDiagram
    dim_calendario ||--o{ fato_vendas : "data"
    dim_produto ||--o{ fato_vendas : "codigo_produto"
    dim_cliente_estado ||--o{ fato_vendas : "cliente"

    fato_vendas {
        int id_venda PK
        text data FK
        text codigo_produto FK
        text cliente FK
        int qtd
        real valor_venda
        real valor_custo
        real valor_margem
        int flag_qtd_zero
        int flag_duplicada_exata
        text arquivo_origem
    }
    dim_produto {
        text codigo_produto PK
        text descricao_produto
        text familia_produto
        real preco
        real custo_unit
        real margem_unitaria
    }
    dim_cliente_estado {
        text cliente PK
        text estado
    }
    dim_calendario {
        text data PK
        int dia
        int mes
        int ano
        text ano_mes
        int trimestre
        text nome_mes
    }
```

Decisões de modelagem:

- **Preço, custo e estado vêm das dimensões** — regra herdada da Fase 1.
  A base consolidada da DNC (`BASE_VENDAS`) tinha preço/custo/estado
  aleatórios por linha e foi descartada como fonte financeira.
- **Medidas gravadas na fato** (`valor_venda = qtd × preco` etc.), como no
  Excel: a consulta soma, não recalcula regra de negócio a cada leitura.
- **Qualidade sinalizada, não apagada**: `flag_qtd_zero` (24 linhas) e
  `flag_duplicada_exata` (6 linhas em 3 pares) preservam as decisões da
  Fase 1; a consulta 07 quantifica o impacto de cada uma.
- **Calendário completo 2022–2023** (730 dias), não só datas com venda,
  para análise mensal sem buracos.
- Views de apoio: `vw_vendas_detalhe` (fato + dimensões) e
  `vw_qualidade_dados` (resumo das flags).

## Como reproduzir

Pré-requisito: `sqlite3` instalado (sem servidor, sem conta).

```bash
cd fase2-sql

# 1) Recriar o banco do zero a partir dos CSVs (script idempotente)
rm -f vendas.db
sqlite3 vendas.db < 01_modelagem_e_carga.sql
# saída esperada: totais por ano + resumo de qualidade (ver conferência abaixo)

# 2) Rodar as consultas de negócio
sqlite3 -header -column vendas.db < 02_consultas_negocio.sql

# 3) Explorar livremente
sqlite3 vendas.db "SELECT * FROM vw_qualidade_dados;"
```

Os comandos `.mode`/`.import` do script 01 são do cliente `sqlite3`
(leem os CSVs de `dados/`); o restante é SQL padrão com equivalências
para Postgres/SQL Server anotadas nos comentários.

## Perguntas e achados principais

| # | Pergunta | Técnica | Achado |
|---|---|---|---|
| 01 | Receita e margem por ano: cresceu? | `GROUP BY` | Receita +3,13% (R$ 3.516.534,93 → R$ 3.626.493,51), mas margem % caiu de 61,70% para 61,06% |
| 02 | Quais produtos mais geram margem? | `RANK()` + acumulada | Top 3 (COD_6, COD_3, COD_1) concentram 50,02% da margem; COD_6 sozinho, 19,61% |
| 03 | Qual família cresceu mais? | CTE + `LAG()` | FAMILIA_1 +16,66% de receita; FAMILIA_2 −4,05% — o crescimento veio de uma família só |
| 04 | Há concentração em clientes? | `CASE` + acumulada | Não: maior cliente tem 8,08% da receita; os 7 primeiros somam ~50,5% de 15 clientes |
| 05 | Qual estado tem maior ticket? | `JOIN` + médias | Tocantins, R$ 1.673,20/registro — mas 1 cliente por estado (exceto Amapá): ticket de estado ≈ ticket do cliente |
| 06 | Quais os meses de pico? | `LEFT JOIN` calendário + `RANK()` + média móvel | Abril/2022 e março/2023 lideram; sem sazonalidade consistente entre os anos |
| 07 | Impacto das linhas sinalizadas? | Agregação condicional + `ROW_NUMBER()` | QTD=0: impacto financeiro zero. Cópias duplicadas: R$ 6.223,44 (0,0871% da receita) se removidas |
| 08 | Produto ano a ano (pivot)? | `CASE` no `SUM` | COD_3 +24,15% e COD_1 +12,99% puxam a FAMILIA_1; COD_9 −14,64% e COD_7 −13,97% caem |
| 09 | Clientes acima da média? | Subquery no `HAVING` | 9 dos 15 clientes acima da média de receita por cliente |
| 10 | Volume × rentabilidade? | CTE + `CASE` quadrante | Estrelas: COD_1 e COD_10. COD_6 gera mais margem, mas com margem % de 49,99% (quadrante "volume") |

**Leitura honesta dos achados:** a base é simulada e os registros se
comportam de forma quase aleatória (quantidades e clientes sorteados).
Por isso os padrões são fracos de propósito: sem concentração de clientes,
sem sazonalidade estável, margem % alta e parecida entre anos. O valor da
peça está no método — modelagem, consulta comentada e conferência —,
não em "descobrir" um mercado que não existe. O quadrante da consulta 10
também pede leitura: COD_3 cai em "revisar" por ficar abaixo das médias
de volume e margem %, embora seja o 2º maior gerador de margem absoluta.

## Conferência contra a Fase 1 (Excel)

| Métrica | Fase 1 (Excel) | Fase 2 (SQL) | Diferença |
|---|---:|---:|---:|
| Linhas | 4.999 | 4.999 | 0 |
| Receita 2022 | R$ 3.516.534,93 | R$ 3.516.534,93 | 0 |
| Receita 2023 | R$ 3.626.493,51 | R$ 3.626.493,51 | 0 |
| Receita total | R$ 7.143.028,44 | R$ 7.143.028,44 | 0 |
| Margem total | R$ 4.383.997,21 (61,37%) | R$ 4.383.997,21 (61,37%) | 0 |
| Linhas QTD = 0 | 24 | 24 | 0 |
| Duplicidades exatas | 3 pares (6 linhas) | 3 pares (6 linhas) | 0 |

Validação executada: banco recriado do zero a partir dos CSVs,
`PRAGMA integrity_check` = ok, `PRAGMA foreign_key_check` sem violações,
10 consultas executadas e exportadas para `resultados/`.

## Limitações

- SQLite com `REAL` para dinheiro é simplificação didática; em produção,
  `NUMERIC(12,2)`/`DECIMAL(12,2)`. Os totais conferem no centavo aqui
  porque os preços têm 2 casas e as quantidades são inteiras.
- Sem chave de pedido na origem: `id_venda` é chave substituta e a
  duplicidade é definida por (data, produto, cliente, qtd).
- Preço/custo únicos por produto (sem histórico): a margem reflete a
  dimensão atual, não preço praticado em cada data — limitação da base.
- Nível declarado do autor: SQL básico/acadêmico em evolução; esta peça
  é o registro demonstrável dessa prática, com método conferido.
