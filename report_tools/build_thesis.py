"""按课程要求重写论文正文。

结构：
    第一章 引言
    第二章 相关技术介绍
    第三章 系统分析（可行性分析、用户角色介绍）
    第四章 系统总体功能与实现（总体功能、管理员功能、普通用户功能、公共功能）
    参考文献

以现有文档为底稿，保留封面、页面设置与样式，正文全部重写。
"""

import json
import os
import re
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

WS = r"C:\Users\11111\Documents\deepseek-harness\default-workspace"
SOURCE = os.path.join(WS, ".tmp", "thesis_template.docx")
OUTPUT = os.path.join(WS, ".tmp", "thesis_build.docx")
FINAL = r"C:\Users\11111\Desktop\毕业\基于Flask和Vue的农村公益岗位考勤与补贴管理系统.docx"
SHOTS = os.path.join(WS, "screenshots_rural")
PAGEMAP = os.path.join(WS, "rural_attendance_system", "report_tools", "thesis_pages.json")

MAX_W = 14.6
MAX_H = 16.5

doc = None
FIG = {"n": 0}
TOC = []


# ------------------------------------------------------------------ 排版工具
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
    ppr = paragraph._element.get_or_add_pPr()
    node = ppr.find(qn("w:snapToGrid"))
    if node is None:
        node = OxmlElement("w:snapToGrid")
        ppr.append(node)
    node.set(qn("w:val"), "0")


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
    """标题编号直接写在文字里，避免样式自动编号与目录标签不一致。"""
    p = doc.add_paragraph(style=f"Heading {level}")
    no_grid(p)

    ppr = p._element.get_or_add_pPr()
    numpr = ppr.get_or_add_numPr()
    numpr.get_or_add_ilvl().val = 0
    numpr.get_or_add_numId().val = 0

    sizes = {1: 15, 2: 13.5, 3: 12}
    pf = p.paragraph_format
    pf.space_before = Pt(14 if level == 1 else (10 if level == 2 else 8))
    pf.space_after = Pt(7)
    pf.line_spacing = 1.4
    pf.keep_with_next = True
    style_run(p.add_run(toc_label), ea="黑体", size=sizes[level], bold=True,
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
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width))

    FIG["n"] += 1
    cap = doc.add_paragraph()
    no_grid(cap)
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(11)
    cap.paragraph_format.line_spacing = 1.0
    style_run(cap.add_run(f"图 {FIG['n']}  {caption}"), size=10.5)


def page_break():
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run()
    from docx.enum.text import WD_BREAK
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


def norm(label):
    return re.sub(r"\s+", " ", label).strip()


# ------------------------------------------------------------------ 封面与清空
def prepare_cover():
    """保留封面十四个段落（第十三段带分节符），删除其余内容。"""
    originals = list(doc.paragraphs)
    keep = originals[:14]

    for p in originals[14:]:
        p._element.getparent().remove(p._element)
    for t in list(doc.tables):
        t._tbl.getparent().remove(t._tbl)

    # 标题行与信息行里的全角逗号改成冒号
    for p in keep:
        for run in p.runs:
            if "，" in run.text:
                run.text = run.text.replace("，", "：")


