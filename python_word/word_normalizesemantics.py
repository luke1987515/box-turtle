#!/usr/bin/env python3
"""Semantic layer for word_normalize (step 4).

Decompose the raw pPr/rPr XML fragments kept in content.json (and in
header/footer part XML) into named fields, so that clusters can be
signed, roles can be proposed, and later a styles.xml can be emitted
whose style properties == the original effective formatting.

Field extraction rules:
- Only non-default, rendering-meaningful properties are surfaced.
- w:val / attribute values are decoded to readable form:
  sz/szCs: half-points -> pt; spacing: twips kept (noted /20 = pt);
  ind: twips; jc/b/i/u mapped to words.
- Order-preserving: dict preserves declaration order (matters later
  when re-emitting pPr/rPr from fields — OOXML property order is
  normative and Word is picky about it).
"""
from lxml import etree

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'


def _v(el, tag):
    el = el.find(f'{{{W}}}{tag}')
    return None if el is None else (el.attrib.get(f'{{{W}}}val') or el.text)


def _attrib(el, tag, attr='val'):
    el = el.find(f'{{{W}}}{tag}')
    if el is None:
        return None
    v = el.attrib.get(f'{{{W}}}{attr}')
    if v is None:
        # bare element (e.g. <w:b/>) means ON — must not be confused with absent
        v = 'true'
    if v in ('0', 'false', 'none'):
        return None
    return v


def _sz_to_pt(v):
    return None if v is None else (int(v) / 2)


def parse_rpr(rpr_el):
    """rPr element (or None) -> ordered dict of semantic fields."""
    out = {}
    if rpr_el is None:
        return out
    v = _v(rpr_el, 'rStyle')
    if v:
        out['rStyle'] = v
    f = rpr_el.find(f'{{{W}}}rFonts')
    if f is not None:
        fonts = {}
        # both explicit names and theme references — theme attrs must be
        # surfaced: a style with rFonts{asciiTheme:majorHAnsi} (Cambria)
        # is a DIFFERENT effective font than {ascii:Calibri}
        for a in ('ascii', 'hAnsi', 'eastAsia', 'cs',
                  'asciiTheme', 'hAnsiTheme', 'eastAsiaTheme', 'cstheme'):
            val = f.attrib.get(f'{{{W}}}{a}')
            if val:
                fonts[a] = val
        if f.attrib.get(f'{{{W}}}hint'):
            fonts['hint'] = f.attrib.get(f'{{{W}}}hint')
        if fonts:
            out['rFonts'] = fonts
    for t in ('b', 'bCs', 'i', 'iCs'):
        v = _attrib(rpr_el, t, 'val')
        if v is not None:
            out[t] = '1' if v in ('1', 'true') else v
    v = _v(rpr_el, 'smallCaps')
    if v is not None:
        out['smallCaps'] = '1' if v in ('1', 'true') else v
    v = _v(rpr_el, 'caps')
    if v is not None:
        out['caps'] = '1' if v in ('1', 'true') else v
    for t in ('strike', 'dstrike', 'vertAlign', 'vanish', 'noProof', 'position', 'kern', 'w'):
        v = _v(rpr_el, t)
        if v:
            out[t] = v
    v = _v(rpr_el, 'sz')
    if v:
        out['sz'] = _sz_to_pt(v)
    v = _v(rpr_el, 'szCs')
    if v:
        out['szCs'] = _sz_to_pt(v)
    v = _v(rpr_el, 'color')
    if v:
        out['color'] = v
    v = _v(rpr_el, 'u')
    if v:
        out['u'] = v
    h = rpr_el.find(f'{{{W}}}highlight')
    if h is not None and h.attrib.get(f'{{{W}}}val'):
        out['highlight'] = h.attrib.get(f'{{{W}}}val')
    sp = rpr_el.find(f'{{{W}}}spacing')
    if sp is not None and sp.attrib.get(f'{{{W}}}val'):
        out['charSpacing'] = sp.attrib.get(f'{{{W}}}val')
    shd = rpr_el.find(f'{{{W}}}shd')
    if shd is not None and shd.attrib.get(f'{{{W}}}fill'):
        out['shd'] = dict(shd.attrib)
    return out


