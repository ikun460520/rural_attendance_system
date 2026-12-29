"""两遍生成论文：先排版导出 PDF 取页码，再把页码写回目录。"""

import json
import os
import subprocess
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
WS = r"C:\Users\11111\Documents\deepseek-harness\default-workspace"
DOCX = os.path.join(WS, ".tmp", "thesis_build.docx")
FINAL = r"C:\Users\11111\Desktop\毕业\基于Flask和Vue的农村公益岗位考勤与补贴管理系统.docx"
PDF = os.path.join(WS, ".tmp", "thesis.pdf")
PAGEMAP = os.path.join(TOOLS, "thesis_pages.json")

NODE = r"C:\Users\11111\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe"
CLI = (r"D:\DeepSeek\resources\app.asar.unpacked\dsh\node_modules"
       r"\@deepseek-ai\libreoffice-kit\lib\cli.js")

sys.path.insert(0, TOOLS)
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def run(script, *args):
    result = subprocess.run(
        [sys.executable, os.path.join(TOOLS, script), *args],
        cwd=TOOLS, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if result.stdout.strip():
        print(result.stdout.strip())
    if result.returncode != 0:
        print(result.stderr[-3000:])
        raise SystemExit(f"{script} 执行失败")


def to_pdf():
    os.makedirs(os.path.dirname(PDF), exist_ok=True)
    if os.path.exists(PDF):
        os.remove(PDF)
    result = subprocess.run(
        [NODE, CLI, "convert", "--input", DOCX, "--output", PDF],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if not os.path.exists(PDF):
        print(result.stdout[-2000:])
        raise SystemExit("PDF 导出失败")


def count_pages(path):
    import re as _re
    data = open(path, "rb").read()
    best = 0
    for match in _re.finditer(rb"/Type\s*/Pages", data):
        chunk = data[data.find(b"/Count", match.end()):][:40] if False else data[match.end():match.end() + 400]
        found = _re.search(rb"/Count\s+(\d+)", chunk)
        if found:
            best = max(best, int(found.group(1)))
    return best or 1


def main():
    print("第一遍：生成带占位页码的文档")
    run("build_thesis.py", "--no-copy")

    print("导出 PDF 并解析书签页码")
    to_pdf()
    from pdf_outline import outline_sequence

    sequence = outline_sequence(PDF)
    pages = {}
    for _depth, title, page in sequence:
        pages.setdefault(title.strip(), page)
    pages.setdefault("参考文献", count_pages(PDF))

    with open(PAGEMAP, "w", encoding="utf-8") as fh:
        json.dump(pages, fh, ensure_ascii=False, indent=2)

    print(f"解析到 {len(pages)} 条标题，共 {count_pages(PDF)} 页")
    for title, page in list(pages.items())[:6]:
        print(f"  {page:>3}  {title}")

    print("第二遍：写入真实页码")
    run("build_thesis.py", "--with-pages", "--no-copy")

    preview = os.path.join(WS, "论文预览.pdf")
    if os.path.exists(preview):
        os.remove(preview)
    subprocess.run(
        [NODE, CLI, "convert", "--input", DOCX, "--output", preview],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    print(f"最终文档共 {count_pages(preview)} 页")

    # 拷回桌面；若原文件被占用则另存一份
    import shutil
    target = FINAL
    try:
        shutil.copyfile(DOCX, target)
    except PermissionError:
        base, ext = os.path.splitext(FINAL)
        target = base + "-新版" + ext
        shutil.copyfile(DOCX, target)
        print("原文件正被占用，已另存为:", target)
    print("已输出:", target)


if __name__ == "__main__":
    main()
