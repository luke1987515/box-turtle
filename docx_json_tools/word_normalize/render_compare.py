#!/usr/bin/env python3
"""Rendering-level comparison: docx A vs docx B via LibreOffice PDF.

Pipeline:
  1. soffice --headless --convert-to pdf (both, same engine => fair)
  2. pdfinfo  -> page count
  3. pdftotext -layout, per page  -> text identity
  4. pdftoppm -png, per page      -> pixel diff (numpy)

Exit 0 = same page count, all page text identical, all pages within pixel
tolerance. This is the "looks the same" gate; the XML-level checks in
compare.py are the structural gate.

Usage: render_compare.py original.docx rebuilt.docx
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from pypdf import PdfReader

PX_MEAN_MAX = 2.0      # mean abs pixel diff (0-255)
PX_CHANGED_MAX = 0.01  # fraction of pixels differing by > 8


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        sys.exit(f"command failed: {' '.join(cmd)}\n{r.stderr[-2000:]}")
    return r.stdout


def to_pdf(docx, outdir):
    r = subprocess.run(
        ["soffice", "--headless", "--norestore", "--convert-to", "pdf",
         "--outdir", outdir, docx],
        capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"soffice failed: {r.stderr[-2000:]}")
    base = os.path.splitext(os.path.basename(docx))[0]
    return os.path.join(outdir, base + ".pdf")


def pages_text(pdf):
    out = []
    n = PdfReader(pdf).pages.__len__()
    for i in range(n):
        out.append(run(["pdftotext", "-layout", "-f", str(i + 1),
                        "-l", str(i + 1), pdf, "-"]))
    return out


def render_pages(pdf, outdir, dpi=100):
    stem = os.path.splitext(os.path.basename(pdf))[0]
    run(["pdftoppm", "-png", "-r", str(dpi), pdf,
         os.path.join(outdir, stem)])
    files = sorted(f for f in os.listdir(outdir)
                   if f.startswith(stem) and f.endswith(".png"))
    return [os.path.join(outdir, f) for f in files]


def png(path):
    from PIL import Image
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.int16)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    orig, new = sys.argv[1], sys.argv[2]
    work = tempfile.mkdtemp(prefix="rendercmp_")
    try:
        po = to_pdf(os.path.abspath(orig), work)
        pn = to_pdf(os.path.abspath(new), work)

        no, nn = len(PdfReader(po).pages), len(PdfReader(pn).pages)
        print(f"== PAGES ==")
        print(f"orig={no}  new={nn}  {'OK' if no == nn else 'DIFF'}")

        to_, tn = pages_text(po), pages_text(pn)
        print(f"== PAGE TEXT ==")
        text_bad = 0
        for i in range(min(len(to_), len(tn))):
            if to_[i] != tn[i]:
                text_bad += 1
                if text_bad <= 2:
                    a, b = to_[i], tn[i]
                    for la, lb in zip(a.splitlines(), b.splitlines()):
                        if la != lb:
                            print(f"page {i+1} first line diff:")
                            print(f"  orig: {la[:100]!r}")
                            print(f"  new : {lb[:100]!r}")
                            break
        if len(to_) != len(tn):
            text_bad += 1
        print(f"text pages differ: {text_bad}/{len(to_)}")

        ro = render_pages(po, work)
        rn = render_pages(pn, work)
        print(f"== PIXEL (100 dpi) ==")
        pix_bad = 0
        for i in range(min(len(ro), len(rn))):
            a, b = png(ro[i]), png(rn[i])
            if a.shape != b.shape:
                pix_bad += 1
                print(f"page {i+1}: SHAPE DIFF {a.shape} vs {b.shape}")
                continue
            d = np.abs(a - b)
            mean = d.mean()
            changed = (d.max(axis=2) > 8).mean()
            mark = "OK  " if (mean <= PX_MEAN_MAX
                              and changed <= PX_CHANGED_MAX) else "DIFF"
            if mark == "DIFF":
                pix_bad += 1
            print(f"{mark} page {i+1}: mean_abs={mean:.4f} "
                  f"changed_px={changed * 100:.3f}%")

        ok = no == nn and text_bad == 0 and pix_bad == 0
        print("== RESULT ==", "PASS" if ok else "FAIL")
        sys.exit(0 if ok else 1)
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
