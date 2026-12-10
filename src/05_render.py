"""Renderiza o deck (fonte HTML) em PNG por slide e em PDF, com checagem automática de layout.

Uso:  python src/05_render.py [pasta_do_deck] [pasta_de_saida]
      padrão: entregas/apresentacao/fonte_deck  →  entregas/apresentacao

Usa o Chrome sem janela (headless). As figuras vêm de resultados/figuras/ pelo nome do arquivo no src.
Saídas: render/slide-NN-<id>.png, apresentacao-finlab-macro-2026.pdf e render/qc_layout.json, que lista
textos sobre o rodapé, elementos fora do slide, textos cortados e fontes menores que 20 px.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import comum as C

CHROME = next(p for p in [Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
                          Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")] if p.exists())
FIG = C.RAIZ / "resultados" / "figuras"
FONTES = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300..700&display=swap">'
          '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&display=swap">')
PAGINA = """
html, body { margin: 0; padding: 0; background: #888; }
section { width: 1920px; height: 1080px; box-sizing: border-box; position: relative; overflow: hidden;
          margin: 0; page-break-after: always; break-after: page; }
section aside { display: none; }
*, *::before, *::after { animation: none !important; }
@page { size: 1920px 1080px; margin: 0; }
"""
QC_JS = r"""
<script>
document.fonts.ready.then(() => { setTimeout(() => {
  const out = [];
  document.querySelectorAll('section').forEach(sec => {
    const S = sec.getBoundingClientRect();
    const rod = sec.querySelector('.rodape');
    const R = rod ? rod.getBoundingClientRect() : null;
    sec.querySelectorAll('p, li, h1, h2, h3, img, table, .cartao, .fluxo, .lateral').forEach(el => {
      if (el.closest('aside') || el === rod) return;
      const r = el.getBoundingClientRect();
      if (r.width === 0 || r.height === 0) return;
      const nome = el.tagName.toLowerCase() + (el.className ? '.' + el.className : '');
      const txt = (el.innerText || el.alt || '').slice(0, 50);
      if (R && r.bottom > R.top + 1 && r.top < R.bottom && !el.contains(rod) && !(el.classList.contains('lateral') || el.classList.contains('cartao') || el.tagName === 'TABLE' || el.tagName === 'IMG') )
        out.push({slide: sec.id, problema: 'sobre o rodapé', el: nome, txt, bottom: Math.round(r.bottom - S.top), rodape_top: Math.round(R.top - S.top)});
      if (R && (el.tagName === 'IMG' || el.tagName === 'TABLE' || el.classList.contains('cartao')) && r.bottom > R.top + 1)
        out.push({slide: sec.id, problema: 'bloco invade o rodapé', el: nome, txt, bottom: Math.round(r.bottom - S.top), rodape_top: Math.round(R.top - S.top)});
      if (r.bottom > S.bottom + 1 || r.right > S.right + 1)
        out.push({slide: sec.id, problema: 'fora do slide', el: nome, txt, bottom: Math.round(r.bottom - S.top), right: Math.round(r.right - S.left)});
      if (el.scrollHeight > el.clientHeight + 3 && getComputedStyle(el).overflow !== 'visible')
        out.push({slide: sec.id, problema: 'texto cortado', el: nome, txt});
      if (!['IMG', 'TABLE'].includes(el.tagName)) {
        const fs = parseFloat(getComputedStyle(el).fontSize);
        const proprio = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
        if (fs < 20 && proprio) out.push({slide: sec.id, problema: 'fonte < 20px', el: nome, txt, fs});
      }
    });
    if (R && R.bottom > S.bottom) out.push({slide: sec.id, problema: 'rodapé fora do slide'});
  });
  const pre = document.createElement('pre'); pre.id = 'qc'; pre.textContent = JSON.stringify(out);
  document.body.appendChild(pre);
}, 300); });
</script>"""


def montar(pasta: Path, ids: list[str], css: str, extra: str = "") -> str:
    corpo = []
    for i in ids:
        h = (pasta / "slides" / f"{i}.html").read_text(encoding="utf-8")
        h = re.sub(r'src="([^"/:]+\.(?:png|svg))"', lambda m: f'src="{(FIG / m.group(1)).as_uri()}"', h)
        corpo.append(h)
    return (f"<!DOCTYPE html><html lang='pt-BR'><head><meta charset='utf-8'>{FONTES}<style>{css}</style>"
            f"<style>{PAGINA}</style></head><body>{''.join(corpo)}{extra}</body></html>")


def chrome(*args: str) -> subprocess.CompletedProcess:
    with tempfile.TemporaryDirectory() as perfil:
        return subprocess.run([str(CHROME), "--headless=new", "--disable-gpu", "--hide-scrollbars",
                               f"--user-data-dir={perfil}", "--no-first-run", "--virtual-time-budget=15000", *args],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)


def main() -> None:
    pasta = Path(sys.argv[1]) if len(sys.argv) > 1 else C.RAIZ / "entregas" / "apresentacao" / "fonte_deck"
    saida = Path(sys.argv[2]) if len(sys.argv) > 2 else C.RAIZ / "entregas" / "apresentacao"
    proj = pasta / "project"
    deck = json.loads((proj / "deck.json").read_text(encoding="utf-8"))
    css = (proj / "deck.css").read_text(encoding="utf-8")
    ids = deck["order"]
    rend = saida / "render"
    shutil.rmtree(rend, ignore_errors=True)
    rend.mkdir(parents=True)

    # checagem de layout (todos os slides numa página só)
    qc_html = rend / "_qc.html"
    qc_html.write_text(montar(proj, ids, css, QC_JS), encoding="utf-8")
    dom = chrome("--dump-dom", qc_html.as_uri()).stdout
    m = re.search(r'<pre id="qc">(.*?)</pre>', dom, re.S)
    qc = json.loads(m.group(1).replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')) if m else [{"problema": "QC não executou"}]
    (rend / "qc_layout.json").write_text(json.dumps(qc, ensure_ascii=False, indent=1), encoding="utf-8")

    # PNG por slide
    for n, i in enumerate(ids, start=1):
        f = rend / f"_{i}.html"
        f.write_text(montar(proj, [i], css), encoding="utf-8")
        chrome(f"--screenshot={rend / f'slide-{n:02d}-{i}.png'}", "--window-size=1920,1080", f.as_uri())
        f.unlink()

    # PDF
    todos = rend / "_todos.html"
    todos.write_text(montar(proj, ids, css), encoding="utf-8")
    pdf = saida / "apresentacao-finlab-macro-2026.pdf"
    chrome(f"--print-to-pdf={pdf}", "--no-pdf-header-footer", "--print-to-pdf-no-header", todos.as_uri())
    todos.unlink()
    qc_html.unlink()
    print(f"{len(ids)} slides; PDF: {pdf.exists()}; problemas de layout: {len(qc)}")
    for q in qc:
        print(" ", q)


if __name__ == "__main__":
    main()
