import os
import struct

import pytest

from noteforge.pdf_view import pdf_page


def authored_pdf(path):
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>",
               b"<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >>"]
    for _ in range(2):
        objects.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 400] "
                       b"/Resources << >> /Contents 5 0 R >>")
    content = b"0.5 0 0.8 RG 4 w 20 100 m 280 300 l S"
    objects.append(b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n"
                   + content + b"\nendstream")
    pdf, offsets = b"%PDF-1.4\n", [0]
    for index, value in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += str(index).encode() + b" 0 obj\n" + value + b"\nendobj\n"
    xref = len(pdf)
    pdf += b"xref\n0 6\n0000000000 65535 f \n"
    for offset in offsets[1:]:
        pdf += f"{offset:010} 00000 n \n".encode()
    pdf += f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    path.write_bytes(pdf)
    return path


def test_invalid_document_is_rejected_without_starting_renderer(tmp_path):
    source = tmp_path / "broken.pdf"
    source.write_bytes(b"not a PDF")
    with pytest.raises(ValueError, match="повреждён"):
        pdf_page(source)


@pytest.mark.skipif(os.environ.get("NOTEFORGE_SYSTEM_PDF_TEST") != "1",
                    reason="Windows PDF broker outside restricted sandbox required")
def test_real_windows_pdf_pages_zoom_and_data_only_filename(tmp_path):
    source = authored_pdf(tmp_path / "Партия'; $env_TEST.pdf")
    assert pdf_page(source)["pages"] == 2
    target = tmp_path / "page.png"
    info = pdf_page(source, target, page=1, width=600)
    data = target.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", data[16:24]) == (600, 800)
    assert info == {"pages": 2, "page": 1, "width": 600, "height": 800}
    pdf_page(source, target, page=0, width=300)
    assert struct.unpack(">II", target.read_bytes()[16:24]) == (300, 400)
    original = target.read_bytes()
    with pytest.raises(ValueError, match="Invalid PDF page"):
        pdf_page(source, target, page=2)
    assert target.read_bytes() == original
