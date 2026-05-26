"use client";

import { motion } from "framer-motion";
import { AlertTriangle, AlertOctagon, Info, ArrowUpRight } from "lucide-react";
import Link from "next/link";
import { cn, timeAgo } from "@/lib/utils";
import type { Alert } from "@/types";

const ICONS = {
  critical: AlertOctagon,
  high: AlertTriangle,
  medium: AlertTriangle,
  low: Info,
};

const COLORS = {
  critical: "text-risk-critical bg-risk-critical",
  high:     "text-risk-high bg-risk-high",
  medium:   "text-risk-medium bg-risk-medium",
  low:      "text-risk-low bg-risk-low",
};

interface AlertFeedProps {
  alerts: Alert[];
  investigationId?: string;
  maxItems?: number;
  showHeader?: boolean;
}

export function AlertFeed({
  alerts,
  investigationId,
  maxItems = 5,
  showHeader = true,
}: AlertFeedProps) {
  const display = alerts.slice(0, maxItems);

  return (
    <div className="glass rounded-xl overflow-hidden">
      {showHeader && (
        <div className="flex items-center justify-between px-5 py-3.5 border-b border-border">
          <h3 className="font-semibold text-sm">Recent Alerts</h3>
          {investigationId && (
            <Link
              href={`/dashboard/investigations/${investigationId}?tab=alerts`}
              className="text-xs text-primary hover:underline flex items-center gap-1"
            >
              View all <ArrowUpRight className="h-3 w-3" />
            </Link>
          )}
        </div>
      )}

      {display.length === 0 ? (
        <div className="px-5 py-8 text-center text-xs text-muted-foreground">
          No alerts generated yet.
        </div>
      ) : (
        <div className="divide-y divide-border">
          {display.map((alert, i) => {
            const sev = alert.severity as keyof typeof ICONS;
            const Icon = ICONS[sev] ?? Info;

            return (
              <motion.div
                key={alert.id}
                initial={{ opacity: 0, x: -8 }}
                animate={{ opacity: 1, x: 0, transition: { delay: i * 0.05 } }}
                className={cn(
                  "flex items-start gap-3 px-5 py-3.5 hover:bg-secondary/30 transition-colors",
                  !alert.is_read && "border-l-2 border-l-primary"
                )}
              >
                <div className={cn("p-1.5 rounded-lg flex-shrink-0 mt-0.5", COLORS[sev])}>
                  <Icon className="h-3 w-3" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-xs font-medium leading-tight truncate">{alert.title}</p>
                  {alert.description && (
                    <p className="text-[10px] text-muted-foreground mt-0.5 line-clamp-2 leading-relaxed">
                      {alert.description}
                    </p>
                  )}
                  <p className="text-[10px] text-muted-foreground mt-1">{timeAgo(alert.created_at)}</p>
                </div>
                {!alert.is_read && (
                  <div className="h-1.5 w-1.5 rounded-full bg-primary flex-shrink-0 mt-1.5" />
                )}
              </motion.div>
            );
          })}
        </div>
      )}
    </div>
  );
}
