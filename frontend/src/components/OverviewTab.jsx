"use client";

import {
  AlertTriangle,
  Calendar,
  CheckCircle2,
  ClipboardList,
  Gavel,
  Lightbulb,
  ShieldAlert,
  Users,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { RiskGauge } from "@/components/RiskGauge";
import { getRiskStyle } from "@/lib/riskStyles";
import { useLegalStore } from "@/store/useLegalStore";

export function OverviewTab({ analysis }) {
  const setActiveTab = useLegalStore((s) => s.setActiveTab);

  if (!analysis) return null;

  const riskStyle = getRiskStyle(analysis.overall_risk_level);

  return (
    <div className="space-y-6">
      {/* Executive Summary + Risk Gauge */}
      <Card className="p-5 sm:p-6">
        <div className="flex flex-col gap-6 sm:flex-row sm:items-center">
          <div className="flex flex-col items-center gap-2 sm:pr-4 sm:border-r">
            <RiskGauge
              score={analysis.overall_risk_score}
              level={analysis.overall_risk_level}
            />
            <span
              className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${riskStyle.badge}`}
            >
              {riskStyle.label}
            </span>
          </div>

          <div className="flex-1 space-y-3">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="secondary">{analysis.document_type}</Badge>
              <span className="text-xs text-muted-foreground">
                Engine: {analysis.model_used}
              </span>
            </div>
            <h2 className="text-lg font-semibold tracking-tight">
              {analysis.title}
            </h2>
            <p className="text-sm leading-relaxed text-muted-foreground">
              {analysis.executive_summary}
            </p>
          </div>
        </div>
      </Card>

      {/* Core Metadata Grid */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="p-4">
          <div className="flex items-center gap-2 text-xs text-muted-foreground">
            <Users className="size-3.5" />
            <span>Parties</span>
          </div>
          <div className="mt-2 space-y-1">
            {analysis.parties?.length ? (
              analysis.parties.slice(0, 3).map((p, idx) => (
                <p key={idx} className="text-xs font-medium leading-snug truncate" title={`${p.name} (${p.role})`}>
                  {p.name}{" "}
                  <span className="font-normal text-muted-foreground">
                    ({p.role})
                  </span>
                </p>
              ))
            ) : (
              <p className="text-xs text-muted-foreground">Not explicitly detected</p>
            )}
          </div>
        </Card>

        <Card className="p-4">
          <div className="flex items-center gap-2 text-xs text-muted-foreground">
            <Calendar className="size-3.5" />
            <span>Effective Date</span>
          </div>
          <p className="mt-2 text-sm font-medium">{analysis.effective_date}</p>
        </Card>

        <Card className="p-4">
          <div className="flex items-center gap-2 text-xs text-muted-foreground">
            <ClipboardList className="size-3.5" />
            <span>Term / Duration</span>
          </div>
          <p className="mt-2 text-sm font-medium">{analysis.expiration_or_term}</p>
        </Card>

        <Card className="p-4">
          <div className="flex items-center gap-2 text-xs text-muted-foreground">
            <Gavel className="size-3.5" />
            <span>Governing Law</span>
          </div>
          <p className="mt-2 text-sm font-medium">{analysis.governing_law}</p>
        </Card>
      </div>

      {/* Risk Flags */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between border-b pb-3">
          <div className="flex items-center gap-2">
            <ShieldAlert className="size-4 text-rose-500" />
            <CardTitle className="text-sm font-semibold">
              Flagged Risks ({analysis.risk_flags?.length || 0})
            </CardTitle>
          </div>
          <button
            type="button"
            onClick={() => setActiveTab("clauses")}
            className="text-xs font-medium text-muted-foreground hover:text-foreground transition-colors"
          >
            Inspect all {analysis.clauses?.length || 0} clauses &rarr;
          </button>
        </CardHeader>
        <CardContent className="pt-4">
          {analysis.risk_flags?.length ? (
            <div className="grid gap-3 md:grid-cols-2">
              {analysis.risk_flags.map((rf) => {
                const st = getRiskStyle(rf.severity);
                return (
                  <div
                    key={rf.id}
                    className="rounded-xl border bg-muted/20 p-4 space-y-2"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <p className="text-sm font-medium leading-snug">{rf.title}</p>
                      <span
                        className={`shrink-0 rounded-full border px-2 py-0.5 text-[10px] font-medium uppercase ${st.badge}`}
                      >
                        {st.short}
                      </span>
                    </div>
                    <p className="text-[11px] font-mono text-muted-foreground">
                      {rf.clause_ref}
                    </p>
                    <p className="text-xs leading-relaxed text-muted-foreground">
                      {rf.description}
                    </p>
                    {rf.mitigation && (
                      <div className="rounded-lg bg-background border px-3 py-2 text-xs">
                        <span className="font-medium text-foreground">Mitigation: </span>
                        <span className="text-muted-foreground">{rf.mitigation}</span>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="flex items-center gap-2 text-xs text-muted-foreground py-2">
              <CheckCircle2 className="size-4 text-emerald-500" />
              No elevated risk flags detected across analyzed clauses.
            </div>
          )}
        </CardContent>
      </Card>

      {/* Commercial Terms & Obligations */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader className="border-b pb-3">
            <CardTitle className="text-sm font-semibold">
              Key Dates &amp; Commercial Terms
            </CardTitle>
          </CardHeader>
          <CardContent className="pt-4">
            {analysis.key_dates_and_terms?.length ? (
              <div className="divide-y">
                {analysis.key_dates_and_terms.map((item, idx) => (
                  <div key={idx} className="py-2.5 first:pt-0 last:pb-0">
                    <div className="flex items-baseline justify-between gap-3">
                      <span className="text-xs font-medium text-muted-foreground">
                        {item.label}
                      </span>
                      <span className="text-xs font-semibold text-right">
                        {item.value}
                      </span>
                    </div>
                    {item.context && (
                      <p className="mt-0.5 text-[11px] text-muted-foreground">
                        {item.context}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-muted-foreground">
                No specific commercial dates or dollar figures extracted.
              </p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="border-b pb-3">
            <CardTitle className="text-sm font-semibold">
              Key Contractual Obligations
            </CardTitle>
          </CardHeader>
          <CardContent className="pt-4">
            {analysis.obligations?.length ? (
              <div className="space-y-3">
                {analysis.obligations.map((ob, idx) => (
                  <div
                    key={idx}
                    className="rounded-lg border bg-muted/15 p-3 space-y-1"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <Badge variant="outline" className="text-[10px]">
                        {ob.party}
                      </Badge>
                      <span className="text-[11px] text-muted-foreground">
                        {ob.deadline_or_trigger}
                      </span>
                    </div>
                    <p className="text-xs leading-relaxed">{ob.obligation}</p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-muted-foreground">
                No explicit obligations list extracted.
              </p>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Missing Protections & Recommendations */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader className="flex flex-row items-center gap-2 border-b pb-3">
            <AlertTriangle className="size-4 text-amber-500" />
            <CardTitle className="text-sm font-semibold">
              Potentially Missing Protections
            </CardTitle>
          </CardHeader>
          <CardContent className="pt-4">
            {analysis.missing_protections?.length ? (
              <ul className="space-y-2">
                {analysis.missing_protections.map((item, idx) => (
                  <li key={idx} className="flex items-start gap-2 text-xs leading-relaxed">
                    <span className="mt-1.5 size-1.5 shrink-0 rounded-full bg-amber-500" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-muted-foreground">
                Standard baseline protections appear present.
              </p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center gap-2 border-b pb-3">
            <Lightbulb className="size-4 text-foreground" />
            <CardTitle className="text-sm font-semibold">
              Actionable Recommendations
            </CardTitle>
          </CardHeader>
          <CardContent className="pt-4">
            {analysis.recommendations?.length ? (
              <ul className="space-y-2">
                {analysis.recommendations.map((rec, idx) => (
                  <li key={idx} className="flex items-start gap-2 text-xs leading-relaxed">
                    <span className="mt-1.5 size-1.5 shrink-0 rounded-full bg-primary" />
                    <span>{rec}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-muted-foreground">
                No additional recommendations at this time.
              </p>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
