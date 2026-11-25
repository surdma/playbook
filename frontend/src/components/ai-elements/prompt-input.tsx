import type {
  ComponentProps,
  FormHTMLAttributes,
  HTMLAttributes,
  KeyboardEvent,
} from "react";
import { ArrowUp, Loader2, Square } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { cn } from "@/lib/utils";

export type PromptInputProps = FormHTMLAttributes<HTMLFormElement>;

export function PromptInput({ className, children, ...props }: PromptInputProps) {
  return (
    <form
      className={cn(
        "w-full rounded-[10px] bg-input border border-lineDefault focus-within:border-accent/70 transition-colors overflow-hidden",
        className
      )}
      {...props}
    >
      {children}
    </form>
  );
}

export interface PromptInputTextareaProps extends ComponentProps<typeof Textarea> {
  onSubmitKey?: () => void;
}

export function PromptInputTextarea({
  className,
  onKeyDown,
  onSubmitKey,
  ...props
}: PromptInputTextareaProps) {
  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (onSubmitKey) {
        onSubmitKey();
      } else {
        e.currentTarget.form?.requestSubmit();
      }
    }
    onKeyDown?.(e);
  };

  return (
    <Textarea
      rows={2}
      onKeyDown={handleKeyDown}
      className={cn(
        "w-full min-h-[56px] max-h-[160px] resize-none border-0 bg-transparent px-3.5 pt-3 pb-2 text-sm text-zinc-100 placeholder:text-zinc-500 focus-visible:ring-0 shadow-none leading-relaxed",
        className
      )}
      {...props}
    />
  );
}

export type PromptInputToolbarProps = HTMLAttributes<HTMLDivElement>;

export function PromptInputToolbar({
  className,
  children,
  ...props
}: PromptInputToolbarProps) {
  return (
    <div
      className={cn(
        "flex items-center justify-between gap-2 px-2.5 pb-2.5 pt-1 border-t border-line/60",
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
}

export type PromptInputToolsProps = HTMLAttributes<HTMLDivElement>;

export function PromptInputTools({
  className,
  children,
  ...props
}: PromptInputToolsProps) {
  return (
    <div className={cn("flex items-center gap-1.5 flex-wrap", className)} {...props}>
      {children}
    </div>
  );
}

export interface PromptInputSubmitProps extends ComponentProps<typeof Button> {
  status?: "ready" | "submitted" | "streaming" | "error";
  onStop?: () => void;
}

export function PromptInputSubmit({
  status = "ready",
  onStop,
  disabled,
  className,
  ...props
}: PromptInputSubmitProps) {
  const isStreaming = status === "streaming" || status === "submitted";

  if (isStreaming && onStop) {
    return (
      <Button
        type="button"
        size="icon"
        onClick={onStop}
        aria-label="Stop generating"
        className={cn(
          "size-8 rounded-[6px] bg-elevated hover:bg-hover border border-lineStrong text-zinc-100 shadow-none shrink-0",
          className
        )}
        {...props}
      >
        <Square className="size-3 fill-current" />
      </Button>
    );
  }

  return (
    <Button
      type="submit"
      size="icon"
      disabled={disabled || isStreaming}
      aria-label="Send prompt"
      className={cn(
        "size-8 rounded-[6px] bg-accent hover:bg-accent-hover disabled:opacity-40 text-white shadow-none shrink-0",
        className
      )}
      {...props}
    >
      {isStreaming ? (
        <Loader2 className="size-3.5 animate-spin" />
      ) : (
        <ArrowUp className="size-4" />
      )}
    </Button>
  );
}
