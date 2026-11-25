import { useState, type HTMLAttributes } from "react";
import { ChevronDown, ChevronRight, Sparkles } from "lucide-react";
import { cn } from "@/lib/utils";

export interface ReasoningProps extends HTMLAttributes<HTMLDivElement> {
  isStreaming?: boolean;
  defaultOpen?: boolean;
}

export function Reasoning({
  isStreaming = false,
  defaultOpen = false,
  className,
  children,
  ...props
}: ReasoningProps) {
  const [open, setOpen] = useState(defaultOpen);

  return (
    <div
      data-open={open ? "true" : "false"}
      className={cn(
        "w-full rounded-[6px] bg-input border border-line px-3 py-2 text-xs text-zinc-400",
        className
      )}
      {...props}
    >
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="flex w-full items-center justify-between gap-2 text-left text-[11.5px] font-medium text-zinc-400 hover:text-zinc-200"
      >
        <span className="inline-flex items-center gap-1.5">
          <Sparkles className="size-3.5 text-zinc-500" />
          <span>{isStreaming ? "Thinking through @surdma angle…" : "Angle & voice rationale"}</span>
        </span>
        {open ? <ChevronDown className="size-3.5" /> : <ChevronRight className="size-3.5" />}
      </button>
      {open && (
        <div className="mt-2 pt-2 border-t border-line/70 text-xs text-zinc-400 leading-relaxed whitespace-pre-wrap">
          {children}
        </div>
      )}
    </div>
  );
}
