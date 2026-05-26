import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

// ─── ShadCN utility ───────────────────────────────────────────────────────────

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

// ─── Risk helpers ─────────────────────────────────────────────────────────────

export type RiskLevel = "clean" | "low" | "medium" | "high" | "critical";

export function scoreToRiskLevel(score: number): RiskLevel {
  if (score >= 80) return "critical";
  if (score >= 60) return "high";
  if (score >= 40) return "medium";
  if (score >= 20) return "low";
  return "clean";
}

export const riskColors: Record<RiskLevel, string> = {
  clean:    "text-risk-clean bg-risk-clean",
  low:      "text-risk-low bg-risk-low",
  medium:   "text-risk-medium bg-risk-medium",
  high:     "text-risk-high bg-risk-high",
  critical: "text-risk-critical bg-risk-critical",
};

export const riskHex: Record<RiskLevel, string> = {
  clean:    "#22c55e",
  low:      "#84cc16",
  medium:   "#f59e0b",
  high:     "#f97316",
  critical: "#ef4444",
};

// ─── Number formatters ────────────────────────────────────────────────────────

export function formatCurrency(value: number, currency = "INR"): string {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency,
    maximumFractionDigits: 2,
  }).format(value);
}

export function formatAmount(value: number): string {
  if (Math.abs(value) >= 1_00_00_000) return `₹${(value / 1_00_00_000).toFixed(2)}Cr`;
  if (Math.abs(value) >= 1_00_000) return `₹${(value / 1_00_000).toFixed(2)}L`;
  if (Math.abs(value) >= 1_000) return `₹${(value / 1_000).toFixed(1)}K`;
  return `₹${value.toFixed(2)}`;
}

export function formatNumber(n: number): string {
  return new Intl.NumberFormat("en-IN").format(n);
}

// ─── Date formatters ──────────────────────────────────────────────────────────

export function formatDate(dateStr: string | null | undefined): string {
  if (!dateStr) return "—";
  return new Date(dateStr).toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

export function formatDateTime(dateStr: string | null | undefined): string {
  if (!dateStr) return "—";
  return new Date(dateStr).toLocaleString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function timeAgo(dateStr: string): string {
  const diff = Date.now() - new Date(dateStr).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return "just now";
  if (mins < 60) return `${mins}m ago`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  return `${days}d ago`;
}

// ─── Status helpers ───────────────────────────────────────────────────────────

export const statusColors: Record<string, string> = {
  pending:    "text-muted-foreground bg-muted",
  processing: "text-primary bg-primary/10",
  complete:   "text-risk-clean bg-risk-clean",
  failed:     "text-destructive bg-destructive/10",
};

// ─── File helpers ─────────────────────────────────────────────────────────────

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function getFileTypeIcon(filename: string): string {
  const ext = filename.split(".").pop()?.toLowerCase();
  const map: Record<string, string> = {
    pdf: "📄", png: "🖼️", jpg: "🖼️", jpeg: "🖼️", tiff: "🖼️",
    csv: "📊", xlsx: "📊", xls: "📊",
  };
  return map[ext ?? ""] ?? "📎";
}
