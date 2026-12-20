from pathlib import Path
import fitz  # PyMuPDF
from docx import Document as DocxDocument


def extract_pdf(file_path):
    """Extract text from a PDF using PyMuPDF, keeping page numbers."""
    pages = []

    with fitz.open(str(file_path)) as document:
        for page_number, page in enumerate(document, start=1):
            text = page.get_text("text") or ""

            if text.strip():
                pages.append({
                    "page": page_number,
                    "text": text.strip()
                })

    return pages


def extract_docx(file_path):
    """Extract paragraphs from a DOCX document."""
    document = DocxDocument(str(file_path))

    text = "\\n".join(
        paragraph.text
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    )

    return [{"page": None, "text": text}] if text.strip() else []


def extract_txt(file_path):
    """Extract text from a TXT document."""
    text = Path(file_path).read_text(
        encoding="utf-8",
        errors="replace"
    )

    return [{"page": None, "text": text}] if text.strip() else []


def extract_document_text(file_path, file_type):
    """Choose the correct extraction method."""
    file_type = file_type.lower()

    if file_type == ".pdf":
        return extract_pdf(file_path)

    elif file_type == ".docx":
        return extract_docx(file_path)

    elif file_type == ".txt":
        return extract_txt(file_path)

    else:
        raise ValueError("Unsupported document format")
