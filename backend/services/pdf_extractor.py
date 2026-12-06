from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from docx import Document as DocxDocument
from PyPDF2 import PdfReader


@dataclass
class ExtractedPage:
    page: int
    text: str


@dataclass
class ExtractedDocument:
    raw_text: str
    pages: list[ExtractedPage]
    page_count: int
    word_count: int
    char_count: int


def _clean_text(text: str) -> str:
    text = text.replace("\x00", "")
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_from_pdf(file_path: Path) -> ExtractedDocument:
    reader = PdfReader(str(file_path))
    if reader.is_encrypted:
        try:
            reader.decrypt("")
        except Exception as exc:
            raise ValueError("PDF is password-protected and cannot be decrypted.") from exc

    pages: list[ExtractedPage] = []
    for idx, page in enumerate(reader.pages, start=1):
        raw_page = page.extract_text() or ""
        cleaned = _clean_text(raw_page)
        if cleaned:
            pages.append(ExtractedPage(page=idx, text=cleaned))

    if not pages:
        raise ValueError(
            "No extractable text was found in this PDF. If it is a scanned image PDF, please run OCR first or upload a text-based PDF/DOCX/TXT."
        )

    raw_text = "\n\n".join(p.text for p in pages)
    words = raw_text.split()
    return ExtractedDocument(
        raw_text=raw_text,
        pages=pages,
        page_count=len(reader.pages) or len(pages),
        word_count=len(words),
        char_count=len(raw_text),
    )


def extract_from_docx(file_path: Path) -> ExtractedDocument:
    doc = DocxDocument(str(file_path))
    blocks: list[str] = []

    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            blocks.append(text)

    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                blocks.append(" | ".join(cells))

    full_text = _clean_text("\n\n".join(blocks))
    if not full_text:
        raise ValueError("The DOCX file does not contain extractable text.")

    pages = _paginate_text(full_text, chars_per_page=2600)
    return ExtractedDocument(
        raw_text=full_text,
        pages=pages,
        page_count=len(pages),
        word_count=len(full_text.split()),
        char_count=len(full_text),
    )


def extract_from_text(file_path: Path) -> ExtractedDocument:
    raw = file_path.read_text(encoding="utf-8", errors="replace")
    full_text = _clean_text(raw)
    if not full_text:
        raise ValueError("The uploaded text file is empty.")

    pages = _paginate_text(full_text, chars_per_page=2600)
    return ExtractedDocument(
        raw_text=full_text,
        pages=pages,
        page_count=len(pages),
        word_count=len(full_text.split()),
        char_count=len(full_text),
    )


def _paginate_text(text: str, chars_per_page: int = 2600) -> list[ExtractedPage]:
    paragraphs = text.split("\n\n")
    pages: list[ExtractedPage] = []
    current: list[str] = []
    current_len = 0

    for para in paragraphs:
        if current and current_len + len(para) > chars_per_page:
            pages.append(ExtractedPage(page=len(pages) + 1, text="\n\n".join(current)))
            current = [para]
            current_len = len(para)
        else:
            current.append(para)
            current_len += len(para) + 2

    if current:
        pages.append(ExtractedPage(page=len(pages) + 1, text="\n\n".join(current)))

    return pages or [ExtractedPage(page=1, text=text)]


def extract_document(file_path: Path, extension: str) -> ExtractedDocument:
    ext = extension.lower().lstrip(".")
    if ext == "pdf":
        return extract_from_pdf(file_path)
    if ext == "docx":
        return extract_from_docx(file_path)
    if ext in {"txt", "md"}:
        return extract_from_text(file_path)
    raise ValueError(f"Unsupported file format '.{ext}'. Supported formats: PDF, DOCX, TXT, MD.")
