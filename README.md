# Seminário FinLab 2026/2 — Macroeconomia e Indicadores Macroeconômicos

Base de dados e código do grupo para o I Seminário FinLab Contexto Econômico-Financeiro (2026/2). O estudo trata da revisão de preços e de expectativas macroeconômicas (câmbio, curva de juros, inflação implícita, Focus, regra de Taylor e dívida pública) após as eleições de 2026, em comparação com as eleições de 2014, 2018 e 2022.

Conteúdo educativo. Não é recomendação de investimento e não expressa posição política. Não citamos candidatos nem partidos: o resultado eleitoral entra como uma data em que uma informação nova chegou ao mercado.

## Pergunta de pesquisa

> O resultado do 2º turno de 2026 esteve associado a uma revisão anormal dos preços e das expectativas macroeconômicas, em comparação com 2014, 2018 e 2022? Quanto dessa revisão persistiu até 27/11/2026?

| Questão | O que mede |
|---|---|
| Q1 · Preços | Câmbio (PTAX), DI e Tesouro (prefixado, IPCA+ e inflação implícita) se moveram de forma anormal no t0, frente à oscilação prevista na véspera? |
| Q2 · Expectativas | A revisão semanal do Focus (IPCA, Selic, câmbio, PIB, primário e dívida bruta) após a votação foi anormal frente às revisões típicas? |
| Q3 · Regra de Taylor | A Selic esperada subiu mais do que 1,5 vez a revisão da inflação esperada, o que indicaria um prêmio adicional? |
| Q4 · Persistência | Quanto do movimento de 26/10 permaneceu até 27/11, e o que houve nos eventos concorrentes (Fed, Copom, pacote fiscal)? |
| Perspectivas | Com as premissas do Focus, que resultado primário estabiliza a dívida bruta? |

O **t0** é o primeiro pregão após a votação, que ocorre no domingo. Em 2026, foi 05/10 no 1º turno e 26/10 no 2º turno. Os resultados mostram associações temporais com uma data de informação, não relações causais.

## Método

- **Choque padronizado dos preços (Q1):** z = variação no t0 ÷ σ̂(t0 | t0−1). O desvio σ̂ vem de um GJR-GARCH(1,1) com erros t (pacote `arch`), estimado com 750 pregões até t0−1. Em 2014, a série disponível é mais curta, e o modelo usa de 410 a 451 pregões (mínimo de 400). Câmbio e Ibovespa entram em retorno log (%); taxas, em pontos-base (bp).
- **Revisões do Focus (Q2):** mediana da sexta-feira antes da votação contra a da sexta seguinte. O z é a revisão ÷ o desvio-padrão das revisões semanais de outubro do ano anterior até a semana antes do 1º turno. Cada boletim é lido pela data de referência: o boletim de segunda usa os dados da sexta anterior.
- **Regra de Taylor (Q3):** compara a revisão da Selic esperada para o ano seguinte com φ × a revisão do IPCA esperado, com φ = 1,5 (Taylor, 1993) e sensibilidade em 1,0 e 2,0. A janela vai da sexta antes do 2º turno até 4 semanas depois (em 2026, até 27/11).
- **Decomposição e persistência (Q4):** o prefixado de 3 anos é separado em juro real (IPCA+) e inflação implícita = (1 + pré) ÷ (1 + real) − 1. A persistência é a variação de 23/10 a 27/11 ÷ a variação no t0 (22 pregões).
- **Dinâmica da dívida:** o primário que estabiliza a dívida é p* = d · (r − g) ÷ (1 + g), com a dívida de out/2026, o PIB de 2027 do Focus e juros reais de 5%, 6%, 7% e a Selic real do Focus. Usa a Selic como custo médio da dívida, o que é uma simplificação.

## Principais resultados

| Medida | 2º turno de 2026 | Eleições de 2014 a 2022 |
|---|---|---|
| z da PTAX no t0 | +14,6 (+8,8% log) | de −4,6 a +2,5 |
| z do prefixado de 3 anos | +21,6 (+275 bp) | de −3,7 a +0,2 |
| Juro real / inflação implícita de 3 anos no t0 | +141 bp / +117 bp | — |
| Focus 2027 na semana: IPCA, Selic, câmbio, PIB | +0,43; +0,75; +0,25; −0,12 | revisões próximas de zero |
| Selic esperada × 1,5 × IPCA esperado | +1,25 × +1,28 (excesso ≈ 0) | excesso de −0,09 a +0,28 |
| Mantido até 27/11 | PTAX 109%, Ibovespa 100%, implícita 61%, prefixado 36%, juro real 16% | — |
| Primário que estabiliza a dívida | 3,4% a 5,4% do PIB (Focus 2027: −0,4%) | — |

Em PTAX, prefixados, juro real de 3 anos e inflação implícita, o movimento de 26/10/2026 foi o maior desde 2013. As tabelas completas estão em `resultados/tabelas/`.

**Limitações:**
- O estudo mede associação, não causa.
- A amostra é de 4 eleições.
- O z do Focus é sensível ao desvio-padrão pequeno das revisões.
- O DI está pelo último negócio, não pelo ajuste.
- O Tesouro Direto suspendeu as negociações às 10h de 26/10; o estudo usa a taxa da manhã.
- O EMBI+ público termina em 30/07/2024 e não tem cotação em 31/10/2022.

## Gerar a base e os resultados

Requer Python 3.10+ (testado em 3.13, Windows 11) com `pandas`, `numpy`, `matplotlib`, `arch`, `requests` e `truststore`.

