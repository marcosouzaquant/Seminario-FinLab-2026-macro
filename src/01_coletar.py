"""Etapa 1: coleta das séries novas do estudo de Macro (as de mercado vêm da cópia do projeto Quant).

Uso:  python src/01_coletar.py

- Focus (BCB, ExpectativasMercadoAnuais): IPCA, Selic, Câmbio, PIB Total, Resultado primário e Dívida bruta do
  governo geral; horizontes do ano da eleição e do ano seguinte; de outubro do ano anterior ao fim do ano eleitoral
  (2026: até a data de corte).
- SGS 13762: Dívida bruta do governo geral, % do PIB (mensal).
- Ipeadata JPM366_EMBI366: EMBI+ Brasil (pontos-base). A série termina em 2024: serve só para 2014, 2018 e 2022.
Os arquivos brutos não são editados depois de baixados.
"""
from __future__ import annotations

import json
import time
from urllib.parse import quote

import requests

import comum as C

FOCUS_IND = ["IPCA", "Selic", "Câmbio", "PIB Total", "Resultado primário", "Dívida bruta do governo geral"]
URL_FOCUS = "https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais"


def baixar(url: str, tentativas: int = 3) -> requests.Response:
    for i in range(tentativas):
        try:
            r = requests.get(url, timeout=180)
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            if i == tentativas - 1:
                raise
            print(f"  nova tentativa ({e.__class__.__name__})")
            time.sleep(3 * (i + 1))


def coletar_focus() -> None:
    pasta = C.BRUTOS / "bcb_focus"
    pasta.mkdir(parents=True, exist_ok=True)
    for ano in C.ANOS_ELEICAO:
        ini, fim = f"{ano - 1}-10-01", (str(C.DATA_CORTE) if ano == 2026 else f"{ano}-12-31")
        total = []
        for ind in FOCUS_IND:
            for h in (ano, ano + 1):
                filtro = (f"Indicador eq '{ind}' and DataReferencia eq '{h}' and baseCalculo eq 0 "
                          f"and Data ge '{ini}' and Data le '{fim}'")
                v = baixar(f"{URL_FOCUS}?$format=json&$top=20000&$filter={quote(filtro)}").json()["value"]
                if not v:
                    if ind in ("IPCA", "Selic", "Câmbio", "PIB Total"):
                        raise RuntimeError(f"Focus sem dados: {ind} {h}")
                    print(f"  sem dados no Focus: {ind} {h} (lacuna registrada)")
                total += v
        (pasta / f"focus_{ano}.json").write_text(json.dumps(total, ensure_ascii=False), encoding="utf-8")
        print(f"Focus {ano} ({ini} a {fim}): {len(total)} obs.")
    C.registrar_fonte(
        fonte_id="BCB_FOCUS", instituicao="Banco Central do Brasil (Sistema de Expectativas de Mercado)",
        serie="ExpectativasMercadoAnuais, base de cálculo 0: " + ", ".join(FOCUS_IND) + "; horizontes t e t+1",
        url=URL_FOCUS, arquivo_original="dados/brutos/bcb_focus/focus_AAAA.json", inicio="2013-10-01",
        fim=str(C.DATA_CORTE), unidade="% (IPCA, Selic, PIB), R$/US$ (câmbio), % do PIB (primário, dívida)",
        tratamento="Mediana por data de coleta; a data é a de referência do boletim (o Focus de segunda usa a sexta anterior)")


def coletar_sgs() -> None:
    pasta = C.BRUTOS / "bcb_sgs"
    pasta.mkdir(parents=True, exist_ok=True)
    url = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.13762/dados?formato=json&dataInicial=01/01/2013"
    v = baixar(url).json()
    (pasta / "sgs_13762_dbgg.json").write_text(json.dumps(v), encoding="utf-8")
    print(f"SGS 13762: {len(v)} obs., última {v[-1]}")
    C.registrar_fonte(fonte_id="BCB_SGS_13762", instituicao="Banco Central do Brasil (SGS)",
                      serie="Série 13762: Dívida bruta do governo geral (metodologia 2008), % do PIB", url=url,
                      arquivo_original="dados/brutos/bcb_sgs/sgs_13762_dbgg.json", inicio="2013-01-01",
                      fim=v[-1]["data"], unidade="% do PIB", tratamento="Mensal; sem tratamento")


def coletar_embi() -> None:
    pasta = C.BRUTOS / "ipeadata"
    pasta.mkdir(parents=True, exist_ok=True)
    url = "http://www.ipeadata.gov.br/api/odata4/ValoresSerie(SERCODIGO='JPM366_EMBI366')"
    v = baixar(url).json()["value"]
    (pasta / "embi_brasil.json").write_text(json.dumps(v), encoding="utf-8")
    print(f"EMBI+: {len(v)} obs., {v[0]['VALDATA'][:10]} a {v[-1]['VALDATA'][:10]}")
    C.registrar_fonte(fonte_id="IPEA_EMBI", instituicao="Ipeadata (fonte original: JP Morgan)",
                      serie="JPM366_EMBI366: EMBI+ Risco-Brasil", url=url,
                      arquivo_original="dados/brutos/ipeadata/embi_brasil.json", inicio=v[0]["VALDATA"][:10],
                      fim=v[-1]["VALDATA"][:10], unidade="pontos-base",
                      tratamento="Série encerrada em 2024: usada só para 2014, 2018 e 2022")


if __name__ == "__main__":
    C.preparar_ssl()
    coletar_focus()
    coletar_sgs()
    coletar_embi()
