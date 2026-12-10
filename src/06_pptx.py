"""Gera o PowerPoint editável a partir da fonte HTML do deck, com a geometria medida no Chrome.

Uso:  python src/06_pptx.py [pasta_do_deck] [arquivo_pptx]
      padrão: entregas/apresentacao/fonte_deck  →  entregas/apresentacao/apresentacao-finlab-macro-2026.pptx

Como funciona: o Chrome sem janela abre cada slide (mesmo CSS do PDF) e um script mede a posição de cada
bloco de texto, caixa, tabela e figura. Cada elemento vira um objeto nativo do PowerPoint na mesma posição:
caixas de texto editáveis, tabelas nativas, retângulos e figuras (PNG de resultados/figuras/).
Notas de fala vêm de <aside>. Escala: 1 px (1920×1080) = 6350 EMU; fonte em pt = px / 2.
Fontes: Space Grotesk → "Segoe UI Semibold"; Inter → "Segoe UI" (instaladas no Windows), com folga de largura.
"""
from __future__ import annotations

import html
import importlib.util
import json
import re
import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt
from lxml import etree

import comum as C

_spec = importlib.util.spec_from_file_location("render", Path(__file__).with_name("05_render.py"))
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)

PX = 6350
FIG = C.RAIZ / "resultados" / "figuras"
FONTE_TIT, FONTE_TXT = "Segoe UI Semibold", "Segoe UI"

