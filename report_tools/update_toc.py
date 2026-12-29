"""按渲染后的 PDF 书签更新目录缓存页码，并为新增的三级标题补两条目录。"""
import copy
import json
import os
import re
import sys

import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(__file__))
import pdf_outline  # noqa: E402

WS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(WS, ".tmp", "final_report.docx")
PDF = os.path.join(WS, ".tmp", "final_pass1.pdf")
OUT = os.path.join(WS, ".tmp", "final_report_numbered.docx")

norm = lambda s: re.sub(r"\s+", "", s)
outline = pdf_outline.outline_sequence(PDF)
body_start = next(p for d, t, p in outline if norm(t) == "1引言")
page_of = {norm(t): p - body_start + 1 for d, t, p in outline}
print("body_start", body_start, "outline items", len(outline))

doc = docx.Document(SRC)


def toc_paragraphs():
    return [p for p in doc.paragraphs if p.style.name.lower().startswith("toc") and p.text.strip()]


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


def add_bookmark(heading, name, bid):
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), str(bid))
    start.set(qn("w:name"), name)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), str(bid))
    heading._p.insert(1, start)
    heading._p.append(end)


def make_toc_entry(template_p, number_text, title_text, page_text, anchor):
    new_p = copy.deepcopy(template_p._p)
    hl = new_p.find(qn("w:hyperlink"))
    hl.set(qn("w:anchor"), anchor)
    runs = hl.findall(qn("w:r"))
    # 前三个 run 依次是编号、空格、标题
    runs[0].find(qn("w:t")).text = number_text
    runs[1].find(qn("w:t")).text = " "
    runs[2].find(qn("w:t")).text = title_text
    for instr in hl.findall(qn("w:instrText")):
        if "PAGEREF" in (instr.text or ""):
            instr.text = f"PAGEREF {anchor} \\h"
    sep = None
    for i, r in enumerate(runs):
        fld = r.find(qn("w:fldChar"))
        if fld is not None and fld.get(qn("w:fldCharType")) == "separate":
            sep = i
            break
    for r in runs[sep + 1:]:
        if r.find(qn("w:fldChar")) is not None:
            break
        t = r.find(qn("w:t"))
        if t is not None and (t.text or "").strip():
            t.text = str(page_text)
            break
    return new_p


# ---- 为新增的 4.2.4 / 4.2.5 标题加书签并补目录条目
headings = {norm(p.text): p for p in doc.paragraphs if p.style.name == "Heading 3"}
new_entries = [
    ("4.2.4", "考勤打卡流程", "_Toc_rpt424", 9101),
    ("4.2.5", "补贴核算与发放流程", "_Toc_rpt425", 9102),
]
toc = toc_paragraphs()
template = next(p for p in toc if norm(p.text.split("\t")[0]) == norm("4.2.3接口设计"))
anchor_43 = next(p for p in toc if norm(p.text.split("\t")[0]) == norm("4.3数据库设计"))
for num, title, anchor, bid in new_entries:
    full = norm(num + title)
    if full in {norm(p.text.split("\t")[0]) for p in toc_paragraphs()}:
        continue
    heading = headings[norm(title)]
    add_bookmark(heading, anchor, bid)
    page = page_of[full]
    new_el = make_toc_entry(template, num, title, page, anchor)
    anchor_43._p.addprevious(new_el)
    print("added TOC entry", num, title, page)

# ---- 更新所有目录条目缓存页码
updated = 0
for p in toc_paragraphs():
    title = p.text.split("\t")[0]
    key = norm(title)
    if key not in page_of:
        raise RuntimeError("outline missing: " + title)
    set_cached_page(p, page_of[key])
    # 目录条目略收紧行距，使 58 条目录完整落在 3 页内
    spacing = p._p.find(qn("w:pPr")).find(qn("w:spacing"))
    if spacing is not None:
        spacing.set(qn("w:line"), "280")
        spacing.set(qn("w:lineRule"), "auto")
    updated += 1
print("updated entries", updated)

doc.save(OUT)
print("saved", OUT)
