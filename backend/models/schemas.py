from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

RiskLevel = Literal["low", "medium", "high", "critical"]


class PageContent(BaseModel):
    page: int
    text: str


class KeyParty(BaseModel):
    name: str
    role: str


class KeyDateOrTerm(BaseModel):
    label: str
    value: str
    context: Optional[str] = None


class ObligationItem(BaseModel):
    party: str
    obligation: str
    deadline_or_trigger: str = "Ongoing"
    category: str = "General"


class ClauseItem(BaseModel):
    id: str
    title: str
    category: str
    risk_level: RiskLevel
    summary: str
    plain_english: str
    original_excerpt: str
    page_number: int = 1
    recommendation: str
    negotiation_tip: Optional[str] = None


class RiskFlag(BaseModel):
    id: str
    title: str
    severity: RiskLevel
    clause_ref: str
    description: str
    mitigation: str


class AnalysisResult(BaseModel):
    document_id: str
    document_type: str
    title: str
    executive_summary: str
    overall_risk_score: int = Field(ge=0, le=100)
    overall_risk_level: RiskLevel
    parties: list[KeyParty] = Field(default_factory=list)
    effective_date: str = "Not specified"
    expiration_or_term: str = "Not specified"
    governing_law: str = "Not specified"
    key_dates_and_terms: list[KeyDateOrTerm] = Field(default_factory=list)
    obligations: list[ObligationItem] = Field(default_factory=list)
    clauses: list[ClauseItem] = Field(default_factory=list)
    risk_flags: list[RiskFlag] = Field(default_factory=list)
    missing_protections: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    analysis_mode: str = "local"
    model_used: str = "LegalEase Local Engine"
    analyzed_at: datetime


class DocumentSummaryItem(BaseModel):
    id: str
    filename: str
    file_type: str
    file_size: int
    page_count: int
    word_count: int
    char_count: int
    status: str
    analysis_mode: Optional[str] = None
    overall_risk_score: Optional[int] = None
    overall_risk_level: Optional[RiskLevel] = None
    document_type: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class DocumentDetailResponse(DocumentSummaryItem):
    pages: list[PageContent] = Field(default_factory=list)
    raw_text: str = ""
    analysis: Optional[AnalysisResult] = None
    error_message: Optional[str] = None


class UploadResponse(BaseModel):
    document: DocumentSummaryItem
    chunks_indexed: int
    message: str


class AnalyzeRequest(BaseModel):
    force_reanalyze: bool = False
    focus_areas: list[str] = Field(default_factory=list)


class CitationItem(BaseModel):
    chunk_id: str
    page_number: int
    section: str
    excerpt: str
    score: float = 0.0


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    id: str
    document_id: str
    role: Literal["user", "assistant"]
    content: str
    citations: list[CitationItem] = Field(default_factory=list)
    mode: str = "local"
    created_at: datetime


class ChatHistoryResponse(BaseModel):
    document_id: str
    messages: list[ChatResponse] = Field(default_factory=list)


class SettingsStatusResponse(BaseModel):
    ai_configured: bool
    provider: str
    model: str
    chroma_ready: bool
    has_gemini_key: bool = False
    has_openai_key: bool = False
    has_anthropic_key: bool = False


class SettingsUpdateRequest(BaseModel):
    provider: Literal["auto", "gemini", "openai", "anthropic", "local"] = "auto"
    api_key: Optional[str] = None
    model: Optional[str] = None


class SampleDocumentRequest(BaseModel):
    template: Literal["saas_msa", "mutual_nda", "employment"] = "saas_msa"