# ------------------------------------------------------------------ 正文
def chapter_intro():
    heading("引言", 1, "第一章  引言")

    heading("研究背景", 2, "1.1  研究背景")
    body("公益性岗位是政府为安置就业困难人员设置的过渡性就业岗位，服务对象多为脱贫人口、"
         "低保对象、残疾人以及零就业家庭成员。岗位内容以村道保洁、河道巡护、绿化养护、"
         "治安巡逻、公共设施管护为主，工作地点分散在村组之间，报酬以岗位补贴的形式按月发放。"
         "这类岗位单个规模不大，却直接关系到困难群体的基本生活，是基层就业帮扶体系中最贴近群众的一环。"
         "近年来，各级人社部门对公益性岗位的开发与管理提出了更细的要求，"
         "强调岗位设置要合理、人员选聘要公开、考勤考核要规范、补贴发放要准确[8]。")
    body("青石镇目前有三个行政村设置了六个公益性岗位，在岗人员八人，"
         "日补贴标准在七十五元到一百元之间，并设有月度封顶金额。岗位由镇人社所统一设置，"
         "人员由各村推荐、镇里审核后上岗，补贴按月核算后通过银行代发到个人账户。"
         "这套流程在纸质条件下运行了多年，基本能够维持。但随着岗位数量增加和监管要求提高，"
         "手工管理方式的局限逐渐显现出来。")
    body("从管理链条上看，这项工作涉及岗位设置、人员选聘、日常考勤、请假审批、补贴核算、"
         "发放到户六个环节，每个环节都会产生需要保存的记录。纸质条件下，这些记录分散在村委会的签到表、"
         "专干手写的汇总表和人社所的发放台账里，彼此之间缺少关联。一旦某个环节出问题，"
         "从头核对要翻好几处材料，耗时而且容易遗漏。把这条链条迁移到统一的信息系统中，"
         "是提高管理效率、减少争议的可行办法。")
    body("从政策层面看，公益性岗位的管理重点正在从有没有岗位转向岗位管得好不好。"
         "岗位补贴来自财政资金，使用绩效需要说得清；人员在岗情况直接关系到补贴该不该发、发多少；"
         "群众对公平的感受，很大程度上取决于考勤与发放是否透明。这些要求靠纸质台账很难满足，"
         "需要一套能够留存过程记录、能够随时查询核对的信息系统来支撑[8]。")

    heading("存在的问题", 2, "1.2  存在的问题")
    body("一是考勤记录的真实性难以保证。签到表放在村委会，由本人上下岗时签字，"
         "遇上下雨、农忙或者临时有事，漏签的情况时有发生，事后补签也难以分辨。"
         "签表上只有一个时间，没有其他佐证，是否真的到岗、到了多久，事后无法核实。"
         "个别地方出现过代签的情况，由于缺少现场信息，管理人员只能凭印象判断。")
    body("二是月底汇总费时费力。村级专干需要逐张翻看签到表，按人统计出勤天数，再汇总成表报到镇人社所。"
         "三个村合计，这项工作每月要占用专干大半天时间。遇上人员变动、表格填写不清或者字迹难辨，"
         "还要重新核对，实际耗时往往更多。汇总表在传递过程中如果有涂改，事后也很难说清原始数据是什么。")
    body("三是补贴核算容易出错。补贴金额等于出勤天数乘以日补贴标准，还要考虑月度封顶、请假扣除等规则。"
         "手工计算时，天数数错一位、标准记错一档，都会导致金额偏差。"
         "发放之后如果本人提出异议，由于缺少完整的原始记录，很难给出令人信服的答复，"
         "既影响群众对政策的信任，也增加了基层干部的工作负担。")

    heading("研究内容与目标", 2, "1.3  研究内容与目标")
    body("针对上述问题，本课题设计并实现一套基于 Flask 与 Vue 的农村公益岗位考勤与补贴管理系统，"
         "把考勤登记、请假审批、补贴核算与发放记录迁移到线上。系统需要达到以下目标。")
    body("第一，人员在手机或电脑上完成签到签退，系统按岗位规定的工作时间自动判定正常、迟到、早退，"
         "并把工时精确到分钟。签到时间一经写入不允许随意修改，避免事后补签的情况。")
    body("第二，请假走线上申请与审批。人员填写起止日期和事由，专干在待办列表中批准或驳回，"
         "批准后由系统按日期逐天写入请假考勤，这些日期不再被算作缺勤，也不再依赖口头说明。")
    body("第三，月末系统按出勤天数自动核算补贴，超过月度封顶的按封顶计，"
         "补贴的提交、审批、发放三个环节都留下操作记录，谁在什么时候做了什么，都能查到。")
    body("第四，按人和按村提供统计报表，把出勤天数、异常次数、应发金额、已发金额汇总到一张表上，"
         "为发放前的核对提供依据，也为镇里掌握整体情况提供数据支撑。")
    body("在实现上，系统采用前后端分离的结构。后端负责业务处理与数据读写，前端负责页面渲染与交互，"
         "两者之间只传递 JSON 数据。这样的划分使界面调整不影响业务逻辑，也便于后续把系统迁移到移动端。"
         "软件工程的基本方法贯穿开发过程，需求分析、总体设计、详细设计、编码与测试按阶段推进[1]。")
    body("开发过程采用小步推进的方式。先实现岗位、人员、考勤三条主线，跑通签到签退与记录查询，"
         "确认数据模型立得住；再补充请假与补贴核算，把业务规则固化成代码；最后完善报表与公告。"
         "每个阶段结束都执行一次接口测试，发现问题立即回改，避免缺陷堆积到最后难以定位。")

    heading("论文组织结构", 2, "1.4  论文组织结构")
    body("本文共分四章。第一章介绍课题背景、当前做法存在的问题以及研究内容与目标；"
         "第二章介绍系统所使用的后端框架、前端框架与开发运行环境；"
         "第三章进行可行性分析，并说明系统的两类用户角色及其职责；"
         "第四章给出系统的总体功能结构，并按角色介绍各功能模块的实现情况，配以界面截图。")


