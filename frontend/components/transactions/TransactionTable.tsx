"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  ArrowUpDown, ArrowUp, ArrowDown, ChevronDown, Filter,
  AlertTriangle, TrendingDown, TrendingUp,
} from "lucide-react";
import {
  cn, formatAmount, formatDate, scoreToRiskLevel, riskColors,
} from "@/lib/utils";
import type { Transaction } from "@/types";

type SortKey = "txn_date" | "debit" | "credit" | "risk_score";
type SortDir = "asc" | "desc";

interface Props {
  transactions: Transaction[];
  isLoading?: boolean;
}

function RiskBadge({ score }: { score: number }) {
  const level = scoreToRiskLevel(score);
  return (
    <span className={cn("inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium", riskColors[level])}>
      {score >= 60 && <AlertTriangle className="h-3 w-3" />}
      {score.toFixed(0)}
    </span>
  );
}

function FlagPills({ flags }: { flags: Transaction["flags"] }) {
  if (!flags.length) return null;
  return (
    <div className="flex flex-wrap gap-1 mt-1">
      {flags.map((f) => (
        <span
          key={f.id}
          className={cn(
            "px-1.5 py-0.5 rounded text-[10px] font-medium",
            f.severity === "critical" ? "bg-risk-critical text-risk-critical" :
            f.severity === "high"     ? "bg-risk-high text-risk-high" :
            f.severity === "medium"   ? "bg-risk-medium text-risk-medium" :
                                        "bg-risk-low text-risk-low"
          )}
        >
          {f.flag_type.replace(/_/g, " ")}
        </span>
      ))}
    </div>
  );
}

