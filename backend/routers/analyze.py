from __future__ import annotations

import json

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session

from database import DocumentRecord, get_db, utcnow
from models.schemas import AnalysisResult, AnalyzeRequest, PageContent
from services.analyzer import analyze_document

router = APIRouter(prefix="/api", tags=["Analysis"])


@router.post("/analyze/{doc_id}", response_model=AnalysisResult)
def run_analysis(
    doc_id: str,
    payload: AnalyzeRequest | None = Body(default=None),
    db: Session = Depends(get_db),
):
    req = payload or AnalyzeRequest()
    record = db.query(DocumentRecord).filter(DocumentRecord.id == doc_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Document not found.")

    if record.analysis_json and not req.force_reanalyze:
        try:
            return AnalysisResult(**json.loads(record.analysis_json))
        except Exception:
            pass

    try:
        raw_pages = json.loads(record.pages_json or "[]")
        pages = [PageContent(**p) for p in raw_pages]
        if not pages and record.raw_text:
            pages = [PageContent(page=1, text=record.raw_text)]
    except Exception:
        pages = [PageContent(page=1, text=record.raw_text)]

    if not pages:
        raise HTTPException(status_code=422, detail="Document has no text to analyze.")

    record.status = "analyzing"
    db.commit()

    try:
        result = analyze_document(
            document_id=record.id,
            filename=record.filename,
            pages=pages,
            focus_areas=req.focus_areas,
        )
        record.analysis_json = result.model_dump_json()
        record.analysis_mode = result.analysis_mode
        record.status = "analyzed"
        record.error_message = None
        record.updated_at = utcnow()
        db.commit()
        return result
    except Exception as exc:
        record.status = "error"
        record.error_message = str(exc)
        db.commit()
        raise HTTPException(status_code=500, detail=f"Analysis failed: {exc}") from exc