def chapter_tech():
    heading("相关技术介绍", 1, "第二章  相关技术介绍")

    heading("后端技术", 2, "2.1  后端技术")
    body("后端采用 Flask 框架。Flask 是用 Python 编写的轻量级 Web 框架，核心只提供路由分发与请求上下文，"
         "数据库、认证、跨域等功能通过扩展接入，开发者可以按项目实际需要挑选[3][5]。"
         "这种设计的好处是项目结构自由，不必迁就框架的既有约定，对于功能集中在管理端、"
         "规模不大的系统来说比较合适。本系统的后端按业务拆成九个蓝图，分别对应认证、概览、岗位、"
         "人员、考勤、请假、补贴、公告与报表，每个蓝图负责一组相关接口，代码边界清楚，便于排查问题。")
    body("数据访问使用 Flask-SQLAlchemy。它在 SQLAlchemy 之上封装了 Flask 的应用上下文，"
         "用模型类描述数据表，用会话对象完成增删改查，避免手写大量重复的 SQL 语句[2]。"
         "系统共定义十张表的模型，字段类型、长度、默认值、外键与唯一约束都在模型里声明，"
         "建表时由框架自动生成。实体之间的关系也写在模型里，查询时可以直接通过属性访问关联对象，"
         "不必自己拼接连接条件。")
    body("蓝图把相关接口组织在一起，注册时统一挂上前缀，路由表一眼能看清哪个地址属于哪块业务。"
         "需要调整某一组接口的路径时，只改蓝图注册处，不必逐个函数修改。各蓝图只依赖模型与服务，"
         "彼此之间不直接调用，新增业务时按同样方式挂载即可，不会牵动已有代码。")
    body("登录状态使用 JWT 令牌[9]。用户通过账号密码登录后，服务端校验口令哈希，签发一串带有过期时间的令牌。"
         "后续请求把令牌放在请求头里，服务端解析令牌取出用户身份，再判断角色是否允许访问该接口。"
         "令牌本身携带全部必要信息，服务端不需要保存会话，也就没有会话共享的问题。"
         "口令使用加盐哈希存储，即使数据库文件泄露，也无法直接还原出原始密码。")
    body("数据存储选用 SQLite[10]。它是文件型数据库，不需要单独安装服务进程，一个文件就是完整的库。"
         "对于三个村、八名人员、每月几百条考勤记录的规模，SQLite 完全够用，备份时复制文件即可。"
         "系统把所有连接参数集中在配置文件中，后续如果数据量增长需要迁移到 MySQL，"
         "只需改动连接字符串，业务代码不用修改。")

    heading("前端技术", 2, "2.2  前端技术")
    body("前端使用 Vue 3。Vue 采用数据驱动的方式描述界面，开发者声明数据与视图的对应关系，"
         "数据变化时视图自动更新，不必手动操作 DOM 节点[4]。Vue 3 引入的组合式写法把同一功能用到的"
         "响应式数据、计算属性与函数组织在同一个位置，相比按选项分组的旧写法，"
         "更容易看清一段逻辑的完整脉络，也便于把公共逻辑抽成独立函数复用。")
    body("页面切换由 Vue Router 管理。系统使用哈希模式，地址栏中井号之后的部分变化不会向服务器发起请求，"
         "刷新页面也不会出现找不到资源的情况。路由表里为部分页面配置了角色限制，"
         "并在全局守卫中检查登录令牌与角色，没有登录时统一转向登录页，角色不符时退回工作台。"
         "这样即使有人直接在地址栏输入页面路径，也进不去没有权限的界面。")
    body("登录信息保存在 Pinia 中。Pinia 是 Vue 官方推荐的状态管理库[12]，把跨页面共享的数据集中存放，"
         "任何组件都可以读取和修改。系统用它保存令牌与当前用户信息，侧边栏据此决定显示哪些菜单，"
         "页面据此决定显示哪些按钮，避免在每个组件里重复读取本地存储。"
         "退出登录时清空这部分状态，页面随即回到未登录的表现。")
    body("界面组件使用 Element Plus。它提供了表格、表单、日期选择、对话框、消息提示等常用组件，"
         "样式统一，交互细节已经处理妥当，开发者只需按业务组装[6]。系统里的记录列表、审批弹窗、"
         "日期筛选都是用这些组件搭起来的。考虑到部分在岗人员年龄偏大，表格行高、字号与按钮尺寸都做了放大，"
         "提示文字尽量直白，减少误操作。")
    body("前后端通信由 Axios 完成。系统封装了一个 Axios 实例，请求拦截器负责从本地存储取出令牌"
         "并附加到请求头，响应拦截器负责统一处理错误：遇到未登录时清除本地状态并跳回登录页，"
         "其余错误弹出后端返回的提示文字。页面里的业务方法因此只需关注数据本身，"
         "不必每处都写一遍错误处理。")
    body("各页面的结构保持一致：顶部是标题与说明，中间是筛选条件，下方是记录列表，"
         "涉及修改时弹出对话框。这种一致性降低了学习成本，使用者在一个页面学会的操作方式，"
         "可以套用到其他页面，也便于后续统一调整间距与配色。")

    heading("开发与运行环境", 2, "2.3  开发与运行环境")
    body("开发环境为 Windows 操作系统，后端使用 Python 3.12，前端使用 Node.js 24。"
         "前端构建工具选用 Vite[11]，启动速度快，修改文件后浏览器自动热更新。"
         "开发阶段后端监听 5000 端口，前端监听 5173 端口，Vite 配置了代理，"
         "把以 /api 开头的请求转发到后端，浏览器看到的始终是同一个源，省去跨域配置的麻烦。")
    body("接口遵循 REST 风格，用请求方法表示操作类型，用状态码表示结果，数据格式统一为 JSON。"
         "这种风格把资源与操作分离，接口含义一眼可见，也便于用工具直接调试[7]。"
         "部署时前端构建成静态文件交给反向代理托管，后端用 WSGI 服务器运行，"
         "两者之间的接口地址保持不变，开发与生产的配置只差一个代理规则。")
    body("考虑到农村的网络条件，前端构建时做了按需加载，首屏只取必要的组件，"
         "其余页面在切换时再加载。接口返回的数据也经过裁剪，列表只带展示需要的字段，"
         "减少传输量，页面打开更快一些。")


