#!/usr/bin/env python3
"""Per-family run-trait breakdown for the scope-3 family review table.
Writes ref/scope3_families_detail.md (data only; proposals added later)."""
import json
import zipfile
from collections import Counter, defaultdict

from lxml import etree

import sys
sys.path.insert(0, '/home/dqa/word_norm')
from semantics import parse_ppr, parse_rpr  # noqa: E402

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
DOCX = '/home/dqa/word_norm/cd261127a9_original.docx'
OUT = '/home/dqa/word_norm/ref/scope3_families_detail.md'


def q(t):
    return f'{{{W}}}{t}'


def norm_run(rr):
    """Coarse run profile for the review: drop hint (visual no-op for
    ASCII), fold fonts to a tag, keep role-relevant attrs."""
    out = {}
    f = rr.get('rFonts')
    if f:
        tag = []
        if f.get('ascii') or f.get('asciiTheme'):
            tag.append('A:' + str(f.get('ascii') or 'theme'))
        if f.get('eastAsia'):
            tag.append('E:' + f['eastAsia'])
        out['fonts'] = '/'.join(tag) or '?'
    for k in ('b', 'i', 'u', 'color', 'sz', 'szCs', 'strike', 'vertAlign'):
        if rr.get(k):
            out[k] = rr[k]
    return json.dumps(out, sort_keys=True, ensure_ascii=False)


doc = etree.fromstring(zipfile.ZipFile(DOCX).read('word/document.xml'))
kids = list(doc.find(q('body')))

fams = defaultdict(lambda: {'n': 0, 'cover': 0, 'body': 0,
                            'runprof': Counter(), 'samples': Counter(),
                            'direct_ppr_vals': Counter()})
for ci, k in enumerate(kids):
    for p in k.iter(q('p')):
        d = parse_ppr(p.find(q('pPr')))
        d.pop('markRPr', None)
        ps = d.pop('pStyle', None)
        key = (ps, json.dumps(d, sort_keys=True, ensure_ascii=False))
        f = fams[key]
        f['n'] += 1
        f['cover' if ci <= 21 else 'body'] += 1
        profs = []
        text = []
        for r in p.iter(q('r')):
            el = r.find(q('rPr'))
            rr = parse_rpr(el) if el is not None else {}
            rr.pop('rStyle', None)
            txt = ''.join(t.text or '' for t in r.findall(q('t')))
            profs.append(norm_run(rr))
            text.append(txt)
        t = ''.join(text).strip()
        if t:
            f['samples'][t[:44]] += 1
        for pr in sorted(set(profs)):
            f['runprof'][pr] += 1

rows = sorted(fams.items(), key=lambda kv: -kv[1]['n'])
L = ['# 範圍 3 家族明細（run 層特徵，2026-11-29）\n']
for i, ((ps, djson), f) in enumerate(rows, 1):
    L.append(f"## F{i} — pStyle={ps or '∅'}  n={f['n']} (cover {f['cover']} / body {f['body']})")
    L.append(f"direct pPr: `{djson}`\n")
    L.append('run 層 profile（段落數）：')
    for pr, n in f['runprof'].most_common(12):
        L.append(f"- {n:4}  `{pr}`")
    if f['runprof'] and len(f['runprof']) > 12:
        L.append(f"- …另 {len(f['runprof']) - 12} 種小計")
    if f['samples']:
        ex = '; '.join(f'{s!r}' for s, _ in f['samples'].most_common(4))
        L.append(f"樣例: {ex}")
    L.append('')
open(OUT, 'w', encoding='utf-8').write('\n'.join(L))
print('wrote', OUT)
print(f"families: {len(rows)}")
