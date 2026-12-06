"use client";

import { useMemo, useState } from "react";
import {
  FileText,
  FolderOpen,
  Plus,
  Search,
  Trash2,
  X,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { formatShortDate, getRiskStyle } from "@/lib/riskStyles";
import { useLegalStore } from "@/store/useLegalStore";

export function DocumentSidebar({ mobileOpen, onCloseMobile }) {
  const [query, setQuery] = useState("");

  const documents = useLegalStore((s) => s.documents);
  const activeDocId = useLegalStore((s) => s.activeDocId);
  const showUploadView = useLegalStore((s) => s.showUploadView);
  const isLoadingList = useLegalStore((s) => s.isLoadingList);
  const selectDocument = useLegalStore((s) => s.selectDocument);
  const openNewUpload = useLegalStore((s) => s.openNewUpload);
  const removeDocument = useLegalStore((s) => s.removeDocument);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return documents;
    return documents.filter(
      (d) =>
        d.filename.toLowerCase().includes(q) ||
        (d.document_type || "").toLowerCase().includes(q)
    );
  }, [documents, query]);

  const handleSelect = (id) => {
    selectDocument(id);
    onCloseMobile?.();
  };

  const handleNew = () => {
    openNewUpload();
    onCloseMobile?.();
  };

  const sidebarContent = (
    <div className="flex h-full flex-col bg-sidebar text-sidebar-foreground">
      <div className="flex items-center justify-between px-4 pt-4 pb-3">
        <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
          Workspace
        </span>
        {mobileOpen && (
          <Button
            variant="ghost"
            size="icon-xs"
            onClick={onCloseMobile}
            className="lg:hidden"
            aria-label="Close drawer"
          >
            <X className="size-4" />
          </Button>
        )}
      </div>

      <div className="px-3 pb-3">
        <Button
          onClick={handleNew}
          className="w-full justify-start gap-2 rounded-lg"
          variant={showUploadView && !activeDocId ? "default" : "outline"}
        >
          <Plus className="size-4" />
          Analyze New Document
        </Button>
      </div>

      <div className="px-3 pb-2">
        <div className="relative">
          <Search className="pointer-events-none absolute left-2.5 top-1/2 size-3.5 -translate-y-1/2 text-muted-foreground" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Filter documents..."
            className="h-8 w-full rounded-lg border bg-background pl-8 pr-3 text-xs outline-none transition-colors placeholder:text-muted-foreground focus:border-ring"
          />
        </div>
      </div>

      <ScrollArea className="flex-1 px-2">
        <div className="space-y-1 py-1">
          {isLoadingList && documents.length === 0 ? (
            <div className="space-y-2 px-2 py-4">
              {[1, 2, 3].map((i) => (
                <div
                  key={i}
                  className="h-14 animate-pulse rounded-lg bg-muted/60"
                />
              ))}
            </div>
          ) : filtered.length === 0 ? (
            <div className="flex flex-col items-center justify-center px-4 py-10 text-center">
              <FolderOpen className="size-7 text-muted-foreground/50 mb-2" />
              <p className="text-xs font-medium text-muted-foreground">
                {documents.length === 0
                  ? "No documents yet"
                  : "No matching documents"}
              </p>
              <p className="mt-1 text-[11px] text-muted-foreground/75">
                {documents.length === 0
                  ? "Upload a contract or load a sample to begin."
                  : "Try a different search term."}
              </p>
            </div>
          ) : (
            filtered.map((doc) => {
              const isSelected = doc.id === activeDocId && !showUploadView;
              const riskStyle = doc.overall_risk_level
                ? getRiskStyle(doc.overall_risk_level)
                : null;

              return (
                <div
                  key={doc.id}
                  onClick={() => handleSelect(doc.id)}
                  role="button"
                  tabIndex={0}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      handleSelect(doc.id);
                    }
                  }}
                  className={`group relative flex cursor-pointer items-start gap-2.5 rounded-lg px-2.5 py-2.5 text-left transition-colors ${
                    isSelected
                      ? "bg-sidebar-accent text-sidebar-accent-foreground ring-1 ring-border"
                      : "hover:bg-sidebar-accent/60"
                  }`}
                >
                  <FileText className="mt-0.5 size-4 shrink-0 text-muted-foreground" />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-xs font-medium leading-snug">
                      {doc.filename}
                    </p>
                    <div className="mt-1 flex items-center gap-1.5 text-[11px] text-muted-foreground">
                      <span>{doc.page_count}p</span>
                      <span>&bull;</span>
                      <span>{formatShortDate(doc.created_at)}</span>
                      {riskStyle && doc.overall_risk_score !== null && (
                        <>
                          <span>&bull;</span>
                          <span className={`inline-flex items-center gap-1 font-medium ${riskStyle.text}`}>
                            <span className={`size-1.5 rounded-full ${riskStyle.dot}`} />
                            {doc.overall_risk_score}
                          </span>
                        </>
                      )}
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      removeDocument(doc.id);
                    }}
                    className="opacity-0 group-hover:opacity-100 focus:opacity-100 rounded-md p-1 text-muted-foreground hover:bg-destructive/10 hover:text-destructive transition-all"
                    title="Delete document"
                    aria-label={`Delete ${doc.filename}`}
                  >
                    <Trash2 className="size-3.5" />
                  </button>
                </div>
              );
            })
          )}
        </div>
      </ScrollArea>

      <div className="border-t p-3 text-[11px] text-muted-foreground">
        <p className="leading-relaxed">
          Informational analysis only — not formal legal advice.
        </p>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop rail */}
      <aside className="hidden w-72 shrink-0 border-r lg:block">
        {sidebarContent}
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/30 backdrop-blur-xs"
            onClick={onCloseMobile}
          />
          <aside className="relative z-10 w-72 max-w-[85vw] border-r shadow-xl">
            {sidebarContent}
          </aside>
        </div>
      )}
    </>
  );
}
