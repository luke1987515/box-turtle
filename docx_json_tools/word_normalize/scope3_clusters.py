#!/usr/bin/env python3
"""Scope 3 step 1: recompute document.xml clusters with the fixed
semantics layer (bare <w:b/> = ON) and FULL effective formatting
resolution (docDefaults -> basedOn chain -> style -> direct).

Old figure: 59 clusters (coarse signature, no style-chain resolution,
bold misread as absent). This recomputes on cd261127a9_original.docx
(pre-normalization source of record) and reports:
  - totals (paragraphs, runs, pStyle coverage, direct rPr count)
  - cluster count + top clusters by size, with text samples
  - cover (body child <=21) vs body split per cluster
Output: ref/scope3_clusters.json + console summary.
"""
import json
import sys
import zipfile
from collections import Counter, defaultdict

from lxml import etree

sys.path.insert(0, '/home/dqa/word_norm')
from semantics import parse_ppr, parse_rpr  # noqa: E402

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
DOCX = '/home/dqa/word_norm/cd261127a9_original.docx'
OUT = '/home/dqa/word_norm/ref/scope3_clusters.json'
COVER_LAST_CHILD = 21  # body[21] carries section-1 sectPr


def q(tag):
    return f'{{{W}}}{tag}'


def merge(base, overlay):
    """OOXML attribute-level inheritance merge: overlay wins per key;
    dict values (rFonts/spacing/ind/shd/numPr...) merge per attribute."""
    out = dict(base)
    for k, v in overlay.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            m = dict(out[k])
            m.update(v)
            out[k] = m
        else:
            out[k] = v
    return out


def sig_ppr(f):
    if not f:
        return '(none)'
    parts = []
    for k, v in f.items():
        if k == 'markRPr':
            continue
        if isinstance(v, dict):
            parts.append(f'{k}[{",".join(f"{a}={b}" for a, b in v.items())}]')
        elif isinstance(v, list):
            parts.append(f'{k}={json.dumps(v, ensure_ascii=False)}')
        else:
            parts.append(f'{k}={v}')
    return ' '.join(parts)


def sig_rpr(f):
    if not f:
        return '(none)'
    parts = []
    for k, v in f.items():
        if k == 'rFonts':
            parts.append('fonts{' + ','.join(f'{a}:{b}' for a, b in v.items()) + '}')
        else:
            parts.append(f'{k}={v}')
    return ' '.join(parts)