def chapter_analysis():
    heading("系统分析", 1, "第三章  系统分析")

    heading("可行性分析", 2, "3.1  可行性分析")
    body("在正式开发之前，需要从技术、经济、管理三个方面判断这套系统是否值得做、能不能做成。")

    heading("技术可行性", 3, "3.1.1  技术可行性")
    body("后端采用 Python 3.12 与 Flask 3.1。Flask 属于轻量框架，不强制目录结构，"
         "路由、蓝图和数据模型都可以按项目规模自行组织，适合这种功能集中在管理端的系统。"
         "数据访问通过 Flask-SQLAlchemy 完成，用模型类代替手写 SQL，表结构改动时改动量小。"
         "登录状态使用 JWT 令牌，接口鉴权在装饰器中统一处理。")
    body("前端采用 Vue 3 与 Element Plus。Vue 3 的组合式写法把页面逻辑集中在一个函数里，"
         "比旧版选项式写法更容易看清数据流向。Element Plus 提供表格、表单、日期选择、对话框等组件，"
         "界面观感统一，省掉大量样式代码。前后端通过 HTTP 接口交换 JSON 数据，"
         "页面不再由后端模板渲染，调试时可以分别启动、分别排查。")
    body("数据存储采用 SQLite。它不需要单独安装数据库服务，一个文件就是完整的库，开发阶段省去配置环节。"
         "项目里所有连接参数集中在配置文件中，后续若要迁移到 MySQL，只需改动连接字符串，"
         "业务代码不用修改。三方面的技术都有成熟的文档与社区支持，实现难度在可控范围内。")

    heading("经济可行性", 3, "3.1.2  经济可行性")
    body("系统使用的软件全部开源免费。Python、Flask、Vue、Element Plus 与 SQLite 均不收取授权费用，"
         "开发阶段在个人电脑上完成，没有额外采购支出。")
    body("运行开销也很低。整个数据库文件不到一兆，一台普通办公电脑即可承担三个村的日常访问。"
         "如果放到镇里的服务器上，占用内存和磁盘都很少。与人工统计相比，月底汇总从半天缩短到几分钟，"
         "按每村每月节省四小时估算，三个村一年可节省一百四十余小时。"
         "补贴核算由系统完成，减少了算错返工和事后争议带来的隐性成本。")

    heading("管理可行性", 3, "3.1.3  管理可行性")
    body("系统按现有管理关系划分权限。乡镇人社所负责岗位设置、补贴审批和全局统计，"
         "村级专干负责本村人员的日常考勤与补贴提交，在岗人员只操作与自己相关的内容。"
         "这与实际工作中的职责分工一致，不需要调整现有管理流程。")
    body("操作方式贴近日常习惯。签到签退只有两个按钮，请假申请只需填写起止日期和事由，"
         "专干审批在列表中直接点选。考虑到部分在岗人员年龄偏大，界面字号和按钮尺寸都做了放大，"
         "文字提示尽量直白。基层干部经过一次集中演示即可上手，不需要长期培训。")

    heading("用户角色介绍", 2, "3.2  用户角色介绍")
    body("系统按使用目的把账号分为管理员与普通用户两类，两类角色看到的功能与数据范围不同，"
         "下面分别说明。")

    heading("管理员", 3, "3.2.1  管理员")
    body("管理员是乡镇人社所的工作人员，负责整镇公益岗位的组织与监管，权限覆盖三个行政村的全部数据。"
         "管理员可以新增与修改岗位，设置岗位的名称、类别、所属村、日补贴标准、月度封顶、上下班时间、"
         "工作日与人员名额；可以登记人员档案，录入姓名、身份证号、困难类型、家庭人口与银行账户，"
         "并把人员分配到具体岗位；可以查看全部考勤记录，对异常记录进行审核，对确已到岗但漏操作的情况"
         "手工补录；可以发起补贴核算，逐条或批量审批补贴，审批通过后标记发放；"
         "可以查看按人、按村、按月的统计报表；可以发布通知公告。"
         "村级专干在系统中也属于管理侧，区别只在于数据范围限于本村，"
         "不能跨村操作，也不能新增岗位。")

    heading("普通用户", 3, "3.2.2  普通用户")
    body("普通用户是在岗的公益岗位人员，只操作与本人相关的内容。普通用户可以查看本人今日的岗位与"
         "规定工作时间，点击签到与签退，系统据此记录时间、计算工时并判定考勤状态；"
         "可以查询本人当月的考勤明细，看每天签到签退的时间与状态；"
         "可以在无法上岗时提交请假申请，填写起止日期与事由，并查看审批结果；"
         "可以查看本人的月度补贴金额与发放状态；可以维护本人的联系电话、收款账户与备注信息。"
         "普通用户看不到其他人员的数据，也进不了岗位管理、人员档案等管理页面。")


