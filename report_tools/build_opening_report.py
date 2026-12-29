"""按开题报告模板，根据农村公益岗位考勤与补贴管理系统填写开题报告。"""

from docx import Document

SRC = r"D:\xwechat_files\wxid_aow7wwl5agmo22_9cc4\msg\file\2026-11\毕业设计开题报告（模板）！.docx"
OUT = r"C:\Users\11111\Desktop\毕业设计开题报告-农村公益岗位考勤与补贴管理系统.docx"

TITLE = "基于Flask和Vue的农村公益岗位考勤与补贴管理系统"

INTRO = (
    "农村公益性岗位是面向脱贫人口和就业困难人员的过渡性就业安排，青石镇现设三个行政村、"
    "六个公益岗位、在岗人员八人。此前考勤靠纸质签到表，月底由村级专干逐张翻表统计天数，"
    "再报镇人社所核算补贴。这套做法存在几个实际问题：漏签和代签难以发现，遇雨雪或农忙事后补签，"
    "签到时间与实际到岗时间对不上；三个村的天数统计要花掉专干大半天；补贴全凭手工计算，"
    "天数乘标准容易算错，发放后本人提出异议时拿不出可核对的凭据。本课题设计并实现一套基于 "
    "Flask 与 Vue 的考勤与补贴管理系统，把签到签退、请假审批、补贴核算与发放搬到线上，"
    "做到每次出勤有时间戳、每月补贴由考勤数据直接算出、发放全过程留痕可查。"
)

TECH = (
    "后端采用 Python 与 Flask 框架，用 Flask-SQLAlchemy 做对象关系映射，"
    "用 Flask-JWT-Extended 发放和校验令牌，用 Flask-CORS 处理跨域，数据存放在 SQLite。"
    "前端采用 Vue 3 组合式写法，配合 Vue Router 管理路由、Pinia 保存登录会话、"
    "Element Plus 提供表格表单等组件，通过 Axios 以 JSON 接口与后端通信。"
    "开发阶段由 Vite 代理把 /api 请求转发到后端，浏览器始终访问同一个源，省去跨域配置。"
)

REQUIRE = (
    "系统设置乡镇管理员、村级专干、公益岗人员三类角色，权限边界不同。管理员负责岗位设置、"
    "人员档案、补贴审批和全局统计；专干负责本村考勤审核、请假审批、补贴核算与提交；"
    "在岗人员只操作签到签退、请假和本人数据查询。核心业务包括岗位设置与人员分配、"
    "每日签到签退并自动判定迟到早退、请假申请与审批、月末按出勤天数核算补贴并按月度上限封顶、"
    "补贴提交审批发放三段留痕、按人按村统计与通知公告。考勤与补贴的判定规则在编码前先落成文字："
    "迟到早退各留十分钟宽限，补贴只计正常、迟到、早退三种状态，请假与缺勤不计入天数。"
)

DESIGN = (
    "系统由前端、后端、数据库三部分组成。数据库设计十张表，覆盖行政村、账号、人员档案、岗位、"
    "岗位分配、考勤、请假、补贴、审批流水、通知公告，表间用外键关联，"
    "并对同人同日考勤、同人同月补贴加唯一约束。后端按认证、概览、岗位、人员、考勤、请假、补贴、"
    "报表、公告九组蓝图组织接口，鉴权在装饰器统一处理，考勤判定与补贴核算独立为服务模块，"
    "不依赖请求上下文。"
)

IMPL = (
    "前端设九个页面，路由守卫与令牌拦截控制访问。演示数据下三个村、六个岗位、八名人员、"
    "近三个月考勤四百九十五条，四十二个接口用例全部通过，含越权访问与参数校验等负向测试；"
    "报表接口在千条记录规模下响应在几十毫秒内，满足日常使用。"
)


def set_para(paragraph, text):
    if paragraph.runs:
        paragraph.runs[0].text = text
        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.add_run(text)


def main():
    document = Document(SRC)

    # 题目名称
    title_cell = document.tables[0].rows[0].cells[1]
    set_para(title_cell.paragraphs[0], TITLE)

    # 表头：班级、姓名、学号
    header = document.paragraphs[1]
    header.runs[0].text = header.runs[0].text.replace("X班", "5班")
    header.runs[1].text = "查亚哲"
    header.runs[3].text = "25270532"

    # 内容大纲
    outline = document.tables[0].rows[1].cells[1]
    paras = outline.paragraphs
    mapping = {
        1: INTRO,
        3: TECH,
        5: REQUIRE,
        7: DESIGN,
        8: IMPL,
    }
    for index, text in mapping.items():
        set_para(paras[index], text)

    document.save(OUT)
    print("已生成:", OUT)


if __name__ == "__main__":
    main()
