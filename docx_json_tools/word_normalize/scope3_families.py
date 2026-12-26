#!/usr/bin/env python3
"""Build ref/scope3_review.md: 21 paragraph-family table from
cd261127a9_original.docx (direct-layer signatures + run traits)."""
import json
import zipfile
from collections import defaultdict

from lxml import etree

import sys
sys.path.insert(0, '/home/dqa/word_norm')
from semantics import parse_ppr, parse_rpr  # noqa: E402

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
DOCX = '/home/dqa/word_norm/cd261127a9_original.docx'
OUT = '/home/dqa/word_norm/ref/scope3_review.md'


def q(t):
    return f'{{{W}}}{t}'


doc = etree.fromstring(zipfile.ZipFile(DOCX).read('word/document.xml'))
kids = list(doc.find(q('body')))

fams = defaultdict(lambda: {'n': 0, 'cover': 0, 'body': 0, 'bold': 0,
                            'blue': 0, 'samples': []})
for ci, k in enumerate(kids):
    for p in k.iter(q('p')):
        d = parse_ppr(p.find(q('pPr')))
        d.pop('markRPr', None)
        ps = d.pop('pStyle', None)
        runs = []
        for r in p.iter(q('r')):
            el = r.find(q('rPr'))
            rr = parse_rpr(el) if el is not None else {}
            rr.pop('rStyle', None)
            txt = ''.join(t.text or '' for t in r.findall(q('t')))
            runs.append((rr, txt))
        text = ''.join(t for _, t in runs).strip()
        key = (ps, json.dumps(d, sort_keys=True, ensure_ascii=False))
        f = fams[key]
        f['n'] += 1
        f['cover' if ci <= 21 else 'body'] += 1
        if any(rr.get('b') for rr, _ in runs):
            f['bold'] += 1
        if any('color' in rr for rr, _ in runs):
            f['blue'] += 1
        if text and len(f['samples']) < 4:
            f['samples'].append(text[:40])

rows = sorted(fams.items(), key=lambda kv: -kv[1]['n'])
L = []
L.append("# 範圍 3（內文）審表 — 第 0 批：簇重算結果（2026-11-29）\n")
L.append("語義層已修（裸 `<w:b/>`=ON）＋完整 style 繼承鏈解算 effective。\n")
L.append("## 總數\n")
L.append("- 1222 段＝47 有 pStyle＋1175 無 pStyle；1970 runs、1902 直接 rPr")
L.append("- **effective 簇＝97**（舊「59」＝粗簽名、未解 style 鏈、粗體漏讀；"
         "97 是 effective 級別真值）")
L.append("- 段級簽名（pp_sig）只有 **21 種**；run 層（粗體/顏色/hint/size 變體）"
         "把它們拆成 97 簇")
L.append("- 粗體：22 簇共 141 段；含顏色 run：24 簇；長尾（簇大小≤2）：47 簇僅 65 段\n")
L.append("## 21 段級家族（按段數排序；簽名＝direct 層）\n")
L.append("| # | 段數 | 封面/內文 | 含粗體 | 含顏色 | pp 簽名 | 樣例 |")
L.append("|---|-----|---------|-------|-------|--------|------|")
for i, ((ps, djson), f) in enumerate(rows, 1):
    sig = djson
    if len(sig) > 64:
        sig = sig[:61] + '...'
    ex = f['samples'][0] if f['samples'] else '(空段)'
    L.append(f"| {i} | {f['n']} | {f['cover']}/{f['body']} | {f['bold']} | "
             f"{f['blue']} | `{ps or '∅'}` {sig} | {ex} |")
L.append("")
open(OUT, 'w', encoding='utf-8').write('\n'.join(L))
print('\n'.join(L))
