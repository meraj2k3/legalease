from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any

from models.schemas import (
    AnalysisResult,
    ClauseItem,
    KeyDateOrTerm,
    KeyParty,
    ObligationItem,
    PageContent,
    RiskFlag,
    RiskLevel,
)
from services.config import ai_state

SYSTEM_PROMPT = """You are LegalEase AI, an expert corporate and commercial legal analyst.
Analyze the provided legal document accurately and conservatively.
Return ONLY valid JSON matching this exact structure:
{
  "document_type": "string (e.g., Mutual Non-Disclosure Agreement, Master Services Agreement, Employment Agreement, SaaS Subscription Agreement, Commercial Lease)",
  "title": "string (concise document title)",
  "executive_summary": "string (3-4 crisp sentences summarizing purpose, key commercial terms, and main risk posture)",
  "overall_risk_score": 0-100 integer (higher = riskier),
  "overall_risk_level": "low" | "medium" | "high" | "critical",
  "parties": [{"name": "string", "role": "string"}],
  "effective_date": "string",
  "expiration_or_term": "string",
  "governing_law": "string",
  "key_dates_and_terms": [{"label": "string", "value": "string", "context": "string"}],
  "obligations": [{"party": "string", "obligation": "string", "deadline_or_trigger": "string", "category": "string"}],
  "clauses": [
    {
      "id": "clause-1",
      "title": "string",
      "category": "string",
      "risk_level": "low" | "medium" | "high" | "critical",
      "summary": "string",
      "plain_english": "string",
      "original_excerpt": "exact quote from document (<= 350 chars)",
      "page_number": 1,
      "recommendation": "string",
      "negotiation_tip": "string"
    }
  ],
  "risk_flags": [
    {
      "id": "risk-1",
      "title": "string",
      "severity": "low" | "medium" | "high" | "critical",
      "clause_ref": "string",
      "description": "string",
      "mitigation": "string"
    }
  ],
  "missing_protections": ["string"],
  "recommendations": ["string"]
}
Be thorough, cite actual terms from the document, and never invent quotes."""


def _score_to_level(score: int) -> RiskLevel:
    if score >= 75:
        return "critical"
    if score >= 50:
        return "high"
    if score >= 25:
        return "medium"
    return "low"


def _extract_json_block(raw: str) -> dict[str, Any]:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)


def _format_pages_for_prompt(pages: list[PageContent], max_chars: int = 38000) -> str:
    parts: list[str] = []
    total = 0
    for p in pages:
        block = f"[PAGE {p.page}]\n{p.text}\n"
        if total + len(block) > max_chars:
            remaining = max_chars - total
            if remaining > 300:
                parts.append(block[:remaining] + "\n...[truncated for context limit]")
            break
        parts.append(block)
        total += len(block)
    return "\n".join(parts)


