import type { ComponentProps, HTMLAttributes } from "react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export interface MessageProps extends HTMLAttributes<HTMLDivElement> {
  from: "user" | "assistant" | "system";
}

export function Message({ from, className, children, ...props }: MessageProps) {
  const isUser = from === "user";
  return (
    <div
      data-role={from}
      className={cn(
        "group flex w-full flex-col gap-1.5",
        isUser ? "is-user items-end" : "is-assistant items-start",
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
}

export type MessageContentProps = HTMLAttributes<HTMLDivElement>;

export function MessageContent({ className, children, ...props }: MessageContentProps) {
  return (
    <div
      className={cn(
        "flex flex-col gap-2.5 text-sm leading-relaxed",
        "group-[.is-user]:max-w-[85%] group-[.is-user]:rounded-[10px] group-[.is-user]:bg-elevated group-[.is-user]:border group-[.is-user]:border-lineDefault group-[.is-user]:px-3.5 group-[.is-user]:py-2.5 group-[.is-user]:text-zinc-100",
        "group-[.is-assistant]:w-full group-[.is-assistant]:text-zinc-200",
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
}

export type MessageResponseProps = HTMLAttributes<HTMLDivElement>;

export function MessageResponse({ className, children, ...props }: MessageResponseProps) {
  return (
    <div
      className={cn("whitespace-pre-wrap break-words text-[13.5px] leading-relaxed", className)}
      {...props}
    >
      {children}
    </div>
  );
}

export type MessageActionsProps = HTMLAttributes<HTMLDivElement>;

export function MessageActions({ className, children, ...props }: MessageActionsProps) {
  return (
    <div className={cn("flex items-center gap-1 pt-0.5", className)} {...props}>
      {children}
    </div>
  );
}

export interface MessageActionProps extends ComponentProps<typeof Button> {
  label: string;
}

export function MessageAction({
  label,
  className,
  children,
  ...props
}: MessageActionProps) {
  return (
    <Button
      type="button"
      variant="ghost"
      size="sm"
      aria-label={label}
      title={label}
      className={cn(
        "h-7 px-2 rounded-[6px] text-xs text-zinc-400 hover:text-zinc-100 hover:bg-elevated gap-1.5",
        className
      )}
      {...props}
    >
      {children}
    </Button>
  );
}
