"""Fase 4 — Power BI: gera modelo estrela (CSV), dashboard HTML e prints.

Sem Power BI Desktop neste ambiente Linux, este script entrega o pacote
completo para montar o .pbix: tabelas prontas para importar, réplica visual
fiel do dashboard (HTML estático, SVG gerado dos dados) e prints PNG das
3 páginas (matplotlib, método declarado no README).

Uso: python3 gerar_pacote.py
"""
from pathlib import Path
import html
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

# Paleta "Noite chuvosa lo-fi"
FUNDO, TEXTO, DESTAQUE = "#10151F", "#D8E6EC", "#E8A33D"
APOIO, ALERTA = "#3E5C8A", "#B03A2E"
AQUI = Path(__file__).resolve().parent
BASES = AQUI.parent / "base-bruta" / "Power BI" / "Datasets"
MODELO, DASH, PRINTS = AQUI / "modelo", AQUI / "dashboard", AQUI / "prints"
for p in (MODELO, DASH, PRINTS):
    p.mkdir(parents=True, exist_ok=True)

MESES = ["jan", "fev", "mar", "abr", "mai", "jun",
         "jul", "ago", "set", "out", "nov", "dez"]


def brl(v, casas=2):
    s = f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return "R$ " + s


def brl_mi(v):
    return "R$ " + f"{v/1e6:.2f}".replace(".", ",") + " mi"


def num(v):
    return f"{v:,.0f}".replace(",", ".")


def pct(v, casas=2):
    return f"{v:.{casas}f}".replace(".", ",") + "%"


# ------------------------------------------------------------------- carga
def carregar():
    v22 = pd.read_excel(BASES / "BASE_2022.xlsx").assign(arquivo_origem="BASE_2022")
    v23 = pd.read_excel(BASES / "BASE_2023.xlsx").assign(arquivo_origem="BASE_2023")
    prod = pd.read_excel(BASES / "BASE_PRODUTO.xlsx")
    est = pd.read_excel(BASES / "BASE_ESTADO.xlsx")
    df = pd.concat([v22, v23], ignore_index=True)
    df = df.merge(prod, on="CODIGO_PRODUTO", how="left", validate="many_to_one")
    df = df.merge(est, on="CLIENTE", how="left", validate="many_to_one")
    df["DATA"] = pd.to_datetime(df["DATA"])
    df["VENDA"] = df["QTD"] * df["PRECO"]
    df["CUSTO"] = df["QTD"] * df["CUSTO_UNIT"]
    df["MARGEM"] = df["VENDA"] - df["CUSTO"]
    df["FLAG_QTD_ZERO"] = (df["QTD"] == 0).astype(int)
    cols = ["DATA", "CODIGO_PRODUTO", "DESCRICAO_PRODUTO",
            "FAMILIA PRODUTO", "QTD", "CLIENTE"]
    df["FLAG_DUPLICADA_EXATA"] = df.duplicated(subset=cols, keep=False).astype(int)
    return df.sort_values(["DATA", "CODIGO_PRODUTO", "CLIENTE"]).reset_index(drop=True)


def conferir(df):
    esp = {"linhas": 4999, "venda": 7143028.44, "v22": 3516534.93,
           "v23": 3626493.51, "margem": 4383997.21, "q0": 24, "dup": 6}
    obt = {"linhas": len(df), "venda": round(df.VENDA.sum(), 2),
           "v22": round(df.loc[df.ANO == 2022, "VENDA"].sum(), 2),
           "v23": round(df.loc[df.ANO == 2023, "VENDA"].sum(), 2),
           "margem": round(df.MARGEM.sum(), 2),
           "q0": int(df.FLAG_QTD_ZERO.sum()),
           "dup": int(df.FLAG_DUPLICADA_EXATA.sum())}
    for k, v in esp.items():
        assert abs(obt[k] - v) < 0.005, f"Divergência {k}: {obt[k]} != {v}"
    print("Conferência diferença zero:", json.dumps(obt, ensure_ascii=False))
    return obt


