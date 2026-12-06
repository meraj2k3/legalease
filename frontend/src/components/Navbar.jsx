"use client";

import { useState } from "react";
import { useTheme } from "next-themes";
import {
  Download,
  FileCode2,
  FileSpreadsheet,
  FileText,
  Menu,
  Moon,
  Scale,
  Settings2,
  Sparkles,
  Sun,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { getExportUrl } from "@/lib/api";
import { useLegalStore } from "@/store/useLegalStore";

export function Navbar({ onOpenMobileSidebar, onOpenSettings }) {
  const { resolvedTheme, setTheme } = useTheme();
  const [exportOpen, setExportOpen] = useState(false);

  const activeDocument = useLegalStore((s) => s.activeDocument);
  const backendHealthy = useLegalStore((s) => s.backendHealthy);
  const settings = useLegalStore((s) => s.settings);

  const canExport = Boolean(activeDocument?.analysis);

  const handleExport = (format) => {
    if (!activeDocument?.id) return;
    setExportOpen(false);
    const url = getExportUrl(activeDocument.id, format);
    window.open(url, "_blank", "noopener,noreferrer");
  };

  return (
    <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b bg-background/85 px-4 backdrop-blur-md lg:px-6">
      <div className="flex items-center gap-3 min-w-0">
        <Button
          variant="ghost"
          size="icon-sm"
          className="lg:hidden"
          onClick={onOpenMobileSidebar}
          aria-label="Open documents drawer"
        >
          <Menu className="size-4" />
        </Button>

        <div className="flex items-center gap-2.5">
          <div className="flex size-8 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-xs">
            <Scale className="size-4" />
          </div>
          <div className="flex items-baseline gap-2 whitespace-nowrap">
            <span className="text-sm font-semibold tracking-tight">LegalEase</span>
            <span className="hidden text-xs text-muted-foreground xl:inline">
              Legal Intelligence
            </span>
          </div>
        </div>

        {activeDocument && (
          <div className="hidden items-center gap-2 pl-3 ml-1 border-l md:flex min-w-0">
            <span className="truncate max-w-[180px] lg:max-w-[260px] xl:max-w-[340px] text-xs font-medium text-foreground">
              {activeDocument.filename}
            </span>
            <Badge variant="secondary" className="text-[10px] font-mono shrink-0">
              {activeDocument.file_type}
            </Badge>
          </div>
        )}
      </div>

      <div className="flex items-center gap-2 shrink-0">
        {/* Backend & Engine Pill */}
        <button
          type="button"
          onClick={onOpenSettings}
          className="hidden sm:inline-flex items-center gap-2 whitespace-nowrap rounded-full border bg-card px-3 py-1 text-xs text-muted-foreground transition-colors hover:bg-muted/60 hover:text-foreground"
          title="Configure AI Engine & View Status"
        >
          <span
            className={`size-2 rounded-full ${
              backendHealthy === true
                ? "bg-emerald-500"
                : backendHealthy === false
                ? "bg-rose-500"
                : "bg-amber-400 animate-pulse"
            }`}
          />
          <Sparkles className="size-3 text-muted-foreground" />
          <span className="font-medium text-foreground">
            {settings?.ai_configured ? settings.provider.toUpperCase() : "Local Engine"}
          </span>
        </button>

        {/* Export Dropdown */}
        {canExport && (
          <div className="relative">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setExportOpen((v) => !v)}
              className="gap-1.5"
            >
              <Download className="size-3.5" />
              <span className="hidden sm:inline">Export</span>
            </Button>
            {exportOpen && (
              <>
                <div
                  className="fixed inset-0 z-40"
                  onClick={() => setExportOpen(false)}
                />
                <div className="absolute right-0 z-50 mt-1.5 w-52 rounded-xl border bg-popover p-1.5 text-popover-foreground shadow-lg">
                  <p className="px-2.5 py-1 text-[11px] font-medium text-muted-foreground">
                    Download Audit Report
                  </p>
                  <button
                    type="button"
                    onClick={() => handleExport("markdown")}
                    className="flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-xs hover:bg-muted transition-colors"
                  >
                    <FileText className="size-3.5 text-muted-foreground" />
                    Markdown Report (.md)
                  </button>
                  <button
                    type="button"
                    onClick={() => handleExport("docx")}
                    className="flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-xs hover:bg-muted transition-colors"
                  >
                    <FileSpreadsheet className="size-3.5 text-muted-foreground" />
                    Word Document (.docx)
                  </button>
                  <button
                    type="button"
                    onClick={() => handleExport("html")}
                    className="flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-xs hover:bg-muted transition-colors"
                  >
                    <FileText className="size-3.5 text-muted-foreground" />
                    Printable HTML (.html)
                  </button>
                  <button
                    type="button"
                    onClick={() => handleExport("json")}
                    className="flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-xs hover:bg-muted transition-colors"
                  >
                    <FileCode2 className="size-3.5 text-muted-foreground" />
                    Structured JSON (.json)
                  </button>
                </div>
              </>
            )}
          </div>
        )}

        <Button
          variant="ghost"
          size="icon-sm"
          onClick={onOpenSettings}
          aria-label="Engine Settings"
          title="Engine & API Settings"
        >
          <Settings2 className="size-4" />
        </Button>

        <Button
          variant="ghost"
          size="icon-sm"
          onClick={() => setTheme(resolvedTheme === "dark" ? "light" : "dark")}
          aria-label="Toggle theme"
          title="Toggle Light/Dark Theme"
        >
          <Sun className="size-4 rotate-0 scale-100 transition-all dark:-rotate-90 dark:scale-0" />
          <Moon className="absolute size-4 rotate-90 scale-0 transition-all dark:rotate-0 dark:scale-100" />
        </Button>
      </div>
    </header>
  );
}
