import { useMemo, useState } from "react";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import type { EnrichedItem } from "@/api/types";
import { IntelPane } from "@/components/IntelPane";
import { PaginationBar, paginateList, type PageSize } from "@/components/PaginationBar";
import { getInitials, qualityPillClasses } from "@/lib/format";
import { cn } from "@/lib/utils";

export interface SparesViewProps {
  items: EnrichedItem[];
  isLoading: boolean;
  onCopy: (text: string, toastMsg: string) => void;
  onOpenInChrome?: (tapLink: string) => void;
}

export function SparesView({
  items,
  isLoading,
  onCopy,
  onOpenInChrome,
}: SparesViewProps) {
  const [page, setPage] = useState(1);
  const [size, setSize] = useState<PageSize>(4);

  const spares = useMemo(
    () =>
      [...items].sort(
        (a, b) => (b.growth?.score ?? -1) - (a.growth?.score ?? -1)
      ),
    [items]
  );

  if (isLoading) {
    return (
      <div className="flex flex-col gap-4" aria-label="Loading spare drafts">
        {[1, 2].map((n) => (
          <Card
            key={n}
            className="bg-surface border-line rounded-[10px] p-5 flex flex-col gap-3 shadow-none"
          >
            <Skeleton className="h-4 w-1/3 bg-elevated rounded" />
            <Skeleton className="h-24 w-full bg-elevated rounded" />
          </Card>
        ))}
      </div>
    );
  }

  if (!spares.length) {
    return (
      <Card className="bg-surface border-dashed border-lineDefault rounded-[10px] p-10 text-center text-xs text-zinc-500 shadow-none">
        No spare drafts in this batch.
      </Card>
    );
  }

  const pg = paginateList(spares, page, size);

  return (
    <div className="flex flex-col gap-4">
      {pg.slice.map((s, idx) => {
        const displayIdx =
          (pg.meta.page - 1) * (pg.meta.size === "all" ? spares.length : pg.meta.size) + idx;
        const ai = s.author_intel;
        const ti = s.thread_intel;
        const h = String(ai.handle || s.author_handle || "").replace(/^@/, "");
        const displayName = ai.display_name || h;
        const initials = getInitials(displayName, h);
        const text = s.text || "";

        return (
          <article key={s.id}>
            <Card className="bg-surface border-line rounded-[10px] overflow-hidden shadow-none">
              <div className="px-5 py-3.5 border-b border-line bg-white/[0.012] flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <Avatar className="size-9 rounded-lg border border-lineDefault">
                    <AvatarFallback className="rounded-lg bg-elevated font-mono text-xs font-semibold text-zinc-200">
                      {initials}
                    </AvatarFallback>
                  </Avatar>
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-semibold text-zinc-100">{displayName}</span>
                      <span className="font-mono text-xs text-zinc-500">@{h}</span>
                      {ai.cohort && (
                        <Badge
                          variant="outline"
                          className="px-1.5 py-0.5 rounded bg-elevated border-lineDefault text-[10.5px] font-normal text-zinc-300"
                        >
                          {ai.cohort}
                        </Badge>
                      )}
                    </div>
                    <div className="flex items-center gap-2 mt-0.5">
                      <span className="font-mono text-[11px] text-zinc-500">
                        S{String(displayIdx + 1).padStart(2, "0")}
                      </span>
                      <Badge
                        variant="outline"
                        className="px-1.5 py-0.5 rounded bg-elevated border-lineDefault text-[10px] uppercase font-semibold text-zinc-400"
                      >
                        spare
                      </Badge>
                      {s.flag_over_45 && (
                        <Badge
                          variant="outline"
                          className="px-1.5 py-0.5 rounded bg-amber-500/15 border-amber-500/35 text-[10px] font-semibold text-amber-300"
                        >
                          &gt;45m OLD
                        </Badge>
                      )}
                    </div>
                  </div>
                </div>

                {ti && (
                  <Badge
                    variant="outline"
                    className={cn(
                      "inline-flex items-center gap-1.5 h-[26px] px-2.5 py-0.5 rounded-md text-xs font-medium",
                      qualityPillClasses(s.growth?.tone || ti.grade_tone)
                    )}
                    title="Growth priority (growth score, then risk)"
                  >
                    <span className="font-mono font-semibold">
                      {s.growth?.score ?? ti.quality_score}
                    </span>
                    <span>{s.growth?.grade || ti.grade}</span>
                  </Badge>
                )}
              </div>

              <div className="grid grid-cols-1 xl:grid-cols-[minmax(0,1.04fr)_minmax(0,1.16fr)]">
                <IntelPane item={s} />

                <div className="p-4 sm:px-5 flex flex-col justify-between gap-3">
                  <div className="flex flex-col gap-2">
                    <span className="text-[10.5px] font-semibold uppercase tracking-wider text-zinc-500">
                      Backup Draft
                    </span>
                    {s.context && (
                      <div className="text-xs text-zinc-400 border-l-2 border-lineStrong pl-2.5">
                        {s.context}
                      </div>
                    )}
                  </div>
                  <div className="rounded-md bg-input border border-line p-3.5 text-sm text-zinc-100 leading-relaxed flex-1">
                    {text}
                  </div>
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <Button
                        render={<a href={s.tap_link} target="_blank" rel="noopener noreferrer" />}
                        nativeButton={false}
                        size="sm"
                        className="h-8 px-3.5 rounded-md bg-accent hover:bg-accent-hover text-white text-xs font-semibold shadow-none"
                      >
                        Open on X
                      </Button>
                      {onOpenInChrome && (
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          onClick={() => onOpenInChrome(s.tap_link)}
                          className="h-8 px-3 rounded-md bg-elevated hover:bg-hover border-lineDefault text-xs text-zinc-200 hover:text-zinc-100 shadow-none"
                        >
                          Open in Chrome
                        </Button>
                      )}
                    </div>
                    <div className="flex items-center gap-1">
                      {s.thread_url && (
                        <Button
                          render={
                            <a href={s.thread_url} target="_blank" rel="noopener noreferrer" />
                          }
                          nativeButton={false}
                          variant="ghost"
                          size="sm"
                          className="h-8 px-2.5 rounded-md text-xs text-zinc-400 hover:text-zinc-100 hover:bg-elevated"
                        >
                          Thread
                        </Button>
                      )}
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        onClick={() => onCopy(text, "Copied spare draft")}
                        className="h-8 px-2.5 rounded-md text-xs text-zinc-400 hover:text-zinc-100 hover:bg-elevated"
                      >
                        Copy
                      </Button>
                    </div>
                  </div>
                </div>
              </div>
            </Card>
          </article>
        );
      })}

      <PaginationBar
        meta={pg.meta}
        noun="spare drafts"
        sizeOptions={[4, 8, "all"]}
        onPageChange={(p) => {
          setPage(p);
          window.scrollTo?.({ top: 0, behavior: "smooth" });
        }}
        onSizeChange={(s) => {
          setSize(s);
          setPage(1);
        }}
      />
    </div>
  );
}
