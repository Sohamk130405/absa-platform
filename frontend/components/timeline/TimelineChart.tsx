"use client";

import {
  ComposedChart, Bar, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer, ReferenceLine,
} from "recharts";
import { format, parseISO } from "date-fns";
import type { Transaction } from "@/types";

interface Props {
  transactions: Transaction[];
}

interface DayBucket {
  date: string;
  debit: number;
  credit: number;
  flagged: number;
  count: number;
}

function bucketByDay(transactions: Transaction[]): DayBucket[] {
  const map = new Map<string, DayBucket>();

  for (const t of transactions) {
    if (!t.txn_date) continue;
    const key = t.txn_date.slice(0, 10);
    if (!map.has(key)) {
      map.set(key, { date: key, debit: 0, credit: 0, flagged: 0, count: 0 });
    }
    const bucket = map.get(key)!;
    bucket.debit += t.debit / 1000;    // display in ₹K
    bucket.credit += t.credit / 1000;
    bucket.count += 1;
    if (t.risk_score >= 60) bucket.flagged += 1;
  }

  return Array.from(map.values()).sort((a, b) => a.date.localeCompare(b.date));
}

const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="glass rounded-xl p-3 text-xs shadow-2xl">
      <p className="font-medium mb-1.5 text-muted-foreground">{label}</p>
      {payload.map((p: any) => (
        <p key={p.name} style={{ color: p.color }} className="flex justify-between gap-4">
          <span>{p.name}</span>
          <span className="font-semibold">
            {p.name === "Flagged" ? p.value : `₹${p.value?.toFixed(1)}K`}
          </span>
        </p>
      ))}
    </div>
  );
};

export function TimelineChart({ transactions }: Props) {
  const data = bucketByDay(transactions);

  if (data.length === 0) {
    return (
      <div className="flex items-center justify-center h-48 text-muted-foreground text-sm">
        No timeline data yet. Upload a statement to begin.
      </div>
    );
  }

  return (
    <div className="w-full h-64">
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart data={data} margin={{ top: 8, right: 16, bottom: 8, left: 16 }}>
          <CartesianGrid
            strokeDasharray="3 3"
            stroke="hsl(var(--border))"
            strokeOpacity={0.5}
          />
          <XAxis
            dataKey="date"
            tick={{ fontSize: 10, fill: "hsl(var(--muted-foreground))" }}
            tickFormatter={(v) => {
              try { return format(parseISO(v), "dd MMM"); } catch { return v; }
            }}
            tickLine={false}
            axisLine={false}
          />
          <YAxis
            tick={{ fontSize: 10, fill: "hsl(var(--muted-foreground))" }}
            tickLine={false}
            axisLine={false}
            tickFormatter={(v) => `₹${v}K`}
          />
          <Tooltip content={<CustomTooltip />} />
          <Legend
            wrapperStyle={{ fontSize: "11px", color: "hsl(var(--muted-foreground))" }}
          />

          <Bar dataKey="credit" name="Credit" fill="#22c55e" fillOpacity={0.7} radius={[2, 2, 0, 0]} />
          <Bar dataKey="debit"  name="Debit"  fill="#ef4444" fillOpacity={0.7} radius={[2, 2, 0, 0]} />
          <Line
            dataKey="flagged"
            name="Flagged"
            type="monotone"
            stroke="#f59e0b"
            strokeWidth={2}
            dot={{ r: 3, fill: "#f59e0b" }}
            yAxisId={0}
          />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}

// ─── Velocity chart — rolling 7-day transaction volume ───────────────────────

interface VelocityProps {
  transactions: Transaction[];
}

export function VelocityChart({ transactions }: VelocityProps) {
  const sorted = [...transactions]
    .filter((t) => t.txn_date)
    .sort((a, b) => (a.txn_date! < b.txn_date! ? -1 : 1));

  // Rolling 7-day count
  const data = sorted.map((t, i) => {
    const window = sorted.slice(Math.max(0, i - 6), i + 1);
    return {
      date: t.txn_date!.slice(0, 10),
      velocity: window.length,
      risk: t.risk_score,
    };
  });

  if (data.length === 0) return null;

  return (
    <div className="w-full h-40">
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart data={data} margin={{ top: 4, right: 16, bottom: 4, left: 16 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" strokeOpacity={0.4} />
          <XAxis
            dataKey="date"
            tick={{ fontSize: 9, fill: "hsl(var(--muted-foreground))" }}
            tickFormatter={(v) => { try { return format(parseISO(v), "dd/MM"); } catch { return v; } }}
            tickLine={false}
            axisLine={false}
          />
          <YAxis tick={{ fontSize: 9, fill: "hsl(var(--muted-foreground))" }} tickLine={false} axisLine={false} />
          <Tooltip content={<CustomTooltip />} />
          <ReferenceLine y={5} stroke="#f59e0b" strokeDasharray="4 4" strokeOpacity={0.5} />
          <Line
            dataKey="velocity"
            name="7d velocity"
            type="monotone"
            stroke="#1d6fdb"
            strokeWidth={2}
            dot={false}
          />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