def exportar_modelo(df):
    fato = pd.DataFrame({
        "id_venda": range(1, len(df) + 1),
        "data": df.DATA.dt.strftime("%Y-%m-%d"),
        "codigo_produto": df.CODIGO_PRODUTO,
        "cliente": df.CLIENTE,
        "qtd": df.QTD.astype(int),
        "valor_venda": df.VENDA.round(2),
        "valor_custo": df.CUSTO.round(2),
        "valor_margem": df.MARGEM.round(2),
        "flag_qtd_zero": df.FLAG_QTD_ZERO,
        "flag_duplicada_exata": df.FLAG_DUPLICADA_EXATA,
        "arquivo_origem": df.arquivo_origem,
    })
    prod_info = (df.groupby("CODIGO_PRODUTO")
                 .agg(descricao_produto=("DESCRICAO_PRODUTO", "first"),
                      familia_produto=("FAMILIA PRODUTO", "first"),
                      preco=("PRECO", "first"), custo_unit=("CUSTO_UNIT", "first"))
                 .reset_index().rename(columns={"CODIGO_PRODUTO": "codigo_produto"}))
    prod_info["margem_unitaria"] = (prod_info.preco - prod_info.custo_unit).round(2)
    prod_info["margem_pct_unitaria"] = (
        prod_info.margem_unitaria / prod_info.preco).round(4)
    cli = (df[["CLIENTE", "ESTADO"]].drop_duplicates()
           .rename(columns={"CLIENTE": "cliente", "ESTADO": "estado"})
           .sort_values("cliente"))
    datas = pd.date_range("2022-01-01", "2023-12-31", freq="D")
    cal = pd.DataFrame({
        "data": datas.strftime("%Y-%m-%d"), "dia": datas.day,
        "mes": datas.month, "ano": datas.year,
        "ano_mes": datas.strftime("%Y-%m"),
        "trimestre": datas.quarter,
        "nome_mes": [MESES[m - 1] for m in datas.month],
        "mes_ano_rotulo": [f"{MESES[m-1]}/{str(y)[2:]}"
                           for m, y in zip(datas.month, datas.year)],
        "dia_semana_num": datas.dayofweek + 1,
    })
    for nome, tab in [("fato_vendas", fato), ("dim_produto", prod_info),
                      ("dim_cliente_estado", cli), ("dim_calendario", cal)]:
        tab.to_csv(MODELO / f"{nome}.csv", index=False, encoding="utf-8-sig",
                   sep=";", decimal=",")
        print(f"  modelo/{nome}.csv: {len(tab)} linhas")


# ---------------------------------------------------------------- métricas
def metricas(df):
    ano = df.groupby("ANO").agg(venda=("VENDA", "sum"), margem=("MARGEM", "sum"),
                                 qtd=("QTD", "sum"), registros=("VENDA", "size"))
    ano["margem_pct"] = ano.margem / ano.venda * 100
    mensal = (df.assign(mes=df.DATA.dt.to_period("M").dt.to_timestamp())
              .groupby("mes").agg(venda=("VENDA", "sum"), margem=("MARGEM", "sum")))
    mensal["mm3"] = mensal.venda.rolling(3).mean()
    produto = (df.groupby(["CODIGO_PRODUTO", "FAMILIA PRODUTO"])
               .agg(venda=("VENDA", "sum"), margem=("MARGEM", "sum"),
                    qtd=("QTD", "sum"), preco=("PRECO", "first"))
               .reset_index())
    produto["margem_pct"] = produto.margem / produto.venda * 100
    produto["part_margem"] = produto.margem / produto.margem.sum() * 100
    produto = produto.sort_values("margem", ascending=False)
    produto["acum_margem"] = produto.part_margem.cumsum()
    familia = df.pivot_table(index="FAMILIA PRODUTO", columns="ANO",
                             values="VENDA", aggfunc="sum")
    familia["var_pct"] = (familia[2023] / familia[2022] - 1) * 100
    cliente = (df.groupby(["CLIENTE", "ESTADO"])
               .agg(venda=("VENDA", "sum"), margem=("MARGEM", "sum"),
                    registros=("VENDA", "size")).reset_index())
    cliente["part"] = cliente.venda / cliente.venda.sum() * 100
    cliente["ticket"] = cliente.venda / cliente.registros
    cliente = cliente.sort_values("venda", ascending=False)
    cli_ano = df.pivot_table(index="CLIENTE", columns="ANO",
                             values="VENDA", aggfunc="sum")
    cli_ano["var_pct"] = (cli_ano[2023] / cli_ano[2022] - 1) * 100
    estado = (df.groupby("ESTADO").agg(venda=("VENDA", "sum"),
                                        registros=("VENDA", "size"),
                                        clientes=("CLIENTE", "nunique"))
              .assign(ticket=lambda d: d.venda / d.registros)
              .sort_values("ticket", ascending=False))
    m = {
        "ano": ano, "mensal": mensal, "produto": produto, "familia": familia,
        "cliente": cliente, "cli_ano": cli_ano, "estado": estado,
        "venda": df.VENDA.sum(), "margem": df.MARGEM.sum(),
        "margem_pct": df.MARGEM.sum() / df.VENDA.sum() * 100,
        "qtd": int(df.QTD.sum()), "registros": len(df),
        "ticket_medio": df.VENDA.mean(), "ticket_mediano": df.VENDA.median(),
        "yoy": (ano.loc[2023, "venda"] / ano.loc[2022, "venda"] - 1) * 100,
        "top3_margem": produto.head(3).part_margem.sum(),
        "maior_cliente_part": cliente.part.max(),
        "clientes_queda": int((cli_ano.var_pct < 0).sum()),
    }
    print(f"  YoY {pct(m['yoy'])} | top3 margem {pct(m['top3_margem'])} | "
          f"ticket médio {brl(m['ticket_medio'])} mediano {brl(m['ticket_mediano'])}")
    return m


