"use client";

import { useEffect, useState, useCallback } from "react";
import { useParams, useSearchParams, useRouter } from "next/navigation";
import { motion } from "framer-motion";
import {
  Activity, AlertTriangle, Upload, GitBranch,
  Clock, FileText, ChevronLeft, RefreshCw, Download, Loader2,
} from "lucide-react";
import Link from "next/link";
import { api } from "@/lib/api-client";
import { cn, scoreToRiskLevel, riskColors, riskHex, timeAgo, formatAmount } from "@/lib/utils";
import { RiskBadge, RiskGaugeMini } from "@/components/ui/RiskBadge";
import { TransactionTable } from "@/components/transactions/TransactionTable";
import { FundFlowGraph } from "@/components/graph/FundFlowGraph";
import { TimelineChart } from "@/components/timeline/TimelineChart";
import { AlertFeed } from "@/components/dashboard/AlertFeed";
import type { Investigation, Transaction, Alert, GraphData } from "@/types";

const TABS = [
  { id: "overview",     label: "Overview",    icon: Activity },
  { id: "transactions", label: "Transactions", icon: FileText },
  { id: "graph",        label: "Fund Flow",    icon: GitBranch },
  { id: "timeline",     label: "Timeline",     icon: Clock },
  { id: "alerts",       label: "Alerts",       icon: AlertTriangle },
];

// ─── Overview tab ─────────────────────────────────────────────────────────────
function OverviewTab({ investigation, transactions, alerts }: {
  investigation: Investigation;
  transactions: Transaction[];
  alerts: Alert[];
}) {
  const flaggedCount  = transactions.filter(t => t.risk_score >= 60).length;
  const totalCredit   = transactions.reduce((s, t) => s + t.credit, 0);
  const totalDebit    = transactions.reduce((s, t) => s + t.debit, 0);
  const unreadAlerts  = alerts.filter(a => !a.is_read).length;

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
      {/* Risk gauge */}
      <div className="glass rounded-xl p-6 flex flex-col items-center justify-center gap-4">
        <RiskGaugeMini score={investigation.risk_score} size={120} />
        <div className="text-center">
          <p className="text-sm text-muted-foreground">Overall investigation risk</p>
          {investigation.summary && (
            <p className="text-xs text-muted-foreground mt-2 leading-relaxed max-w-xs">
              {investigation.summary}
            </p>
          )}
        </div>
      </div>

      {/* Stats grid */}
      <div className="grid grid-cols-2 gap-3">
        {[
          { label: "Transactions", value: transactions.length, sub: "total parsed" },
          { label: "High-risk", value: flaggedCount, sub: "score ≥ 60", highlight: flaggedCount > 0 },
          { label: "Total credit", value: formatAmount(totalCredit), sub: "received" },
          { label: "Total debit", value: formatAmount(totalDebit), sub: "sent" },
          { label: "Active alerts", value: unreadAlerts, sub: "unread", highlight: unreadAlerts > 0 },
          { label: "Status", value: investigation.status.toUpperCase(), sub: "processing state" },
        ].map(({ label, value, sub, highlight }) => (
          <div key={label} className={cn(
            "glass rounded-xl p-4",
            highlight && "border-risk-high/30"
          )}>
            <p className={cn("text-lg font-bold", highlight && "text-risk-high")}>{value}</p>
            <p className="text-xs font-medium mt-0.5">{label}</p>
            <p className="text-[10px] text-muted-foreground">{sub}</p>
          </div>
        ))}
      </div>

      {/* Alert feed */}
      {alerts.length > 0 && (
        <div className="md:col-span-2">
          <AlertFeed
            alerts={alerts}
            investigationId={investigation.id}
            maxItems={4}
            showHeader
          />
        </div>
      )}
    </div>
  );
}