GEO_JS = r"""
<script>
function cor(c) {
  const m = c && c.match(/rgba?\(([^)]+)\)/); if (!m) return null;
  const v = m[1].split(',').map(s => parseFloat(s));
  if (v.length === 4 && v[3] < 0.05) return null;
  return v.slice(0, 3).map(x => Math.round(x).toString(16).padStart(2, '0')).join('').toUpperCase();
}
function ehBloco(el) { const d = getComputedStyle(el).display; return d !== 'inline' && d !== 'contents'; }
function runs(el) {
  const out = [];
  (function andar(n) {
    n.childNodes.forEach(c => {
      if (c.nodeType === 3) {
        const s = getComputedStyle(c.parentElement);
        let t = c.textContent.replace(/\s+/g, ' ');
        if (!t) return;
        if (s.textTransform === 'uppercase') t = t.toUpperCase();
        out.push({t, b: parseInt(s.fontWeight) >= 600, i: s.fontStyle === 'italic', c: cor(s.color),
                  fs: parseFloat(s.fontSize), tit: /Space Grotesk/.test(s.fontFamily),
                  lhp: s.lineHeight === 'normal' ? 1.2 * parseFloat(s.fontSize) : parseFloat(s.lineHeight)});
      } else if (c.nodeType === 1) {
        if (c.tagName === 'BR') out.push({t: '\n'});
        else if (c.tagName !== 'IMG') andar(c);
      }
    });
  })(el);
  while (out.length && out[0].t !== '\n' && !out[0].t.trim()) out.shift();
  if (out.length && out[0].t) out[0].t = out[0].t.replace(/^ /, '');
  const u = out[out.length - 1]; if (u && u.t) u.t = u.t.replace(/ $/, '');
  return out;
}
function caixa(el, S) {
  const r = el.getBoundingClientRect(), s = getComputedStyle(el);
  return {x: r.left - S.left, y: r.top - S.top, w: r.width, h: r.height,
          pl: parseFloat(s.paddingLeft) + parseFloat(s.borderLeftWidth), pr: parseFloat(s.paddingRight) + parseFloat(s.borderRightWidth),
          pt: parseFloat(s.paddingTop) + parseFloat(s.borderTopWidth), pb: parseFloat(s.paddingBottom) + parseFloat(s.borderBottomWidth)};
}
document.fonts.ready.then(() => { setTimeout(() => {
  const res = [];
  document.querySelectorAll('section').forEach(sec => {
    const S = sec.getBoundingClientRect();
    const itens = [];
    const aside = sec.querySelector('aside');
    sec.querySelectorAll('*').forEach(el => {
      if (el.closest('aside') || el.tagName === 'ASIDE' || el.tagName === 'BR') return;
      const s = getComputedStyle(el);
      if (s.display === 'none' || s.visibility === 'hidden') return;
      const r = el.getBoundingClientRect();
      if (r.width < 1 || r.height < 1) return;
      const naTabela = el.closest('table');
      if (el.tagName === 'TABLE') {
        const linhas = [...el.rows].map(tr => {
          const rr = tr.getBoundingClientRect();
          return {y: rr.top - S.top, h: rr.height, cel: [...tr.cells].map(td => {
            const cs = getComputedStyle(td), b = caixa(td, S);
            return Object.assign(b, {runs: runs(td), al: cs.textAlign, fs: parseFloat(cs.fontSize),
              bg: cor(cs.backgroundColor) || cor(getComputedStyle(tr).backgroundColor),
              bb: parseFloat(cs.borderBottomWidth) > 0 ? {c: cor(cs.borderBottomColor), w: parseFloat(cs.borderBottomWidth)} : null,
              span: td.colSpan});
          })};
        });
        itens.push({tipo: 'tabela', ...caixa(el, S), linhas});
        return;
      }
      if (naTabela) return;
      // caixa desenhada (fundo, borda ou faixa superior)
      const bg = cor(s.backgroundColor);
      const bw = parseFloat(s.borderLeftWidth), btw = parseFloat(s.borderTopWidth), blw = parseFloat(s.borderLeftWidth);
      const borda = bw > 0 ? cor(s.borderLeftColor) : null;
      const topo = btw > bw + 1 ? {c: cor(s.borderTopColor), w: btw} : null;
      const esq = blw > parseFloat(s.borderRightWidth) + 1 ? {c: cor(s.borderLeftColor), w: blw} : null;
      if (el.tagName === 'IMG') {
        if (bg) itens.push({tipo: 'caixa', ...caixa(el, S), bg, raio: parseFloat(s.borderTopLeftRadius) || 0});
        const nw = el.naturalWidth, nh = el.naturalHeight;
        const esc = Math.min(r.width / nw, r.height / nh);
        const w = nw * esc, h = nh * esc;
        itens.push({tipo: 'img', src: decodeURIComponent(el.getAttribute('src').split('/').pop()), alt: el.alt,
                    x: r.left - S.left + (r.width - w) / 2, y: r.top - S.top + (r.height - h) / 2, w, h});
        return;
      }
      if (bg || borda || topo || esq)
        itens.push({tipo: 'caixa', ...caixa(el, S), bg, borda: esq ? null : borda, bw, topo,
                    esq, raio: parseFloat(s.borderTopLeftRadius) || 0});
      // bloco de texto: elemento de bloco sem filhos de bloco e com texto
      if (!ehBloco(el)) return;
      const filhosBloco = [...el.children].some(c => c.tagName !== 'BR' && c.tagName !== 'IMG' && ehBloco(c) && getComputedStyle(c).display !== 'inline-block');
      if (filhosBloco || !el.innerText.trim()) return;
      const b = caixa(el, S);
      const ancora = (s.display.includes('flex') && s.alignItems === 'center') ? 'meio' : 'topo';
      const lh = s.lineHeight === 'normal' ? 1.2 : parseFloat(s.lineHeight) / parseFloat(s.fontSize);
      const mb = parseFloat(s.marginBottom) || 0;
      itens.push({tipo: 'texto', ...b, runs: runs(el), al: (s.display.includes('flex') && s.justifyContent === 'center') ? 'center' : s.textAlign,
                  fs: parseFloat(s.fontSize), lh, ancora, li: el.tagName === 'LI', cls: el.className || el.tagName.toLowerCase()});
    });
    res.push({id: sec.id, bg: cor(getComputedStyle(sec).backgroundColor), notas: aside ? aside.innerText.trim() : '', itens});
  });
  const pre = document.createElement('pre'); pre.id = 'geo'; pre.textContent = JSON.stringify(res);
  document.body.appendChild(pre);
}, 400); });
</script>"""


def rgb(h: str) -> RGBColor:
    return RGBColor.from_string(h)


def emu(v: float) -> Emu:
    return Emu(int(round(v * PX)))


def medir(proj: Path, ids: list[str], css: str, tmp: Path) -> list[dict]:
    f = tmp / "_geo.html"
    f.write_text(R.montar(proj, ids, css, GEO_JS), encoding="utf-8")
    dom = R.chrome("--dump-dom", f.as_uri()).stdout
    f.unlink()
    m = re.search(r'<pre id="geo">(.*?)</pre>', dom, re.S)
    if not m:
        raise SystemExit("medição não executou no Chrome")
    return json.loads(html.unescape(m.group(1)))


