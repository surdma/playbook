import { Layers } from "lucide-react";
import { useMemo } from "react";
import type { EnrichedItem, ItemStatus } from "../../api/types";
import { Card } from "../../components/Card";
import { sortQueueItems } from "../../lib/growth";
import { QueueCard } from "../queue/QueueCard";
import { QueueSkeleton } from "../queue/QueueSkeleton";

export interface SparesViewProps {
  items: EnrichedItem[];
  isLoading: boolean;
  onCopy: (text: string) => void;
  onUpdateStatus?: (itemId: number, status: ItemStatus, text?: string) => void;
  onOpenInChrome?: (tapLink: string, itemId: number) => void;
  busyItemId?: number | null;
}

export function SparesView({
  items,
  isLoading,
  onCopy,
  onUpdateStatus,
  onOpenInChrome,
  busyItemId = null,
}: SparesViewProps) {
  const ordered = useMemo(() => sortQueueItems(items, "growth"), [items]);

  if (isLoading) return <QueueSkeleton />;

  if (ordered.length === 0) {
    return (
      <Card className="flex flex-col items-center justify-center px-6 py-14 text-center">
        <div className="flex h-11 w-11 items-center justify-center rounded-card border border-obsidian-border-default bg-obsidian-elevated text-zinc-300">
          <Layers className="h-5 w-5" strokeWidth={1.6} />
        </div>
        <h2 className="mt-4 text-base font-semibold text-zinc-100">No spare targets in this batch</h2>
        <p className="mt-1.5 max-w-md text-sm text-zinc-400">
          Backup replies and quotes from `spare_replies_and_quotes` appear here, ranked by growth priority.
        </p>
      </Card>
    );
  }

  return (
    <section aria-label="Spare Replies and Quotes" className="space-y-3.5">
      <div className="flex items-center justify-between rounded-card border border-obsidian-border-subtle bg-obsidian-surface px-4 py-2.5">
        <span className="text-xs font-medium text-zinc-300">
          Backup targets ranked by Growth Priority
        </span>
        <span className="font-mono text-xs text-zinc-400 tabular-nums">
          {ordered.length} spares
        </span>
      </div>

      {ordered.map((item) => (
        <QueueCard
          key={item.id}
          item={item}
          onCopy={onCopy}
          onUpdateStatus={onUpdateStatus}
          onOpenInChrome={onOpenInChrome}
          isBusy={busyItemId === item.id}
        />
      ))}
    </section>
  );
}
