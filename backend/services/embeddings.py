from __future__ import annotations

import hashlib
import math
import re
from typing import Any

import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings
from chromadb.utils.embedding_functions import register_embedding_function

from database import CHROMA_DIR
from services.chunker import DocumentChunk

TOKEN_RE = re.compile(r"[a-z0-9]{2,}")

LEGAL_SYNONYMS: dict[str, tuple[str, ...]] = {
    "termination": ("terminate", "cancel", "cancellation", "expiration", "end"),
    "terminate": ("termination", "cancel", "expiration"),
    "liability": ("liable", "damages", "cap", "indemnify", "indemnification"),
    "indemnify": ("indemnification", "liability", "hold", "harmless", "defend"),
    "confidential": ("confidentiality", "nda", "non-disclosure", "proprietary", "secret"),
    "confidentiality": ("confidential", "nda", "proprietary", "disclosure"),
    "payment": ("fee", "fees", "invoice", "billing", "compensation", "price", "salary"),
    "fee": ("fees", "payment", "invoice", "billing", "cost"),
    "renew": ("renewal", "auto-renewal", "automatic", "extend", "extension"),
    "renewal": ("renew", "auto-renewal", "automatic", "term"),
    "intellectual": ("ip", "copyright", "patent", "trademark", "ownership"),
    "ownership": ("ip", "intellectual", "license", "title", "rights"),
    "arbitration": ("dispute", "litigation", "mediation", "jurisdiction", "venue", "court"),
    "governing": ("jurisdiction", "law", "venue", "state"),
    "warranty": ("warranties", "disclaimer", "merchantability", "fitness"),
    "non-compete": ("noncompete", "compete", "restrictive", "solicitation", "non-solicit"),
    "notice": ("notify", "written", "days", "termination"),
}


@register_embedding_function
class LegalHashEmbeddingFunction(EmbeddingFunction[Documents]):
    """Deterministic, zero-dependency 384-d legal-aware feature-hashing embedding."""

    def __init__(self, dim: int = 384) -> None:
        self.dim = dim

    @staticmethod
    def name() -> str:
        return "legalease_hash_v1"

    def get_config(self) -> dict[str, Any]:
        return {"dim": self.dim}

    @staticmethod
    def build_from_config(config: dict[str, Any]) -> "LegalHashEmbeddingFunction":
        return LegalHashEmbeddingFunction(dim=int(config.get("dim", 384)))

    def default_space(self) -> str:
        return "cosine"

    def _embed_one(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        tokens = TOKEN_RE.findall(text.lower())
        if not tokens:
            vec[0] = 1.0
            return vec

        features: list[tuple[str, float]] = []
        for tok in tokens:
            features.append((f"w:{tok}", 1.0))
            for syn in LEGAL_SYNONYMS.get(tok, ()):
                features.append((f"w:{syn}", 0.35))
        for a, b in zip(tokens, tokens[1:]):
            features.append((f"bg:{a}_{b}", 0.7))

        for feat, weight in features:
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            val = int.from_bytes(digest, "little")
            idx = val % self.dim
            sign = 1.0 if ((val >> 16) & 1) == 0 else -1.0
            vec[idx] += sign * weight

        norm = math.sqrt(sum(x * x for x in vec))
        if norm > 0:
            vec = [x / norm for x in vec]
        else:
            vec[0] = 1.0
        return vec

    def __call__(self, input: Documents) -> Embeddings:
        return [self._embed_one(doc or "") for doc in input]


_client = chromadb.PersistentClient(path=str(CHROMA_DIR))
_embedding_fn = LegalHashEmbeddingFunction(dim=384)


def _collection_name(document_id: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9_-]", "", document_id)
    return f"doc_{clean}"[:60]


def chroma_health() -> bool:
    try:
        _client.heartbeat()
        return True
    except Exception:
        return False


def index_document_chunks(document_id: str, chunks: list[DocumentChunk]) -> int:
    name = _collection_name(document_id)
    try:
        _client.delete_collection(name=name)
    except Exception:
        pass

    if not chunks:
        return 0

    collection = _client.get_or_create_collection(
        name=name,
        embedding_function=_embedding_fn,
        metadata={"hnsw:space": "cosine"},
    )

    collection.add(
        ids=[c.chunk_id for c in chunks],
        documents=[c.text for c in chunks],
        metadatas=[
            {
                "document_id": c.document_id,
                "chunk_index": c.chunk_index,
                "page_number": c.page_number,
                "section": c.section,
            }
            for c in chunks
        ],
    )
    return len(chunks)


def delete_document_index(document_id: str) -> None:
    name = _collection_name(document_id)
    try:
        _client.delete_collection(name=name)
    except Exception:
        pass


def query_document_chunks(
    document_id: str,
    query: str,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    name = _collection_name(document_id)
    try:
        collection = _client.get_collection(name=name, embedding_function=_embedding_fn)
    except Exception:
        return []

    total = collection.count()
    if total == 0:
        return []

    fetch_k = min(total, max(top_k * 3, 10))
    results = collection.query(
        query_texts=[query],
        n_results=fetch_k,
        include=["documents", "metadatas", "distances"],
    )

    ids = (results.get("ids") or [[]])[0]
    docs = (results.get("documents") or [[]])[0]
    metas = (results.get("metadatas") or [[]])[0]
    dists = (results.get("distances") or [[]])[0]

    query_tokens = set(TOKEN_RE.findall(query.lower()))
    expanded_query = set(query_tokens)
    for tok in query_tokens:
        expanded_query.update(LEGAL_SYNONYMS.get(tok, ()))

    scored: list[dict[str, Any]] = []
    for cid, text, meta, dist in zip(ids, docs, metas, dists):
        cosine_sim = max(0.0, 1.0 - float(dist))
        doc_tokens = set(TOKEN_RE.findall((text or "").lower()))
        overlap = (
            len(expanded_query & doc_tokens) / max(len(query_tokens), 1)
            if query_tokens
            else 0.0
        )
        combined = round(0.55 * cosine_sim + 0.45 * min(overlap, 1.0), 4)
        scored.append(
            {
                "chunk_id": cid,
                "text": text or "",
                "page_number": int((meta or {}).get("page_number", 1)),
                "section": str((meta or {}).get("section", "General Provisions")),
                "chunk_index": int((meta or {}).get("chunk_index", 0)),
                "score": combined,
            }
        )

    scored.sort(key=lambda item: item["score"], reverse=True)
    return scored[:top_k]
