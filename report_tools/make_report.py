"""两遍生成报告：先排版导出 PDF 取页码，再把页码写回目录。"""

import json
import os
import shutil
import subprocess
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = r"C:\Users\11111\Documents\deepseek-harness\default-workspace"
DOCX = os.path.join(WORKSPACE, "基于Flask和Vue的农村公益岗位考勤与补贴管理系统.docx")
PDF = os.path.join(WORKSPACE, ".tmp", "rural_report.pdf")
PAGEMAP = os.path.join(TOOLS, "toc_pages.json")

NODE = (r"C:\Users\11111\.dsh\dsh-runtimes\dsh-primary-runtime"
        r"\dependencies\node\bin\node.exe")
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
        print(result.stderr[-2000:])
        raise SystemExit("PDF 导出失败")


def count_pages(pdf_path):
    """从页面树根的 Count 字段读取总页数。"""
    import re as _re

    data = open(pdf_path, "rb").read()
    best = 0
    for match in _re.finditer(rb"/Type\s*/Pages", data):
        chunk = data[match.end():match.end() + 400]
        count = _re.search(rb"/Count\s+(\d+)", chunk)
        if count:
            best = max(best, int(count.group(1)))
    return best or 1


def main():
    print("第一遍：生成带占位页码的文档")
    run("build_report.py")

    print("导出 PDF 并解析书签页码")
    to_pdf()
    from pdf_outline import outline_sequence

    sequence = outline_sequence(PDF)
    total_pages = count_pages(PDF)
    pages = {}
    for _depth, title, page in sequence:
        pages.setdefault(title, page)

    # 参考文献这类非标题样式可能没有书签，用总页数兜底
    pages.setdefault("参考文献", total_pages)

    with open(PAGEMAP, "w", encoding="utf-8") as handle:
        json.dump(pages, handle, ensure_ascii=False, indent=2)

    print(f"共解析到 {len(pages)} 条标题页码，PDF 共 {total_pages} 页")
    for title, page in list(pages.items())[:8]:
        print(f"  {page:>3}  {title}")
    print("  ...")

    print("第二遍：写入真实页码")
    run("build_report.py", "--with-pages")

    print("重新导出 PDF 供预览")
    preview = os.path.join(WORKSPACE, "报告预览.pdf")
    if os.path.exists(preview):
        os.remove(preview)
    subprocess.run(
        [NODE, CLI, "convert", "--input", DOCX, "--output", preview],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )

    from pdf_outline import outline_sequence as seq2

    final = seq2(preview)
    print(f"\n最终文档共 {max(p for _, _, p in final)} 页，书签 {len(final)} 条")


if __name__ == "__main__":
    main()
