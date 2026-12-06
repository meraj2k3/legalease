"use client";

import {
  BookOpen,
  FileSearch,
  LayoutDashboard,
  Loader2,
  MessageSquare,
  RefreshCw,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ChatTab } from "@/components/ChatTab";
import { ClausesTab } from "@/components/ClausesTab";
import { DocumentViewerTab } from "@/components/DocumentViewerTab";
import { OverviewTab } from "@/components/OverviewTab";
import { formatBytes } from "@/lib/riskStyles";
import { useLegalStore } from "@/store/useLegalStore";

export function AnalysisWorkspace() {
  const activeDocument = useLegalStore((s) => s.activeDocument);
  const isLoadingDoc = useLegalStore((s) => s.isLoadingDoc);
  const isAnalyzing = useLegalStore((s) => s.isAnalyzing);
  const activeTab = useLegalStore((s) => s.activeTab);
  const highlightedSnippet = useLegalStore((s) => s.highlightedSnippet);
  const setActiveTab = useLegalStore((s) => s.setActiveTab);
  const runAnalysis = useLegalStore((s) => s.runAnalysis);
  const chatMessages = useLegalStore((s) => s.chatMessages);

  if (isLoadingDoc && !activeDocument) {
    return (
      <div className="mx-auto max-w-5xl space-y-5 p-6">
        <div className="h-20 animate-pulse rounded-xl bg-muted/60" />
        <div className="h-44 animate-pulse rounded-xl bg-muted/60" />
        <div className="grid gap-4 sm:grid-cols-3">
          <div className="h-28 animate-pulse rounded-xl bg-muted/60" />
          <div className="h-28 animate-pulse rounded-xl bg-muted/60" />
          <div className="h-28 animate-pulse rounded-xl bg-muted/60" />
        </div>
      </div>
    );
  }

  if (!activeDocument) return null;

  const analysis = activeDocument.analysis;

  const tabs = [
    {
      id: "overview",
      label: "Overview",
      icon: LayoutDashboard,
      disabled: !analysis,
    },
    {
      id: "clauses",
      label: "Clauses & Risks",
      icon: ShieldCheck,
      count: analysis?.clauses?.length,
      disabled: !analysis,
    },
    {
      id: "document",
      label: "Document",
      icon: BookOpen,
      count: activeDocument.page_count,
    },
    {
      id: "chat",
      label: "Ask AI",
      icon: MessageSquare,
      count: chatMessages.length > 0 ? chatMessages.length : undefined,
    },
  ];

  const handleTabChange = (tabId) => {
    setActiveTab(tabId);
    const mainEl = document.getElementById("legalease-main-scroll");
    if (mainEl) {
      mainEl.scrollTop = 0;
    }
    window.scrollTo({ top: 0 });
  };

  return (
    <div className="mx-auto max-w-5xl space-y-6 p-4 sm:p-6 lg:py-8">
      {/* Document Header */}
      <div className="flex flex-col gap-4 border-b pb-5 sm:flex-row sm:items-center sm:justify-between">
        <div className="min-w-0 space-y-1.5">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="truncate text-xl font-semibold tracking-tight sm:text-2xl">
              {analysis?.title || activeDocument.filename}
            </h1>
            <Badge variant="outline" className="font-mono text-[10px]">
              {activeDocument.file_type}
            </Badge>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
            <span>{activeDocument.filename}</span>
            <span>&bull;</span>
            <span>{activeDocument.page_count} page(s)</span>
            <span>&bull;</span>
            <span>{activeDocument.word_count.toLocaleString()} words</span>
            <span>&bull;</span>
            <span>{formatBytes(activeDocument.file_size)}</span>
          </div>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <Button
            onClick={() => runAnalysis(activeDocument.id, Boolean(analysis))}
            disabled={isAnalyzing}
            variant={analysis ? "outline" : "default"}
            size="sm"
            className="gap-1.5"
          >
            {isAnalyzing ? (
              <>
                <Loader2 className="size-3.5 animate-spin" />
                Analyzing...
              </>
            ) : analysis ? (
              <>
                <RefreshCw className="size-3.5" />
                Re-analyze
              </>
            ) : (
              <>
                <Sparkles className="size-3.5" />
                Analyze Document
              </>
            )}
          </Button>
        </div>
      </div>

      {/* Segmented Tabs */}
      <div className="flex items-center gap-1 overflow-x-auto rounded-xl border bg-muted/40 p-1">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          const handleTabChange = (tabId) => {
    setActiveTab(tabId);
    const mainEl = document.getElementById("legalease-main-scroll");
    if (mainEl) {
      mainEl.scrollTop = 0;
    }
    window.scrollTo({ top: 0 });
  };

  return (
            <button
              key={tab.id}
              type="button"
              disabled={tab.disabled}
              onClick={() => handleTabChange(tab.id)}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium whitespace-nowrap transition-all ${
                isActive
                  ? "bg-background text-foreground shadow-xs"
                  : "text-muted-foreground hover:text-foreground"
              } ${tab.disabled ? "opacity-45 cursor-not-allowed" : ""}`}
            >
              <Icon className="size-3.5" />
              <span>{tab.label}</span>
              {tab.count !== undefined && (
                <span className="rounded-full bg-muted px-1.5 py-0.5 text-[10px] font-mono tabular-nums text-muted-foreground">
                  {tab.count}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Analyzing Banner */}
      {isAnalyzing && (
        <Card className="flex flex-row items-center gap-3 border-primary/20 bg-accent/30 p-4">
          <Loader2 className="size-4 animate-spin text-foreground" />
          <div className="text-xs">
            <p className="font-medium">Running legal clause extraction and risk audit...</p>
            <p className="text-muted-foreground">
              Identifying parties, obligations, liability caps, and red flags.
            </p>
          </div>
        </Card>
      )}

      {/* Tab Content */}
      {!analysis && (activeTab === "overview" || activeTab === "clauses") ? (
        <Card className="flex flex-col items-center justify-center p-12 text-center space-y-3">
          <FileSearch className="size-8 text-muted-foreground" />
          <div className="space-y-1">
            <h2 className="text-sm font-semibold">Document indexed and ready</h2>
            <p className="text-xs text-muted-foreground max-w-md">
              Run legal analysis to extract clauses, calculate the risk score, and
              identify missing protections.
            </p>
          </div>
          <Button
            onClick={() => runAnalysis(activeDocument.id, false)}
            disabled={isAnalyzing}
            className="mt-2 gap-1.5"
          >
            <Sparkles className="size-4" />
            Run Legal Analysis
          </Button>
        </Card>
      ) : activeTab === "overview" ? (
        <OverviewTab analysis={analysis} />
      ) : activeTab === "clauses" ? (
        <ClausesTab key={activeDocument.id} clauses={analysis?.clauses || []} />
      ) : activeTab === "document" ? (
        <DocumentViewerTab
          key={`${activeDocument.id}-${highlightedSnippet || "default"}`}
          pages={activeDocument.pages || []}
        />
      ) : (
        <ChatTab documentId={activeDocument.id} />
      )}
    </div>
  );
}