# ------------------------------------------------------------------- SVG
def svg_barras(rotulos, valores, cor=APOIO, largura=640, altura=300,
               formato=lambda v: num(v), cor2=None, valores2=None):
    vmax = max(max(valores), max(valores2) if valores2 else 0) * 1.18
    base, topo, esq = altura - 34, 26, 8
    n = len(rotulos)
    passo = (largura - esq * 2) / n
    partes = [f'<svg viewBox="0 0 {largura} {altura}" role="img">']
    partes.append(f'<line x1="{esq}" y1="{base}" x2="{largura-esq}" y2="{base}" '
                  f'stroke="{APOIO}" stroke-width="1"/>')
    for i, (r, v) in enumerate(zip(rotulos, valores)):
        x = esq + i * passo
        if valores2:
            for j, (vv, cc) in enumerate([(v, cor), (valores2[i], cor2)]):
                h = (base - topo) * vv / vmax
                bx = x + 4 + j * (passo - 8) / 2
                partes.append(f'<rect x="{bx:.1f}" y="{base-h:.1f}" '
                              f'width="{(passo-8)/2-2:.1f}" height="{h:.1f}" '
                              f'rx="3" fill="{cc}"/>')
            rot_val = formato(valores2[i])
        else:
            h = (base - topo) * v / vmax
            partes.append(f'<rect x="{x+5:.1f}" y="{base-h:.1f}" '
                          f'width="{passo-10:.1f}" height="{h:.1f}" rx="3" fill="{cor}"/>')
            rot_val = formato(v)
        partes.append(f'<text x="{x+passo/2:.1f}" y="{base-h-6:.1f}" '
                      f'text-anchor="middle" font-size="11" font-weight="600" '
                      f'fill="{TEXTO}">{html.escape(rot_val)}</text>')
        partes.append(f'<text x="{x+passo/2:.1f}" y="{base+18}" '
                      f'text-anchor="middle" font-size="11" fill="{TEXTO}">'
                      f'{html.escape(str(r))}</text>')
    partes.append("</svg>")
    return "".join(partes)


def svg_barras_h(rotulos, valores, cor=APOIO, largura=640, altura=340,
                 formato=lambda v: num(v)):
    vmax = max(valores) * 1.22
    esq, dir_ = 92, 86
    passo = (altura - 16) / len(rotulos)
    partes = [f'<svg viewBox="0 0 {largura} {altura}" role="img">']
    for i, (r, v) in enumerate(zip(rotulos, valores)):
        y = 8 + i * passo
        w = (largura - esq - dir_) * v / vmax
        partes.append(f'<text x="{esq-8}" y="{y+passo/2+4:.1f}" text-anchor="end" '
                      f'font-size="11" fill="{TEXTO}">{html.escape(str(r))}</text>')
        partes.append(f'<rect x="{esq}" y="{y+3:.1f}" width="{w:.1f}" '
                      f'height="{passo-8:.1f}" rx="3" fill="{cor}"/>')
        partes.append(f'<text x="{esq+w+6:.1f}" y="{y+passo/2+4:.1f}" '
                      f'font-size="11" font-weight="600" fill="{TEXTO}">'
                      f'{html.escape(formato(v))}</text>')
    partes.append("</svg>")
    return "".join(partes)