def _build_result_from_dict(
    document_id: str,
    data: dict[str, Any],
    mode: str,
    model_used: str,
) -> AnalysisResult:
    score = int(max(0, min(100, int(data.get("overall_risk_score", 35)))))
    raw_level = str(data.get("overall_risk_level", "")).lower()
    level: RiskLevel = raw_level if raw_level in {"low", "medium", "high", "critical"} else _score_to_level(score)

    clauses: list[ClauseItem] = []
    for idx, item in enumerate(data.get("clauses") or [], start=1):
        r_lvl = str(item.get("risk_level", "medium")).lower()
        if r_lvl not in {"low", "medium", "high", "critical"}:
            r_lvl = "medium"
        clauses.append(
            ClauseItem(
                id=str(item.get("id") or f"clause-{idx}"),
                title=str(item.get("title") or f"Clause {idx}"),
                category=str(item.get("category") or "General"),
                risk_level=r_lvl,  # type: ignore[arg-type]
                summary=str(item.get("summary") or ""),
                plain_english=str(item.get("plain_english") or item.get("summary") or ""),
                original_excerpt=str(item.get("original_excerpt") or "")[:450],
                page_number=max(1, int(item.get("page_number") or 1)),
                recommendation=str(item.get("recommendation") or "Review with legal counsel."),
                negotiation_tip=item.get("negotiation_tip"),
            )
        )

    risk_flags: list[RiskFlag] = []
    for idx, rf in enumerate(data.get("risk_flags") or [], start=1):
        sev = str(rf.get("severity", "medium")).lower()
        if sev not in {"low", "medium", "high", "critical"}:
            sev = "medium"
        risk_flags.append(
            RiskFlag(
                id=str(rf.get("id") or f"risk-{idx}"),
                title=str(rf.get("title") or f"Risk Flag {idx}"),
                severity=sev,  # type: ignore[arg-type]
                clause_ref=str(rf.get("clause_ref") or "General"),
                description=str(rf.get("description") or ""),
                mitigation=str(rf.get("mitigation") or ""),
            )
        )

    parties = [
        KeyParty(name=str(p.get("name", "Unknown Party")), role=str(p.get("role", "Party")))
        for p in (data.get("parties") or [])
        if p.get("name")
    ]
    key_terms = [
        KeyDateOrTerm(
            label=str(t.get("label", "Term")),
            value=str(t.get("value", "")),
            context=t.get("context"),
        )
        for t in (data.get("key_dates_and_terms") or [])
        if t.get("label")
    ]
    obligations = [
        ObligationItem(
            party=str(o.get("party", "Party")),
            obligation=str(o.get("obligation", "")),
            deadline_or_trigger=str(o.get("deadline_or_trigger", "Ongoing")),
            category=str(o.get("category", "General")),
        )
        for o in (data.get("obligations") or [])
        if o.get("obligation")
    ]

    return AnalysisResult(
        document_id=document_id,
        document_type=str(data.get("document_type") or "Legal Agreement"),
        title=str(data.get("title") or "Legal Document Analysis"),
        executive_summary=str(data.get("executive_summary") or ""),
        overall_risk_score=score,
        overall_risk_level=level,
        parties=parties,
        effective_date=str(data.get("effective_date") or "Not specified"),
        expiration_or_term=str(data.get("expiration_or_term") or "Not specified"),
        governing_law=str(data.get("governing_law") or "Not specified"),
        key_dates_and_terms=key_terms,
        obligations=obligations,
        clauses=clauses,
        risk_flags=risk_flags,
        missing_protections=[str(x) for x in (data.get("missing_protections") or [])],
        recommendations=[str(x) for x in (data.get("recommendations") or [])],
        analysis_mode=mode,
        model_used=model_used,
        analyzed_at=datetime.now(timezone.utc),
    )


def _analyze_with_gemini(
    document_id: str,
    filename: str,
    pages: list[PageContent],
    focus_areas: list[str],
) -> AnalysisResult:
    import httpx

    doc_text = _format_pages_for_prompt(pages)
    focus_note = f"\nPay special attention to: {', '.join(focus_areas)}." if focus_areas else ""
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{ai_state.gemini_model}:generateContent"
    )
    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": f"Filename: {filename}{focus_note}\n\nDocument Content:\n{doc_text}"
                    }
                ],
            }
        ],
        "generationConfig": {
            "temperature": 0.1,
            "responseMimeType": "application/json",
        },
    }
    with httpx.Client(timeout=60.0) as client:
        resp = client.post(url, params={"key": ai_state.gemini_api_key}, json=payload)
        resp.raise_for_status()
        body = resp.json()

    candidates = body.get("candidates") or []
    parts = ((candidates[0].get("content") or {}).get("parts") or []) if candidates else []
    raw_text = "\n".join(p.get("text", "") for p in parts if p.get("text"))
    parsed = _extract_json_block(raw_text or "{}")
    return _build_result_from_dict(document_id, parsed, "ai", f"Gemini ({ai_state.gemini_model})")


def _analyze_with_openai(
    document_id: str,
    filename: str,
    pages: list[PageContent],
    focus_areas: list[str],
) -> AnalysisResult:
    from openai import OpenAI

    client = OpenAI(api_key=ai_state.openai_api_key)
    doc_text = _format_pages_for_prompt(pages)
    focus_note = f"\nPay special attention to: {', '.join(focus_areas)}." if focus_areas else ""
    response = client.chat.completions.create(
        model=ai_state.openai_model,
        temperature=0.1,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Filename: {filename}{focus_note}\n\nDocument Content:\n{doc_text}",
            },
        ],
    )
    content = response.choices[0].message.content or "{}"
    parsed = _extract_json_block(content)
    return _build_result_from_dict(document_id, parsed, "ai", f"OpenAI ({ai_state.openai_model})")


