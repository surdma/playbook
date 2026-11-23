import { cn } from "../lib/cn";

export interface ProgressProps {
  value: number;
  max: number;
  label: string;
  className?: string;
}

export function Progress({ value, max, label, className }: ProgressProps) {
  const pct = max > 0 ? Math.min(100, Math.round((value / max) * 100)) : 0;
  return (
    <div
      role="progressbar"
      aria-label={label}
      aria-valuenow={value}
      aria-valuemin={0}
      aria-valuemax={max}
      className={cn("h-1.5 w-full overflow-hidden rounded-pill bg-obsidian-elevated", className)}
    >
      <div
        className="h-full rounded-pill bg-vermilion transition-all duration-200 ease-out"
        style={{ width: `${pct}%` }}
      />
    </div>
  );
}
