# Fase 4 — Power BI: dashboard (cadeia de dados DNC)

Quarta camada da série **Excel → SQL → Python → Power BI → HTML**: o mesmo
dado tratado nas Fases 1–3, agora como modelo estrela + medidas DAX +
dashboard de 3 páginas na identidade “Noite chuvosa lo-fi”.

> **Base didática simulada** da Escola DNC: produtos e clientes são
> genéricos (`PRODUTO_1`, `CLIENTE_1`). Nenhum dado real de empresa.

> **Arquivo `.pbix`:** `cadeia-dados-vendas.pbix`, incluído nesta pasta,
> montado e conferido no Power BI Desktop a partir deste pacote (18
> medidas no modelo final, incluindo média móvel de 3 meses), com o
> tema `tema-powerbi-noite-chuvosa.json` e os fundos de página em
> `fundos/`. Os `.pbix` que vieram no zip da DNC são gabarito de estudo
> do curso — **não são esta peça** e não foram republicados.

## O que tem aqui

| Item | Conteúdo |
|---|---|
| `modelo/` | 4 CSVs do modelo estrela prontos para importar (`;`, decimal `,`, UTF-8) |
| `medidas_dax.md` | Biblioteca DAX documentada em pt-BR (18 medidas no modelo final) + calendário DAX + relacionamentos |
| `dashboard/index.html` | Réplica visual fiel, 3 páginas, abre no navegador sem servidor |
| `prints/` | PNG 3200×1800 de cada página (método abaixo) |
| `gerar_pacote.py` | Script que regenera modelo, dashboard e prints a partir das bases brutas |
| `cadeia-dados-vendas.pbix` | Dashboard final montado e conferido (3 páginas, 18 medidas) |
| `tema-powerbi-noite-chuvosa.json` | Tema “Noite chuvosa lo-fi” para importar no Power BI |
| `fundos/` | Fundos de página 1920×1080 alinhados aos visuais |

## Modelo

```
dim_calendario (730 dias) ──1:N──┐
dim_produto (10 SKUs) ─────1:N──┼── fato_vendas (4.999 linhas)
dim_cliente_estado (15) ───1:N──┘
```

- `fato_vendas`: `id_venda, data, codigo_produto, cliente, qtd,
  valor_venda, valor_custo, valor_margem, flag_qtd_zero,
  flag_duplicada_exata, arquivo_origem`. Preço/custo/estado vêm das
  dimensões (regra da Fase 1); qualidade sinalizada, nunca apagada.
- `dim_produto`: código, descrição, família, preço, custo unitário,
  margem unitária e margem % unitária.
- `dim_cliente_estado`: cliente → estado (15 clientes; Amapá tem 2,
  os demais estados, 1 — leitura geográfica é frágil, declarado).
- `dim_calendario`: 2022-01-01 a 2023-12-31 com ano, mês, trimestre e
  rótulos em pt-BR. Alternativa em DAX em `medidas_dax.md`.

## Como montar o .pbix em ~15 minutos

1. **Importar (3 min):** Página Inicial → Obter Dados → Texto/CSV →
   os 4 arquivos de `modelo/`. Confira: separador `;`, origem UTF-8,
   `data` como Data, `valor_*`/`preco`/`custo_unit` como Número decimal,
   `qtd`/flags como Número inteiro.
2. **Relacionamentos (2 min):** visão de modelo; ligue
   `dim_calendario[data]`, `dim_produto[codigo_produto]` e
   `dim_cliente_estado[cliente]` à fato (1 → muitos, direção única).
   Marque `dim_calendario` como tabela de datas em `data`. Oculte as
   chaves na fato.
3. **Medidas (4 min):** cole as medidas de `medidas_dax.md` (18 no modelo final; ver nota no arquivo)
   (Modelagem → Nova medida), aplicando o formato indicado em cada uma.
4. **Tema (1 min):** Exibição → Temas → Personalizar: fundo `#10151F`,
   primeiro plano `#D8E6EC`, destaques `#E8A33D`, `#3E5C8A`, `#B03A2E`.
5. **Páginas (5 min):** monte os visuais conforme a especificação
   abaixo; segmentadores de `dim_calendario[ano]`,
   `dim_produto[familia_produto]` e `dim_cliente_estado[cliente]`
   no topo de cada página.

