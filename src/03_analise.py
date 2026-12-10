"""Etapa 3: análise do estudo de Macro (Q1 a Q4 e perspectivas condicionais).

Uso:  python src/03_analise.py

Q1 Preços: variação no t0 (fechamento de t0−1 → t0) de PTAX (retorno log, %), Tesouro e DI (p.b.) e EMBI+ (p.b.);
   z = variação ÷ σ̂(t0 | t0−1) de um GJR-GARCH(1,1) com erros t, estimado com 750 pregões até t0−1
   (2014: os pregões disponíveis desde jan/2013, cerca de 440);
   posição de |variação| entre todos os pregões de 2013 a 2026 (descritivo).
Q2 Expectativas: revisão da mediana do Focus da sexta antes da votação para a sexta seguinte; z = revisão ÷ desvio
   das revisões semanais desde outubro do ano anterior até a semana anterior ao 1º turno.
Q3 Regra de Taylor: revisão da Selic esperada (fim do ano t+1) contra φ × revisão do IPCA esperado (t+1), φ = 1,5
   (Taylor, 1993), sensibilidade 1,0 e 2,0, da sexta antes do 2º turno até 4 semanas depois (2026: até 27/11).
Q4 Persistência: fração da variação do t0 que permanece 23 pregões depois (de 26/10 a 27/11/2026) e decomposição
   do prefixado de 3 anos em juro real e inflação implícita.
Perspectivas: dinâmica da dívida bruta, Δd = d·(r − g)/(1 + g) − s, em cenários de juro real (premissas explícitas).
Saídas em resultados/tabelas/.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from arch import arch_model

import comum as C

warnings.filterwarnings("ignore")
N_EST = 750
N_MIN = 400  # 2014: a base começa em jan/2013, então a estimação usa os pregões disponíveis (≥ 400)
SERIES = {  # nome: (coluna, tipo, rótulo)
    "ptax": ("ptax_venda", "log", "PTAX venda (R$/US$)"),
    "pre_1a": ("pre_1a", "pb", "Prefixado 1 ano"),
    "pre_3a": ("pre_3a", "pb", "Prefixado 3 anos"),
    "real_3a": ("real_3a", "pb", "Juro real 3 anos (IPCA+)"),
    "real_5a": ("real_5a", "pb", "Juro real 5 anos (IPCA+)"),
    "impl_3a": ("implicita_3a", "pb", "Inflação implícita 3 anos"),
    "di_f28": ("DI1F28", "pb", "DI1 jan/28"),
    "di_f31": ("DI1F31", "pb", "DI1 jan/31"),
    "ibov": ("ibov", "log", "Ibovespa"),
}
FOCUS = [("IPCA", 1), ("Selic", 1), ("Câmbio", 1), ("PIB Total", 1), ("Resultado primário", 1),
         ("Dívida bruta do governo geral", 1), ("IPCA", 0), ("Selic", 0)]  # (indicador, horizonte relativo)


def variacoes(m: pd.DataFrame) -> pd.DataFrame:
    out = {}
    for k, (col, tipo, _) in SERIES.items():
        s = m[col]
        out[k] = 100 * np.log(s).diff() if tipo == "log" else 100 * s.diff()
    return pd.DataFrame(out)


def gjr(y: pd.Series):
    return arch_model(y, mean="Constant", vol="GARCH", p=1, o=1, q=1, dist="t", rescale=False).fit(
        disp="off", options={"maxiter": 500})


def q1_precos(m, dv, ev, embi) -> pd.DataFrame:
    linhas = []
    dembi = embi.set_index("data")["embi_pb"].diff()
    for k, (col, tipo, rot) in list(SERIES.items()) + [("embi", ("embi_pb", "pb", "EMBI+ Brasil"))]:
        s = (dembi if k == "embi" else dv[k]).dropna()
        hist = s.abs()
        for e in ev.itertuples():
            if e.t0 not in s.index or len(s.loc[:e.t0]) < N_MIN + 1:
                continue
            antes = s.loc[:e.t0].iloc[:-1].iloc[-N_EST:]
            r = gjr(antes)
            sig = float(np.sqrt(r.forecast(horizon=1, reindex=False).variance.iloc[-1, 0]))
            x = s.loc[e.t0]
            i0 = s.index.get_loc(e.t0)
            x01 = s.iloc[i0:i0 + 2].sum()
            lin = {"serie": k, "rotulo": rot, "evento": e.rotulo, "ano": e.ano, "turno": e.turno,
                   "unidade": "%" if tipo == "log" else "p.b.", "n_estimacao": len(antes), "var_t0": x, "var_0_1": x01, "sigma_prev": sig,
                   "z": x / sig, "convergiu": r.convergence_flag == 0,
                   "posicao_desde_2013": int((hist.loc["2013":] > abs(x)).sum() + 1),
                   "n_pregoes_desde_2013": int(hist.loc["2013":].shape[0])}
            if k != "embi":
                lin["nivel_t-1"] = m[col].iloc[m.index.get_loc(e.t0) - 1]
                lin["nivel_t0"] = m[col].loc[e.t0]
            linhas.append(lin)
        print(f"Q1 {k}: ok")
    return pd.DataFrame(linhas)


def sexta_antes(datas: pd.DatetimeIndex, d: pd.Timestamp) -> pd.Timestamp:
    return datas[datas <= d][-1]


def q2_focus(f: pd.DataFrame, ev) -> pd.DataFrame:
    linhas = []
    for e in ev.itertuples():
        t1 = ev[(ev.ano == e.ano) & (ev.turno == 1)].iloc[0]
        for ind, hrel in FOCUS:
            g = f[(f.indicador == ind) & (f.horizonte == e.ano + hrel)].set_index("data")["mediana"].sort_index()
            if g.empty:
                continue
            datas = g.index
            d0 = sexta_antes(datas, e.votacao - pd.Timedelta(days=2))
            d1 = sexta_antes(datas, e.votacao + pd.Timedelta(days=5))
            d4 = sexta_antes(datas, e.votacao + pd.Timedelta(days=26))
            # revisões semanais (sexta a sexta) antes da semana do 1º turno: base do desvio-padrão
            sem = g[g.index.dayofweek == 4]
            base = sem[sem.index <= t1.votacao - pd.Timedelta(days=9)].diff().dropna()
            sd = base.std()
            linhas.append({"evento": e.rotulo, "ano": e.ano, "turno": e.turno, "indicador": ind,
                           "horizonte": e.ano + hrel, "h": f"t+{hrel}" if hrel else "t", "data_antes": d0.date(),
                           "data_depois": d1.date(), "antes": g.loc[d0], "depois_1s": g.loc[d1], "rev_1s": g.loc[d1] - g.loc[d0],
                           "depois_4s": g.loc[d4], "rev_4s": g.loc[d4] - g.loc[d0], "dp_rev_semanal": sd,
                           "n_base": len(base), "z_1s": (g.loc[d1] - g.loc[d0]) / sd if sd > 0 else np.nan})
    return pd.DataFrame(linhas)


def q3_taylor(f: pd.DataFrame, ev) -> pd.DataFrame:
    linhas = []
    for e in ev[ev.turno == 2].itertuples():
        def serie(ind):
            return f[(f.indicador == ind) & (f.horizonte == e.ano + 1)].set_index("data")["mediana"].sort_index()
        s, p = serie("Selic"), serie("IPCA")
        d0 = sexta_antes(s.index, e.votacao - pd.Timedelta(days=2))
        d1 = min(sexta_antes(s.index, e.votacao + pd.Timedelta(days=33)), s.index.max())
        ds, dp = s.loc[d1] - s.loc[d0], p.asof(d1) - p.asof(d0)
        linhas.append({"evento": e.rotulo, "data_antes": d0.date(), "data_depois": d1.date(),
                       "selic_antes": s.loc[d0], "selic_depois": s.loc[d1], "ipca_antes": p.asof(d0),
                       "ipca_depois": p.asof(d1), "rev_selic_pp": ds, "rev_ipca_pp": dp,
                       **{f"taylor_phi{str(phi).replace('.', '_')}": phi * dp for phi in (1.0, 1.5, 2.0)},
                       "excesso_phi1_5": ds - 1.5 * dp})
    return pd.DataFrame(linhas)


def q4_persistencia(m, dv, ev) -> tuple[pd.DataFrame, pd.DataFrame]:
    e26 = ev[ev.rotulo == "2026 T2"].iloc[0]
    idx = m.index
    h = idx.get_loc(pd.Timestamp(C.DATA_CORTE)) - idx.get_loc(e26.t0)  # pregões de 26/10 a 27/11
    linhas = []
    for e in ev[ev.turno == 2].itertuples():
        i0 = idx.get_loc(e.t0)
        for k, (col, tipo, rot) in SERIES.items():
            a, b, c = m[col].iloc[i0 - 1], m[col].iloc[i0], m[col].iloc[i0 + h]
            if pd.isna(a) or pd.isna(b) or pd.isna(c):
                continue
            f = (lambda x, y: 100 * np.log(y / x)) if tipo == "log" else (lambda x, y: 100 * (y - x))
            linhas.append({"evento": e.rotulo, "serie": k, "rotulo": rot, "h_pregoes": h, "data_fim": idx[i0 + h].date(),
                           "var_t0": f(a, b), "var_acum": f(a, c), "fracao_mantida": f(a, c) / f(a, b)})
    per = pd.DataFrame(linhas)
    # decomposição do prefixado de 3 anos (aproximação: Δpre ≈ Δreal + Δimplícita), 2026
    dec = []
    for e in ev[ev.ano == 2026].itertuples():
        i0 = idx.get_loc(e.t0)
        for nome, j in [("t0", i0), ("até 27/11", idx.get_loc(pd.Timestamp(C.DATA_CORTE)))]:
            if e.turno == 1 and nome != "t0":
                continue
            d = {c: 100 * (m[c].iloc[j] - m[c].iloc[i0 - 1]) for c in ("pre_3a", "real_3a", "implicita_3a")}
            dec.append({"evento": e.rotulo, "janela": nome, **d})
    return per, pd.DataFrame(dec)


def eventos_concorrentes(m) -> pd.DataFrame:
    datas = {"2026-10-28": "Fed mantém juros (decisão à tarde)", "2026-10-29": "1º pregão após a decisão do Fed",
             "2026-11-05": "1º pregão após o Copom (Selic mantida em 13,75%)",
             "2026-11-11": "Pacote fiscal apresentado à CMO", "2026-11-12": "1º pregão após o pacote fiscal"}
    out = []
    for d, ev in datas.items():
        t = pd.Timestamp(d)
        if t not in m.index:
            continue
        i = m.index.get_loc(t)
        out.append({"data": d, "evento": ev, "ptax_%": 100 * np.log(m.ptax_venda.iloc[i] / m.ptax_venda.iloc[i - 1]),
                    "pre_3a_pb": 100 * (m.pre_3a.iloc[i] - m.pre_3a.iloc[i - 1]),
                    "impl_3a_pb": 100 * (m.implicita_3a.iloc[i] - m.implicita_3a.iloc[i - 1])})
    return pd.DataFrame(out)


def perspectivas(f, dbgg) -> pd.DataFrame:
    corte = pd.Timestamp(C.DATA_CORTE)
    d0 = float(dbgg.valor.iloc[-1])
    def foc(ind, h):
        s = f[(f.indicador == ind) & (f.horizonte == h)].set_index("data")["mediana"].sort_index()
        return float(s.asof(corte))
    g, s_prim = foc("PIB Total", 2027), foc("Resultado primário", 2027)
    selic, ipca = foc("Selic", 2027), foc("IPCA", 2027)
    r_focus = ((1 + selic / 100) / (1 + ipca / 100) - 1) * 100
    linhas = []
    for nome, r in [("Juro real de 5% a.a.", 5.0), ("Juro real de 6% a.a.", 6.0), ("Juro real de 7% a.a.", 7.0),
                    ("Selic real do Focus (fim de 2027)", r_focus)]:
        p_estab = d0 * (r - g) / (100 + g)
        linhas.append({"cenario": nome, "juro_real": r, "pib_2027": g, "primario_focus_2027": s_prim, "divida_inicial": d0,
                       "data_divida": str(dbgg.data.iloc[-1].date()), "primario_que_estabiliza": p_estab,
                       "var_divida_pp": p_estab - s_prim, "selic_focus_2027": selic, "ipca_focus_2027": ipca})
    return pd.DataFrame(linhas)


def main() -> None:
    m = pd.read_csv(C.TRATADOS / "mercado_diario.csv", parse_dates=["data"], index_col="data")
    f = pd.read_csv(C.TRATADOS / "focus_macro.csv", parse_dates=["data"])
    dbgg = pd.read_csv(C.TRATADOS / "dbgg.csv", parse_dates=["data"])
    embi = pd.read_csv(C.TRATADOS / "embi.csv", parse_dates=["data"])
    ev = C.eventos()
    dv = variacoes(m)
    q1 = q1_precos(m, dv, ev, embi)
    q1.to_csv(C.TABELAS / "q1_precos_z.csv", index=False, float_format="%.4f")
    q2 = q2_focus(f, ev)
    q2.to_csv(C.TABELAS / "q2_focus_revisoes.csv", index=False, float_format="%.4f")
    q3 = q3_taylor(f, ev)
    q3.to_csv(C.TABELAS / "q3_taylor.csv", index=False, float_format="%.4f")
    per, dec = q4_persistencia(m, dv, ev)
    per.to_csv(C.TABELAS / "q4_persistencia.csv", index=False, float_format="%.4f")
    dec.to_csv(C.TABELAS / "q4_decomposicao_pre3a.csv", index=False, float_format="%.2f")
    conc = eventos_concorrentes(m)
    conc.to_csv(C.TABELAS / "q4_eventos_concorrentes.csv", index=False, float_format="%.3f")
    pers = perspectivas(f, dbgg)
    pers.to_csv(C.TABELAS / "p1_divida_cenarios.csv", index=False, float_format="%.3f")
    pd.options.display.width = 250
    print(q1[q1.ano == 2026][["serie", "evento", "var_t0", "sigma_prev", "z", "posicao_desde_2013", "convergiu"]].round(2).to_string(index=False))
    print(q1.pivot_table(index="serie", columns="evento", values="z").round(1).to_string())
    print(q2[q2.turno == 2][["evento", "indicador", "h", "antes", "depois_1s", "rev_1s", "rev_4s", "z_1s", "n_base"]].round(2).to_string(index=False))
    print(q3.round(2).to_string(index=False))
    print(per.pivot_table(index="serie", columns="evento", values="fracao_mantida").round(2).to_string())
    print(dec.to_string(index=False)); print(conc.round(2).to_string(index=False)); print(pers.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
