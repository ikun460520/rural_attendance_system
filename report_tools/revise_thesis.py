"""修正论文中的格式与文字问题。

处理项：
    1. /Api -> /api
    2. 技术名词写法（Flask-SQLAlchemy 等）
    3. 图表题注与正文引用格式统一
    4. 中文与数字之间的空格
    5. 引言与项目背景的重复段落
    6. 目录页码重算
输出使用 python-docx 重新打包，顺带去掉原包里多余的目录条目。
"""

import copy
import json
import os
import re
import subprocess
import sys

from docx import Document
from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from lxml import etree

WS = r"C:\Users\11111\Documents\deepseek-harness\default-workspace"
SRC = r"C:\Users\11111\Desktop\基于Flask和Vue的农村公益岗位考勤与补贴管理系统-文献修订.docx"
OUT = os.path.join(WS, ".tmp", "revised.docx")
FINAL = r"C:\Users\11111\Desktop\基于Flask和Vue的农村公益岗位考勤与补贴管理系统-修订稿.docx"
PDF = os.path.join(WS, ".tmp", "revised.pdf")

NODE = r"C:\Users\11111\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe"
CLI = (r"D:\AI\DeepSeek\resources\app.asar.unpacked\dsh\node_modules"
       r"\@deepseek-ai\libreoffice-kit\lib\cli.js")

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# 引言里被删掉的两段（与 1.1 项目背景重复），替换成一句过渡
BRIDGE = (
    "目前这项工作仍靠纸质签到表和手工汇总完成：个人在村委会签字，月底专干逐张统计，"
    "再报镇人社所核算。这套办法效率低、易出错，事后也难以核查，"
    "把考勤与补贴核算搬到线上是基层管理中可落地的一步。"
)

RULES = [
    (r"/Api", "/api"),
    (r"Flask\s+SQL\s*Alchemy", "Flask-SQLAlchemy"),
    (r"Flask\s+JWT\s+Extended", "Flask-JWT-Extended"),
    (r"Flask\s+CORS", "Flask-CORS"),
    (r"Vue-router", "vue-router"),
    (r"Python3\.12", "Python 3.12"),
    (r"返回(\d)", r"返回 \1"),
    (r"遇到(\d)", r"遇到 \1"),
    (r"监听(\d+)端口", r"监听 \1 端口"),
    (r"不超过(\d+)秒", r"不超过 \1 秒"),
    (r"(\d)与\s", r"\1 与 "),
]

CAPTION = re.compile(r"^([图表])\s*(\d+)\s*(.+)$")
REF_FIG = re.compile(r"如\s*([图表])\s*(\d+)\s*所示")
REF_TAB = re.compile(r"见\s*([表])\s*(\d+)(?=[。，、；])")

# 中英文之间补空格，参考文献条目除外，避免改动文献标题原貌
SPACE_RULES = [
    (re.compile(r"(?<=[\u4e00-\u9fff])(?=[A-Za-z/])"), " "),
    (re.compile(r"(?<=[A-Za-z])(?=[\u4e00-\u9fff])"), " "),
]


def norm(text):
    return re.sub(r"\s+", " ", text).strip()


def rpr_key(run):
    rpr = run._element.find(qn("w:rPr"))
    return etree.tostring(rpr) if rpr is not None else b""


def set_text(paragraph, text):
    """把整段文字写入第一个 run，其余清空；仅在 run 格式一致时使用。"""
    runs = paragraph.runs
    if not runs:
        paragraph.add_run(text)
        return
    runs[0].text = text
    for run in runs[1:]:
        run.text = ""


def uniform(paragraph):
    keys = {rpr_key(r) for r in paragraph.runs}
    return len(keys) <= 1


def transform_text(text, is_caption=False, allow_space=True):
    original = text
    if is_caption:
        m = CAPTION.match(text.strip())
        if m:
            text = f"{m.group(1)} {m.group(2)}  {m.group(3).strip()}"
    for pattern, repl in RULES:
        text = re.sub(pattern, repl, text)
    text = REF_FIG.sub(lambda m: f"如{m.group(1)} {m.group(2)} 所示", text)
    text = REF_TAB.sub(lambda m: f"见{m.group(1)} {m.group(2)}", text)
    if allow_space:
        for pattern, repl in SPACE_RULES:
            text = pattern.sub(repl, text)
    return text, text != original


def process_paragraph(paragraph, is_caption=False, allow_space=True):
    text = paragraph.text
    if not text.strip():
        return False
    new, changed = transform_text(text, is_caption, allow_space)
    if not changed:
        return False
    if not uniform(paragraph):
        # 格式不一致时逐 run 替换，避免破坏局部样式
        for pattern, repl in RULES:
            for run in paragraph.runs:
                run.text = re.sub(pattern, repl, run.text)
        return True
    set_text(paragraph, new)
    return True


