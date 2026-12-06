"use client";

import { useState } from "react";
import { CheckCircle2, Cpu, Database, KeyRound } from "lucide-react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { useLegalStore } from "@/store/useLegalStore";

export function SettingsDialog({ open, onOpenChange }) {
  const settings = useLegalStore((s) => s.settings);
  const backendHealthy = useLegalStore((s) => s.backendHealthy);
  const saveSettings = useLegalStore((s) => s.saveSettings);

  const [provider, setProvider] = useState(settings?.provider || "auto");
  const [apiKey, setApiKey] = useState("");
  const [model, setModel] = useState("");
  const [saving, setSaving] = useState(false);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await saveSettings({
        provider,
        api_key: apiKey.trim() ? apiKey.trim() : null,
        model: model.trim() ? model.trim() : null,
      });
      onOpenChange(false);
    } finally {
      setSaving(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Analysis Engine &amp; Backend Status</DialogTitle>
          <DialogDescription>
            LegalEase works out-of-the-box with its Local Legal Engine, or you can
            connect Google Gemini, OpenAI, or Anthropic for generative LLM synthesis.
          </DialogDescription>
        </DialogHeader>

        <div className="grid grid-cols-2 gap-2.5 rounded-xl border bg-muted/40 p-3 text-xs">
          <div className="flex items-center gap-2">
            <Cpu className="size-3.5 text-muted-foreground" />
            <div>
              <p className="text-muted-foreground">Backend API</p>
              <p className="font-medium flex items-center gap-1">
                {backendHealthy ? (
                  <>
                    <CheckCircle2 className="size-3 text-emerald-500" /> Connected
                  </>
                ) : (
                  "Disconnected"
                )}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Database className="size-3.5 text-muted-foreground" />
            <div>
              <p className="text-muted-foreground">Vector Store</p>
              <p className="font-medium">
                {settings?.chroma_ready ? "ChromaDB Ready" : "Unavailable"}
              </p>
            </div>
          </div>
          <div className="col-span-2 flex items-center justify-between border-t pt-2 mt-0.5">
            <span className="text-muted-foreground">Current Model</span>
            <Badge variant="secondary" className="font-mono text-[11px]">
              {settings?.model || "LegalEase Local Engine"}
            </Badge>
          </div>
        </div>

        <form onSubmit={handleSave} className="space-y-4">
          <div className="space-y-1.5">
            <label className="text-xs font-medium">Provider Mode</label>
            <div className="grid grid-cols-5 gap-1.5">
              {[
                { value: "auto", label: "Auto" },
                { value: "local", label: "Local" },
                { value: "gemini", label: "Gemini" },
                { value: "openai", label: "OpenAI" },
                { value: "anthropic", label: "Claude" },
              ].map((opt) => (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => setProvider(opt.value)}
                  className={`rounded-lg border px-2 py-1.5 text-xs font-medium transition-colors ${
                    provider === opt.value
                      ? "border-primary bg-primary text-primary-foreground"
                      : "bg-background hover:bg-muted"
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          {provider !== "local" && (
            <>
              <div className="space-y-1.5">
                <label className="flex items-center gap-1.5 text-xs font-medium">
                  <KeyRound className="size-3.5 text-muted-foreground" />
                  API Key (session only — optional)
                </label>
                <input
                  type="password"
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  placeholder={
                    settings?.has_gemini_key ||
                    settings?.has_openai_key ||
                    settings?.has_anthropic_key
                      ? "•••••••••••••••• (already configured — enter to replace)"
                      : "AIza... (Gemini), sk-... or sk-ant-..."
                  }
                  className="h-9 w-full rounded-lg border bg-background px-3 text-xs outline-none focus:border-ring"
                />
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-medium">Model Override (optional)</label>
                <input
                  type="text"
                  value={model}
                  onChange={(e) => setModel(e.target.value)}
                  placeholder={
                    provider === "anthropic"
                      ? "claude-3-5-sonnet-latest"
                      : provider === "openai"
                      ? "gpt-4o-mini"
                      : "gemini-2.5-flash"
                  }
                  className="h-9 w-full rounded-lg border bg-background px-3 font-mono text-xs outline-none focus:border-ring"
                />
              </div>
            </>
          )}

          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={saving}>
              {saving ? "Saving..." : "Apply Engine Settings"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
