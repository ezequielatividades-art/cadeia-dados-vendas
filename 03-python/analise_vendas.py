"""
Fase 3 — Python/Pandas: EDA e automação
Cadeia de dados DNC (Excel -> SQL -> Python -> Power BI -> HTML)

Reproduz em Pandas o tratamento da Fase 1 a partir dos XLSX brutos,
confere os totais contra as Fases 1 e 2 e aprofunda a leitura com EDA.

Base didática simulada da Escola DNC: produtos e clientes são genéricos
(PRODUTO_1, CLIENTE_1). Nenhum dado real de empresa é utilizado.

Uso:  python3 analise_vendas.py
Saída: resumo no terminal + PNGs em graficos/
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns

# ---------------------------------------------------------------- identidade
# Paleta "Noite chuvosa lo-fi"
FUNDO = "#10151F"
TEXTO = "#D8E6EC"
DESTAQUE = "#E8A33D"
APOIO = "#3E5C8A"
ALERTA = "#B03A2E"

plt.rcParams.update({
    "figure.facecolor": FUNDO,
    "axes.facecolor": FUNDO,
    "savefig.facecolor": FUNDO,
    "axes.edgecolor": APOIO,
    "axes.labelcolor": TEXTO,
    "xtick.color": TEXTO,
    "ytick.color": TEXTO,
    "text.color": TEXTO,
    "font.family": "DejaVu Sans",
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
})
sns.set_palette([APOIO, DESTAQUE, TEXTO, ALERTA])

AQUI = Path(__file__).resolve().parent
BASES = AQUI.parent / "base-bruta" / "Power BI" / "Datasets"
GRAFICOS = AQUI / "graficos"
GRAFICOS.mkdir(exist_ok=True)


def brl(valor: float) -> str:
    """Formata moeda no padrão brasileiro: R$ 1.234.567,89."""
    return "R$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pct(valor: float, casas: int = 2) -> str:
    return f"{valor:.{casas}f}".replace(".", ",") + "%"


def salvar(fig: plt.Figure, nome: str) -> None:
    fig.tight_layout()
    fig.savefig(GRAFICOS / nome, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"  gráfico salvo: graficos/{nome}")


# ------------------------------------------------------------------- carga
def carregar_e_tratar() -> pd.DataFrame:
    """Reproduz o tratamento da Fase 1: une 2022+2023, junta dimensões,
    calcula VENDA/CUSTO/MARGEM e sinaliza problemas de qualidade."""
    vendas_2022 = pd.read_excel(BASES / "BASE_2022.xlsx")
    vendas_2023 = pd.read_excel(BASES / "BASE_2023.xlsx")
    dim_produto = pd.read_excel(BASES / "BASE_PRODUTO.xlsx")
    dim_estado = pd.read_excel(BASES / "BASE_ESTADO.xlsx")

    df = pd.concat([vendas_2022, vendas_2023], ignore_index=True)
    df = df.merge(dim_produto, on="CODIGO_PRODUTO", how="left", validate="many_to_one")
    df = df.merge(dim_estado, on="CLIENTE", how="left", validate="many_to_one")

    df["DATA"] = pd.to_datetime(df["DATA"])
    df["VENDA"] = df["QTD"] * df["PRECO"]
    df["CUSTO"] = df["QTD"] * df["CUSTO_UNIT"]
    df["MARGEM"] = df["VENDA"] - df["CUSTO"]

    # Flags de qualidade: manter e sinalizar, nunca apagar sem critério.
    df["FLAG_QTD_ZERO"] = df["QTD"] == 0
    colunas_fato = ["DATA", "CODIGO_PRODUTO", "DESCRICAO_PRODUTO",
                    "FAMILIA PRODUTO", "QTD", "CLIENTE"]
    df["FLAG_DUPLICADA_EXATA"] = df.duplicated(subset=colunas_fato, keep=False)
    return df


def conferir(df: pd.DataFrame) -> None:
    """Conferência diferença zero contra as Fases 1 (Excel) e 2 (SQL)."""
    esperado = {
        "linhas": 4_999,
        "venda_total": 7_143_028.44,
        "venda_2022": 3_516_534.93,
        "venda_2023": 3_626_493.51,
        "margem_total": 4_383_997.21,
        "qtd_zero": 24,
        "duplicadas": 6,  # 3 pares = 6 linhas sinalizadas
    }
    obtido = {
        "linhas": len(df),
        "venda_total": round(df["VENDA"].sum(), 2),
        "venda_2022": round(df.loc[df["ANO"] == 2022, "VENDA"].sum(), 2),
        "venda_2023": round(df.loc[df["ANO"] == 2023, "VENDA"].sum(), 2),
        "margem_total": round(df["MARGEM"].sum(), 2),
        "qtd_zero": int(df["FLAG_QTD_ZERO"].sum()),
        "duplicadas": int(df["FLAG_DUPLICADA_EXATA"].sum()),
    }
    print("\nConferência contra Fases 1 e 2 (diferença deve ser zero):")
    for chave, valor in esperado.items():
        diferenca = obtido[chave] - valor
        status = "OK" if abs(diferenca) < 0.005 else "DIVERGE"
        print(f"  {chave:14s} esperado={valor:>14}  obtido={obtido[chave]:>14}  [{status}]")
        assert abs(diferenca) < 0.005, f"Divergência em {chave}: {diferenca}"
    margem_pct = df["MARGEM"].sum() / df["VENDA"].sum() * 100
    print(f"  margem % total: {pct(margem_pct)} (esperado 61,37%)")


# -------------------------------------------------------------------- EDA
def gini(valores: pd.Series) -> float:
    """Índice de Gini: 0 = tudo igual entre os itens; 1 = concentração total."""
    x = np.sort(valores.to_numpy(dtype=float))
    n = len(x)
    return float((2 * np.arange(1, n + 1).dot(x)) / (n * x.sum()) - (n + 1) / n)


def eda(df: pd.DataFrame) -> dict:
    """Leituras que aprofundam a Fase 2. Retorna os agregados dos gráficos."""
    print("\n--- EDA: leituras novas ---")

    # 1) Distribuição: QTD é quase uniforme; o ticket, não.
    qtd = df["QTD"]
    q1, q3 = qtd.quantile([0.25, 0.75])
    limite_iqr = q3 + 1.5 * (q3 - q1)
    outliers = int((qtd > limite_iqr).sum())
    ticket = df["VENDA"]
    print(f"QTD: média {qtd.mean():.1f}, mediana {qtd.median():.0f}, "
          f"mín {qtd.min()}, máx {qtd.max()}, outliers (IQR) = {outliers}")
    print(f"Ticket por registro: média {brl(ticket.mean())}, "
          f"mediana {brl(ticket.median())}, p95 {brl(ticket.quantile(0.95))}")

    # 2) Economia do produto: preço alto não é margem alta.
    produto = (
        df.groupby("CODIGO_PRODUTO")
        .agg(qtd=("QTD", "sum"), venda=("VENDA", "sum"), margem=("MARGEM", "sum"),
             preco=("PRECO", "first"), registros=("QTD", "size"))
        .assign(margem_pct=lambda d: d["margem"] / d["venda"] * 100)
        .sort_values("margem", ascending=False)
    )
    corr_preco_margem = produto["preco"].corr(produto["margem_pct"])
    corr_qtd_margem = produto["qtd"].corr(produto["margem_pct"])
    print(f"Correlação preço × margem % (10 produtos): {corr_preco_margem:.2f}")
    print(f"Correlação volume × margem % (10 produtos): {corr_qtd_margem:.2f}")

    # 3) Mês a mês: estabilidade, não sazonalidade.
    mensal = (
        df.assign(MES_ANO=df["DATA"].dt.to_period("M").dt.to_timestamp())
        .groupby("MES_ANO")
        .agg(venda=("VENDA", "sum"), margem=("MARGEM", "sum"))
        .assign(margem_pct=lambda d: d["margem"] / d["venda"] * 100,
                media_movel_3m=lambda d: d["venda"].rolling(3).mean())
    )
    cv = mensal["venda"].std() / mensal["venda"].mean() * 100
    print(f"Receita mensal: coeficiente de variação {pct(cv, 1)}; "
          f"margem % entre {pct(mensal['margem_pct'].min(), 1)} e "
          f"{pct(mensal['margem_pct'].max(), 1)}")

    # 4) Concentração comparada (Gini): cliente diluído, produto concentrado.
    for coluna in ["CLIENTE", "CODIGO_PRODUTO", "ESTADO"]:
        receita = df.groupby(coluna)["VENDA"].sum()
        print(f"Gini receita por {coluna}: {gini(receita):.3f} "
              f"({len(receita)} itens; maior = {pct(receita.max() / receita.sum() * 100, 1)})")

    # 5) Crescimento por cliente: a média esconde a dispersão.
    cliente_ano = df.pivot_table(index="CLIENTE", columns="ANO",
                                 values="VENDA", aggfunc="sum")
    cliente_ano["variacao_pct"] = (cliente_ano[2023] / cliente_ano[2022] - 1) * 100
    cliente_ano = cliente_ano.sort_values("variacao_pct")
    caindo = int((cliente_ano["variacao_pct"] < 0).sum())
    print(f"Clientes em queda 2022→2023: {caindo} de {len(cliente_ano)}; "
          f"extremos {pct(cliente_ano['variacao_pct'].min(), 1)} a "
          f"{pct(cliente_ano['variacao_pct'].max(), 1)}")

    familia = (
        df.pivot_table(index="FAMILIA PRODUTO", columns="ANO",
                       values="VENDA", aggfunc="sum")
        .assign(variacao_pct=lambda d: (d[2023] / d[2022] - 1) * 100)
    )
    cliente = df.groupby("CLIENTE")["VENDA"].sum().sort_values(ascending=True)
    return {"mensal": mensal, "produto": produto, "familia": familia,
            "cliente": cliente, "cliente_ano": cliente_ano}


# ---------------------------------------------------------------- gráficos
def eixo_moeda(ax, eixo="y"):
    formato = mticker.FuncFormatter(
        lambda v, _: "R$ " + f"{v/1000:,.0f} mil".replace(",", "."))
    (ax.yaxis if eixo == "y" else ax.xaxis).set_major_formatter(formato)


def graficos(df: pd.DataFrame, agg: dict) -> None:
    print("\nGerando gráficos...")

    # 1) Receita e margem por mês, com média móvel de 3 meses
    mensal = agg["mensal"]
    fig, ax = plt.subplots(figsize=(10, 4.6))
    ax.bar(mensal.index, mensal["venda"], width=24, color=APOIO, label="Receita do mês")
    ax.plot(mensal.index, mensal["media_movel_3m"], color=DESTAQUE, lw=2.4,
            marker="o", ms=3.5, label="Média móvel (3 meses)")
    ax.set_title("Receita mensal estável, sem sazonalidade clara (2022–2023)")
    ax.set_ylabel("Receita")
    eixo_moeda(ax)
    ax.legend(frameon=False)
    fig.autofmt_xdate(rotation=35)
    salvar(fig, "01_receita_mensal_media_movel.png")

    # 2) Margem absoluta e margem % por produto
    produto = agg["produto"].sort_values("margem")
    fig, ax = plt.subplots(figsize=(9, 5))
    cores = [DESTAQUE if p in produto.index[-3:] else APOIO for p in produto.index]
    ax.barh(produto.index, produto["margem"], color=cores)
    for i, (margem, mp) in enumerate(zip(produto["margem"], produto["margem_pct"])):
        ax.text(margem * 1.015, i, f"{brl(margem)} · {pct(mp, 1)}",
                va="center", fontsize=8.5)
    ax.set_xlim(0, produto["margem"].max() * 1.38)
    ax.set_title("Margem por produto: quem mais lucra não é quem tem maior margem %")
    ax.set_xlabel("Margem total 2022–2023")
    eixo_moeda(ax, "x")
    salvar(fig, "02_margem_por_produto.png")

    # 3) Crescimento por família
    familia = agg["familia"]
    fig, ax = plt.subplots(figsize=(8, 4.4))
    x = np.arange(len(familia))
    ax.bar(x - 0.19, familia[2022], width=0.38, color=APOIO, label="2022")
    ax.bar(x + 0.19, familia[2023], width=0.38, color=DESTAQUE, label="2023")
    for i, var in enumerate(familia["variacao_pct"]):
        ax.text(i, max(familia[2022].iloc[i], familia[2023].iloc[i]) * 1.03,
                pct(var, 1), ha="center", fontweight="bold")
    ax.set_xticks(x, familia.index)
    ax.set_title("Receita por família: FAMILIA_1 cresce, FAMILIA_2 recua")
    ax.set_ylabel("Receita")
    eixo_moeda(ax)
    ax.legend(frameon=False)
    salvar(fig, "03_receita_por_familia.png")

    # 4) Receita por cliente + curva acumulada
    cliente = agg["cliente"].sort_values(ascending=False)
    acumulada = cliente.cumsum() / cliente.sum() * 100
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.bar(cliente.index, cliente.values, color=APOIO)
    ax.set_ylabel("Receita 2022–2023")
    eixo_moeda(ax)
    ax2 = ax.twinx()
    ax2.plot(cliente.index, acumulada.values, color=DESTAQUE, lw=2.4, marker="o", ms=4)
    ax2.set_ylabel("% acumulado da receita")
    ax2.set_ylim(0, 108)
    ax.set_title("Receita por cliente: carteira diluída, sem dependência de um cliente")
    plt.setp(ax.get_xticklabels(), rotation=35, ha="right")
    salvar(fig, "04_receita_por_cliente_acumulada.png")

    # 5) Distribuição de QTD e do ticket
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4))
    sns.histplot(df["QTD"], bins=25, color=APOIO, ax=axes[0])
    axes[0].axvline(df["QTD"].median(), color=DESTAQUE, lw=2,
                    label=f"Mediana = {df['QTD'].median():.0f}")
    axes[0].set_title("Quantidade por registro:\nquase uniforme de 0 a 100")
    axes[0].set_xlabel("QTD")
    axes[0].set_ylabel("Registros")
    axes[0].legend(frameon=False)
    sns.histplot(df["VENDA"], bins=30, color=APOIO, ax=axes[1])
    axes[1].axvline(df["VENDA"].median(), color=DESTAQUE, lw=2,
                    label=f"Mediana = {brl(df['VENDA'].median())}")
    axes[1].axvline(df["VENDA"].mean(), color=TEXTO, lw=2, ls="--",
                    label=f"Média = {brl(df['VENDA'].mean())}")
    axes[1].set_title("Ticket por registro:\nmédia puxada pelos produtos caros")
    axes[1].set_xlabel("VENDA por registro (R$)")
    axes[1].set_ylabel("Registros")
    axes[1].legend(frameon=False, fontsize=8.5)
    salvar(fig, "05_distribuicao_qtd_ticket.png")

    # 6) Variação de receita por cliente 2022 -> 2023
    cliente_ano = agg["cliente_ano"]
    fig, ax = plt.subplots(figsize=(9, 5.2))
    cores = [ALERTA if v < 0 else APOIO for v in cliente_ano["variacao_pct"]]
    ax.barh(cliente_ano.index, cliente_ano["variacao_pct"], color=cores)
    ax.axvline(0, color=TEXTO, lw=1)
    for i, var in enumerate(cliente_ano["variacao_pct"]):
        ax.text(var + (0.7 if var >= 0 else -0.7), i, pct(var, 1),
                va="center", ha="left" if var >= 0 else "right", fontsize=8.5)
    ax.set_title("Variação de receita por cliente (2022 → 2023):\na média de +3,1% esconde quem caiu")
    ax.set_xlabel("Variação (%)")
    salvar(fig, "06_variacao_receita_por_cliente.png")


def main() -> None:
    df = carregar_e_tratar()
    print(f"Base tratada: {len(df)} linhas, {df.shape[1]} colunas")
    conferir(df)
    agregados = eda(df)
    graficos(df, agregados)
    print("\nFase 3 concluída: conferência zerada, EDA e gráficos gerados.")


if __name__ == "__main__":
    main()