def preencher(tf, runs: list[dict], fs_base: float, cor_base: str, al: str, lh: float, bala: bool = False,
              tam_extra: float = 1.0) -> None:
    """Cada <br> abre um parágrafo novo, com altura de linha exata (CSS line-height × maior fonte da linha)."""
    linhas, atual = [], []
    for x in runs:
        if x["t"] == "\n":
            linhas.append(atual); atual = []
        else:
            atual.append(x)
    linhas.append(atual)
    for k, linha in enumerate(linhas):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p.alignment = {"center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT, "end": PP_ALIGN.RIGHT}.get(al, PP_ALIGN.LEFT)
        # linhas apertadas (line-height < 1,05, os números grandes) sobem para 1,15: a Segoe UI tem ascendente maior
        alt = max([(x.get("lhp", lh * x["fs"]) if x.get("lhp", lh * x["fs"]) >= 1.05 * x["fs"] else 1.15 * x["fs"]) for x in linha] or [lh * fs_base])
        p.line_spacing = Pt(round(alt / 2 * 2) / 2)
        if bala and k == 0:
            r = p.add_run(); r.text = "•  "
            r.font.size = Pt(fs_base / 2 * tam_extra); r.font.name = FONTE_TXT; r.font.color.rgb = rgb(cor_base)
        for i, x in enumerate(linha):
            r = p.add_run(); r.text = x["t"].lstrip() if i == 0 and k > 0 else x["t"]
            f = r.font
            f.size = Pt(round(x["fs"] / 2 * tam_extra * 2) / 2)
            f.bold = x["b"]; f.italic = x["i"]
            f.name = FONTE_TIT if x["tit"] else FONTE_TXT
            f.color.rgb = rgb(x["c"] or cor_base)


def margens(tf, l=0, r=0, t=0, b=0):
    tf.margin_left, tf.margin_right, tf.margin_top, tf.margin_bottom = emu(l), emu(r), emu(t), emu(b)


def borda_celula(cel, lado: str, cor: str | None, w: float) -> None:
    tcPr = cel._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn(f"a:{lado}")):
        tcPr.remove(old)
    ln = etree.SubElement(tcPr, qn(f"a:{lado}"))
    if cor:
        ln.set("w", str(int(w * PX)))
        sf = etree.SubElement(ln, qn("a:solidFill"))
        etree.SubElement(sf, qn("a:srgbClr")).set("val", cor)
    else:
        ln.set("w", "0")
        etree.SubElement(ln, qn("a:noFill"))
    # a ordem exigida pelo esquema: lnL, lnR, lnT, lnB antes do preenchimento
    ordem = ["lnL", "lnR", "lnT", "lnB"]
    linhas = {e.tag: e for e in tcPr if e.tag in [qn(f"a:{o}") for o in ordem]}
    for e in linhas.values():
        tcPr.remove(e)
    for i, o in enumerate(ordem):
        if qn(f"a:{o}") in linhas:
            tcPr.insert(i, linhas[qn(f"a:{o}")])


def tabela(s, it: dict, cor_txt: str) -> None:
    linhas = it["linhas"]
    ncol = max(sum(c["span"] for c in ln["cel"]) for ln in linhas)
    ref = next(ln for ln in linhas if len(ln["cel"]) == ncol)
    larg = [c["w"] for c in ref["cel"]]
    gf = s.shapes.add_table(len(linhas), ncol, emu(it["x"]), emu(it["y"]), emu(it["w"]), emu(it["h"]))
    tb = gf.table
    tblPr = tb._tbl.tblPr
    for a in ("firstRow", "bandRow"):
        tblPr.set(a, "0")
    st = tblPr.find(qn("a:tableStyleId"))
    if st is not None:
        st.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"  # "No Style, No Grid"
    else:
        etree.SubElement(tblPr, qn("a:tableStyleId")).text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
    for j, w in enumerate(larg):
        tb.columns[j].width = emu(w)
    for i, ln in enumerate(linhas):
        tb.rows[i].height = emu(ln["h"])
        j = 0
        for c in ln["cel"]:
            cel = tb.cell(i, j)
            if c["span"] > 1:
                cel.merge(tb.cell(i, j + c["span"] - 1))
            if c["bg"]:
                cel.fill.solid(); cel.fill.fore_color.rgb = rgb(c["bg"])
            else:
                cel.fill.background()
            tf = cel.text_frame
            tf.word_wrap = True
            cel.margin_left, cel.margin_right = emu(c["pl"]), emu(c["pr"])
            cel.margin_top, cel.margin_bottom = emu(max(0, c["pt"] - 2)), emu(max(0, c["pb"] - 2))
            cel.vertical_anchor = MSO_ANCHOR.MIDDLE
            preencher(tf, c["runs"], c["fs"], cor_txt, c["al"], 1.2, tam_extra=0.97)
            for lado in ("lnL", "lnR", "lnT"):
                borda_celula(cel, lado, None, 0)
            borda_celula(cel, "lnB", c["bb"]["c"] if c["bb"] else None, c["bb"]["w"] if c["bb"] else 0)
            j += c["span"]


