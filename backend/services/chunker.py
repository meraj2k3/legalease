from __future__ import annotations

import re
from dataclasses import dataclass

from langchain_text_splitters import RecursiveCharacterTextSplitter

from services.pdf_extractor import ExtractedPage

SECTION_PATTERN = re.compile(
    r"^(?:(?:ARTICLE|SECTION|CLAUSE)\s+[IVXLC0-9]+(?:\.[0-9]+)*[:.\-\s]+.*|[0-9]{1,2}(?:\.[0-9]{1,2})*\.?\s+[A-Z][^\n]{2,80})$",
    re.MULTILINE,
)


@dataclass
class DocumentChunk:
    chunk_id: str
    document_id: str
    chunk_index: int
    page_number: int
    section: str
    text: str


def _detect_section(text: str, fallback: str) -> str:
    matches = SECTION_PATTERN.findall(text)
    if matches:
        heading = matches[0].strip()
        return heading[:90]
    for line in text.splitlines():
        clean = line.strip()
        if 4 <= len(clean) <= 72 and clean.isupper():
            return clean.title()
    return fallback


def chunk_pages(
    document_id: str,
    pages: list[ExtractedPage],
    chunk_size: int = 1000,
    chunk_overlap: int = 180,
) -> list[DocumentChunk]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", "; ", " ", ""],
    )

    chunks: list[DocumentChunk] = []
    last_section = "General Provisions"

    for page in pages:
        split_texts = splitter.split_text(page.text)
        for text in split_texts:
            clean = text.strip()
            if not clean:
                continue
            section = _detect_section(clean, last_section)
            last_section = section
            idx = len(chunks)
            chunks.append(
                DocumentChunk(
                    chunk_id=f"{document_id}_chunk_{idx}",
                    document_id=document_id,
                    chunk_index=idx,
                    page_number=page.page,
                    section=section,
                    text=clean,
                )
            )

    return chunks
