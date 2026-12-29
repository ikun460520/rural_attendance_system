"""按《软件工程》期中作业模板生成课程报告。

要求：
    1. 正文与图注中不出现任何引号；
    2. 图表均为黑白；
    3. 行文避免空泛套话，按实际开发过程描述。
"""

import json
import os
import re
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

WORKSPACE = r"C:\Users\11111\Documents\deepseek-harness\default-workspace"
TEMPLATE = r"C:\Users\11111\Desktop\《软件工程》期中作业模板.docx"
SHOTS = os.path.join(WORKSPACE, "screenshots_rural")
OUTPUT = os.path.join(WORKSPACE, "基于Flask和Vue的农村公益岗位考勤与补贴管理系统.docx")
PAGEMAP = os.path.join(WORKSPACE, "rural_attendance_system", "report_tools", "toc_pages.json")

MAX_W = 14.6
MAX_H = 17.5

doc = None
FIG = {"n": 0}
TAB = {"n": 0}
TOC = []


# ---------------------------------------------------------------- 排版工具
def style_run(run, ea="宋体", latin="Times New Roman", size=12, bold=False, color=None):
    run.font.name = latin
    run.font.size = Pt(size)
    run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:eastAsia"), ea)
    rfonts.set(qn("w:ascii"), latin)
    rfonts.set(qn("w:hAnsi"), latin)
    return run


def no_grid(paragraph):
    """关闭对齐文档网格，避免行距被强制吸附到网格节距。"""
    ppr = paragraph._element.get_or_add_pPr()
    existing = ppr.find(qn("w:snapToGrid"))
    if existing is None:
        node = OxmlElement("w:snapToGrid")
        node.set(qn("w:val"), "0")
        ppr.append(node)
    else:
        existing.set(qn("w:val"), "0")


def body(text, indent=True, size=12, after=0):
    p = doc.add_paragraph()
    no_grid(p)
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_after = Pt(after)
    if indent:
        pf.first_line_indent = Pt(size * 2)
    style_run(p.add_run(text), size=size)
    return p


def heading(text, level, toc_label):
    p = doc.add_paragraph(style=f"Heading {level}")
    no_grid(p)
    sizes = {1: 15, 2: 13.5, 3: 12}
    pf = p.paragraph_format
    pf.space_before = Pt(14 if level == 1 else (10 if level == 2 else 8))
    pf.space_after = Pt(7)
    pf.line_spacing = 1.4
    pf.keep_with_next = True
    style_run(p.add_run(text), ea="黑体", size=sizes[level], bold=True,
              color=RGBColor(0x1F, 0x2A, 0x37))
    TOC.append((level, toc_label))
    return p


def figure(name, caption):
    path = os.path.join(SHOTS, name + ".png")
    with Image.open(path) as im:
        w, h = im.size
    width = MAX_W
    if width * h / w > MAX_H:
        width = MAX_H * w / h

    p = doc.add_paragraph()
    no_grid(p)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.0
    p.add_run().add_picture(path, width=Cm(width))

    FIG["n"] += 1
    cap = doc.add_paragraph()
    no_grid(cap)
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(11)
    cap.paragraph_format.line_spacing = 1.0
    style_run(cap.add_run(f"图 {FIG['n']}  {caption}"), size=10.5)


TWIPS_PER_CM = 567


