"""Etapa 4: figuras da apresentação (PNG 200 dpi + SVG), desenhadas no tamanho em que aparecem no slide
(1 polegada = 100 px do slide de 1920 × 1080).

Uso:  python src/04_figuras.py   (depois de 02 e 03)
Saídas em resultados/figuras/.
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

import comum as C

INK, TXT2, GRADE, NEUTRO = "#14213D", "#4A5568", "#E3E7EC", "#9AA6BA"
AZUL, LARANJA, ESCURO_LAR = "#1F6FD1", "#E8692A", "#C2410C"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 16, "text.color": INK, "axes.labelcolor": TXT2,
                     "axes.labelsize": 16, "xtick.color": TXT2, "ytick.color": TXT2, "xtick.labelsize": 15,
                     "ytick.labelsize": 15, "axes.edgecolor": GRADE, "axes.grid": True, "grid.color": GRADE,
                     "grid.linewidth": 1, "axes.spines.top": False, "axes.spines.right": False,
                     "legend.frameon": False, "legend.fontsize": 15, "svg.fonttype": "none"})
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
DATAS_EV = [("2026-10-05", "1º turno", ESCURO_LAR, "right"), ("2026-10-26", "2º turno", ESCURO_LAR, "right"),
            ("2026-10-29", "Fed", NEUTRO, "left"), ("2026-11-05", "Copom", NEUTRO, "left"),
            ("2026-11-12", "Pacote fiscal", NEUTRO, "left")]


def br(x, casas=1, sinal=False):
    return C.br(x, casas, sinal)


def salvar(fig, nome):
    fig.savefig(C.FIGURAS / f"{nome}.png", dpi=200, facecolor="white")
    fig.savefig(C.FIGURAS / f"{nome}.svg", facecolor="white")
    plt.close(fig)
    print(nome)


def fmt_data(ax):
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonthday=[1, 15]))
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
        lambda x, _: f"{mdates.num2date(x).day:02d}/{MESES[mdates.num2date(x).month - 1]}"))


def linhas_eventos(ax, rotulo=True):
    y0, y1 = ax.get_ylim()
    if rotulo:  # faixa livre no topo para os rótulos dos eventos
        y1 = y1 + 0.30 * (y1 - y0)
        ax.set_ylim(y0, y1)
    for d, r, cor, lado in DATAS_EV:
        t = pd.Timestamp(d)
        ax.axvline(t, color=cor, lw=1.6 if cor == ESCURO_LAR else 1.2, ls="-" if cor == ESCURO_LAR else ":")
        if rotulo:
            ax.text(t, y1, f" {r} " if lado == "left" else f"{r} ", rotation=90, va="top", ha=lado,
                    fontsize=12.5, color=TXT2,
                    bbox=dict(facecolor="white", edgecolor="none", pad=1, alpha=0.85))


def precos_2026(m):
    s = m.loc["2026-09-01":str(C.DATA_CORTE)]
    fig, axs = plt.subplots(1, 2, figsize=(16.64, 5.6))
    fig.subplots_adjust(left=0.06, right=0.975, top=0.86, bottom=0.12, wspace=0.18)
    ax = axs[0]
    ax.plot(s.index, s.ptax_venda, color=INK, lw=2.2)
    ax.set_title(r"Câmbio: PTAX venda, R\$/US\$", loc="left", fontsize=17, color=INK, pad=12)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: br(v, 2)))
    ax = axs[1]
    for col, cor, rot in [("pre_3a", INK, "Prefixado 3 anos"), ("real_3a", AZUL, "Real 3 anos"),
                          ("implicita_3a", LARANJA, "Implícita 3 anos")]:
        ax.plot(s.index, s[col], color=cor, lw=2.2, label=rot)
    ax.set_title("Juros do Tesouro, % ao ano", loc="left", fontsize=17, color=INK, pad=12)
    ax.legend(loc="center left", bbox_to_anchor=(0.0, 0.50), fontsize=13.5)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: br(v, 0)))
    for ax in axs:
        fmt_data(ax)
        ax.grid(axis="x", visible=False)
        linhas_eventos(ax)
    salvar(fig, "g01_precos_2026")


def heatmap_z(q1):
    ordem = [("ptax", "PTAX (câmbio)"), ("pre_1a", "Prefixado 1 ano"), ("pre_3a", "Prefixado 3 anos"),
             ("real_3a", "Juro real 3 anos"), ("real_5a", "Juro real 5 anos"), ("impl_3a", "Inflação implícita 3a"),
             ("ibov", "Ibovespa (contexto)")]
    turnos = ["2014 T1", "2014 T2", "2018 T1", "2018 T2", "2022 T1", "2022 T2", "2026 T1", "2026 T2"]
    z = q1.pivot_table(index="serie", columns="evento", values="z").reindex(index=[o[0] for o in ordem], columns=turnos)
    fig, ax = plt.subplots(figsize=(11.4, 6.0))
    fig.subplots_adjust(left=0.24, right=0.99, top=0.9, bottom=0.08)
    cmap = LinearSegmentedColormap.from_list("div", ["#1F6FD1", "#F4F6F9", "#C2410C"])
    ax.imshow(z.values, cmap=cmap, norm=TwoSlopeNorm(0, -22, 22), aspect="auto")
    for i in range(z.shape[0]):
        for j in range(z.shape[1]):
            v = z.values[i, j]
            ax.text(j, i, br(v, 1, True), ha="center", va="center", fontsize=14.5,
                    color="white" if abs(v) > 11 else INK, fontweight="bold" if abs(v) > 6 else "normal")
    ax.set_xticks(range(len(turnos)), [t.replace(" T", "\n") + "º" for t in turnos], fontsize=14)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(ordem)), [o[1] for o in ordem], fontsize=14.5)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    ax.axvline(5.5, color="white", lw=4)
    salvar(fig, "g02_heatmap_z")


def focus_2026(f):
    itens = [("IPCA", 2027, "IPCA de 2027, %", 2), ("Selic", 2027, "Selic no fim de 2027, % a.a.", 2),
             ("Câmbio", 2027, r"Câmbio no fim de 2027, R\$/US\$", 2), ("PIB Total", 2027, "PIB de 2027, %", 2)]
    fig, axs = plt.subplots(1, 4, figsize=(16.64, 5.6))
    fig.subplots_adjust(left=0.045, right=0.985, top=0.84, bottom=0.12, wspace=0.36)
    for ax, (ind, h, tit, cs) in zip(axs, itens):
        s = f[(f.indicador == ind) & (f.horizonte == h)].set_index("data")["mediana"].sort_index().loc["2026-08-01":]
        ax.step(s.index, s.values, where="post", color=INK, lw=2.4)
        ax.set_title(tit, loc="left", fontsize=15.5, color=INK, pad=10)
        ax.xaxis.set_major_locator(mdates.MonthLocator())
        ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: MESES[mdates.num2date(x).month - 1]))
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _, cs=cs: br(v, cs)))
        ax.grid(axis="x", visible=False)
        for d, cor in [("2026-10-04", ESCURO_LAR), ("2026-10-25", ESCURO_LAR)]:
            ax.axvline(pd.Timestamp(d), color=cor, lw=1.4)
        ax.annotate(f"27/11: {br(s.iloc[-1], cs)}", (s.index[-1], s.iloc[-1]), xytext=(-4, 10 if ind != "PIB Total" else -14),
                    textcoords="offset points", ha="right", va="bottom" if ind != "PIB Total" else "top", fontsize=13,
                    color=INK, fontweight="bold", bbox=dict(facecolor="white", edgecolor="none", pad=1))
        ax.margins(y=0.12)
    salvar(fig, "g03_focus_2026")


def taylor(q3):
    fig, ax = plt.subplots(figsize=(11.4, 6.0))
    fig.subplots_adjust(left=0.09, right=0.98, top=0.86, bottom=0.12)
    x = np.arange(len(q3))
    ax.bar(x - 0.2, q3.rev_selic_pp, width=0.38, color=INK, label="Revisão da Selic esperada (fim de t+1)")
    ax.bar(x + 0.2, q3.taylor_phi1_5, width=0.38, color=NEUTRO, label="Regra de Taylor: 1,5 × revisão do IPCA esperado (t+1)")
    for xi, a, b in zip(x, q3.rev_selic_pp, q3.taylor_phi1_5):
        ax.text(xi - 0.2, a + (0.03 if a >= 0 else -0.03), br(a, 2, True), ha="center", va="bottom" if a >= 0 else "top", fontsize=14)
        ax.text(xi + 0.2, b + (0.03 if b >= 0 else -0.03), br(b, 2, True), ha="center", va="bottom" if b >= 0 else "top", fontsize=14, color=TXT2)
    ax.set_xticks(x, [f"{r[:4]}\n2º turno" for r in q3.evento])
    ax.axhline(0, color=TXT2, lw=1.2)
    ax.set_ylabel("pontos percentuais")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: br(v, 1)))
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", bbox_to_anchor=(0, 1.16), ncol=1, fontsize=14)
    salvar(fig, "g04_taylor")


def decomposicao(dec):
    rot = {("2026 T1", "t0"): "1º turno\n05/10", ("2026 T2", "t0"): "2º turno\n26/10", ("2026 T2", "até 27/11"): "Acumulado\n23/10 → 27/11"}
    d = dec.copy()
    d["r"] = [rot[(a, b)] for a, b in zip(d.evento, d.janela)]
    fig, ax = plt.subplots(figsize=(11.4, 6.0))
    fig.subplots_adjust(left=0.1, right=0.98, top=0.86, bottom=0.14)
    x = np.arange(len(d))
    w = 0.26
    for k, (col, cor, nome) in enumerate([("pre_3a", INK, "Prefixado 3 anos"), ("real_3a", AZUL, "Juro real 3 anos"),
                                          ("implicita_3a", LARANJA, "Inflação implícita 3 anos")]):
        ax.bar(x + (k - 1) * w, d[col], width=w * 0.95, color=cor, label=nome)
        for xi, v in zip(x, d[col]):
            ax.text(xi + (k - 1) * w, v + (6 if v >= 0 else -6), br(v, 0, True), ha="center",
                    va="bottom" if v >= 0 else "top", fontsize=13.5)
    ax.axhline(0, color=TXT2, lw=1.2)
    ax.set_xticks(x, d.r)
    ax.set_ylabel("pontos-base (1 bp = 0,01 p.p.)")
    ax.grid(axis="x", visible=False)
    ax.set_ylim(min(d[["pre_3a", "real_3a", "implicita_3a"]].min()) - 40, max(d[["pre_3a", "real_3a", "implicita_3a"]].max()) + 40)
    ax.legend(loc="upper left", bbox_to_anchor=(0, 1.15), ncol=3, fontsize=14)
    salvar(fig, "g05_decomposicao")


def divida(p):
    fig, ax = plt.subplots(figsize=(11.4, 6.0))
    fig.subplots_adjust(left=0.27, right=0.95, top=0.86, bottom=0.12)
    y = np.arange(len(p))[::-1]
    ax.barh(y, p.primario_que_estabiliza, color=INK, height=0.55)
    for yi, v in zip(y, p.primario_que_estabiliza):
        ax.text(v + 0.08, yi, br(v, 1) + "%", va="center", fontsize=15)
    s = p.primario_focus_2027.iloc[0]
    ax.axvline(s, color=ESCURO_LAR, lw=2)
    ax.text(s + 0.08, y.max() + 0.55, f"Primário esperado para 2027 (Focus): {br(s, 1)}% do PIB", color=ESCURO_LAR, fontsize=14,
            bbox=dict(facecolor="white", edgecolor="none", pad=2))
    ax.axvline(0, color=TXT2, lw=1.2)
    nomes = [c if "Focus" not in c else f"Selic real do Focus\n({br(r, 1)}% a.a.)" for c, r in zip(p.cenario, p.juro_real)]
    ax.set_yticks(y, nomes, fontsize=15)
    ax.set_xlabel("Resultado primário que estabiliza a dívida, % do PIB")
    ax.set_ylim(-0.6, len(p) - 0.1)
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: br(v, 0)))
    salvar(fig, "g06_divida")


def dbgg(d):
    """Dívida bruta do governo geral (SGS 13762), mensal, com os meses das eleições marcados."""
    fig, ax = plt.subplots(figsize=(16.64, 4.3))
    fig.subplots_adjust(left=0.05, right=0.97, top=0.86, bottom=0.14)
    ax.plot(d.index, d.valor, color=INK, lw=2.4)
    for a in C.ANOS_ELEICAO:
        t = pd.Timestamp(f"{a}-10-01")
        if t in d.index:
            v = d.loc[t, "valor"]
            ax.axvline(t, color=ESCURO_LAR, lw=1.4, ls=":")
            ax.plot(t, v, "o", color=ESCURO_LAR, ms=9, zorder=3)
            ax.annotate(f"out/{a}: {br(v, 1)}", (t, v), xytext=(-8, -16 if a == 2022 else 12), textcoords="offset points", ha="right",
                        va="top" if a == 2022 else "bottom",
                        fontsize=14, color=INK, fontweight="bold", bbox=dict(facecolor="white", edgecolor="none", pad=1))
    ax.set_title("Dívida bruta do governo geral, % do PIB (mensal)", loc="left", fontsize=17, color=INK, pad=12)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: br(v, 0)))
    ax.xaxis.set_major_locator(mdates.YearLocator(2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.grid(axis="x", visible=False)
    ax.margins(x=0.01, y=0.18)
    salvar(fig, "g07_dbgg")


def main():
    m = pd.read_csv(C.TRATADOS / "mercado_diario.csv", parse_dates=["data"], index_col="data")
    f = pd.read_csv(C.TRATADOS / "focus_macro.csv", parse_dates=["data"])
    T = C.TABELAS
    precos_2026(m)
    heatmap_z(pd.read_csv(T / "q1_precos_z.csv"))
    focus_2026(f)
    taylor(pd.read_csv(T / "q3_taylor.csv"))
    decomposicao(pd.read_csv(T / "q4_decomposicao_pre3a.csv"))
    divida(pd.read_csv(T / "p1_divida_cenarios.csv"))
    dbgg(pd.read_csv(C.TRATADOS / "dbgg.csv", parse_dates=["data"], index_col="data"))


if __name__ == "__main__":
    main()
