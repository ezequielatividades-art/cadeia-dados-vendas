# Fase 4 — Biblioteca de medidas DAX

Medidas nomeadas em pt-BR, prontas para colar no Power BI Desktop
(Modelagem → Nova medida). Tabelas do modelo: `fato_vendas`,
`dim_produto`, `dim_cliente_estado`, `dim_calendario`
(CSVs em `modelo/`, separador `;`, decimal `,`).

> Base didática simulada da Escola DNC: produtos e clientes genéricos,
> nenhum dado real de empresa.

## Tabela calendário (alternativa DAX ao CSV)

Se preferir gerar o calendário em DAX em vez de importar
`dim_calendario.csv`, crie uma **nova tabela** com:

```dax
dim_calendario =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2022, 1, 1 ), DATE ( 2023, 12, 31 ) ),
    "ano", YEAR ( [Date] ),
    "mes", MONTH ( [Date] ),
    "dia", DAY ( [Date] ),
    "trimestre", QUARTER ( [Date] ),
    "ano_mes", FORMAT ( [Date], "yyyy-mm" ),
    "nome_mes", FORMAT ( [Date], "mmm", "pt-BR" ),
    "mes_ano_rotulo", FORMAT ( [Date], "mmm/yy", "pt-BR" )
)
```

Renomeie a coluna `Date` para `data`. Depois, em
**Modelagem → Marcar como tabela de datas**, selecione `data` —
isso habilita as funções de inteligência de tempo abaixo.
Não use as duas versões (CSV e DAX) ao mesmo tempo.

## Relacionamentos (visão de modelo)

| De | Para | Cardinalidade | Direção |
|---|---|---|---|
| `dim_calendario[data]` | `fato_vendas[data]` | 1 → muitos | única (dim → fato) |
| `dim_produto[codigo_produto]` | `fato_vendas[codigo_produto]` | 1 → muitos | única |
| `dim_cliente_estado[cliente]` | `fato_vendas[cliente]` | 1 → muitos | única |

Tipos ao importar: `data` = Data; `qtd`, flags e `id_venda` = Número
inteiro; `valor_*`, `preco`, `custo_unit` = Número decimal.
Oculte as chaves na fato (`codigo_produto`, `cliente`, `data`) para a
lista de campos ficar limpa — os filtros vêm das dimensões.

## Medidas base

### Receita
- **Finalidade:** soma do valor de venda no contexto do filtro.
- **Formato:** Moeda (R$), 2 casas. Esperado sem filtro: R$ 7.143.028,44.
```dax
Receita = SUM ( fato_vendas[valor_venda] )
```

### Custo
- **Finalidade:** soma do custo no contexto.
- **Formato:** Moeda (R$), 2 casas. Esperado: R$ 2.759.031,23.
```dax
Custo = SUM ( fato_vendas[valor_custo] )
```

### Margem
- **Finalidade:** margem absoluta (receita − custo).
- **Formato:** Moeda (R$), 2 casas. Esperado: R$ 4.383.997,21.
```dax
Margem = [Receita] - [Custo]
```

### Margem %
- **Finalidade:** rentabilidade percentual; DIVIDE evita erro em contexto vazio.
- **Formato:** Percentual, 2 casas. Esperado: 61,37% (2022: 61,70%; 2023: 61,06%).
```dax
Margem % = DIVIDE ( [Margem], [Receita] )
```

### Quantidade
- **Finalidade:** unidades vendidas.
- **Formato:** Número inteiro, separador de milhar. Esperado: 252.020.
```dax
Quantidade = SUM ( fato_vendas[qtd] )
```

### Registros
- **Finalidade:** linhas da fato no contexto (base do ticket).
- **Formato:** Número inteiro. Esperado: 4.999.
```dax
Registros = COUNTROWS ( fato_vendas )
```

### Ticket Médio
- **Finalidade:** receita média por registro.
- **Formato:** Moeda (R$), 2 casas. Esperado: R$ 1.428,89.
```dax
Ticket Médio = DIVIDE ( [Receita], [Registros] )
```

### Ticket Mediano
- **Finalidade:** pedido típico; a mediana é menor que a média porque
  produtos caros puxam a média (achado da Fase 3).
- **Formato:** Moeda (R$), 2 casas. Esperado: R$ 1.070,85.
```dax
Ticket Mediano = MEDIAN ( fato_vendas[valor_venda] )
```

## Inteligência de tempo
(Requer `dim_calendario` marcada como tabela de datas e relacionada.)

### Receita Ano Anterior
- **Finalidade:** mesmo período do ano anterior, para comparação justa.
- **Formato:** Moeda (R$), 2 casas.
```dax
Receita Ano Anterior =
CALCULATE ( [Receita], SAMEPERIODLASTYEAR ( dim_calendario[data] ) )
```

