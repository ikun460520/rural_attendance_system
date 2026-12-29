"""生成报告所需的三张黑白配图。

画布尺寸按 A4 正文宽度 14.6 厘米反推，保证置入文档后正文字号不小于 8 磅：
    画布宽 940 时，19 像素约合 8.4 磅。

er_diagram.png        实体关系图
architecture.png      前后端分离架构图
module_diagram.png    功能结构图
"""

import os

from PIL import Image, ImageDraw, ImageFont

OUT_DIR = os.path.join(
    r"C:\Users\11111\Documents\deepseek-harness\default-workspace", "screenshots_rural"
)

HEITI = r"C:\Windows\Fonts\simhei.ttf"
SONGTI = r"C:\Windows\Fonts\simsun.ttc"
MSYH = r"C:\Windows\Fonts\msyh.ttc"

INK = (0, 0, 0)


def font(path, size):
    return ImageFont.truetype(path, size)


def center_text(draw, box, text, fnt):
    x0, y0, x1, y1 = box
    left, top, right, bottom = draw.textbbox((0, 0), text, font=fnt)
    draw.text(
        (x0 + (x1 - x0 - (right - left)) / 2 - left,
         y0 + (y1 - y0 - (bottom - top)) / 2 - top),
        text, font=fnt, fill=INK,
    )


def box(draw, rect, width=2):
    draw.rectangle(rect, outline=INK, fill=(255, 255, 255), width=width)


# --------------------------------------------------------------------------
def make_er():
    W, H = 940, 880
    image = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(image)

    f_title = font(MSYH, 19)
    f_field = font(SONGTI, 17)
    f_rel = font(SONGTI, 17)
    f_note = font(SONGTI, 17)

    bw, bh = 270, 122

    def rect(x, y):
        return (x, y, x + bw, y + bh)

    box_user = rect(30, 40)
    box_worker = rect(330, 40)
    box_position = rect(630, 40)
    box_notice = rect(30, 270)
    box_assign = rect(330, 270)
    box_village = rect(630, 270)
    box_attend = rect(30, 500)
    box_leave = rect(330, 500)
    box_subsidy = rect(630, 500)
    box_log = rect(630, 730)

    def entity(rect_, title, fields):
        box(draw, rect_, 3)
        x0, y0, x1, y1 = rect_
        center_text(draw, (x0, y0, x1, y0 + 38), title, f_title)
        draw.line([(x0, y0 + 38), (x1, y0 + 38)], fill=INK, width=2)
        for index, text in enumerate(fields):
            draw.text((x0 + 14, y0 + 48 + index * 23), text, font=f_field, fill=INK)

    entity(box_user, "用户账号 user", ["id 主键", "username 账号", "role 角色"])
    entity(box_worker, "人员档案 worker", ["id 主键", "user_id 外键", "id_card 身份证号"])
    entity(box_position, "公益岗位 position", ["id 主键", "village_id 外键", "daily_rate 日补贴"])
    entity(box_notice, "通知公告 notice", ["id 主键", "title 标题", "author_id 外键"])
    entity(box_assign, "岗位分配 assignment", ["id 主键", "worker_id 外键", "position_id 外键"])
    entity(box_village, "行政村 village", ["id 主键", "name 村名", "code 村编码"])
    entity(box_attend, "考勤记录 attendance", ["id 主键", "work_date 日期", "status 状态"])
    entity(box_leave, "请假申请 leave", ["id 主键", "days 天数", "status 审批状态"])
    entity(box_subsidy, "月度补贴 subsidy", ["id 主键", "month 月份", "amount 金额"])
    entity(box_log, "审批流水 subsidy_log", ["id 主键", "action 操作", "operator_id 外键"])

    # 用户账号 1:1 人员档案
    draw.line([(300, 101), (330, 101)], fill=INK, width=2)
    f_rel_small = font(SONGTI, 15)
    draw.text((303, 76), "1:1", font=f_rel_small, fill=INK)

    # 人员档案 1:N 岗位分配
    draw.line([(450, 162), (450, 270)], fill=INK, width=2)
    draw.text((458, 200), "1:N", font=f_rel, fill=INK)

    # 行政村 1:N 公益岗位
    draw.line([(765, 270), (765, 162)], fill=INK, width=2)
    draw.text((773, 200), "1:N", font=f_rel, fill=INK)

    # 用户账号 1:N 通知公告
    draw.line([(165, 162), (165, 270)], fill=INK, width=2)
    draw.text((173, 200), "1:N", font=f_rel, fill=INK)

    # 人员档案 1:N 考勤 请假 补贴
    bus_y = 452
    draw.line([(615, 162), (615, bus_y)], fill=INK, width=2)
    draw.line([(165, bus_y), (765, bus_y)], fill=INK, width=2)
    for x in (165, 465, 765):
        draw.line([(x, bus_y), (x, 500)], fill=INK, width=2)
    draw.text((623, 400), "1:N", font=f_rel, fill=INK)

    # 月度补贴 1:N 审批流水
    draw.line([(765, 622), (765, 730)], fill=INK, width=2)
    draw.text((773, 660), "1:N", font=f_rel, fill=INK)

    draw.text((30, 860), "说明：矩形为实体，连线标注为一对多或一对一联系", font=f_note, fill=INK)

    path = os.path.join(OUT_DIR, "er_diagram.png")
    image.save(path, "PNG")
    print("已生成", os.path.basename(path), image.size)


