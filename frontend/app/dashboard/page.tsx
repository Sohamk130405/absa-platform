"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  FolderSearch, AlertTriangle, TrendingUp, FileText,
  ArrowUpRight, ArrowDownRight, Activity,
} from "lucide-react";
import { useAuthStore } from "@/store/auth";
import { api } from "@/lib/api-client";
import { formatAmount, timeAgo, scoreToRiskLevel, riskColors } from "@/lib/utils";
import { cn } from "@/lib/utils";
import type { Investigation, Alert } from "@/types";
import Link from "next/link";

const cardVariants = {
  hidden: { opacity: 0, y: 20 },
  show: (i: number) => ({ opacity: 1, y: 0, transition: { delay: i * 0.08, duration: 0.35 } }),
};

function StatCard({
  icon: Icon, label, value, sub, color, index,
}: {
  icon: React.ElementType; label: string; value: string | number;
  sub?: string; color: string; index: number;
}) {
  return (
    <motion.div
      custom={index}
      variants={cardVariants}
      initial="hidden"
      animate="show"
      className="glass rounded-xl p-5 flex items-start gap-4"
    >
      <div className={cn("p-2.5 rounded-lg", color)}>
        <Icon className="h-5 w-5" />
      </div>
      <div>
        <p className="text-2xl font-bold tracking-tight">{value}</p>
        <p className="text-sm text-muted-foreground mt-0.5">{label}</p>
        {sub && <p className="text-xs text-muted-foreground mt-1">{sub}</p>}
      </div>
    </motion.div>
  );
}

function RiskBadge({ score }: { score: number }) {
  const level = scoreToRiskLevel(score);
  return (
    <span className={cn("px-2 py-0.5 rounded-full text-xs font-medium", riskColors[level])}>
      {level.toUpperCase()}
    </span>
  );
}

export default function DashboardPage() {
  const { user } = useAuthStore();
  const [investigations, setInvestigations] = useState<Investigation[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const res = await api.listInvestigations({ limit: 10 });
        setInvestigations(res.data);
      } catch {
        // demo graceful degradation
      } finally {
        setIsLoading(false);
      }
    };
    load();
  }, []);

  const totalInvestigations = investigations.length;
  const activeInvestigations = investigations.filter((i) => i.status === "processing").length;
  const highRisk = investigations.filter((i) => i.risk_score >= 60).length;
  const complete = investigations.filter((i) => i.status === "complete").length;

  return (
    <div className="p-8 max-w-7xl mx-auto">
      {/* Header */}
      <div className="mb-8">
        <motion.h1
          initial={{ opacity: 0, x: -12 }}
          animate={{ opacity: 1, x: 0 }}
          className="text-2xl font-bold tracking-tight"
        >
          Welcome back, {user?.full_name?.split(" ")[0]}
        </motion.h1>
        <motion.p
          initial={{ opacity: 0 }}
          animate={{ opacity: 1, transition: { delay: 0.1 } }}
          className="text-muted-foreground mt-1"
        >
          Financial intelligence overview
        </motion.p>
      </div>

      {/* Stat cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatCard index={0} icon={FolderSearch} label="Total investigations"
          value={totalInvestigations} color="bg-primary/10 text-primary" />
        <StatCard index={1} icon={Activity} label="Active processing"
          value={activeInvestigations} color="bg-risk-medium/10 text-risk-medium" />
        <StatCard index={2} icon={AlertTriangle} label="High-risk cases"
          value={highRisk} color="bg-risk-critical/10 text-risk-critical" />
        <StatCard index={3} icon={FileText} label="Complete"
          value={complete} color="bg-risk-clean/10 text-risk-clean" />
      </div>

      {/* Recent investigations */}
      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0, transition: { delay: 0.35 } }}
        className="glass rounded-xl"
      >
        <div className="flex items-center justify-between px-6 py-4 border-b border-border">
          <h2 className="font-semibold">Recent Investigations</h2>
          <Link
            href="/dashboard/investigations"
            className="text-xs text-primary hover:underline flex items-center gap-1"
          >
            View all <ArrowUpRight className="h-3 w-3" />
          </Link>
        </div>

        {isLoading ? (
          <div className="divide-y divide-border">
            {[...Array(4)].map((_, i) => (
              <div key={i} className="px-6 py-4 animate-pulse flex items-center gap-4">
                <div className="h-4 bg-muted rounded w-1/3" />
                <div className="h-4 bg-muted rounded w-16 ml-auto" />
              </div>
            ))}
          </div>
        ) : investigations.length === 0 ? (
          <div className="px-6 py-12 text-center text-muted-foreground text-sm">
            No investigations yet.{" "}
            <Link href="/dashboard/investigations" className="text-primary hover:underline">
              Create one
            </Link>
          </div>
        ) : (
          <div className="divide-y divide-border">
            {investigations.slice(0, 6).map((inv, i) => (
              <motion.div
                key={inv.id}
                initial={{ opacity: 0, x: -8 }}
                animate={{ opacity: 1, x: 0, transition: { delay: 0.4 + i * 0.05 } }}
              >
                <Link href={`/dashboard/investigations/${inv.id}`}>
                  <div className="px-6 py-4 flex items-center gap-4 hover:bg-secondary/50 transition-colors group">
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium truncate group-hover:text-primary transition-colors">
                        {inv.name}
                      </p>
                      <p className="text-xs text-muted-foreground mt-0.5">
                        {timeAgo(inv.created_at)}
                      </p>
                    </div>
                    <RiskBadge score={inv.risk_score} />
                    <span className={cn(
                      "text-xs px-2 py-0.5 rounded-full",
                      inv.status === "complete" ? "bg-risk-clean/10 text-risk-clean" :
                      inv.status === "processing" ? "bg-primary/10 text-primary" :
                      inv.status === "failed" ? "bg-destructive/10 text-destructive" :
                      "bg-muted text-muted-foreground"
                    )}>
                      {inv.status}
                    </span>
                    <ArrowUpRight className="h-4 w-4 text-muted-foreground group-hover:text-primary transition-colors" />
                  </div>
                </Link>
              </motion.div>
            ))}
          </div>
        )}
      </motion.div>
    </div>
  );
}
