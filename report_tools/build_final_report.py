"""在已写好的期末作业草稿上补图、改数并整理前置页版式。

输出到 .tmp/final_report.docx，由后续脚本更新目录页码后再复制到桌面。
"""
import os
import sys

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Emu, Inches, Pt

sys.stdout.reconfigure(encoding="utf-8")

WS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = r"C:\Users\11111\Desktop\软件工程期末作业-查亚哲.docx"
OUT = os.path.join(WS, ".tmp", "final_report.docx")
IMG_DIR = os.path.join(WS, "screenshots_final")

doc = docx.Document(SRC)
ps = doc.paragraphs

# ---------------------------------------------------------------- 1. 文字修订
def replace_in_runs(par, old, new, expect=1):
    hits = 0
    for run in par.runs:
        if old in run.text:
            hits += run.text.count(old)
            run.text = run.text.replace(old, new)
    if hits != expect:
        raise RuntimeError(f"替换次数异常 {old!r}: {hits} != {expect} | {par.text[:40]}")


for idx in (24, 105, 281):
    replace_in_runs(ps[idx], "四百九十五条", "五百一十条")

replace_in_runs(ps[31], "495 attendance records", "510 attendance records")
replace_in_runs(ps[188], "Axios 1.12", "Axios 1.22")

ps[150].runs[0].text = (
    "用例三，请假。张德旺因家中老人住院需要照看，提前两天在系统中提交两天请假申请。"
    "专干批准后，系统把这两天写为请假考勤，既不算缺勤，也不计入补贴天数，本月出勤天数变为十九天，"
    "应发金额相应减少两天。"
)
ps[151].runs[0].text = (
    "用例四，补贴核算与发放。月末专干点击核算，系统按本月考勤生成八条补贴记录，其中张德旺出勤十九天，"
    "日补贴八十元，应发一千五百二十元，未触及二千零八十元的月度封顶。专干批量提交后，管理员审批通过，"
    "发放完成后标记为已发放，流水记录了提交、审批、发放三个环节。"
)
replace_in_runs(ps[179], "4-3", "4-5")
replace_in_runs(ps[181], " 4-3 ", " 4-5 ")

# ---------------------------------------------------------------- 2. 前置页版式
# 封面：缩小顶部图片、去掉多余空段，使封面在 LibreOffice 下也保持一页
shape = doc.inline_shapes[0]
shape.width = Cm(11.2)
shape.height = Cm(9.45)
p0 = ps[0]
p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
p0.paragraph_format.first_line_indent = 0
ps[13].paragraph_format.space_before = Pt(18)

for idx in (1, 2, 3, 4, 7, 9, 11, 12, 20, 34):
    el = ps[idx]._p
    el.getparent().remove(el)

# 摘要正文统一为小四，中英文摘要各占一页
for idx in (23, 24, 26, 30, 31, 33):
    for run in ps[idx].runs:
        run.font.size = Pt(12)

# 目录另起一页
ps[35].paragraph_format.page_break_before = True


# ---------------------------------------------------------------- 3. 插入插图
def add_body_paragraph(anchor, text):
    p = anchor.insert_paragraph_before(style="Normal")
    p.paragraph_format.first_line_indent = Emu(304800)
    p.paragraph_format.line_spacing = 1.5
    run = p.add_run(text)
    run.font.name = "宋体"
    rpr = run._r.get_or_add_rPr()
    rfonts = rpr.find(docx.oxml.ns.qn("w:rFonts"))
    if rfonts is None:
        rfonts = docx.oxml.OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(docx.oxml.ns.qn("w:eastAsia"), "宋体")
    rfonts.set(docx.oxml.ns.qn("w:ascii"), "Times New Roman")
    rfonts.set(docx.oxml.ns.qn("w:hAnsi"), "Times New Roman")
    return p


def add_heading(anchor, text):
    p = anchor.insert_paragraph_before(text, style="Heading 3")
    return p


def add_picture(anchor, filename, caption, width_cm=14.2):
    p = anchor.insert_paragraph_before(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = 0
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    run = p.add_run()
    run.add_picture(os.path.join(IMG_DIR, filename), width=Cm(width_cm))
    cap = anchor.insert_paragraph_before(style="Caption")
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.first_line_indent = 0
    cap.paragraph_format.space_after = Pt(6)
    cr = cap.add_run(caption)
    cr.font.size = Pt(10.5)
    rpr = cr._r.get_or_add_rPr()
    rfonts = docx.oxml.OxmlElement("w:rFonts")
    rfonts.set(docx.oxml.ns.qn("w:eastAsia"), "宋体")
    rfonts.set(docx.oxml.ns.qn("w:ascii"), "Times New Roman")
    rfonts.set(docx.oxml.ns.qn("w:hAnsi"), "Times New Roman")
    rpr.insert(0, rfonts)
    return p, cap


# 3.3 节末尾：系统用例图（放在“非功能需求分析”标题之前）
anchor_usecase = ps[153]
add_body_paragraph(
    anchor_usecase,
    "系统三类参与者与主要用例的关系如图3-1所示。乡镇管理员负责岗位设置、人员档案、补贴审批、统计报表与通知公告；"
    "村级专干负责本村考勤审核、请假审批、补贴核算与提交；公益岗人员负责签到签退、查看本人考勤与补贴、提交请假申请。",
)
add_picture(anchor_usecase, "usecase_diagram.png", "图 3-1 系统用例图")

# 4.2 节末尾：两张业务流程图（放在“数据库设计”标题之前）
anchor_db = ps[177]

add_heading(anchor_db, "考勤打卡流程")
add_body_paragraph(
    anchor_db,
    "考勤打卡是系统使用频率最高的流程。在岗人员进入考勤页面后点击签到，后端先校验账号是否绑定人员档案、是否存在在岗岗位分配以及当日是否已经签到，"
    "再读取岗位规定的上班时间与迟到宽限，按服务器当前时间判定正常或迟到，并写入签到时间与定位信息。签退时必须已经签到且尚未签退，"
    "系统按签到与签退的时间差计算工作分钟数，若签退时间早于岗位下班时间减去早退宽限且原状态不是迟到，则记为早退；工时低于岗位最低要求时给出提示。"
    "村级专干和乡镇管理员可以审核异常记录，或对漏签、缺勤情况补录考勤。完整流程如图4-3所示。",
)
add_picture(anchor_db, "flow_attendance.png", "图 4-3 考勤打卡流程")

add_heading(anchor_db, "补贴核算与发放流程")
add_body_paragraph(
    anchor_db,
    "补贴核算按月进行。专干或管理员选择月份发起核算后，服务层遍历所有在岗分配，对每名人员查询当月考勤，只统计正常、迟到、早退三种状态且未被驳回的记录；"
    "出勤天数取记录条数，总工时取各条记录工时之和，应发金额等于出勤天数乘以岗位日补贴标准，超过月度封顶时按封顶金额计。"
    "已有补贴记录若处于已审批或已发放状态则保持不变，否则更新草稿；随后由专干批量提交，管理员审批通过或驳回，发放完成后标记为已发放，"
    "每个环节都写入补贴流水。完整流程如图4-4所示。",
)
add_picture(anchor_db, "flow_subsidy.png", "图 4-4 补贴核算与发放流程")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
doc.save(OUT)
print("saved", OUT)
print("paragraphs", len(doc.paragraphs), "shapes", len(doc.inline_shapes))
