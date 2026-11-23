import { AlertCircle, ArrowUpDown, Inbox, RefreshCw } from "lucide-react";
import { useMemo, useState } from "react";
import type { EnrichedItem, ItemStatus } from "../../api/types";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { cn } from "../../lib/cn";
import {
  nextSortMode,
  SORT_MODE_LABELS,
  sortQueueItems,
  type SortMode,
} from "../../lib/growth";
import { QueueCard } from "./QueueCard";
import { QueueSkeleton } from "./QueueSkeleton";

type StatusFilter = "all" | "unsent" | "sent" | "skipped";
type KindFilter = "all" | "reply" | "quote" | "original";

export interface QueueViewProps {
  items: EnrichedItem[];
  isLoading: boolean;
  error: Error | null;
  onRetry: () => void;
  onCopy: (text: string) => void;
  onUpdateStatus?: (itemId: number, status: ItemStatus, text?: string) => void;
  onOpenInChrome?: (tapLink: string, itemId: number) => void;
  busyItemId?: number | null;
  hasBatch: boolean;
}

export function QueueView({
  items,
  isLoading,
  error,
  onRetry,
  onCopy,
  onUpdateStatus,
  onOpenInChrome,
  busyItemId = null,
  hasBatch,
}: QueueViewProps) {
  const [sortMode, setSortMode] = useState<SortMode>("growth");
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const [kindFilter, setKindFilter] = useState<KindFilter>("all");

  const filteredAndSorted = useMemo(() => {
    const filtered = items.filter((item) => {
      if (statusFilter !== "all" && item.item_status !== statusFilter) return false;
      if (kindFilter !== "all" && item.kind !== kindFilter) return false;
      return true;
    });
    return sortQueueItems(filtered, sortMode);
  }, [items, sortMode, statusFilter, kindFilter]);

  if (isLoading) {
    return <QueueSkeleton />;
  }

  if (error) {
    return (
      <Card
        role="alert"
        className="flex flex-col items-start justify-between gap-3 border-signal-danger/40 bg-signal-danger/10 p-4 sm:flex-row sm:items-center"
      >
        <div className="flex items-start gap-2.5">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-signal-danger" strokeWidth={1.7} />
          <div>
            <h2 className="text-sm font-semibold text-zinc-100">Failed to load queue</h2>
            <p className="mt-0.5 text-xs text-zinc-300">{error.message}</p>
          </div>
        </div>
        <Button variant="secondary" size="sm" onClick={onRetry}>
          <RefreshCw className="h-3.5 w-3.5" strokeWidth={1.7} />
          <span>Retry</span>
        </Button>
      </Card>
    );
  }

  if (!hasBatch) {
    return (
      <Card className="flex flex-col items-center justify-center px-6 py-14 text-center">
        <div className="flex h-11 w-11 items-center justify-center rounded-card border border-obsidian-border-default bg-obsidian-elevated text-zinc-300">
          <Inbox className="h-5 w-5" strokeWidth={1.6} />
        </div>
        <h2 className="mt-4 text-base font-semibold text-zinc-100">No batches imported yet</h2>
        <p className="mt-1.5 max-w-md text-sm text-zinc-400">
          Import an AuraVibe draft JSON from your inbox or migrate existing legacy batches into SQLite.
        </p>
        <code className="mt-4 rounded-control border border-obsidian-border-default bg-obsidian-input px-3 py-2 font-mono text-xs text-zinc-200">
          uv run --directory backend auravibe db import-legacy
        </code>
      </Card>
    );
  }

  return (
    <section aria-label="Growth Queue" className="space-y-4">
      {/* Toolbar: Status filters + Type filters + 3-way Sort Cycle */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-card border border-obsidian-border-subtle bg-obsidian-surface px-3.5 py-2.5">
        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-control border border-obsidian-border-subtle bg-obsidian-inset p-0.5">
            {(["all", "unsent", "sent", "skipped"] as StatusFilter[]).map((st) => (
              <button
                key={st}
                type="button"
                aria-pressed={statusFilter === st}
                onClick={() => setStatusFilter(st)}
                className={cn(
                  "min-h-[32px] rounded-tag px-2.5 py-1 text-xs font-medium capitalize transition-colors duration-150 cursor-pointer",
                  "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-vermilion",
                  statusFilter === st
                    ? "bg-obsidian-elevated text-zinc-100"
                    : "text-zinc-400 hover:text-zinc-200"
                )}
              >
                {st}
              </button>
            ))}
          </div>

          <div className="inline-flex rounded-control border border-obsidian-border-subtle bg-obsidian-inset p-0.5">
            {(["all", "reply", "quote", "original"] as KindFilter[]).map((k) => (
              <button
                key={k}
                type="button"
                aria-pressed={kindFilter === k}
                onClick={() => setKindFilter(k)}
                className={cn(
                  "min-h-[32px] rounded-tag px-2.5 py-1 text-xs font-medium capitalize transition-colors duration-150 cursor-pointer",
                  "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-vermilion",
                  kindFilter === k
                    ? "bg-obsidian-elevated text-zinc-100"
                    : "text-zinc-400 hover:text-zinc-200"
                )}
              >
                {k}
              </button>
            ))}
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <span className="font-mono text-xs text-zinc-400 tabular-nums">
            {filteredAndSorted.length} / {items.length} shown
          </span>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => setSortMode((prev) => nextSortMode(prev))}
            aria-label={`Sort order: ${SORT_MODE_LABELS[sortMode]}. Click to cycle.`}
          >
            <ArrowUpDown className="h-3.5 w-3.5 text-vermilion" strokeWidth={1.7} />
            <span>Sort: {SORT_MODE_LABELS[sortMode]}</span>
          </Button>
        </div>
      </div>

      {filteredAndSorted.length === 0 ? (
        <Card className="px-6 py-10 text-center">
          <p className="text-sm font-medium text-zinc-200">
            No items match the current filters.
          </p>
          <Button
            variant="ghost"
            size="sm"
            className="mt-3"
            onClick={() => {
              setStatusFilter("all");
              setKindFilter("all");
            }}
          >
            Reset filters
          </Button>
        </Card>
      ) : (
        <div className="space-y-3.5">
          {filteredAndSorted.map((item) => (
            <QueueCard
              key={item.id}
              item={item}
              onCopy={onCopy}
              onUpdateStatus={onUpdateStatus}
              onOpenInChrome={onOpenInChrome}
              isBusy={busyItemId === item.id}
            />
          ))}
        </div>
      )}
    </section>
  );
}