def main():
    z = zipfile.ZipFile(DOCX)

    # ---------- styles ----------
    styles_el = etree.fromstring(z.read('word/styles.xml'))
    dd = styles_el.find(q('docDefaults'))
    dd_ppr = {}
    dd_rpr = {}
    if dd is not None:
        p = dd.find(f'{q("pPrDefault")}/{q("pPr")}')
        r = dd.find(f'{q("rPrDefault")}/{q("rPr")}')
        dd_ppr = parse_ppr(p) if p is not None else {}
        dd_rpr = parse_rpr(r) if r is not None else {}

    raw_styles = {}
    for st in styles_el.findall(q('style')):
        sid = st.get(q('styleId'))
        bo = st.find(q('basedOn'))
        pp = st.find(q('pPr'))
        rp = st.find(q('rPr'))
        raw_styles[sid] = {
            'type': st.get(q('type')),
            'basedOn': bo.get(q('val')) if bo is not None else None,
            'pPr': parse_ppr(pp),
            'rPr': parse_rpr(rp),
        }

    def eff_ppr(sid, seen=None):
        seen = seen or set()
        if sid is None or sid in seen:
            return {}
        seen.add(sid)
        s = raw_styles.get(sid)
        if s is None or s['type'] != 'paragraph':
            return {}
        return merge(eff_ppr(s['basedOn'], seen), s['pPr'])

    def eff_rpr(sid, seen=None):
        seen = seen or set()
        if sid is None or sid in seen:
            return {}
        seen.add(sid)
        s = raw_styles.get(sid)
        if s is None or s['type'] != 'character':
            return {}
        return merge(eff_rpr(s['basedOn'], seen), s['rPr'])

    # ---------- walk document.xml ----------
    doc = etree.fromstring(z.read('word/document.xml'))
    body = doc.find(q('body'))
    kids = list(body)

    stats = Counter()
    paras = []
    for ci, k in enumerate(kids):
        for p in k.iter(q('p')):
            ppr_el = p.find(q('pPr'))
            direct = parse_ppr(ppr_el)
            mark = direct.pop('markRPr', None)
            pstyle = direct.pop('pStyle', None)
            base_ppr = merge(dd_ppr, eff_ppr('a'))  # Normal default
            if pstyle:
                base_ppr = merge(dd_ppr, eff_ppr(pstyle))
            eff = merge(base_ppr, direct)
            if mark:
                eff['markRPr'] = mark

            base_rpr = merge(dd_rpr, eff_rpr('a'))
            if pstyle:
                base_rpr = merge(base_rpr, eff_rpr(pstyle))
            runs = []
            for r in p.iter(q('r')):
                rpr_el = r.find(q('rPr'))
                rd = parse_rpr(rpr_el)
                rs = rd.pop('rStyle', None)
                if rs:
                    base = merge(base_rpr, eff_rpr(rs))
                else:
                    base = base_rpr
                re_ = merge(base, rd)
                text = ''.join(t.text or '' for t in r.findall(q('t')))
                runs.append({'eff': re_, 'sig': sig_rpr(re_), 'text': text})

            stats['p'] += 1
            if pstyle:
                stats['p_with_style'] += 1
            if direct:
                stats['p_direct'] += 1
            for rr in runs:
                stats['runs'] += 1
            paras.append({
                'child': ci,
                'scope': 'cover' if ci <= COVER_LAST_CHILD else 'body',
                'pStyle': pstyle,
                'pp_sig': sig_ppr(eff),
                'run_sigs': sorted({rr['sig'] for rr in runs}),
                'n_runs': len(runs),
                'text': ''.join(rr['text'] for rr in runs),
            })
            stats['runs_direct'] += 0  # filled below

    # runs with direct rPr (original raw, for the 1902-style figure)
    n_runs_direct = 0
    for k in kids:
        for p in k.iter(q('p')):
            for r in p.iter(q('r')):
                if r.find(q('rPr')) is not None:
                    n_runs_direct += 1

    # ---------- cluster ----------
    clusters = defaultdict(list)
    for idx, pa in enumerate(paras):
        key = (pa['pStyle'] or '∅', pa['pp_sig'], tuple(pa['run_sigs']))
        clusters[key].append(idx)

    print(json.dumps({
        'paragraphs': stats['p'],
        'with_pStyle': stats['p_with_style'],
        'without_pStyle': stats['p'] - stats['p_with_style'],
        'runs': stats['runs'],
        'runs_direct_rPr': n_runs_direct,
        'clusters_effective': len(clusters),
    }, indent=1))

    ranked = sorted(clusters.items(), key=lambda kv: -len(kv[1]))
    out = []
    print(f"\n{'#':>3} {'n':>4}  scope  pStyle  pp_sig / run_sigs")
    for i, (key, idxs) in enumerate(ranked[:30], 1):
        pstyle, pp_sig, run_sigs = key
        sc = Counter(paras[j]['scope'] for j in idxs)
        scs = '/'.join(f'{k}{v}' for k, v in sc.items())
        sample = next((paras[j]['text'] for j in idxs if paras[j]['text']), '')
        rs = ' ; '.join(run_sigs)[:60]
        print(f"{i:>3} {len(idxs):>4}  {scs:12} {pstyle or '∅':8} "
              f"pp[{pp_sig[:44]}] runs[{rs}]")
        print(f"      e.g. {sample[:60]!r}")
        out.append({
            'cluster': i, 'n': len(idxs), 'scope': scs,
            'pStyle': pstyle, 'pp_sig': pp_sig,
            'run_sigs': list(run_sigs),
            'samples': [paras[j]['text'][:80] for j in idxs
                        if paras[j]['text']][:5],
        })
    full = [{'pStyle': k[0], 'pp_sig': k[1], 'run_sigs': list(k[2]),
             'n': len(v), 'indices': v} for k, v in ranked]
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump({'stats': dict(stats), 'runs_direct_rPr': n_runs_direct,
                   'clusters': full}, f, ensure_ascii=False, indent=1)
    print('\nwrote', OUT)


if __name__ == '__main__':
    main()