def _analyze_with_anthropic(
    document_id: str,
    filename: str,
    pages: list[PageContent],
    focus_areas: list[str],
) -> AnalysisResult:
    import anthropic

    client = anthropic.Anthropic(api_key=ai_state.anthropic_api_key)
    doc_text = _format_pages_for_prompt(pages)
    focus_note = f"\nPay special attention to: {', '.join(focus_areas)}." if focus_areas else ""
    response = client.messages.create(
        model=ai_state.anthropic_model,
        max_tokens=4096,
        temperature=0.1,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"Filename: {filename}{focus_note}\n\nDocument Content:\n{doc_text}",
            }
        ],
    )
    text_parts = [block.text for block in response.content if getattr(block, "type", "") == "text"]
    parsed = _extract_json_block("\n".join(text_parts))
    return _build_result_from_dict(document_id, parsed, "ai", f"Anthropic ({ai_state.anthropic_model})")


# --- Deterministic Local Legal Engine (works cleanly with zero API keys) ---

CLAUSE_RULES: list[dict[str, Any]] = [
    {
        "title": "Limitation of Liability",
        "category": "Liability & Risk Allocation",
        "keywords": ["limitation of liability", "aggregate liability", "consequential damages", "indirect damages", "liable"],
        "high_risk_terms": ["unlimited", "uncapped", "no limit", "without limitation", "shall not be capped"],
        "medium_risk_terms": ["sole discretion", "gross negligence", "all damages"],
        "plain_english_base": "Defines the maximum financial exposure each party faces if a breach or claim occurs.",
        "good_tip": "Seek a mutual liability cap tied to 12 months of fees paid, with narrow carve-outs only for IP indemnity and confidentiality breach.",
    },
    {
        "title": "Indemnification & Hold Harmless",
        "category": "Indemnity",
        "keywords": ["indemnify", "indemnification", "hold harmless", "defend"],
        "high_risk_terms": ["any and all claims", "unilateral", "solely indemnify", "without cap", "third-party claims arising from any"],
        "medium_risk_terms": ["attorneys' fees", "indemnify"],
        "plain_english_base": "Requires one or both parties to cover legal costs and damages from specified third-party claims.",
        "good_tip": "Ensure indemnification is mutual, limited to third-party IP/bodily injury claims, and subject to prompt notice and defense control.",
    },
    {
        "title": "Term & Automatic Renewal",
        "category": "Term & Renewal",
        "keywords": ["auto-renew", "automatic renewal", "automatically renew", "initial term", "renewal term"],
        "high_risk_terms": ["automatically renew", "auto-renew", "90 days prior", "60 days prior", "120 days"],
        "medium_risk_terms": ["renewal", "initial term", "30 days"],
        "plain_english_base": "Sets how long the agreement lasts and whether it renews automatically unless cancelled in advance.",
        "good_tip": "Shorten advance non-renewal notice to 30 days and request written reminder notice before renewal locks in.",
    },
    {
        "title": "Termination & Exit Rights",
        "category": "Termination",
        "keywords": ["terminate", "termination", "for convenience", "for cause", "material breach", "cure period"],
        "high_risk_terms": ["without cause", "at any time without notice", "immediately without cure", "no refund"],
        "medium_risk_terms": ["terminate for convenience", "cure period"],
        "plain_english_base": "Specifies when and how either party can end the contract and whether refunds or cure windows apply.",
        "good_tip": "Include at least a 30-day written cure period for breach and pro-rata fee refunds if terminated by the vendor without cause.",
    },
    {
        "title": "Confidentiality & Non-Disclosure",
        "category": "Confidentiality",
        "keywords": ["confidential information", "non-disclosure", "proprietary", "trade secret", "disclosing party"],
        "high_risk_terms": ["perpetual", "in perpetuity", "oral without confirmation", "no exceptions"],
        "medium_risk_terms": ["confidential", "five (5) years", "three (3) years"],
        "plain_english_base": "Restricts how sensitive business, technical, and financial information may be used or shared.",
        "good_tip": "Verify standard carve-outs exist (public domain, prior knowledge, independent development, compelled legal disclosure).",
    },
    {
        "title": "Intellectual Property & Ownership",
        "category": "Intellectual Property",
        "keywords": ["intellectual property", "work made for hire", "assigns all right", "proprietary rights", "ownership", "background ip"],
        "high_risk_terms": ["irrevocably assigns all", "work made for hire", "worldwide perpetual", "all inventions"],
        "medium_risk_terms": ["license", "derivative works", "intellectual property"],
        "plain_english_base": "Determines who owns existing IP, newly created deliverables, and usage rights after termination.",
        "good_tip": "Carve out pre-existing/background IP and generic tools so only paid custom deliverables transfer.",
    },
    {
        "title": "Payment Terms, Fees & Late Penalties",
        "category": "Financial Terms",
        "keywords": ["payment", "invoice", "net 30", "net 15", "late fee", "interest", "fees", "compensation"],
        "high_risk_terms": ["1.5% per month", "2% per month", "18% per annum", "immediate acceleration", "non-refundable"],
        "medium_risk_terms": ["invoice", "late", "suspend services", "price increase"],
        "plain_english_base": "Covers fee amounts, invoicing cadence, payment deadlines, late-payment interest, and suspension rights.",
        "good_tip": "Align payment terms to Net 30/45, cap annual fee increases (e.g., CPI or 5%), and add a dispute holdback right for contested invoices.",
    },
    {
        "title": "Restrictive Covenants (Non-Compete / Non-Solicit)",
        "category": "Restrictive Covenants",
        "keywords": ["non-compete", "noncompete", "non-solicit", "non-solicitation", "shall not compete", "solicit employees"],
        "high_risk_terms": ["non-compete", "worldwide", "24 months", "two (2) years", "liquidated damages"],
        "medium_risk_terms": ["non-solicit", "12 months", "twelve (12) months"],
        "plain_english_base": "Limits working with competitors or hiring/soliciting customers and staff during and after the contract.",
        "good_tip": "Check enforceability in the governing state and narrow scope, geography, and duration (ideally <= 12 months, mutual non-solicit only).",
    },
    {
        "title": "Dispute Resolution, Arbitration & Governing Law",
        "category": "Disputes & Jurisdiction",
        "keywords": ["governing law", "arbitration", "jurisdiction", "venue", "jury trial", "class action"],
        "high_risk_terms": ["waives jury trial", "mandatory binding arbitration", "class action waiver", "prevailing party attorneys"],
        "medium_risk_terms": ["governing law", "exclusive jurisdiction", "arbitration"],
        "plain_english_base": "Decides which jurisdiction's laws govern the contract and whether disputes go to court or private arbitration.",
        "good_tip": "Confirm the venue is geographically practical and check whether fee-shifting ('loser pays') creates asymmetric litigation risk.",
    },
    {
        "title": "Data Privacy & Security",
        "category": "Privacy & Compliance",
        "keywords": ["personal data", "gdpr", "ccpa", "data breach", "security", "dpa", "subprocessor"],
        "high_risk_terms": ["no liability for data", "72 hours", "breach notification", "without consent"],
        "medium_risk_terms": ["personal data", "security", "subprocessor"],
        "plain_english_base": "Sets obligations for safeguarding personal data, breach reporting timelines, and subprocessor oversight.",
        "good_tip": "Ensure explicit breach notification SLAs (e.g., within 48-72 hours) and a signed Data Processing Addendum if personal data is processed.",
    },
]


