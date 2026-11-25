import { useMemo, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import type { EnrichedItem, ItemStatus } from "@/api/types";
import { PaginationBar, paginateList, type PageSize } from "@/components/PaginationBar";
import {
  nextSortMode,
  SORT_MODE_LABELS,
  sortQueueItems,
  type SortMode,
} from "@/lib/growth";
import { cn } from "@/lib/utils";
import { OriginalCard } from "./OriginalCard";
import { QueueCard } from "./QueueCard";

type StatusFilter = "all" | "unsent" | "sent" | "skipped";
type TypeFilter = "all" | "reply" | "quote";

export interface QueueViewProps {
  items: EnrichedItem[];
  isLoading: boolean;
  hasBatch: boolean;
  onCopy: (text: string, toastMsg: string) => void;
  onUpdateStatus?: (itemId: number, status: ItemStatus, text?: string) => void;
  onOpenInChrome?: (tapLink: string, itemId: number) => void;
  onOpenComposer?: () => void;
  onPullQueue?: () => void;
  onSyncLive?: () => void;
  onVerifyOnX?: () => void;
  isPulling?: boolean;
  isSyncing?: boolean;
  isVerifying?: boolean;
  busyItemId?: number | null;
}

export function QueueView({
  items,
  isLoading,
  hasBatch,
  onCopy,
  onUpdateStatus,
  onOpenInChrome,
  onOpenComposer,
  onPullQueue,
  onSyncLive,
  onVerifyOnX,
  isPulling = false,
  isSyncing = false,
  isVerifying = false,
  busyItemId = null,
}: QueueViewProps) {
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const [typeFilter, setTypeFilter] = useState<TypeFilter>("all");
  const [sortMode, setSortMode] = useState<SortMode>("growth");
  const [queuePage, setQueuePage] = useState(1);
  const [queueSize, setQueueSize] = useState<PageSize>(3);
  const [origPage, setOrigPage] = useState(1);
  const [origSize, setOrigSize] = useState<PageSize>(2);

  const engagementItems = useMemo(
    () => items.filter((i) => (i.kind || "reply") !== "original"),
    [items]
  );
  const originalItems = useMemo(
    () => items.filter((i) => (i.kind || "reply") === "original"),
    [items]
  );

  const counts = useMemo(
    () => ({
      all: engagementItems.length,
      unsent: engagementItems.filter((i) => (i.item_status || "unsent") === "unsent").length,
      sent: engagementItems.filter((i) => i.item_status === "sent").length,
      skipped: engagementItems.filter((i) => i.item_status === "skipped").length,
    }),
    [engagementItems]
  );

  const filteredOriginals = useMemo(
    () =>
      originalItems.filter((item) => {
        const st = item.item_status || "unsent";
        return statusFilter === "all" || st === statusFilter;
      }),
    [originalItems, statusFilter]
  );

  const filteredEngagement = useMemo(() => {
    const filtered = engagementItems.filter((item) => {
      const st = item.item_status || "unsent";
      const tp = item.kind || "reply";
      if (statusFilter !== "all" && st !== statusFilter) return false;
      if (typeFilter !== "all" && tp !== typeFilter) return false;
      return true;
    });
    return sortQueueItems(filtered, sortMode);
  }, [engagementItems, statusFilter, typeFilter, sortMode]);

  if (isLoading) {
    return (
      <div className="flex flex-col gap-3.5" aria-label="Loading queue items">
        {[1, 2].map((n) => (
          <Card
            key={n}
            className="bg-surface border-line rounded-[10px] p-5 flex flex-col gap-3 shadow-none"
          >
            <Skeleton className="h-3.5 w-2/5 bg-elevated rounded" />
            <Skeleton className="h-3 w-4/5 bg-elevated rounded" />
            <Skeleton className="h-20 w-full bg-elevated rounded" />
          </Card>
        ))}
      </div>
    );
  }

  if (!hasBatch || items.length === 0) {
    return (
      <Card className="bg-surface border-dashed border-lineDefault rounded-[10px] p-10 text-center flex flex-col items-center gap-2 shadow-none">
        <h3 className="text-sm font-semibold text-zinc-100">No AuraVibe batches yet</h3>
        <p className="text-xs text-zinc-500">
          Queues auto-purge after 1 hour. Pull a fresh crawl from X or run{" "}
          <code className="font-mono text-zinc-300">start auravibe</code> in chat.
        </p>
        <div className="mt-2 flex flex-wrap items-center justify-center gap-2">
          {onPullQueue && (
            <Button
              type="button"
              size="sm"
              disabled={isPulling}
              onClick={onPullQueue}
              className="h-8 px-4 rounded-md bg-accent hover:bg-accent-hover text-white text-xs font-semibold shadow-none"
            >
              {isPulling ? "Pulling from X…" : "Pull Fresh Queue"}
            </Button>
          )}
          {onOpenComposer && (
            <Button
              type="button"
              variant={onPullQueue ? "outline" : "default"}
              size="sm"
              onClick={onOpenComposer}
              className={
                onPullQueue
                  ? "h-8 px-4 rounded-md bg-elevated hover:bg-hover border-lineDefault text-zinc-200 hover:text-zinc-100 text-xs font-medium shadow-none"
                  : "h-8 px-4 rounded-md bg-accent hover:bg-accent-hover text-white text-xs font-semibold shadow-none"
              }
            >
              Open Composer
            </Button>
          )}
        </div>
      </Card>
    );
  }

  const queuePg = paginateList(filteredEngagement, queuePage, queueSize);
  const origPg = paginateList(filteredOriginals, origPage, origSize);

  return (
    <section aria-label="Execution Queue">
      {/* Filter & Sort Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-2.5 mb-4">
        <div
          role="group"
          aria-label="Filter by status"
          className="inline-flex items-center bg-surface border border-line rounded-md p-1 gap-0.5 overflow-x-auto max-w-full"
        >
          {(
            [
              ["all", `All (${counts.all})`],
              ["unsent", `Pending (${counts.unsent})`],
              ["sent", `Sent (${counts.sent})`],
              ["skipped", `Skipped (${counts.skipped})`],
            ] as [StatusFilter, string][]
          ).map(([k, lbl]) => (
            <Button
              key={k}
              type="button"
              variant="ghost"
              size="sm"
              onClick={() => {
                setStatusFilter(k);
                setQueuePage(1);
                setOrigPage(1);
              }}
              className={cn(
                "h-7 px-2.5 rounded text-xs font-medium tabular-nums whitespace-nowrap",
                statusFilter === k
                  ? "bg-elevated hover:bg-elevated text-zinc-100 hover:text-zinc-100"
                  : "text-zinc-400 hover:text-zinc-200 hover:bg-transparent"
              )}
            >
              {lbl}
            </Button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div
            role="group"
            aria-label="Filter by post type"
            className="inline-flex items-center bg-surface border border-line rounded-md p-1 gap-0.5"
          >
            {(
              [
                ["all", "All"],
                ["reply", "Reply"],
                ["quote", "Quote"],
              ] as [TypeFilter, string][]
            ).map(([k, lbl]) => (
              <Button
                key={k}
                type="button"
                variant="ghost"
                size="sm"
                onClick={() => {
                  setTypeFilter(k);
                  setQueuePage(1);
                }}
                className={cn(
                  "h-7 px-2.5 rounded text-xs font-medium",
                  typeFilter === k
                    ? "bg-elevated hover:bg-elevated text-zinc-100 hover:text-zinc-100"
                    : "text-zinc-400 hover:text-zinc-200 hover:bg-transparent"
                )}
              >
                {lbl}
              </Button>
            ))}
          </div>

          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => {
              setSortMode((prev) => nextSortMode(prev));
              setQueuePage(1);
            }}
            className="h-[34px] px-3 rounded-md bg-elevated hover:bg-hover border-lineDefault hover:border-lineStrong text-xs font-medium text-zinc-200 hover:text-zinc-200 shadow-none"
          >
            Sort: {SORT_MODE_LABELS[sortMode]}
          </Button>

          {onPullQueue && (
            <Button
              type="button"
              size="sm"
              disabled={isPulling}
              onClick={onPullQueue}
              title="Crawl fresh X targets and purge previous queues (1h max age)"
              className="h-[34px] px-3 rounded-md bg-accent hover:bg-accent-hover text-xs font-semibold text-white shadow-none gap-1.5 [&_svg]:size-3.5"
            >
              {isPulling ? (
                <span className="font-mono text-[11px] text-white">Pulling…</span>
              ) : (
                <>
                  <svg
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  >
                    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                    <polyline points="7 10 12 15 17 10" />
                    <line x1="12" y1="15" x2="12" y2="3" />
                  </svg>
                  <span>Pull Queue</span>
                </>
              )}
            </Button>
          )}

          {onSyncLive && (
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={isSyncing}
              onClick={onSyncLive}
              title="Reclaim live tweet metrics & ages now (zero tokens, no browser)"
              className="h-[34px] px-3 rounded-md bg-elevated hover:bg-hover border-lineDefault hover:border-lineStrong text-xs font-medium text-zinc-200 hover:text-zinc-200 shadow-none gap-1.5 [&_svg]:size-3.5"
            >
              {isSyncing ? (
                <span className="font-mono text-[11px] text-zinc-300">Syncing…</span>
              ) : (
                <>
                  <svg
                    className="text-zinc-400"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.8"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  >
                    <path d="M21 12a9 9 0 1 1-2.64-6.36" />
                    <polyline points="21 3 21 9 15 9" />
                  </svg>
                  <span>Sync Live</span>
                </>
              )}
            </Button>
          )}

          {onVerifyOnX && (
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={isVerifying}
              onClick={onVerifyOnX}
              title="Check @surdma/with_replies via attached Chrome CDP to verify actually sent replies & quotes (zero tokens)"
              className="h-[34px] px-3 rounded-md bg-elevated hover:bg-hover border-lineDefault hover:border-lineStrong text-xs font-medium text-zinc-200 hover:text-zinc-200 shadow-none gap-1.5 [&_svg]:size-3.5"
            >
              {isVerifying ? (
                <span className="font-mono text-[11px] text-zinc-300">Checking @surdma…</span>
              ) : (
                <>
                  <svg
                    className="text-emerald-400"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.8"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  >
                    <polyline points="20 6 9 17 4 12" />
                  </svg>
                  <span>Verify Sent on X</span>
                </>
              )}
            </Button>
          )}
        </div>
      </div>

      {/* 2-Column Queue Layout: Main Replies/Quotes Stream + Sticky Right Originals Aside */}
      <div className="grid grid-cols-1 xl:grid-cols-[minmax(0,1fr)_336px] 2xl:grid-cols-[minmax(0,1fr)_372px] gap-4 items-start">
        <div className="min-w-0 flex flex-col gap-3.5">
          {filteredEngagement.length === 0 ? (
            <Card className="bg-surface border-dashed border-lineDefault rounded-[10px] p-10 text-center flex flex-col items-center gap-2 shadow-none">
              <h3 className="text-sm font-semibold text-zinc-200">
                No replies or quotes match this filter
              </h3>
              <p className="text-xs text-zinc-500">
                Reset filters to view all {engagementItems.length} thread targets.
              </p>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => {
                  setStatusFilter("all");
                  setTypeFilter("all");
                  setQueuePage(1);
                }}
                className="mt-2 h-8 px-3.5 rounded-md bg-elevated hover:bg-hover border-lineDefault text-xs text-zinc-200 hover:text-zinc-100 shadow-none"
              >
                Reset filters
              </Button>
            </Card>
          ) : (
            <>
              <div className="flex flex-col gap-3.5 min-w-0">
                {queuePg.slice.map((item) => (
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
              <PaginationBar
                meta={queuePg.meta}
                noun="threads"
                sizeOptions={[3, 5, 10, "all"]}
                onPageChange={(p) => {
                  setQueuePage(p);
                  window.scrollTo?.({ top: 0, behavior: "smooth" });
                }}
                onSizeChange={(s) => {
                  setQueueSize(s);
                  setQueuePage(1);
                }}
              />
            </>
          )}
        </div>

        {/* Right Aside: Original Posts Studio */}
        <aside aria-label="Original posts" className="xl:sticky xl:top-4 flex flex-col gap-3 min-w-0">
          <div className="flex items-center justify-between px-0.5">
            <div className="flex items-center gap-2">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-zinc-300">
                Original Posts
              </h2>
              <Badge
                variant="outline"
                className="font-mono text-[10.5px] tabular-nums px-1.5 py-0.5 rounded bg-elevated border-lineDefault text-zinc-300 font-normal"
              >
                {filteredOriginals.length}
              </Badge>
            </div>
            <span className="font-mono text-[10.5px] text-zinc-500">Send after replies</span>
          </div>

          {filteredOriginals.length === 0 ? (
            <Card className="bg-surface border-dashed border-lineDefault rounded-[10px] p-5 text-center text-xs text-zinc-500 shadow-none">
              No original posts in this batch.
            </Card>
          ) : (
            <>
              <div className="flex flex-col gap-3">
                {origPg.slice.map((item) => (
                  <OriginalCard
                    key={item.id}
                    item={item}
                    onCopy={onCopy}
                    onUpdateStatus={onUpdateStatus}
                    onOpenInChrome={onOpenInChrome}
                    isBusy={busyItemId === item.id}
                  />
                ))}
              </div>
              <PaginationBar
                meta={origPg.meta}
                noun="originals"
                sizeOptions={[2, 4, "all"]}
                compact
                onPageChange={setOrigPage}
                onSizeChange={(s) => {
                  setOrigSize(s);
                  setOrigPage(1);
                }}
              />
            </>
          )}
        </aside>
      </div>
    </section>
  );
}