def svg_linha_mensal(mensal, largura=920, altura=320):
    vals, mm = mensal.venda.values, mensal.mm3.values
    vmax, vmin = vals.max() * 1.12, 0
    esq, dir_, topo, base = 14, 14, 30, altura - 36
    xs = np.linspace(esq, largura - dir_, len(vals))
    ys = base - (base - topo) * (vals - vmin) / (vmax - vmin)
    passo = (largura - esq - dir_) / len(vals)
    partes = [f'<svg viewBox="0 0 {largura} {altura}" role="img">',
              f'<line x1="{esq}" y1="{base}" x2="{largura-dir_}" y2="{base}" '
              f'stroke="{APOIO}"/>']
    for x, y, v in zip(xs, ys, vals):
        partes.append(f'<rect x="{x-passo*0.32:.1f}" y="{y:.1f}" '
                      f'width="{passo*0.64:.1f}" height="{base-y:.1f}" rx="2" '
                      f'fill="{APOIO}" opacity="0.88"/>')
    pts = " ".join(f"{x:.1f},{base-(base-topo)*v/vmax:.1f}"
                   for x, v in zip(xs, mm) if not np.isnan(v))
    partes.append(f'<polyline points="{pts}" fill="none" stroke="{DESTAQUE}" '
                  f'stroke-width="2.6"/>')
    for i, (x, d) in enumerate(zip(xs, mensal.index)):
        if i % 2 == 0:
            partes.append(f'<text x="{x:.1f}" y="{base+19}" text-anchor="middle" '
                          f'font-size="10.5" fill="{TEXTO}">'
                          f'{MESES[d.month-1]}/{str(d.year)[2:]}</text>')
    partes.append(f'<text x="{esq}" y="16" font-size="11.5" fill="{TEXTO}">'
                  f'Barras: receita do mês · Linha âmbar: média móvel de 3 meses</text>')
    partes.append("</svg>")
    return "".join(partes)


# ------------------------------------------------------------------- HTML
def card(rotulo, valor, detalhe):
    return (f'<div class="card"><div class="card-rotulo">{rotulo}</div>'
            f'<div class="card-valor">{valor}</div>'
            f'<div class="card-detalhe">{detalhe}</div></div>')


def painel(titulo, svg, leitura):
    return (f'<section class="painel"><h2>{titulo}</h2>{svg}'
            f'<p class="leitura">{leitura}</p></section>')


