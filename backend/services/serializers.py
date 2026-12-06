from __future__ import annotations

import json
from typing import Optional

from database import DocumentRecord
from models.schemas import AnalysisResult, DocumentDetailResponse, DocumentSummaryItem, PageContent


def to_summary(doc: DocumentRecord) -> DocumentSummaryItem:
    analysis_score: Optional[int] = None
    analysis_level = None
    doc_type: Optional[str] = None
    if doc.analysis_json:
        try:
            parsed = json.loads(doc.analysis_json)
            analysis_score = parsed.get("overall_risk_score")
            analysis_level = parsed.get("overall_risk_level")
            doc_type = parsed.get("document_type")
        except Exception:
            pass

    return DocumentSummaryItem(
        id=doc.id,
        filename=doc.filename,
        file_type=doc.file_type,
        file_size=doc.file_size,
        page_count=doc.page_count,
        word_count=doc.word_count,
        char_count=doc.char_count,
        status=doc.status,
        analysis_mode=doc.analysis_mode,
        overall_risk_score=analysis_score,
        overall_risk_level=analysis_level,
        document_type=doc_type,
        created_at=doc.created_at,
        updated_at=doc.updated_at,
    )


def to_detail(doc: DocumentRecord) -> DocumentDetailResponse:
    summary = to_summary(doc)
    pages: list[PageContent] = []
    try:
        raw_pages = json.loads(doc.pages_json or "[]")
        pages = [PageContent(**p) for p in raw_pages]
    except Exception:
        pages = []

    analysis: Optional[AnalysisResult] = None
    if doc.analysis_json:
        try:
            analysis = AnalysisResult(**json.loads(doc.analysis_json))
        except Exception:
            analysis = None

    return DocumentDetailResponse(
        **summary.model_dump(),
        pages=pages,
        raw_text=doc.raw_text,
        analysis=analysis,
        error_message=doc.error_message,
    )


