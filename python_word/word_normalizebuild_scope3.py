#!/usr/bin/env python3
"""Scope 3 build: apply D1-D7 decisions (all approved 2026-11-29).

Input : cd261127a9_scope2.docx
Output: cd261127a9_scope3.docx

D1  Normal(a) rPr += rFonts(ascii/hAnsi Calibri only — NO eastAsia/cs,
    so runs that relied on the theme EA default keep their exact effective
    font) + szCs24; F3/F5 -> pStyle=a
D2  F1 (689) -> new CellCenter (wc=1 + jc=center)
D3  F6 body (36) -> CellCenter + direct wc=0
D4  F2 (122) -> new ItemLabel (ind 120/50ch)
D5  F4 (90) -> new ItemValue (ind 360/150ch); F7 (20) -> ItemValue + direct ind 847/353
D7  style 1/2 spacing line 720->240; F9/F14 KEEP direct spacing
    (LO renders style-inherited line=240 differently from paragraph-direct
    line=240 — 7-page reflow; T1 gate proved style240+direct240 is safe).
    (REVISED 2026-11-29: F9/F14 already carry a direct markRPr — H1 mark =
    16pt non-bold Calibri kern0, H2 mark = 14pt — overriding the heading
    styles' own rPr (Cambria theme, sz 26/24pt). Do NOT touch the styles'
    rPr and do NOT clean their runs (would switch Calibri->Cambria).)
D6/D8/D9/D10: no action (blue/TOC/tail/cover stay direct).
Run cleanup (remapped paras only, never rStyle runs): drop rFonts attrs equal
to Normal's, drop sz==24 / szCs==24 (now inherited); keep kern/b/color/etc.
"""
import copy
import json
import sys
import zipfile

from lxml import etree

sys.path.insert(0, '/home/dqa/word_norm')
from semantics import parse_ppr  # noqa: E402

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
SRC = '/home/dqa/word_norm/cd261127a9_scope2.docx'
OUT = '/home/dqa/word_norm/cd261127a9_scope3.docx'
COVER_LAST = 21

NORMAL_FONTS = {'ascii': 'Calibri', 'hAnsi': 'Calibri'}
# NOTE: eastAsia/cs deliberately NOT in Normal — runs without explicit EA
# inherited the theme EA default (machine-dependent); pinning it in Normal
# changed their effective CJK font and reflowed 7 pages (LO gate FAIL).

F1 = {'jc': 'center', 'widowControl': 'true'}
F2 = {'ind': {'left': '120', 'leftChars': '50', 'right': '120',
              'rightChars': '50'}, 'widowControl': 'true'}
F3 = {}
F4 = {'ind': {'left': '360', 'leftChars': '150', 'right': '120',
              'rightChars': '50'}, 'widowControl': 'true'}
F5 = {'widowControl': 'true'}
F6 = {'jc': 'center'}
F7 = {'ind': {'left': '847', 'leftChars': '353', 'right': '120',
              'rightChars': '50'}, 'widowControl': 'true'}
F9 = {'spacing': {'line': '240', 'lineRule': 'auto'}}
F14 = F9


def q(t):
    return f'{{{W}}}{t}'


def E(tag, attrs=None):
    el = etree.Element(q(tag))
    for k, v in (attrs or {}).items():
        el.set(q(k), v)
    return el


def djson(p):
    return json.dumps(p, sort_keys=True, ensure_ascii=False)


