import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { toast } from "sonner";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Toaster } from "@/components/ui/sonner";
import {
  useBatchDetail,
  useBatches,
  useBatchItems,
  useBatchReport,
  useBuildIntent,
  useCheckBrowser,
  useExecuteInBrowser,
  useHealth,
  usePullBatch,
  useSettings,
  useSyncBatch,
  useUpdateItemStatus,
  useUpdateLikeStatus,
  useUpdateSettings,
  useVerifyBatch,
} from "@/api/queries";
import type {
  IntentBuildPayload,
  ItemStatus,
  LikeStatus,
  SettingsPatchPayload,
} from "@/api/types";
import { ComposerView } from "@/features/composer/ComposerView";
import { LikesView } from "@/features/likes/LikesView";
import { QueueView } from "@/features/queue/QueueView";
import { ReportView } from "@/features/report/ReportView";
import { SparesView } from "@/features/spares/SparesView";
import { Sidebar, type NavSection } from "./Sidebar";

const VIEW_META: Record<NavSection, { title: string; showProgress: boolean }> = {
  queue: { title: "Execution Queue", showProgress: true },
  likes: { title: "Like Targets", showProgress: false },
  spares: { title: "Spare Drafts", showProgress: false },
  report: { title: "Scouting Report", showProgress: false },
  composer: { title: "Composer Studio", showProgress: false },
};

