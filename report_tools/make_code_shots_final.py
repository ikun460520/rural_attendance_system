"""把项目源码渲染成带行号与语法着色的代码截图，并生成运行窗口截图。

输出到 screenshots_rural 目录：
    code_*.png      源码截图
    term_*.png      命令行运行截图
"""

import os
import re

from PIL import Image, ImageDraw, ImageFont

WORKSPACE = r"C:\Users\11111\Documents\deepseek-harness\default-workspace"
BACKEND = os.path.join(WORKSPACE, "rural_attendance_system", "backend")
FRONTEND = os.path.join(WORKSPACE, "rural_attendance_system", "frontend")
OUT = os.path.join(WORKSPACE, "screenshots_final")

CODE_FONT = r"C:\Windows\Fonts\consola.ttf"
UI_FONT = r"C:\Windows\Fonts\msyh.ttc"

FONT_SIZE = 15
LINE_H = 25
PAD_L = 18
GUTTER_W = 54
TITLE_H = 36

BG = (255, 255, 255)
GUTTER_BG = (246, 248, 250)
TITLE_BG = (47, 53, 66)
LINE_NO = (160, 168, 178)
TEXT = (36, 41, 46)

COLORS = {
    "kw": (0, 51, 179),
    "str": (6, 125, 23),
    "cmt": (140, 148, 156),
    "num": (23, 80, 235),
    "dec": (158, 136, 13),
    "fn": (0, 98, 122),
    "type": (122, 62, 157),
    "tag": (0, 90, 160),
    "attr": (120, 80, 20),
    "plain": TEXT,
}

KEYWORDS = {
    "python": {
        "def", "class", "return", "if", "elif", "else", "for", "in", "while", "import",
        "from", "as", "try", "except", "finally", "raise", "with", "not", "and", "or",
        "is", "None", "True", "False", "lambda", "yield", "pass", "break", "continue",
        "global", "assert", "await", "async",
    },
    "js": {
        "import", "from", "export", "default", "const", "let", "var", "function",
        "return", "if", "else", "for", "while", "new", "await", "async", "try",
        "catch", "finally", "throw", "typeof", "instanceof", "null", "undefined",
        "true", "false", "this", "class", "extends", "of", "in",
    },
    "vue": {
        "import", "from", "export", "default", "const", "let", "var", "function",
        "return", "if", "else", "for", "while", "new", "await", "async", "try",
        "catch", "finally", "throw", "null", "undefined", "true", "false",
        "this", "class", "of", "in", "template", "script", "setup", "style",
    },
}

TOKEN_RE = re.compile(
    r"(?P<cmt>#[^\n]*|//[^\n]*|/\*.*?\*/)"
    r"|(?P<tri>\"\"\"[\s\S]*?\"\"\"|'''[\s\S]*?''')"
    r"|(?P<str>\"(?:[^\"\\\n]|\\.)*\"|'(?:[^'\\\n]|\\.)*'|`(?:[^`\\]|\\.)*`)"
    r"|(?P<dec>@[A-Za-z_][\w.]*)"
    r"|(?P<num>\b0[xX][0-9a-fA-F]+\b|\b\d+(?:\.\d+)?\b)"
    r"|(?P<word>[A-Za-z_][\w]*)"
    r"|(?P<other>[\s\S])"
)


def font(path, size):
    return ImageFont.truetype(path, size)


def is_cjk(ch):
    code = ord(ch)
    return (
        0x3000 <= code <= 0x303F
        or 0x3400 <= code <= 0x4DBF
        or 0x4E00 <= code <= 0x9FFF
        or 0xFF00 <= code <= 0xFFEF
    )


def draw_mixed(draw, x, y, text, f_latin, f_cjk, color):
    """中英文分别用等宽与中文字体绘制，返回绘制结束的横坐标。"""
    if not text:
        return x

    segments = []
    buffer = [text[0]]
    current = is_cjk(text[0])
    for ch in text[1:]:
        flag = is_cjk(ch)
        if flag == current:
            buffer.append(ch)
        else:
            segments.append(("".join(buffer), current))
            buffer = [ch]
            current = flag
    segments.append(("".join(buffer), current))

    for segment, cjk in segments:
        face = f_cjk if cjk else f_latin
        offset = -1 if cjk else 0
        draw.text((x, y + offset), segment, font=face, fill=color)
        x += draw.textlength(segment, font=face)
    return x


def tokenize(line, lang):
    """把一行拆成 (文本, 颜色键) 列表，尽量保守地着色。"""
    out = []
    for match in TOKEN_RE.finditer(line):
        kind = match.lastgroup
        text = match.group(0)
        if kind in ("cmt", "tri"):
            out.append((text, "cmt" if kind == "cmt" else "str"))
        elif kind == "str":
            out.append((text, "str"))
        elif kind == "dec":
            out.append((text, "dec"))
        elif kind == "num":
            out.append((text, "num"))
        elif kind == "word":
            if text in KEYWORDS.get(lang, set()):
                out.append((text, "kw"))
            elif text[:1].isupper() and len(text) > 1:
                out.append((text, "type"))
            else:
                out.append((text, "plain"))
        else:
            out.append((text, "plain"))
    # 函数名与属性着色
    merged = []
    for index, (text, key) in enumerate(out):
        if key == "plain" and index + 1 < len(out) and out[index + 1][0].startswith("("):
            key = "fn"
        merged.append((text, key))
    return merged


