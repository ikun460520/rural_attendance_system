"""在用户修改稿基础上替换参考文献并补正文引用标注。

源文件为 .doc 转出的 docx，正文结构保持用户原有六章不变，只做三处增补：
    1. 引言首段补政策依据引用
    2. 引言第四段后插入同类系统综述段
    3. 功能需求末段补模块划分引用
并重建参考文献区与目录页码。
"""

import copy
import json
import os
import re
import subprocess
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from docx.text.paragraph import Paragraph

WS = r"C:\Users\11111\Documents\deepseek-harness\default-workspace"
SRC = os.path.join(WS, ".tmp", "user_edit.docx")
OUT = r"C:\Users\11111\Desktop\毕业\基于Flask和Vue的农村公益岗位考勤与补贴管理系统-文献修订.docx"
FALLBACK = r"C:\Users\11111\Desktop\毕业\基于Flask和Vue的农村公益岗位考勤与补贴管理系统-文献修订2.docx"
PDF = os.path.join(WS, ".tmp", "refs.pdf")
PAGEMAP = os.path.join(WS, ".tmp", "refs_pages.json")

NODE = r"C:\Users\11111\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe"
CLI = (r"D:\DeepSeek\resources\app.asar.unpacked\dsh\node_modules"
       r"\@deepseek-ai\libreoffice-kit\lib\cli.js")

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

POLICY = (
    "岗位补贴从就业补助资金列支，政策要求用人单位对在岗人员实行考勤制度，"
    "人岗不符或不在岗的停止发放补贴，考勤记录因此是补贴发放的前置依据[11]。"
)

RELATED = (
    "同类系统的开发已有不少积累。农业农村与基层管理方向上，肉牛场生产管理系统按养殖环节组织业务，"
    "村级老龄工作管理系统把服务对象档案与日常走访放在同一平台[1][2]；通用管理平台方面，"
    "基于 Django 与 Vue 的煤矿企业员工心理健康平台、基于 Spring Boot 与 Vue 的校园活动管理系统"
    "都采用前后端分离的结构[3][4]。以 Flask 为后端的应用同样常见，涉及企业微信消息接收、"
    "废铅蓄电池回收追溯、AIS 数据分析、展示型网站与企业内网安全等场景[5][6][8][9][10]，"
    "也有研究把它用于形式化验证这类工具型系统[7]。这些工作中的共同做法可以借鉴："
    "按业务对象划分模块，前后端通过接口解耦，权限在服务端按角色校验。"
)

MODULE_REF = "功能模块的划分参考了同类系统按业务对象组织的方式[1][2]。"

REFS = [
    "[1] 易广, 等. 基于Spring Boot+Vue框架的肉牛场生产管理系统设计与应用[J]. "
    "中国农学通报, 2026, 42(3): 189-197.",
    "[2] 孙婕. 山阳开通村级老龄工作管理系统[N]. 商洛日报, 2025-08-18(002).",
    "[3] 刘昶, 李威, 王德志. 基于Django与Vue的煤矿企业员工心理健康平台的设计与实现[J]. "
    "现代计算机, 2024, 30(21): 206-210+216.",
    "[4] 钟育伙. 基于SpringBoot+Vue的校园活动管理系统设计与实现[J]. "
    "电子技术, 2024, 53(10): 56-57.",
    "[5] 陈瑞虹. Python与Flask在企业微信消息接收的应用[J]. "
    "福建电脑, 2024, 40(4): 53-56.",
    "[6] 刘双婷. 基于Flask的废铅蓄电池回收追溯系统的设计与实现[D]. "
    "北京: 首都经济贸易大学, 2022.",
    "[7] 周文帆. 基于Flask的形式化验证系统的设计与实现[D]. 北京: 北京交通大学, 2020.",
    "[8] 任丹, 等. 基于Flask和Vue的AIS数据分析系统设计与开发[J]. "
    "软件, 2019, 40(10): 111-114+120.",
    "[9] 马旭, 王淑丽. 基于Flask框架的展示型网站的设计与实现[J]. "
    "数字技术与应用, 2018, 36(11): 137-138.",
    "[10] 沈宏伟. 基于Flask的企业内网安全系统的设计与实现[D]. "
    "北京: 北京交通大学, 2018.",
    "[11] 人力资源社会保障部, 财政部. 关于做好公益性岗位开发管理有关工作的通知: "
    "人社部发〔2019〕124号[Z]. 2019.",
]


def norm(text):
    return re.sub(r"\s+", " ", text).strip()


def append_text(paragraph, text):
    if paragraph.runs:
        paragraph.runs[-1].text = paragraph.runs[-1].text + text
    else:
        paragraph.add_run(text)


def clone_after(source, text):
    """以 source 为模板，在其后插入同样式段落。"""
    new_el = copy.deepcopy(source._p)
    source._p.addnext(new_el)
    paragraph = Paragraph(new_el, source._parent)
    for run in paragraph.runs[1:]:
        run._element.getparent().remove(run._element)
    if paragraph.runs:
        paragraph.runs[0].text = text
    else:
        paragraph.add_run(text)
    return paragraph


def heading_numbering(paragraphs):
    """按标题层级生成带编号的目录条目。"""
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
            entries.append((1, f"{h1}  {title}", title))
        elif style == "Heading 2":
            h2 += 1
            h3 = 0
            entries.append((2, f"{h1}.{h2}  {title}", title))
        else:
            h3 += 1
            entries.append((3, f"{h1}.{h2}.{h3}  {title}", title))
    return entries


