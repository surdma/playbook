import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ComponentProps,
  type HTMLAttributes,
  type ReactNode,
} from "react";
import { ArrowDown } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface ConversationContextValue {
  scrollRef: React.RefObject<HTMLDivElement | null>;
  isAtBottom: boolean;
  scrollToBottom: () => void;
}

const ConversationContext = createContext<ConversationContextValue | null>(null);

export type ConversationProps = HTMLAttributes<HTMLDivElement>;

export function Conversation({ className, children, ...props }: ConversationProps) {
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const [isAtBottom, setIsAtBottom] = useState(true);

  const checkPosition = useCallback(() => {
    const el = scrollRef.current;
    if (!el) return;
    const distance = el.scrollHeight - el.scrollTop - el.clientHeight;
    setIsAtBottom(distance < 48);
  }, []);

  const scrollToBottom = useCallback(() => {
    const el = scrollRef.current;
    if (!el) return;
    el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
  }, []);

  useEffect(() => {
    const el = scrollRef.current;
    if (!el) return;
    el.addEventListener("scroll", checkPosition, { passive: true });
    const observer = new MutationObserver(() => {
      if (isAtBottom) {
        el.scrollTop = el.scrollHeight;
      } else {
        checkPosition();
      }
    });
    observer.observe(el, { childList: true, subtree: true, characterData: true });
    return () => {
      el.removeEventListener("scroll", checkPosition);
      observer.disconnect();
    };
  }, [checkPosition, isAtBottom]);

  return (
    <ConversationContext.Provider value={{ scrollRef, isAtBottom, scrollToBottom }}>
      <div
        role="log"
        aria-live="polite"
        className={cn("relative flex flex-1 flex-col min-h-0 overflow-hidden", className)}
        {...props}
      >
        {children}
      </div>
    </ConversationContext.Provider>
  );
}

export type ConversationContentProps = HTMLAttributes<HTMLDivElement>;

export function ConversationContent({
  className,
  children,
  ...props
}: ConversationContentProps) {
  const ctx = useContext(ConversationContext);
  return (
    <div
      ref={ctx?.scrollRef}
      className={cn("flex-1 overflow-y-auto px-4 py-4 space-y-4", className)}
      {...props}
    >
      {children}
    </div>
  );
}

export interface ConversationEmptyStateProps extends HTMLAttributes<HTMLDivElement> {
  title?: string;
  description?: string;
  icon?: ReactNode;
}

export function ConversationEmptyState({
  title = "Start drafting",
  description,
  icon,
  children,
  className,
  ...props
}: ConversationEmptyStateProps) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center text-center px-6 py-10 min-h-[260px] gap-3",
        className
      )}
      {...props}
    >
      {icon && (
        <div className="size-10 rounded-[10px] bg-elevated border border-lineDefault grid place-items-center text-zinc-300">
          {icon}
        </div>
      )}
      <div className="space-y-1 max-w-md">
        <h3 className="text-sm font-semibold text-zinc-100 tracking-tight">{title}</h3>
        {description && (
          <p className="text-xs text-zinc-400 leading-relaxed">{description}</p>
        )}
      </div>
      {children}
    </div>
  );
}

export type ConversationScrollButtonProps = ComponentProps<typeof Button>;

export function ConversationScrollButton({
  className,
  ...props
}: ConversationScrollButtonProps) {
  const ctx = useContext(ConversationContext);
  if (!ctx || ctx.isAtBottom) return null;

  return (
    <Button
      type="button"
      variant="outline"
      size="icon"
      onClick={ctx.scrollToBottom}
      aria-label="Scroll to latest message"
      className={cn(
        "absolute bottom-3 left-1/2 -translate-x-1/2 z-10 size-8 rounded-full bg-elevated border-lineStrong text-zinc-200 hover:bg-hover hover:text-zinc-50 shadow-none",
        className
      )}
      {...props}
    >
      <ArrowDown className="size-3.5" />
    </Button>
  );
}