def _detect_document_type(text: str, filename: str) -> str:
    header = f"{filename} {text[:600]}".lower()
    body = text[:3000].lower()

    for scope in (header, body):
        if "non-disclosure" in scope or re.search(r"\bnda\b", scope) or "confidentiality agreement" in scope:
            return "Non-Disclosure Agreement (NDA)"
        if "master services agreement" in scope or "master saas" in scope or re.search(r"\bmsa\b", scope):
            return "Master Services Agreement (MSA)"
        if "employment agreement" in scope or "offer letter" in scope or "executive employment" in scope:
            return "Employment Agreement"
        if re.search(r"\bsaas\b", scope) or "subscription agreement" in scope or "software license" in scope:
            return "SaaS / Software License Agreement"
        if "lease agreement" in scope or "landlord" in scope or "tenant" in scope:
            return "Commercial / Residential Lease"
        if "terms of service" in scope or "terms of use" in scope:
            return "Terms of Service"
        if "purchase agreement" in scope or "vendor agreement" in scope or "supply agreement" in scope:
            return "Vendor / Purchase Agreement"

    return "Commercial Legal Agreement"


def _find_snippet(pages: list[PageContent], keywords: list[str]) -> tuple[int, str]:
    for p in pages:
        sentences = re.split(r"(?<=[.!?])\s+|\n+", p.text)
        for idx, sent in enumerate(sentences):
            lower = sent.lower()
            if any(kw in lower for kw in keywords):
                window = " ".join(sentences[idx : idx + 2]).strip()
                if len(window) >= 35:
                    return p.page, window[:380]
                return p.page, p.text[:380]
    return 1, pages[0].text[:300] if pages else ""