def chapter_impl():
    heading("系统总体功能与实现", 1, "第四章  系统总体功能与实现")

    heading("系统总体功能", 2, "4.1  系统总体功能")
    body("系统按业务分为四个模块，共十二项功能，结构如图 1 所示。")
    figure("module_diagram", "系统功能结构")

    body("岗位业务模块解决岗位从哪里来、人员到哪里去的问题。岗位设置用于新增岗位并配置补贴标准、"
         "工作时间和人员名额；人员分配把在岗人员与具体岗位关联起来，同时校验岗位名额，"
         "一人同时只能有一个在岗岗位；标准设定负责日补贴与月度封顶的维护，标准调整后，"
         "下个月的核算按新标准执行。")
    body("日常考勤模块解决每天是否到岗、到岗多久的问题。签到签退记录时间并按岗位规定判定状态；"
         "请假审批处理无法上岗的情况，批准后自动写入请假考勤；缺勤补录供专干对确已到岗但漏操作的人员"
         "补充记录，补录需要填写说明，留下操作痕迹。")
    body("补贴发放模块解决钱怎么算、谁来批的问题。月度核算按本月考勤汇总出勤天数与总工时，"
         "乘以日补贴并做封顶处理；两级审批把提交与审批分开，专干提交、管理员审批；"
         "发放留痕记录每一步的执行人与时间，发放之后出现争议可以据此回溯。")
    body("综合管理模块解决底数是否清楚、情况能否查询的问题。档案维护管理人员的身份信息与收款账户；"
         "统计报表按人按村汇总出勤与补贴；通知公告把政策要求与工作安排下发到各岗位。")
    body("四个模块的数据是贯通的。岗位与人员决定考勤的对象，考勤决定补贴的金额，"
         "补贴与报表反过来反映岗位设置和人员管理是否合理。系统采用前后端分离的实现方式，"
         "后端提供接口，前端按角色裁剪界面，同一套接口支撑不同的使用场景。")

    heading("管理员功能实现", 2, "4.2  管理员功能实现")
    body("管理员登录后看到的是全镇汇总视角，菜单包含工作台、考勤打卡、请假管理、补贴管理、岗位管理、"
         "人员档案、统计报表、通知公告与个人中心九项。下面按页面说明主要功能。")

    heading("工作台", 3, "4.2.1  工作台")
    body("工作台顶部五个数字分别是在岗岗位数、在册人员数、今日出勤人数、待审批补贴单数和本月已批金额，"
         "下方列出各岗位的在岗人数与名额对比，右侧是待办事项与最新公告。"
         "名额对比用进度条表示，哪个岗位快满了一目了然；待办事项汇总了需要处理的工作，"
         "点击可以跳到对应页面。如图 2 所示。")
    figure("02-dashboard-admin", "管理员工作台")

    heading("岗位管理", 3, "4.2.2  岗位管理")
    body("岗位管理分岗位列表与岗位分配两个页签。列表展示岗位编码、名称、所属村、类别、工作时间、"
         "日补贴、月度封顶、在岗与名额，管理员可以新增、编辑和删除。新增时填写补贴标准、"
         "上下班时间、工作日与最低工时，系统据此判断迟到早退。分配页签把人员与岗位关联起来，"
         "分配时校验名额，解除时记录离岗日期。仍有在岗人员的岗位不允许删除，避免数据悬空。"
         "如图 3 所示。")
    figure("05-positions", "岗位管理")

    heading("人员档案", 3, "4.2.3  人员档案")
    body("人员档案页展示姓名、所属村、性别、身份证号、困难类型、家庭人口、在岗岗位与联系电话，"
         "支持按姓名或身份证号检索，也支持按村筛选。新增人员时同步创建登录账号，"
         "初始密码统一为六个数字，首次登录后可自行修改。档案中的银行账户用于发放前核对，"
         "身份证号与困难类型属于认定内容，只有管理员与专干可以修改。如图 4 所示。")
    figure("06-workers", "人员档案")

    heading("考勤审核", 3, "4.2.4  考勤审核")
    body("考勤页面列出全员记录，可以按月份和状态筛选。每条记录显示人员、日期、岗位、签到签退时间、"
         "工时、状态与审核结果。专干对异常记录逐条或批量审核，审核结果写入记录，"
         "被驳回的记录不计入补贴天数。对确已到岗但忘记操作的情况，可以手工补录并填写说明。"
         "如图 5 所示。")
    figure("03-attendance-admin", "考勤记录与审核")

    heading("补贴审批", 3, "4.2.5  补贴审批")
    body("补贴页面顶部是核算与审批按钮，下方是当月补贴明细。点击重新核算后，系统遍历所有在岗人员，"
         "按本月考勤统计出勤天数与总工时，乘以日补贴并做封顶处理，写入或更新补贴记录。"
         "已经审批和已经发放的记录不会被覆盖，避免发放之后金额又发生变化。"
         "核算完成可批量提交，提交后状态变为待审批。审批支持逐条通过与驳回，也支持勾选后批量处理，"
         "通过之后可标记发放。每条补贴都保留审批流水，点开可以看到提交人、审批人和发放人，"
         "以及每一步的时间与备注。如图 6 所示。")
    figure("04-subsidy-admin", "补贴核算与审批")

    heading("统计报表与公告", 3, "4.2.6  统计报表与公告")
    body("报表页按月汇总，顶部四个数字是补贴总额、涉及人数、出勤总天数与异常考勤次数。"
         "中间两栏，左边用横条显示考勤状态构成，右边用柱形显示近六个月的补贴趋势。"
         "下方两张表分别按人和按村汇总，可以直接作为发放前的核对依据。如图 7 所示。")
    figure("07-reports", "统计报表")
    body("通知公告页列出全部公告，重要公告带红色标记。管理员可以发布与删除，其他角色只能查看。"
         "公告支持普通与重要两个级别，重要公告在列表顶部优先显示。如图 8 所示。")
    figure("08-notices", "通知公告")