def main():
    zin = zipfile.ZipFile(SRC)
    names = zin.namelist()
    styles = etree.fromstring(zin.read('word/styles.xml'))
    doc = etree.fromstring(zin.read('word/document.xml'))

    # ---------------- styles.xml ----------------
    existing = {s.get(q('styleId')) for s in styles.findall(q('style'))}
    for sid in ('CellCenter', 'ItemLabel', 'ItemValue'):
        assert sid not in existing, f'styleId clash: {sid}'

    # D1: Normal rPr (latin only — see NORMAL_FONTS note)
    normal = styles.find(f"./{q('style')}[@{q('styleId')}='a']")
    npr = normal.find(q('rPr'))
    if npr is None:
        npr = E('rPr')
        normal.append(npr)
    rf = E('rFonts', dict(NORMAL_FONTS))
    npr.insert(0, rf)
    npr.append(E('szCs', {'val': '24'}))

    # D7: heading styles — spacing line 720->240 ONLY.
    # Their rPr (Cambria theme fonts, sz 26/24pt) is fully overridden by
    # each heading paragraph's direct markRPr + run rPr (16pt Calibri);
    # do NOT touch rPr (earlier attempt made duplicate rFonts and a
    # second markRPr -> 7-page reflow).
    for sid in ('1', '2'):
        st = styles.find(f"./{q('style')}[@{q('styleId')}='{sid}']")
        sp = st.find(f'{q("pPr")}/{q("spacing")}')
        sp.set(q('line'), '240')

    # D2/D4/D5: new paragraph styles
    def add_style(sid, name, inner):
        st = E('style', {'type': 'paragraph', 'styleId': sid})
        nm = E('name', {'val': name})
        st.append(nm)
        st.append(E('basedOn', {'val': 'a'}))
        ppr = etree.fromstring(
            f'<w:pPr xmlns:w="{W}">{inner}</w:pPr>')
        st.append(ppr)
        styles.append(st)

    add_style('CellCenter', 'Cell Center',
              '<w:widowControl/><w:jc w:val="center"/>')
    add_style('ItemLabel', 'Item Label',
              '<w:widowControl/>'
              '<w:ind w:left="120" w:leftChars="50" w:right="120" w:rightChars="50"/>')
    add_style('ItemValue', 'Item Value',
              '<w:widowControl/>'
              '<w:ind w:left="360" w:leftChars="150" w:right="120" w:rightChars="50"/>')

    # ---------------- document.xml ----------------
    body = doc.find(q('body'))
    kids = list(body)
    stats = {}

    def cleanup_runs(p):
        """Drop run-level attrs now provided by the style chain.
        Never touch rStyle runs (TOC hyperlink area, D8)."""
        n_removed = n_reduced = 0
        for r in list(p.iter(q('r'))):
            rpr = r.find(q('rPr'))
            if rpr is None or rpr.find(q('rStyle')) is not None:
                continue
            rf = rpr.find(q('rFonts'))
            if rf is not None:
                # only ascii/hAnsi are safe to drop (Normal provides the same
                # Calibri); eastAsia/cs/hint must stay (theme-EA runs depend
                # on the exact prior effective font)
                for attr in ('ascii', 'hAnsi'):
                    if rf.get(q(attr)) == NORMAL_FONTS[attr]:
                        del rf.attrib[q(attr)]
                if not rf.attrib:
                    rpr.remove(rf)
            for tag in ('sz', 'szCs'):
                el = rpr.find(q(tag))
                if el is not None and el.get(q('val')) == '24':
                    rpr.remove(el)
            if len(rpr) == 0:
                r.remove(rpr)
                n_removed += 1
            else:
                n_reduced += 1
        return n_removed, n_reduced

    def set_pstyle(p, sid):
        ppr = p.find(q('pPr'))
        if ppr is None:
            ppr = E('pPr')
            p.insert(0, ppr)
        ps = ppr.find(q('pStyle'))
        if ps is None:
            ps = E('pStyle')
            ppr.insert(0, ps)
        ps.set(q('val'), sid)

    for ci, k in enumerate(kids):
        if ci <= COVER_LAST:
            continue
        for p in k.iter(q('p')):
            direct = parse_ppr(p.find(q('pPr')))
            direct.pop('markRPr', None)
            pstyle = direct.pop('pStyle', None)
            key = djson(direct)
            action = None
            if pstyle is None:
                if key == djson(F1):
                    action = 'cell'
                elif key == djson(F6):
                    action = 'cell0'
                elif key == djson(F2):
                    action = 'label'
                elif key == djson(F4):
                    action = 'value'
                elif key == djson(F7):
                    action = 'value_deep'
                elif key == djson(F3):
                    action = 'normal'
                elif key == djson(F5):
                    action = 'normal_wc'
            elif pstyle == '2' and key == djson(F9):
                action = 'h2'
            elif pstyle == '1' and key == djson(F14):
                action = 'h1'
            if action is None:
                continue

            ppr = p.find(q('pPr'))
            if action in ('cell', 'label', 'value'):
                # drop direct pPr props now provided by the style
                for tag in ('jc', 'widowControl', 'ind', 'spacing'):
                    el = ppr.find(q(tag))
                    if el is not None:
                        ppr.remove(el)
            elif action == 'cell0':
                jc = ppr.find(q('jc'))
                if jc is not None:
                    ppr.remove(jc)
                wc0 = E('widowControl', {'val': '0'})
                ppr.append(wc0)
            elif action == 'value_deep':
                ind = ppr.find(q('ind'))
                if ind is not None:
                    for attr in ('right', 'rightChars'):
                        if ind.get(q(attr)) is not None:
                            del ind.attrib[q(attr)]
                wc = ppr.find(q('widowControl'))
                if wc is not None:
                    ppr.remove(wc)

            if action == 'cell':
                set_pstyle(p, 'CellCenter')
            elif action == 'cell0':
                set_pstyle(p, 'CellCenter')
            elif action == 'label':
                set_pstyle(p, 'ItemLabel')
            elif action in ('value', 'value_deep'):
                set_pstyle(p, 'ItemValue')
            elif action in ('normal', 'normal_wc'):
                set_pstyle(p, 'a')

            # h1/h2: keep direct spacing (LO inheritance quirk) AND no run
            # cleanup — heading style rPr carries Cambria theme fonts;
            # dropping the runs' direct Calibri rFonts would switch the
            # font to Cambria. Only the style's line=240 is the D7 change.
            if action in ('h1', 'h2'):
                s = stats.setdefault(action, [0, 0, 0])
                s[0] += 1
                continue
            rm, rd = cleanup_runs(p)
            s = stats.setdefault(action, [0, 0, 0])
            s[0] += 1
            s[1] += rm
            s[2] += rd

    # ---------------- write ----------------
    new_styles = etree.tostring(styles, xml_declaration=True,
                                encoding='UTF-8', standalone=True)
    new_doc = etree.tostring(doc, xml_declaration=True,
                             encoding='UTF-8', standalone=True)
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as zout:
        for n in names:
            if n == 'word/styles.xml':
                zout.writestr(n, new_styles)
            elif n == 'word/document.xml':
                zout.writestr(n, new_doc)
            else:
                zout.writestr(n, zin.read(n))
    print('wrote', OUT)
    for k2, (n, rm, rd) in sorted(stats.items()):
        print(f'  {k2:10} paras={n:4}  rPr removed={rm:4}  reduced={rd:4}')


if __name__ == '__main__':
    main()
