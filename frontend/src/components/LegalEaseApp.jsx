"use client";

import { useEffect, useState } from "react";
import { AlertCircle } from "lucide-react";
import { AnalysisWorkspace } from "@/components/AnalysisWorkspace";
import { DocumentSidebar } from "@/components/DocumentSidebar";
import { Navbar } from "@/components/Navbar";
import { SettingsDialog } from "@/components/SettingsDialog";
import { UploadDropzone } from "@/components/UploadDropzone";
import { Button } from "@/components/ui/button";
import { useLegalStore } from "@/store/useLegalStore";

export function LegalEaseApp() {
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);

  const showUploadView = useLegalStore((s) => s.showUploadView);
  const activeDocId = useLegalStore((s) => s.activeDocId);
  const backendHealthy = useLegalStore((s) => s.backendHealthy);
  const checkHealthAndSettings = useLegalStore((s) => s.checkHealthAndSettings);
  const fetchDocuments = useLegalStore((s) => s.fetchDocuments);

  useEffect(() => {
    checkHealthAndSettings();
    fetchDocuments();
  }, [checkHealthAndSettings, fetchDocuments]);

  return (
    <div className="flex h-dvh flex-col overflow-hidden bg-background text-foreground">
      <Navbar
        onOpenMobileSidebar={() => setMobileSidebarOpen(true)}
        onOpenSettings={() => setSettingsOpen(true)}
      />

      {backendHealthy === false && (
        <div className="flex items-center justify-between gap-3 border-b bg-destructive/10 px-4 py-2 text-xs text-destructive lg:px-6">
          <div className="flex items-center gap-2">
            <AlertCircle className="size-4 shrink-0" />
            <span>
              Backend API is unreachable. Start FastAPI on port 8000 (
              <code className="font-mono">uvicorn main:app --reload --port 8000</code>
              ).
            </span>
          </div>
          <Button
            variant="outline"
            size="xs"
            onClick={() => {
              checkHealthAndSettings();
              fetchDocuments();
            }}
          >
            Retry
          </Button>
        </div>
      )}

      <div className="flex flex-1 min-h-0">
        <DocumentSidebar
          mobileOpen={mobileSidebarOpen}
          onCloseMobile={() => setMobileSidebarOpen(false)}
        />

        <main id="legalease-main-scroll" className="flex-1 overflow-y-auto">
          {showUploadView || !activeDocId ? (
            <UploadDropzone />
          ) : (
            <AnalysisWorkspace />
          )}
        </main>
      </div>

      <SettingsDialog
        key={settingsOpen ? "settings-open" : "settings-closed"}
        open={settingsOpen}
        onOpenChange={setSettingsOpen}
      />
    </div>
  );
}
