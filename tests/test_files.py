from io import BytesIO

import pytest
from PIL import Image

from crewai_base.core.errors import AppError
from crewai_base.modules.files.service import parse, resolve_path


def test_upload_parse_download_and_auth(admin):
    response = admin.post(
        "/api/v1/files", files={"file": ("../notes.md", "项目目标：可复用基础框架".encode(), "text/plain")}
    )
    assert response.status_code == 201
    row = response.json()
    assert row["filename"] == "notes.md"
    download = admin.get(f"/api/v1/files/{row['id']}/download")
    assert download.status_code == 200
    assert "可复用" in download.text
    admin.cookies.clear()
    assert admin.get(f"/api/v1/files/{row['id']}/download").status_code == 401


def test_types_limits_paths_and_html(admin, settings, tmp_path):
    assert admin.post("/api/v1/files", files={"file": ("bad.exe", b"abc")}).status_code == 400
    assert admin.post("/api/v1/files", files={"file": ("empty.txt", b" ")}).status_code == 400
    assert admin.post("/api/v1/files", files={"file": ("bad.pdf", b"not a pdf")}).status_code == 400
    settings.max_upload_bytes = 10
    assert admin.post("/api/v1/files", files={"file": ("big.txt", b"x" * 11)}).status_code == 413
    with pytest.raises(AppError):
        resolve_path(tmp_path, "../private")
    kind, _, text = parse("test.html", b"<h1>Title</h1><script>secret()</script><p>Body</p>", 1000)
    assert kind == "html" and "Title" in text and "secret" not in text
    with pytest.raises(AppError):
        parse("big.txt", b"x" * 101, 100)


def test_images_are_preview_only(configured):
    admin, _ = configured
    buffer = BytesIO()
    Image.new("RGB", (10, 10)).save(buffer, format="PNG")
    row = admin.post("/api/v1/files", files={"file": ("small.png", buffer.getvalue(), "image/png")}).json()
    assert row["kind"] == "image"
    assert (
        admin.get(f"/api/v1/files/{row['id']}/download?inline=true")
        .headers["content-disposition"]
        .startswith("inline")
    )
    response = admin.post("/api/v1/runs", json={"file_ids": [row["id"]]})
    assert response.status_code == 400 and response.json()["error"]["code"] == "image_not_supported"


def test_docx_and_pdf_text():
    from docx import Document

    document = Document()
    document.add_paragraph("A reusable framework")
    buffer = BytesIO()
    document.save(buffer)
    assert "reusable" in parse("notes.docx", buffer.getvalue(), 1000)[2]
    # A minimal synthetic one-page PDF; no external fixture required.
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    stream = b"BT /F1 12 Tf 20 100 Td (Framework document) Tj ET"
    objects.append(f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream")
    pdf = b"%PDF-1.4\n"
    offsets = [0]
    for index, content in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += f"{index} 0 obj\n".encode() + content + b"\nendobj\n"
    start = len(pdf)
    pdf += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(
        f"{offset:010d} 00000 n \n".encode() for offset in offsets[1:]
    )
    pdf += f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{start}\n%%EOF".encode()
    assert "Framework document" in parse("notes.pdf", pdf, 1000)[2]
