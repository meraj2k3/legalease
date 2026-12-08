"use client";

import { useEffect, useRef, useState } from "react";
import {
  ArrowUp,
  BookOpen,
  Bot,
  Eraser,
  Loader2,
  Sparkles,
  User,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useLegalStore } from "@/store/useLegalStore";

const SUGGESTED_QUESTIONS = [
  "What are the termination notice requirements and cure periods?",
  "Is liability capped, and what are the carve-outs?",
  "Does this agreement automatically renew?",
  "Summarize payment terms, fees, and late penalties.",
];

function renderFormattedInline(text) {
  const parts = text.split(/(\*\*[^*]+\*\*|\*[^*]+\*)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return (
        <strong key={idx} className="font-semibold text-foreground">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith("*") && part.endsWith("*") && part.length > 2) {
      return (
        <em key={idx} className="italic text-muted-foreground">
          {part.slice(1, -1)}
        </em>
      );
    }
    return <span key={idx}>{part}</span>;
  });
}

function FormattedMessage({ content }) {
  const lines = (content || "").split("\n");
  return (
    <div className="space-y-1.5 text-[13px] leading-relaxed">
      {lines.map((line, idx) => {
        const trimmed = line.trim();
        if (!trimmed) {
          return <div key={idx} className="h-1" />;
        }
        if (trimmed.startsWith("- ") || trimmed.startsWith("• ")) {
          return (
            <div key={idx} className="flex items-start gap-2 pl-1">
              <span className="mt-2 size-1.5 shrink-0 rounded-full bg-foreground/50" />
              <span>{renderFormattedInline(trimmed.slice(2))}</span>
            </div>
          );
        }
        return <p key={idx}>{renderFormattedInline(line)}</p>;
      })}
    </div>
  );
}

