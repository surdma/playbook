import type { HTMLAttributes } from "react";
import { cn } from "../lib/cn";

export function Card({ className, ...props }: HTMLAttributes<HTMLElement>) {
  return (
    <article
      className={cn(
        "rounded-card border border-obsidian-border-subtle bg-obsidian-surface",
        className
      )}
      {...props}
    />
  );
}
