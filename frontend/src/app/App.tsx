import { BadgeCheck, Menu, RefreshCw } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import {
  useBatchDetail,
  useBatches,
  useBatchItems,
  useBatchReport,
  useCheckBrowser,
  useExecuteInBrowser,
  useHealth,
  useSettings,
  useSyncBatch,
  useUpdateItemStatus,
  useUpdateLikeStatus,
  useVerifyBatch,
} from "../api/queries";
import type { ItemStatus, LikeStatus } from "../api/types";
import { Badge } from "../components/Badge";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { ToastStack, type ToastMessage } from "../components/Toast";
import { LikesView } from "../features/likes/LikesView";
import { QueueView } from "../features/queue/QueueView";
import { ReportView } from "../features/report/ReportView";
import { SparesView } from "../features/spares/SparesView";
import { cn } from "../lib/cn";
import { Sidebar, type NavSection } from "./Sidebar";

export function App() {
  const [selectedBatchId, setSelectedBatchId] = useState<number | null>(null);
  const [activeNav, setActiveNav] = useState<NavSection>("queue");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [toasts, setToasts] = useState<ToastMessage[]>([]);
  const [busyItemId, setBusyItemId] = useState<number | null>(null);
  const [busyLikeId, setBusyLikeId] = useState<number | null>(null);

  const health = useHealth();
  const batchesQuery = useBatches();
  const settingsQuery = useSettings();

  const batches = batchesQuery.data ?? [];
  const effectiveBatchId = selectedBatchId ?? batches[0]?.id ?? null;
  const batchDetailQuery = useBatchDetail(effectiveBatchId);
  const itemsQuery = useBatchItems(effectiveBatchId);
  const reportQuery = useBatchReport(activeNav === "report" ? effectiveBatchId : null);

  const updateStatusMutation = useUpdateItemStatus(effectiveBatchId);
  const updateLikeMutation = useUpdateLikeStatus(effectiveBatchId);
  const syncMutation = useSyncBatch(effectiveBatchId);
  const verifyMutation = useVerifyBatch(effectiveBatchId);
  const browserCheckMutation = useCheckBrowser();
  const browserExecMutation = useExecuteInBrowser();

  const pushToast = useCallback((tone: "success" | "error", text: string) => {
    const id = Date.now() + Math.floor(Math.random() * 1000);
    setToasts((prev) => [...prev, { id, tone, text }]);
    window.setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 3500);
  }, []);

  const handleCopy = useCallback(
    (text: string) => {
      if (navigator.clipboard?.writeText) {
        navigator.clipboard.writeText(text).then(
          () => pushToast("success", "Copied to clipboard"),
          () => pushToast("error", "Clipboard write blocked")
        );
      } else {
        pushToast("success", "Copied");
      }
    },
    [pushToast]
  );

  const handleUpdateStatus = useCallback(
    (itemId: number, status: ItemStatus, text?: string) => {
      setBusyItemId(itemId);
      updateStatusMutation.mutate(
        { itemId, status, text },
        {
          onSuccess: () => {
            pushToast(
              "success",
              text !== undefined ? `Saved edit & marked ${status}` : `Marked item ${status}`
            );
          },
          onError: (err) => pushToast("error", err.message),
          onSettled: () => setBusyItemId(null),
        }
      );
    },
    [updateStatusMutation, pushToast]
  );

  const handleUpdateLike = useCallback(
    (likeId: number, status: LikeStatus) => {
      setBusyLikeId(likeId);
      updateLikeMutation.mutate(
        { likeId, status },
        {
          onSuccess: () => pushToast("success", `Like target marked ${status}`),
          onError: (err) => pushToast("error", err.message),
          onSettled: () => setBusyLikeId(null),
        }
      );
    },
    [updateLikeMutation, pushToast]
  );

  const handleOpenInChrome = useCallback(
    (tapLink: string, itemId?: number) => {
      if (itemId !== undefined) setBusyItemId(itemId);
      browserExecMutation.mutate(
        { tapLink, itemId },
        {
          onSuccess: () => pushToast("success", "Opened intent link in attached Chrome"),
          onError: (err) => pushToast("error", err.message),
          onSettled: () => setBusyItemId(null),
        }
      );
    },
    [browserExecMutation, pushToast]
  );

  const handleSync = () => {
    if (effectiveBatchId === null) return;
    syncMutation.mutate(true, {
      onSuccess: (res) =>
        pushToast("success", `Synced ${res.refreshed} tweets (${res.failed} failed)`),
      onError: (err) => pushToast("error", err.message),
    });
  };

  const handleVerify = () => {
    if (effectiveBatchId === null) return;
    verifyMutation.mutate(undefined, {
      onSuccess: (res) =>
        pushToast("success", `Verified ${res.verified_count} posted replies on X`),
      onError: (err) => pushToast("error", err.message),
    });
  };

  const handleCheckBrowser = () => {
    browserCheckMutation.mutate(undefined, {
      onSuccess: (res) =>
        pushToast(
          res.attached ? "success" : "error",
          res.attached
            ? `Chrome attached (${res.title || res.url || "live"})`
            : res.error || "Chrome CDP not reachable"
        ),
      onError: (err) => pushToast("error", err.message),
    });
  };

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && mobileOpen) setMobileOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [mobileOpen]);

  const activeBatch = batches.find((b) => b.id === effectiveBatchId) ?? null;

  return (
    <div className="flex min-h-dvh bg-obsidian-canvas text-zinc-100">
      <Sidebar
        batches={batches}
        selectedBatchId={effectiveBatchId}
        onSelectBatch={setSelectedBatchId}
        activeNav={activeNav}
        onSelectNav={setActiveNav}
        settings={settingsQuery.data}
        usedIdsCount={health.data?.used_ids_count}
        browserStatus={browserCheckMutation.data ?? null}
        isCheckingBrowser={browserCheckMutation.isPending}
        onCheckBrowser={handleCheckBrowser}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-3 border-b border-obsidian-border-subtle bg-obsidian-canvas/95 px-4 py-3 backdrop-blur-sm lg:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              aria-label="Open navigation menu"
              onClick={() => setMobileOpen(true)}
              className="flex h-11 w-11 items-center justify-center rounded-control border border-obsidian-border-default bg-obsidian-surface text-zinc-200 lg:hidden focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-vermilion"
            >
              <Menu className="h-5 w-5" strokeWidth={1.7} />
            </button>
            <div>
              <h1 className="text-base font-semibold tracking-tight text-zinc-100 capitalize">
                {activeNav === "queue" ? "Editorial Signal Queue" : activeNav}
              </h1>
              {activeBatch && (
                <p className="font-mono text-xs text-zinc-400">
                  {activeBatch.date} · {activeBatch.slot} · {activeBatch.run}
                </p>
              )}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {effectiveBatchId !== null && (
              <>
                <Button
                  variant="secondary"
                  size="sm"
                  disabled={syncMutation.isPending}
                  onClick={handleSync}
                >
                  <RefreshCw
                    className={cn("h-3.5 w-3.5", syncMutation.isPending && "animate-spin")}
                    strokeWidth={1.7}
                  />
                  <span>{syncMutation.isPending ? "Syncing..." : "Sync Metrics"}</span>
                </Button>
                <Button
                  variant="secondary"
                  size="sm"
                  disabled={verifyMutation.isPending}
                  onClick={handleVerify}
                >
                  <BadgeCheck className="h-3.5 w-3.5" strokeWidth={1.7} />
                  <span>{verifyMutation.isPending ? "Verifying..." : "Verify on X"}</span>
                </Button>
              </>
            )}
            <Badge tone={health.isSuccess ? "prime" : "neutral"}>
              <span
                aria-hidden="true"
                className="h-1.5 w-1.5 rounded-pill bg-current"
              />
              <span>{health.isSuccess ? "API Live" : "Connecting"}</span>
            </Badge>
          </div>
        </header>

        <main className="mx-auto w-full max-w-6xl flex-1 p-4 lg:p-6">
          {activeNav === "queue" && (
            <QueueView
              items={itemsQuery.data?.queue ?? []}
              isLoading={batchesQuery.isLoading || (effectiveBatchId !== null && itemsQuery.isLoading)}
              error={(batchesQuery.error || itemsQuery.error) as Error | null}
              onRetry={() => {
                batchesQuery.refetch();
                itemsQuery.refetch();
              }}
              onCopy={handleCopy}
              onUpdateStatus={handleUpdateStatus}
              onOpenInChrome={handleOpenInChrome}
              busyItemId={busyItemId}
              hasBatch={effectiveBatchId !== null}
            />
          )}

          {activeNav === "spares" && (
            <SparesView
              items={itemsQuery.data?.spares ?? []}
              isLoading={batchesQuery.isLoading || (effectiveBatchId !== null && itemsQuery.isLoading)}
              onCopy={handleCopy}
              onUpdateStatus={handleUpdateStatus}
              onOpenInChrome={handleOpenInChrome}
              busyItemId={busyItemId}
            />
          )}

          {activeNav === "likes" && (
            <LikesView
              likes={batchDetailQuery.data?.likes ?? []}
              isLoading={batchesQuery.isLoading || (effectiveBatchId !== null && batchDetailQuery.isLoading)}
              onUpdateLike={handleUpdateLike}
              onOpenInChrome={(link) => handleOpenInChrome(link)}
              busyLikeId={busyLikeId}
            />
          )}

          {activeNav === "report" && (
            <ReportView
              reportMd={reportQuery.data?.report_md ?? batchDetailQuery.data?.report_md}
              generated={reportQuery.data?.generated}
              isLoading={reportQuery.isLoading}
              onCopy={handleCopy}
            />
          )}

          {(activeNav === "composer" || activeNav === "settings") && (
            <Card className="p-6">
              <h2 className="text-sm font-semibold text-zinc-100 capitalize">
                {activeNav} view lands in Phase 4
              </h2>
              <p className="mt-1 text-xs text-zinc-400">
                Phase 4 ships the ad-hoc Intent Composer and live Settings / Autonomous controls.
              </p>
            </Card>
          )}
        </main>
      </div>

      <ToastStack
        toasts={toasts}
        onDismiss={(id) => setToasts((prev) => prev.filter((t) => t.id !== id))}
      />
    </div>
  );
}