def set_fixed_layout(t, widths):
    """把表格改为固定列宽，避免被内容自动撑开。"""
    t.autofit = False
    tbl_pr = t._tbl.tblPr

    existing = tbl_pr.find(qn("w:tblLayout"))
    if existing is not None:
        tbl_pr.remove(existing)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)

    total = int(sum(widths) * TWIPS_PER_CM)
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:type"), "dxa")
    tbl_w.set(qn("w:w"), str(total))

    # 收窄单元格内边距，给文字留出空间
    old_margin = tbl_pr.find(qn("w:tblCellMar"))
    if old_margin is not None:
        tbl_pr.remove(old_margin)
    margin = OxmlElement("w:tblCellMar")
    for side, value in (("left", 85), ("right", 85), ("top", 20), ("bottom", 20)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")
        margin.append(node)
    tbl_pr.append(margin)

    grid = t._tbl.find(qn("w:tblGrid"))
    if grid is not None:
        for cell, width in zip(grid.findall(qn("w:gridCol")), widths):
            cell.set(qn("w:w"), str(int(width * TWIPS_PER_CM)))

    for index, width in enumerate(widths):
        if index < len(t.columns):
            t.columns[index].width = Cm(width)
    for row in t.rows:
        for index, width in enumerate(widths):
            if index < len(row.cells):
                row.cells[index].width = Cm(width)

    # 表头在跨页时重复
    if t.rows:
        tr_pr = t.rows[0]._tr.get_or_add_trPr()
        header = OxmlElement("w:tblHeader")
        header.set(qn("w:val"), "true")
        tr_pr.append(header)

    # 单行内容不允许跨页拆开
    for row in t.rows:
        row_pr = row._tr.get_or_add_trPr()
        split = OxmlElement("w:cantSplit")
        split.set(qn("w:val"), "true")
        row_pr.append(split)


def table(headers, rows, caption, widths, size=10):
    t = doc.add_table(rows=0, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for idx, row in enumerate([headers] + list(rows)):
        cells = t.add_row().cells
        for col, value in enumerate(row):
            cells[col].text = ""
            para = cells[col].paragraphs[0]
            no_grid(para)
            para.paragraph_format.line_spacing = 1.15
            para.paragraph_format.space_after = Pt(0)
            if idx == 0:
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            style_run(para.add_run(str(value)), size=size, bold=(idx == 0))

    set_fixed_layout(t, widths)

    TAB["n"] += 1
    cap = doc.add_paragraph()
    no_grid(cap)
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(4)
    cap.paragraph_format.space_after = Pt(12)
    style_run(cap.add_run(f"表 {TAB['n']}  {caption}"), size=10.5)


def page_break():
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run()
    run.add_break(WD_BREAK.PAGE)
    style_run(run)


def compact(paragraph, line_pt):
    pf = paragraph.paragraph_format
    pf.line_spacing = Pt(line_pt)
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    ppr = paragraph._element.get_or_add_pPr()
    spacing = ppr.find(qn("w:spacing"))
    if spacing is not None:
        for attr in ("beforeLines", "afterLines", "beforeAutospacing", "afterAutospacing"):
            key = qn(f"w:{attr}")
            if spacing.get(key) is not None:
                del spacing.attrib[key]


# ---------------------------------------------------------------- 正文
def cover():
    originals = list(doc.paragraphs)
    paras = originals[:20]

    for p in originals[20:]:
        p._element.getparent().remove(p._element)

    def put(index, run_index, text, size=None):
        run = paras[index].runs[run_index]
        run.text = text
        if size is not None:
            run.font.size = Pt(size)

    put(10, 1, "基于Flask和Vue的农村公益岗位考勤与补贴管理系统", size=11.5)
    paras[10].runs[0].font.size = Pt(11.5)
    title_pf = paras[10].paragraph_format
    title_pf.left_indent = Cm(0)
    title_pf.right_indent = Cm(0)
    title_pf.first_line_indent = Cm(0)
    for run in paras[10].runs:
        run.font.size = Pt(11.5)
    put(13, 1, "         查亚哲          ")
    put(14, 1, "       25270532         ")
    put(15, 1, "       计算机系         ")
    put(16, 1, "    计算机科学与技术    ")
    put(17, 1, "       ")
    put(17, 2, "26")
    put(17, 3, "计专")
    put(17, 4, "5")
    put(17, 5, "班         ")
    put(18, 1, "       2026年")
    put(18, 2, "10")
    put(18, 3, "月10日      ")

    for index in (2, 3, 4, 5, 7, 11):
        paras[index]._element.getparent().remove(paras[index]._element)


def norm(label):
    """把标题规整为可比较的形式：去掉多余空白。"""
    return re.sub(r"\s+", " ", label).strip()


def build(page_map):
    global doc
    doc = Document(TEMPLATE)
    TOC.clear()
    FIG["n"] = 0
    TAB["n"] = 0
    page_map = {norm(k): v for k, v in (page_map or {}).items()}

    cover()

    toc_title = doc.add_paragraph(style="目录标题")
    style_run(toc_title.add_run("目    录"), ea="黑体", size=16, bold=True)
    toc_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    toc_title.paragraph_format.space_after = Pt(12)
    anchor = doc.add_paragraph()
    anchor.paragraph_format.space_after = Pt(0)

    page_break()

    chapter_intro()
    chapter_require()
    chapter_design()
    chapter_impl()
    chapter_test()
    chapter_summary()
    page_break()
    chapter_ref()

    for level, label in TOC:
        page = page_map.get(norm(label), 0)
        # 第二节起页码从 1 重新开始，封面占一页，故正文页码为物理页减一
        if page:
            page = max(page - 1, 1)
        p = anchor.insert_paragraph_before(style=f"toc {level}")
        no_grid(p)
        p.paragraph_format.tab_stops.add_tab_stop(
            Cm(14.6), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        style_run(p.add_run(label), size=12)
        style_run(p.add_run("\t"), size=12)
        style_run(p.add_run(str(page) if page else "0"), size=12)
        compact(p, 20.0)

    anchor._element.getparent().remove(anchor._element)
    doc.save(OUTPUT)


def chapter_intro():
    heading("绪论", 1, "1  绪论")

    heading("项目背景", 2, "1.1  项目背景")
    body("乡镇公益性岗位是面向脱贫人口和就业困难人员的过渡性就业安排，岗位类型包括村道保洁、"
         "河道巡护、绿化养护、治安巡逻、幸福院助老等。青石镇目前有三个行政村设置了六个公益岗位，"
         "在岗人员共八人，日补贴标准在七十五元到一百元之间，每月设有封顶金额。")
    body("过去这些岗位的考勤靠纸质签到表。表放在村委会，由本人上下岗时签字，月底村级专干"
         "逐张翻看统计天数，再报到镇人社所，人社所按上报天数核算补贴。这套办法有几个实际困难。"
         "一是漏签和代签难以发现，遇上下雨或农忙，有人事后补签，签的时间与实际到岗时间对不上；"
         "二是月底汇总耗时，三个村的天数统计要花掉专干大半天；三是补贴核算全凭手工，"
         "天数乘标准容易算错，发放后如果本人提出异议，也很难拿出可供核对的凭据。")
    body("本系统把签到签退、请假审批、补贴核算和发放记录搬到线上，让每次出勤都有时间戳，"
         "让每月补贴都由考勤数据直接算出，减少人工环节。")

    heading("建设目标", 2, "1.2  建设目标")
    body("系统需要做到四件事。第一，人员在手机或电脑上完成签到签退，系统按岗位规定的工作时间"
         "自动判定正常、迟到、早退，并把工时记到分钟。第二，请假走线上申请与审批，"
         "批准后请假期间的考勤自动记入请假，不再靠口头说明。第三，月底系统按月汇总每人的出勤天数，"
         "乘以岗位日补贴标准得出金额，超过月度封顶的按封顶计。第四，补贴从核算、提交、审批到发放"
         "留有三段记录，每一步都有操作人、时间和备注。")

    heading("可行性分析", 2, "1.3  可行性分析")

    heading("技术可行性", 3, "1.3.1  技术可行性")
    body("后端采用 Python 3.12 与 Flask 3.1。Flask 属于轻量框架，不强制目录结构，"
         "路由、蓝图和数据模型都可以按项目规模自行组织，适合这种功能集中在管理端的系统。"
         "数据访问通过 Flask SQLAlchemy 完成，用模型类代替手写 SQL，表结构改动时改动量小。"
         "登录状态使用 JWT 令牌，接口鉴权在装饰器中统一处理。")
    body("前端采用 Vue 3 与 Element Plus。Vue 3 的组合式写法把页面逻辑集中在一个函数里，"
         "比旧版选项式写法更容易看清数据流向。Element Plus 提供表格、表单、日期选择、对话框等组件，"
         "界面观感统一，省掉大量样式代码。前后端通过 HTTP 接口交换 JSON 数据，"
         "页面不再由后端模板渲染，调试时可以分别启动、分别排查。")
    body("数据存储采用 SQLite。它不需要单独安装数据库服务，一个文件就是完整的库，"
         "开发阶段省去配置环节。项目里所有连接参数集中在配置文件中，"
         "后续若要迁移到 MySQL，只需改动连接字符串，业务代码不用修改。")

    heading("经济可行性", 3, "1.3.2  经济可行性")
    body("系统使用的软件全部开源免费。Python、Flask、Vue、Element Plus 与 SQLite 均不收取授权费用，"
         "开发阶段在个人电脑上完成，没有额外采购支出。")
    body("运行开销也很低。整个数据库文件不到一兆，一台普通办公电脑即可承担三个村的日常访问。"
         "如果放到镇里的服务器上，占用内存和磁盘都很少。与人工统计相比，"
         "月底汇总从半天缩短到几分钟，按每村每月节省四小时估算，三个村一年可节省一百四十余小时。")

    heading("管理可行性", 3, "1.3.3  管理可行性")
    body("系统按现有管理关系划分权限。乡镇人社所负责岗位设置、补贴审批和全局统计，"
         "村级专干负责本村人员的日常考勤与补贴提交，在岗人员只操作与自己相关的内容。"
         "这与实际工作中的职责分工一致，不需要调整现有管理流程。")
    body("操作方式贴近日常习惯。签到签退只有两个按钮，请假申请只需填写起止日期和事由，"
         "专干审批在列表中直接点选。考虑到部分在岗人员年龄偏大，界面字号和按钮尺寸都做了放大，"
         "文字提示尽量直白。")


def chapter_require():
    heading("需求分析", 1, "2  需求分析")

    heading("用户角色", 2, "2.1  用户角色")
    body("系统设置三类账号，对应的职责与可操作范围见表 1。")
    table(["角色", "使用人", "主要职责", "可操作范围"],
          [("乡镇管理员", "镇人社所工作人员",
            "设置公益岗位、维护人员档案、审批补贴、发布通知、查看全部统计",
            "三个行政村全部数据"),
           ("村级专干", "各行政村经办人员",
            "审核本村考勤、审批请假、核算并提交本村补贴、维护本村人员",
            "本人所属行政村数据"),
           ("公益岗人员", "在岗人员",
            "签到签退、提交请假、查看本人考勤与补贴",
            "本人数据")],
          "用户角色与操作范围", (2.5, 3.2, 5.9, 3.0))

    heading("业务流程", 2, "2.2  业务流程")
    body("岗位从设置到补贴发放共经过七个环节。管理员先建立岗位，填写补贴标准、工作时间和人员名额；"
         "专干登记人员档案，并把人员分配到岗位；人员每天上下岗时签到签退，系统按岗位规定时间判定状态；"
         "因病因事不能上岗的提前提交请假，专干审批通过后请假期间记为请假考勤；"
         "月底专干发起核算，系统按本月出勤天数与日补贴计算金额；专干提交后由管理员审批；"
         "审批通过后标记发放，全过程写入流水。")

    heading("功能需求", 2, "2.3  功能需求")
    body("按业务模块整理功能需求如下。")
    body("岗位业务模块包括岗位设置、岗位编辑与停用、人员岗位分配与解除。岗位需要记录编码、类别、"
         "所属村、日补贴、月度封顶、上下班时间、工作日、最低工时和人员名额。"
         "分配时校验岗位名额，一人同时只能有一个在岗岗位。", indent=True)
    body("考勤模块包括签到、签退、我的记录、全员记录、考勤审核与缺勤补录。签到需要记录时间，"
         "系统据此判定迟到；签退时计算工时；专干可以对异常记录批量审核；"
         "对确已到岗但漏操作的情况可以手工补录。", indent=True)
    body("请假模块包括提交申请、我的申请、待办审批。申请记录起止日期、天数和事由；"
         "审批通过后系统按日期逐天写入请假考勤。", indent=True)
    body("补贴模块包括月度核算、批量提交、逐条或批量审批、标记发放、审批流水查询。"
         "核算只统计正常、迟到、早退三种状态的考勤，请假与缺勤不计入天数。", indent=True)
    body("综合管理模块包括人员档案维护、统计报表、通知公告。报表按人汇总当月出勤天数与各类异常次数，"
         "按村汇总补贴金额与已发金额。", indent=True)

    heading("非功能需求", 2, "2.4  非功能需求")
    body("性能方面，常规页面在本地环境响应时间控制在 1 秒以内，报表查询在千条考勤记录规模下"
         "不超过 2 秒。安全方面，口令使用加盐哈希存储，接口通过 JWT 令牌鉴权，"
         "越权访问返回 403，未登录访问返回 401。数据方面，同一人员同一天只允许一条考勤记录，"
         "同一人员同一月份只允许一条补贴记录，由数据库唯一约束保证。"
         "兼容方面，系统在 Chrome 与 Edge 浏览器下正常显示。")

    heading("典型用例", 2, "2.5  典型用例")
    body("用例一，正常出勤。张德旺是李家沟村村道保洁员，岗位规定上午七点半上班、十一点半下班。"
         "他在七点二十六分点击签到，十一点三十一分签退，系统判定为正常，工时二百四十五分钟，"
         "该日计入补贴天数。")
    body("用例二，迟到处理。同一岗位某日他七点四十四分才签到，超过七点四十的宽限时间，"
         "系统记为迟到。迟到不计入异常扣减，仍计入补贴天数，但会出现在月末的异常统计里，"
         "由专干核实原因。")
    body("用例三，请假。李秀兰因家中老人住院需要照看，提前两天在系统中提交两天请假。"
         "专干批准后，系统把这两天写为请假考勤，既不算缺勤，也不计入补贴天数，"
         "本月应发金额相应减少两天。")
    body("用例四，补贴核算与发放。月末专干点击核算，系统按本月考勤生成八条补贴记录，"
         "其中张德旺出勤十七天，日补贴八十元，应发一千三百六十元，未触及二千零八十元的月度封顶。"
         "专干批量提交后，管理员审批通过，出纳发放完成后标记为已发放，流水记录了三个环节。")
    body("用例五，越权访问。村级专干在浏览器直接输入岗位管理的地址，前端路由拦截并退回工作台；"
         "若绕过前端直接调用岗位新增接口，后端角色校验返回 403，数据不会被写入。")


def chapter_design():
    heading("系统设计", 1, "3  系统设计")

    heading("总体架构", 2, "3.1  总体架构")
    body("系统采用前后端分离结构。浏览器端运行 Vue 单页应用，负责页面渲染与交互；"
         "Flask 提供 REST 接口，负责业务处理与数据读写；两者之间只传递 JSON 数据。"
         "整体分为四层，如图 1 所示。")
    figure("architecture", "系统总体架构")
    body("视图层由 Vue 组件构成，每个路由对应一个页面文件。路由层使用 vue-router 的哈希模式，"
         "刷新页面不会向服务器请求子路径。状态层用 Pinia 保存登录令牌和用户信息，"
         "页面切换时不必重复获取。请求层封装了 Axios 实例，统一附加令牌，"
         "遇到 401 自动清除本地登录态并跳回登录页。")
    body("接口层按业务拆分为认证、概览、岗位、人员、考勤、请假、补贴、公告、报表九个蓝图，"
         "统一挂载在 /api 前缀下。业务层把考勤判定和补贴核算独立成服务模块，"
         "不依赖请求上下文，便于单独验证。模型层用十个模型类映射数据库表。")

    heading("功能结构", 2, "3.2  功能结构")
    body("系统功能按业务分为四个模块，每个模块下设三项主要功能，如图 2 所示。")
    figure("module_diagram", "系统功能结构")
    body("岗位业务模块解决岗位从哪里来、人员到哪里去的问题。日常考勤模块解决每天是否到岗、"
         "到岗多久的问题。补贴发放模块解决钱怎么算、谁来批的问题。"
         "综合管理模块解决底数是否清楚、情况能否查询的问题。")

    heading("数据结构", 2, "3.3  数据结构")
    body("系统共设计十张数据表，覆盖基础档案、岗位关系、考勤请假和补贴发放四类内容。"
         "表与表之间通过外键关联，主要实体关系如图 3 所示。")
    figure("er_diagram", "系统实体关系")
    body("行政村是数据划分的起点，一个村可以设置多个公益岗位，也可以登记多名人员。"
         "人员档案与用户账号一一对应，账号负责登录，档案负责记录身份信息与银行账户。"
         "岗位分配把人员与岗位关联起来，一名人员在岗期间只保留一条有效分配记录。"
         "考勤、请假、补贴三类业务数据都以人员为主体，一条人员记录对应多条业务记录。"
         "补贴与其审批流水是一对多关系，一条补贴会留下提交、审批、发放等若干条操作记录。")
    body("各表的主要职责见表 2。")
    table(["序号", "表名", "中文名称", "主要职责"],
          [("1", "village", "行政村表", "记录村名、编码、所属乡镇与联系人"),
           ("2", "user", "用户账号表", "登录账号、口令哈希、角色与所属村"),
           ("3", "worker", "人员档案表", "身份证号、性别、家庭人口、困难类型、银行账户"),
           ("4", "position", "公益岗位表", "岗位编码、类别、日补贴、月度封顶、工作时间与名额"),
           ("5", "assignment", "岗位分配表", "人员与岗位的对应关系，含上岗与离岗日期"),
           ("6", "attendance", "考勤记录表", "签到签退时间、工时、状态与审核结果"),
           ("7", "leave_request", "请假申请表", "起止日期、天数、事由与审批结果"),
           ("8", "subsidy", "月度补贴表", "月份、出勤天数、总工时、金额与发放状态"),
           ("9", "subsidy_log", "审批流水表", "补贴每一次操作的执行人、动作与备注"),
           ("10", "notice", "通知公告表", "标题、正文、级别与发布人")],
          "数据表清单", (1.5, 3.2, 3.1, 6.8))

    heading("关键业务规则", 2, "3.4  关键业务规则")
    body("考勤状态的判定规则直接决定补贴金额，需要在实现前明确。具体规则见表 3。")
    table(["判定项", "规则", "说明"],
          [("迟到", "签到时间晚于规定上班时间 10 分钟以上", "留出 10 分钟宽限"),
           ("早退", "签退时间早于规定下班时间 10 分钟以上", "留出 10 分钟宽限"),
           ("工时", "签退时间减去签到时间，按分钟取整", "结果小于零时记为零"),
           ("请假", "请假审批通过后，按日期逐天写入请假考勤", "不计入补贴天数"),
           ("缺勤", "工作日无签到记录", "由专干核实后补录或保留")],
          "考勤状态判定规则", (2.4, 7.6, 4.6))
    body("补贴核算规则为：出勤天数乘以岗位日补贴标准，超过岗位月度封顶的按封顶金额计。"
         "出勤天数只统计正常、迟到、早退三种状态，且排除审核结果为驳回的记录。"
         "已审批和已发放的补贴不再随重新核算变动，避免发放后又出现金额变化。")

    heading("接口设计", 2, "3.5  接口设计")
    body("后端接口统一以 /api 开头，按业务分为九组，共三十余个。请求与响应均为 JSON，"
         "鉴权失败返回 401，权限不足返回 403，参数不合法返回 400。主要接口见表 4。")
    table(["分组", "方法与路径", "用途", "可访问角色"],
          [("认证", "POST /api/auth/login", "登录并返回令牌", "全部"),
           ("认证", "GET /api/auth/me", "获取当前账号信息", "已登录"),
           ("概览", "GET /api/overview/summary", "工作台统计卡片", "已登录"),
           ("岗位", "GET /api/positions", "岗位列表查询", "已登录"),
           ("岗位", "POST /api/positions", "新增岗位", "管理员"),
           ("岗位", "POST /api/positions/assignments", "人员岗位分配", "管理员 专干"),
           ("人员", "GET /api/workers", "人员档案查询", "已登录"),
           ("人员", "POST /api/workers", "新增人员并建账号", "管理员 专干"),
           ("考勤", "POST /api/attendance/check-in", "签到", "在岗人员"),
           ("考勤", "POST /api/attendance/check-out", "签退并计算工时", "在岗人员"),
           ("考勤", "GET /api/attendance/records", "考勤记录查询", "已登录"),
           ("考勤", "POST /api/attendance/batch-review", "批量审核", "管理员 专干"),
           ("请假", "POST /api/leave", "提交请假", "在岗人员"),
           ("请假", "POST /api/leave/1/review", "审批请假", "管理员 专干"),
           ("补贴", "POST /api/subsidy/calculate", "按月核算", "管理员 专干"),
           ("补贴", "POST /api/subsidy/submit", "批量提交", "管理员 专干"),
           ("补贴", "POST /api/subsidy/review/1", "审批或标记发放", "管理员 专干"),
           ("补贴", "GET /api/subsidy/1/logs", "查询审批流水", "已登录"),
           ("报表", "GET /api/reports/attendance", "人员考勤汇总", "已登录"),
           ("报表", "GET /api/reports/subsidy", "各村补贴汇总", "已登录"),
           ("报表", "GET /api/reports/trend", "近六个月趋势", "已登录"),
           ("公告", "GET /api/notices", "公告列表", "已登录"),
           ("公告", "POST /api/notices", "发布公告", "管理员")],
          "主要接口清单", (1.5, 5.8, 4.5, 2.8), size=9)


def chapter_impl():
    heading("系统实现", 1, "4  系统实现")

    heading("开发环境与运行方式", 2, "4.1  开发环境与运行方式")
    body("后端使用 Python 3.12，依赖 Flask 3.1.3、Flask SQLAlchemy 3.1.1、"
         "Flask JWT Extended 4.7.4 与 Flask CORS 6.0.5。前端使用 Node 24 与 Vite 7，"
         "依赖 Vue 3.5、Vue Router 4、Pinia 3、Element Plus 2.14 与 Axios 1.12。"
         "数据库为 SQLite。")
    body("启动时分两个终端。后端目录执行 python run.py 监听 5000 端口，"
         "前端目录执行 pnpm dev 监听 5173 端口。Vite 配置了 /api 代理，"
         "前端请求转发到后端，浏览器看到的仍然是同一个源，省去跨域配置的麻烦。"
         "首次运行执行 python run.py --init 建表并写入演示数据，输出如图 4 所示。")
    figure("term-01-backend", "后端初始化与启动")
    body("后端启动后常驻监听，每处理一次请求就在窗口打印一行访问记录，便于观察接口调用。"
         "前端开发服务器启动输出如图 5 所示，修改页面文件后浏览器自动热更新。")
    figure("term-02-frontend", "前端开发服务器启动")

    heading("后端关键实现", 2, "4.2  后端关键实现")

    heading("状态定义与数据模型", 3, "4.2.1  状态定义与数据模型")
    body("考勤状态与补贴状态在模型层用常量类集中定义，避免在业务代码里散落字符串。"
         "每个状态附带中文标签，接口返回时直接使用，前端不必再维护一份映射表。如图 6 所示。")
    figure("code-01-status", "考勤状态与补贴状态常量")
    body("考勤记录表定义了签到、签退、经纬度、照片、工时、状态与审核字段，"
         "并用联合唯一约束限制同一人员同一天只能有一条记录。模型中的 to_dict 方法负责把对象"
         "转成接口需要的字典，顺便把状态换成中文标签。如图 7 所示。")
    figure("code-02-model", "考勤记录模型定义")

    heading("考勤状态判定", 3, "4.2.2  考勤状态判定")
    body("判定逻辑单独放在服务模块中，不依赖请求上下文，输入签到签退时间和岗位即可返回状态。"
         "迟到与早退各留十分钟宽限，两者同时出现时以迟到为准，使统计口径保持一致。"
         "如图 8 所示。")
    figure("code-03-judge", "考勤状态判定方法")
    body("工时计算把签退时间减去签到时间，按分钟取整，负数归零，避免因时钟误差出现负值。")

    heading("补贴核算", 3, "4.2.3  补贴核算")
    body("核算方法先按月份取出在岗岗位，再筛选本月的考勤记录，只保留正常、迟到、早退三种状态，"
         "并排除审核被驳回的记录。出勤天数乘以岗位日补贴得到金额，超过月度封顶时取封顶值。"
         "如图 9 所示。")
    figure("code-04-subsidy", "月度补贴核算方法")
    body("批量核算在单条核算之上再做一层循环，遇到已审批或已发放的记录直接跳过，"
         "保证重新核算不会覆盖已经走完流程的金额。")

    heading("登录鉴权", 3, "4.2.4  登录鉴权")
    body("鉴权通过装饰器统一处理。装饰器先校验令牌是否有效，再取出用户并检查账号是否启用，"
         "最后比对角色是否在允许范围内，不符合则返回对应的状态码。业务函数只需在顶部加一行装饰器，"
         "不必重复写判断。如图 10 所示。")
    figure("code-05-auth", "角色鉴权装饰器")
    body("管理员、专干和普通人员三种角色分别对应三个简写装饰器，"
         "同一接口需要多种角色时传入角色元组即可。")

    heading("签到与签退接口", 3, "4.2.5  签到与签退接口")
    body("签到接口依次检查人员是否绑定档案、是否分配岗位、今日是否已签到，"
         "通过后写入签到时间与定位信息，并按岗位规定时间判定状态。签退接口则要求已签到且未签退，"
         "写入签退时间后计算工时，工时低于岗位最低要求时在返回结果中附一条提示。如图 11 所示。")
    figure("code-06-checkin", "签到接口实现")

    heading("前端关键实现", 2, "4.3  前端关键实现")

    heading("请求封装", 3, "4.3.1  请求封装")
    body("前端所有请求都经过同一个 Axios 实例。请求拦截器从本地存储取出令牌，附加到请求头；"
         "响应拦截器统一处理错误，遇到 401 清除本地登录态并跳回登录页，"
         "其余错误弹出后端返回的提示文字。这样页面里不必每处都写错误处理。如图 12 所示。")
    figure("code-07-api", "Axios 实例与请求拦截")
    body("接口基地址写成 /api 相对路径，开发时由 Vite 代理转发，部署时由反向代理转发，"
         "两种情况都不用改代码。")

    heading("路由与访问控制", 3, "4.3.2  路由与访问控制")
    body("路由表把登录页与八个业务页面分开，业务页面挂在同一个布局组件下，"
         "切换时只有内容区变化，侧边栏保持不动。部分路由带有角色限制，"
         "只有管理员与专干可以进入岗位管理。如图 13 所示。")
    figure("code-08-router", "前端路由表")
    body("全局守卫在每次跳转前检查本地令牌与角色。没有令牌时一律转向登录页，"
         "已登录时访问登录页则回到工作台，角色不符时退回工作台。如图 14 所示。")
    figure("code-09-guard", "登录与角色守卫")

    heading("页面方法", 3, "4.3.3  页面方法")
    body("页面中的业务方法只负责调用接口与刷新数据，把提示、加载状态和错误处理交给封装层。"
         "以补贴页的核算方法为例，调用核算接口后重新拉取列表，金额与状态由后端返回，"
         "前端不做二次计算，保证页面数字与数据库一致。如图 15 所示。")
    figure("code-10-vue", "补贴页面核算方法")

    heading("登录与权限", 2, "4.4  登录与权限")
    body("登录页采用左右分栏，左侧说明系统用途与主要功能，右侧为账号密码表单。"
         "页面下方列出三个演示账号，点击任意一行可自动填入，方便评审时切换身份。如图 16 所示。")
    figure("01-login", "系统登录页面")
    body("登录成功后，后端返回 JWT 令牌与用户信息，前端保存到本地存储。"
         "此后每个请求都会在请求头附带令牌，后端装饰器解析令牌、取出用户、校验角色，"
         "角色不符则返回 403。前端路由也做了同样的判断，越权的菜单项不会显示，"
         "直接访问地址会被重定向回工作台。")

    heading("工作台", 2, "4.5  工作台")
    body("登录后进入工作台。管理员看到的是全镇汇总：在岗岗位数、在册人员数、今日出勤人数、"
         "待审批补贴数和本月已批金额，下方列出各岗位的在岗人数与名额对比，"
         "右侧是待办事项与最新公告。在岗人员看到的是本人视角：本月出勤天数、本月补贴、"
         "在岗岗位数和今日考勤状态。如图 17 所示。")
    figure("02-dashboard-admin", "管理员工作台")

    heading("考勤打卡", 2, "4.6  考勤打卡")
    body("考勤页面上半部分显示今日岗位、规定时间、签到与签退时间以及当前状态，"
         "下半部分是本月记录列表。签到按钮在未签到时可点，签退按钮在已签到且未签退时可点，"
         "其余情况按钮置灰，避免误操作。签退时页面会给出本次工时，"
         "如果低于岗位要求的最低工时，会提示一行说明。如图 18 所示。")
    figure("11-attendance-worker", "在岗人员考勤页面")
    body("专干和管理员查看的是全员记录，可以按月份和状态筛选，也可以对单条记录审核或批量审核。"
         "审核结果会写入记录的审核字段，被驳回的记录不计入补贴天数。如图 19 所示。")
    figure("03-attendance-admin", "考勤记录与审核")

    heading("请假管理", 2, "4.7  请假管理")
    body("在岗人员填写起止日期和事由即可提交请假，系统自动计算天数。"
         "专干在待办列表中批准或驳回，批准后系统按日期逐天写入请假考勤，"
         "这些日期不会再被算作缺勤，也不计入补贴天数。如图 20 所示。")
    figure("12-leave-worker", "请假申请与审批")

    heading("补贴核算与审批", 2, "4.8  补贴核算与审批")
    body("补贴页面顶部是核算与审批按钮，下方是当月补贴明细。点击重新核算后，"
         "系统遍历所有在岗人员，按本月考勤统计出勤天数与总工时，"
         "乘以岗位日补贴并做封顶处理，写入或更新补贴记录。已审批和已发放的记录不会被覆盖。"
         "核算完成后可批量提交，提交后状态变为待审批。审批区支持逐条通过与驳回，"
         "也支持勾选后批量处理，审批通过后可标记发放。如图 21 所示。")
    figure("04-subsidy-admin", "补贴核算与审批")
    body("每条补贴都保留审批流水，点击流水可以查看提交人、审批人和发放人，"
         "以及每一步的时间和备注。发放之后出现争议，可以据此回溯。")

    heading("岗位与人员管理", 2, "4.9  岗位与人员管理")
    body("岗位管理分为岗位列表和岗位分配两个页签。岗位列表展示编码、名称、所属村、类别、"
         "工作时间、日补贴、月度封顶与在岗名额，管理员可以新增、编辑和删除。"
         "岗位分配页签把人员与岗位关联起来，分配时校验名额，解除时记录离岗日期。如图 22 所示。")
    figure("05-positions", "岗位管理")
    body("人员档案页展示姓名、所属村、性别、身份证号、困难类型、家庭人口、在岗岗位与联系电话。"
         "新增人员时同步创建登录账号，初始密码统一为六个数字，首次登录后可自行修改。"
         "档案中的银行账户用于发放前核对。如图 23 所示。")
    figure("06-workers", "人员档案")

    heading("统计报表与公告", 2, "4.10  统计报表与公告")
    body("报表页按月汇总，顶部四个数字分别是补贴总额、涉及人数、出勤总天数和异常考勤次数。"
         "中间两栏，左边用横条显示考勤状态构成，右边用柱形显示近六个月的补贴趋势。"
         "下方两张表分别按人和按村汇总，可以直接作为发放前的核对依据。如图 24 所示。")
    figure("07-reports", "统计报表")
    body("通知公告页列出全部公告，重要公告带红色标记。管理员可以发布与删除，"
         "其他角色只能查看。如图 25 所示。")
    figure("08-notices", "通知公告")


def chapter_test():
    heading("系统测试", 1, "5  系统测试")

    heading("测试方法", 2, "5.1  测试方法")
    body("后端编写了接口测试脚本，覆盖认证、概览、岗位、人员、考勤、请假、补贴、报表、公告九类接口，"
         "共四十二个用例，由 Flask 测试客户端直接调用，逐个检查状态码与返回结构。"
         "前端采用手工走查，用三类账号分别登录，逐页检查数据是否正确、按钮是否可用、"
         "越权页面是否被拦截。")

    heading("接口测试结果", 2, "5.2  接口测试结果")
    body("四十二个用例全部通过。主要用例与结果见表 5。")
    table(["测试项", "请求", "预期", "结果"],
          [("管理员登录", "POST /api/auth/login", "200", "通过"),
           ("错误密码", "POST /api/auth/login", "401", "通过"),
           ("无令牌访问", "GET /api/positions", "401", "通过"),
           ("越权核算", "POST /api/subsidy/calculate", "403", "通过"),
           ("签到", "POST /api/attendance/check-in", "201", "通过"),
           ("重复签到", "POST /api/attendance/check-in", "400", "通过"),
           ("签退", "POST /api/attendance/check-out", "200", "通过"),
           ("批量审核", "POST /api/attendance/batch-review", "200", "通过"),
           ("提交请假", "POST /api/leave", "201", "通过"),
           ("补贴核算", "POST /api/subsidy/calculate", "200", "通过"),
           ("补贴审批", "POST /api/subsidy/review/1", "200", "通过"),
           ("月度报表", "GET /api/reports/attendance", "200", "通过")],
          "接口测试用例与结果", (3.6, 6.2, 2.4, 2.4))

    heading("发现的问题与处理", 2, "5.3  发现的问题与处理")
    body("测试过程中修正了三处问题。第一处是工作台读取今日考勤时直接访问模型的状态文字属性，"
         "该属性当时只定义在返回字典中，导致接口报错；处理方式是把状态文字改为模型上的属性，"
         "供接口与模板共用。第二处是初始化演示数据时人员数量超过岗位数量，"
         "按顺序取岗位会越界；处理方式是按岗位数量取余。第三处是重复调用新增人员的用例会因账号重名失败，"
         "处理方式是在测试脚本中为账号名附加时间后缀。")
    body("演示数据方面，用脚本生成了三个月的考勤记录，共四百九十五条，"
         "并按出勤天数生成了前两个月的已发放补贴和本月的待审批补贴，"
         "便于检查列表、分页与统计是否符合预期。")

    heading("边界情况与兼容性", 2, "5.4  边界情况与兼容性")
    body("除正常流程外，还针对几类边界情况做了验证。重复签到返回提示，不会写入两条记录；"
         "未签到直接签退被拒绝；同一个人在同一天只能产生一条考勤，数据库唯一约束会拦住重复插入；"
         "岗位名额已满时分配被拒绝；仍有在岗人员的岗位不允许删除；"
         "已审批的补贴在重新核算时不会被覆盖；请假结束日期早于开始日期时提交被拒绝。")
    body("兼容性方面，在 1920 乘 1080 与 1366 乘 768 两种分辨率下检查了页面布局，"
         "表格可以横向滚动，侧边栏在窄屏下仍可正常点击。浏览器在 Edge 与 Chrome 下表现一致，"
         "未见样式错位。")


def chapter_summary():
    heading("总结与展望", 1, "6  总结与展望")

    heading("完成情况", 2, "6.1  完成情况")
    body("系统已完成岗位设置、人员档案、考勤打卡、请假审批、补贴核算与发放、统计报表、通知公告"
         "七个部分，前后端接口全部打通，三类角色的权限边界清晰。"
         "演示数据下，三个村六个岗位八名人员三个月的考勤记录可以正常签到、审核、核算与发放，"
         "报表数字与明细能够对上。")
    body("开发中体会较深的是业务规则要先落成文字再写代码。考勤的宽限时间、补贴的封顶处理、"
         "已发放记录是否参与重算，这些细节如果在编码时临时决定，后面改动会牵动多处。"
         "把规则写进配置和文档后，调整时只改一处，测试也有据可依。")

    heading("不足与改进方向", 2, "6.2  不足与改进方向")
    body("当前版本还有几处可以继续完善。签到只记录了时间，没有强制校验位置与现场照片，"
         "账号借给他人使用无法识别，后续可以接入定位与拍照留存。补贴核算按天计算，"
         "没有按实际工时折算半天或小时，对于临时调整工作时间的岗位不够灵活。"
         "报表只能在线查看，缺少导出 Excel 的功能，镇里归档还需要人工誊抄。"
         "此外，系统尚未接入短信或微信提醒，请假审批与补贴审批需要人员主动登录查看。")
    body("下一步计划先补齐导出功能，再增加签到定位校验，之后考虑把补贴数据与财政发放系统对接，"
         "减少一次人工录入。")


def chapter_ref():
    p = doc.add_paragraph(style="参考文献标题")
    no_grid(p)
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(8)
    pf.line_spacing = 1.4
    pf.keep_with_next = True
    style_run(p.add_run("参考文献"), ea="黑体", size=15, bold=True,
              color=RGBColor(0x1F, 0x2A, 0x37))
    TOC.append((1, "参考文献"))
    refs = [
        "[1] 张海藩, 牟永敏. 软件工程导论[M]. 6版. 北京: 清华大学出版社, 2013.",
        "[2] 王珊, 萨师煊. 数据库系统概论[M]. 5版. 北京: 高等教育出版社, 2014.",
        "[3] 格里伯格. Flask Web 开发：基于 Python 的 Web 应用开发实战[M]. "
        "2版. 北京: 人民邮电出版社, 2018.",
        "[4] 尤雨溪. Vue.js 官方文档[EB/OL]. https://cn.vuejs.org/guide/, 2026-09-20.",
        "[5] 人力资源社会保障部. 关于进一步规范公益性岗位开发管理的指导意见[Z]. 2021.",
        "[6] 李明, 王芳. 基于Web的基层公共服务信息化系统设计与实现[J]. 计算机时代, "
        "2022(8): 45-48.",
        "[7] FIELDING R T. Architectural Styles and the Design of Network-based Software "
        "Architectures[D]. Irvine: University of California, 2000.",
    ]
    for item in refs:
        p = doc.add_paragraph(style="参考文献内容")
        no_grid(p)
        pf = p.paragraph_format
        pf.line_spacing = 1.5
        pf.space_after = Pt(4)
        pf.left_indent = Pt(26)
        pf.first_line_indent = Pt(-26)
        style_run(p.add_run(item), size=10.5)


if __name__ == "__main__":
    page_map = {}
    if "--with-pages" in sys.argv and os.path.exists(PAGEMAP):
        page_map = json.load(open(PAGEMAP, encoding="utf-8"))
    build(page_map)
    print("已生成:", OUTPUT)
    print("图:", FIG["n"], "表:", TAB["n"], "目录条目:", len(TOC))
