from __future__ import annotations

import re
from typing import Any

from models.schemas import CitationItem
from services.config import ai_state
from services.embeddings import query_document_chunks


def _build_citations(chunks: list[dict[str, Any]]) -> list[CitationItem]:
    citations: list[CitationItem] = []
    for c in chunks:
        excerpt = re.sub(r"\s+", " ", c["text"]).strip()
        if len(excerpt) > 260:
            excerpt = excerpt[:257] + "..."
        citations.append(
            CitationItem(
                chunk_id=c["chunk_id"],
                page_number=c["page_number"],
                section=c["section"],
                excerpt=excerpt,
                score=c["score"],
            )
        )
    return citations


def _format_context(chunks: list[dict[str, Any]]) -> str:
    blocks: list[str] = []
    for idx, c in enumerate(chunks, start=1):
        blocks.append(
            f"[Source {idx} | Page {c['page_number']} | {c['section']}]\n{c['text']}"
        )
    return "\n\n---\n\n".join(blocks)


def _answer_with_gemini(question: str, context: str, history: list[dict[str, str]]) -> str:
    import httpx

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{ai_state.gemini_model}:generateContent"
    )
    contents: list[dict[str, Any]] = []
    for msg in history[-6:]:
        role = "model" if msg["role"] == "assistant" else "user"
        contents.append({"role": role, "parts": [{"text": msg["content"]}]})
    contents.append(
        {
            "role": "user",
            "parts": [{"text": f"Document Excerpts:\n{context}\n\nQuestion: {question}"}],
        }
    )

    payload = {
        "systemInstruction": {
            "parts": [
                {
                    "text": (
                        "You are LegalEase AI, a precise legal document assistant. Answer the user's question "
                        "using ONLY the provided document excerpts. Cite page numbers like [Page 2] inline. "
                        "If the document does not state the answer, clearly say so. Provide practical, plain-English clarity."
                    )
                }
            ]
        },
        "contents": contents,
        "generationConfig": {"temperature": 0.15},
    }
    with httpx.Client(timeout=45.0) as client:
        resp = client.post(url, params={"key": ai_state.gemini_api_key}, json=payload)
        resp.raise_for_status()
        body = resp.json()

    candidates = body.get("candidates") or []
    parts = ((candidates[0].get("content") or {}).get("parts") or []) if candidates else []
    return "\n".join(p.get("text", "") for p in parts if p.get("text")).strip()


def _answer_with_openai(question: str, context: str, history: list[dict[str, str]]) -> str:
    from openai import OpenAI

    client = OpenAI(api_key=ai_state.openai_api_key)
    messages: list[dict[str, str]] = [
        {
            "role": "system",
            "content": (
                "You are LegalEase AI, a precise legal document assistant. Answer the user's question "
                "using ONLY the provided document excerpts. Cite page numbers like [Page 2] inline. "
                "If the document does not state the answer, clearly say so. Provide practical, plain-English clarity "
                "with a concise disclaimer when appropriate."
            ),
        }
    ]
    for msg in history[-6:]:
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append(
        {
            "role": "user",
            "content": f"Document Excerpts:\n{context}\n\nQuestion: {question}",
        }
    )

    resp = client.chat.completions.create(
        model=ai_state.openai_model,
        temperature=0.15,
        messages=messages,  # type: ignore[arg-type]
    )
    return (resp.choices[0].message.content or "").strip()


def _answer_with_anthropic(question: str, context: str, history: list[dict[str, str]]) -> str:
    import anthropic

    client = anthropic.Anthropic(api_key=ai_state.anthropic_api_key)
    msgs: list[dict[str, str]] = []
    for msg in history[-6:]:
        msgs.append({"role": msg["role"], "content": msg["content"]})
    msgs.append(
        {
            "role": "user",
            "content": f"Document Excerpts:\n{context}\n\nQuestion: {question}",
        }
    )
    resp = client.messages.create(
        model=ai_state.anthropic_model,
        max_tokens=1500,
        temperature=0.15,
        system=(
            "You are LegalEase AI, a precise legal document assistant. Answer strictly from the provided "
            "document excerpts and cite [Page X] inline. If something is missing from the excerpts, state that clearly."
        ),
        messages=msgs,  # type: ignore[arg-type]
    )
    parts = [b.text for b in resp.content if getattr(b, "type", "") == "text"]
    return "\n".join(parts).strip()


def _answer_locally(question: str, chunks: list[dict[str, Any]]) -> str:
    if not chunks:
        return (
            "I could not find relevant indexed sections in this document for your question. "
            "Try rephrasing with specific legal terms (e.g., termination, liability, payment, confidentiality, governing law)."
        )

    q_words = set(re.findall(r"[a-z0-9]{3,}", question.lower()))
    bullets: list[str] = []
    for chunk in chunks[:3]:
        sentences = re.split(r"(?<=[.!?])\s+|\n+", chunk["text"])
        ranked: list[tuple[int, str]] = []
        for s in sentences:
            s_clean = s.strip()
            if len(s_clean) < 25:
                continue
            s_words = set(re.findall(r"[a-z0-9]{3,}", s_clean.lower()))
            overlap = len(q_words & s_words)
            ranked.append((overlap, s_clean))
        ranked.sort(key=lambda x: x[0], reverse=True)
        best = ranked[0][1] if ranked else chunk["text"][:260]
        bullets.append(f"- **Page {chunk['page_number']} ({chunk['section']}):** {best}")

    return (
        "Based on the most relevant sections retrieved from the document:\n\n"
        + "\n".join(bullets)
        + "\n\n*Running in Local Retrieval Mode. Connect an OpenAI or Anthropic key in Settings for conversational legal synthesis.*"
    )


def answer_question(
    document_id: str,
    question: str,
    history: list[dict[str, str]] | None = None,
    top_k: int = 4,
) -> tuple[str, list[CitationItem], str]:
    chunks = query_document_chunks(document_id, question, top_k=top_k)
    citations = _build_citations(chunks)
    context = _format_context(chunks)
    hist = history or []

    provider = ai_state.active_provider()
    if provider == "gemini" and chunks:
        try:
            answer = _answer_with_gemini(question, context, hist)
            return answer, citations, "ai"
        except Exception:
            pass
    elif provider == "openai" and chunks:
        try:
            answer = _answer_with_openai(question, context, hist)
            return answer, citations, "ai"
        except Exception:
            pass
    elif provider == "anthropic" and chunks:
        try:
            answer = _answer_with_anthropic(question, context, hist)
            return answer, citations, "ai"
        except Exception:
            pass

    return _answer_locally(question, chunks), citations, "local"