### Página 1 — Visão Geral
- 4 cartões: `Receita`, `Margem` (+ `Margem %` no detalhe),
  `Quantidade`, `Ticket Médio` (+ `Ticket Mediano` no detalhe).
- Colunas + linha: eixo `dim_calendario[mes_ano_rotulo]` (ordenar por
  `ano_mes`), valores `Receita`; linha com média móvel via
  `Receita Acumulada no Ano` não — média móvel pede medida própria ou
  linha de tendência; a réplica usa média móvel de 3 meses calculada.
- Barras agrupadas: `familia_produto` × `Receita`, legenda `ano`.
- Barras agrupadas: `ano` × `Receita` e `Margem`.

### Página 2 — Produtos e Margem
- Cartões: `Participação % do Produto` filtrado no top 3 (ou texto com
  50,02% conferido), produto líder, maior `Margem %`, nº de produtos.
- Barras horizontais: `codigo_produto` × `Margem`, ordenado desc.
- Colunas: `codigo_produto` × `Margem %`.
- Colunas: `codigo_produto` (ordenado por `Ranking de Produto`) ×
  `Margem Acumulada %`, com linha constante em 50%.

### Página 3 — Clientes e Operação
- Cartões: maior `Participação % do Cliente`, clientes em queda
  (contagem via `Variação YoY %` < 0), `Linhas QTD Zero`,
  `Receita em Duplicidades`.
- Barras horizontais: `cliente` × `Receita` (top 10).
- Barras horizontais: `estado` × `Ticket Médio` (top 8), com a ressalva
  de 1 cliente por estado no título.
- Colunas: `cliente` × `Variação YoY %`, cor condicional (negativo na cor
  de alerta `#B03A2E`).

## Conferência contra as Fases 1–3 — diferença zero

| Item | Esperado | Obtido |
|---|---|---|
| Linhas da fato | 4.999 | 4.999 |
| Receita total | R$ 7.143.028,44 | R$ 7.143.028,44 |
| Receita 2022 / 2023 | R$ 3.516.534,93 / R$ 3.626.493,51 | idem |
| Margem total | R$ 4.383.997,21 (61,37%) | idem |
| Variação YoY 2023 | +3,13% (margem % 61,70% → 61,06%) | idem |
| Top 3 produtos na margem | 50,02% | 50,02% |
| Ticket médio / mediano | R$ 1.428,89 / R$ 1.070,85 | idem |
| QTD = 0 / duplicidades | 24 linhas / 3 pares | idem |

Todo número do dashboard e dos prints sai de cálculo sobre os dados
tratados (`gerar_pacote.py` confere com `assert` antes de gerar).

## Achados refletidos no dashboard

1. Receita +3,13% em 2023, margem % caindo de 61,70% para 61,06% —
   vendeu mais, lucrou proporcionalmente menos.
2. Top 3 produtos (COD_6, COD_3, COD_1) = 50,02% da margem: o risco
   é de portfólio de produtos, não de carteira (maior cliente = 8,08%).
3. Crescimento de uma família só: FAMILIA_1 +16,66%, FAMILIA_2 −4,05%.
4. Ticket médio (R$ 1.428,89) superestima o pedido típico
   (mediano R$ 1.070,85).
5. Sem sazonalidade aproveitável; 5 de 15 clientes caíram em 2023
   apesar do crescimento total.

## Prints: método

Não há navegador headless neste ambiente; os PNGs de `prints/` são
páginas equivalentes renderizadas em matplotlib (3200×1800) a partir
dos mesmos agregados do HTML — mesmo layout, cartões e gráficos.
A réplica navegável é `dashboard/index.html` (SVG gerado dos dados,
segmentadores apenas como elemento de layout, sem interatividade de
filtro — a interatividade real nasce no `.pbix` montado).

## Limitações

- `.pbix` nativo incluído nesta pasta; reprodução completa também
  pelo roteiro acima, a partir dos CSVs do modelo.
- Base didática simulada: padrões fracos de calendário, preço/custo
  únicos por produto sem histórico, 1 cliente por estado.
- Média móvel de 3 meses incluída no modelo final como medida DAX
  própria (`Receita Média Móvel 3M`, documentada em `medidas_dax.md`).
- Nada foi publicado; publicação só com autorização do Ezequiel.