def chapter_worker():
    heading("普通用户功能实现", 2, "4.3  普通用户功能实现")
    body("普通用户登录后看到的是本人视角，菜单包含工作台、考勤打卡、请假管理、补贴管理、"
         "个人中心等与自己相关的页面，岗位管理与人员档案不显示。")

    heading("考勤打卡", 3, "4.3.1  考勤打卡")
    body("考勤页面上半部分显示今日岗位、规定时间、签到与签退时间以及当前状态，"
         "下半部分是本月记录列表。签到按钮在未签到时可点，签退按钮在已签到且未签退时可点，"
         "其余情况按钮置灰，避免误操作。签退时页面给出本次工时，"
         "如果低于岗位要求的最低工时，会提示一行说明。记录列表按日期倒序排列，"
         "每条显示签到签退时间、工时与状态，状态用不同颜色区分。如图 9 所示。")
    figure("11-attendance-worker", "在岗人员考勤页面")

    heading("请假申请", 3, "4.3.2  请假申请")
    body("请假页面列出本人提交过的申请及审批结果。填写起止日期与事由即可提交，系统自动计算天数。"
         "提交后在待审批状态等待专干处理，批准后系统按日期逐天写入请假考勤，"
         "这些日期不会算作缺勤，也不计入补贴天数。如图 10 所示。")
    figure("12-leave-worker", "请假申请与审批")

    heading("我的补贴", 3, "4.3.3  我的补贴")
    body("补贴页面展示本人当月的出勤天数、总工时、日补贴标准与应发金额，以及当前状态。"
         "状态分为待提交、待审批、已审批、已发放与已驳回，普通用户只能查看，不能修改金额。"
         "如果对金额有疑问，可以对照考勤记录核对，或向专干反映。如图 11 所示。")
    figure("13-subsidy-worker", "本人补贴明细")


