#!/usr/bin/env python3
"""Build cd261127a9_scope2.docx from scope1 (cumulative chain).

Scope 2 changes (decision: table borders all go into styles):
  styles.xml  + Title(Ttl)     para  basedOn Normal, spacing line0 atLeast,
                                rPr b + sz52 + szCs48
  styles.xml  + Subtitle(Sbt)  para  basedOn Normal, spacing line0 atLeast,
                                rPr sz40 + szCs48
  styles.xml  + FooterTable(FtrTbl)   table, 5 borders single sz4 (from footer1)
  styles.xml  + SignatureTable(SigTbl) table, double outside + single inside
  document.xml body[5]  pPr -> pStyle=Ttl (spacing+markRPr into style);
                        runs: rPr removed (b+sz from style)
  document.xml body[6]  pPr -> pStyle=Sbt; runs keep rFonts hint only
  document.xml body[7]  pPr -> pStyle=Sbt + markRPr sz20 (10pt mark quirk kept
                        direct: original mark is 10pt, runs 20pt); runs rPr removed
  document.xml body[19] tblPr: + tblStyle=SigTbl (first child), - tblBorders
  footer1.xml tblPr:    + tblStyle=FtrTbl (first child), - tblBorders

Effective-formatting invariants verified against raw XML 2026-11-29.
"""
import sys
import zipfile

from lxml import etree

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
SRC = '/home/dqa/word_norm/cd261127a9_scope1.docx'
OUT = sys.argv[1] if len(sys.argv) > 1 else \
    '/home/dqa/word_norm/cd261127a9_scope2.docx'


def q(tag):
    return f'{{{W}}}{tag}'


def E(tag, attrs=None, children=None):
    el = etree.Element(q(tag))
    for k, v in (attrs or {}).items():
        el.set(q(k), v)
    for c in (children or []):
        el.append(c)
    return el


def build_styles(zin):
    styles = etree.fromstring(zin.read('word/styles.xml'))

    def para_style(style_id, name, based_on, rpr_children):
        st = E('style', {'type': 'paragraph', 'styleId': style_id})
        st.append(E('name', {'val': name}))
        if based_on:
            st.append(E('basedOn', {'val': based_on}))
        st.append(E('uiPriority', {'val': '99'}))
        st.append(E('unhideWhenUsed'))
        st.append(E('pPr', children=[E('spacing', {'line': '0',
                                                   'lineRule': 'atLeast'})]))
        st.append(E('rPr', children=rpr_children))
        styles.append(st)
        return st

    def table_style(style_id, name, border_specs):
        st = E('style', {'type': 'table', 'styleId': style_id,
                         'customStyle': '1'})
        st.append(E('name', {'val': name}))
        st.append(E('uiPriority', {'val': '99'}))
        borders = E('tblBorders',
                    children=[E(spec[0],
                                {'val': spec[1], 'sz': spec[2],
                                 'space': '0', 'color': spec[3]})
                              for spec in border_specs])
        st.append(E('tblPr', children=[borders]))
        styles.append(st)
        return st

    para_style('Ttl', 'Title', 'a',
               [E('b'), E('sz', {'val': '52'}), E('szCs', {'val': '48'})])
    para_style('Sbt', 'Subtitle', 'a',
               [E('sz', {'val': '40'}), E('szCs', {'val': '48'})])
    table_style('FtrTbl', 'FooterTable',
                [('top', 'single', '4', 'auto'),
                 ('left', 'single', '4', 'auto'),
                 ('bottom', 'single', '4', 'auto'),
                 ('right', 'single', '4', 'auto'),
                 ('insideV', 'single', '4', 'auto')])
    table_style('SigTbl', 'SignatureTable',
                [('top', 'double', '4', 'auto'),
                 ('left', 'double', '4', 'auto'),
                 ('bottom', 'double', '4', 'auto'),
                 ('right', 'double', '4', 'auto'),
                 ('insideH', 'single', '4', 'auto'),
                 ('insideV', 'single', '4', 'auto')])
    return etree.tostring(styles, xml_declaration=True, encoding='UTF-8',
                          standalone=True)


def build_document(zin):
    d = etree.fromstring(zin.read('word/document.xml'))
    body = d.find(q('body'))
    kids = list(body)

    def rewrite_p(idx, style_id, keep_mark_rpr=False, run_keep_fn=None):
        p = kids[idx]
        ppr = p.find(q('pPr'))
        mark_rpr = ppr.find(q('rPr')) if ppr is not None else None
        new_ppr = E('pPr', children=[E('pStyle', {'val': style_id})])
        if keep_mark_rpr and mark_rpr is not None:
            new_ppr.append(mark_rpr)  # CT_PPr: rPr is last
        p.replace(ppr, new_ppr)
        for r in p.findall(q('r')):
            rpr = r.find(q('rPr'))
            if rpr is None:
                continue
            if run_keep_fn is None:
                r.remove(rpr)
                continue
            keep = run_keep_fn(rpr)
            if keep is None:
                r.remove(rpr)
            else:
                for ch in list(rpr):
                    if ch is not keep:
                        rpr.remove(ch)

    # body[5] title: mark+runs all {b, sz52, szCs48} -> Title style covers all
    rewrite_p(5, 'Ttl')
    # body[6] subtitle: mark {sz40, szCs48} = style; runs keep hint only
    def keep_hint(rpr):
        f = rpr.find(q('rFonts'))
        return f
    rewrite_p(6, 'Sbt', run_keep_fn=keep_hint)
    # body[7] subtitle: mark {sz20} quirk kept direct; runs rPr removed.
    # Strict effective parity: original mark szCs = docDefault 22 (style
    # supplies 48), so pin szCs=22 on the direct mark rPr too.
    p7 = kids[7]
    ppr7 = p7.find(q('pPr'))
    mark7 = ppr7.find(q('rPr'))
    mark7.append(E('szCs', {'val': '22'}))
    rewrite_p(7, 'Sbt', keep_mark_rpr=True)

    # body[19] signature table borders -> SigTbl
    tblpr = kids[19].find(q('tblPr'))
    assert tblpr.find(q('tblBorders')) is not None
    tblpr.remove(tblpr.find(q('tblBorders')))
    tblpr.insert(0, E('tblStyle', {'val': 'SigTbl'}))
    return etree.tostring(d, xml_declaration=True, encoding='UTF-8',
                          standalone=True)


def build_footer1(zin):
    ftr = etree.fromstring(zin.read('word/footer1.xml'))
    tblpr = ftr.find(q('tbl')).find(q('tblPr'))
    assert tblpr.find(q('tblBorders')) is not None
    tblpr.remove(tblpr.find(q('tblBorders')))
    tblpr.insert(0, E('tblStyle', {'val': 'FtrTbl'}))
    return etree.tostring(ftr, xml_declaration=True, encoding='UTF-8',
                          standalone=True)


def main():
    zin = zipfile.ZipFile(SRC)
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == 'word/styles.xml':
                data = build_styles(zin)
            elif info.filename == 'word/document.xml':
                data = build_document(zin)
            elif info.filename == 'word/footer1.xml':
                data = build_footer1(zin)
            zout.writestr(info, data)
    zin.close()
    print('wrote', OUT)


if __name__ == '__main__':
    main()
