"""把期末作业终稿里的旧版网页截图替换为美化主题后的实拍截图。

只替换图 5-13 至图 5-22 对应的十张界面图，保留正文、表格、代码截图与用户改动。
新截图按原显示宽度等比缩放，避免拉伸。
"""
import io
import os
import shutil
import sys

import docx
from docx.oxml.ns import qn
from docx.shared import Emu
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")

WS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = r"C:\Users\11111\Desktop\软件工程期末作业-查亚哲-终稿.docx"
BACKUP = os.path.join(WS, ".tmp", "beautify", "desktop_source.docx")
OUT = os.path.join(WS, ".tmp", "beautify", "report_stage1.docx")
IMG_DIR = os.path.join(WS, "screenshots_final")

# 媒体文件名 -> 新截图。旧稿中这十张图对应图 5-13 至图 5-22。
REPLACEMENTS = {
    "image19.jpg": "01-login.png",             # 图 5-13 系统登录页面
    "image20.jpg": "02-dashboard-admin.png",   # 图 5-14 管理员工作台
    "image21.jpg": "11-attendance-worker.png", # 图 5-15 在岗人员考勤页面
    "image22.jpg": "03-attendance-admin.png",  # 图 5-16 考勤记录与审核
    "image23.jpg": "12-leave-worker.png",      # 图 5-17 请假申请与审批
    "image24.jpg": "04-subsidy-admin.png",     # 图 5-18 补贴核算与审批
    "image25.jpg": "05-positions.png",         # 图 5-19 岗位管理
    "image26.jpg": "06-workers.png",           # 图 5-20 人员档案
    "image27.jpg": "07-reports.png",           # 图 5-21 统计报表
    "image28.jpg": "08-notices.png",           # 图 5-22 通知公告
}


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    shutil.copyfile(SRC, BACKUP)
    print("backup", BACKUP)

    doc = docx.Document(SRC)
    rels = doc.part.rels
    done = set()

    for shape in doc.inline_shapes:
        blip = shape._inline.graphic.graphicData.pic.blipFill.blip
        rid = blip.get(qn("r:embed"))
        part = rels[rid].target_part
        name = str(part.partname).split("/")[-1]
        if name not in REPLACEMENTS:
            continue

        shot = REPLACEMENTS[name]
        with Image.open(os.path.join(IMG_DIR, shot)) as image:
            rgb = image.convert("RGB")
            width_px, height_px = rgb.size
            buf = io.BytesIO()
            rgb.save(buf, "JPEG", quality=92, subsampling=0, optimize=True)
            data = buf.getvalue()

        old_w, old_h = shape.width, shape.height
        new_h = int(round(old_w * height_px / width_px))
        part._blob = data
        shape.height = Emu(new_h)
        done.add(name)
        print(
            f"{name}: {shot}  {width_px}x{height_px}  "
            f"{old_w / 360000:.2f}x{old_h / 360000:.2f}cm -> "
            f"{shape.width / 360000:.2f}x{new_h / 360000:.2f}cm  "
            f"{len(data)} bytes"
        )

    missing = set(REPLACEMENTS) - done
    if missing:
        raise RuntimeError(f"以下图片未在文档中找到: {sorted(missing)}")

    doc.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