def build(page_map):
    doc = Document(SRC)
    paragraphs = doc.paragraphs

    intro = paragraphs[66]
    work = paragraphs[69]
    func = paragraphs[100]
    ref_anchor = paragraphs[247]
    toc_paras = [p for p in paragraphs if p.style.name.startswith("toc")]

    anchor = None
    for p in paragraphs:
        try:
            if p.style.name == "Heading 1" and p.text.strip() == "引言":
                anchor = p
                break
        except Exception:
            continue

    # 封面分隔符
    for p in paragraphs[:14]:
        for run in p.runs:
            if "，" in run.text:
                run.text = run.text.replace("，", "：")

    # 正文引用
    append_text(intro, POLICY)
    clone_after(work, RELATED)
    append_text(func, MODULE_REF)

    # 参考文献区
    title_el = copy.deepcopy(ref_anchor._p)
    ref_anchor._p.addprevious(title_el)
    title = Paragraph(title_el, ref_anchor._parent)
    title.style = doc.styles["参考文献标题"]
    for run in title.runs[1:]:
        run._element.getparent().remove(run._element)
    if title.runs:
        title.runs[0].text = "参考文献"
    else:
        title.add_run("参考文献")

    ref_anchor.style = doc.styles["参考文献内容"]
    if ref_anchor.runs:
        ref_anchor.runs[0].text = REFS[0]
    else:
        ref_anchor.add_run(REFS[0])
    cursor = ref_anchor
    for item in REFS[1:]:
        cursor = clone_after(cursor, item)

    # 正文另起一页，避免目录排满后正文接在目录页上
    if anchor is not None:
        anchor.paragraph_format.page_break_before = True

    # 目录重建
    entries = heading_numbering(paragraphs)
    entries.append((1, "参考文献", "参考文献"))
    page_map = page_map or {}

    for p in toc_paras:
        p._element.getparent().remove(p._element)

    for level, label, key in entries:
        if anchor is None:
            break
        # 书签标题形如 1 引言，与目录标签一致
        target = page_map.get(norm(label), 0)
        if target:
            target = max(target - 1, 1)
        p = anchor.insert_paragraph_before(style=f"toc {level}")
        p.paragraph_format.line_spacing = Pt(20)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.tab_stops.add_tab_stop(
            Cm(14.6), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)

        # snapToGrid 必须排在 tabs 之后、spacing 之前，顺序错了 Word 会判为损坏
        from docx.oxml import OxmlElement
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
    print("已生成:", OUT)
    print("目录条目:", len(entries), " 参考文献:", len(REFS))
    validate(OUT)


PPR_ORDER = [
    "pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl",
    "numPr", "suppressLineNumbers", "pBdr", "shd", "tabs", "suppressAutoHyphens",
    "kinsoku", "wordWrap", "overflowPunct", "topLinePunct", "autoSpaceDE", "autoSpaceDN",
    "bidi", "adjustRightInd", "snapToGrid", "spacing", "ind", "contextualSpacing",
    "mirrorIndents", "suppressOverlap", "jc", "textDirection", "textAlignment",
    "textboxTightWrap", "outlineLvl", "divId", "cnfStyle", "rPr", "sectPr", "pPrChange",
]


def validate(path):
    """检查段落属性子元素顺序，顺序错乱会导致 Word 拒绝打开。"""
    import zipfile
    from lxml import etree

    with zipfile.ZipFile(path) as z:
        data = z.read("word/document.xml")
    root = etree.fromstring(data)
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

    bad = 0
    for ppr in root.iter(ns + "pPr"):
        tags = [etree.QName(c).localname for c in ppr]
        idx = [PPR_ORDER.index(t) for t in tags if t in PPR_ORDER]
        if idx != sorted(idx):
            bad += 1
    print("段落属性顺序违规:", bad)
    if bad:
        raise SystemExit("存在顺序违规，文件可能无法打开")


def to_pdf():
    if os.path.exists(PDF):
        os.remove(PDF)
    subprocess.run(
        [NODE, CLI, "convert", "--input", OUT, "--output", PDF],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if not os.path.exists(PDF):
        raise SystemExit("PDF 导出失败")


def count_pages(path):
    data = open(path, "rb").read()
    best = 0
    for match in re.finditer(rb"/Type\s*/Pages", data):
        chunk = data[match.end():match.end() + 400]
        found = re.search(rb"/Count\s+(\d+)", chunk)
        if found:
            best = max(best, int(found.group(1)))
    return best or 1


def main():
    print("第一遍：写入文献与占位页码")
    build({})

    print("导出 PDF 取页码")
    to_pdf()
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from pdf_outline import outline_sequence

    pages = {}
    for _depth, title, page in outline_sequence(PDF):
        pages.setdefault(norm(title), page)
    pages.setdefault("参考文献", count_pages(PDF))
    with open(PAGEMAP, "w", encoding="utf-8") as fh:
        json.dump(pages, fh, ensure_ascii=False, indent=2)
    print(f"解析 {len(pages)} 条标题，共 {count_pages(PDF)} 页")

    print("第二遍：写入真实页码")
    build(pages)
    to_pdf()
    print("最终共", count_pages(PDF), "页")

    final = {}
    for _depth, title, page in outline_sequence(PDF):
        final.setdefault(norm(title), page)
    bad = [(k, pages[k], final[k]) for k in pages if k in final and final[k] != pages[k]]
    print("页码不一致:", len(bad))
    for k, a, b in bad[:5]:
        print("  ", k, a, b)


if __name__ == "__main__":
    main()
