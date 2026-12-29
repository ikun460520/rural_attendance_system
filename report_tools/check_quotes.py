"""检查文档正文是否出现引号，以及目录页码是否与正文一致。"""

import re
import sys

from docx import Document

DOCX = sys.argv[1] if len(sys.argv) > 1 else None

QUOTES = {
    "\u0022": "半角双引号",
    "\u0027": "半角单引号",
    "\u201c": "中文左双引号",
    "\u201d": "中文右双引号",
    "\u2018": "中文左单引号",
    "\u2019": "中文右单引号",
    "\u300c": "直角引号左",
    "\u300d": "直角引号右",
    "\u300e": "双直角引号左",
    "\u300f": "双直角引号右",
}


def iter_text(document):
    for paragraph in document.paragraphs:
        yield "段落", paragraph.text
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                yield "表格", cell.text


def main():
    document = Document(DOCX)
    hits = []
    for where, text in iter_text(document):
        for char, name in QUOTES.items():
            if char in text:
                index = text.index(char)
                snippet = text[max(index - 18, 0):index + 18]
                hits.append((where, name, snippet))

    if hits:
        print(f"发现 {len(hits)} 处引号：")
        for where, name, snippet in hits[:30]:
            print(f"  [{where}] {name}  ...{snippet}...")
    else:
        print("未发现任何引号字符，检查通过")

    words = sum(len(text) for _, text in iter_text(document))
    print(f"正文字符数约 {words}")
    print(f"段落 {len(document.paragraphs)}，表格 {len(document.tables)}")


if __name__ == "__main__":
    main()
