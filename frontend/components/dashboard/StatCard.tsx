"use client";

import { motion } from "framer-motion";
import { LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";

interface StatCardProps {
  icon: LucideIcon;
  label: string;
  value: string | number;
  subValue?: string;
  trend?: { value: number; label: string };
  colorClass?: string;
  index?: number;
}

export function StatCard({
  icon: Icon,
  label,
  value,
  subValue,
  trend,
  colorClass = "bg-primary/10 text-primary",
  index = 0,
}: StatCardProps) {
  const trendPositive = trend && trend.value >= 0;

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.08, duration: 0.35 }}
      className="glass rounded-xl p-5 hover:border-primary/20 transition-colors"
    >
      <div className="flex items-start justify-between mb-3">
        <div className={cn("p-2.5 rounded-lg", colorClass)}>
          <Icon className="h-5 w-5" />
        </div>
        {trend && (
          <span
            className={cn(
              "text-xs font-medium px-2 py-0.5 rounded-full",
              trendPositive
                ? "bg-green-500/10 text-green-400"
                : "bg-red-500/10 text-red-400"
            )}
          >
            {trendPositive ? "+" : ""}{trend.value}% {trend.label}
          </span>
        )}
      </div>

      <p className="text-2xl font-bold tracking-tight">{value}</p>
      <p className="text-sm text-muted-foreground mt-0.5">{label}</p>
      {subValue && (
        <p className="text-xs text-muted-foreground mt-1 border-t border-border pt-2">
          {subValue}
        </p>
      )}
    </motion.div>
  );
}
