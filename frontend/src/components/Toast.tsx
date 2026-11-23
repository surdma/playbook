import { CheckCircle2, AlertCircle, X } from "lucide-react";

export interface ToastMessage {
  id: number;
  tone: "success" | "error";
  text: string;
}

export function ToastStack({
  toasts,
  onDismiss,
}: {
  toasts: ToastMessage[];
  onDismiss: (id: number) => void;
}) {
  return (
    <div
      aria-live="polite"
      aria-atomic="false"
      className="pointer-events-none fixed bottom-4 right-4 z-50 flex w-80 max-w-[calc(100vw-2rem)] flex-col gap-2"
    >
      {toasts.map((t) => (
        <div
          key={t.id}
          role="status"
          className="pointer-events-auto flex items-center justify-between gap-2 rounded-control border border-obsidian-border-default bg-obsidian-elevated px-3 py-2.5 text-sm text-zinc-100 shadow-lg"
        >
          <span className="flex items-center gap-2">
            {t.tone === "success" ? (
              <CheckCircle2 className="h-4 w-4 shrink-0 text-signal-prime" strokeWidth={1.7} />
            ) : (
              <AlertCircle className="h-4 w-4 shrink-0 text-signal-danger" strokeWidth={1.7} />
            )}
            <span>{t.text}</span>
          </span>
          <button
            type="button"
            aria-label="Dismiss notification"
            onClick={() => onDismiss(t.id)}
            className="rounded-tag p-1 text-zinc-400 hover:bg-obsidian-surface hover:text-zinc-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-vermilion"
          >
            <X className="h-3.5 w-3.5" strokeWidth={1.7} />
          </button>
        </div>
      ))}
    </div>
  );
}