SAMPLE_CONTRACTS: dict[str, tuple[str, str]] = {
    "saas_msa": (
        "ApexCloud_Enterprise_SaaS_MSA.txt",
        """MASTER SAAS SUBSCRIPTION AGREEMENT

This Master SaaS Subscription Agreement (the "Agreement") is entered into effective as of January 15, 2026 ("Effective Date"), by and between ApexCloud Technologies Inc., a Delaware corporation ("Provider"), and Northstar Logistics LLC, a New York limited liability company ("Customer").

1. SERVICES AND LICENSE GRANT
Provider grants Customer a non-exclusive, non-transferable right to access and use the ApexCloud Enterprise Platform during the Subscription Term solely for Customer's internal business operations. Provider may update features from time to time without prior notice.

2. FEES, PAYMENT TERMS, AND LATE PENALTIES
Customer shall pay annual subscription fees of $48,000 per year, invoiced annually in advance. All invoices are due Net 15 from invoice date and are strictly non-refundable. Overdue amounts shall accrue interest at 1.5% per month (18% per annum). Provider reserves the right to suspend Services immediately if payment is more than 10 days overdue and may increase renewal pricing at its sole discretion.

3. TERM AND AUTOMATIC RENEWAL
This Agreement commences on the Effective Date for an initial term of twelve (12) months ("Initial Term"). Thereafter, this Agreement shall automatically renew for successive 12-month periods unless Customer provides written notice of non-renewal at least ninety (90) days prior to the end of the then-current term.

4. TERMINATION
Provider may terminate this Agreement for convenience upon thirty (30) days' written notice or immediately without cure if Customer breaches Section 1 or Section 2. Customer may terminate only for uncured material breach following sixty (60) days' prior written notice. Upon termination by Customer for convenience, no refund shall be owed and all remaining fees for the term accelerate immediately.

5. CONFIDENTIALITY
Each party agrees to keep Confidential Information strictly confidential for five (5) years following disclosure and use at least reasonable care. Confidential Information excludes information that becomes publicly available without breach, was known prior to disclosure, or is required to be disclosed by court order.

6. INTELLECTUAL PROPERTY AND FEEDBACK
Provider retains all intellectual property rights in the Platform, analytics, and derivative works. Customer irrevocably assigns all right, title, and interest in any suggestions, enhancement requests, or feedback provided to Provider on a worldwide perpetual basis.

7. INDEMNIFICATION
Customer shall solely indemnify, defend, and hold harmless Provider from and against any and all claims, damages, losses, and attorneys' fees arising out of Customer Data, Customer's use of the Platform, or breach of this Agreement, without cap.

8. LIMITATION OF LIABILITY
EXCEPT FOR CUSTOMER'S INDEMNIFICATION OBLIGATIONS OR BREACH OF SECTION 2, NEITHER PARTY SHALL BE LIABLE FOR INDIRECT OR CONSEQUENTIAL DAMAGES. PROVIDER'S AGGREGATE LIABILITY SHALL NOT EXCEED $10,000. CUSTOMER'S LIABILITY UNDER SECTION 7 SHALL BE UNLIMITED.

9. DATA PRIVACY AND SECURITY
Provider processes Personal Data in accordance with its standard security policy and will notify Customer within 72 hours of confirming a security breach affecting Customer Data.

10. GOVERNING LAW AND DISPUTE RESOLUTION
This Agreement shall be governed by the laws of the State of Delaware, without regard to conflict of law rules. Any dispute shall be resolved exclusively by mandatory binding arbitration in Wilmington, Delaware, and both parties waive jury trial and class action rights.""",
    ),
    "mutual_nda": (
        "Vanguard_Mutual_NDA.txt",
        """MUTUAL NON-DISCLOSURE AGREEMENT

This Mutual Non-Disclosure Agreement ("Agreement") is made effective as of March 1, 2026 ("Effective Date"), between Vanguard Robotics Inc. ("Disclosing Party") and Meridian Capital Partners LLP ("Receiving Party").

1. PURPOSE
The parties wish to explore a potential strategic investment and commercial partnership (the "Purpose") and may disclose certain proprietary technical and financial information.

2. CONFIDENTIAL INFORMATION
"Confidential Information" means any non-public business, technical, financial, or product information disclosed in writing, orally, or visually. Confidentiality obligations shall survive for three (3) years from the Effective Date, except trade secrets which remain protected as long as they qualify as trade secrets under applicable law.

3. EXCLUSIONS
Obligations do not apply to information that: (a) is or becomes publicly known without breach; (b) was lawfully in Receiving Party's possession prior to disclosure; (c) is independently developed without reference to Confidential Information; or (d) is required to be disclosed by law, provided prompt prior written notice is given where legally permitted.

4. NO LICENSE OR OBLIGATION
Neither party grants any intellectual property license or commits to enter into any transaction. All Confidential Information remains the property of the disclosing party and shall be returned or destroyed within 15 days of written request.

5. NON-SOLICITATION
For twelve (12) months following the Effective Date, neither party shall directly solicit for employment any senior executive or engineering lead of the other party who was directly involved in evaluating the Purpose.

6. EQUITABLE RELIEF AND GOVERNING LAW
Unauthorized disclosure may cause irreparable harm entitling the injured party to seek injunctive relief. This Agreement is governed by the laws of the State of California, with exclusive jurisdiction in state or federal courts located in San Francisco, California.""",
    ),
    "employment": (
        "Senior_Engineer_Employment_Agreement.txt",
        """EXECUTIVE EMPLOYMENT AGREEMENT

This Employment Agreement ("Agreement") is entered into effective as of February 10, 2026, by and between Helios AI Corp., a Delaware corporation ("Company"), and Jordan Ellis ("Employee").

1. POSITION AND COMPENSATION
Employee shall serve as Principal AI Systems Architect reporting to the CTO. Company shall pay Employee an annual base salary of $215,000, payable bi-weekly, plus an annual target performance bonus of $35,000 subject to Company discretion.

2. AT-WILL EMPLOYMENT AND TERMINATION
Employment is at-will. Company may terminate Employee at any time without cause upon fourteen (14) days' written notice or pay in lieu of notice. If terminated without Cause, Employee receives three (3) months of base salary severance contingent upon signing a general release.

3. CONFIDENTIALITY AND INVENTIONS ASSIGNMENT
Employee agrees to hold Company proprietary information in strict confidence in perpetuity. Employee irrevocably assigns all right, title, and interest in all inventions, software, and work made for hire conceived during employment relating to Company's business or using Company resources.

4. NON-COMPETE AND NON-SOLICITATION
During employment and for twenty-four (24) months thereafter, Employee shall not compete with Company worldwide in any business developing enterprise AI tooling, and shall not solicit any Company employees or customers.

5. ARBITRATION AND GOVERNING LAW
This Agreement is governed by the laws of the State of Texas. Any employment dispute shall be resolved through mandatory binding arbitration in Austin, Texas, and each party waives jury trial rights.""",
    ),
}
