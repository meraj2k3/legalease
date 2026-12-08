from __future__ import annotations

import json
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from database import UPLOAD_DIR, DocumentRecord, get_db
from models.schemas import (
    DocumentDetailResponse,
    DocumentSummaryItem,
    PageContent,
    SampleDocumentRequest,
    UploadResponse,
)
from services.chunker import chunk_pages
from services.embeddings import delete_document_index, index_document_chunks
from services.pdf_extractor import ExtractedPage, extract_document
from services.serializers import SAMPLE_CONTRACTS, to_detail, to_summary

router = APIRouter(prefix="/api", tags=["Documents & Upload"])

ALLOWED_EXTENSIONS = {"pdf", "docx", "txt", "md"}
MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024


@router.post("/upload", response_model=UploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename.")

    ext = Path(file.filename).suffix.lower().lstrip(".")
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '.{ext}'. Allowed formats: PDF, DOCX, TXT, MD.",
        )

    content = await file.read(MAX_FILE_SIZE_BYTES + 1)
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 25 MB maximum size limit.")

    doc_id = uuid.uuid4().hex[:16]
    safe_name = "".join(
        char for char in Path(file.filename.replace("\\", "/")).name if char.isprintable()
    ).strip()[:255]
    if not safe_name:
        safe_name = f"uploaded_document.{ext}"
    saved_path = UPLOAD_DIR / f"{doc_id}_{safe_name}"

    try:
        saved_path.write_bytes(content)
        extracted = extract_document(saved_path, ext)
    except ValueError as exc:
        saved_path.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        saved_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Failed to extract document text: {exc}") from exc

    try:
        pages_payload = [PageContent(page=p.page, text=p.text).model_dump() for p in extracted.pages]
        chunks = chunk_pages(doc_id, extracted.pages)
        chunks_indexed = index_document_chunks(doc_id, chunks)

        record = DocumentRecord(
            id=doc_id,
            filename=safe_name,
            file_type=ext.upper(),
            file_size=len(content),
            page_count=extracted.page_count,
            word_count=extracted.word_count,
            char_count=extracted.char_count,
            status="indexed",
            raw_text=extracted.raw_text,
            pages_json=json.dumps(pages_payload),
        )
        db.add(record)
        db.commit()
        db.refresh(record)
    except Exception as exc:
        db.rollback()
        delete_document_index(doc_id)
        saved_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail="Failed to index or store uploaded document.") from exc

    return UploadResponse(
        document=to_summary(record),
        chunks_indexed=chunks_indexed,
        message=f"Uploaded and indexed {chunks_indexed} searchable legal segments.",
    )


@router.post("/upload/sample", response_model=UploadResponse)
def load_sample_document(
    payload: SampleDocumentRequest,
    db: Session = Depends(get_db),
):
    sample = SAMPLE_CONTRACTS.get(payload.template)
    if not sample:
        raise HTTPException(status_code=404, detail="Sample template not found.")

    filename, raw_text = sample
    doc_id = uuid.uuid4().hex[:16]
    pages = [ExtractedPage(page=1, text=raw_text.strip())]
    pages_payload = [{"page": 1, "text": raw_text.strip()}]
    try:
        chunks = chunk_pages(doc_id, pages)
        chunks_indexed = index_document_chunks(doc_id, chunks)

        record = DocumentRecord(
            id=doc_id,
            filename=filename,
            file_type="TXT",
            file_size=len(raw_text.encode("utf-8")),
            page_count=1,
            word_count=len(raw_text.split()),
            char_count=len(raw_text),
            status="indexed",
            raw_text=raw_text.strip(),
            pages_json=json.dumps(pages_payload),
        )
        db.add(record)
        db.commit()
        db.refresh(record)
    except Exception as exc:
        db.rollback()
        delete_document_index(doc_id)
        raise HTTPException(status_code=500, detail="Failed to index or store sample document.") from exc

    return UploadResponse(
        document=to_summary(record),
        chunks_indexed=chunks_indexed,
        message=f"Loaded sample contract '{filename}' ({chunks_indexed} segments indexed).",
    )


@router.get("/documents", response_model=list[DocumentSummaryItem])
def list_documents(db: Session = Depends(get_db)):
    records = db.query(DocumentRecord).order_by(DocumentRecord.created_at.desc()).all()
    return [to_summary(r) for r in records]


@router.get("/documents/{doc_id}", response_model=DocumentDetailResponse)
def get_document(doc_id: str, db: Session = Depends(get_db)):
    record = db.query(DocumentRecord).filter(DocumentRecord.id == doc_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Document not found.")
    return to_detail(record)


@router.delete("/documents/{doc_id}")
def delete_document(doc_id: str, db: Session = Depends(get_db)):
    record = db.query(DocumentRecord).filter(DocumentRecord.id == doc_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Document not found.")

    delete_document_index(doc_id)
    for file_path in UPLOAD_DIR.glob(f"{doc_id}_*"):
        file_path.unlink(missing_ok=True)

    db.delete(record)
    db.commit()
    return {"deleted": True, "document_id": doc_id}
