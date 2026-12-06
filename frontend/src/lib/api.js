import axios from "axios";

const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL || "",
  timeout: 120000,
});

export function extractApiError(error, fallback = "Something went wrong. Please try again.") {
  if (error?.response?.data?.detail) {
    return typeof error.response.data.detail === "string"
      ? error.response.data.detail
      : JSON.stringify(error.response.data.detail);
  }
  if (error?.message) {
    return error.message;
  }
  return fallback;
}

export async function getHealth() {
  const { data } = await api.get("/api/health");
  return data;
}

export async function getSettings() {
  const { data } = await api.get("/api/settings");
  return data;
}

export async function updateSettings(payload) {
  const { data } = await api.post("/api/settings", payload);
  return data;
}

export async function listDocuments() {
  const { data } = await api.get("/api/documents");
  return data;
}

export async function getDocument(docId) {
  const { data } = await api.get(`/api/documents/${docId}`);
  return data;
}

export async function uploadDocument(file, onProgress) {
  const formData = new FormData();
  formData.append("file", file);
  const { data } = await api.post("/api/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: (event) => {
      if (onProgress && event.total) {
        onProgress(Math.round((event.loaded * 100) / event.total));
      }
    },
  });
  return data;
}

export async function loadSampleDocument(template) {
  const { data } = await api.post("/api/upload/sample", { template });
  return data;
}

export async function deleteDocument(docId) {
  const { data } = await api.delete(`/api/documents/${docId}`);
  return data;
}

export async function analyzeDocument(docId, forceReanalyze = false) {
  const { data } = await api.post(`/api/analyze/${docId}`, {
    force_reanalyze: forceReanalyze,
  });
  return data;
}

export async function getChatHistory(docId) {
  const { data } = await api.get(`/api/chat/${docId}`);
  return data;
}

export async function sendChatMessage(docId, question) {
  const { data } = await api.post(`/api/chat/${docId}`, { question });
  return data;
}

export async function clearChatHistory(docId) {
  const { data } = await api.delete(`/api/chat/${docId}`);
  return data;
}

export function getExportUrl(docId, format = "markdown") {
  const base = process.env.NEXT_PUBLIC_API_URL || "";
  return `${base}/api/export/${docId}?format=${encodeURIComponent(format)}`;
}
