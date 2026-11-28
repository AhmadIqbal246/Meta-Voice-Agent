"""Extract plain text from uploaded PDF / DOCX / TXT files."""

import logging
import zipfile
import xml.etree.ElementTree as ET

from pypdf import PdfReader
from pypdf.errors import PdfReadError

logger = logging.getLogger(__name__)

# DOCX is a zip archive of WordprocessingML XML. Parsing it with the standard
# library avoids native dependencies (lxml) and keeps extraction portable.
_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_DOCX_BODY_PART = "word/document.xml"
_MAX_DOCX_XML_BYTES = 50 * 1024 * 1024


class ExtractionError(Exception):
    pass


def extract_text(path, extension):
    extension = (extension or "").lower()
    if extension == ".pdf":
        return _extract_pdf(path)
    if extension == ".docx":
        return _extract_docx(path)
    if extension == ".txt":
        return _extract_txt(path)
    raise ExtractionError(f"Unsupported file type: {extension or 'unknown'}.")


def _extract_pdf(path):
    try:
        reader = PdfReader(path)
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception as exc:
                raise ExtractionError("This PDF is password-protected.") from exc
        pages = []
        for page in reader.pages:
            try:
                pages.append(page.extract_text() or "")
            except Exception:  # one broken page must not fail the whole file
                logger.warning("Could not extract text from a PDF page in %s", path)
        return "\n\n".join(pages)
    except ExtractionError:
        raise
    except (PdfReadError, ValueError, OSError) as exc:
        raise ExtractionError("This PDF could not be read. It may be corrupted.") from exc


def _extract_docx(path):
    try:
        with zipfile.ZipFile(path) as archive:
            info = archive.getinfo(_DOCX_BODY_PART)
            if info.file_size > _MAX_DOCX_XML_BYTES:
                raise ExtractionError("This DOCX file is too large to process.")
            root = ET.fromstring(archive.read(info))
    except ExtractionError:
        raise
    except (zipfile.BadZipFile, KeyError, ET.ParseError, OSError) as exc:
        raise ExtractionError("This DOCX file could not be read. It may be corrupted.") from exc

    body = root.find(f"{_W}body")
    if body is None:
        return ""
    parts = []
    for element in body:
        if element.tag == f"{_W}p":
            text = _docx_paragraph_text(element).strip()
            if text:
                parts.append(text)
        elif element.tag == f"{_W}tbl":
            for row in element.iter(f"{_W}tr"):
                cells = [
                    " ".join(
                        _docx_paragraph_text(paragraph).strip()
                        for paragraph in cell.iter(f"{_W}p")
                    ).strip()
                    for cell in row.findall(f"{_W}tc")
                ]
                cells = [cell for cell in cells if cell]
                if cells:
                    parts.append(" | ".join(cells))
    return "\n\n".join(parts)


def _docx_paragraph_text(paragraph):
    pieces = []
    for node in paragraph.iter():
        if node.tag == f"{_W}t" and node.text:
            pieces.append(node.text)
        elif node.tag == f"{_W}tab":
            pieces.append("\t")
        elif node.tag in (f"{_W}br", f"{_W}cr"):
            pieces.append("\n")
    return "".join(pieces)


def _extract_txt(path):
    try:
        with open(path, "rb") as handle:
            raw = handle.read()
    except OSError as exc:
        raise ExtractionError("The text file could not be read.") from exc
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")