def chapter_common():
    heading("公共功能实现", 2, "4.4  公共功能实现")
    body("登录与个人中心是两类角色共用的功能，下面分别说明。")

    heading("登录与权限", 3, "4.4.1  登录与权限")
    body("登录页采用左右分栏，左侧说明系统用途与主要功能，右侧为账号密码表单。"
         "页面下方列出三个演示账号，点击任意一行可自动填入，方便评审时切换身份。"
         "登录成功后，后端返回令牌与用户信息，前端保存到本地存储，此后每个请求都在请求头附带令牌。"
         "后端装饰器解析令牌、取出用户、校验角色，角色不符返回 403；"
         "前端路由也做同样判断，越权的菜单项不显示，直接访问地址会被重定向回工作台。如图 12 所示。")
    figure("01-login", "系统登录页面")

    heading("个人中心", 3, "4.4.2  个人中心")
    body("个人中心展示账号信息与人员档案，并允许本人维护部分内容。账号信息里，登录账号、角色、"
         "所属村与最近登录时间只读；联系电话可以自行修改，输入时会校验是否为十一位手机号。"
         "人员档案里，身份证号、性别、困难类型与在岗岗位由管理员核定，只读；"
         "家庭人口、银行卡号、开户行与备注可以自行维护，卡号会校验是否为数字以及长度是否合理。"
         "页面下方是修改密码区域，需要输入原密码并两次确认新密码。如图 13 所示。")
    figure("14-profile-worker", "个人中心")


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
        "[3] 格里伯格. Flask Web 开发：基于 Python 的 Web 应用开发实战[M]. 2版. 安道, 译. "
        "北京: 人民邮电出版社, 2018.",
        "[4] 尤雨溪. Vue.js 官方文档[EB/OL]. https://cn.vuejs.org/guide/, 2026-09-20.",
        "[5] Pallets Projects. Flask 官方文档[EB/OL]. https://flask.palletsprojects.com/, 2026-09-20.",
        "[6] 饿了么前端团队. Element Plus 官方文档[EB/OL]. https://element-plus.org/zh-CN/, 2026-09-20.",
        "[7] FIELDING R T. Architectural Styles and the Design of Network-based Software "
        "Architectures[D]. Irvine: University of California, 2000.",
        "[8] 人力资源社会保障部. 关于做好公益性岗位开发管理有关工作的通知[Z]. 2019.",
        "[9] JONES M, BRADLEY J, SAKIMURA N. JSON Web Token (JWT): RFC 7519[S]. "
        "Internet Engineering Task Force, 2015.",
        "[10] SQLite. SQLite Documentation[EB/OL]. https://www.sqlite.org/docs.html, 2026-09-20.",
        "[11] Vite. Vite 官方中文文档[EB/OL]. https://cn.vitejs.dev/guide/, 2026-09-20.",
        "[12] Pinia. Pinia 官方文档[EB/OL]. https://pinia.vuejs.org/zh/, 2026-09-20.",
    ]
    for item in refs:
        para = doc.add_paragraph(style="参考文献内容")
        no_grid(para)
        ppf = para.paragraph_format
        ppf.line_spacing = 1.5
        ppf.space_after = Pt(4)
        ppf.left_indent = Pt(26)
        ppf.first_line_indent = Pt(-26)
        style_run(para.add_run(item), size=10.5)


