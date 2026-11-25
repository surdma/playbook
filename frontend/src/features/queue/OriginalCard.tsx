import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import type { EnrichedItem, ItemStatus } from "@/api/types";
import { DraftChecksRow } from "@/components/DraftChecksRow";
import { getDraftChecks } from "@/lib/format";
import { cn } from "@/lib/utils";

export interface OriginalCardProps {
  item: EnrichedItem;
  onCopy: (text: string, toastMsg: string) => void;
  onUpdateStatus?: (itemId: number, status: ItemStatus, text?: string) => void;
  onOpenInChrome?: (tapLink: string, itemId: number) => void;
  isBusy?: boolean;
}

export function OriginalCard({
  item,
  onCopy,
  onUpdateStatus,
  onOpenInChrome,
  isBusy = false,
}: OriginalCardProps) {
  const variants = item.draft_variants.length
    ? item.draft_variants
    : [
        {
          label: "Option 1",
          angle: "Raw Field Notes",
          text: item.text || "",
          tap_link: item.tap_link || "",
        },
      ];

  const [activeVarIdx, setActiveVarIdx] = useState(0);
  const current = variants[Math.min(activeVarIdx, variants.length - 1)];
  const checks = getDraftChecks(current.text);

  const st = item.item_status || "unsent";
  const stLabel = st === "unsent" ? "Pending" : st === "sent" ? "Sent" : "Skipped";
  const stDot =
    st === "sent" ? "bg-emerald-400" : st === "skipped" ? "bg-red-400" : "bg-zinc-500";
  const idx = String(item.n).padStart(2, "0");
  const effectiveTapLink = current.tap_link || item.tap_link;

  return (
    <article>
      <Card
        className={cn(
          "bg-surface border-line hover:border-lineDefault rounded-[10px] overflow-hidden shadow-none transition",
          st === "sent" && "opacity-70",
          st === "skipped" && "opacity-50"
        )}
      >
        {/* Compact Original Card Header */}
        <div className="px-3.5 py-2.5 border-b border-line bg-white/[0.015] flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 min-w-0">
            <span className="font-mono text-[11px] text-zinc-500 tabular-nums">#{idx}</span>
            <Badge
              variant="outline"
              className="px-1.5 py-0.5 rounded bg-accent/15 border-accent/40 text-[9.5px] font-semibold uppercase tracking-wider text-orange-300"
            >
              Original
            </Badge>
            <span className="text-xs font-medium text-zinc-300 truncate">
              {item.section || "@surdma"}
            </span>
          </div>
          <span
            className={cn(
              "inline-flex items-center gap-1.5 text-[11px] font-medium shrink-0",
              st === "sent"
                ? "text-emerald-400"
                : st === "skipped"
                  ? "text-zinc-500"
                  : "text-zinc-400"
            )}
          >
            <span className="font-mono text-zinc-500">{item.send_at || ""}</span>
            <span className={cn("size-1.5 rounded-full", stDot)} title={stLabel} />
          </span>
        </div>

        {/* Variant Tabs */}
        <div className="px-3 border-b border-line flex items-center justify-between gap-1 bg-white/[0.01]">
          <Tabs
            value={String(activeVarIdx)}
            onValueChange={(v) => setActiveVarIdx(Number(v))}
          >
            <TabsList
              aria-label={`Original draft versions #${idx}`}
              className="h-auto p-0 bg-transparent rounded-none flex items-center -mb-px"
            >
              {variants.map((v, i) => (
                <TabsTrigger
                  key={`${v.label}-${i}`}
                  value={String(i)}
                  className="px-2.5 py-1.5 rounded-none text-[11.5px] font-medium border-b-2 border-transparent text-zinc-500 hover:text-zinc-300 data-active:border-accent data-active:text-zinc-100 data-active:bg-white/[0.02] data-active:shadow-none inline-flex items-center gap-1 cursor-pointer"
                >
                  <span>V{i + 1}</span>
                  <span className="text-[10px] opacity-75 font-normal">{v.angle}</span>
                </TabsTrigger>
              ))}
            </TabsList>
          </Tabs>

          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() =>
              onCopy(current.text, `Copied #${idx} V${activeVarIdx + 1} (${current.angle})`)
            }
            title="Copy selected draft"
            className="h-6 px-2 rounded bg-elevated hover:bg-hover border-lineDefault text-[10.5px] font-medium text-zinc-300 hover:text-zinc-100 shadow-none gap-1 [&_svg]:size-3"
          >
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <rect width="14" height="14" x="8" y="8" rx="2" ry="2" />
              <path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2" />
            </svg>
            <span>Copy</span>
          </Button>
        </div>

        {/* Read-Only Original Copy */}
        <div className="p-3.5 flex flex-col gap-2.5">
          {item.context && (
            <p className="text-[11.5px] text-zinc-400 leading-snug border-l-2 border-lineStrong pl-2">
              {item.context}
            </p>
          )}

          <div className="rounded-md bg-input border border-line p-3 flex flex-col gap-2">
            <p className="text-[13.5px] leading-[1.6] text-zinc-100 whitespace-pre-line break-words select-all">
              {current.text}
            </p>
            <Separator className="bg-line/70" />
            <div className="flex items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-1">
                <DraftChecksRow checks={checks} />
              </div>
              <span
                className={cn(
                  "font-mono text-[10.5px] tabular-nums shrink-0",
                  checks.len > 280
                    ? "text-red-400 font-semibold"
                    : checks.len >= 260
                      ? "text-amber-400"
                      : "text-zinc-500"
                )}
              >
                {checks.len}/280
              </span>
            </div>
          </div>

          {/* Actions */}
          <div className="flex items-center justify-between gap-1.5 pt-0.5">
            <div className="flex items-center gap-1.5">
              <Button
                render={<a href={effectiveTapLink} target="_blank" rel="noopener noreferrer" />}
                nativeButton={false}
                size="sm"
                className="h-7 px-3 rounded-md bg-accent hover:bg-accent-hover text-white text-[11.5px] font-semibold shadow-none"
              >
                Post Original
              </Button>
              {onOpenInChrome && (
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={isBusy}
                  onClick={() => onOpenInChrome(effectiveTapLink, item.id)}
                  className="h-7 px-2.5 rounded-md bg-elevated hover:bg-hover border-lineDefault text-zinc-200 hover:text-zinc-100 text-[11.5px] font-medium shadow-none"
                >
                  Chrome
                </Button>
              )}
            </div>

            {onUpdateStatus && (
              <div className="flex items-center gap-0.5">
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  disabled={isBusy}
                  onClick={() =>
                    onUpdateStatus(item.id, st === "sent" ? "unsent" : "sent", current.text)
                  }
                  className={cn(
                    "h-7 px-2 rounded text-[11px] font-medium hover:bg-elevated",
                    st === "sent"
                      ? "text-emerald-400 hover:text-emerald-300"
                      : "text-zinc-400 hover:text-zinc-100"
                  )}
                >
                  {st === "sent" ? "Unsent" : "Sent"}
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  disabled={isBusy}
                  onClick={() =>
                    onUpdateStatus(
                      item.id,
                      st === "skipped" ? "unsent" : "skipped",
                      current.text
                    )
                  }
                  className="h-7 px-2 rounded text-[11px] font-medium text-zinc-400 hover:text-zinc-100 hover:bg-elevated"
                >
                  {st === "skipped" ? "Restore" : "Skip"}
                </Button>
              </div>
            )}
          </div>
        </div>
      </Card>
    </article>
  );
}