def caixa(s, it: dict) -> None:
    forma = MSO_SHAPE.ROUNDED_RECTANGLE if it.get("raio", 0) > 1 else MSO_SHAPE.RECTANGLE
    sh = s.shapes.add_shape(forma, emu(it["x"]), emu(it["y"]), emu(it["w"]), emu(it["h"]))
    if forma == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = min(0.5, it["raio"] / min(it["w"], it["h"]))
    if it.get("bg"):
        sh.fill.solid(); sh.fill.fore_color.rgb = rgb(it["bg"])
    else:
        sh.fill.background()
    if it.get("borda"):
        sh.line.color.rgb = rgb(it["borda"]); sh.line.width = Pt(it["bw"] / 2)
    else:
        sh.line.fill.background()
    sh.shadow.inherit = False
    sh.text_frame.text = ""
    if it.get("topo") and it["topo"]["c"]:
        t = it["topo"]
        f = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, emu(it["x"] + it.get("raio", 0) * 0.3), emu(it["y"]),
                               emu(it["w"] - it.get("raio", 0) * 0.6), emu(t["w"]))
        f.fill.solid(); f.fill.fore_color.rgb = rgb(t["c"]); f.line.fill.background(); f.shadow.inherit = False
    if it.get("esq") and it["esq"]["c"]:
        e = it["esq"]
        f = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, emu(it["x"]), emu(it["y"]), emu(e["w"]), emu(it["h"]))
        f.fill.solid(); f.fill.fore_color.rgb = rgb(e["c"]); f.line.fill.background(); f.shadow.inherit = False


def texto(s, it: dict, cor_txt: str) -> None:
    x = it["x"] + it["pl"]
    y = it["y"] + it["pt"]
    w = it["w"] - it["pl"] - it["pr"]
    h = it["h"] - it["pt"] - it["pb"]
    folga = 1.02
    al = it["al"]
    if al == "center":
        x -= w * (folga - 1) / 2
    elif al in ("right", "end"):
        x -= w * (folga - 1)
    tb = s.shapes.add_textbox(emu(x), emu(y), emu(w * folga), emu(h))
    tf = tb.text_frame
    tf.word_wrap = True
    margens(tf)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE if it["ancora"] == "meio" else MSO_ANCHOR.TOP
    if it["li"]:
        tb.left = emu(x - 1.1 * it["fs"])
        tb.width = emu(w * folga + 1.1 * it["fs"])
    preencher(tf, it["runs"], it["fs"], cor_txt, al, it["lh"], bala=it["li"])


def main() -> None:
    pasta = Path(sys.argv[1]) if len(sys.argv) > 1 else C.RAIZ / "entregas" / "apresentacao" / "fonte_deck"
    destino = Path(sys.argv[2]) if len(sys.argv) > 2 else C.RAIZ / "entregas" / "apresentacao" / "apresentacao-finlab-macro-2026.pptx"
    proj = pasta / "project"
    deck = json.loads((proj / "deck.json").read_text(encoding="utf-8"))
    css = (proj / "deck.css").read_text(encoding="utf-8")
    geo = medir(proj, deck["order"], css, destino.parent)

    prs = Presentation()
    prs.slide_width, prs.slide_height = emu(1920), emu(1080)
    contagem = {}
    for sl in geo:
        s = prs.slides.add_slide(prs.slide_layouts[6])
        fundo = sl["bg"] or "FBFBF8"
        s.background.fill.solid(); s.background.fill.fore_color.rgb = rgb(fundo)
        escuro = fundo == "14213D"
        cor_txt = "C9D3E3" if escuro else "4A5568"
        for it in sl["itens"]:
            contagem[it["tipo"]] = contagem.get(it["tipo"], 0) + 1
            if it["tipo"] == "caixa":
                caixa(s, it)
            elif it["tipo"] == "img":
                arq = FIG / it["src"]
                pic = s.shapes.add_picture(str(arq), emu(it["x"]), emu(it["y"]), emu(it["w"]), emu(it["h"]))
                pic._element.nvPicPr.cNvPr.set("descr", it["alt"])
            elif it["tipo"] == "tabela":
                tabela(s, it, cor_txt)
            elif it["tipo"] == "texto":
                texto(s, it, cor_txt)
        if sl["notas"]:
            s.notes_slide.notes_text_frame.text = sl["notas"]
    prs.core_properties.title = deck["title"]
    prs.core_properties.author = "FinLab PUC Minas — Grupo de Análise Quantitativa e Análise Técnica"
    prs.save(str(destino))
    print(f"{len(geo)} slides → {destino}")
    print("objetos:", contagem)


if __name__ == "__main__":
    main()