# ------------------------------------------------------------------ 组装
def build(page_map=None):
    global doc
    doc = Document(SOURCE)
    TOC.clear()
    FIG["n"] = 0
    page_map = {norm(k): v for k, v in (page_map or {}).items()}

    prepare_cover()

    toc_title = doc.add_paragraph(style="目录标题")
    no_grid(toc_title)
    style_run(toc_title.add_run("目    录"), ea="黑体", size=16, bold=True)
    toc_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    toc_title.paragraph_format.space_after = Pt(12)
    anchor = doc.add_paragraph()
    anchor.paragraph_format.space_after = Pt(0)

    page_break()

    chapter_intro()
    chapter_tech()
    chapter_analysis()
    chapter_impl()
    chapter_worker()
    chapter_common()
    page_break()
    chapter_ref()

    for level, label in TOC:
        page = page_map.get(norm(label), 0)
        if page:
            page = max(page - 1, 1)
        p = anchor.insert_paragraph_before(style=f"toc {level}")
        no_grid(p)
        p.paragraph_format.tab_stops.add_tab_stop(
            Cm(14.6), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        style_run(p.add_run(label), size=12)
        style_run(p.add_run("\t"), size=12)
        style_run(p.add_run(str(page) if page else "0"), size=12)
        compact(p, 18.4)

    anchor._element.getparent().remove(anchor._element)
    doc.save(OUTPUT)
    return doc


def count_chars(document):
    """粗略统计各章正文汉字数。"""
    chapters = {}
    current = None
    for p in document.paragraphs:
        try:
            style = p.style.name if p.style is not None else "Normal"
        except Exception:
            style = "Normal"
        text = p.text
        if style == "Heading 1":
            current = text.strip()
            chapters[current] = 0
        elif current and style in ("Normal", "Heading 2", "Heading 3"):
            chapters[current] += len(re.findall(r"[\u4e00-\u9fff]", text))
    return chapters


if __name__ == "__main__":
    page_map = {}
    if "--with-pages" in sys.argv and os.path.exists(PAGEMAP):
        page_map = json.load(open(PAGEMAP, encoding="utf-8"))
    document = build(page_map)
    print("已生成:", OUTPUT)

    if "--no-copy" not in sys.argv:
        import shutil
        target = FINAL
        try:
            shutil.copyfile(OUTPUT, target)
        except PermissionError:
            base, ext = os.path.splitext(FINAL)
            target = base + "-新版" + ext
            shutil.copyfile(OUTPUT, target)
            print("原文件被占用，改存为:", target)
        print("已复制到:", target)

    print("图:", FIG["n"], "目录条目:", len(TOC))
    for name, chars in count_chars(document).items():
        print(f"  {name:<22}{chars:>6} 字")
