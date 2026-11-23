import {
  FileText,
  Heart,
  Layers,
  ListChecks,
  MonitorCheck,
  PenSquare,
  Radio,
  RefreshCw,
  Settings,
  X,
} from "lucide-react";
import type { AppSettings, BatchSummary, BrowserCheckResponse } from "../api/types";
import { Badge } from "../components/Badge";
import { Button } from "../components/Button";
import { Progress } from "../components/Progress";
import { cn } from "../lib/cn";

export type NavSection = "queue" | "spares" | "likes" | "report" | "composer" | "settings";

interface NavItemDef {
  id: NavSection;
  label: string;
  icon: typeof ListChecks;
  phaseNote?: string;
}

const NAV_ITEMS: NavItemDef[] = [
  { id: "queue", label: "Queue", icon: ListChecks },
  { id: "spares", label: "Spares", icon: Layers, phaseNote: "Phase 3" },
  { id: "likes", label: "Likes", icon: Heart, phaseNote: "Phase 3" },
  { id: "report", label: "Report", icon: FileText, phaseNote: "Phase 3" },
  { id: "composer", label: "Composer", icon: PenSquare, phaseNote: "Phase 4" },
  { id: "settings", label: "Settings", icon: Settings, phaseNote: "Phase 4" },
];

export interface SidebarProps {
  batches: BatchSummary[];
  selectedBatchId: number | null;
  onSelectBatch: (id: number) => void;
  activeNav: NavSection;
  onSelectNav: (nav: NavSection) => void;
  settings?: AppSettings;
  usedIdsCount?: number;
  browserStatus?: BrowserCheckResponse | null;
  isCheckingBrowser?: boolean;
  onCheckBrowser?: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

export function Sidebar({
  batches,
  selectedBatchId,
  onSelectBatch,
  activeNav,
  onSelectNav,
  settings,
  usedIdsCount,
  browserStatus,
  isCheckingBrowser = false,
  onCheckBrowser,
  mobileOpen,
  onCloseMobile,
}: SidebarProps) {
  const activeBatch = batches.find((b) => b.id === selectedBatchId) ?? null;

  const content = (
    <div className="flex h-full flex-col justify-between bg-obsidian-inset border-r border-obsidian-border-subtle">
      <div className="space-y-5 p-4">
        {/* Brand */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-control bg-vermilion text-white">
              <Radio className="h-4 w-4" strokeWidth={1.9} />
            </div>
            <div>
              <div className="text-sm font-semibold tracking-tight text-zinc-100">
                AuraVibe
              </div>
              <div className="font-mono text-[11px] text-zinc-400">
                @{settings?.account ?? "surdma"}
              </div>
            </div>
          </div>

          <button
            type="button"
            aria-label="Close navigation"
            onClick={onCloseMobile}
            className="flex h-11 w-11 items-center justify-center rounded-control text-zinc-400 hover:bg-obsidian-elevated hover:text-zinc-100 lg:hidden focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-vermilion"
          >
            <X className="h-4 w-4" strokeWidth={1.7} />
          </button>
        </div>

        {/* Batch Selector */}
        <div className="space-y-1.5">
          <label
            htmlFor="batch-select"
            className="block text-[11px] font-medium uppercase tracking-wider text-zinc-400"
          >
            Active Batch
          </label>
          <select
            id="batch-select"
            value={selectedBatchId ?? ""}
            onChange={(e) => {
              const val = Number(e.target.value);
              if (val) onSelectBatch(val);
            }}
            disabled={batches.length === 0}
            className="w-full min-h-[40px] rounded-control border border-obsidian-border-default bg-obsidian-input px-2.5 py-1.5 font-mono text-xs text-zinc-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-vermilion disabled:opacity-50"
          >
            {batches.length === 0 ? (
              <option value="">No batches</option>
            ) : (
              batches.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.date} · {b.slot} ({b.queue_count})
                </option>
              ))
            )}
          </select>
        </div>

