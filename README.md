# Cadeia de Dados de Vendas

![Cadeia de Dados de Vendas](capa.png)

**Excel → SQL → Python → Power BI → HTML.** O mesmo dado atravessando cinco camadas, da base suja até a decisão — com diferença zero entre todas elas.

> **Fonte dos dados:** base didática simulada da **Escola DNC**, com produtos e clientes genéricos. Nenhum dado real de empresa foi usado.
>
> **Objetivo:** estritamente acadêmico. Este repositório é um estudo de caso construído para demonstrar método de análise — tratamento rastreável, conferência entre camadas e leitura de negócio —, incluindo a construção da dashboard em Power BI. Não é um produto, não representa uma operação real e nenhum número aqui deve ser lido como resultado de uma empresa.

## O problema

Uma operação de vendas de dois anos (2022–2023), 4.999 registros, 10 produtos, 15 clientes. As perguntas: quanto vendeu, quanto sobrou de margem, onde está a concentração de risco e o que mudou de um ano para o outro?

## Números-herói

| Indicador | Valor |
|---|---|
| Receita total | **R$ 7.143.028,44** |
| Margem total | **R$ 4.383.997,21 (61,37%)** |
| Receita 2022 → 2023 | R$ 3.516.534,93 → R$ 3.626.493,51 (**+3,13%**) |
| Margem % 2022 → 2023 | 61,70% → 61,06% |
| Registros | 4.999 |

## As cinco camadas

### 1. Excel — tratamento (`01-excel/`)
União dos dois anos, joins com dimensões de produto e estado por fórmula viva (INDEX/MATCH), venda/custo/margem calculados, log rastreável de cada correção. Achados de qualidade: 24 linhas com quantidade zero e 3 duplicidades exatas — mantidas e sinalizadas, não removidas sem critério.

**Achado de auditoria:** a base consolidada que acompanhava o curso tinha preço, custo e estado aleatórios por linha e não fechava no dinheiro. Foi descartada como verdade financeira e a regra das dimensões foi reconstruída do zero.

### 2. SQL — modelagem e consulta (`02-sql/`)
Modelo estrela (fato + dimensões + calendário), carga reproduzível e 10 consultas de negócio comentadas: agregação, JOIN, CTE, CASE e window functions, com resultados exportados.

### 3. Python — EDA (`03-python/`)
Notebook narrado que reproduz o tratamento em Pandas e aprofunda a leitura: distribuição, outliers, correlação e concentração. Roda de ponta a ponta, com conferência por `assert`.

### 4. Power BI — dashboard (`04-powerbi/`)
Modelo estrela em CSV, 18 medidas DAX no modelo final (incluindo média móvel de 3 meses) e dashboard em 3 páginas (Visão Geral, Produtos e Margem, Clientes e Operação), montado e conferido em arquivo `.pbix`, com roteiro de reprodução.

### 5. HTML — vitrine (`05-html/`)
Página única do case inteiro: problema, camadas, achados e conferência, em linguagem simples.

## Achados principais

- **Vendeu mais, lucrou proporcionalmente menos:** receita +3,13% em 2023, margem % caindo de 61,70% para 61,06%.
- **Concentração em produto, não em cliente:** os 3 produtos líderes somam 50,02% da margem; o maior cliente é só 8,1% da receita.
- **Famílias em direções opostas:** FAMILIA_1 cresceu +16,66%; FAMILIA_2 caiu −4,05%.
- **Ticket médio mente:** média de R$ 1.428,89 contra mediana de R$ 1.070,85 — o pedido típico é menor que a média sugere.
- **A média esconde quem caiu:** 5 dos 15 clientes recuaram em 2023, de −13,0% a +31,7% em torno dos +3,13% do total.

## Conferência

Diferença zero entre Excel, SQL, Python, Power BI e HTML: 4.999 registros, receita de R$ 7.143.028,44 e margem de R$ 4.383.997,21 em todas as camadas.

## O que ficou de fora — e por quê

- **Base bruta completa do curso** (dashboards prontos e datasets de outros módulos): é gabarito de estudo, não peça própria. Entraram só os dados tratados e o modelo em CSV.
- **Arquivo `.pbix` nativo:** incluído em `04-powerbi/cadeia-dados-vendas.pbix`, montado e conferido pelo autor a partir do pacote da camada 4, com tema e fundos da identidade “Noite chuvosa lo-fi” na mesma pasta.

## Autor

Ezequiel Moreira — operações, processos e dados. LinkedIn: https://www.linkedin.com/in/ezequielmarcossantosmoreira