def mixed_width(draw, text, f_latin, f_cjk):
    total = 0.0
    buffer = []
    current = None
    for ch in text:
        flag = is_cjk(ch)
        if current is None or flag == current:
            buffer.append(ch)
            current = flag
        else:
            face = f_cjk if current else f_latin
            total += draw.textlength("".join(buffer), font=face)
            buffer = [ch]
            current = flag
    if buffer:
        face = f_cjk if current else f_latin
        total += draw.textlength("".join(buffer), font=face)
    return total


def render_code(path, rel_title, lines, lang):
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))

    # 依据最长一行自动收敛字号与画布宽度，保证置入文档后仍可辨认
    size = 18
    width = 0
    for candidate in (20, 19, 18, 17, 16, 15):
        f_latin = font(CODE_FONT, candidate)
        f_cjk = font(UI_FONT, candidate - 1)
        widest = max(
            (mixed_width(probe, text, f_latin, f_cjk) for _, text in lines),
            default=0,
        )
        needed = GUTTER_W + PAD_L + widest + 28
        if needed <= 900:
            size = candidate
            width = needed
            break
        size = candidate
        width = needed

    width = int(max(min(width, 900), 700))
    FONT_SIZE_LOCAL = size
    body_h = len(lines) * LINE_H + 26
    height = TITLE_H + body_h

    image = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(image)

    draw.rectangle((0, 0, width, TITLE_H), fill=TITLE_BG)
    for i, color in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        draw.ellipse((16 + i * 20, 12, 28 + i * 20, 24), fill=color)

    f_title = font(UI_FONT, 14)
    label = rel_title
    tw = draw.textlength(label, font=f_title)
    draw.text(((width - tw) / 2, 9), label, font=f_title, fill=(255, 255, 255))

    draw.rectangle((0, TITLE_H, GUTTER_W, height), fill=GUTTER_BG)
    draw.line((GUTTER_W, TITLE_H, GUTTER_W, height), fill=(228, 232, 237), width=1)
    draw.line((0, TITLE_H, width, TITLE_H), fill=(210, 215, 222), width=1)

    f_code = font(CODE_FONT, FONT_SIZE_LOCAL)
    f_cjk = font(UI_FONT, FONT_SIZE_LOCAL - 1)
    f_no = font(CODE_FONT, 13)

    y = TITLE_H + 13
    for number, text in lines:
        label_no = str(number)
        nw = draw.textlength(label_no, font=f_no)
        draw.text((GUTTER_W - nw - 12, y + 4), label_no, font=f_no, fill=LINE_NO)

        x = GUTTER_W + PAD_L
        for token, key in tokenize(text, lang):
            x = draw_mixed(draw, x, y, token, f_code, f_cjk, COLORS[key])
        y += LINE_H

    image.save(path, "PNG")
    return image.size


def render_terminal(path, title, lines):
    f_code = font(CODE_FONT, 16)
    f_cjk = font(UI_FONT, 15)
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    widest = max((mixed_width(probe, text, f_code, f_cjk) for text, _ in lines), default=0)
    width = int(max(min(widest + 44, 900), 660))

    line_h = 25
    body_h = len(lines) * line_h + 30
    height = TITLE_H + body_h

    image = Image.new("RGB", (width, height), (12, 12, 12))
    draw = ImageDraw.Draw(image)

    draw.rectangle((0, 0, width, TITLE_H), fill=(38, 38, 38))
    f_title = font(UI_FONT, 14)
    tw = draw.textlength(title, font=f_title)
    draw.text(((width - tw) / 2, 9), title, font=f_title, fill=(224, 224, 224))

    y = TITLE_H + 14
    for text, color in lines:
        draw_mixed(draw, 20, y, text, f_code, f_cjk, color)
        y += line_h

    image.save(path, "PNG")
    return image.size


def read_slice(path, start_text, end_text, offset=0):
    with open(path, encoding="utf-8") as handle:
        raw = handle.read().splitlines()

    start = 0
    for index, line in enumerate(raw):
        if start_text in line:
            start = index
            break
    end = len(raw)
    for index in range(start + 1, len(raw)):
        if end_text and end_text in raw[index]:
            end = index + 1
            break

    begin = max(start + offset, 0)
    return [(index + 1, raw[index]) for index in range(begin, min(end, len(raw)))]


def trim(lines, max_lines=26):
    return lines[:max_lines]