export function ChatTab({ documentId }) {
  const [input, setInput] = useState("");
  const messagesViewportRef = useRef(null);

  const chatMessages = useLegalStore((s) => s.chatMessages);
  const isChatting = useLegalStore((s) => s.isChatting);
  const sendQuestion = useLegalStore((s) => s.sendQuestion);
  const clearChat = useLegalStore((s) => s.clearChat);
  const jumpToDocumentPage = useLegalStore((s) => s.jumpToDocumentPage);

  useEffect(() => {
    const el = messagesViewportRef.current;
    if (el) {
      el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
    }
  }, [chatMessages.length, isChatting]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    const q = input.trim();
    if (!q || isChatting) return;
    setInput("");
    await sendQuestion(documentId, q);
  };

  const handleSuggested = async (q) => {
    if (isChatting) return;
    await sendQuestion(documentId, q);
  };

  return (
    <Card className="flex h-[640px] flex-col overflow-hidden p-0">
      {/* Header */}
      <div className="flex items-center justify-between border-b px-5 py-3">
        <div className="flex items-center gap-2">
          <Sparkles className="size-4 text-foreground" />
          <div>
            <p className="text-sm font-semibold">Ask LegalEase</p>
            <p className="text-[11px] text-muted-foreground">
              Retrieval-augmented answers grounded in this document&apos;s indexed clauses
            </p>
          </div>
        </div>
        {chatMessages.length > 0 && (
          <Button
            variant="ghost"
            size="xs"
            onClick={() => clearChat(documentId)}
            disabled={isChatting}
            className="gap-1.5 text-muted-foreground"
          >
            <Eraser className="size-3.5" />
            Clear
          </Button>
        )}
      </div>

      {/* Messages Area */}
      <div
        ref={messagesViewportRef}
        className="flex-1 overflow-y-auto px-5 py-5 space-y-5"
      >
        {chatMessages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center text-center max-w-lg mx-auto space-y-5">
            <div className="flex size-11 items-center justify-center rounded-xl border bg-muted/50">
              <Bot className="size-5 text-foreground" />
            </div>
            <div className="space-y-1.5">
              <h3 className="text-sm font-semibold">
                Ask anything about this agreement
              </h3>
              <p className="text-xs text-muted-foreground leading-relaxed">
                Questions are matched against indexed document chunks with exact page
                references and clickable source excerpts.
              </p>
            </div>
            <div className="grid w-full gap-2 sm:grid-cols-2">
              {SUGGESTED_QUESTIONS.map((q) => (
                <button
                  key={q}
                  type="button"
                  onClick={() => handleSuggested(q)}
                  className="rounded-xl border bg-background p-3 text-left text-xs text-muted-foreground transition-colors hover:border-foreground/30 hover:bg-muted/40 hover:text-foreground"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        ) : (
          chatMessages.map((msg) => {
            const isUser = msg.role === "user";
            return (
              <div
                key={msg.id}
                className={`flex gap-3 ${isUser ? "justify-end" : "justify-start"}`}
              >
                {!isUser && (
                  <div className="mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-lg border bg-muted">
                    <Bot className="size-3.5 text-foreground" />
                  </div>
                )}

                <div
                  className={`max-w-[85%] space-y-2.5 ${
                    isUser
                      ? "rounded-2xl rounded-tr-sm bg-primary px-4 py-2.5 text-primary-foreground"
                      : "rounded-2xl rounded-tl-sm border bg-muted/25 px-4 py-3 text-foreground"
                  }`}
                >
                  {isUser ? (
                    <div className="whitespace-pre-wrap text-[13px] leading-relaxed">
                      {msg.content}
                    </div>
                  ) : (
                    <FormattedMessage content={msg.content} />
                  )}

                  {!isUser && msg.citations?.length > 0 && (
                    <div className="border-t pt-2.5 space-y-1.5">
                      <p className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                        Sources
                      </p>
                      <div className="flex flex-wrap gap-1.5">
                        {msg.citations.map((cit) => (
                          <button
                            key={cit.chunk_id}
                            type="button"
                            onClick={() =>
                              jumpToDocumentPage(
                                cit.page_number,
                                cit.excerpt.slice(0, 50)
                              )
                            }
                            title={cit.excerpt}
                            className="inline-flex items-center gap-1.5 rounded-md border bg-background px-2 py-1 text-[11px] text-muted-foreground transition-colors hover:border-foreground/30 hover:text-foreground"
                          >
                            <BookOpen className="size-3" />
                            <span>
                              Page {cit.page_number} &bull;{" "}
                              {cit.section.length > 26
                                ? cit.section.slice(0, 26) + "..."
                                : cit.section}
                            </span>
                            <Badge variant="secondary" className="px-1 py-0 text-[9px] font-mono">
                              {Math.round((cit.score || 0) * 100)}%
                            </Badge>
                          </button>
                        ))}
                      </div>
                    </div>
                  )}
                </div>

                {isUser && (
                  <div className="mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-lg bg-primary text-primary-foreground">
                    <User className="size-3.5" />
                  </div>
                )}
              </div>
            );
          })
        )}

        {isChatting && (
          <div className="flex items-center gap-3">
            <div className="flex size-7 shrink-0 items-center justify-center rounded-lg border bg-muted">
              <Bot className="size-3.5 text-foreground" />
            </div>
            <div className="inline-flex items-center gap-2 rounded-2xl border bg-muted/25 px-4 py-2.5 text-xs text-muted-foreground">
              <Loader2 className="size-3.5 animate-spin" />
              Searching clauses and drafting cited answer...
            </div>
          </div>
        )}
      </div>

      {/* Input Bar */}
      <form
        onSubmit={handleSubmit}
        className="border-t bg-background p-3 flex items-center gap-2"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask a legal question about this document..."
          disabled={isChatting}
          className="h-10 flex-1 rounded-xl border bg-muted/30 px-3.5 text-xs outline-none transition-colors placeholder:text-muted-foreground focus:border-ring focus:bg-background"
        />
        <Button
          type="submit"
          size="icon"
          disabled={!input.trim() || isChatting}
          className="size-10 rounded-xl"
          aria-label="Send question"
        >
          <ArrowUp className="size-4" />
        </Button>
      </form>
    </Card>
  );
}
