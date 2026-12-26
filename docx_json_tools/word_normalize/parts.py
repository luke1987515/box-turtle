#!/usr/bin/env python3
"""word_normalize step 5: split scope3 docx into 5 parts / merge back.

Part = self-contained docx (full zip copy, only word/document.xml replaced
by the body slice + a synthesized body sectPr where the original had none).
Merged document.xml must be byte-identical to the original.

Parts (5, option 1 approved 2026-12-01):
  part01_cover  body[0..21]   cover incl. spacer tbl, sectPr-in-para [21]
  part02_ch1    body[22..29]  monster tbl (104 rows: Rev Hist/TOC/1.1/1.2
                              intro) + 1.2 tbl + SKU tbl + 1.3 photo tbl
  part03_hba    body[30..34]  2. HBA tbl + 4 paras
  part04_raid   body[35..37]  3. RAID tbl + 2 paras
  part05_hdd    body[38..42]  4. HDD tbl + 3 paras + original body sectPr

Usage:
  python parts.py split   SOURCE.docx  -> parts/ + parts_manifest.json
  python parts.py merge   parts/       -> merged.docx (+xml sha printed)
"""
import copy
import hashlib
import json
import os
import sys
import zipfile

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
NS = {'w': W}

PARTS = [
    ('part01_cover', 0, 21, 'cover'),
    ('part02_ch1', 22, 29, 'ch1'),
    ('part03_hba', 30, 34, 'hba'),
    ('part04_raid', 35, 37, 'raid'),
    ('part05_hdd', 38, 42, 'hdd'),
]


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def load_doc_xml(src: str):
    with zipfile.ZipFile(src) as z:
        return z.read('word/document.xml')


def element_summary(k, i) -> dict:
    tag = __import__('lxml.etree', fromlist=['etree']).QName(k).localname
    s = {'idx': i, 'tag': tag}
    if tag == 'tbl':
        s['rows'] = len(k.findall('.//w:tr', NS))
    else:
        t = ''.join(k.itertext()).strip()
        if t:
            s['text'] = t[:40]
        if k.find('.//w:sectPr', NS) is not None:
            s['sectPr_in_para'] = True
    return s


def split(src: str, outdir: str):
    import lxml.etree as etree
    os.makedirs(outdir, exist_ok=True)
    with zipfile.ZipFile(src) as z:
        names = z.namelist()
        data = {n: z.read(n) for n in names}

    orig_xml = data['word/document.xml']
    orig_sha = sha(orig_xml)
    root = etree.fromstring(orig_xml)
    body = root.find('w:body', NS)
    kids = list(body)
    n = len(kids)
    assert n == 43, f'expected 43 body children, got {n}'
    for pid, a, b, label in PARTS:
        assert a <= b < n

    bm_open, fc_stack = set(), []
    cross = []
    for i, k in enumerate(kids):
        p = [p for p, a, b, _ in PARTS if a <= i <= b][0]
        for el in k.iter():
            ln = etree.QName(el).localname
            if ln == 'bookmarkStart':
                bm_open.add((el.get(f'{{{W}}}id'), p))
            elif ln == 'bookmarkEnd':
                v = el.get(f'{{{W}}}id')
                if any(x == v and yp != p for x, yp in bm_open):
                    cross.append(('bm', v))
                bm_open.discard((v, p))
            elif ln == 'fldChar':
                t = el.get(f'{{{W}}}fldCharType')
                if t == 'begin':
                    fc_stack.append(p)
                elif t == 'end' and fc_stack:
                    if fc_stack[-1] != p:
                        cross.append(('fld', i))
                    fc_stack.pop()
    assert not cross, f'cross-part fields: {cross}'
    assert not fc_stack, f'unclosed fldChar: {fc_stack}'
    assert not bm_open, f'unclosed bookmarks: {bm_open}'

    # section-2 (body) sectPr = synthesized for parts 1-4
    body_sectpr = kids[42]
    assert etree.QName(body_sectpr).localname == 'sectPr'
    # section-1 sectPr lives inside para [21]
    para_sectpr = kids[21].find('.//w:sectPr', NS)
    assert para_sectpr is not None

    manifest = {'source': os.path.basename(src),
                'source_xml_sha256': orig_sha, 'n_body_children': n,
                'parts': []}
    for pid, a, b, label in PARTS:
        new_root = copy.deepcopy(root)
        new_body = new_root.find('w:body', NS)
        for c in list(new_body):
            new_body.remove(c)
        sect_strategy = None
        for k in kids[a:b + 1]:
            new_body.append(copy.deepcopy(k))
        if pid == 'part05_hdd':
            sect_strategy = 'original-body-sectPr-in-slice'
        else:
            new_body.append(copy.deepcopy(para_sectpr
                                          if pid == 'part01_cover'
                                          else body_sectpr))
            sect_strategy = ('copy-of-para-sectPr(section1)'
                             if pid == 'part01_cover'
                             else 'synthesized: copy of body sectPr (section2)')
        xml_bytes = etree.tostring(new_root, xml_declaration=True,
                                   encoding='UTF-8', standalone=True)
        out = os.path.join(outdir, f'{pid}.docx')
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as zo:
            for nm in names:
                zo.writestr(nm, xml_bytes if nm == 'word/document.xml'
                            else data[nm])
        from docx import Document
        Document(out)  # opens cleanly
        manifest['parts'].append({
            'id': pid, 'label': label, 'body_range': [a, b],
            'children': [element_summary(k, i) for i, k in
                         enumerate(kids[a:b + 1], start=a)],
            'sectPr': sect_strategy,
            'docx_sha256': sha(open(out, 'rb').read()),
            'xml_sha256': sha(xml_bytes)})
        print(f'  {pid}.docx  body[{a}..{b}]  xml={sha(xml_bytes)[:12]}')

    mpath = os.path.join(outdir, 'parts_manifest.json')
    with open(mpath, 'w') as f:
        json.dump(manifest, f, indent=1, ensure_ascii=False)
    print(f'manifest: {mpath}')
    return manifest