export function App() {
  const [selectedBatchId, setSelectedBatchId] = useState<number | null>(null);
  const [activeNav, setActiveNav] = useState<NavSection>("queue");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [busyItemId, setBusyItemId] = useState<number | null>(null);
  const [busyLikeId, setBusyLikeId] = useState<number | null>(null);
  const [lastSyncUtc, setLastSyncUtc] = useState<string | null>(null);

  const health = useHealth();
  const batchesQuery = useBatches();
  const settingsQuery = useSettings();

  const batches = batchesQuery.data ?? [];
  const effectiveBatchId =
    selectedBatchId !== null && batches.some((b) => b.id === selectedBatchId)
      ? selectedBatchId
      : (batches[0]?.id ?? null);
  const batchDetailQuery = useBatchDetail(effectiveBatchId);
  const itemsQuery = useBatchItems(effectiveBatchId);
  const reportQuery = useBatchReport(activeNav === "report" ? effectiveBatchId : null);

  const updateStatusMutation = useUpdateItemStatus(effectiveBatchId);
  const updateLikeMutation = useUpdateLikeStatus(effectiveBatchId);
  const updateSettingsMutation = useUpdateSettings();
  const buildIntentMutation = useBuildIntent();
  const pullMutation = usePullBatch();
  const syncMutation = useSyncBatch(effectiveBatchId);
  const verifyMutation = useVerifyBatch(effectiveBatchId);
  const browserCheckMutation = useCheckBrowser();
  const browserExecMutation = useExecuteInBrowser();

  const showToast = useCallback((msg: string) => {
    toast(msg, { duration: 3000 });
  }, []);

  // Auto-check Chrome CDP once on mount
  const didInitCdp = useRef(false);
  useEffect(() => {
    if (!didInitCdp.current) {
      didInitCdp.current = true;
      browserCheckMutation.mutate();
    }
  }, [browserCheckMutation]);

  // 60-second background refresh when tab is visible (also enforces 1h auto-purge)
  useEffect(() => {
    const id = window.setInterval(() => {
      if (!document.hidden) {
        batchesQuery.refetch();
        if (effectiveBatchId !== null) {
          itemsQuery.refetch();
          batchDetailQuery.refetch();
        }
      }
    }, 60_000);
    return () => window.clearInterval(id);
  }, [effectiveBatchId, batchesQuery, itemsQuery, batchDetailQuery]);

  const handleRefresh = useCallback(async () => {
    await Promise.all([
      batchesQuery.refetch(),
      settingsQuery.refetch(),
      health.refetch(),
      effectiveBatchId !== null ? itemsQuery.refetch() : Promise.resolve(),
      effectiveBatchId !== null ? batchDetailQuery.refetch() : Promise.resolve(),
    ]);
    setLastSyncUtc(new Date().toISOString());
    showToast("Synced live metrics & latest queue state");
  }, [batchesQuery, settingsQuery, health, itemsQuery, batchDetailQuery, effectiveBatchId, showToast]);

  const handleCopy = useCallback(
    (text: string, msg: string) => {
      if (navigator.clipboard?.writeText) {
        navigator.clipboard.writeText(text).then(
          () => showToast(msg),
          () => showToast("Clipboard permission denied")
        );
      } else {
        showToast(msg);
      }
    },
    [showToast]
  );

  const handleUpdateStatus = useCallback(
    (itemId: number, status: ItemStatus, text?: string) => {
      setBusyItemId(itemId);
      updateStatusMutation.mutate(
        { itemId, status, text },
        {
          onSuccess: (res) => {
            const num = String(res.item.n).padStart(2, "0");
            showToast(`Draft #${num} marked ${status}`);
          },
          onError: () => showToast("Failed to update draft"),
          onSettled: () => setBusyItemId(null),
        }
      );
    },
    [updateStatusMutation, showToast]
  );

  const handleUpdateLike = useCallback(
    (likeId: number, status: LikeStatus) => {
      setBusyLikeId(likeId);
      updateLikeMutation.mutate(
        { likeId, status },
        {
          onSuccess: () => showToast(`Like target marked ${status}`),
          onError: () => showToast("Failed to update like target"),
          onSettled: () => setBusyLikeId(null),
        }
      );
    },
    [updateLikeMutation, showToast]
  );

  const handleUpdateSettings = useCallback(
    (patch: SettingsPatchPayload) => {
      updateSettingsMutation.mutate(patch, {
        onSuccess: () => showToast("Saved runtime settings"),
        onError: () => showToast("Failed to save settings"),
      });
    },
    [updateSettingsMutation, showToast]
  );

  const handleOpenInChrome = useCallback(
    (tapLink: string, itemId?: number) => {
      if (itemId !== undefined) setBusyItemId(itemId);
      browserExecMutation.mutate(
        { tapLink, itemId },
        {
          onSuccess: () => showToast("Opened in attached @surdma Chrome"),
          onError: () => showToast("Chrome CDP error — click Verify CDP"),
          onSettled: () => setBusyItemId(null),
        }
      );
    },
    [browserExecMutation, showToast]
  );

  const handleBuildManualIntent = useCallback(
    (payload: IntentBuildPayload, useAttachedChrome: boolean) => {
      buildIntentMutation.mutate(payload, {
        onSuccess: (res) => {
          if (useAttachedChrome) {
            handleOpenInChrome(res.tap_link);
          } else {
            window.open(res.tap_link, "_blank", "noopener,noreferrer");
          }
        },
        onError: (err) => showToast(err.message || "Check required fields"),
      });
    },
    [buildIntentMutation, handleOpenInChrome, showToast]
  );

  const handlePullQueue = useCallback(() => {
    pullMutation.mutate(
      { source: "cdp" },
      {
        onSuccess: (res) => {
          setSelectedBatchId(res.batch.id);
          setLastSyncUtc(res.pulled_at_utc);
          const purgeNote =
            res.purged_batches > 0 ? ` · purged ${res.purged_batches} old` : "";
          showToast(
            `Pulled ${res.kept_count} fresh target${res.kept_count === 1 ? "" : "s"} from X${purgeNote}`
          );
        },
        onError: (err) => showToast(`Pull failed: ${err.message}`),
      }
    );
  }, [pullMutation, showToast]);

  const handleSyncLive = () => {
    if (effectiveBatchId === null) return;
    syncMutation.mutate(true, {
      onSuccess: (res) => {
        setLastSyncUtc(res.synced_at_utc);
        showToast(`Reclaimed live metrics for ${res.refreshed} tweets (0 tokens)`);
      },
      onError: (err) => showToast(`Sync failed: ${err.message}`),
    });
  };

  const handleVerifyOnX = () => {
    if (effectiveBatchId === null) return;
    verifyMutation.mutate(undefined, {
      onSuccess: (res) => {
        setLastSyncUtc(res.verified_at_utc);
        showToast(`Verified ${res.verified_count} sent on X`);
      },
      onError: (err) => showToast(`Sync failed: ${err.message}`),
    });
  };

  const activeBatch = batches.find((b) => b.id === effectiveBatchId) ?? null;
  const queueItems = useMemo(() => itemsQuery.data?.queue ?? [], [itemsQuery.data?.queue]);
  const sparesItems = useMemo(() => itemsQuery.data?.spares ?? [], [itemsQuery.data?.spares]);
  const likesItems = useMemo(() => batchDetailQuery.data?.likes ?? [], [batchDetailQuery.data?.likes]);

  const stats = useMemo(() => {
    const sent = queueItems.filter((i) => i.item_status === "sent").length;
    const pending = queueItems.filter((i) => (i.item_status || "unsent") === "unsent").length;
    const prime = queueItems.filter((i) => i.thread_intel?.grade_tone === "prime").length;
    const pendingLikes = likesItems.filter((l) => l.status !== "done").length;
    return {
      pendingQueue: pending,
      pendingLikes,
      sparesCount: sparesItems.length,
      primeCount: prime,
      sentCount: sent,
      batchStatus: activeBatch?.status || "unsent",
    };
  }, [queueItems, sparesItems, likesItems, activeBatch]);

  const progressPct = queueItems.length ? Math.round((stats.sentCount / queueItems.length) * 100) : 0;

  const subtitle = useMemo(() => {
    const usedCount = health.data?.used_ids_count ?? 0;
    if (!activeBatch) return `${usedCount} used IDs · No active batch`;
    const win = activeBatch.window ? `Window ${activeBatch.window}` : activeBatch.date;
    let ttlLabel = "";
    const expiresIso = activeBatch.expires_at;
    if (expiresIso) {
      const remMin = Math.max(0, Math.ceil((new Date(expiresIso).getTime() - Date.now()) / 60_000));
      ttlLabel = remMin > 0 ? ` · Expires in ${remMin}m` : " · Expiring soon";
    }
    let syncLabel = "";
    const ts =
      lastSyncUtc ||
      queueItems.find((i) => i.thread_intel?.synced_at_utc)?.thread_intel?.synced_at_utc;
    if (ts) {
      try {
        const t = new Date(ts).toLocaleTimeString("en-GB", {
          timeZone: "Africa/Lagos",
          hour: "2-digit",
          minute: "2-digit",
        });
        syncLabel = ` · Live synced ${t} WAT`;
      } catch {
        // ignore timezone format error
      }
    }
    return `${win}${ttlLabel} · ${usedCount} used IDs${syncLabel}`;
  }, [activeBatch, health.data, lastSyncUtc, queueItems]);

  const apiError = (batchesQuery.error || itemsQuery.error) as Error | null;
  const meta = VIEW_META[activeNav];
  const reportFilename = activeBatch
    ? `report_${activeBatch.date}_${activeBatch.slot}.md`
    : "report.md";

  return (
    <>
      {/* Mobile Top Navbar (visible < lg) */}
      <header className="lg:hidden sticky top-0 z-30 h-14 bg-surface border-b border-line px-4 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <Button
            type="button"
            variant="outline"
            size="icon"
            onClick={() => setMobileOpen(true)}
            aria-controls="sidebar-drawer"
            aria-label="Open navigation"
            className="size-9 rounded-md bg-input border-lineDefault text-zinc-300 hover:text-zinc-100 hover:bg-elevated shadow-none"
          >
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
            >
              <line x1="4" y1="7" x2="20" y2="7" />
              <line x1="4" y1="12" x2="20" y2="12" />
              <line x1="4" y1="17" x2="20" y2="17" />
            </svg>
          </Button>
          <span className="text-sm font-semibold tracking-tight text-zinc-100">AuraVibe</span>
          <span className="font-mono text-xs text-zinc-500">
            @{settingsQuery.data?.account ?? "surdma"}
          </span>
        </div>

        <Button
          type="button"
          variant="outline"
          size="icon"
          onClick={handleRefresh}
          aria-label="Refresh batches"
          className="size-9 rounded-md bg-input border-lineDefault text-zinc-400 hover:text-zinc-100 hover:bg-elevated shadow-none"
        >
          <svg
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
        </Button>
      </header>

      {/* App Shell: Persistent 232px Left Sidebar + Full-Width Fluid Main Workspace */}
      <div className="grid grid-cols-1 lg:grid-cols-[232px_minmax(0,1fr)] min-h-dvh">
        <Sidebar
          batches={batches}
          selectedBatchId={effectiveBatchId}
          onSelectBatch={setSelectedBatchId}
          onRefresh={handleRefresh}
          isRefreshing={batchesQuery.isFetching || itemsQuery.isFetching}
          onPullQueue={handlePullQueue}
          isPulling={pullMutation.isPending}
          activeNav={activeNav}
          onSelectNav={setActiveNav}
          stats={stats}
          settings={settingsQuery.data}
          onUpdateSettings={handleUpdateSettings}
          browserStatus={browserCheckMutation.data ?? null}
          browserCheckError={browserCheckMutation.isError}
          isCheckingBrowser={browserCheckMutation.isPending}
          onCheckBrowser={() => browserCheckMutation.mutate()}
          mobileOpen={mobileOpen}
          onCloseMobile={() => setMobileOpen(false)}
        />

        {/* Main Full-Width Fluid Workspace */}
        <main className="min-w-0 w-full px-4 sm:px-5 lg:px-6 py-4 pb-12">
          <div className="w-full">
            {/* Inline Error Alert Banner */}
            {apiError && (
              <Alert
                variant="destructive"
                className="mb-3.5 flex items-center justify-between gap-3 px-4 py-2.5 rounded-lg bg-red-500/10 border-red-500/35 text-xs text-red-300"
              >
                <AlertDescription className="text-xs text-red-300">
                  Could not load AuraVibe state ({apiError.message}).
                </AlertDescription>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={handleRefresh}
                  className="h-7 px-3 rounded-md bg-elevated border-lineStrong text-zinc-100 hover:bg-hover hover:text-zinc-100 shadow-none"
                >
                  Retry
                </Button>
              </Alert>
            )}

            {/* Workspace Header */}
            <header className="flex flex-wrap items-end justify-between gap-3 mb-4">
              <div>
                <h1 className="text-[20px] font-semibold tracking-tight text-zinc-100 leading-tight">
                  {meta.title}
                </h1>
                <p className="text-xs text-zinc-500 font-mono tabular-nums mt-0.5">
                  {batchesQuery.isLoading ? "Loading batch metadata…" : subtitle}
                </p>
              </div>

              {meta.showProgress && (
                <div className="w-full sm:w-56 flex flex-col sm:items-end gap-1.5">
                  <div className="font-mono text-xs text-zinc-400 tabular-nums">
                    {stats.sentCount} / {queueItems.length} sent
                  </div>
                  <Progress
                    value={progressPct}
                    aria-label="Batch sent progress"
                    className="w-full h-1.5 bg-line"
                    indicatorClassName="bg-accent"
                  />
                </div>
              )}
            </header>

            {activeNav === "queue" && (
              <QueueView
                items={queueItems}
                isLoading={
                  batchesQuery.isLoading || (effectiveBatchId !== null && itemsQuery.isLoading)
                }
                hasBatch={effectiveBatchId !== null}
                onCopy={handleCopy}
                onUpdateStatus={handleUpdateStatus}
                onOpenInChrome={handleOpenInChrome}
                onOpenComposer={() => setActiveNav("composer")}
                onPullQueue={handlePullQueue}
                onSyncLive={handleSyncLive}
                onVerifyOnX={handleVerifyOnX}
                isPulling={pullMutation.isPending}
                isSyncing={syncMutation.isPending}
                isVerifying={verifyMutation.isPending}
                busyItemId={busyItemId}
              />
            )}

            {activeNav === "likes" && (
              <LikesView
                likes={likesItems}
                isLoading={
                  batchesQuery.isLoading ||
                  (effectiveBatchId !== null && batchDetailQuery.isLoading)
                }
                onUpdateLike={handleUpdateLike}
                onOpenInChrome={(link) => handleOpenInChrome(link)}
                busyLikeId={busyLikeId}
              />
            )}

            {activeNav === "spares" && (
              <SparesView
                items={sparesItems}
                isLoading={
                  batchesQuery.isLoading || (effectiveBatchId !== null && itemsQuery.isLoading)
                }
                onCopy={handleCopy}
                onOpenInChrome={(link) => handleOpenInChrome(link)}
              />
            )}

            {activeNav === "report" && (
              <ReportView
                reportMd={reportQuery.data?.report_md ?? batchDetailQuery.data?.report_md}
                reportFilename={reportFilename}
                isLoading={reportQuery.isLoading}
                onCopy={handleCopy}
              />
            )}

            {activeNav === "composer" && (
              <ComposerView
                onBuildIntent={handleBuildManualIntent}
                onCopy={handleCopy}
                isBuilding={buildIntentMutation.isPending}
              />
            )}
          </div>
        </main>
      </div>

      {/* shadcn Sonner Toaster */}
      <Toaster />
    </>
  );
}
