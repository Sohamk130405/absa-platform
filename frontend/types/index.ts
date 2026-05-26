// ─── User ────────────────────────────────────────────────────────────────────

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: "admin" | "investigator" | "analyst";
  is_active: boolean;
  created_at: string;
}

// ─── Investigation ────────────────────────────────────────────────────────────

export type InvestigationStatus = "pending" | "processing" | "complete" | "failed";

export interface Investigation {
  id: string;
  name: string;
  description?: string;
  status: InvestigationStatus;
  risk_score: number;
  summary?: string;
  created_at: string;
  updated_at: string;
}

// ─── Statement ────────────────────────────────────────────────────────────────

export type FileType = "pdf" | "image" | "csv" | "excel";

export interface Statement {
  id: string;
  investigation_id: string;
  filename: string;
  original_filename: string;
  file_type: FileType;
  file_size_bytes: number;
  bank_detected?: string;
  page_count: number;
  transaction_count: number;
  parsed_at?: string;
  created_at: string;
}

// ─── Account ──────────────────────────────────────────────────────────────────

export interface Account {
  id: string;
  investigation_id: string;
  account_number?: string;
  account_holder?: string;
  bank_name?: string;
  ifsc_code?: string;
  account_type?: string;
  total_credit: number;
  total_debit: number;
  risk_score: number;
}

// ─── Transaction ──────────────────────────────────────────────────────────────

export type FlagSeverity = "low" | "medium" | "high" | "critical";
export type TransactionChannel = "NEFT" | "RTGS" | "IMPS" | "UPI" | "CASH" | "CHEQUE" | "ATM" | "ONLINE" | "OTHER";

export interface TransactionFlag {
  id: string;
  flag_type: string;
  severity: FlagSeverity;
  confidence: number;
  rule_id?: string;
  description?: string;
}

export interface Transaction {
  id: string;
  statement_id: string;
  account_id?: string;
  txn_date?: string;
  value_date?: string;
  description?: string;
  debit: number;
  credit: number;
  balance?: number;
  counterparty_name?: string;
  counterparty_account?: string;
  transaction_type?: string;
  reference?: string;
  channel?: TransactionChannel;
  risk_score: number;
  flags: TransactionFlag[];
}

// ─── Alert ────────────────────────────────────────────────────────────────────

export interface Alert {
  id: string;
  investigation_id: string;
  alert_type: string;
  severity: FlagSeverity;
  title: string;
  description?: string;
  is_read: boolean;
  created_at: string;
}

// ─── Graph ────────────────────────────────────────────────────────────────────

export interface GraphNode {
  id: string;
  label: string;
  account_holder?: string;
  bank_name?: string;
  risk_score: number;
  total_credit: number;
  total_debit: number;
  transaction_count: number;
}

export interface GraphEdge {
  id: string;
  source: string;
  target: string;
  amount: number;
  transaction_count: number;
  first_seen?: string;
  last_seen?: string;
  channel?: string;
}

export interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

// ─── Pagination ───────────────────────────────────────────────────────────────

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}