// ─── Main page ────────────────────────────────────────────────────────────────
export default function InvestigationDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router  = useRouter();

  const [investigation, setInvestigation] = useState<Investigation | null>(null);
  const [transactions,  setTransactions]  = useState<Transaction[]>([]);
  const [alerts,        setAlerts]        = useState<Alert[]>([]);
  const [graphData,     setGraphData]     = useState<{ elements: any; node_count: number; edge_count: number } | null>(null);
  const [activeTab,     setActiveTab]     = useState("overview");
  const [isLoading,     setIsLoading]     = useState(true);
  const [tabLoading,    setTabLoading]    = useState<string | null>(null);
  const [reportLoading, setReportLoading] = useState(false);

  // Initial load
  useEffect(() => {
    const load = async () => {
      try {
        const [invRes, txnRes, alertRes] = await Promise.all([
          api.getInvestigation(id),
          api.listTransactions(id, { limit: 200 }),
          api.listAlerts(id),
        ]);
        setInvestigation(invRes.data);
        setTransactions(txnRes.data?.items ?? txnRes.data ?? []);
        setAlerts(alertRes.data?.items ?? alertRes.data ?? []);
      } catch {
        // investigation may not exist
      } finally {
        setIsLoading(false);
      }
    };
    load();
  }, [id]);

  // Lazy-load graph when tab selected
  const handleTabChange = useCallback(async (tabId: string) => {
    setActiveTab(tabId);
    if (tabId === "graph" && !graphData) {
      setTabLoading("graph");
      try {
        const res = await api.getGraph(id);
        setGraphData(res.data);
      } catch { /* empty graph */ }
      finally { setTabLoading(null); }
    }
  }, [id, graphData]);

  const handleGenerateReport = async () => {
    setReportLoading(true);
    try {
      const res = await api.generateReport(id);
      const { report_id } = res.data;
      // Trigger download
      const dlRes = await api.downloadReport(report_id);
      const blob = new Blob([dlRes.data], { type: "application/pdf" });
      const url  = URL.createObjectURL(blob);
      const a    = document.createElement("a");
      a.href = url;
      a.download = `absa-report-${id.slice(0, 8)}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      alert("Report generation failed. Please try again.");
    } finally {
      setReportLoading(false);
    }
  };

  if (isLoading) {
    return (
      <div className="p-8 space-y-4 animate-pulse max-w-7xl mx-auto">
        <div className="h-6 bg-muted rounded w-1/4" />
        <div className="h-4 bg-muted rounded w-1/3" />
        <div className="grid grid-cols-3 gap-4 mt-8">
          {[...Array(3)].map((_, i) => <div key={i} className="h-32 bg-muted rounded-xl" />)}
        </div>
      </div>
    );
  }

  if (!investigation) {
    return (
      <div className="p-8 text-center text-muted-foreground">
        Investigation not found.{" "}
        <Link href="/dashboard/investigations" className="text-primary hover:underline">Back to list</Link>
      </div>
    );
  }

  const level = scoreToRiskLevel(investigation.risk_score);

  return (
    <div className="p-8 max-w-7xl mx-auto">
      {/* Back */}
      <Link
        href="/dashboard/investigations"
        className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground mb-6 transition-colors"
      >
        <ChevronLeft className="h-4 w-4" />All investigations
      </Link>

      {/* Header */}
      <div className="flex items-start justify-between mb-8 gap-4 flex-wrap">
        <div>
          <div className="flex items-center gap-3 mb-1">
            <h1 className="text-2xl font-bold tracking-tight">{investigation.name}</h1>
            <RiskBadge score={investigation.risk_score} showScore={false} />
          </div>
          {investigation.description && (
            <p className="text-muted-foreground text-sm">{investigation.description}</p>
          )}
          <p className="text-xs text-muted-foreground mt-1">
            Created {timeAgo(investigation.created_at)}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Link
            href={`/dashboard/upload?investigation=${id}`}
            className="flex items-center gap-2 px-4 py-2.5 rounded-lg border border-border text-sm hover:bg-secondary transition-colors"
          >
            <Upload className="h-4 w-4" />Upload
          </Link>
          <button
            onClick={handleGenerateReport}
            disabled={reportLoading}
            className="flex items-center gap-2 px-4 py-2.5 rounded-lg bg-primary text-primary-foreground text-sm font-medium hover:bg-primary/90 disabled:opacity-60 transition-all"
          >
            {reportLoading
              ? <Loader2 className="h-4 w-4 animate-spin" />
              : <Download className="h-4 w-4" />}
            {reportLoading ? "Generating…" : "PDF Report"}
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="glass rounded-xl overflow-hidden">
        <div className="flex border-b border-border overflow-x-auto">
          {TABS.map(({ id: tabId, label, icon: Icon }) => {
            const unreadAlertCount = tabId === "alerts" ? alerts.filter(a => !a.is_read).length : 0;
            return (
              <button
                key={tabId}
                onClick={() => handleTabChange(tabId)}
                className={cn(
                  "flex items-center gap-2 px-5 py-3.5 text-sm font-medium whitespace-nowrap transition-colors border-b-2 -mb-px relative",
                  activeTab === tabId
                    ? "border-primary text-primary"
                    : "border-transparent text-muted-foreground hover:text-foreground"
                )}
              >
                <Icon className="h-4 w-4" />
                {label}
                {unreadAlertCount > 0 && (
                  <span className="absolute top-2 right-2 h-1.5 w-1.5 rounded-full bg-primary" />
                )}
              </button>
            );
          })}
        </div>

        <div className="p-6">
          {activeTab === "overview" && (
            <OverviewTab
              investigation={investigation}
              transactions={transactions}
              alerts={alerts}
            />
          )}

          {activeTab === "transactions" && (
            <TransactionTable transactions={transactions} isLoading={false} />
          )}

          {activeTab === "graph" && (
            <div className="h-[520px] relative">
              {tabLoading === "graph" ? (
                <div className="flex items-center justify-center h-full">
                  <div className="flex flex-col items-center gap-3 text-muted-foreground">
                    <Loader2 className="h-8 w-8 animate-spin text-primary" />
                    <p className="text-sm">Building fund flow graph…</p>
                  </div>
                </div>
              ) : (
                <FundFlowGraph
                  elements={graphData?.elements ?? { nodes: [], edges: [] }}
                  className="h-full"
                />
              )}
            </div>
          )}

          {activeTab === "timeline" && (
            <div>
              <p className="text-sm font-medium mb-4">Transaction volume over time</p>
              <TimelineChart transactions={transactions} />
            </div>
          )}

          {activeTab === "alerts" && (
            <AlertFeed
              alerts={alerts}
              investigationId={id}
              maxItems={50}
              showHeader={false}
            />
          )}
        </div>
      </div>
    </div>
  );
}