export function TransactionTable({ transactions, isLoading }: Props) {
  const [sortKey, setSortKey] = useState<SortKey>("txn_date");
  const [sortDir, setSortDir] = useState<SortDir>("desc");
  const [minRisk, setMinRisk] = useState(0);
  const [channelFilter, setChannelFilter] = useState("ALL");
  const [showFilters, setShowFilters] = useState(false);

  const CHANNELS = ["ALL", "NEFT", "RTGS", "IMPS", "UPI", "CASH", "CHEQUE", "ATM", "OTHER"];

  const handleSort = (key: SortKey) => {
    if (sortKey === key) setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    else { setSortKey(key); setSortDir("desc"); }
  };

  const SortIcon = ({ col }: { col: SortKey }) => {
    if (sortKey !== col) return <ArrowUpDown className="h-3 w-3 text-muted-foreground" />;
    return sortDir === "asc"
      ? <ArrowUp className="h-3 w-3 text-primary" />
      : <ArrowDown className="h-3 w-3 text-primary" />;
  };

  const filtered = transactions
    .filter((t) => t.risk_score >= minRisk)
    .filter((t) => channelFilter === "ALL" || t.channel === channelFilter);

  const sorted = [...filtered].sort((a, b) => {
    let av: any = a[sortKey], bv: any = b[sortKey];
    if (sortKey === "txn_date") { av = av ? new Date(av).getTime() : 0; bv = bv ? new Date(bv).getTime() : 0; }
    if (av < bv) return sortDir === "asc" ? -1 : 1;
    if (av > bv) return sortDir === "asc" ? 1 : -1;
    return 0;
  });

  return (
    <div>
      {/* Toolbar */}
      <div className="flex items-center justify-between mb-3">
        <p className="text-sm text-muted-foreground">
          {filtered.length} transaction{filtered.length !== 1 ? "s" : ""}
          {filtered.length < transactions.length && ` (filtered from ${transactions.length})`}
        </p>
        <button
          onClick={() => setShowFilters((v) => !v)}
          className={cn(
            "flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs border transition-colors",
            showFilters ? "bg-primary/10 border-primary/30 text-primary" : "border-border hover:bg-secondary"
          )}
        >
          <Filter className="h-3.5 w-3.5" />
          Filter
          <ChevronDown className={cn("h-3 w-3 transition-transform", showFilters && "rotate-180")} />
        </button>
      </div>

      {/* Filter panel */}
      <AnimatePresence>
        {showFilters && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            className="overflow-hidden"
          >
            <div className="glass rounded-xl p-4 mb-3 flex flex-wrap gap-4">
              <div>
                <label className="text-xs text-muted-foreground mb-1.5 block">Min risk score</label>
                <div className="flex items-center gap-2">
                  <input
                    type="range" min={0} max={100} step={10}
                    value={minRisk}
                    onChange={(e) => setMinRisk(Number(e.target.value))}
                    className="w-32 accent-primary"
                  />
                  <span className="text-xs font-medium w-6">{minRisk}</span>
                </div>
              </div>
              <div>
                <label className="text-xs text-muted-foreground mb-1.5 block">Channel</label>
                <div className="flex flex-wrap gap-1">
                  {CHANNELS.map((ch) => (
                    <button
                      key={ch}
                      onClick={() => setChannelFilter(ch)}
                      className={cn(
                        "px-2 py-0.5 rounded text-xs transition-colors",
                        channelFilter === ch ? "bg-primary text-primary-foreground" : "bg-secondary hover:bg-secondary/80"
                      )}
                    >
                      {ch}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Table */}
      <div className="rounded-xl overflow-hidden border border-border">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-secondary/50">
                {[
                  { key: "txn_date", label: "Date" },
                  { key: null, label: "Description" },
                  { key: "debit", label: "Debit" },
                  { key: "credit", label: "Credit" },
                  { key: null, label: "Channel" },
                  { key: "risk_score", label: "Risk" },
                ].map(({ key, label }) => (
                  <th
                    key={label}
                    className={cn(
                      "px-4 py-3 text-left text-xs font-medium text-muted-foreground",
                      key && "cursor-pointer hover:text-foreground select-none"
                    )}
                    onClick={() => key && handleSort(key as SortKey)}
                  >
                    <span className="flex items-center gap-1.5">
                      {label}
                      {key && <SortIcon col={key as SortKey} />}
                    </span>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {isLoading ? (
                [...Array(8)].map((_, i) => (
                  <tr key={i}>
                    {[...Array(6)].map((_, j) => (
                      <td key={j} className="px-4 py-3">
                        <div className="h-4 bg-muted rounded animate-pulse" />
                      </td>
                    ))}
                  </tr>
                ))
              ) : sorted.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-12 text-center text-muted-foreground text-xs">
                    No transactions match the current filters.
                  </td>
                </tr>
              ) : (
                sorted.map((txn, i) => (
                  <motion.tr
                    key={txn.id}
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1, transition: { delay: Math.min(i * 0.02, 0.4) } }}
                    className="hover:bg-secondary/30 transition-colors group"
                  >
                    <td className="px-4 py-3 text-xs text-muted-foreground whitespace-nowrap">
                      {formatDate(txn.txn_date)}
                    </td>
                    <td className="px-4 py-3 max-w-xs">
                      <p className="text-xs truncate">{txn.description || "—"}</p>
                      {txn.counterparty_name && (
                        <p className="text-[10px] text-muted-foreground mt-0.5 truncate">
                          → {txn.counterparty_name}
                        </p>
                      )}
                      <FlagPills flags={txn.flags} />
                    </td>
                    <td className="px-4 py-3 text-xs text-right whitespace-nowrap">
                      {txn.debit > 0 ? (
                        <span className="flex items-center justify-end gap-1 text-red-400">
                          <TrendingDown className="h-3 w-3" />
                          {formatAmount(txn.debit)}
                        </span>
                      ) : "—"}
                    </td>
                    <td className="px-4 py-3 text-xs text-right whitespace-nowrap">
                      {txn.credit > 0 ? (
                        <span className="flex items-center justify-end gap-1 text-green-400">
                          <TrendingUp className="h-3 w-3" />
                          {formatAmount(txn.credit)}
                        </span>
                      ) : "—"}
                    </td>
                    <td className="px-4 py-3">
                      {txn.channel ? (
                        <span className="px-1.5 py-0.5 rounded bg-secondary text-[10px] font-medium">
                          {txn.channel}
                        </span>
                      ) : "—"}
                    </td>
                    <td className="px-4 py-3">
                      <RiskBadge score={txn.risk_score} />
                    </td>
                  </motion.tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
