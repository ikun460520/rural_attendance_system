"""生成期末报告新增的黑白配图：用例图、考勤判定流程图、补贴核算流程图。

画布逻辑宽度 940 像素，按 5.75 英寸置入文档时，18 像素字号约合 8.2 磅。
内部按 2 倍超采样绘制，再缩小到目标尺寸，保证线条与文字边缘平滑。
"""

import os

from PIL import Image, ImageDraw, ImageFont

WORKSPACE = r"C:\Users\11111\Documents\deepseek-harness\default-workspace"
OUT = os.path.join(WORKSPACE, "screenshots_final")

HEITI = r"C:\Windows\Fonts\simhei.ttf"
INK = (0, 0, 0)
S = 2


def font(size):
    return ImageFont.truetype(HEITI, size * S)


def text(draw, xy, value, size=18, spacing=6):
    draw.multiline_text(
        (xy[0] * S, xy[1] * S), value, font=font(size), fill=INK,
        anchor="mm", align="center", spacing=spacing * S,
    )


def rect(draw, cx, cy, w, h, label, size=18, radius=0):
    box = [(cx - w / 2) * S, (cy - h / 2) * S,
           (cx + w / 2) * S, (cy + h / 2) * S]
    if radius:
        draw.rounded_rectangle(box, radius=radius * S, outline=INK,
                               fill=(255, 255, 255), width=2 * S)
    else:
        draw.rectangle(box, outline=INK, fill=(255, 255, 255), width=2 * S)
    text(draw, (cx, cy), label, size)


def ellipse(draw, cx, cy, w, h, label, size=18):
    box = [(cx - w / 2) * S, (cy - h / 2) * S,
           (cx + w / 2) * S, (cy + h / 2) * S]
    draw.ellipse(box, outline=INK, fill=(255, 255, 255), width=2 * S)
    text(draw, (cx, cy), label, size)


def diamond(draw, cx, cy, hw, hh, label, size=18):
    pts = [(cx * S, (cy - hh) * S), ((cx + hw) * S, cy * S),
           (cx * S, (cy + hh) * S), ((cx - hw) * S, cy * S)]
    draw.polygon(pts, outline=INK, fill=(255, 255, 255))
    draw.line(pts + [pts[0]], fill=INK, width=2 * S, joint="curve")
    text(draw, (cx, cy), label, size)


def arrow(draw, pts, head=True):
    scaled = [(x * S, y * S) for x, y in pts]
    draw.line(scaled, fill=INK, width=2 * S)
    if head:
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        dx, dy = x2 - x1, y2 - y1
        length = max((dx * dx + dy * dy) ** 0.5, 1e-6)
        ux, uy = dx / length, dy / length
        size, half = 11, 5
        bx, by = x2 - ux * size, y2 - uy * size
        p1 = ((bx - uy * half) * S, (by + ux * half) * S)
        p2 = ((bx + uy * half) * S, (by - ux * half) * S)
        draw.polygon([(x2 * S, y2 * S), p1, p2], fill=INK)


def save(image, width, height, name):
    image = image.resize((width, height), Image.LANCZOS)
    path = os.path.join(OUT, name)
    image.save(path, "PNG")
    print("[OK]", name, image.size)


# ---------------------------------------------------------------------------
def make_usecase():
    W, H = 940, 820
    img = Image.new("RGB", (W * S, H * S), "white")
    d = ImageDraw.Draw(img)

    # 系统边界
    d.rectangle([222 * S, 22 * S, 716 * S, 792 * S], outline=INK,
                fill=(255, 255, 255), width=2 * S)
    text(d, (469, 48), "农村公益岗位考勤与补贴管理系统", 20)

    col1, col2, ew, eh = 345, 592, 224, 44
    # 左列：公益岗人员专属 + 三类角色共用
    for y, label in [(112, "签到签退"), (178, "提交请假申请"),
                     (244, "查看本人考勤与补贴"), (578, "查看工作台"),
                     (644, "登录与修改密码"), (710, "查看通知公告")]:
        ellipse(d, col1, y, ew, eh, label)
    # 右列：管理与审批类
    right = [(98, "审批请假"), (150, "考勤审核与补录"), (202, "核算并提交补贴"),
             (254, "审批补贴与标记发放"), (306, "维护人员档案"),
             (358, "分配人员岗位"), (410, "查询统计报表"),
             (462, "设置公益岗位"), (514, "发布通知公告")]
    for y, label in right:
        ellipse(d, col2, y, ew, eh, label)

    def actor(x, y, name, label_side="right"):
        r = 13
        d.ellipse([(x - r) * S, (y - 52 - r) * S, (x + r) * S, (y - 52 + r) * S],
                  outline=INK, fill=(255, 255, 255), width=2 * S)
        d.line([(x * S, (y - 39) * S), (x * S, (y + 6) * S)], fill=INK, width=2 * S)
        d.line([((x - 24) * S, (y - 24) * S), ((x + 24) * S, (y - 24) * S)],
               fill=INK, width=2 * S)
        d.line([(x * S, (y + 6) * S), ((x - 19) * S, (y + 44) * S)],
               fill=INK, width=2 * S)
        d.line([(x * S, (y + 6) * S), ((x + 19) * S, (y + 44) * S)],
               fill=INK, width=2 * S)
        if label_side == "top":
            text(d, (x, y - 88), name, 19)
        else:
            d.text(((x + 34) * S, (y - 20) * S), name, font=font(18), fill=INK,
                   anchor="lm")

    # 三类参与者
    actor(112, 178, "公益岗人员", "top")
    actor(812, 620, "村级专干")
    actor(812, 738, "乡镇管理员")

    # 公益岗人员：专属三项 + 共用三项
    for y in (112, 178, 244, 578, 644, 710):
        arrow(d, [(136, 154), (col1 - ew / 2, y)], head=False)
    # 村级专干：管理类前七项 + 共用三项
    for y in [y for y, _ in right[:7]]:
        arrow(d, [(788, 596), (col2 + ew / 2, y)], head=False)
    for y in (578, 644, 710):
        arrow(d, [(788, 596), (col1 + ew / 2, y)], head=False)
    # 乡镇管理员：管理类全部九项 + 共用三项
    for y in [y for y, _ in right]:
        arrow(d, [(788, 714), (col2 + ew / 2, y)], head=False)
    for y in (578, 644, 710):
        arrow(d, [(788, 714), (col1 + ew / 2, y)], head=False)

    save(img, W, H, "usecase_diagram.png")