def gerar_html(m):
    ano, prod, fam = m["ano"], m["produto"], m["familia"]
    cli, est = m["cliente"], m["estado"]
    filtros = ('<div class="filtros"><span>Segmentadores (layout):</span>'
               '<button class="ativo">Ano: 2022 · 2023</button>'
               '<button>Família: todas</button><button>Cliente: todos</button></div>')
    rodape = ('<footer>Base didática simulada da Escola DNC — produtos e clientes '
              'genéricos, nenhum dado real de empresa. Réplica visual do dashboard '
              'Power BI (Fase 4 da cadeia Excel → SQL → Python → Power BI → HTML); '
              'números calculados sobre os dados tratados, conferência diferença '
              'zero contra as Fases 1–3.</footer>')

    p1 = f"""
    <div class="cards">
      {card("Receita total (2022–2023)", brl_mi(m['venda']),
            f"{brl(m['venda'])} · {pct(m['yoy'])} em 2023 vs. 2022")}
      {card("Margem total", brl_mi(m['margem']),
            f"{pct(m['margem_pct'])} da receita · 61,70% → 61,06%")}
      {card("Quantidade vendida", num(m['qtd']),
            f"{num(m['registros'])} registros em 24 meses")}
      {card("Ticket por registro", brl(m['ticket_medio']),
            f"mediano {brl(m['ticket_mediano'])} — a média superestima o típico")}
    </div>
    {painel("Receita mensal e média móvel — estabilidade, sem sazonalidade clara",
            svg_linha_mensal(m['mensal']),
            "A receita cresceu " + pct(m['yoy']) + " em 2023, mas a margem % caiu de "
            "61,70% para 61,06%: vendeu mais, lucrou proporcionalmente menos. "
            "Não há mês forte que se repita entre os anos para planejar escala.")}
    <div class="grade2">
    {painel("Receita por família: 2022 × 2023",
            svg_barras(list(fam.index), list(fam[2022]), APOIO,
                       valores2=list(fam[2023]), cor2=DESTAQUE,
                       formato=lambda v: brl_mi(v)),
            "O crescimento veio de uma família só: FAMILIA_1 " +
            pct(fam.loc['FAMILIA_1', 'var_pct']) + "; FAMILIA_2 " +
            pct(fam.loc['FAMILIA_2', 'var_pct']) + ".")}
    {painel("Receita e margem por ano",
            svg_barras([str(a) for a in ano.index], list(ano.venda), APOIO,
                       valores2=list(ano.margem), cor2=DESTAQUE,
                       formato=lambda v: brl_mi(v)),
            "Barras: receita (azul) e margem (âmbar). Margem % de " +
            pct(ano.loc[2022, 'margem_pct']) + " em 2022 e " +
            pct(ano.loc[2023, 'margem_pct']) + " em 2023.")}
    </div>"""

    top = prod.head(10)
    p2 = f"""
    <div class="cards">
      {card("Concentração da margem", pct(m['top3_margem']),
            "nos 3 produtos líderes (COD_6, COD_3, COD_1)")}
      {card("Maior margem absoluta", prod.iloc[0].CODIGO_PRODUTO,
            f"{brl_mi(prod.iloc[0].margem)} · {pct(prod.iloc[0].part_margem)} da margem")}
      {card("Maior margem %", prod.loc[prod.margem_pct.idxmax(), 'CODIGO_PRODUTO'],
            pct(prod.margem_pct.max()) + " — sem liderar o total")}
      {card("Produtos no mix", str(len(prod)), "preço e custo únicos por SKU")}
    </div>
    {painel("Margem absoluta por produto — o risco é de portfólio",
            svg_barras_h(list(top.CODIGO_PRODUTO), list(top.margem),
                         formato=lambda v: brl_mi(v)),
            "Os 3 primeiros somam " + pct(m['top3_margem']) + " da margem. "
            "Produto caro lucra no total, mas rende menos em percentual: "
            "correlação preço × margem % de −0,56 (Fase 3).")}
    <div class="grade2">
    {painel("Margem % por produto",
            svg_barras(list(prod.CODIGO_PRODUTO), list(prod.margem_pct),
                       DESTAQUE, formato=lambda v: pct(v, 0)),
            "COD_9 e COD_10 têm a maior margem %; COD_6 e COD_3, a menor "
            "(50,0%) — e lideram a margem absoluta.")}
    {painel("Participação acumulada na margem",
            svg_barras(list(prod.CODIGO_PRODUTO), list(prod.acum_margem),
                       APOIO, formato=lambda v: pct(v, 0)),
            "Metade da margem vem de 3 de 10 produtos: proteger o mix "
            "importa mais que proteger um cliente específico.")}
    </div>"""

    cli_top = cli.head(10)
    est_top = est.head(8)
    p3 = f"""
    <div class="cards">
      {card("Maior cliente", pct(m['maior_cliente_part'], 1) + " da receita",
            "carteira diluída: 15 clientes, sem concentração")}
      {card("Clientes em queda", f"{m['clientes_queda']} de 15",
            "em 2023, apesar do crescimento total de " + pct(m['yoy']))}
      {card("Qualidade sinalizada", "24 + 3 pares",
            "linhas QTD = 0 e duplicidades mantidas e marcadas")}
      {card("Impacto das duplicidades", brl(6223.44),
            "0,09% da receita se as cópias fossem removidas")}
    </div>
    <div class="grade2">
    {painel("Receita por cliente (top 10)",
            svg_barras_h(list(cli_top.CLIENTE), list(cli_top.venda),
                         formato=lambda v: brl_mi(v)),
            "Nenhum cliente passa de " + pct(m['maior_cliente_part'], 1) +
            " da receita. O risco de concentração está no produto, não na carteira.")}
    {painel("Ticket médio por estado (top 8) — leitura com ressalva",
            svg_barras_h(list(est_top.index), list(est_top.ticket), DESTAQUE,
                         formato=lambda v: brl(v, 0)),
            "Quase todo estado tem um único cliente: ticket de estado ≈ ticket "
            "do cliente. Ranking geográfico aqui reflete o cliente, não a região.")}
    </div>
    {painel("Variação de receita por cliente: 2022 → 2023",
            svg_barras(list(m['cli_ano'].sort_values('var_pct').index),
                       list(m['cli_ano'].sort_values('var_pct').var_pct),
                       APOIO, formato=lambda v: pct(v, 0)),
            "A média de " + pct(m['yoy']) + " esconde dispersão de " +
            pct(m['cli_ano'].var_pct.min(), 1) + " a " +
            pct(m['cli_ano'].var_pct.max(), 1) + " entre clientes.")}"""

    doc = f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Vendas 2022–2023 — Dashboard Power BI (réplica visual)</title>
