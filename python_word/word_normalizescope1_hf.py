#!/usr/bin/env python3
"""Scope 1 audit: header/footer parts of cd261127a9_original.docx.

Dumps every paragraph in word/header1.xml / footer1.xml / footer2.xml
(including paragraphs inside text boxes), decomposed via semantics.py,
plus: section header/footer references, docDefaults, and the built-in
Header/Footer style definitions (if any). Output: a full anatomy list
grouped into format clusters for the role-proposal review table.
"""
import json
import sys
import zipfile

from lxml import etree

sys.path.insert(0, '/home/dqa/word_norm')
from semantics import (para_semantics, sig_ppr, sig_rpr)  # noqa: E402

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

DOCX = '/home/dqa/word_norm/cd261127a9_original.docx'
PARTS = ['word/header1.xml', 'word/footer1.xml', 'word/footer2.xml']


def q(tag):
    return f'{{{W}}}{tag}'


def dump_paragraphs(z, part):
    doc = etree.fromstring(z.read(part))
    rows = []
    # collect all w:p in document order, anywhere (body or txbxContent)
    for p in doc.iter(q('p')):
        # skip paragraphs nested inside another collected para? w:p never
        # nests in w:p, but a paragraph in txbxContent belongs to the
        # textbox, not the host paragraph — fine, we list it separately.
        ps = para_semantics(p)
        # where is it? direct child of body, or inside a drawing text box
        ancestors = [etree.QName(a).localname for a in p.iterancestors()]
        loc = 'txbxContent' if 'txbxContent' in ancestors else 'body'
        text = ''.join(r['text'] for r in ps['runs'])
        runs = []
        for r in ps['runs']:
            runs.append({'sig': sig_rpr(r['rPr']), 'rPr': r['rPr'], 'text': r['text']})
        rows.append({'loc': loc, 'text': text,
                     'pPr_sig': sig_ppr(ps['pPr']), 'pPr': ps['pPr'], 'runs': runs})
    return rows


def main():
    z = zipfile.ZipFile(DOCX)
    report = {}

    # --- docDefaults (default run/paragraph props everything inherits)
    styles = etree.fromstring(z.read('word/styles.xml'))
    dd = styles.find(q('docDefaults'))
    dd_out = {}
    if dd is not None:
        for el in dd.iter():
            ln = etree.QName(el).localname
            if ln in ('rPrDefault', 'pPrDefault'):
                dd_out[ln] = etree.tostring(el, encoding='unicode')
    report['docDefaults'] = dd_out

    # --- styles named header/footer/title/etc.
    builtin = []
    for st in styles.findall(q('style')):
        name_el = st.find(q('name'))
        name = name_el.get(q('val')) if name_el is not None else None
        if name and any(k in name.lower() for k in
                        ('header', 'footer', 'title', 'subtitle', 'normal',
                         'heading')):
            builtin.append({'id': st.get(q('styleId')), 'name': name,
                            'type': st.get(q('type')),
                            'basedOn': (st.find(q('basedOn')) or None) and
                            st.find(q('basedOn')).get(q('val')),
                            'xml': etree.tostring(st, encoding='unicode')})
    report['relevant_styles'] = builtin

    # --- section references
    body_doc = etree.fromstring(z.read('word/document.xml'))
    sects = []
    body = body_doc.find(q('body'))
    # section 1 properties live in the last p's pPr OR in a direct child;
    # collect all sectPr in document order
    for sp in body_doc.iter(q('sectPr')):
        refs = []
        for ref in sp.findall(q('headerReference')) + sp.findall(q('footerReference')):
            refs.append({'type': ref.get(q('type')),
                         'id': ref.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')})
        rids = {r.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')
                for r in refs}
        sects.append({'refs': refs,
                      'titlePg': sp.find(q('titlePg')) is not None})
    # map rel ids -> targets
    rels = etree.fromstring(z.read('word/_rels/document.xml.rels'))
    NSR = 'http://schemas.openxmlformats.org/package/2006/relationships'
    id2tgt = {r.get('Id'): r.get('Target') for r in rels}
    for s in sects:
        for ref in s['refs']:
            ref['target'] = id2tgt.get(ref['id'])
    report['sections'] = sects

    # --- per-part anatomy
    report['parts'] = {}
    for part in PARTS:
        rows = dump_paragraphs(z, part)
        # cluster by (pPr_sig, tuple of run sigs)
        clusters = {}
        for i, row in enumerate(rows):
            key = (row['pPr_sig'],
                   tuple(sorted({r['sig'] for r in row['runs']})))
            clusters.setdefault(key, []).append(i)
        report['parts'][part] = {
            'rows': rows,
            'clusters': [{'pPr_sig': k[0], 'run_sigs': list(k[1]),
                          'indices': v,
                          'texts': [rows[i]['text'] for i in v]}
                         for k, v in clusters.items()],
        }
    out = '/home/dqa/word_norm/ref/scope1_hf_anatomy.json'
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print('wrote', out)
    # console summary
    for part in PARTS:
        d = report['parts'][part]
        print(f"\n=== {part}: {len(d['rows'])} paragraphs, "
              f"{len(d['clusters'])} clusters ===")
        for ci, c in enumerate(d['clusters']):
            print(f"  C{ci} pPr[{c['pPr_sig']}] runs={c['run_sigs']} n={len(c['indices'])}")
            for t in c['texts'][:6]:
                print(f"      | {t[:70]}")


if __name__ == '__main__':
    main()
