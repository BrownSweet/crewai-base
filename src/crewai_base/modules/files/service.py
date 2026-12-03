from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

from crewai_base.core.errors import AppError

KINDS = {
    ".txt": "text",
    ".md": "text",
    ".csv": "text",
    ".tsv": "text",
    ".html": "html",
    ".htm": "html",
    ".pdf": "pdf",
    ".docx": "docx",
    ".png": "image",
    ".jpg": "image",
    ".jpeg": "image",
    ".webp": "image",
}
MIMES = {
    "text": "text/plain",
    "html": "text/html",
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


class TextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.hidden = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.hidden += 1
        if tag in {"p", "br", "div", "li", "h1", "h2"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def resolve_path(root: Path, stored: str) -> Path:
    root = root.resolve()
    path = (root / stored).resolve()
    if root == path or root not in path.parents:
        raise AppError("invalid_path", "文件路径非法")
    return path


def parse(filename: str, content: bytes, limit: int):
    kind = KINDS.get(Path(filename).suffix.lower())
    if not kind:
        raise AppError("unsupported_file", "不支持的文件类型")
    text = None
    content_type = MIMES.get(kind)
    try:
        if kind in {"text", "html"}:
            text = content.decode("utf-8-sig")
            if kind == "html":
                parser = TextParser()
                parser.feed(text)
                text = "".join(parser.parts)
        elif kind == "pdf":
            import pdfplumber

            parts = []
            with pdfplumber.open(BytesIO(content)) as document:
                if len(document.pages) > 100:
                    raise AppError("too_many_pages", "PDF 最多 100 页")
                total = 0
                for page in document.pages:
                    value = page.extract_text() or ""
                    total += len(value)
                    if total > limit:
                        raise AppError("input_too_long", f"解析文字超过 {limit} 字符")
                    parts.append(value)
            text = "\n".join(parts)
        elif kind == "docx":
            from docx import Document

            with ZipFile(BytesIO(content)) as archive:
                if sum(item.file_size for item in archive.infolist()) > 40 * 1024 * 1024:
                    raise AppError("expanded_file_too_large", "文档解压大小超过 40 MB")
            document = Document(BytesIO(content))
            parts = [p.text for p in document.paragraphs]
            parts += [
                "\t".join(cell.text for cell in row.cells) for table in document.tables for row in table.rows
            ]
            text = "\n".join(parts)
        else:
            with Image.open(BytesIO(content)) as image:
                if image.format not in {"PNG", "JPEG", "WEBP"} or image.width * image.height > 20_000_000:
                    raise AppError("invalid_image", "图片格式不支持或像素超过 2000 万")
                content_type = Image.MIME[image.format]
                image.verify()
    except AppError:
        raise
    except Exception:
        raise AppError("file_parse_failed", "文件无法解析；请检查格式、UTF-8 编码或是否加密") from None
    if text is not None:
        text = text.strip()
        if not text:
            raise AppError("empty_document", "没有可提取文字，扫描文档需要另行 OCR")
        if len(text) > limit:
            raise AppError("input_too_long", f"解析文字超过 {limit} 字符")
    return kind, content_type, text


def public_file(row):
    return {
        key: getattr(row, key)
        for key in ("id", "filename", "kind", "content_type", "size_bytes", "created_at")
    }