def parse_ppr(ppr_el):
    """pPr element (or None) -> ordered dict of semantic fields.

    The paragraph-mark run properties (w:rPr child of pPr) are parsed
    and exposed as 'markRPr' — they format the invisible paragraph mark
    and carry over to a newly typed line.
    """
    out = {}
    if ppr_el is None:
        return out
    v = _v(ppr_el, 'pStyle')
    if v:
        out['pStyle'] = v
    for t in ('keepNext', 'keepLines', 'pageBreakBefore'):
        el = ppr_el.find(f'{{{W}}}{t}')
        if el is not None:
            a = el.attrib.get(f'{{{W}}}val', 'true')
            out[t] = '1' if a in ('1', 'true') else a
    np = ppr_el.find(f'{{{W}}}numPr')
    if np is not None:
        ilvl = _v(np, 'ilvl') or '0'
        numid = _v(np, 'numId')
        out['numPr'] = {'ilvl': ilvl, 'numId': numid}
    sp = ppr_el.find(f'{{{W}}}spacing')
    if sp is not None:
        d = {}
        for a in ('before', 'after', 'line', 'beforeLines', 'afterLines'):
            val = sp.attrib.get(f'{{{W}}}{a}')
            if val is not None and val != '0':
                d[a] = val
        if sp.attrib.get(f'{{{W}}}lineRule'):
            d['lineRule'] = sp.attrib.get(f'{{{W}}}lineRule')
        if d:
            out['spacing'] = d
    ind = ppr_el.find(f'{{{W}}}ind')
    if ind is not None:
        d = {}
        for a in ('left', 'right', 'leftChars', 'rightChars', 'firstLine',
                  'firstLineChars', 'hanging', 'hangingChars', 'start', 'end'):
            val = ind.attrib.get(f'{{{W}}}{a}')
            if val is not None and val != '0':
                d[a] = val
        if d:
            out['ind'] = d
    v = _v(ppr_el, 'jc')
    if v:
        out['jc'] = v
    v = _v(ppr_el, 'outlineLvl')
    if v:
        out['outlineLvl'] = v
    tabs = ppr_el.find(f'{{{W}}}tabs')
    if tabs is not None:
        tl = []
        for tb in tabs:
            d = {k.split('}')[1]: tb.attrib.get(f'{{{W}}}{k.split("}")[1]}')
                 for k in tb.attrib}
            tl.append(d)
        out['tabs'] = tl
    for t in ('contextualSpacing', 'snapToGrid', 'widowControl'):
        el = ppr_el.find(f'{{{W}}}{t}')
        if el is not None:
            a = el.attrib.get(f'{{{W}}}val', 'true')
            out[t] = a
    shd = ppr_el.find(f'{{{W}}}shd')
    if shd is not None:
        out['shd'] = {k.split('}')[1]: val for k, val in shd.attrib.items()}
    m = ppr_el.find(f'{{{W}}}rPr')
    if m is not None:
        mr = parse_rpr(m)
        if mr:
            out['markRPr'] = mr
    return out


def para_semantics(p_el):
    """w:p element -> {'pPr': fields, 'runs': [ {rPr fields, text} ]}."""
    ppr = parse_ppr(p_el.find(f'{{{W}}}pPr'))
    runs = []
    for r in p_el.findall(f'{{{W}}}r'):
        runs.append({'rPr': parse_rpr(r.find(f'{{{W}}}rPr')),
                     'text': ''.join(t.text or '' for t in r.findall(f'{{{W}}}t'))})
    return {'pPr': ppr, 'runs': runs}


def sig_ppr(fields):
    """Stable signature string for a pPr field dict."""
    if not fields:
        return '(empty)'
    parts = []
    for k, v in fields.items():
        if k == 'markRPr':
            continue
        if k == 'rFonts' or isinstance(v, dict):
            s = ','.join(f'{a}={b}' for a, b in v.items())
            parts.append(f'{k}[{s}]')
        elif isinstance(v, list):
            parts.append(f'{k}={len(v)}tabs')
        else:
            parts.append(f'{k}={v}')
    return ' '.join(parts)


def sig_rpr(fields):
    if not fields:
        return '(none)'
    parts = []
    for k, v in fields.items():
        if k == 'rFonts':
            parts.append('fonts=' + ','.join(v.values()))
        else:
            parts.append(f'{k}={v}')
    return ' '.join(parts)
