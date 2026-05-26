import { cn, scoreToRiskLevel, riskColors } from "@/lib/utils";
import { AlertTriangle, AlertOctagon, Info, CheckCircle2 } from "lucide-react";

interface RiskBadgeProps {
  score: number;
  showScore?: boolean;
  showIcon?: boolean;
  size?: "sm" | "md";
  className?: string;
}

const ICONS = {
  critical: AlertOctagon,
  high: AlertTriangle,
  medium: AlertTriangle,
  low: Info,
  clean: CheckCircle2,
};

export function RiskBadge({
  score,
  showScore = true,
  showIcon = true,
  size = "md",
  className,
}: RiskBadgeProps) {
  const level = scoreToRiskLevel(score);
  const Icon = ICONS[level];

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 font-medium rounded-full",
        size === "sm" ? "px-1.5 py-0.5 text-[10px]" : "px-2.5 py-1 text-xs",
        riskColors[level],
        className
      )}
    >
      {showIcon && <Icon className={size === "sm" ? "h-2.5 w-2.5" : "h-3 w-3"} />}
      {showScore ? score.toFixed(0) : level.toUpperCase()}
    </span>
  );
}

interface RiskGaugeProps {
  score: number;
  size?: number;
}

export function RiskGaugeMini({ score, size = 48 }: RiskGaugeProps) {
  const level = scoreToRiskLevel(score);
  const colors = {
    critical: "#ef4444", high: "#f97316", medium: "#f59e0b",
    low: "#84cc16", clean: "#22c55e",
  };
  const color = colors[level];
  const angle = (score / 100) * 180 - 90;
  const r = size * 0.4;
  const cx = size / 2;
  const cy = size / 2;

  return (
    <svg width={size} height={size / 2 + 8} viewBox={`0 0 ${size} ${size / 2 + 8}`}>
      {/* Track */}
      <path
        d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}`}
        fill="none"
        stroke="hsl(var(--border))"
        strokeWidth={size * 0.08}
        strokeLinecap="round"
      />
      {/* Fill */}
      <path
        d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}`}
        fill="none"
        stroke={color}
        strokeWidth={size * 0.08}
        strokeLinecap="round"
        strokeDasharray={`${(score / 100) * Math.PI * r} ${Math.PI * r}`}
      />
      {/* Needle */}
      <g transform={`rotate(${angle}, ${cx}, ${cy})`}>
        <line
          x1={cx} y1={cy}
          x2={cx} y2={cy - r + size * 0.06}
          stroke={color}
          strokeWidth={size * 0.04}
          strokeLinecap="round"
        />
      </g>
      <circle cx={cx} cy={cy} r={size * 0.04} fill={color} />
      {/* Score label */}
      <text
        x={cx} y={cy + size * 0.18}
        textAnchor="middle"
        fontSize={size * 0.18}
        fontWeight="bold"
        fill={color}
        fontFamily="inherit"
      >
        {score.toFixed(0)}
      </text>
    </svg>
  );
}