# --------------------------------------------------------------------------
def make_architecture():
    W, H = 860, 726
    image = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(image)

    f_band = font(MSYH, 19)
    f_item = font(MSYH, 17)
    f_note = font(SONGTI, 16)

    bands = [
        ("浏览器端 Vue 3 单页应用", 52, [
            ("视图层", "页面组件"),
            ("路由", "哈希模式"),
            ("状态", "Pinia 会话"),
            ("请求", "Axios 封装"),
        ]),
        ("HTTP 接口层", 226, [
            ("REST", "接口风格"),
            ("JWT", "令牌鉴权"),
            ("JSON", "数据交换"),
            ("CORS", "跨域许可"),
        ]),
        ("Flask 应用层", 400, [
            ("蓝图", "九组接口"),
            ("服务", "判定与核算"),
            ("模型", "对象映射"),
            ("鉴权", "角色装饰器"),
        ]),
        ("数据存储层", 574, [
            ("SQLite", "数据库文件"),
            ("十张", "业务数据表"),
            ("唯一", "约束与外键"),
            ("本地", "文件目录"),
        ]),
    ]

    left, right = 30, W - 30
    for title, top, items in bands:
        box(draw, (left, top, right, top + 112), 3)
        draw.rectangle((left, top, right, top + 36), outline=INK, fill=(255, 255, 255), width=2)
        center_text(draw, (left, top, right, top + 36), title, f_band)
        draw.line([(left, top + 36), (right, top + 36)], fill=INK, width=2)

        col_w = (right - left) // 4
        for index, (name, desc) in enumerate(items):
            x0 = left + index * col_w
            if index:
                draw.line([(x0, top + 36), (x0, top + 112)], fill=INK, width=1)
            draw.text((x0 + 14, top + 50), name, font=f_item, fill=INK)
            draw.text((x0 + 14, top + 76), desc, font=f_note, fill=INK)

    for top in (164, 338, 512):
        draw.line([(W // 2 - 26, top + 2), (W // 2 - 26, top + 60)], fill=INK, width=2)
        draw.polygon([(W // 2 - 26, top + 62), (W // 2 - 32, top + 50),
                      (W // 2 - 20, top + 50)], fill=INK)
        draw.line([(W // 2 + 26, top + 60), (W // 2 + 26, top + 2)], fill=INK, width=2)
        draw.polygon([(W // 2 + 26, top), (W // 2 + 20, top + 12),
                      (W // 2 + 32, top + 12)], fill=INK)

    draw.text((W // 2 + 46, 180), "发起请求", font=f_note, fill=INK)
    draw.text((W // 2 + 46, 354), "转发接口", font=f_note, fill=INK)
    draw.text((W // 2 + 46, 528), "读写数据", font=f_note, fill=INK)

    draw.text((30, 20), "前端与后端只交换 JSON 数据，页面渲染全部在浏览器完成",
              font=f_note, fill=INK)

    path = os.path.join(OUT_DIR, "architecture.png")
    image.save(path, "PNG")
    print("已生成", os.path.basename(path), image.size)


# --------------------------------------------------------------------------
def make_module():
    W, H = 900, 440
    image = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(image)

    f_sys = font(MSYH, 20)
    f_role = font(MSYH, 18)
    f_item = font(SONGTI, 19)
    f_note = font(SONGTI, 16)

    sys_rect = (210, 26, 690, 80)
    box(draw, sys_rect, 3)
    center_text(draw, sys_rect, "农村公益岗位考勤与补贴管理系统", f_sys)

    groups = [
        ("岗位业务", ["岗位设置", "人员分配", "标准设定"]),
        ("日常考勤", ["签到签退", "请假审批", "缺勤补录"]),
        ("补贴发放", ["月度核算", "两级审批", "发放留痕"]),
        ("综合管理", ["档案维护", "统计报表", "通知公告"]),
    ]

    group_w = 195
    gap = 20
    start_x = 30
    group_top = 150

    bus_y = 112
    draw.line([(W // 2, sys_rect[3]), (W // 2, bus_y)], fill=INK, width=2)

    centers = [start_x + i * (group_w + gap) + group_w / 2 for i in range(4)]
    draw.line([(centers[0], bus_y), (centers[-1], bus_y)], fill=INK, width=2)
    for cx in centers:
        draw.line([(cx, bus_y), (cx, group_top)], fill=INK, width=2)

    for index, (title, items) in enumerate(groups):
        left = start_x + index * (group_w + gap)
        head = (left, group_top, left + group_w, group_top + 44)
        box(draw, head, 3)
        center_text(draw, head, title, f_role)

        sub_bus = group_top + 74
        draw.line([(left + group_w / 2, head[3]), (left + group_w / 2, sub_bus)],
                  fill=INK, width=2)

        leaf_w = 58
        leaf_gap = (group_w - leaf_w * 3) / 4
        leaf_centers = [
            left + leaf_gap + k * (leaf_w + leaf_gap) + leaf_w / 2 for k in range(3)
        ]
        # 子总线只连到首末叶子的中心，两端不向外延伸
        draw.line([(leaf_centers[0], sub_bus), (leaf_centers[-1], sub_bus)],
                  fill=INK, width=2)

        for k, item in enumerate(items):
            cx = leaf_centers[k]
            x0 = cx - leaf_w / 2
            rect_ = (x0, sub_bus + 20, x0 + leaf_w, sub_bus + 20 + 130)
            draw.line([(cx, sub_bus), (cx, rect_[1])], fill=INK, width=2)
            box(draw, rect_, 2)

            pitch = 27
            total = len(item) * pitch - 5
            start_y = rect_[1] + (130 - total) / 2
            for i, ch in enumerate(item):
                left_b, top_b, right_b, bottom_b = draw.textbbox((0, 0), ch, font=f_item)
                draw.text((cx - (right_b - left_b) / 2 - left_b,
                           start_y + i * pitch - top_b), ch, font=f_item, fill=INK)

    draw.text((30, H - 26), "说明：第三层为各业务模块下的功能项，竖排显示", font=f_note, fill=INK)

    path = os.path.join(OUT_DIR, "module_diagram.png")
    image.save(path, "PNG")
    print("已生成", os.path.basename(path), image.size)


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    make_er()
    make_architecture()
    make_module()