# ---------------------------------------------------------------------------
def make_attendance_flow():
    W, H = 940, 610
    img = Image.new("RGB", (W * S, H * S), "white")
    d = ImageDraw.Draw(img)

    rect(d, 450, 42, 150, 42, "开始", radius=21)
    arrow(d, [(450, 63), (450, 86)])
    rect(d, 450, 112, 460, 52, "读取签到时间、签退时间与岗位规定上下班时间")
    arrow(d, [(450, 138), (450, 160)])
    rect(d, 450, 185, 380, 50, "计算工时：签退时间减去签到时间")
    arrow(d, [(450, 210), (450, 240)])
    diamond(d, 450, 295, 220, 55, "签到时间晚于\n规定上班时间10分钟以上？")
    # 是 -> 迟到
    arrow(d, [(670, 295), (745, 295)])
    text(d, (704, 281), "是")
    rect(d, 830, 295, 170, 50, "状态记为迟到")
    arrow(d, [(830, 320), (830, 365)])
    rect(d, 830, 385, 130, 40, "结束", radius=20)
    # 否 -> 第二判定
    arrow(d, [(450, 350), (450, 392)])
    text(d, (464, 370), "否")
    diamond(d, 450, 450, 235, 58, "已签退且签退时间早于\n规定下班时间10分钟以上？")
    # 是 -> 早退
    arrow(d, [(685, 450), (745, 450)])
    text(d, (712, 436), "是")
    rect(d, 830, 450, 170, 50, "状态记为早退")
    arrow(d, [(830, 475), (830, 520)])
    rect(d, 830, 540, 130, 40, "结束", radius=20)
    # 否 -> 正常
    arrow(d, [(215, 450), (200, 450)])
    text(d, (207, 436), "否")
    rect(d, 115, 450, 170, 50, "状态记为正常")
    arrow(d, [(115, 475), (115, 520)])
    rect(d, 115, 540, 130, 40, "结束", radius=20)
    # 主流程结束
    arrow(d, [(450, 508), (450, 534)])
    rect(d, 450, 555, 140, 42, "结束", radius=21)

    save(img, W, H, "flow_attendance.png")


# ---------------------------------------------------------------------------
def make_subsidy_flow():
    W, H = 940, 800
    img = Image.new("RGB", (W * S, H * S), "white")
    d = ImageDraw.Draw(img)

    rect(d, 430, 42, 150, 42, "开始", radius=21)
    arrow(d, [(430, 63), (430, 87)])
    rect(d, 430, 112, 430, 50, "查询该人员当前有效的岗位分配")
    arrow(d, [(430, 137), (430, 157)])
    diamond(d, 430, 205, 180, 48, "存在有效岗位分配？")
    # 否 -> 返回空
    arrow(d, [(610, 205), (675, 205)])
    text(d, (640, 191), "否")
    rect(d, 790, 205, 230, 50, "返回空结果，不生成补贴")
    arrow(d, [(790, 230), (790, 280)])
    rect(d, 790, 300, 130, 40, "结束", radius=20)
    # 是
    arrow(d, [(430, 253), (430, 295)])
    text(d, (444, 272), "是")
    rect(d, 430, 320, 430, 50, "查询该月份的考勤记录")
    arrow(d, [(430, 345), (430, 368)])
    rect(d, 430, 395, 470, 54, "仅保留状态为正常、迟到、早退且未驳回的记录")
    arrow(d, [(430, 422), (430, 446)])
    rect(d, 430, 475, 470, 58, "统计出勤天数\n应发金额 = 出勤天数 × 岗位日补贴标准")
    arrow(d, [(430, 504), (430, 523)])
    diamond(d, 430, 575, 230, 52, "应发金额超过月度封顶金额？")
    # 是 -> 封顶
    arrow(d, [(660, 575), (680, 575)])
    text(d, (668, 561), "是")
    rect(d, 790, 575, 220, 50, "应发金额取月度封顶金额")
    arrow(d, [(790, 600), (790, 645), (438, 645)])
    # 否 -> 继续
    arrow(d, [(430, 627), (430, 664)])
    text(d, (444, 640), "否")
    rect(d, 430, 690, 470, 52, "返回核算结果，用于新建或更新草稿记录")
    arrow(d, [(430, 716), (430, 739)])
    rect(d, 430, 760, 140, 42, "结束", radius=21)

    save(img, W, H, "flow_subsidy.png")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    make_usecase()
    make_attendance_flow()
    make_subsidy_flow()