def _extract_parties(text: str) -> list[KeyParty]:
    parties: list[KeyParty] = []
    patterns = [
        r'(?:between|and)\s+([A-Z][A-Za-z0-9,&.\'\-\s]{2,60}?(?:Inc\.|LLC|Ltd\.|Corp\.|Corporation|LLP|LP|Company))(?:,\s+a\s+[A-Za-z\s]{3,35}?)?\s*\(["\']?([A-Za-z\s]{2,25})["\']?\)',
    ]
    seen: set[str] = set()
    for pat in patterns:
        for match in re.finditer(pat, text[:4000]):
            name = re.sub(r"\s+", " ", match.group(1)).strip(" ,.")
            role = re.sub(r"\s+", " ", match.group(2)).strip(" ,.")
            if name and name not in seen and len(name) < 70:
                seen.add(name)
                parties.append(KeyParty(name=name, role=role or "Contracting Party"))

    if not parties:
        corp_matches = re.findall(
            r"\b([A-Z][A-Za-z0-9&'\-]+(?:\s+[A-Z][A-Za-z0-9&'\-]+){0,4}\s+(?:Inc\.|LLC|Ltd\.|Corp\.|LLP|GmbH))\b",
            text[:5000],
        )
        for name in corp_matches[:4]:
            clean = name.strip()
            if clean not in seen:
                seen.add(clean)
                parties.append(KeyParty(name=clean, role="Named Entity"))

    return parties[:6]


def _extract_regex_field(text: str, patterns: list[str], default: str = "Not specified") -> str:
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            val = re.sub(r"\s+", " ", m.group(1)).strip(" .;,")
            if 2 <= len(val) <= 90:
                return val
    return default