        {/* Navigation */}
        <nav aria-label="Primary navigation" className="space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeNav === item.id;
            const count =
              item.id === "queue"
                ? activeBatch?.queue_count
                : item.id === "spares"
                  ? activeBatch?.spares_count
                  : item.id === "likes"
                    ? activeBatch?.likes_count
                    : undefined;
            return (
              <button
                key={item.id}
                type="button"
                aria-current={active ? "page" : undefined}
                onClick={() => {
                  onSelectNav(item.id);
                  onCloseMobile();
                }}
                className={cn(
                  "relative flex w-full min-h-[44px] lg:min-h-[36px] items-center justify-between rounded-control px-2.5 py-1.5 text-sm font-medium transition-colors duration-150 cursor-pointer",
                  "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-vermilion",
                  active
                    ? "bg-obsidian-elevated text-zinc-100"
                    : "text-zinc-400 hover:bg-obsidian-surface hover:text-zinc-200"
                )}
              >
                {active && (
                  <span
                    aria-hidden="true"
                    className="absolute left-0 top-1.5 bottom-1.5 w-0.5 rounded-pill bg-vermilion"
                  />
                )}
                <span className="flex items-center gap-2.5">
                  <Icon className="h-4 w-4" strokeWidth={1.7} />
                  <span>{item.label}</span>
                </span>
                {count !== undefined ? (
                  <span className="font-mono text-xs text-zinc-400 tabular-nums">
                    {count}
                  </span>
                ) : item.phaseNote ? (
                  <span className="text-[10px] text-zinc-500">{item.phaseNote}</span>
                ) : null}
              </button>
            );
          })}
        </nav>

        {/* Batch Signal Summary */}
        {activeBatch && (
          <div className="space-y-2 rounded-card border border-obsidian-border-subtle bg-obsidian-surface p-3">
            <div className="flex items-center justify-between text-xs">
              <span className="font-medium text-zinc-300">Batch Progress</span>
              <span className="font-mono text-zinc-400 tabular-nums">
                {activeBatch.sent_count}/{activeBatch.queue_count} sent
              </span>
            </div>
            <Progress
              value={activeBatch.sent_count}
              max={activeBatch.queue_count}
              label="Batch sent progress"
            />
            {activeBatch.window && (
              <div className="font-mono text-[11px] text-zinc-400">
                {activeBatch.window}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Runtime Footer */}
      <div className="space-y-2.5 border-t border-obsidian-border-subtle p-4 text-xs">
        <div className="flex items-center justify-between">
          <span className="text-zinc-400">Chrome CDP</span>
          <Badge
            tone={
              browserStatus?.attached
                ? "prime"
                : browserStatus
                  ? "stale"
                  : "neutral"
            }
          >
            <MonitorCheck className="h-3 w-3" strokeWidth={1.7} />
            <span>
              {browserStatus?.attached
                ? "Attached"
                : browserStatus
                  ? "Detached"
                  : "Unchecked"}
            </span>
          </Badge>
        </div>
        {onCheckBrowser && (
          <Button
            variant="secondary"
            size="sm"
            className="w-full"
            disabled={isCheckingBrowser}
            onClick={onCheckBrowser}
          >
            <RefreshCw
              className={cn("h-3.5 w-3.5", isCheckingBrowser && "animate-spin")}
              strokeWidth={1.7}
            />
            <span>{isCheckingBrowser ? "Checking Chrome..." : "Check Chrome"}</span>
          </Button>
        )}
        <div className="flex items-center justify-between pt-1">
          <span className="text-zinc-400">Mode</span>
          <Badge tone={settings?.autonomous_mode ? "vermilion" : "neutral"}>
            {settings?.autonomous_mode ? "Autonomous" : "Manual"}
          </Badge>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-zinc-400">Headless</span>
          <span className="font-mono text-zinc-300">
            {settings?.headless_mode ?? true ? "ON" : "OFF"}
          </span>
        </div>
        {usedIdsCount !== undefined && (
          <div className="flex items-center justify-between">
            <span className="text-zinc-400">Used IDs</span>
            <span className="font-mono text-zinc-300 tabular-nums">{usedIdsCount}</span>
          </div>
        )}
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden w-[248px] shrink-0 lg:block">{content}</aside>
      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden" role="dialog" aria-modal="true">
          <div
            className="fixed inset-0 bg-black/60"
            aria-hidden="true"
            onClick={onCloseMobile}
          />
          <div className="relative z-10 w-[264px] max-w-[82vw]">{content}</div>
        </div>
      )}
    </>
  );
}
