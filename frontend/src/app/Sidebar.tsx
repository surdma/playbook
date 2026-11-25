import type * as React from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import { Sheet, SheetContent, SheetTitle } from "@/components/ui/sheet";
import { Switch } from "@/components/ui/switch";
import type {
  AppSettings,
  BatchSummary,
  BrowserCheckResponse,
  SettingsPatchPayload,
} from "@/api/types";
import { cn } from "@/lib/utils";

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
  onPullQueue?: () => void;
  isPulling?: boolean;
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

function SidebarBody({
  batches,
  selectedBatchId,
  onSelectBatch,
  onRefresh,
  isRefreshing,
  onPullQueue,
  isPulling = false,
  activeNav,
  onSelectNav,
  stats,
  settings,
  onUpdateSettings,
  browserStatus,
  browserCheckError = false,
  isCheckingBrowser,
  onCheckBrowser,
  onCloseMobile,
  isMobileSheet = false,
}: SidebarProps & { isMobileSheet?: boolean }) {
  const autoEnabled = !!settings?.autonomous_mode;
  const controls = settings?.autonomous_controls ?? {
    auto_reply: true,
    auto_quote: false,
    auto_like: true,
    auto_original: false,
    stagger_minutes: 12,
  };

  let cdpDotClass = "size-2 rounded-full bg-amber-400 shrink-0";
  let cdpLabel = "Checking Chrome CDP…";
  if (!isCheckingBrowser) {
    if (browserCheckError) {
      cdpDotClass = "size-2 rounded-full bg-red-400 shrink-0";
      cdpLabel = "CDP Check Failed";
    } else if (browserStatus?.attached) {
      cdpDotClass = "size-2 rounded-full bg-emerald-400 shrink-0";
      const cleanTitle = (browserStatus.title || browserStatus.url || "Home / X").replace(
        /^(\(\d+\)\s*)/,
        ""
      );
      cdpLabel = `CDP Attached · ${cleanTitle}`;
    } else if (browserStatus) {
      cdpDotClass = "size-2 rounded-full bg-amber-400 shrink-0";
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
          className={cn("size-4", activeNav === "queue" ? "text-zinc-100" : "text-zinc-500")}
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
          className={cn("size-4", activeNav === "likes" ? "text-zinc-100" : "text-zinc-500")}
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
          className={cn("size-4", activeNav === "spares" ? "text-zinc-100" : "text-zinc-500")}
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
          className={cn("size-4", activeNav === "report" ? "text-zinc-100" : "text-zinc-500")}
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
          className={cn("size-4", activeNav === "composer" ? "text-zinc-100" : "text-zinc-500")}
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

  const idPrefix = isMobileSheet ? "m-" : "";

  return (
    <div className="flex flex-col h-full px-3 pt-4 pb-3.5 overflow-y-auto bg-surface">
      {/* Brand Row */}
      <div className="flex items-center justify-between gap-2 px-1.5 mb-4">
        <div className="flex items-center gap-2.5 min-w-0">
          <div
            className="size-8 rounded-lg bg-elevated border border-lineDefault grid place-items-center shrink-0"
            aria-hidden="true"
          >
            <svg
              className="size-4 text-accent"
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
            <div className="text-[15px] font-bold tracking-tight text-zinc-100">AuraVibe</div>
            <div className="font-mono text-[11.5px] text-zinc-500">
              @{settings?.account ?? "surdma"}
            </div>
          </div>
        </div>
      </div>

      {/* Batch Selector + Refresh */}
      <div className="flex items-center gap-1.5 px-1 mb-2">
        <div className="flex-1 min-w-0">
          <Select
            items={
              batches.length > 0
                ? batches.map((b) => ({
                    label: `${b.date} · ${b.slot}`,
                    value: String(b.id),
                  }))
                : [{ label: "No active batch", value: null }]
            }
            value={selectedBatchId ? String(selectedBatchId) : null}
            onValueChange={(val) => {
              const id = Number(val);
              if (id) onSelectBatch(id);
            }}
            disabled={batches.length === 0}
          >
            <SelectTrigger
              aria-label="Select AuraVibe batch"
              className="w-full h-8 py-1.5 pl-2.5 pr-2 bg-input border-lineDefault hover:border-lineStrong rounded-md text-[11.5px] font-medium tracking-tight text-zinc-100 focus:ring-accent shadow-none"
            >
              <SelectValue />
            </SelectTrigger>
            <SelectContent className="bg-elevated border-lineDefault text-zinc-100">
              <SelectGroup>
                {batches.map((b) => (
                  <SelectItem
                    key={b.id}
                    value={String(b.id)}
                    className="text-xs focus:bg-hover focus:text-zinc-100"
                  >
                    {b.date} · {b.slot}
                  </SelectItem>
                ))}
              </SelectGroup>
            </SelectContent>
          </Select>
        </div>

        <Button
          type="button"
          variant="outline"
          size="icon"
          onClick={onRefresh}
          title="Refresh batches"
          aria-label="Refresh batches"
          className="size-8 shrink-0 rounded-md bg-input border-lineDefault hover:border-lineStrong hover:bg-elevated text-zinc-400 hover:text-zinc-100 shadow-none [&_svg]:size-3.5"
        >
          <svg
            className={cn(isRefreshing && "animate-spin")}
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
      </div>

      {/* Primary Pull Fresh Queue CTA (crawls X & purges old queues) */}
      {onPullQueue && (
        <div className="px-1 mb-4">
          <Button
            type="button"
            size="sm"
            disabled={isPulling}
            onClick={() => {
              onPullQueue();
              onCloseMobile();
            }}
            title="Crawl fresh X targets via attached Chrome CDP and purge previous queues (1h max age)"
            className="w-full h-8 px-2.5 rounded-md bg-accent hover:bg-accent-hover text-white text-xs font-semibold shadow-none gap-1.5 [&_svg]:size-3.5"
          >
            <svg
              className={cn(isPulling && "animate-spin")}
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
            <span>{isPulling ? "Pulling from X…" : "Pull Queue"}</span>
          </Button>
        </div>
      )}

      {/* Primary Navigation */}
      <nav className="flex flex-col gap-0.5 mb-5" role="tablist" aria-label="Workspace views">
        {navDefs.map((item) => {
          const active = activeNav === item.id;
          return (
            <Button
              key={item.id}
              type="button"
              variant="ghost"
              role="tab"
              aria-selected={active}
              onClick={() => {
                onSelectNav(item.id);
                onCloseMobile();
              }}
              className={cn(
                "relative flex items-center justify-between w-full h-9 pl-3 pr-2.5 rounded-md text-[13.5px] font-medium",
                active
                  ? "bg-elevated hover:bg-elevated text-zinc-100 hover:text-zinc-100"
                  : "text-zinc-400 hover:bg-white/[0.03] hover:text-zinc-100"
              )}
            >
              {active && (
                <span className="absolute left-0 top-1.5 bottom-1.5 w-[3px] rounded-r bg-accent" />
              )}
              <span className="inline-flex items-center gap-2.5">
                {item.icon}
                {item.label}
              </span>
              {item.badge !== undefined && (
                <Badge
                  variant="outline"
                  className={cn(
                    "font-mono text-[11px] font-normal tabular-nums min-w-[20px] h-[18px] px-1.5 py-0 rounded inline-flex items-center justify-center",
                    active
                      ? "bg-hover border-lineDefault text-zinc-100"
                      : "bg-input border-line text-zinc-400"
                  )}
                >
                  {item.badge}
                </Badge>
              )}
            </Button>
          );
        })}
      </nav>

      {/* Compact Batch Summary Widget */}
      <Card className="mx-1 mb-4 rounded-lg bg-input border-line p-3 flex flex-col gap-2 shadow-none">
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
      </Card>

      {/* Runtime Controls Footer */}
      <div className="mt-auto flex flex-col gap-2.5">
        <Separator className="bg-line mb-1" />
        <div className="flex items-center justify-between px-1.5">
          <h2 className="text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
            Runtime
          </h2>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={onCheckBrowser}
            className="h-auto text-[11px] font-medium text-zinc-500 hover:text-zinc-200 px-1.5 py-0.5 rounded hover:bg-elevated"
          >
            Verify CDP
          </Button>
        </div>

        <Button
          type="button"
          variant="outline"
          onClick={onCheckBrowser}
          title="Click to re-verify live Chrome DevTools CDP attachment"
          className="w-full h-auto justify-start gap-2 px-2.5 py-1.5 rounded-md bg-input border-line hover:border-lineDefault hover:bg-input text-xs font-normal text-zinc-400 hover:text-zinc-300 shadow-none"
        >
          <span className={cdpDotClass} />
          <span className="truncate">{cdpLabel}</span>
        </Button>

        {/* shadcn Switch Controls */}
        <div className="flex flex-col gap-1.5 px-1">
          <Label className="flex items-center justify-between py-1 text-xs font-normal text-zinc-400 hover:text-zinc-200 cursor-pointer select-none">
            <span>Autonomous Mode</span>
            <Switch
              id={`${idPrefix}toggleAuto`}
              checked={autoEnabled}
              onCheckedChange={(checked) => onUpdateSettings({ autonomous_mode: checked })}
            />
          </Label>

          {autoEnabled && (
            <Card className="rounded-md bg-input border-line p-2.5 flex flex-col gap-2 shadow-none">
              <div className="grid grid-cols-2 gap-1.5 text-[11.5px] text-zinc-400">
                {(
                  [
                    ["auto_reply", "Replies"],
                    ["auto_quote", "Quotes"],
                    ["auto_like", "Likes"],
                    ["auto_original", "Originals"],
                  ] as const
                ).map(([key, label]) => (
                  <label key={key} className="inline-flex items-center gap-1.5 cursor-pointer">
                    <Checkbox
                      checked={controls[key]}
                      onCheckedChange={(checked) =>
                        onUpdateSettings({
                          autonomous_controls: { [key]: Boolean(checked) },
                        })
                      }
                      className="size-3.5 border-lineDefault bg-surface data-checked:bg-accent data-checked:border-accent data-checked:text-white"
                    />
                    <span>{label}</span>
                  </label>
                ))}
              </div>
              <Separator className="bg-line" />
              <div className="flex items-center justify-between text-[11.5px] text-zinc-400">
                <Label
                  htmlFor={`${idPrefix}staggerMin`}
                  className="text-[11.5px] font-normal text-zinc-400"
                >
                  Stagger (min)
                </Label>
                <Input
                  type="number"
                  id={`${idPrefix}staggerMin`}
                  min={5}
                  max={60}
                  value={controls.stagger_minutes}
                  onChange={(e) => {
                    const v = Math.max(5, Math.min(60, parseInt(e.target.value || "12", 10)));
                    onUpdateSettings({ autonomous_controls: { stagger_minutes: v } });
                  }}
                  className="w-14 h-6 px-1.5 rounded bg-surface border-lineDefault font-mono text-xs text-right text-zinc-100 tabular-nums shadow-none"
                />
              </div>
            </Card>
          )}

          <Label className="flex items-center justify-between py-1 text-xs font-normal text-zinc-400 hover:text-zinc-200 cursor-pointer select-none">
            <span>Headless Snapshot</span>
            <Switch
              id={`${idPrefix}toggleHeadless`}
              checked={settings?.headless_mode ?? true}
              onCheckedChange={(checked) => onUpdateSettings({ headless_mode: checked })}
              className="data-checked:bg-[#2f2f38] data-checked:border-lineStrong"
              thumbClassName="data-checked:bg-zinc-100"
            />
          </Label>

          <Label className="flex items-center justify-between py-1 text-xs font-normal text-zinc-400 hover:text-zinc-200 cursor-pointer select-none">
            <span>Niche Lock</span>
            <Switch
              id={`${idPrefix}toggleNicheLock`}
              checked={settings?.niche_lock ?? true}
              onCheckedChange={(checked) => onUpdateSettings({ niche_lock: checked })}
              className="data-checked:bg-[#2f2f38] data-checked:border-lineStrong"
              thumbClassName="data-checked:bg-zinc-100"
            />
          </Label>
        </div>
      </div>
    </div>
  );
}

export function Sidebar(props: SidebarProps) {
  return (
    <>
      {/* Desktop Sticky 232px Sidebar */}
      <aside
        id="sidebar-drawer"
        aria-label="Primary navigation"
        className="hidden lg:block sticky top-0 left-0 h-dvh w-[232px] border-r border-line bg-surface"
      >
        <SidebarBody {...props} />
      </aside>

      {/* Mobile shadcn Sheet Drawer */}
      <Sheet open={props.mobileOpen} onOpenChange={(open) => !open && props.onCloseMobile()}>
        <SheetContent
          side="left"
          className="w-[264px] p-0 bg-surface border-r border-line text-zinc-100"
        >
          <SheetTitle className="sr-only">Primary navigation</SheetTitle>
          <SidebarBody {...props} isMobileSheet />
        </SheetContent>
      </Sheet>
    </>
  );
}
