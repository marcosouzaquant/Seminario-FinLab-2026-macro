"""Configuração compartilhada do estudo de Macro: datas, caminhos, rede e registro de fontes.

A base de mercado (PTAX, Tesouro, DI, Focus t+1, calendários) é uma cópia congelada do projeto Quant
(Seminario-FinLab, coleta de 10/12/2026, corte 27/11/2026), registrada em dados/metadados/manifesto_copia_quant.csv.
"""
from __future__ import annotations

import csv
import datetime as dt
import ssl
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

ANOS_ELEICAO = [2014, 2018, 2022, 2026]
DATA_CORTE = dt.date(2026, 11, 27)
FUSO = ZoneInfo("America/Sao_Paulo")

RAIZ = Path(__file__).resolve().parents[1]
BASE_QUANT = RAIZ / "dados" / "base_quant"
BRUTOS = RAIZ / "dados" / "brutos"
TRATADOS = RAIZ / "dados" / "tratados"
METADADOS = RAIZ / "dados" / "metadados"
TABELAS = RAIZ / "resultados" / "tabelas"
FIGURAS = RAIZ / "resultados" / "figuras"
for _p in (BRUTOS, TRATADOS, METADADOS, TABELAS, FIGURAS):
    _p.mkdir(parents=True, exist_ok=True)


def agora_iso() -> str:
    return dt.datetime.now(FUSO).isoformat(timespec="seconds")


def preparar_ssl() -> None:
    """Usa o repositório de certificados do Windows (necessário nesta máquina), com verificação ligada."""
    try:
        import truststore

        truststore.inject_into_ssl()
    except ImportError:
        pass


CAMPOS_FONTES = ["fonte_id", "instituicao", "serie", "url", "arquivo_original", "coletado_em", "inicio", "fim",
                 "unidade", "tratamento"]


def registrar_fonte(**kw) -> None:
    caminho = METADADOS / "fontes.csv"
    linhas = []
    if caminho.exists():
        with caminho.open(encoding="utf-8", newline="") as f:
            linhas = [r for r in csv.DictReader(f) if r["fonte_id"] != kw["fonte_id"]]
    kw.setdefault("coletado_em", agora_iso())
    linhas.append({c: kw.get(c, "") for c in CAMPOS_FONTES})
    linhas.sort(key=lambda r: r["fonte_id"])
    with caminho.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS_FONTES)
        w.writeheader()
        w.writerows(linhas)


def eventos() -> pd.DataFrame:
    """Os 8 turnos: rótulo, ano, turno, votação (domingo) e t0 (primeiro pregão após a votação)."""
    cal = pd.read_csv(BASE_QUANT / "calendario_eventos.csv", parse_dates=["data", "pregao_afetado"])
    e = cal[cal["categoria"] == "eleicao"].copy()
    e["ano"] = e["evento"].str.extract(r"(\d{4})").astype(int)
    e["turno"] = e["evento"].str.extract(r"(\d)º turno").astype(int)
    e["rotulo"] = e["ano"].astype(str) + " T" + e["turno"].astype(str)
    return e[["rotulo", "ano", "turno", "data", "pregao_afetado"]].rename(
        columns={"data": "votacao", "pregao_afetado": "t0"}).sort_values("t0").reset_index(drop=True)


def pregoes() -> pd.DatetimeIndex:
    return pd.DatetimeIndex(sorted(pd.read_csv(BASE_QUANT / "calendario_pregoes.csv", parse_dates=["data"]).data))


def br(x: float, casas: int = 1, sinal: bool = False) -> str:
    s = f"{x:+,.{casas}f}" if sinal else f"{x:,.{casas}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".").replace("-", "−")
