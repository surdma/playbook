import type {
  AppSettings,
  BatchSummary,
  BrowserCheckResponse,
  SettingsPatchPayload,
} from "../api/types";

export type NavSection = "queue" | "likes" | "spares" | "report" | "composer";

export interface SidebarStats {
  pendingQueue: number;
  pendingLikes: number;
  sparesCount: number;
  primeCount: number;
  sentCount: number;
  batchStatus: string;
}

export interface SidebarProps {
  batches: BatchSummary[];
  selectedBatchId: number | null;
  onSelectBatch: (id: number) => void;
  onRefresh: () => void;
  isRefreshing: boolean;
  activeNav: NavSection;
  onSelectNav: (nav: NavSection) => void;
  stats: SidebarStats;
  settings?: AppSettings;
  onUpdateSettings: (patch: SettingsPatchPayload) => void;
  browserStatus?: BrowserCheckResponse | null;
  browserCheckError?: boolean;
  isCheckingBrowser: boolean;
  onCheckBrowser: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

export function Sidebar({
  batches,
  selectedBatchId,
  onSelectBatch,
  onRefresh,
  isRefreshing,
  activeNav,
  onSelectNav,
  stats,
  settings,
  onUpdateSettings,
  browserStatus,
  browserCheckError = false,
  isCheckingBrowser,
  onCheckBrowser,
  mobileOpen,
  onCloseMobile,
}: SidebarProps) {
  const autoEnabled = !!settings?.autonomous_mode;
  const controls = settings?.autonomous_controls ?? {
    auto_reply: true,
    auto_quote: false,
    auto_like: true,
    auto_original: false,
    stagger_minutes: 12,
  };

  let cdpDotClass = "w-2 h-2 rounded-full bg-amber-400 shrink-0";
  let cdpLabel = "Checking Chrome CDP…";
  if (!isCheckingBrowser) {
    if (browserCheckError) {
      cdpDotClass = "w-2 h-2 rounded-full bg-red-400 shrink-0";
      cdpLabel = "CDP Check Failed";
    } else if (browserStatus?.attached) {
      cdpDotClass = "w-2 h-2 rounded-full bg-emerald-400 shrink-0";
      const cleanTitle = (browserStatus.title || browserStatus.url || "Home / X").replace(
        /^(\(\d+\)\s*)/,
        ""
      );
      cdpLabel = `CDP Attached · ${cleanTitle}`;
    } else if (browserStatus) {
      cdpDotClass = "w-2 h-2 rounded-full bg-amber-400 shrink-0";
      cdpLabel = "CDP Detached · Retry";
    }
  }

  const navDefs: {
    id: NavSection;
    label: string;
    badge?: number;
    icon: React.ReactNode;
  }[] = [
    {
      id: "queue",
      label: "Queue",
      badge: stats.pendingQueue,
      icon: (
        <svg
          className={`w-4 h-4 ${activeNav === "queue" ? "text-zinc-100" : "text-zinc-500"}`}
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.75"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <rect x="3" y="4" width="18" height="16" rx="2" />
          <line x1="7" y1="9" x2="17" y2="9" />
          <line x1="7" y1="13" x2="14" y2="13" />
        </svg>
      ),
    },
    {
      id: "likes",
      label: "Likes",
      badge: stats.pendingLikes,
      icon: (
        <svg
          className={`w-4 h-4 ${activeNav === "likes" ? "text-zinc-100" : "text-zinc-500"}`}
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.75"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z" />
        </svg>
      ),
    },
    {
      id: "spares",
      label: "Spares",
      badge: stats.sparesCount,
      icon: (
        <svg
          className={`w-4 h-4 ${activeNav === "spares" ? "text-zinc-100" : "text-zinc-500"}`}
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.75"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z" />
        </svg>
      ),
    },
    {
      id: "report",
      label: "Report",
      icon: (
        <svg
          className={`w-4 h-4 ${activeNav === "report" ? "text-zinc-100" : "text-zinc-500"}`}
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.75"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
          <polyline points="14 2 14 8 20 8" />
          <line x1="8" y1="13" x2="16" y2="13" />
          <line x1="8" y1="17" x2="13" y2="17" />
        </svg>
      ),
    },
    {
      id: "composer",
      label: "Composer",
      icon: (
        <svg
          className={`w-4 h-4 ${activeNav === "composer" ? "text-zinc-100" : "text-zinc-500"}`}
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.75"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <path d="M12 20h9" />
          <path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z" />
        </svg>
      ),
    },
  ];

  return (
    <>
      {mobileOpen && (
        <div
          onClick={onCloseMobile}
          className="fixed inset-0 z-30 bg-black/65 lg:hidden"
          aria-hidden="true"
        />
      )}

      <aside
        id="sidebar-drawer"
        aria-label="Primary navigation"
        className={`fixed lg:sticky top-0 left-0 z-40 h-dvh w-[264px] lg:w-[232px] ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        } lg:translate-x-0 transition-transform duration-200 bg-surface border-r border-line flex flex-col px-3 pt-4 pb-3.5 overflow-y-auto`}
      >
        {/* Brand Row */}
        <div className="flex items-center justify-between gap-2 px-1.5 mb-4">
          <div className="flex items-center gap-2.5 min-w-0">
            <div
              className="w-8 h-8 rounded-lg bg-elevated border border-lineDefault grid place-items-center shrink-0"
              aria-hidden="true"
            >
              <svg
                className="w-4 h-4 text-accent"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M4 9V5a1 1 0 0 1 1-1h4" />
                <path d="M15 4h4a1 1 0 0 1 1 1v4" />
                <path d="M20 15v4a1 1 0 0 1-1 1h-4" />
                <path d="M9 20H5a1 1 0 0 1-1-1v-4" />
                <rect x="9" y="9" width="6" height="6" rx="1" fill="currentColor" />
              </svg>
            </div>
            <div className="leading-tight min-w-0">
              <div className="text-[15px] font-bold tracking-tight text-zinc-100">
                AuraVibe
              </div>
              <div className="font-mono text-[11.5px] text-zinc-500">
                @{settings?.account ?? "surdma"}
              </div>
            </div>
          </div>

          <button
            type="button"
            onClick={onCloseMobile}
            aria-label="Close menu"
            className="lg:hidden w-8 h-8 rounded-md bg-elevated border border-lineDefault text-zinc-400 hover:text-zinc-100 inline-flex items-center justify-center cursor-pointer"
          >
            <svg
              className="w-4 h-4"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
            >
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>

        {/* Batch Selector + Refresh */}
        <div className="flex items-center gap-1.5 px-1 mb-4">
          <div className="relative flex-1 min-w-0">
            <select
              id="batchSelect"
              aria-label="Select AuraVibe batch"
              value={selectedBatchId ?? ""}
              onChange={(e) => {
                const v = Number(e.target.value);
                if (v) onSelectBatch(v);
              }}
              className="w-full py-1.5 pl-2.5 pr-6 appearance-none bg-input border border-lineDefault hover:border-lineStrong rounded-md text-[11.5px] font-medium tracking-tight text-zinc-100 focus:outline-none focus:ring-1 focus:ring-accent focus:border-accent cursor-pointer truncate"
            >
              {batches.length === 0 ? (
                <option value="">No batches yet</option>
              ) : (
                batches.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.date} · {b.slot}
                  </option>
                ))
              )}
            </select>
            <svg
              className="w-3.5 h-3.5 text-zinc-500 pointer-events-none absolute right-2 top-1/2 -translate-y-1/2"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <polyline points="6 9 12 15 18 9" />
            </svg>
          </div>
          <button
            type="button"
            onClick={onRefresh}
            title="Refresh batches"
            aria-label="Refresh batches"
            className="w-8 h-8 shrink-0 rounded-md bg-input border border-lineDefault hover:border-lineStrong hover:bg-elevated text-zinc-400 hover:text-zinc-100 inline-flex items-center justify-center transition cursor-pointer"
          >
            <svg
              className={`w-3.5 h-3.5 ${isRefreshing ? "animate-spin" : ""}`}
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
          </button>
        </div>

        {/* Primary Navigation */}
        <nav className="flex flex-col gap-0.5 mb-5" role="tablist" aria-label="Workspace views">
          {navDefs.map((item) => {
            const active = activeNav === item.id;
            return (
              <button
                key={item.id}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => {
                  onSelectNav(item.id);
                  onCloseMobile();
                }}
                className={`relative flex items-center justify-between w-full h-9 pl-3 pr-2.5 rounded-md text-[13.5px] font-medium transition cursor-pointer ${
                  active
                    ? "bg-elevated text-zinc-100"
                    : "text-zinc-400 hover:bg-white/[0.03] hover:text-zinc-100"
                }`}
              >
                {active && (
                  <span className="absolute left-0 top-1.5 bottom-1.5 w-[3px] rounded-r bg-accent" />
                )}
                <span className="inline-flex items-center gap-2.5">
                  {item.icon}
                  {item.label}
                </span>
                {item.badge !== undefined && (
                  <span
                    className={`font-mono text-[11px] tabular-nums min-w-[20px] h-[18px] px-1.5 rounded border inline-flex items-center justify-center ${
                      active
                        ? "bg-hover border-lineDefault text-zinc-100"
                        : "bg-input border-line text-zinc-400"
                    }`}
                  >
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* Compact Batch Summary Widget */}
        <div className="mx-1 mb-4 rounded-lg bg-input border border-line p-3 space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-[10.5px] font-semibold uppercase tracking-wider text-zinc-500">
              Batch Signal
            </span>
            <span className="font-mono text-[10.5px] text-zinc-400 capitalize">
              {stats.batchStatus.replace(/_/g, " ")}
            </span>
          </div>
          <div className="grid grid-cols-3 gap-1.5 text-center">
            <div className="rounded bg-surface border border-line/80 py-1.5">
              <div className="font-mono text-xs font-semibold text-emerald-400 tabular-nums">
                {stats.primeCount}
              </div>
              <div className="text-[9.5px] text-zinc-500 uppercase">Prime</div>
            </div>
            <div className="rounded bg-surface border border-line/80 py-1.5">
              <div className="font-mono text-xs font-semibold text-zinc-200 tabular-nums">
                {stats.pendingQueue}
              </div>
              <div className="text-[9.5px] text-zinc-500 uppercase">Left</div>
            </div>
            <div className="rounded bg-surface border border-line/80 py-1.5">
              <div className="font-mono text-xs font-semibold text-zinc-200 tabular-nums">
                {stats.sentCount}
              </div>
              <div className="text-[9.5px] text-zinc-500 uppercase">Sent</div>
            </div>
          </div>
        </div>

        {/* Runtime Controls Footer */}
        <div className="mt-auto pt-3.5 border-t border-line space-y-2.5">
          <div className="flex items-center justify-between px-1.5">
            <h2 className="text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
              Runtime
            </h2>
            <button
              type="button"
              onClick={onCheckBrowser}
              className="text-[11px] font-medium text-zinc-500 hover:text-zinc-200 px-1.5 py-0.5 rounded hover:bg-elevated transition cursor-pointer"
            >
              Verify CDP
            </button>
          </div>

          <button
            type="button"
            onClick={onCheckBrowser}
            title="Click to re-verify live Chrome DevTools CDP attachment"
            className="w-full flex items-center gap-2 px-2.5 py-1.5 rounded-md bg-input border border-line hover:border-lineDefault text-xs text-zinc-400 transition cursor-pointer"
          >
            <span className={cdpDotClass} />
            <span className="truncate">{cdpLabel}</span>
          </button>

          {/* Toggle Switches */}
          <div className="space-y-1.5 px-1">
            <div className="flex items-center justify-between py-1">
              <label
                htmlFor="toggleAuto"
                className="text-xs text-zinc-400 hover:text-zinc-200 cursor-pointer select-none"
              >
                Autonomous Mode
              </label>
              <label className="relative inline-flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  id="toggleAuto"
                  className="sr-only peer"
                  checked={autoEnabled}
                  onChange={(e) => onUpdateSettings({ autonomous_mode: e.target.checked })}
                />
                <div className="w-9 h-5 bg-elevated border border-lineDefault rounded-full peer peer-checked:bg-accent peer-checked:border-accent peer-focus-visible:ring-2 peer-focus-visible:ring-accent transition" />
                <div className="absolute left-[3px] top-[3px] w-3.5 h-3.5 bg-zinc-500 rounded-full transition peer-checked:translate-x-4 peer-checked:bg-white" />
              </label>
            </div>

            {autoEnabled && (
              <div className="rounded-md bg-input border border-line p-2.5 space-y-2">
                <div className="grid grid-cols-2 gap-1.5 text-[11.5px] text-zinc-400">
                  <label className="inline-flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={controls.auto_reply}
                      onChange={(e) =>
                        onUpdateSettings({
                          autonomous_controls: { auto_reply: e.target.checked },
                        })
                      }
                      className="rounded bg-surface border-lineDefault accent-accent"
                    />
                    Replies
                  </label>
                  <label className="inline-flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={controls.auto_quote}
                      onChange={(e) =>
                        onUpdateSettings({
                          autonomous_controls: { auto_quote: e.target.checked },
                        })
                      }
                      className="rounded bg-surface border-lineDefault accent-accent"
                    />
                    Quotes
                  </label>
                  <label className="inline-flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={controls.auto_like}
                      onChange={(e) =>
                        onUpdateSettings({
                          autonomous_controls: { auto_like: e.target.checked },
                        })
                      }
                      className="rounded bg-surface border-lineDefault accent-accent"
                    />
                    Likes
                  </label>
                  <label className="inline-flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={controls.auto_original}
                      onChange={(e) =>
                        onUpdateSettings({
                          autonomous_controls: { auto_original: e.target.checked },
                        })
                      }
                      className="rounded bg-surface border-lineDefault accent-accent"
                    />
                    Originals
                  </label>
                </div>
                <div className="flex items-center justify-between pt-2 border-t border-line text-[11.5px] text-zinc-400">
                  <label htmlFor="staggerMin">Stagger (min)</label>
                  <input
                    type="number"
                    id="staggerMin"
                    min={5}
                    max={60}
                    value={controls.stagger_minutes}
                    onChange={(e) => {
                      const v = Math.max(5, Math.min(60, parseInt(e.target.value || "12", 10)));
                      onUpdateSettings({ autonomous_controls: { stagger_minutes: v } });
                    }}
                    className="w-14 h-6 px-1.5 rounded bg-surface border border-lineDefault font-mono text-xs text-right text-zinc-100 tabular-nums"
                  />
                </div>
              </div>
            )}

            <div className="flex items-center justify-between py-1">
              <label
                htmlFor="toggleHeadless"
                className="text-xs text-zinc-400 hover:text-zinc-200 cursor-pointer select-none"
              >
                Headless Snapshot
              </label>
              <label className="relative inline-flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  id="toggleHeadless"
                  className="sr-only peer"
                  checked={settings?.headless_mode ?? true}
                  onChange={(e) => onUpdateSettings({ headless_mode: e.target.checked })}
                />
                <div className="w-9 h-5 bg-elevated border border-lineDefault rounded-full peer peer-checked:bg-[#2f2f38] peer-checked:border-lineStrong peer-focus-visible:ring-2 peer-focus-visible:ring-accent transition" />
                <div className="absolute left-[3px] top-[3px] w-3.5 h-3.5 bg-zinc-500 rounded-full transition peer-checked:translate-x-4 peer-checked:bg-zinc-100" />
              </label>
            </div>

            <div className="flex items-center justify-between py-1">
              <label
                htmlFor="toggleNicheLock"
                className="text-xs text-zinc-400 hover:text-zinc-200 cursor-pointer select-none"
              >
                Niche Lock
              </label>
              <label className="relative inline-flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  id="toggleNicheLock"
                  className="sr-only peer"
                  checked={settings?.niche_lock ?? true}
                  onChange={(e) => onUpdateSettings({ niche_lock: e.target.checked })}
                />
                <div className="w-9 h-5 bg-elevated border border-lineDefault rounded-full peer peer-checked:bg-[#2f2f38] peer-checked:border-lineStrong peer-focus-visible:ring-2 peer-focus-visible:ring-accent transition" />
                <div className="absolute left-[3px] top-[3px] w-3.5 h-3.5 bg-zinc-500 rounded-full transition peer-checked:translate-x-4 peer-checked:bg-zinc-100" />
              </label>
            </div>
          </div>
        </div>
      </aside>
    </>
  );
}
