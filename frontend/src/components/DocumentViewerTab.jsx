"use client";

import { useEffect, useState } from "react";
import { BookOpen, Search } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { useLegalStore } from "@/store/useLegalStore";

function HighlightedText({ text, query }) {
  const cleanQuery = query.trim();
  if (!cleanQuery || cleanQuery.length < 2) {
    return <>{text}</>;
  }

  const escaped = cleanQuery.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const parts = text.split(new RegExp(`(${escaped})`, "gi"));

  return (
    <>
      {parts.map((part, idx) =>
        part.toLowerCase() === cleanQuery.toLowerCase() ? (
          <mark
            key={idx}
            className="rounded bg-amber-200/80 px-0.5 text-foreground dark:bg-amber-500/35"
          >
            {part}
          </mark>
        ) : (
          <span key={idx}>{part}</span>
        )
      )}
    </>
  );
}

export function DocumentViewerTab({ pages = [] }) {
  const highlightedPage = useLegalStore((s) => s.highlightedPage);
  const highlightedSnippet = useLegalStore((s) => s.highlightedSnippet);
  const [search, setSearch] = useState(highlightedSnippet || "");

  useEffect(() => {
    if (highlightedPage) {
      const el = document.getElementById(`doc-page-${highlightedPage}`);
      if (el) {
        el.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    }
  }, [highlightedPage]);

  const scrollToPage = (pageNum) => {
    const el = document.getElementById(`doc-page-${pageNum}`);
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="relative flex-1 max-w-md">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-3.5 -translate-y-1/2 text-muted-foreground" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Find text inside document..."
            className="h-9 w-full rounded-lg border bg-card pl-8 pr-3 text-xs outline-none focus:border-ring"
          />
        </div>

        {pages.length > 1 && (
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="text-xs text-muted-foreground mr-1">Jump to:</span>
            {pages.map((p) => (
              <button
                key={p.page}
                type="button"
                onClick={() => scrollToPage(p.page)}
                className={`rounded-md border px-2 py-1 text-[11px] font-mono transition-colors ${
                  highlightedPage === p.page
                    ? "border-primary bg-primary text-primary-foreground"
                    : "bg-card hover:bg-muted"
                }`}
              >
                P{p.page}
              </button>
            ))}
          </div>
        )}
      </div>

      {pages.length === 0 ? (
        <Card className="p-10 text-center text-xs text-muted-foreground">
          No extracted pages available for this document.
        </Card>
      ) : (
        <div className="space-y-4">
          {pages.map((p) => (
            <Card
              key={p.page}
              id={`doc-page-${p.page}`}
              className={`p-5 sm:p-6 transition-all ${
                highlightedPage === p.page ? "ring-2 ring-primary/40" : ""
              }`}
            >
              <div className="mb-3 flex items-center justify-between border-b pb-2.5">
                <div className="flex items-center gap-2 text-xs font-medium text-muted-foreground">
                  <BookOpen className="size-3.5" />
                  <span>Page {p.page}</span>
                </div>
                <Badge variant="outline" className="font-mono text-[10px]">
                  {p.text.split(/\s+/).length} words
                </Badge>
              </div>
              <pre className="whitespace-pre-wrap font-sans text-[13px] leading-7 text-foreground/90">
                <HighlightedText text={p.text} query={search} />
              </pre>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
