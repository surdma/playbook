import type { HTMLAttributes } from "react";
import { cn } from "../lib/cn";

export type BadgeTone = "neutral" | "prime" | "strong" | "moderate" | "stale" | "vermilion";

const TONE_CLASSES: Record<BadgeTone, string> = {
  neutral: "bg-obsidian-elevated text-zinc-300 border-obsidian-border-default",
  prime: "bg-signal-prime/15 text-emerald-300 border-signal-prime/35",
  strong: "bg-obsidian-elevated text-zinc-100 border-obsidian-border-strong",
  moderate: "bg-signal-warn/15 text-amber-200 border-signal-warn/35",
  stale: "bg-signal-danger/15 text-red-300 border-signal-danger/35",
  vermilion: "bg-vermilion/15 text-orange-200 border-vermilion/40",
};

export interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  tone?: BadgeTone;
}

export function Badge({ tone = "neutral", className, ...props }: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-tag border px-2 py-0.5 text-xs font-medium leading-tight",
        TONE_CLASSES[tone],
        className
      )}
      {...props}
    />
  );
}