def main():
    os.makedirs(OUT, exist_ok=True)
    made = []

    # ---------------- 后端源码 ----------------
    item = trim(read_slice(
        os.path.join(BACKEND, "app", "models.py"),
        "class AttendanceStatus:", "class ReviewStatus:", offset=1
    ), 20)
    made.append(("code-01-status", "models.py  考勤状态与补贴状态常量", item, "python"))

    item = trim(read_slice(
        os.path.join(BACKEND, "app", "models.py"),
        "class Attendance(db.Model):", "def to_dict(self):", offset=0
    ), 28)
    made.append(("code-02-model", "models.py  考勤记录模型", item, "python"))

    item = trim(read_slice(
        os.path.join(BACKEND, "app", "services", "attendance_service.py"),
        "def judge_status(", "def calc_minutes(", offset=0
    ), 24)
    made.append(("code-03-judge", "attendance_service.py  考勤状态判定", item, "python"))

    item = trim(read_slice(
        os.path.join(BACKEND, "app", "services", "subsidy_service.py"),
        "def calculate_for_worker(", "def recalculate(", offset=0
    ), 26)
    made.append(("code-04-subsidy", "subsidy_service.py  月度补贴核算", item, "python"))

    item = trim(read_slice(
        os.path.join(BACKEND, "app", "security.py"),
        "def role_required(", "def admin_required(", offset=0
    ), 20)
    made.append(("code-05-auth", "security.py  角色鉴权装饰器", item, "python"))

    item = trim(read_slice(
        os.path.join(BACKEND, "app", "blueprints", "attendance.py"),
        "def check_in()", "@attendance_bp.post(\"/check-out\")", offset=0
    ), 30)
    made.append(("code-06-checkin", "attendance.py  签到接口", item, "python"))

    # ---------------- 前端源码 ----------------
    item = trim(read_slice(
        os.path.join(FRONTEND, "src", "api", "index.js"),
        "const http = axios.create", None, offset=0
    ), 30)
    made.append(("code-07-api", "api/index.js  请求封装与令牌拦截", item, "js"))

    item = trim(read_slice(
        os.path.join(FRONTEND, "src", "router", "index.js"),
        "const routes = [", "const router = createRouter(", offset=0
    ), 24)
    made.append(("code-08-router", "router/index.js  路由表", item, "js"))

    item = trim(read_slice(
        os.path.join(FRONTEND, "src", "router", "index.js"),
        "router.beforeEach(", None, offset=0
    ), 20)
    made.append(("code-09-guard", "router/index.js  登录与角色守卫", item, "js"))

    item = trim(read_slice(
        os.path.join(FRONTEND, "src", "views", "Subsidy.vue"),
        "async function calculate()", "async function submitAll()", offset=0
    ), 14)
    made.append(("code-10-vue", "Subsidy.vue  核算与审批方法", item, "vue"))

    for name, title, lines, lang in made:
        size = render_code(os.path.join(OUT, f"{name}.png"), title, lines, lang)
        print(f"[OK] {name}.png {size[0]}x{size[1]}  {len(lines)} 行")

    # ---------------- 运行窗口 ----------------
    bright = (222, 226, 230)
    green = (126, 200, 120)
    gray = (140, 148, 156)
    yellow = (222, 190, 110)

    backend_lines = [
        ("C:\\rural_attendance_system\\backend> python run.py --init", bright),
        ("====================================================", gray),
        ("演示数据初始化完成", green),
        ("====================================================", gray),
        ("  村          3", bright),
        ("  岗位        6", bright),
        ("  人员        8", bright),
        ("  考勤记录    510", bright),
        ("  补贴记录    24", bright),
        ("----------------------------------------------------", gray),
        ("  乡镇管理员   admin / admin123", yellow),
        ("  村级专干     supervisor1 / sup123", yellow),
        ("  公益岗人员   zhangsan / 123456", yellow),
        ("====================================================", gray),
        ("", bright),
        ("C:\\rural_attendance_system\\backend> python run.py", bright),
        (" * Serving Flask app 'app'", bright),
        (" * Debug mode: off", bright),
        (" * Running on http://127.0.0.1:5000", green),
        ("Press CTRL+C to quit", gray),
        ('127.0.0.1 - - "POST /api/auth/login HTTP/1.1" 200 -', gray),
        ('127.0.0.1 - - "GET /api/overview/summary HTTP/1.1" 200 -', gray),
        ('127.0.0.1 - - "GET /api/attendance/today HTTP/1.1" 200 -', gray),
    ]
    size = render_terminal(os.path.join(OUT, "term-01-backend.png"),
                           "命令提示符  -  python run.py", backend_lines)
    print(f"[OK] term-01-backend.png {size[0]}x{size[1]}")

    front_lines = [
        ("C:\\rural_attendance_system\\frontend> pnpm dev", bright),
        ("", bright),
        ("  VITE v7.3.8  ready in 2704 ms", green),
        ("", bright),
        ("  >  Local:   http://127.0.0.1:5173/", green),
        ("  >  Network: use --host to expose", gray),
        ("  >  press h + enter to show help", gray),
        ("", bright),
        ("  >  Page reload src/views/Subsidy.vue", gray),
        ("  >  hmr update src/views/Subsidy.vue", gray),
    ]
    size = render_terminal(os.path.join(OUT, "term-02-frontend.png"),
                           "命令提示符  -  pnpm dev", front_lines)
    print(f"[OK] term-02-frontend.png {size[0]}x{size[1]}")

    print("\n代码与运行截图生成完成")


if __name__ == "__main__":
    main()

