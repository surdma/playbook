import { Menu } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import {
  useBatches,
  useBatchItems,
  useHealth,
  useSettings,
} from "../api/queries";
import { Badge } from "../components/Badge";
import { Card } from "../components/Card";
import { ToastStack, type ToastMessage } from "../components/Toast";
import { QueueView } from "../features/queue/QueueView";
import { Sidebar, type NavSection } from "./Sidebar";

export function App() {
  const [selectedBatchId, setSelectedBatchId] = useState<number | null>(null);
  const [activeNav, setActiveNav] = useState<NavSection>("queue");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [toasts, setToasts] = useState<ToastMessage[]>([]);

  const health = useHealth();
  const batchesQuery = useBatches();
  const settingsQuery = useSettings();

  const batches = batchesQuery.data ?? [];
  const effectiveBatchId = selectedBatchId ?? batches[0]?.id ?? null;
  const itemsQuery = useBatchItems(effectiveBatchId);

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
          () => pushToast("success", "Draft copied to clipboard"),
          () => pushToast("error", "Clipboard write blocked")
        );
      } else {
        pushToast("success", "Draft selected");
      }
    },
    [pushToast]
  );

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
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex items-center justify-between gap-3 border-b border-obsidian-border-subtle bg-obsidian-canvas/95 px-4 py-3 backdrop-blur-sm lg:px-6">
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

          <div className="flex items-center gap-2">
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
          {activeNav === "queue" ? (
            <QueueView
              items={itemsQuery.data?.queue ?? []}
              isLoading={batchesQuery.isLoading || (effectiveBatchId !== null && itemsQuery.isLoading)}
              error={(batchesQuery.error || itemsQuery.error) as Error | null}
              onRetry={() => {
                batchesQuery.refetch();
                itemsQuery.refetch();
              }}
              onCopy={handleCopy}
              hasBatch={effectiveBatchId !== null}
            />
          ) : (
            <Card className="p-6">
              <h2 className="text-sm font-semibold text-zinc-100 capitalize">
                {activeNav} view scheduled in next phase
              </h2>
              <p className="mt-1 text-xs text-zinc-400">
                Phase 1 ships the typed API v1 read layer and Queue view parity at /app.
                Spares, Likes, Report land in Phase 3; Composer and Settings in Phase 4.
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
