from __future__ import annotations

import html
import io
import json
from pathlib import Path
from typing import Literal

from docx import Document as DocxDocument
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from database import DocumentRecord, get_db
from models.schemas import AnalysisResult

router = APIRouter(prefix="/api", tags=["Export"])


def _load_analysis(record: DocumentRecord) -> AnalysisResult:
    if not record.analysis_json:
        raise HTTPException(
            status_code=400,
            detail="Document has not been analyzed yet. Run analysis before exporting.",
        )
    return AnalysisResult(**json.loads(record.analysis_json))


def _render_markdown(filename: str, analysis: AnalysisResult) -> str:
    lines: list[str] = [
        f"# LegalEase Analysis Report: {analysis.title}",
        "",
        f"- **Source File:** {filename}",
        f"- **Document Type:** {analysis.document_type}",
        f"- **Overall Risk Score:** {analysis.overall_risk_score}/100 ({analysis.overall_risk_level.upper()})",
        f"- **Effective Date:** {analysis.effective_date}",
        f"- **Term / Expiration:** {analysis.expiration_or_term}",
        f"- **Governing Law:** {analysis.governing_law}",
        f"- **Engine:** {analysis.model_used}",
        "",
        "## Executive Summary",
        analysis.executive_summary,
        "",
    ]

    if analysis.parties:
        lines.append("## Parties")
        for p in analysis.parties:
            lines.append(f"- **{p.name}** ({p.role})")
        lines.append("")

    if analysis.risk_flags:
        lines.append("## Key Risk Flags")
        for rf in analysis.risk_flags:
            lines.append(f"### [{rf.severity.upper()}] {rf.title}")
            lines.append(f"- **Reference:** {rf.clause_ref}")
            lines.append(f"- **Issue:** {rf.description}")
            lines.append(f"- **Mitigation:** {rf.mitigation}")
            lines.append("")

    if analysis.clauses:
        lines.append("## Clause-by-Clause Breakdown")
        for c in analysis.clauses:
            lines.append(f"### {c.title} ({c.risk_level.upper()} Risk — Page {c.page_number})")
            lines.append(f"- **Category:** {c.category}")
            lines.append(f"- **Summary:** {c.summary}")
            lines.append(f"- **Plain English:** {c.plain_english}")
            if c.original_excerpt:
                lines.append(f"> \"{c.original_excerpt}\"")
            lines.append(f"- **Recommendation:** {c.recommendation}")
            lines.append("")

    if analysis.obligations:
        lines.append("## Key Obligations")
        for ob in analysis.obligations:
            lines.append(f"- **{ob.party}** ({ob.deadline_or_trigger}): {ob.obligation}")
        lines.append("")

    if analysis.missing_protections:
        lines.append("## Missing Protections")
        for mp in analysis.missing_protections:
            lines.append(f"- {mp}")
        lines.append("")

    if analysis.recommendations:
        lines.append("## Actionable Recommendations")
        for rec in analysis.recommendations:
            lines.append(f"- {rec}")
        lines.append("")

    return "\n".join(lines)


