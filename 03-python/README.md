# Fase 3 — Python/Pandas: EDA e automação

Terceira camada da cadeia de dados DNC (Excel → SQL → **Python** → Power BI → HTML).
Reproduz em Pandas o tratamento da Fase 1 a partir dos XLSX brutos, confere os
totais contra as Fases 1 e 2 e aprofunda a leitura com análise exploratória.

> **Base didática simulada** da Escola DNC: produtos e clientes são genéricos
> (`PRODUTO_1`, `CLIENTE_1`). Nenhum dado real de empresa é utilizado.

## Arquivos

| Arquivo | O que é |
|---|---|
| `analise_vendas.ipynb` | Notebook executado e narrado em pt-BR: tratamento, conferência, EDA, gráficos e achados |
| `analise_vendas.py` | O mesmo fluxo como script, para quem não usa Jupyter |
| `graficos/` | 6 PNGs exportados, identidade “Noite chuvosa lo-fi” |

## Como reproduzir

Pré-requisitos: Python 3.10+ com `pandas`, `matplotlib`, `seaborn` e `openpyxl`
(para o notebook, também `jupyter`/`nbconvert`).

```bash
cd fase3-python
python3 analise_vendas.py          # script: resumo + gráficos
jupyter notebook analise_vendas.ipynb   # ou abrir e rodar de cima a baixo
```

As bases brutas são lidas de `../base-bruta/Power BI/Datasets/`
(`BASE_2022.xlsx`, `BASE_2023.xlsx`, `BASE_PRODUTO.xlsx`, `BASE_ESTADO.xlsx`).
Nada é alterado na origem.

## Método

1. **Tratamento reproduzido:** unir 2022 + 2023, merge com as dimensões
   produto (preço/custo) e estado, calcular `VENDA`, `CUSTO` e `MARGEM`.
   Problemas de qualidade são sinalizados com flag e mantidos na base:
   24 linhas com `QTD = 0` e 3 pares de duplicidade exata.
2. **Conferência com `assert`:** qualquer divergência contra as Fases 1 e 2
   interrompe a execução.
3. **EDA aprofundando a Fase 2:** distribuição e outliers, economia do
   produto (correlação preço × margem %), estabilidade mensal com média
   móvel, concentração comparada (Gini) e dispersão do crescimento por cliente.

## Conferência contra as Fases 1 e 2 — diferença zero

| Item | Esperado | Obtido |
|---|---|---|
| Linhas | 4.999 | 4.999 |
| VENDA total | R$ 7.143.028,44 | R$ 7.143.028,44 |
| VENDA 2022 | R$ 3.516.534,93 | R$ 3.516.534,93 |
| VENDA 2023 | R$ 3.626.493,51 | R$ 3.626.493,51 |
| MARGEM total | R$ 4.383.997,21 (61,37%) | R$ 4.383.997,21 (61,37%) |
| Linhas QTD = 0 | 24 | 24 |
| Duplicidades exatas | 3 pares (6 linhas) | 3 pares (6 linhas) |

## Achados novos (além da Fase 2)

1. **Pedido típico não é o ticket médio.** A quantidade por registro é quase
   uniforme de 0 a 100 (média 50,4; mediana 51) e não há outlier pelo
   critério IQR. O ticket é assimétrico: média de R$ 1.428,89 contra mediana
   de R$ 1.070,85 (p95 de R$ 4.571,25) — os produtos caros puxam a média.
2. **Produto caro lucra no total, mas rende menos em percentual.** Correlação
   preço × margem % de −0,56 entre os 10 produtos: `COD_6` e `COD_3`, os de
   maior preço, têm a menor margem % (50,0%) e lideram a margem absoluta;
   `COD_9` (77,8%) e `COD_10` (76,7%) têm a maior margem % sem liderar o total.
   Volume × margem % é praticamente nula (−0,10).
3. **Não há mês forte para planejar escala.** Receita mensal com coeficiente
   de variação de 9,8% e margem % mensal entre 59,4% e 63,5%, sem
   sazonalidade que se repita entre 2022 e 2023.
4. **O risco é de produto, não de cliente.** Gini da receita por cliente de
   0,056 (maior cliente = 8,1%) contra 0,384 por produto (maior = 24,1%).
   Por estado (0,095), o número é artefato: quase todo estado tem um único
   cliente, e o Amapá lidera só porque tem dois.
5. **O crescimento total esconde quedas.** 5 dos 15 clientes recuaram de 2022
   para 2023, com dispersão de −13,0% a +31,7% em torno dos +3,13% do total.

## Gráficos

1. `01_receita_mensal_media_movel.png` — receita mensal + média móvel de 3 meses
2. `02_margem_por_produto.png` — margem absoluta e margem % por produto
3. `03_receita_por_familia.png` — receita 2022 × 2023 por família
4. `04_receita_por_cliente_acumulada.png` — receita por cliente + curva acumulada
5. `05_distribuicao_qtd_ticket.png` — histogramas de QTD e de ticket
6. `06_variacao_receita_por_cliente.png` — variação 2022 → 2023 por cliente

## Limitações

- Base didática simulada: quantidade quase uniforme e padrões fracos de
  calendário limitam qualquer leitura de sazonalidade ou comportamento.
- Preço e custo únicos por produto, sem histórico: margem % do produto é
  constante no período, o que simplifica a economia do mix.
- Um cliente por estado (exceto Amapá): leitura geográfica é frágil e o
  ranking por estado reflete o cliente, não a região.
- Sem chave de pedido na origem: duplicidade exata só pode ser sinalizada,
  não decidida. As 24 linhas com `QTD = 0` foram mantidas pelo mesmo motivo.
- Correlações calculadas sobre 10 produtos: leitura descritiva do mix, não
  inferência estatística.
