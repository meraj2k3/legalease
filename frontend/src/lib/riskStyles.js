export const RISK_CONFIG = {
  low: {
    label: "Low Risk",
    short: "Low",
    badge:
      "bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800/60",
    dot: "bg-emerald-500",
    stroke: "#10b981",
    text: "text-emerald-600 dark:text-emerald-400",
  },
  medium: {
    label: "Moderate Risk",
    short: "Medium",
    badge:
      "bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800/60",
    dot: "bg-amber-500",
    stroke: "#f59e0b",
    text: "text-amber-600 dark:text-amber-400",
  },
  high: {
    label: "High Risk",
    short: "High",
    badge:
      "bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-950/60 dark:text-rose-300 dark:border-rose-800/60",
    dot: "bg-rose-500",
    stroke: "#f43f5e",
    text: "text-rose-600 dark:text-rose-400",
  },
  critical: {
    label: "Critical Risk",
    short: "Critical",
    badge:
      "bg-red-100 text-red-800 border-red-300 dark:bg-red-950/80 dark:text-red-300 dark:border-red-800/80",
    dot: "bg-red-600",
    stroke: "#dc2626",
    text: "text-red-600 dark:text-red-400",
  },
};

export function getRiskStyle(level) {
  return RISK_CONFIG[level] || RISK_CONFIG.medium;
}

export function formatBytes(bytes) {
  if (!bytes || bytes < 1024) return `${bytes || 0} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function formatShortDate(isoString) {
  if (!isoString) return "";
  try {
    const date = new Date(isoString);
    return date.toLocaleDateString(undefined, {
      month: "short",
      day: "numeric",
    });
  } catch {
    return "";
  }
}
