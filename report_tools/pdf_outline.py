"""从 LibreOffice 导出的 PDF 书签中解析各级标题的物理页码。

只做本任务需要的最小解析：间接对象表、页面树顺序、大纲树标题与目标页引用。
PDF 字符串按字面量 ``(...)`` 与十六进制 ``<...>``（UTF-16BE）两种情况解码。
"""

from __future__ import annotations

import re


def _parse_objects(data: bytes) -> dict[int, bytes]:
    objects: dict[int, bytes] = {}
    for match in re.finditer(rb"(\d+)\s+0\s+obj\b", data):
        number = int(match.group(1))
        start = match.end()
        end = data.find(b"endobj", start)
        if end == -1:
            end = len(data)
        objects[number] = data[start:end]
    return objects


def _decode_pdf_string(raw: bytes) -> str:
    if raw.startswith(b"<"):
        hexdigits = re.sub(rb"[^0-9A-Fa-f]", b"", raw[1:-1])
        if len(hexdigits) % 2:
            hexdigits += b"0"
        payload = bytes.fromhex(hexdigits.decode("ascii"))
        if payload[:2] == b"\xfe\xff":
            return payload[2:].decode("utf-16-be", "replace")
        return payload.decode("utf-8", "replace")

    body = raw[1:-1]
    out = bytearray()
    i = 0
    while i < len(body):
        ch = body[i]
        if ch == 0x5C and i + 1 < len(body):  # backslash
            nxt = body[i + 1]
            mapping = {0x6E: 10, 0x72: 13, 0x74: 9, 0x62: 8, 0x66: 12}
            if nxt in mapping:
                out.append(mapping[nxt])
                i += 2
                continue
            if 0x30 <= nxt <= 0x37:
                octal = body[i + 1:i + 4]
                match = re.match(rb"[0-7]{1,3}", octal)
                out.append(int(match.group(0), 8) & 0xFF)
                i += 1 + len(match.group(0))
                continue
            out.append(nxt)
            i += 2
            continue
        out.append(ch)
        i += 1
    payload = bytes(out)
    if payload[:2] == b"\xfe\xff":
        return payload[2:].decode("utf-16-be", "replace")
    return payload.decode("utf-8", "replace")


def _page_order(objects: dict[int, bytes], root: int) -> list[int]:
    order: list[int] = []

    def walk(number: int) -> None:
        body = objects.get(number, b"")
        if re.search(rb"/Type\s*/Pages", body):
            for kids in re.findall(rb"/Kids\s*\[(.*?)\]", body, re.S):
                for kid in re.findall(rb"(\d+)\s+0\s+R", kids):
                    walk(int(kid))
        else:
            order.append(number)

    walk(root)
    return order


def _collect_outline(objects: dict[int, bytes], first: int,
                     acc: list[tuple[int, str, int | None]], depth: int = 0) -> None:
    number: int | None = first
    while number:
        body = objects.get(number, b"")
        title_match = re.search(rb"/Title\s*(\((?:\\.[^\\()]|[^\\()])*\)|<[0-9A-Fa-f\s]*>)",
                                body, re.S)
        title = _decode_pdf_string(title_match.group(1)) if title_match else ""
        dest_match = (re.search(rb"/Dest\s*\[\s*(\d+)\s+0\s+R", body)
                      or re.search(rb"/D\s*\[\s*(\d+)\s+0\s+R", body))
        dest = int(dest_match.group(1)) if dest_match else None
        acc.append((depth, title.strip(), dest))

        child = re.search(rb"/First\s+(\d+)\s+0\s+R", body)
        if child:
            _collect_outline(objects, int(child.group(1)), acc, depth + 1)
        nxt = re.search(rb"/Next\s+(\d+)\s+0\s+R", body)
        number = int(nxt.group(1)) if nxt else None


def outline_pages(pdf_path: str) -> dict[str, int]:
    """返回 ``{标题文本: 物理页码(1 起)}``。"""
    data = open(pdf_path, "rb").read()
    objects = _parse_objects(data)

    catalog = None
    for body in objects.values():
        if re.search(rb"/Type\s*/Catalog", body):
            catalog = body
            break
    if catalog is None:
        raise RuntimeError("PDF 中未找到 Catalog")

    pages_ref = re.search(rb"/Pages\s+(\d+)\s+0\s+R", catalog)
    if pages_ref is None:
        raise RuntimeError("PDF 中未找到页面树根")
    pages = _page_order(objects, int(pages_ref.group(1)))
    page_index = {obj: idx + 1 for idx, obj in enumerate(pages)}

    outlines_ref = re.search(rb"/Outlines\s+(\d+)\s+0\s+R", catalog)
    if outlines_ref is None:
        return {}
    outlines = objects[int(outlines_ref.group(1))]
    first = re.search(rb"/First\s+(\d+)\s+0\s+R", outlines)
    if first is None:
        return {}

    items: list[tuple[int, str, int | None]] = []
    _collect_outline(objects, int(first.group(1)), items)

    result: dict[str, int] = {}
    for _depth, title, dest in items:
        if title and dest in page_index:
            result.setdefault(title, page_index[dest])
    return result


def outline_sequence(pdf_path: str) -> list[tuple[int, str, int]]:
    """按文档顺序返回 ``[(层级, 标题, 物理页码), ...]``。"""
    data = open(pdf_path, "rb").read()
    objects = _parse_objects(data)

    catalog = None
    for body in objects.values():
        if re.search(rb"/Type\s*/Catalog", body):
            catalog = body
            break
    if catalog is None:
        raise RuntimeError("PDF 中未找到 Catalog")

    pages_ref = re.search(rb"/Pages\s+(\d+)\s+0\s+R", catalog)
    pages = _page_order(objects, int(pages_ref.group(1)))
    page_index = {obj: idx + 1 for idx, obj in enumerate(pages)}

    outlines_ref = re.search(rb"/Outlines\s+(\d+)\s+0\s+R", catalog)
    if outlines_ref is None:
        return []
    outlines = objects[int(outlines_ref.group(1))]
    first = re.search(rb"/First\s+(\d+)\s+0\s+R", outlines)
    if first is None:
        return []

    items: list[tuple[int, str, int | None]] = []
    _collect_outline(objects, int(first.group(1)), items)
    return [(depth, title, page_index[dest])
            for depth, title, dest in items
            if title and dest in page_index]


if __name__ == "__main__":  # pragma: no cover
    import sys

    for key, value in outline_pages(sys.argv[1]).items():
        print(f"{value:>4}  {key}")
