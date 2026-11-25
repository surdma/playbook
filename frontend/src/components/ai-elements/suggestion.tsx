import type { ComponentProps, HTMLAttributes } from "react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export type SuggestionsProps = HTMLAttributes<HTMLDivElement>;

export function Suggestions({ className, children, ...props }: SuggestionsProps) {
  return (
    <div className={cn("flex flex-wrap items-center gap-1.5", className)} {...props}>
      {children}
    </div>
  );
}

export interface SuggestionProps extends Omit<ComponentProps<typeof Button>, "onClick"> {
  suggestion: string;
  onClick?: (suggestion: string) => void;
}

export function Suggestion({
  suggestion,
  onClick,
  className,
  children,
  ...props
}: SuggestionProps) {
  return (
    <Button
      type="button"
      variant="outline"
      size="sm"
      onClick={() => onClick?.(suggestion)}
      className={cn(
        "h-7 px-2.5 rounded-[6px] bg-input border-lineDefault hover:border-lineStrong hover:bg-elevated text-xs font-normal text-zinc-300 hover:text-zinc-100 shadow-none",
        className
      )}
      {...props}
    >
      {children ?? suggestion}
    </Button>
  );
}
