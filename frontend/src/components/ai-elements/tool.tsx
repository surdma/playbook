import type { HTMLAttributes, ReactNode } from "react";
import { CheckCircle2, AlertCircle, Loader2, Wrench } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

export type ToolState =
  | "input-streaming"
  | "input-available"
  | "output-available"
  | "output-error"
  | string;

export type ToolProps = HTMLAttributes<HTMLDivElement>;

export function Tool({ className, children, ...props }: ToolProps) {
  return (
    <div
      className={cn(
        "w-full rounded-[10px] bg-inset border border-line overflow-hidden",
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
}

export interface ToolHeaderProps extends HTMLAttributes<HTMLDivElement> {
  title: string;
  state: ToolState;
  meta?: ReactNode;
}

export function ToolHeader({
  title,
  state,
  meta,
  className,
  ...props
}: ToolHeaderProps) {
  const isDone = state === "output-available";
  const isError = state === "output-error";
  const isRunning = !isDone && !isError;

  return (
    <div
      className={cn(
        "flex items-center justify-between gap-2 px-3 py-2 border-b border-line bg-surface/60",
        className
      )}
      {...props}
    >
      <div className="flex items-center gap-2 min-w-0">
        <Wrench className="size-3.5 text-zinc-500 shrink-0" />
        <span className="text-xs font-medium text-zinc-200 truncate">{title}</span>
        {meta && <span className="font-mono text-[11px] text-zinc-500 truncate">{meta}</span>}
      </div>

      <Badge
        variant="outline"
        className={cn(
          "h-5 px-1.5 rounded-[4px] font-mono text-[10.5px] font-normal gap-1 shrink-0",
          isDone && "bg-emerald-500/10 border-emerald-500/30 text-emerald-300",
          isError && "bg-red-500/10 border-red-500/30 text-red-300",
          isRunning && "bg-elevated border-lineDefault text-zinc-300"
        )}
      >
        {isRunning && <Loader2 className="size-2.5 animate-spin" />}
        {isDone && <CheckCircle2 className="size-2.5" />}
        {isError && <AlertCircle className="size-2.5" />}
        <span>{isDone ? "Ready" : isError ? "Error" : "Running"}</span>
      </Badge>
    </div>
  );
}

export type ToolContentProps = HTMLAttributes<HTMLDivElement>;

export function ToolContent({ className, children, ...props }: ToolContentProps) {
  return (
    <div className={cn("p-3 space-y-2.5", className)} {...props}>
      {children}
    </div>
  );
}
