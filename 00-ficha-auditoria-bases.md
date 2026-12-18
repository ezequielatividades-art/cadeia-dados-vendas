# Fase 0 — Ficha de auditoria das bases DNC

Data: 2026-12-15 (noite). Coleta autorizada pelo Ezequiel. Somente leitura na plataforma; 1 arquivo baixado.

## Coleta
- **Baixado:** `Power BI.zip` (13,0 MB), aba Materiais da aula "Apresentação das Bases de Dados - Vendas", matéria Power BI / Analista de BI.
- **Não baixado:** material do "Exercício Pandas - Parte 02" — a aula não tem aba Materiais nem botão de download; só o Resumo descreve a base de e-commerce. Sem arquivo, a base B sai da disputa nesta fase (pode voltar via Kaggle público, se ele quiser).

## Conteúdo do zip (16 arquivos)
- `Datasets/`: BASE_VENDAS.xlsx, BASE_2022.xlsx, BASE_2023.xlsx, BASE_PRODUTO.xlsx, BASE_ESTADO.xlsx, BASE_FINANCEIRO.xlsx, BASE_COMBUSTIVEL.xlsx, PAIS (1).csv
- `Dashboards/`: 6 arquivos .pbix prontos do curso + 1 zip (importação/exportação) — referência de estudo, NÃO republicar como peça própria.
- `Imagens/bg_pbi.png`: fundo do dashboard do curso — não usar na identidade própria.

## Auditoria por base (linhas de dados, sem cabeçalho)
| Base | Linhas | Colunas | Leitura |
|---|---|---|---|
| BASE_VENDAS | 4.999 | DATA, DIA, MÊS, ANO, CODIGO_PRODUTO, DESCRICAO_PRODUTO, FAMILIA PRODUTO, QTD, PRECO, VENDA, CUSTO_UNIT, CUSTO, MARGEM, CLIENTE, ESTADO | Fato de vendas já consolidada (2022+2023), sem nulos nas colunas lidas |
| BASE_2022 | 2.504 | DATA, DIA, MÊS, ANO, CODIGO_PRODUTO, DESCRICAO_PRODUTO, FAMILIA PRODUTO, QTD, CLIENTE | Vendas 2022 sem preço/custo — exige join com BASE_PRODUTO |
| BASE_2023 | 2.495 | idem | Vendas 2023, idem |
| BASE_PRODUTO | 10 | CODIGO_PRODUTO, PRECO, CUSTO_UNIT | Dimensão produto (10 SKUs) |
| BASE_ESTADO | 15 | CLIENTE, ESTADO | Dimensão cliente→estado (15 clientes) |
| BASE_FINANCEIRO | 15.937 | DATA, CENTRO DE CUSTO, AREA, CONTA CONTABIL, DESCRIÇÃO, VALOR, MÊS_C, ANO_C, TIPO_1, LINHA_DESPESA, LINHA_SUBGRUPO, LINHA_GRUPO | DRE/despesas 2024, estrutura de linhas contábeis |
| BASE_COMBUSTIVEL | 27.367 | Região, UF, Município, Revenda, CNPJ, endereço, Produto, Data da Coleta, Valor de Venda/Compra, Bandeira | Preço de combustível (série desde 2014), com sujeira real: Complemento 19.400 nulos, Bairro 115, Numero Rua 13; CNPJ com espaço inicial |
| PAIS (1).csv | 281 | códigos/nomes de países | CSV com separador ; e aspas, encoding quebrado ("N�o Definido") — bom exemplo de tratamento, base fraca sozinha |

## Leitura para a cadeia Excel → SQL → Python → Power BI → HTML
- **Base principal recomendada: conjunto Vendas (BASE_2022 + BASE_2023 + BASE_PRODUTO + BASE_ESTADO).** Motivo: é a única que exige a cadeia inteira de verdade — unir dois anos, juntar preço/custo e estado via dimensão, calcular venda/custo/margem e conferir contra a BASE_VENDAS consolidada (4.999 linhas = 2.504 + 2.495). Pergunta de negócio clara: receita, margem, família de produto, cliente e estado ao longo de 2022–2023.
- **BASE_FINANCEIRO** como segunda peça (DRE) ou camada complementar: forte em linguagem de negócio, mas já vem estruturada; menos tratamento, mais leitura contábil.
- **BASE_COMBUSTIVEL** como peça de storytelling/série temporal: maior volume e sujeira real de endereço/CNPJ; dado de origem pública (preço de combustível), bom para EDA em Python.
- **PAIS.csv**: só como exercício de encoding/separador dentro da camada Excel/Python.

## Ressalvas honestas
- Produtos/clientes são genéricos (PRODUTO_1, CLIENTE_1): base didática simulada. Declarar origem didática em toda peça; não apresentar como dado real de empresa.
- Os .pbix do zip são gabarito do curso: estudar, não republicar. A peça própria nasce da base, com modelagem e identidade próprias.
- Conferência pendente na Fase 1: validar se VENDA/CUSTO/MARGEM da BASE_VENDAS fecham com QTD×PRECO e QTD×CUSTO_UNIT linha a linha, e se PRECO/CUSTO_UNIT batem com BASE_PRODUTO.

## Decisão necessária
Aprovar base principal = conjunto Vendas para iniciar a Fase 1 (tratamento em Excel), ou trocar por Financeiro/Combustível.
