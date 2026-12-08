#!/usr/bin/env python3
"""Scope 2 audit: cover section of cd261127a9_original.docx.

Cover = body children [0..21]; [21] carries the section-1 sectPr
(pPr/sectPr, titlePg). Everything from [22] is body section.

Dumps every paragraph in the cover (top-level and inside tables),
decomposed via semantics.py, plus table properties. Output:
ref/scope2_cover_anatomy.json + console summary.
"""
import json
import sys
import zipfile

from lxml import etree

sys.path.insert(0, '/home/dqa/word_norm')
from semantics import (parse_ppr, parse_rpr, sig_ppr, sig_rpr)  # noqa: E402

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
DOCX = '/home/dqa/word_norm/cd261127a9_original.docx'
OUT = '/home/dqa/word_norm/ref/scope2_cover_anatomy.json'


def q(tag):
    return f'{{{W}}}{tag}'


def text_of(el):
    return ''.join(t.text or '' for t in el.iter(q('t')))


def parse_p_detail(p, path):
    ppr_el = p.find(q('pPr'))
    ppr = parse_ppr(ppr_el)
    runs = []
    for r in p.findall(q('r')):
        runs.append({'rPr': parse_rpr(r.find(q('rPr'))),
                     'sig': sig_rpr(parse_rpr(r.find(q('rPr')))),
                     'text': ''.join(t.text or '' for t in r.findall(q('t'))),
                     'has_break': r.find(q('br')) is not None,
                     'has_field': r.find(q('fldChar')) is not None or
                                  r.find(q('instrText')) is not None})
    # non-run children (hyperlinks, sdt, drawings, bookmarks, ...)
    others = []
    for ch in p:
        if ch.tag in (q('pPr'), q('r')):
            continue
        ln = etree.QName(ch).localname
        others.append(ln)
    out = {'path': path,
           'text': text_of(p),
           'pPr': ppr, 'pPr_sig': sig_ppr(ppr),
           'runs': runs, 'other_children': others,
           'sectPr': ppr_el is not None and ppr_el.find(q('sectPr')) is not None}
    return out


def parse_tbl_detail(tbl, path):
    rows = []
    for ri, tr in enumerate(tbl.findall(q('tr'))):
        cells = []
        for ci, tc in enumerate(tr.findall(q('tc'))):
            paras = []
            for ch in tc:
                if ch.tag == q('p'):
                    paras.append(parse_p_detail(ch, f'{path}/tr{ri}/tc{ci}'))
                elif ch.tag == q('tbl'):
                    paras.append({'path': f'{path}/tr{ri}/tc{ci}',
                                  'nested_tbl': True,
                                  'text': text_of(ch)})
            cells.append({'paras': paras,
                          'tcPr': etree.tostring(tc.find(q('tcPr')),
                                                 encoding='unicode')
                                  if tc.find(q('tcPr')) is not None else None})
        rows.append(cells)
    return {'path': path, 'text': text_of(tbl),
            'tblPr': (etree.tostring(tbl.find(q('tblPr')), encoding='unicode')
                      if tbl.find(q('tblPr')) is not None else None),
            'tblGrid': (etree.tostring(tbl.find(q('tblGrid')), encoding='unicode')
                        if tbl.find(q('tblGrid')) is not None else None),
            'rows': rows}


def main():
    z = zipfile.ZipFile(DOCX)
    d = etree.fromstring(z.read('word/document.xml'))
    body = d.find(q('body'))
    kids = list(body)

    items = []
    for i, k in enumerate(kids[:22]):
        ln = etree.QName(k).localname
        if ln == 'p':
            items.append(parse_p_detail(k, f'body[{i}]'))
        elif ln == 'tbl':
            items.append(parse_tbl_detail(k, f'body[{i}]tbl'))
        else:
            raise ValueError(f'unexpected cover child {ln} at [{i}]')

    # sanity: sectPr location
    assert items[-1]['sectPr'], 'expected sectPr on body[21] paragraph'
    print('sectPr confirmed on body[21] paragraph')

    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, indent=1)
    print('wrote', OUT)

    # console summary
    for it in items:
        if 'rows' in it:
            print(f"\n=== {it['path']} table: {it['text'][:50]!r} ===")
            print('  tblPr:', (it['tblPr'] or '')[:400])
            for ri, row in enumerate(it['rows']):
                for ci, cell in enumerate(row):
                    for p in cell['paras']:
                        if p.get('nested_tbl'):
                            print(f'  tr{ri}/tc{ci}: NESTED TBL {p["text"][:40]!r}')
                        else:
                            runs = ' | '.join(
                                f'{r["text"]!r}[{r["sig"]}]' for r in p['runs'])
                            print(f'  tr{ri}/tc{ci}: pPr[{p["pPr_sig"]}] {runs}')
        else:
            runs = ' | '.join(f'{r["text"]!r}[{r["sig"]}]' for r in it['runs'])
            extra = f' other={it["other_children"]}' if it['other_children'] else ''
            print(f"{it['path']}: pPr[{it['pPr_sig']}] {runs}{extra}")


if __name__ == '__main__':
    main()
