"""按替换截图后的实际分页更新目录缓存页码（不增删目录条目）。"""
import os
import re
import sys

import docx
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(__file__))
import pdf_outline  # noqa: E402

WS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(WS, ".tmp", "beautify", "report_stage1.docx")
PDF = os.path.join(WS, ".tmp", "beautify", "stage1.pdf")
OUT = os.path.join(WS, ".tmp", "beautify", "report_numbered.docx")

norm = lambda s: re.sub(r"\s+", "", s)


def set_cached_page(p, number):
    runs = p._p.findall(".//" + qn("w:r"))
    sep = None
    for i, r in enumerate(runs):
        fld = r.find(qn("w:fldChar"))
        if fld is not None and fld.get(qn("w:fldCharType")) == "separate":
            sep = i
            break
    if sep is None:
        raise RuntimeError("no field separator in " + p.text)
    for r in runs[sep + 1:]:
        if r.find(qn("w:fldChar")) is not None:
            break
        t = r.find(qn("w:t"))
        if t is not None and (t.text or "").strip():
            t.text = str(number)
            return
    raise RuntimeError("no cached result run in " + p.text)


outline = pdf_outline.outline_sequence(PDF)
body_start = next(p for d, t, p in outline if norm(t) == "1引言")
page_of = {norm(t): p - body_start + 1 for d, t, p in outline}
print("body_start", body_start, "outline items", len(outline))

doc = docx.Document(SRC)
toc = [p for p in doc.paragraphs
       if p.style.name.lower().startswith("toc") and p.text.strip()]
changed = 0
for p in toc:
    title = p.text.split("\t")[0]
    key = norm(title)
    if key not in page_of:
        raise RuntimeError("outline missing: " + title)
    old = p.text.split("\t")[-1].strip()
    new = page_of[key]
    if str(new) != old:
        changed += 1
        print(f"  {old} -> {new}  {title}")
    set_cached_page(p, new)

if len(toc) != len(outline):
    raise RuntimeError(f"TOC entries {len(toc)} != outline {len(outline)}")
doc.save(OUT)
print(f"updated {changed} of {len(toc)} entries; saved {OUT}")
