"use client";

import { useMemo, useState } from "react";
import {
  ChevronDown,
  ChevronUp,
  ExternalLink,
  Search,
  Sparkles,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { getRiskStyle } from "@/lib/riskStyles";
import { useLegalStore } from "@/store/useLegalStore";

const SEVERITY_FILTERS = ["all", "critical", "high", "medium", "low"];

export function ClausesTab({ clauses = [] }) {
  const [search, setSearch] = useState("");
  const [severity, setSeverity] = useState("all");
  const [expandedIds, setExpandedIds] = useState(() => {
    const initial = {};
    clauses.slice(0, 2).forEach((c) => {
      initial[c.id] = true;
    });
    return initial;
  });

  const jumpToDocumentPage = useLegalStore((s) => s.jumpToDocumentPage);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return clauses.filter((c) => {
      if (severity !== "all" && c.risk_level !== severity) return false;
      if (!q) return true;
      return (
        c.title.toLowerCase().includes(q) ||
        c.category.toLowerCase().includes(q) ||
        c.summary.toLowerCase().includes(q) ||
        c.plain_english.toLowerCase().includes(q) ||
        c.original_excerpt.toLowerCase().includes(q)
      );
    });
  }, [clauses, search, severity]);

  const toggleClause = (id) => {
    setExpandedIds((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  return (
    <div className="space-y-4">
      {/* Filter Toolbar */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="relative flex-1 max-w-sm">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-3.5 -translate-y-1/2 text-muted-foreground" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search clauses, keywords, or excerpts..."
            className="h-9 w-full rounded-lg border bg-card pl-8 pr-3 text-xs outline-none focus:border-ring"
          />
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {SEVERITY_FILTERS.map((lvl) => {
            const count =
              lvl === "all"
                ? clauses.length
                : clauses.filter((c) => c.risk_level === lvl).length;
            const active = severity === lvl;
            return (
              <button
                key={lvl}
                type="button"
                onClick={() => setSeverity(lvl)}
                className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium capitalize transition-colors ${
                  active
                    ? "border-primary bg-primary text-primary-foreground"
                    : "bg-card text-muted-foreground hover:bg-muted hover:text-foreground"
                }`}
              >
                <span>{lvl}</span>
                <span className="opacity-75 tabular-nums">{count}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Clauses List */}
      {filtered.length === 0 ? (
        <Card className="p-10 text-center">
          <p className="text-sm font-medium">No clauses match your filters</p>
          <p className="mt-1 text-xs text-muted-foreground">
            Try clearing the search query or selecting &ldquo;All&rdquo; risk levels.
          </p>
        </Card>
      ) : (
        <div className="space-y-3">
          {filtered.map((clause) => {
            const st = getRiskStyle(clause.risk_level);
            const isOpen = Boolean(expandedIds[clause.id]);

            return (
              <Card key={clause.id} className="overflow-hidden p-0">
                <button
                  type="button"
                  onClick={() => toggleClause(clause.id)}
                  className="flex w-full items-center justify-between gap-4 px-5 py-4 text-left hover:bg-muted/30 transition-colors"
                >
                  <div className="min-w-0 space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-semibold">{clause.title}</span>
                      <Badge variant="outline" className="text-[10px]">
                        {clause.category}
                      </Badge>
                      <span className="text-[11px] font-mono text-muted-foreground">
                        Page {clause.page_number}
                      </span>
                    </div>
                    <p className="text-xs text-muted-foreground line-clamp-1">
                      {clause.summary}
                    </p>
                  </div>

                  <div className="flex items-center gap-2.5 shrink-0">
                    <span
                      className={`rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${st.badge}`}
                    >
                      {st.short}
                    </span>
                    {isOpen ? (
                      <ChevronUp className="size-4 text-muted-foreground" />
                    ) : (
                      <ChevronDown className="size-4 text-muted-foreground" />
                    )}
                  </div>
                </button>

                {isOpen && (
                  <div className="border-t bg-muted/15 px-5 py-4 space-y-4">
                    <div className="grid gap-4 md:grid-cols-2">
                      <div className="space-y-1">
                        <p className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                          Risk Assessment
                        </p>
                        <p className="text-xs leading-relaxed">{clause.summary}</p>
                      </div>
                      <div className="space-y-1">
                        <p className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                          Plain-English Meaning
                        </p>
                        <p className="text-xs leading-relaxed text-muted-foreground">
                          {clause.plain_english}
                        </p>
                      </div>
                    </div>

                    {clause.original_excerpt && (
                      <div className="space-y-1.5">
                        <div className="flex items-center justify-between">
                          <p className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                            Document Excerpt
                          </p>
                          <Button
                            variant="ghost"
                            size="xs"
                            onClick={() =>
                              jumpToDocumentPage(
                                clause.page_number,
                                clause.original_excerpt.slice(0, 60)
                              )
                            }
                            className="gap-1 text-xs"
                          >
                            View on Page {clause.page_number}
                            <ExternalLink className="size-3" />
                          </Button>
                        </div>
                        <blockquote className="rounded-lg border-l-2 border-primary/50 bg-background px-3.5 py-2.5 font-mono text-[11px] leading-relaxed text-muted-foreground">
                          &ldquo;{clause.original_excerpt}&rdquo;
                        </blockquote>
                      </div>
                    )}

                    <div className="flex items-start gap-2.5 rounded-xl border bg-background p-3.5">
                      <Sparkles className="mt-0.5 size-4 shrink-0 text-foreground" />
                      <div className="space-y-0.5 text-xs">
                        <p className="font-medium">Recommendation &amp; Negotiation Tip</p>
                        <p className="text-muted-foreground leading-relaxed">
                          {clause.negotiation_tip || clause.recommendation}
                        </p>
                      </div>
                    </div>
                  </div>
                )}
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
