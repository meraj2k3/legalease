from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import ChatMessageRecord, DocumentRecord, get_db
from models.schemas import ChatHistoryResponse, ChatRequest, ChatResponse, CitationItem
from services.rag_chain import answer_question

router = APIRouter(prefix="/api", tags=["RAG Chat"])


def _to_chat_response(row: ChatMessageRecord) -> ChatResponse:
    citations: list[CitationItem] = []
    try:
        citations = [CitationItem(**c) for c in json.loads(row.citations_json or "[]")]
    except Exception:
        citations = []
    return ChatResponse(
        id=row.id,
        document_id=row.document_id,
        role=row.role,  # type: ignore[arg-type]
        content=row.content,
        citations=citations,
        mode=row.mode,
        created_at=row.created_at,
    )


@router.get("/chat/{doc_id}", response_model=ChatHistoryResponse)
def get_chat_history(doc_id: str, db: Session = Depends(get_db)):
    record = db.query(DocumentRecord).filter(DocumentRecord.id == doc_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Document not found.")

    rows = (
        db.query(ChatMessageRecord)
        .filter(ChatMessageRecord.document_id == doc_id)
        .order_by(ChatMessageRecord.created_at.asc())
        .all()
    )
    return ChatHistoryResponse(
        document_id=doc_id,
        messages=[_to_chat_response(r) for r in rows],
    )


@router.post("/chat/{doc_id}", response_model=ChatResponse)
def chat_with_document(
    doc_id: str,
    payload: ChatRequest,
    db: Session = Depends(get_db),
):
    record = db.query(DocumentRecord).filter(DocumentRecord.id == doc_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Document not found.")

    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    prior_rows = (
        db.query(ChatMessageRecord)
        .filter(ChatMessageRecord.document_id == doc_id)
        .order_by(ChatMessageRecord.created_at.asc())
        .all()
    )
    history = [{"role": r.role, "content": r.content} for r in prior_rows]

    user_msg = ChatMessageRecord(
        id=uuid.uuid4().hex[:16],
        document_id=doc_id,
        role="user",
        content=question,
        citations_json="[]",
        mode="user",
    )
    db.add(user_msg)
    db.commit()

    try:
        answer_text, citations, mode = answer_question(doc_id, question, history=history)

        assistant_msg = ChatMessageRecord(
            id=uuid.uuid4().hex[:16],
            document_id=doc_id,
            role="assistant",
            content=answer_text,
            citations_json=json.dumps([c.model_dump() for c in citations]),
            mode=mode,
        )
        db.add(assistant_msg)
        db.commit()
        db.refresh(assistant_msg)
    except Exception as exc:
        db.rollback()
        db.query(ChatMessageRecord).filter(ChatMessageRecord.id == user_msg.id).delete()
        db.commit()
        raise HTTPException(
            status_code=500,
            detail="Failed to generate an answer for this document.",
        ) from exc

    return _to_chat_response(assistant_msg)


@router.delete("/chat/{doc_id}")
def clear_chat_history(doc_id: str, db: Session = Depends(get_db)):
    record = db.query(DocumentRecord).filter(DocumentRecord.id == doc_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Document not found.")

    db.query(ChatMessageRecord).filter(ChatMessageRecord.document_id == doc_id).delete()
    db.commit()
    return {"cleared": True, "document_id": doc_id}