### Variação YoY %
- **Finalidade:** crescimento ano a ano. Esperado em 2023: +3,13%.
- **Formato:** Percentual, 2 casas.
```dax
Variação YoY % =
DIVIDE ( [Receita] - [Receita Ano Anterior], [Receita Ano Anterior] )
```

### Receita Acumulada no Ano
- **Finalidade:** acumulado do ano até a data do contexto (YTD).
- **Formato:** Moeda (R$), 2 casas.
```dax
Receita Acumulada no Ano =
TOTALYTD ( [Receita], dim_calendario[data] )
```

### Margem Acumulada no Ano
- **Finalidade:** idem, para margem.
- **Formato:** Moeda (R$), 2 casas.
```dax
Margem Acumulada no Ano =
TOTALYTD ( [Margem], dim_calendario[data] )
```

## Participação e ranking

### Participação % do Produto (na margem)
- **Finalidade:** fatia de cada produto na margem total; ALL remove só o
  filtro de produto, preservando ano/família/cliente.
- **Formato:** Percentual, 2 casas. Esperado: COD_6 = 19,61%.
```dax
Participação % do Produto =
DIVIDE (
    [Margem],
    CALCULATE ( [Margem], ALL ( dim_produto[codigo_produto] ) )
)
```

### Participação % do Cliente (na receita)
- **Finalidade:** concentração de carteira. Esperado: maior cliente = 8,08%.
- **Formato:** Percentual, 2 casas.
```dax
Participação % do Cliente =
DIVIDE (
    [Receita],
    CALCULATE ( [Receita], ALL ( dim_cliente_estado[cliente] ) )
)
```

### Ranking de Produto (margem)
- **Finalidade:** posição do produto no ranking de margem.
- **Formato:** Número inteiro.
```dax
Ranking de Produto =
RANKX (
    ALL ( dim_produto[codigo_produto] ),
    [Margem],
    ,
    DESC,
    DENSE
)
```

### Margem Acumulada % (Pareto)
- **Finalidade:** curva de concentração: margem dos produtos com ranking
  até o atual. Esperado: top 3 = 50,02%.
- **Formato:** Percentual, 2 casas.
```dax
Margem Acumulada % =
VAR RankingAtual = [Ranking de Produto]
RETURN
    DIVIDE (
        SUMX (
            FILTER (
                ALL ( dim_produto[codigo_produto] ),
                [Ranking de Produto] <= RankingAtual
            ),
            [Margem]
        ),
        CALCULATE ( [Margem], ALL ( dim_produto[codigo_produto] ) )
    )
```

## Qualidade de dados

### Linhas QTD Zero
- **Finalidade:** registros sinalizados na Fase 1, mantidos na base.
- **Formato:** Número inteiro. Esperado: 24.
```dax
Linhas QTD Zero = SUM ( fato_vendas[flag_qtd_zero] )
```

### Duplicidades Sinalizadas
- **Finalidade:** linhas em pares de duplicidade exata (3 pares).
- **Formato:** Número inteiro. Esperado: 6.
```dax
Duplicidades Sinalizadas = SUM ( fato_vendas[flag_duplicada_exata] )
```

### Receita em Duplicidades (cópias)
- **Finalidade:** impacto se uma cópia de cada par fosse removida:
  metade da receita das linhas sinalizadas. Esperado: R$ 6.223,44.
- **Formato:** Moeda (R$), 2 casas.
```dax
Receita em Duplicidades =
DIVIDE (
    CALCULATE ( [Receita], fato_vendas[flag_duplicada_exata] = 1 ),
    2
)
```

## Conferência rápida no Power BI
Sem nenhum filtro, os cartões devem mostrar: Receita R$ 7.143.028,44 ·
Margem R$ 4.383.997,21 · Margem % 61,37% · Quantidade 252.020 ·
Registros 4.999 · Ticket Médio R$ 1.428,89 · Ticket Mediano
R$ 1.070,85 · Linhas QTD Zero 24 · Duplicidades Sinalizadas 6.
Qualquer diferença indica tipo de coluna errado na importação
(geralmente `valor_*` lido como texto por causa do decimal `,`).

## Média móvel (modelo final)

### Receita Média Móvel 3M
- **Finalidade:** linha de tendência do gráfico de receita mensal.
- **Formato:** Moeda (R$), 2 casas.
```dax
Receita Média Móvel 3M =
AVERAGEX (
    DATESINPERIOD (
        dim_calendario[data],
        MAX ( dim_calendario[data] ),
        -3,
        MONTH
    ),
    [Receita]
)
```

> **Nota de contagem:** o modelo final montado e conferido tem **18
> medidas** — as da biblioteca acima exceto `Receita Acumulada no Ano`
> e `Margem Acumulada no Ano` (documentadas, não usadas em visual),
> mais `Receita Média Móvel 3M`.