```bash
python src/01_coletar.py      # Focus (API do BCB), SGS 13762 e EMBI+ (Ipeadata) em dados/brutos/
python src/02_tratar.py       # bases tratadas em dados/tratados/
python src/03_analise.py      # Q1 a Q4 e perspectivas em resultados/tabelas/
python src/04_figuras.py      # figuras (PNG e SVG) em resultados/figuras/
```

No Windows, defina `PYTHONIOENCODING=utf-8` se o console mostrar erro de codificação ao imprimir.

`src/05_render.py` e `src/06_pptx.py` geram o PDF e o PowerPoint da apresentação a partir da fonte HTML do deck. Essa fonte não está neste repositório. Esses dois scripts usam o Google Chrome e, para o PowerPoint, os pacotes `python-pptx`, `lxml` e `Pillow`.

**Certificados SSL:** na máquina de origem, o Python não reconhecia a cadeia de certificados. O código usa o repositório do Windows (`truststore`) e mantém a verificação ligada.

## Base reaproveitada do grupo de Análise Quantitativa

As séries de mercado são uma cópia congelada da base do grupo de Análise Quantitativa e Técnica: [seminario-finlab-2026](https://github.com/marcosouzaquant/seminario-finlab-2026), coleta de 10/12/2026 com data de corte de 27/11/2026. Essas séries são PTAX, Tesouro, DI futuro, Selic, CDI, Ibovespa, controles externos e calendários. A cópia está em `dados/base_quant/`, e o hash SHA-256 de cada arquivo copiado está em `dados/metadados/manifesto_copia_quant.csv`.

A base também foi conferida com a planilha validada pelo grupo de Macro na Semana 1. Por exemplo, a PTAX de 26/10/2026 é 5,5007; o DI1 jan/28 fechou com último negócio a 14,905% (ajuste de 14,822%); e o DI1 jan/31, a 15,240% (ajuste de 15,277%).

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `dados/base_quant/` | Cópia congelada da base do grupo Quant (CSV) e a ficha das fontes (`fontes_quant.csv`) |
| `dados/brutos/` | Downloads originais, nunca editados: Focus por eleição (`bcb_focus/`), SGS 13762 (`bcb_sgs/`), EMBI+ (`ipeadata/`), Tesouro Direto (`tesouro/`) |
| `dados/tratados/` | `mercado_diario.csv` (3.451 pregões, 02/01/2013 a 27/11/2026), `focus_macro.csv`, `dbgg.csv`, `embi.csv` |
| `dados/metadados/` | `fontes.csv` (fonte, URL, data de coleta e tratamento) e o manifesto da cópia |
| `src/` | `comum.py` (datas, caminhos, registro de fontes), coleta (01), tratamento (02), análise (03), figuras (04), apresentação (05 e 06) |
| `resultados/tabelas/` | `q1_*` preços, `q2_*` Focus, `q3_*` Taylor, `q4_*` persistência e decomposição, `p1_*` cenários da dívida |
| `resultados/figuras/` | `g01` a `g07`, em PNG e SVG |

## Fontes dos dados

| Série | Fonte | Período na base |
|---|---|---|
| PTAX venda | Banco Central do Brasil | 02/01/2013 a 27/11/2026 |
| Tesouro prefixado (1, 2, 3 anos), IPCA+ (3, 5 anos), inflação implícita (3 anos): taxa de venda da manhã, interpolada a prazo constante | Tesouro Nacional (Tesouro Direto) | 02/01/2013 a 27/11/2026 |
| DI futuro jan/27, 28, 29, 31, 33 (último negócio) | B3, obtido pelo MetaTrader 5 da corretora | dez/2021 a 27/11/2026 |
| Ibovespa, Selic meta, CDI | B3; Banco Central do Brasil | 2013 a 27/11/2026 |
| Focus (ExpectativasMercadoAnuais, base de cálculo 0): IPCA, Selic, câmbio, PIB, resultado primário, dívida bruta; ano da eleição e seguinte | Banco Central do Brasil | out. do ano anterior a dez. de 2014, 2018 e 2022; até 27/11/2026 |
| Dívida bruta do governo geral, % do PIB (SGS 13762, metodologia de 2008) | Banco Central do Brasil | jan/2013 a out/2026 |
| EMBI+ Risco-Brasil (JPM366_EMBI366) | Ipeadata (fonte original: JP Morgan) | até 30/07/2024 |
| S&P 500, VIX, Brent (controles externos) | Yahoo Finance (fonte secundária) | 2013 a 27/11/2026 |
| Datas de votação, Copom, FOMC | TSE, Banco Central, Federal Reserve | 2014, 2018, 2022, 2026 |

O Focus de dívida bruta não tem dados para 2014. O detalhe de cada arquivo (URL, unidade, tratamento) está em `dados/metadados/fontes.csv` e `dados/base_quant/fontes_quant.csv`.

## Referências

- BLANCHARD, O. Fiscal dominance and inflation targeting: lessons from Brazil. NBER Working Paper n. 10389, 2004.
- GLOSTEN, L. R.; JAGANNATHAN, R.; RUNKLE, D. E. On the relation between the expected value and the volatility of the nominal excess return on stocks. *Journal of Finance*, v. 48, n. 5, p. 1779-1801, 1993.
- TAYLOR, J. B. Discretion versus policy rules in practice. *Carnegie-Rochester Conference Series on Public Policy*, v. 39, p. 195-214, 1993.

## Fontes e termos de uso

Os dados pertencem às respectivas fontes e são reproduzidos apenas para fins educativos e de pesquisa, com a fonte e a data de coleta registradas em `dados/metadados/fontes.csv`. Para qualquer outro uso, consulte os termos de cada fonte: B3, Banco Central do Brasil (SGS, PTAX e Focus), Tesouro Nacional (Tesouro Transparente), Ipeadata, Yahoo Finance e o MetaTrader 5 da corretora.
