import { create } from "zustand";
import { toast } from "sonner";
import {
  analyzeDocument as apiAnalyzeDocument,
  clearChatHistory as apiClearChatHistory,
  deleteDocument as apiDeleteDocument,
  extractApiError,
  getChatHistory as apiGetChatHistory,
  getDocument as apiGetDocument,
  getHealth as apiGetHealth,
  getSettings as apiGetSettings,
  listDocuments as apiListDocuments,
  loadSampleDocument as apiLoadSampleDocument,
  sendChatMessage as apiSendChatMessage,
  updateSettings as apiUpdateSettings,
  uploadDocument as apiUploadDocument,
} from "@/lib/api";

export const useLegalStore = create((set, get) => ({
  documents: [],
  activeDocId: null,
  activeDocument: null,
  chatMessages: [],
  settings: {
    ai_configured: false,
    provider: "local",
    model: "LegalEase Local Legal Engine",
    chroma_ready: true,
    has_gemini_key: false,
    has_openai_key: false,
    has_anthropic_key: false,
  },
  backendHealthy: null,

  // View state
  activeTab: "overview",
  highlightedPage: null,
  highlightedSnippet: "",
  showUploadView: true,

  // Loading states
  isLoadingList: false,
  isLoadingDoc: false,
  isUploading: false,
  uploadProgress: 0,
  isAnalyzing: false,
  isChatting: false,

  setActiveTab: (tab) => set({ activeTab: tab }),

  openNewUpload: () =>
    set({
      activeDocId: null,
      activeDocument: null,
      chatMessages: [],
      isLoadingDoc: false,
      isAnalyzing: false,
      isChatting: false,
      showUploadView: true,
      highlightedPage: null,
      highlightedSnippet: "",
    }),

  jumpToDocumentPage: (pageNumber, snippet = "") =>
    set({
      activeTab: "document",
      highlightedPage: pageNumber || 1,
      highlightedSnippet: snippet || "",
    }),

  checkHealthAndSettings: async () => {
    try {
      const [health, settings] = await Promise.all([apiGetHealth(), apiGetSettings()]);
      set({
        backendHealthy: health?.status === "ok",
        settings,
      });
    } catch {
      set({ backendHealthy: false });
    }
  },

  fetchDocuments: async () => {
    set({ isLoadingList: true });
    try {
      const docs = await apiListDocuments();
      set({ documents: docs, isLoadingList: false });
    } catch (error) {
      set({ isLoadingList: false });
      toast.error(extractApiError(error, "Could not connect to LegalEase backend."));
    }
  },

  selectDocument: async (docId) => {
    set({
      activeDocId: docId,
      activeDocument: null,
      chatMessages: [],
      showUploadView: false,
      isLoadingDoc: true,
      isAnalyzing: false,
      isChatting: false,
      highlightedPage: null,
      highlightedSnippet: "",
    });
    try {
      const [detail, chatRes] = await Promise.all([
        apiGetDocument(docId),
        apiGetChatHistory(docId),
      ]);
      if (get().activeDocId !== docId) return;
      set({
        activeDocument: detail,
        chatMessages: chatRes?.messages || [],
        isLoadingDoc: false,
        activeTab: detail?.analysis ? "overview" : "document",
      });
    } catch (error) {
      if (get().activeDocId === docId) {
        set({
          activeDocId: null,
          activeDocument: null,
          chatMessages: [],
          isLoadingDoc: false,
          showUploadView: true,
        });
        toast.error(extractApiError(error, "Failed to load document."));
      }
    }
  },

  uploadFile: async (file) => {
    set({ isUploading: true, uploadProgress: 5 });
    try {
      const res = await apiUploadDocument(file, (pct) => {
        set({ uploadProgress: Math.max(10, Math.min(95, pct)) });
      });
      set({ uploadProgress: 100, isUploading: false });
      toast.success(res.message || "Document uploaded and indexed.");

      const docId = res.document.id;
      await get().fetchDocuments();
      await get().selectDocument(docId);
      await get().runAnalysis(docId, false);
    } catch (error) {
      set({ isUploading: false, uploadProgress: 0 });
      toast.error(extractApiError(error, "Upload failed."));
    }
  },

  loadSample: async (template) => {
    set({ isUploading: true, uploadProgress: 55 });
    try {
      const res = await apiLoadSampleDocument(template);
      set({ uploadProgress: 100, isUploading: false });
      toast.success(res.message || "Sample contract ready.");

      const docId = res.document.id;
      await get().fetchDocuments();
      await get().selectDocument(docId);
      await get().runAnalysis(docId, false);
    } catch (error) {
      set({ isUploading: false, uploadProgress: 0 });
      toast.error(extractApiError(error, "Failed to load sample document."));
    }
  },

  runAnalysis: async (docId, forceReanalyze = false) => {
    if (!docId || get().activeDocId !== docId) return;
    set({ isAnalyzing: true });
    try {
      const analysis = await apiAnalyzeDocument(docId, forceReanalyze);
      set((state) => ({
        isAnalyzing: state.activeDocId === docId ? false : state.isAnalyzing,
        ...(state.activeDocId === docId ? { activeTab: "overview" } : {}),
        activeDocument:
          state.activeDocument?.id === docId
            ? {
                ...state.activeDocument,
                status: "analyzed",
                analysis_mode: analysis.analysis_mode,
                overall_risk_score: analysis.overall_risk_score,
                overall_risk_level: analysis.overall_risk_level,
                document_type: analysis.document_type,
                analysis,
              }
            : state.activeDocument,
        documents: state.documents.map((d) =>
          d.id === docId
            ? {
                ...d,
                status: "analyzed",
                analysis_mode: analysis.analysis_mode,
                overall_risk_score: analysis.overall_risk_score,
                overall_risk_level: analysis.overall_risk_level,
                document_type: analysis.document_type,
              }
            : d
        ),
      }));
      toast.success("Legal analysis complete.");
    } catch (error) {
      if (get().activeDocId === docId) {
        set({ isAnalyzing: false });
      }
      toast.error(extractApiError(error, "Analysis failed."));
    }
  },

  sendQuestion: async (docId, question) => {
    const clean = question.trim();
    if (!docId || !clean || get().activeDocId !== docId) return;

    const optimisticUserMsg = {
      id: `temp-${Date.now()}`,
      document_id: docId,
      role: "user",
      content: clean,
      citations: [],
      mode: "user",
      created_at: new Date().toISOString(),
    };

    set((state) => ({
      isChatting: true,
      chatMessages: [...state.chatMessages, optimisticUserMsg],
    }));

    try {
      const assistantMsg = await apiSendChatMessage(docId, clean);
      set((state) => ({
        ...(state.activeDocId === docId
          ? {
              isChatting: false,
              chatMessages: [...state.chatMessages, assistantMsg],
            }
          : {}),
      }));
    } catch (error) {
      if (get().activeDocId === docId) {
        set((state) => ({
          isChatting: false,
          chatMessages: state.chatMessages.filter((message) => message.id !== optimisticUserMsg.id),
        }));
        toast.error(extractApiError(error, "Failed to get answer."));
      }
    }
  },

  clearChat: async (docId) => {
    if (!docId || get().activeDocId !== docId || get().isChatting) return;
    try {
      await apiClearChatHistory(docId);
      if (get().activeDocId === docId) {
        set({ chatMessages: [] });
        toast.success("Conversation cleared.");
      }
    } catch (error) {
      if (get().activeDocId === docId) {
        toast.error(extractApiError(error, "Could not clear chat."));
      }
    }
  },

  removeDocument: async (docId) => {
    try {
      await apiDeleteDocument(docId);
      const { activeDocId } = get();
      set((state) => ({
        documents: state.documents.filter((d) => d.id !== docId),
        ...(activeDocId === docId
          ? {
              activeDocId: null,
              activeDocument: null,
              chatMessages: [],
              isLoadingDoc: false,
              isAnalyzing: false,
              isChatting: false,
              showUploadView: true,
            }
          : {}),
      }));
      toast.success("Document removed.");
    } catch (error) {
      toast.error(extractApiError(error, "Failed to delete document."));
    }
  },

  saveSettings: async (payload) => {
    try {
      const updated = await apiUpdateSettings(payload);
      set({ settings: updated });
      toast.success(`Active engine: ${updated.model}`);
      return updated;
    } catch (error) {
      toast.error(extractApiError(error, "Failed to update settings."));
      throw error;
    }
  },
}));