def _analyze_locally(
    document_id: str,
    filename: str,
    pages: list[PageContent],
) -> AnalysisResult:
    full_text = "\n\n".join(p.text for p in pages)
    lower_text = full_text.lower()

    doc_type = _detect_document_type(full_text, filename)
    first_lines = [ln.strip() for ln in full_text.splitlines() if 5 <= len(ln.strip()) <= 95]
    title = first_lines[0].title() if first_lines else filename.rsplit(".", 1)[0].replace("_", " ").title()

    parties = _extract_parties(full_text)
    effective_date = _extract_regex_field(
        full_text,
        [
            r"effective\s+(?:as\s+of\s+)?([A-Z][a-z]+\s+\d{1,2},?\s+\d{4}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
            r"dated\s+(?:as\s+of\s+)?([A-Z][a-z]+\s+\d{1,2},?\s+\d{4})",
        ],
    )
    term_val = _extract_regex_field(
        full_text,
        [
            r"initial\s+term\s+of\s+([a-z0-9()\s]{3,35}(?:years?|months?|days?))",
            r"term\s+of\s+this\s+agreement\s+shall\s+be\s+([^.\n]{5,60})",
        ],
    )
    governing_law = _extract_regex_field(
        full_text,
        [
            r"governed\s+by\s+(?:and\s+construed\s+in\s+accordance\s+with\s+)?(?:the\s+laws\s+of\s+(?:the\s+)?)?([A-Z][A-Za-z\s]{2,40}?)(?:\s*,|\s*without|\.)",
            r"laws\s+of\s+the\s+State\s+of\s+([A-Z][A-Za-z\s]{2,30})",
        ],
    )

    clauses: list[ClauseItem] = []
    risk_flags: list[RiskFlag] = []
    risk_points = 18  # baseline commercial contract risk

    for rule in CLAUSE_RULES:
        if not any(kw in lower_text for kw in rule["keywords"]):
            continue

        page_num, excerpt = _find_snippet(pages, rule["keywords"])
        excerpt_lower = excerpt.lower()

        matched_high = [t for t in rule["high_risk_terms"] if t in lower_text or t in excerpt_lower]
        matched_med = [t for t in rule["medium_risk_terms"] if t in lower_text or t in excerpt_lower]

        if matched_high:
            r_level: RiskLevel = "high"
            risk_points += 13
            summary = f"Detected elevated risk triggers ({', '.join(matched_high[:2])}) within {rule['title'].lower()} provisions."
        elif matched_med:
            r_level = "medium"
            risk_points += 6
            summary = f"Standard {rule['title'].lower()} language present with negotiable parameters ({', '.join(matched_med[:2])})."
        else:
            r_level = "low"
            risk_points += 2
            summary = f"{rule['title']} terms appear balanced based on detected language."

        cid = f"clause-{len(clauses) + 1}"
        clauses.append(
            ClauseItem(
                id=cid,
                title=rule["title"],
                category=rule["category"],
                risk_level=r_level,
                summary=summary,
                plain_english=rule["plain_english_base"],
                original_excerpt=excerpt,
                page_number=page_num,
                recommendation=rule["good_tip"],
                negotiation_tip=rule["good_tip"],
            )
        )

        if r_level in {"high", "critical"}:
            risk_flags.append(
                RiskFlag(
                    id=f"risk-{len(risk_flags) + 1}",
                    title=f"Elevated {rule['title']} Exposure",
                    severity=r_level,
                    clause_ref=f"{rule['title']} (Page {page_num})",
                    description=f"Flagged terms: {', '.join(matched_high[:3])}. Review exposure before signing.",
                    mitigation=rule["good_tip"],
                )
            )

    # Check additional cross-cutting risk signals
    if "liability" in lower_text and "cap" not in lower_text and "exceed" not in lower_text:
        risk_points += 12
        risk_flags.append(
            RiskFlag(
                id=f"risk-{len(risk_flags) + 1}",
                title="Potential Uncapped Liability Exposure",
                severity="critical",
                clause_ref="Liability Section",
                description="Liability language appears without an explicit monetary cap or fee-multiplier ceiling.",
                mitigation="Add an explicit aggregate liability cap (typically 12 months of fees paid/payable).",
            )
        )

    if ("auto-renew" in lower_text or "automatically renew" in lower_text) and "written notice" in lower_text:
        risk_flags.append(
            RiskFlag(
                id=f"risk-{len(risk_flags) + 1}",
                title="Automatic Renewal Deadlines",
                severity="medium",
                clause_ref="Term & Renewal",
                description="Contract includes automatic renewal requiring proactive advance cancellation notice.",
                mitigation="Calendar the opt-out deadline or negotiate email reminder notice 45 days prior to renewal.",
            )
        )

    # Key dates and terms extraction
    key_terms: list[KeyDateOrTerm] = []
    if effective_date != "Not specified":
        key_terms.append(KeyDateOrTerm(label="Effective Date", value=effective_date, context="Agreement commencement"))
    if term_val != "Not specified":
        key_terms.append(KeyDateOrTerm(label="Initial Term", value=term_val, context="Base contract duration"))
    if governing_law != "Not specified":
        key_terms.append(KeyDateOrTerm(label="Governing Law", value=governing_law, context="Controlling jurisdiction"))

    fee_matches = re.findall(r"\$[0-9][0-9,]*(?:\.[0-9]{2})?(?:\s*(?:per\s+(?:month|year|annum|hour)|annually|monthly))?", full_text)
    if fee_matches:
        key_terms.append(
            KeyDateOrTerm(
                label="Monetary Amounts Referenced",
                value=", ".join(dict.fromkeys(fee_matches[:4])),
                context="Fees, caps, or compensation figures detected",
            )
        )

    notice_matches = re.findall(r"\b(\d{1,3})\s*(?:\(\d+\)\s*)?(?:calendar\s+|business\s+)?days(?:'|\s+)?\s*(?:prior\s+)?(?:written\s+)?notice", full_text, re.IGNORECASE)
    if notice_matches:
        key_terms.append(
            KeyDateOrTerm(
                label="Notice Window(s)",
                value=", ".join(f"{d} days" for d in dict.fromkeys(notice_matches[:3])),
                context="Termination, cure, or renewal notice periods",
            )
        )

    # Obligations extraction
    obligations: list[ObligationItem] = []
    for line in re.split(r"(?<=[.!?])\s+", full_text):
        clean_line = re.sub(r"\s+", " ", line).strip()
        if 35 <= len(clean_line) <= 240 and re.search(r"\b(shall|must|agrees to|is obligated to)\b", clean_line, re.IGNORECASE):
            party_guess = "Contracting Party"
            lower_l = clean_line.lower()
            if "provider" in lower_l or "vendor" in lower_l or "company" in lower_l:
                party_guess = "Provider / Company"
            elif "client" in lower_l or "customer" in lower_l:
                party_guess = "Customer / Client"
            elif "receiving party" in lower_l:
                party_guess = "Receiving Party"
            elif "employee" in lower_l:
                party_guess = "Employee"
            obligations.append(
                ObligationItem(
                    party=party_guess,
                    obligation=clean_line,
                    deadline_or_trigger="Per Agreement Terms",
                    category="Contractual Duty",
                )
            )
            if len(obligations) >= 6:
                break

    # Missing standard protections
    missing: list[str] = []
    if "limitation of liability" not in lower_text and "aggregate liability" not in lower_text:
        missing.append("No explicit Limitation of Liability cap clause detected.")
    if "force majeure" not in lower_text:
        missing.append("No Force Majeure clause detected covering extraordinary uncontrollable events.")
    if "cure" not in lower_text and "terminate" in lower_text:
        missing.append("No explicit breach Cure Period detected before termination takes effect.")
    if "confidential" not in lower_text:
        missing.append("No standalone Confidentiality / Non-Disclosure obligations detected.")
    if "severability" not in lower_text:
        missing.append("No Severability boilerplate clause detected.")

    overall_score = max(12, min(94, risk_points))
    overall_level = _score_to_level(overall_score)

    high_count = sum(1 for r in risk_flags if r.severity in {"high", "critical"})
    summary = (
        f"This {doc_type} contains {len(clauses)} major legal clause categories across {len(pages)} page(s), "
        f"with an overall risk score of {overall_score}/100 ({overall_level.upper()}). "
        f"{high_count} high/critical risk flag(s) and {len(missing)} potentially missing standard protection(s) were identified. "
        "Review flagged clauses below and configure a supported AI provider in Settings for deeper LLM-backed analysis."
    )

    recommendations = [rf.mitigation for rf in risk_flags[:4]]
    if missing:
        recommendations.append(f"Consider adding standard protections: {missing[0]}")
    if not recommendations:
        recommendations.append("Confirm commercial dates, fee schedules, and notice recipients before execution.")

    return AnalysisResult(
        document_id=document_id,
        document_type=doc_type,
        title=title,
        executive_summary=summary,
        overall_risk_score=overall_score,
        overall_risk_level=overall_level,
        parties=parties,
        effective_date=effective_date,
        expiration_or_term=term_val,
        governing_law=governing_law,
        key_dates_and_terms=key_terms,
        obligations=obligations,
        clauses=clauses,
        risk_flags=risk_flags,
        missing_protections=missing,
        recommendations=recommendations,
        analysis_mode="local",
        model_used="LegalEase Local Legal Engine",
        analyzed_at=datetime.now(timezone.utc),
    )


def analyze_document(
    document_id: str,
    filename: str,
    pages: list[PageContent],
    focus_areas: list[str] | None = None,
) -> AnalysisResult:
    focus = focus_areas or []
    provider = ai_state.active_provider()

    if provider == "gemini":
        try:
            return _analyze_with_gemini(document_id, filename, pages, focus)
        except Exception:
            fallback = _analyze_locally(document_id, filename, pages)
            fallback.recommendations.insert(0, "Gemini analysis was unavailable; the Local Legal Engine was used.")
            return fallback

    if provider == "openai":
        try:
            return _analyze_with_openai(document_id, filename, pages, focus)
        except Exception:
            fallback = _analyze_locally(document_id, filename, pages)
            fallback.recommendations.insert(0, "OpenAI analysis was unavailable; the Local Legal Engine was used.")
            return fallback

    if provider == "anthropic":
        try:
            return _analyze_with_anthropic(document_id, filename, pages, focus)
        except Exception:
            fallback = _analyze_locally(document_id, filename, pages)
            fallback.recommendations.insert(0, "Anthropic analysis was unavailable; the Local Legal Engine was used.")
            return fallback

    return _analyze_locally(document_id, filename, pages)