def merge(partsdir: str, out: str):
    import lxml.etree as etree
    with open(os.path.join(partsdir, 'parts_manifest.json')) as f:
        manifest = json.load(f)
    # take the zip skeleton from part05 (all parts carry identical non-doc parts)
    with zipfile.ZipFile(os.path.join(partsdir, 'part05_hdd.docx')) as z:
        names = z.namelist()
        data = {nm: z.read(nm) for nm in names}

    slices = []
    for p in manifest['parts']:
        with zipfile.ZipFile(os.path.join(partsdir, f"{p['id']}.docx")) as z:
            px = z.read('word/document.xml')
        assert sha(px) == p['xml_sha256'], f"{p['id']} xml changed since split"
        proot = etree.fromstring(px)
        pbody = proot.find('w:body', NS)
        pk = list(pbody)
        # drop the synthesized body sectPr (last child) for parts 1-4
        if not p['id'].startswith('part05'):
            last = pk[-1]
            assert etree.QName(last).localname == 'sectPr'
            pk = pk[:-1]
        slices.extend(pk)

    merged_root = etree.fromstring(data['word/document.xml'])
    mbody = merged_root.find('w:body', NS)
    for c in list(mbody):
        mbody.remove(c)
    for el in slices:
        mbody.append(el)

    merged_xml = etree.tostring(merged_root, xml_declaration=True,
                                encoding='UTF-8', standalone=True)
    msha = sha(merged_xml)
    print(f'merged document.xml sha256 = {msha}')
    print(f'source  document.xml sha256 = {manifest["source_xml_sha256"]}')
    ok = msha == manifest['source_xml_sha256']
    print('IDENTICAL' if ok else 'DIFFERS')

    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as zo:
        for nm in names:
            zo.writestr(nm, merged_xml if nm == 'word/document.xml'
                        else data[nm])
    print(f'wrote {out}')
    return ok


if __name__ == '__main__':
    cmd, path = sys.argv[1], sys.argv[2]
    if cmd == 'split':
        split(path, sys.argv[3] if len(sys.argv) > 3 else 'parts')
    elif cmd == 'merge':
        merge(path, sys.argv[3] if len(sys.argv) > 3 else 'merged.docx')
    else:
        sys.exit('usage: parts.py split|merge SRC [OUT]')