def heading_numbering(paragraphs):
    entries = []
    h1 = h2 = h3 = 0
    for p in paragraphs:
        try:
            style = p.style.name
        except Exception:
            continue
        if style not in ("Heading 1", "Heading 2", "Heading 3"):
            continue
        title = p.text.strip()
        if not title:
            continue
        if style == "Heading 1":
            h1 += 1
            h2 = h3 = 0
            entries.append((1, f"{h1}  {title}"))
        elif style == "Heading 2":
            h2 += 1
            h3 = 0
            entries.append((2, f"{h1}.{h2}  {title}"))
        else:
            h3 += 1
            entries.append((3, f"{h1}.{h2}.{h3}  {title}"))
    return entries


def build(page_map):
    doc = Document(SRC)
    paragraphs = doc.paragraphs

    # 记录需要删除的段落对象（删除会让索引前移）
    dup_second = paragraphs[68]
    bridge = paragraphs[67]
    toc_paras = [p for p in paragraphs if p.style.name.startswith("toc")]
    anchor = None
    for p in paragraphs:
        try:
            if p.style.name == "Heading 1" and p.text.strip() == "引言":
                anchor = p
                break
        except Exception:
            continue

    # 引言去重
    if uniform(bridge):
        set_text(bridge, BRIDGE)
    else:
        set_text(bridge, BRIDGE)
    dup_second._element.getparent().remove(dup_second._element)

    # 正文段落
    for p in doc.paragraphs:
        try:
            style = p.style.name
        except Exception:
            style = "Normal"
        if style.startswith("toc"):
            continue
        is_caption = bool(CAPTION.match(p.text.strip())) and style == "Normal"
        no_space = style == "参考文献内容"
        process_paragraph(p, is_caption, allow_space=not no_space)

    # 表格单元格
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    process_paragraph(p)

    # 目录重建
    entries = heading_numbering(doc.paragraphs)
    entries.append((1, "参考文献"))
    page_map = page_map or {}

    for p in toc_paras:
        p._element.getparent().remove(p._element)

    for level, label in entries:
        target = page_map.get(norm(label), 0)
        if target:
            target = max(target - 1, 1)
        p = anchor.insert_paragraph_before(style=f"toc {level}")
        p.paragraph_format.line_spacing = Pt(20)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.tab_stops.add_tab_stop(
            Cm(14.6), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)

        ppr = p._element.get_or_add_pPr()
        grid = ppr.find(qn("w:snapToGrid"))
        if grid is None:
            grid = OxmlElement("w:snapToGrid")
            spacing_el = ppr.find(qn("w:spacing"))
            if spacing_el is not None:
                spacing_el.addprevious(grid)
            else:
                ppr.append(grid)
        grid.set(qn("w:val"), "0")

        run = p.add_run(label + "\t" + (str(target) if target else "0"))
        run.font.size = Pt(12)

    doc.save(OUT)
    return len(entries)


PPR_ORDER = [
    "pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl",
    "numPr", "suppressLineNumbers", "pBdr", "shd", "tabs", "suppressAutoHyphens",
    "kinsoku", "wordWrap", "overflowPunct", "topLinePunct", "autoSpaceDE", "autoSpaceDN",
    "bidi", "adjustRightInd", "snapToGrid", "spacing", "ind", "contextualSpacing",
    "mirrorIndents", "suppressOverlap", "jc", "textDirection", "textAlignment",
    "textboxTightWrap", "outlineLvl", "divId", "cnfStyle", "rPr", "sectPr", "pPrChange",
]


def validate(path):
    import zipfile
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        assert not any(n.endswith("/") for n in names), "仍有目录条目"
        root = etree.fromstring(z.read("word/document.xml"))
    bad = 0
    for ppr in root.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}pPr"):
        tags = [etree.QName(c).localname for c in ppr]
        idx = [PPR_ORDER.index(t) for t in tags if t in PPR_ORDER]
        if idx != sorted(idx):
            bad += 1
    print("  段落属性顺序违规:", bad)


def to_pdf(src=None, dst=None):
    src = src or OUT
    dst = dst or PDF
    if os.path.exists(dst):
        os.remove(dst)
    r = subprocess.run([NODE, CLI, "convert", "--input", src, "--output", dst],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if not os.path.exists(dst):
        print(r.stdout[-800:], r.stderr[-800:])
        raise SystemExit("PDF 转换失败")
    return dst


def main():
    print("第一遍：修订正文并生成占位页码")
    n = build({})
    print("  目录条目:", n)
    validate(OUT)

    print("导出 PDF 取页码")
    to_pdf()
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from pdf_outline import outline_sequence

    pages = {}
    for _d, title, page in outline_sequence(PDF):
        pages.setdefault(norm(title), page)
    if pages:
        pages.setdefault("参考文献", max(pages.values()) + 1)

    print("第二遍：写入真实页码")
    build(pages)
    validate(OUT)
    to_pdf()
    print("  最终页数:", max(pages.values()) + 1)

    import shutil
    shutil.copyfile(OUT, FINAL)
    print("已输出:", FINAL)


if __name__ == "__main__":
    main()
