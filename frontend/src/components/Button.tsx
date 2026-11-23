import type { ButtonHTMLAttributes } from "react";
import { cn } from "../lib/cn";

type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";
type ButtonSize = "sm" | "md";

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
}

const VARIANT_CLASSES: Record<ButtonVariant, string> = {
  primary:
    "bg-vermilion text-white hover:bg-vermilion-hover active:bg-vermilion-pressed border border-vermilion",
  secondary:
    "bg-obsidian-elevated text-zinc-100 hover:bg-obsidian-border-default border border-obsidian-border-default",
  ghost:
    "bg-transparent text-zinc-300 hover:bg-obsidian-elevated hover:text-zinc-100 border border-transparent",
  danger:
    "bg-signal-danger/15 text-red-300 hover:bg-signal-danger/25 border border-signal-danger/40",
};

const SIZE_CLASSES: Record<ButtonSize, string> = {
  sm: "min-h-[36px] px-3 py-1.5 text-xs font-medium",
  md: "min-h-[44px] sm:min-h-[38px] px-3.5 py-2 text-sm font-medium",
};

export function Button({
  variant = "secondary",
  size = "sm",
  className,
  type = "button",
  ...props
}: ButtonProps) {
  return (
    <button
      type={type}
      className={cn(
        "inline-flex items-center justify-center gap-1.5 rounded-control cursor-pointer transition-colors duration-150 ease-out",
        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-vermilion focus-visible:ring-offset-2 focus-visible:ring-offset-obsidian-canvas",
        "disabled:opacity-45 disabled:cursor-not-allowed",
        VARIANT_CLASSES[variant],
        SIZE_CLASSES[size],
        className
      )}
      {...props}
    />
  );
}
