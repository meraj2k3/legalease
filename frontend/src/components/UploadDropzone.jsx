"use client";

import { useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { motion } from "framer-motion";
import {
  ArrowRight,
  FileCheck2,
  FileText,
  MessageSquareQuote,
  ShieldAlert,
  Sparkles,
  UploadCloud,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { useLegalStore } from "@/store/useLegalStore";

const SAMPLE_TEMPLATES = [
  {
    id: "saas_msa",
    title: "Enterprise SaaS MSA",
    subtitle: "Auto-renewal, uncapped indemnity & late fees",
    tag: "High Risk",
  },
  {
    id: "mutual_nda",
    title: "Mutual NDA",
    subtitle: "3-year confidentiality, exclusions & non-solicit",
    tag: "Balanced",
  },
  {
    id: "employment",
    title: "Executive Employment",
    subtitle: "IP assignment, 24-month non-compete & arbitration",
    tag: "Restrictive",
  },
];

export function UploadDropzone() {
  const uploadFile = useLegalStore((s) => s.uploadFile);
  const loadSample = useLegalStore((s) => s.loadSample);
  const isUploading = useLegalStore((s) => s.isUploading);
  const isAnalyzing = useLegalStore((s) => s.isAnalyzing);
  const uploadProgress = useLegalStore((s) => s.uploadProgress);

  const busy = isUploading || isAnalyzing;

  const onDrop = useCallback(
    (acceptedFiles) => {
      if (acceptedFiles?.length && !busy) {
        uploadFile(acceptedFiles[0]);
      }
    },
    [busy, uploadFile]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    multiple: false,
    disabled: busy,
    maxSize: 25 * 1024 * 1024,
    accept: {
      "application/pdf": [".pdf"],
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"],
      "text/plain": [".txt"],
      "text/markdown": [".md"],
    },
  });

  return (
    <div className="mx-auto flex w-full max-w-4xl flex-col gap-8 px-4 py-10 sm:px-6 lg:py-14">
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35 }}
        className="space-y-3 text-center"
      >
        <div className="inline-flex items-center gap-1.5 rounded-full border bg-card px-3 py-1 text-xs font-medium text-muted-foreground shadow-2xs">
          <Sparkles className="size-3.5 text-foreground" />
          AI-Powered Legal Document Intelligence
        </div>
        <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">
          Understand every clause before you sign.
        </h1>
        <p className="mx-auto max-w-xl text-sm leading-relaxed text-muted-foreground sm:text-base">
          Upload any contract, NDA, lease, or agreement. LegalEase extracts key
          obligations, scores clause risks, translates legalese, and answers
          questions with exact page citations.
        </p>
      </motion.div>

      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, delay: 0.05 }}
      >
        <div
          {...getRootProps()}
          className={`relative flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed bg-card px-6 py-12 text-center transition-all ${
            isDragActive
              ? "border-primary bg-accent/50 scale-[1.005]"
              : "border-border hover:border-primary/40 hover:bg-muted/25"
          } ${busy ? "pointer-events-none opacity-80" : ""}`}
        >
          <input {...getInputProps()} />

          <div className="mb-4 flex size-12 items-center justify-center rounded-xl border bg-background shadow-xs">
            <UploadCloud className="size-6 text-foreground" />
          </div>

          {busy ? (
            <div className="w-full max-w-sm space-y-3">
              <p className="text-sm font-medium">
                {isAnalyzing
                  ? "Analyzing clauses & risk posture..."
                  : "Uploading and indexing document..."}
              </p>
              <Progress value={isAnalyzing ? 92 : uploadProgress} className="h-1.5" />
              <p className="text-xs text-muted-foreground">
                Extracting pages, chunking provisions, and building vector index
              </p>
            </div>
          ) : (
            <>
              <p className="text-sm font-medium text-foreground sm:text-base">
                {isDragActive
                  ? "Drop your legal document here"
                  : "Drag & drop a contract here, or click to browse"}
              </p>
              <p className="mt-1.5 text-xs text-muted-foreground">
                Supports PDF, DOCX, TXT, and Markdown up to 25 MB
              </p>
              <div className="mt-5 flex flex-wrap items-center justify-center gap-2">
                {["PDF", "DOCX", "TXT", "MD"].map((fmt) => (
                  <Badge key={fmt} variant="secondary" className="font-mono text-[11px]">
                    .{fmt.toLowerCase()}
                  </Badge>
                ))}
              </div>
            </>
          )}
        </div>
      </motion.div>

      {/* Sample Contracts */}
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, delay: 0.1 }}
        className="space-y-3"
      >
        <div className="flex items-center justify-between">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            Or test immediately with a sample agreement
          </h2>
        </div>

        <div className="grid gap-3 sm:grid-cols-3">
          {SAMPLE_TEMPLATES.map((sample) => (
            <Card
              key={sample.id}
              onClick={() => !busy && loadSample(sample.id)}
              className="group cursor-pointer p-4 transition-all hover:ring-foreground/25 hover:shadow-sm"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex size-8 items-center justify-center rounded-lg bg-muted text-foreground">
                  <FileText className="size-4" />
                </div>
                <Badge variant="outline" className="text-[10px]">
                  {sample.tag}
                </Badge>
              </div>
              <div className="mt-3 space-y-1">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-medium">{sample.title}</h3>
                  <ArrowRight className="size-3.5 text-muted-foreground transition-transform group-hover:translate-x-0.5" />
                </div>
                <p className="text-xs text-muted-foreground leading-relaxed">
                  {sample.subtitle}
                </p>
              </div>
            </Card>
          ))}
        </div>
      </motion.div>

      {/* Minimalist 3-column capability strip */}
      <div className="grid gap-4 border-t pt-6 sm:grid-cols-3">
        <div className="flex items-start gap-3">
          <ShieldAlert className="mt-0.5 size-4 shrink-0 text-muted-foreground" />
          <div>
            <p className="text-xs font-medium">Clause Risk Scoring</p>
            <p className="mt-0.5 text-xs text-muted-foreground">
              Spots uncapped liability, auto-renewals, and asymmetric indemnities.
            </p>
          </div>
        </div>
        <div className="flex items-start gap-3">
          <FileCheck2 className="mt-0.5 size-4 shrink-0 text-muted-foreground" />
          <div>
            <p className="text-xs font-medium">Plain-English Summaries</p>
            <p className="mt-0.5 text-xs text-muted-foreground">
              Extracts obligations, key dates, parties, and missing protections.
            </p>
          </div>
        </div>
        <div className="flex items-start gap-3">
          <MessageSquareQuote className="mt-0.5 size-4 shrink-0 text-muted-foreground" />
          <div>
            <p className="text-xs font-medium">Cited RAG Q&amp;A</p>
            <p className="mt-0.5 text-xs text-muted-foreground">
              Ask specific contract questions and jump directly to source pages.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
