# Fase 5 — HTML: vitrine do case (cadeia de dados DNC)

Página única que apresenta a série completa: o mesmo dado de vendas atravessando Excel → SQL → Python → Power BI → HTML, com conferência diferença zero entre as camadas.

## Como abrir
Abrir `index.html` direto no navegador (duplo clique ou arrastar para a janela). Sem servidor, sem dependência externa: CSS inline e imagens em `assets/` por caminho relativo. Responsiva, legível no celular.

## Estrutura da página
1. **Capa do case** — pergunta de negócio, números-herói (receita R$ 7,14 mi, margem 61,37%, +3,13%, diferença zero) e aviso de base didática simulada da DNC.
2. **A cadeia em 5 camadas** — o que foi feito, evidência visual e achado de cada camada, incluindo o achado de auditoria da Fase 1 (base consolidada do curso com preço/custo/estado aleatórios por linha).
3. **Achados consolidados** — crescimento com margem % caindo, concentração em produto (Gini 0,384) e não em cliente (0,056), famílias em direções opostas, ticket médio × mediano, 5 de 15 clientes em queda, impacto de qualidade medido.
4. **Conferência** — tabela de totais por ano e decisões de tratamento.
5. **Como reproduzir + inventário** — o que cada arquivo da série prova; marcadores visíveis onde entrarão links futuros após publicação autorizada.
6. **Rodapé** — autoria, base didática declarada, ferramentas e nível honesto.

## Assets
`assets/` contém cópias dos gráficos da Fase 3 (`01_`–`06_*.png`) e dos prints do dashboard da Fase 4 (`01-visao-geral`, `02-produtos-e-margem`, `03-clientes-e-operacao`). A página usa 5 deles; os demais ficam disponíveis para post/carrossel futuro.

## Inventário completo da série
| Fase | Entregável | O que prova |
|---|---|---|
| 0 | `fase0-ficha-auditoria-bases.md` | Critério e auditoria antes da ferramenta |
| 1 | `fase1-excel-tratamento-vendas.xlsx` | Excel avançado, tratamento rastreável, conferência |
| 2 | `fase2-sql/` (modelagem, 10 consultas, resultados, `vendas.db`) | SQL aplicado a pergunta de negócio |
| 3 | `fase3-python/analise_vendas.ipynb` (+ script e gráficos) | EDA reproduzível em Python/Pandas |
| 4 | `fase4-powerbi/` (modelo estrela, 18 medidas DAX no modelo final, dashboard, prints) | Visualização orientada à decisão |
| 5 | `fase5-html/index.html` | Comunicação do processo inteiro |

## Conferência
Totais idênticos nas cinco camadas: 4.999 registros; receita R$ 7.143.028,44 (2022 R$ 3.516.534,93; 2023 R$ 3.626.493,51); margem R$ 4.383.997,21 (61,37%); 24 linhas QTD=0 e 3 duplicidades mantidas e sinalizadas.

## Próximos passos — aguardando decisão do Ezequiel
Nada foi publicado. Publicação (GitHub, LinkedIn, Behance) só com autorização dele, caso a caso. Opções naturais, nesta ordem sugerida:
1. Montar o `.pbix` no Power BI Desktop a partir do pacote da Fase 4 (~15 min guiados).
2. Criar repositório público com a série e substituir os marcadores de link da página.
3. Post de apresentação no LinkedIn no padrão validado (cenário → métricas → ação), com texto aprovado por ele antes.