def _render_html(filename: str, analysis: AnalysisResult) -> str:
    esc = html.escape
    risk_rows = "".join(
        f"<li><strong>[{esc(rf.severity.upper())}] {esc(rf.title)}</strong> ({esc(rf.clause_ref)})<br/>"
        f"{esc(rf.description)}<br/><em>Mitigation:</em> {esc(rf.mitigation)}</li>"
        for rf in analysis.risk_flags
    )
    clause_rows = "".join(
        f"<div class='clause'><h3>{esc(c.title)} <span class='badge {esc(c.risk_level)}'>{esc(c.risk_level.upper())}</span></h3>"
        f"<p><strong>Category:</strong> {esc(c.category)} | <strong>Page:</strong> {c.page_number}</p>"
        f"<p>{esc(c.summary)}</p>"
        f"<p><strong>Plain English:</strong> {esc(c.plain_english)}</p>"
        f"<blockquote>{esc(c.original_excerpt)}</blockquote>"
        f"<p><strong>Recommendation:</strong> {esc(c.recommendation)}</p></div>"
        for c in analysis.clauses
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>LegalEase Report - {esc(analysis.title)}</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; color: #111827; max-width: 860px; margin: 40px auto; padding: 0 24px; line-height: 1.6; }}
  h1 {{ font-size: 24px; margin-bottom: 4px; }}
  h2 {{ font-size: 18px; margin-top: 28px; border-bottom: 1px solid #e5e7eb; padding-bottom: 6px; }}
  .meta {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 16px; margin: 16px 0; }}
  .clause {{ border: 1px solid #e5e7eb; border-radius: 8px; padding: 14px; margin: 12px 0; }}
  blockquote {{ background: #f9fafb; border-left: 3px solid #94a3b8; margin: 10px 0; padding: 8px 12px; color: #374151; font-size: 13px; }}
  .badge {{ font-size: 11px; padding: 2px 8px; border-radius: 999px; margin-left: 8px; }}
  .low {{ background: #dcfce7; color: #166534; }}
  .medium {{ background: #fef3c7; color: #92400e; }}
  .high {{ background: #fee2e2; color: #991b1b; }}
  .critical {{ background: #7f1d1d; color: #ffffff; }}
</style>
</head>
<body>
  <h1>{esc(analysis.title)}</h1>
  <p>Generated by LegalEase AI &bull; Source: {esc(filename)}</p>
  <div class="meta">
    <strong>Document Type:</strong> {esc(analysis.document_type)}<br/>
    <strong>Risk Score:</strong> {analysis.overall_risk_score}/100 ({esc(analysis.overall_risk_level.upper())})<br/>
    <strong>Effective Date:</strong> {esc(analysis.effective_date)} &bull; <strong>Term:</strong> {esc(analysis.expiration_or_term)} &bull; <strong>Governing Law:</strong> {esc(analysis.governing_law)}
  </div>
  <h2>Executive Summary</h2>
  <p>{esc(analysis.executive_summary)}</p>
  <h2>Key Risk Flags</h2>
  <ul>{risk_rows or "<li>No major risk flags identified.</li>"}</ul>
  <h2>Clause Breakdown</h2>
  {clause_rows or "<p>No clauses extracted.</p>"}
</body>
</html>"""


def _render_docx(filename: str, analysis: AnalysisResult) -> bytes:
    doc = DocxDocument()
    doc.add_heading(f"LegalEase Report: {analysis.title}", level=1)
    meta = doc.add_paragraph()
    meta.add_run(f"Source File: {filename}\n").bold = True
    meta.add_run(
        f"Document Type: {analysis.document_type}\n"
        f"Overall Risk Score: {analysis.overall_risk_score}/100 ({analysis.overall_risk_level.upper()})\n"
        f"Effective Date: {analysis.effective_date} | Term: {analysis.expiration_or_term}\n"
        f"Governing Law: {analysis.governing_law}\n"
        f"Engine: {analysis.model_used}"
    )

    doc.add_heading("Executive Summary", level=2)
    doc.add_paragraph(analysis.executive_summary)

    if analysis.risk_flags:
        doc.add_heading("Key Risk Flags", level=2)
        for rf in analysis.risk_flags:
            p = doc.add_paragraph(style="List Bullet")
            p.add_run(f"[{rf.severity.upper()}] {rf.title} ({rf.clause_ref}): ").bold = True
            p.add_run(f"{rf.description} Mitigation: {rf.mitigation}")

    if analysis.clauses:
        doc.add_heading("Clause-by-Clause Analysis", level=2)
        for c in analysis.clauses:
            doc.add_heading(f"{c.title} ({c.risk_level.upper()} Risk, Page {c.page_number})", level=3)
            doc.add_paragraph(f"Summary: {c.summary}")
            doc.add_paragraph(f"Plain English: {c.plain_english}")
            if c.original_excerpt:
                doc.add_paragraph(f'Excerpt: "{c.original_excerpt}"')
            doc.add_paragraph(f"Recommendation: {c.recommendation}")

    if analysis.missing_protections:
        doc.add_heading("Missing Protections", level=2)
        for mp in analysis.missing_protections:
            doc.add_paragraph(mp, style="List Bullet")

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


@router.get("/export/{doc_id}")
def export_report(
    doc_id: str,
    format: Literal["markdown", "json", "html", "docx"] = Query(default="markdown"),
    db: Session = Depends(get_db),
):
    record = db.query(DocumentRecord).filter(DocumentRecord.id == doc_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Document not found.")

    analysis = _load_analysis(record)
    stem = Path(record.filename).stem

    if format == "json":
        return Response(
            content=analysis.model_dump_json(indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{stem}_legalease_report.json"'},
        )
    if format == "html":
        return Response(
            content=_render_html(record.filename, analysis),
            media_type="text/html",
            headers={"Content-Disposition": f'attachment; filename="{stem}_legalease_report.html"'},
        )
    if format == "docx":
        docx_bytes = _render_docx(record.filename, analysis)
        return Response(
            content=docx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f'attachment; filename="{stem}_legalease_report.docx"'},
        )

    md_text = _render_markdown(record.filename, analysis)
    return Response(
        content=md_text,
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="{stem}_legalease_report.md"'},
    )