<style>
*{{box-sizing:border-box}} body{{margin:0;background:{FUNDO};color:{TEXTO};
font-family:"Segoe UI",system-ui,Arial,sans-serif}}
header{{background:{FUNDO};color:{TEXTO};padding:22px 32px 16px;border-bottom:3px solid {DESTAQUE}}}
header h1{{margin:0;font-size:26px}} header p{{margin:6px 0 0;opacity:.85;font-size:14px}}
nav{{display:flex;gap:8px;padding:14px 32px 0;flex-wrap:wrap}}
nav button{{border:2px solid {APOIO};background:transparent;color:{TEXTO};
padding:8px 16px;border-radius:999px;font-weight:600;cursor:pointer;font-size:14px}}
nav button.ativo{{background:{DESTAQUE};color:{FUNDO}}}
main{{padding:18px 32px 8px;max-width:1280px;margin:auto}}
.pagina{{display:none}} .pagina.ativa{{display:block}}
.filtros{{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:16px;
font-size:13px;color:{TEXTO}}}
.filtros button{{border:1px solid {APOIO};background:{FUNDO};border-radius:6px;
padding:6px 12px;color:{TEXTO};font-size:13px}}
.filtros button.ativo{{border-color:{DESTAQUE};color:{DESTAQUE};font-weight:700}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));
gap:14px;margin-bottom:14px}}
.card{{background:{FUNDO};border:1px solid {APOIO};border-top:5px solid {DESTAQUE};border-radius:10px;
padding:16px 18px;box-shadow:0 1px 4px rgba(0,0,0,.35)}}
.card-rotulo{{font-size:12.5px;text-transform:uppercase;letter-spacing:.06em;color:{TEXTO};
font-weight:700}} .card-valor{{font-size:32px;font-weight:800;margin:6px 0 4px}}
.card-detalhe{{font-size:13px;color:{DESTAQUE}}}
.painel{{background:{FUNDO};border:1px solid {APOIO};border-radius:10px;padding:18px 20px;margin-bottom:14px;
box-shadow:0 1px 4px rgba(0,0,0,.35)}}
.painel h2{{margin:0 0 10px;font-size:17px}} .painel svg{{width:100%;height:auto}}
.leitura{{margin:10px 0 0;font-size:14px;line-height:1.5;color:{TEXTO}}}
.grade2{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}
@media(max-width:860px){{.grade2{{grid-template-columns:1fr}}}}
footer{{padding:10px 32px 26px;font-size:12.5px;color:{TEXTO};max-width:1280px;
margin:auto;line-height:1.5}}
@media print{{nav,.filtros{{display:none}} .pagina{{display:block;
page-break-after:always}}}}
</style></head><body>
<header><h1>Vendas 2022–2023 · Receita, margem e concentração</h1>
<p>Dashboard da Fase 4 (Power BI) — réplica visual fiel, 3 páginas, dados tratados das Fases 1–3</p></header>
<nav>
<button class="ativo" onclick="mostrar(0,this)">1 · Visão Geral</button>
<button onclick="mostrar(1,this)">2 · Produtos e Margem</button>
<button onclick="mostrar(2,this)">3 · Clientes e Operação</button>
</nav>
<main>
<div class="pagina ativa">{filtros}{p1}</div>
<div class="pagina">{filtros}{p2}</div>
<div class="pagina">{filtros}{p3}</div>
</main>{rodape}
<script>
function mostrar(i,btn){{document.querySelectorAll('.pagina').forEach(
(p,j)=>p.classList.toggle('ativa',i===j));
document.querySelectorAll('nav button').forEach(b=>b.classList.remove('ativo'));
btn.classList.add('ativo');}}
</script></body></html>"""
    (DASH / "index.html").write_text(doc, encoding="utf-8")
    print("  dashboard/index.html gerado")


# ------------------------------------------------------------------ prints
plt.rcParams.update({"figure.facecolor": FUNDO, "axes.facecolor": FUNDO,
                     "savefig.facecolor": FUNDO, "text.color": TEXTO,
                     "axes.edgecolor": APOIO, "axes.labelcolor": TEXTO,
                     "xtick.color": TEXTO, "ytick.color": TEXTO,
                     "font.family": "DejaVu Sans"})


def cabecalho(fig, titulo, subtitulo):
    fig.patches.append(plt.Rectangle((0, 0.905), 1, 0.095,
                                     transform=fig.transFigure,
                                     facecolor=APOIO, zorder=-1))
    fig.text(0.03, 0.962, titulo, color=TEXTO, fontsize=21, fontweight="bold",
             va="center")
    fig.text(0.03, 0.925, subtitulo, color=TEXTO, fontsize=11.5, va="center")


def rodape(fig):
    fig.text(0.03, 0.018, "Base didática simulada da Escola DNC — produtos e "
             "clientes genéricos. Réplica visual do dashboard Power BI (Fase 4); "
             "números calculados sobre os dados tratados.",
             fontsize=9, color=TEXTO)


def cards_mpl(fig, itens, y=0.815):
    n = len(itens)
    for i, (rot, val, det) in enumerate(itens):
        x = 0.03 + i * (0.94 / n)
        w = 0.94 / n - 0.012
        fig.patches.append(plt.Rectangle((x, y - 0.055), w, 0.085,
                                         transform=fig.transFigure,
                                         facecolor=FUNDO, edgecolor=APOIO))
        fig.patches.append(plt.Rectangle((x, y + 0.024), w, 0.006,
                                         transform=fig.transFigure,
                                         facecolor=DESTAQUE))
        fig.text(x + 0.012, y + 0.012, rot.upper(), fontsize=8.5, color=TEXTO,
                 fontweight="bold", va="top")
        fig.text(x + 0.012, y - 0.008, val, fontsize=19, fontweight="bold",
                 va="top")
        fig.text(x + 0.012, y - 0.040, det, fontsize=8.8, color=DESTAQUE,
                 va="top", wrap=True)


def eixo_moeda(ax, eixo="y"):
    fmt = mticker.FuncFormatter(lambda v, _: "R$ " + f"{v/1e6:.2f}".replace(".", ",") + " mi")
    (ax.yaxis if eixo == "y" else ax.xaxis).set_major_formatter(fmt)


def gerar_prints(m):
    ano, prod, fam, cli, est = (m["ano"], m["produto"], m["familia"],
                                m["cliente"], m["estado"])
    # Página 1
    fig = plt.figure(figsize=(16, 9))
    cabecalho(fig, "Vendas 2022–2023 · Visão Geral",
              "Receita, margem e estabilidade mensal — Fase 4 (Power BI)")
    cards_mpl(fig, [
        ("Receita total", brl_mi(m["venda"]), f"+{pct(m['yoy'])} em 2023 vs. 2022"),
        ("Margem total", brl_mi(m["margem"]), f"{pct(m['margem_pct'])} · 61,70% → 61,06%"),
        ("Quantidade", num(m["qtd"]), f"{num(m['registros'])} registros · 24 meses"),
        ("Ticket médio", brl(m["ticket_medio"], 0),
         f"mediano {brl(m['ticket_mediano'], 0)}")])
    ax = fig.add_axes([0.045, 0.40, 0.91, 0.30])
    mensal = m["mensal"]
    ax.bar(mensal.index, mensal.venda, width=24, color=APOIO, label="Receita do mês")
    ax.plot(mensal.index, mensal.mm3, color=DESTAQUE, lw=2.6,
            label="Média móvel (3 meses)")
    ax.set_title("Receita mensal estável, sem sazonalidade clara", loc="left",
                 fontweight="bold")
    eixo_moeda(ax); ax.legend(frameon=False, fontsize=9)
    ax.tick_params(labelsize=9)
    ax2 = fig.add_axes([0.045, 0.09, 0.44, 0.24])
    x = np.arange(len(fam))
    ax2.bar(x - 0.2, fam[2022], 0.4, color=APOIO, label="2022")
    ax2.bar(x + 0.2, fam[2023], 0.4, color=DESTAQUE, label="2023")
    ax2.set_xticks(x, fam.index); eixo_moeda(ax2); ax2.legend(frameon=False, fontsize=9)
    ax2.set_title("Receita por família: crescimento de uma família só",
                  loc="left", fontweight="bold", fontsize=11)
    ax3 = fig.add_axes([0.545, 0.09, 0.41, 0.24])
    x = np.arange(len(ano))
    ax3.bar(x - 0.2, ano.venda, 0.4, color=APOIO, label="Receita")
    ax3.bar(x + 0.2, ano.margem, 0.4, color=DESTAQUE, label="Margem")
    ax3.set_xticks(x, [str(a) for a in ano.index]); eixo_moeda(ax3)
    ax3.legend(frameon=False, fontsize=9)
    ax3.set_title("Receita e margem por ano", loc="left", fontweight="bold",
                  fontsize=11)
    rodape(fig)
    fig.savefig(PRINTS / "01-visao-geral.png", dpi=200)
    plt.close(fig)

    # Página 2
    fig = plt.figure(figsize=(16, 9))
    cabecalho(fig, "Vendas 2022–2023 · Produtos e Margem",
              "Concentração da margem e economia do mix — Fase 4 (Power BI)")
    cards_mpl(fig, [
        ("Top 3 na margem", pct(m["top3_margem"]), "COD_6, COD_3 e COD_1"),
        ("Maior margem", prod.iloc[0].CODIGO_PRODUTO,
         f"{brl_mi(prod.iloc[0].margem)} · {pct(prod.iloc[0].part_margem)}"),
        ("Maior margem %", prod.loc[prod.margem_pct.idxmax(), "CODIGO_PRODUTO"],
         pct(prod.margem_pct.max())),
        ("Mix", f"{len(prod)} produtos", "preço/custo únicos por SKU")])
    ax = fig.add_axes([0.07, 0.38, 0.88, 0.32])
    top = prod.iloc[::-1]
    ax.barh(top.CODIGO_PRODUTO, top.margem, color=APOIO)
    for i, v in enumerate(top.margem):
        ax.text(v * 1.01, i, brl_mi(v), va="center", fontsize=9, fontweight="bold")
    eixo_moeda(ax, "x"); ax.set_xlim(0, top.margem.max() * 1.18)
    ax.set_title("Margem absoluta por produto — o risco é de portfólio",
                 loc="left", fontweight="bold")
    ax2 = fig.add_axes([0.045, 0.09, 0.44, 0.22])
    ax2.bar(prod.CODIGO_PRODUTO, prod.margem_pct, color=DESTAQUE)
    ax2.set_ylabel("Margem %")
    ax2.set_title("Margem % por produto", loc="left", fontweight="bold", fontsize=11)
    ax2.tick_params(labelsize=8.5)
    ax3 = fig.add_axes([0.545, 0.09, 0.41, 0.22])
    ax3.bar(prod.CODIGO_PRODUTO, prod.acum_margem, color=APOIO)
    ax3.axhline(50, color=DESTAQUE, ls="--", lw=1.4)
    ax3.set_ylabel("% acumulado")
    ax3.set_title("Participação acumulada na margem", loc="left",
                  fontweight="bold", fontsize=11)
    ax3.tick_params(labelsize=8.5)
    rodape(fig)
    fig.savefig(PRINTS / "02-produtos-e-margem.png", dpi=200)
    plt.close(fig)

    # Página 3
    fig = plt.figure(figsize=(16, 9))
    cabecalho(fig, "Vendas 2022–2023 · Clientes e Operação",
              "Carteira diluída, dispersão do crescimento e qualidade — Fase 4 (Power BI)")
    cards_mpl(fig, [
        ("Maior cliente", pct(m["maior_cliente_part"], 1), "da receita · sem concentração"),
        ("Clientes em queda", f"{m['clientes_queda']} de 15",
         f"apesar dos +{pct(m['yoy'])} do total"),
        ("Qualidade", "24 + 3 pares", "QTD = 0 e duplicidades sinalizadas"),
        ("Duplicidades", brl(6223.44, 0), "0,09% da receita")])
    ax = fig.add_axes([0.075, 0.40, 0.40, 0.30])
    top = cli.head(10).iloc[::-1]
    ax.barh(top.CLIENTE, top.venda, color=APOIO)
    eixo_moeda(ax, "x")
    ax.set_title("Receita por cliente (top 10)", loc="left", fontweight="bold",
                 fontsize=11)
    ax.tick_params(labelsize=9)
    ax2 = fig.add_axes([0.60, 0.40, 0.355, 0.30])
    etop = est.head(8).iloc[::-1]
    ax2.barh(etop.index, etop.ticket, color=DESTAQUE)
    ax2.set_title("Ticket médio por estado (top 8) — 1 cliente/estado",
                  loc="left", fontweight="bold", fontsize=11)
    ax2.tick_params(labelsize=9)
    ax3 = fig.add_axes([0.045, 0.09, 0.91, 0.24])
    var = m["cli_ano"].sort_values("var_pct")
    cores = [ALERTA if v < 0 else APOIO for v in var.var_pct]
    ax3.bar(var.index, var.var_pct, color=cores)
    ax3.axhline(0, color=TEXTO, lw=1)
    ax3.set_ylabel("Variação %")
    ax3.set_title("Variação de receita por cliente 2022 → 2023 — a média esconde quem caiu",
                  loc="left", fontweight="bold", fontsize=11)
    ax3.tick_params(labelsize=8.5)
    rodape(fig)
    fig.savefig(PRINTS / "03-clientes-e-operacao.png", dpi=200)
    plt.close(fig)
    print("  prints/ 3 PNGs gerados (matplotlib, 3200×1800)")


if __name__ == "__main__":
    df = carregar()
    conferir(df)
    exportar_modelo(df)
    m = metricas(df)
    gerar_html(m)
    gerar_prints(m)
    print("Fase 4: pacote gerado em", AQUI)
