"use client";

import { useState } from "react";
import { motion } from "framer-motion";
import { Bell, CheckCircle2, AlertTriangle, AlertOctagon, Info } from "lucide-react";
import { cn, timeAgo } from "@/lib/utils";
import type { Alert } from "@/types";

const SEVERITY_CONFIG = {
  critical: { icon: AlertOctagon, color: "text-risk-critical bg-risk-critical", label: "Critical" },
  high:     { icon: AlertTriangle, color: "text-risk-high bg-risk-high", label: "High" },
  medium:   { icon: AlertTriangle, color: "text-risk-medium bg-risk-medium", label: "Medium" },
  low:      { icon: Info, color: "text-risk-low bg-risk-low", label: "Low" },
};

// Demo alerts for UI showcase
const DEMO_ALERTS: Alert[] = [
  {
    id: "1", investigation_id: "", alert_type: "structuring",
    severity: "critical", is_read: false,
    title: "Structuring pattern detected",
    description: "Multiple transactions just below ₹50,000 threshold detected across 3 days. Possible smurfing.",
    created_at: new Date(Date.now() - 3600000).toISOString(),
  },
  {
    id: "2", investigation_id: "", alert_type: "rapid_movement",
    severity: "high", is_read: false,
    title: "Rapid fund movement",
    description: "₹8.5L credited and debited within 6 hours across 4 transactions.",
    created_at: new Date(Date.now() - 7200000).toISOString(),
  },
  {
    id: "3", investigation_id: "", alert_type: "round_amount",
    severity: "medium", is_read: true,
    title: "Unusual round-number frequency",
    description: "78% of transactions are exact round amounts — statistically improbable.",
    created_at: new Date(Date.now() - 86400000).toISOString(),
  },
];

export default function AlertsPage() {
  const [alerts, setAlerts] = useState<Alert[]>(DEMO_ALERTS);
  const [filter, setFilter] = useState<"all" | "unread">("all");

  const markRead = (id: string) => {
    setAlerts((prev) => prev.map((a) => (a.id === id ? { ...a, is_read: true } : a)));
  };

  const markAllRead = () => {
    setAlerts((prev) => prev.map((a) => ({ ...a, is_read: true })));
  };

  const filtered = filter === "unread" ? alerts.filter((a) => !a.is_read) : alerts;
  const unreadCount = alerts.filter((a) => !a.is_read).length;

  return (
    <div className="p-8 max-w-4xl mx-auto">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Alerts</h1>
          <p className="text-muted-foreground mt-1 text-sm">
            {unreadCount} unread alert{unreadCount !== 1 ? "s" : ""}
          </p>
        </div>
        {unreadCount > 0 && (
          <button
            onClick={markAllRead}
            className="flex items-center gap-2 px-4 py-2 rounded-lg border border-border text-sm hover:bg-secondary transition-colors"
          >
            <CheckCircle2 className="h-4 w-4" />
            Mark all read
          </button>
        )}
      </div>

      {/* Filter tabs */}
      <div className="flex gap-1 mb-6 bg-secondary p-1 rounded-lg w-fit">
        {(["all", "unread"] as const).map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={cn(
              "px-4 py-1.5 rounded-md text-sm font-medium transition-colors capitalize",
              filter === f ? "bg-background shadow-sm text-foreground" : "text-muted-foreground hover:text-foreground"
            )}
          >
            {f} {f === "unread" && unreadCount > 0 && `(${unreadCount})`}
          </button>
        ))}
      </div>

      {/* Alerts list */}
      {filtered.length === 0 ? (
        <div className="glass rounded-xl p-16 text-center">
          <Bell className="h-10 w-10 text-muted-foreground mx-auto mb-3" />
          <p className="text-muted-foreground text-sm">No alerts to show.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {filtered.map((alert, i) => {
            const config = SEVERITY_CONFIG[alert.severity];
            const Icon = config.icon;
            return (
              <motion.div
                key={alert.id}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0, transition: { delay: i * 0.05 } }}
                className={cn(
                  "glass rounded-xl p-5 flex gap-4 transition-all",
                  !alert.is_read && "border-l-2 border-l-primary"
                )}
              >
                <div className={cn("p-2 rounded-lg h-fit flex-shrink-0", config.color)}>
                  <Icon className="h-4 w-4" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-start justify-between gap-2">
                    <p className={cn("text-sm font-medium", !alert.is_read && "text-foreground")}>
                      {alert.title}
                    </p>
                    <span className={cn("text-xs px-2 py-0.5 rounded-full flex-shrink-0", config.color)}>
                      {config.label}
                    </span>
                  </div>
                  {alert.description && (
                    <p className="text-xs text-muted-foreground mt-1 leading-relaxed">{alert.description}</p>
                  )}
                  <div className="flex items-center justify-between mt-2">
                    <p className="text-xs text-muted-foreground">{timeAgo(alert.created_at)}</p>
                    {!alert.is_read && (
                      <button
                        onClick={() => markRead(alert.id)}
                        className="text-xs text-primary hover:underline"
                      >
                        Mark as read
                      </button>
                    )}
                  </div>
                </div>
              </motion.div>
            );
          })}
        </div>
      )}
    </div>
  );
}
