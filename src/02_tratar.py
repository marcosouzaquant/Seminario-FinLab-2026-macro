"""Etapa 2: monta as bases tratadas do estudo de Macro.

Uso:  python src/02_tratar.py

Saídas em dados/tratados/:
- mercado_diario.csv: um pregão por linha (calendário do Ibovespa), com PTAX venda, Tesouro (prefixado 1, 2 e 3
  anos; real 3 e 5 anos; inflação implícita de 3 anos), DI1 (último negócio, MT5, desde dez/2021), Ibovespa,
  Selic meta e controles externos (S&P 500, VIX, Brent).
- focus_macro.csv: mediana do Focus por indicador, horizonte e data (base de cálculo 0).
- dbgg.csv: dívida bruta do governo geral, % do PIB (mensal).
- embi.csv: EMBI+ Brasil, pontos-base (até jul/2024).
"""
from __future__ import annotations

import json

import pandas as pd

import comum as C


def mercado() -> pd.DataFrame:
    idx = C.pregoes()
    idx = idx[idx <= pd.Timestamp(C.DATA_CORTE)]
    q = C.BASE_QUANT
    ptax = pd.read_csv(q / "ptax.csv", parse_dates=["data"]).set_index("data")["ptax_venda"]
    tes = pd.read_csv(q / "juros_tesouro.csv", parse_dates=["data"]).set_index("data").drop(columns="fonte_id")
    fut = pd.read_csv(q / "futuros_diarios.csv", parse_dates=["data"])
    di = fut[fut.ativo.str.startswith("DI1")].pivot(index="data", columns="ativo", values="fechamento")
    ind = pd.read_csv(q / "indices_diarios.csv", parse_dates=["data"])
    ibov = ind[ind.indice == "IBOV"].set_index("data")["fechamento_pontos"].rename("ibov")
    selic = pd.read_csv(q / "selic_meta.csv", parse_dates=["data"]).set_index("data")["valor"].rename("selic_meta")
    ctrl = pd.read_csv(q / "controles_externos.csv", parse_dates=["data"]).set_index("data")
    m = pd.concat([ptax, tes, di, ibov, selic, ctrl], axis=1).reindex(idx)
    m.index.name = "data"
    return m


def focus() -> pd.DataFrame:
    linhas = []
    for ano in C.ANOS_ELEICAO:
        for v in json.loads((C.BRUTOS / "bcb_focus" / f"focus_{ano}.json").read_text(encoding="utf-8")):
            linhas.append({"indicador": v["Indicador"], "horizonte": int(v["DataReferencia"]), "data": v["Data"],
                           "mediana": v["Mediana"], "media": v["Media"], "desvio": v["DesvioPadrao"],
                           "n": v["numeroRespondentes"]})
    f = pd.DataFrame(linhas).drop_duplicates(["indicador", "horizonte", "data"])
    return f.sort_values(["indicador", "horizonte", "data"])


def main() -> None:
    m = mercado()
    m.to_csv(C.TRATADOS / "mercado_diario.csv", float_format="%.6f")
    f = focus()
    f.to_csv(C.TRATADOS / "focus_macro.csv", index=False, float_format="%.4f")
    d = pd.DataFrame(json.loads((C.BRUTOS / "bcb_sgs" / "sgs_13762_dbgg.json").read_text()))
    d["data"] = pd.to_datetime(d["data"], dayfirst=True)
    d["valor"] = d["valor"].astype(float)
    d.to_csv(C.TRATADOS / "dbgg.csv", index=False)
    e = pd.DataFrame(json.loads((C.BRUTOS / "ipeadata" / "embi_brasil.json").read_text()))
    e = pd.DataFrame({"data": pd.to_datetime(e["VALDATA"].str[:10]), "embi_pb": e["VALVALOR"]}).dropna()
    e.to_csv(C.TRATADOS / "embi.csv", index=False)
    # validação mínima: cobertura nas datas de evento
    ev = C.eventos()
    falt = {c: [r.rotulo for r in ev.itertuples() if pd.isna(m[c].get(r.t0))] for c in
            ["ptax_venda", "pre_1a", "pre_2a", "pre_3a", "real_3a", "implicita_3a"]}
    print("mercado:", m.shape, m.index.min().date(), "→", m.index.max().date())
    print("faltantes no t0:", {k: v for k, v in falt.items() if v} or "nenhum")
    print("focus:", f.shape, sorted(f.indicador.unique()))
    print("dbgg:", d.data.max().date(), d.valor.iloc[-1], "| embi:", e.data.min().date(), "→", e.data.max().date())


if __name__ == "__main__":
    main()
