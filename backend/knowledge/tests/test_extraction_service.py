import tempfile
import zipfile
from pathlib import Path

from django.test import SimpleTestCase
from pypdf import PdfWriter

from knowledge.services.extraction_service import ExtractionError, extract_text

DOCX_XML = (
    '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
    "<w:body>"
    "<w:p><w:r><w:t>Refunds within </w:t></w:r><w:r><w:t>30 days.</w:t></w:r></w:p>"
    "<w:tbl><w:tr>"
    "<w:tc><w:p><w:r><w:t>Plan</w:t></w:r></w:p></w:tc>"
    "<w:tc><w:p><w:r><w:t>$10</w:t></w:r></w:p></w:tc>"
    "</w:tr></w:tbl>"
    "</w:body></w:document>"
)


class ExtractionServiceTests(SimpleTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_txt_utf8(self):
        path = self.dir / "a.txt"
        path.write_text("Café opens at 9am", encoding="utf-8")
        self.assertEqual(extract_text(str(path), ".txt"), "Café opens at 9am")

    def test_docx_paragraphs_and_tables(self):
        path = self.dir / "a.docx"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("word/document.xml", DOCX_XML)
        text = extract_text(str(path), ".docx")
        self.assertIn("Refunds within 30 days.", text)
        self.assertIn("Plan | $10", text)

    def test_blank_pdf_has_no_text(self):
        path = self.dir / "blank.pdf"
        writer = PdfWriter()
        writer.add_blank_page(width=200, height=200)
        with open(path, "wb") as handle:
            writer.write(handle)
        self.assertEqual(extract_text(str(path), ".pdf").strip(), "")

    def test_corrupted_docx_raises(self):
        path = self.dir / "bad.docx"
        path.write_bytes(b"not a zip")
        with self.assertRaises(ExtractionError):
            extract_text(str(path), ".docx")

    def test_corrupted_pdf_raises(self):
        path = self.dir / "bad.pdf"
        path.write_bytes(b"not a pdf")
        with self.assertRaises(ExtractionError):
            extract_text(str(path), ".pdf")

    def test_unsupported_extension_raises(self):
        with self.assertRaises(ExtractionError):
            extract_text("x.png", ".png")
