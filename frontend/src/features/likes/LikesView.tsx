import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import type { LikeStatus, LikeTarget } from "@/api/types";
import { PaginationBar, paginateList, type PageSize } from "@/components/PaginationBar";
import { cn } from "@/lib/utils";

export interface LikesViewProps {
  likes: LikeTarget[];
  isLoading: boolean;
  onUpdateLike: (likeId: number, status: LikeStatus) => void;
  onOpenInChrome?: (tapLink: string) => void;
  busyLikeId?: number | null;
}

export function LikesView({
  likes,
  isLoading,
  onUpdateLike,
  onOpenInChrome,
  busyLikeId = null,
}: LikesViewProps) {
  const [page, setPage] = useState(1);
  const [size, setSize] = useState<PageSize>(5);

  if (isLoading) {
    return (
      <div className="flex flex-col gap-3" aria-label="Loading like targets">
        {[1, 2, 3].map((n) => (
          <Skeleton
            key={n}
            className="bg-surface border border-line rounded-[10px] px-5 py-4 h-16"
          />
        ))}
      </div>
    );
  }

  if (!likes.length) {
    return (
      <Card className="bg-surface border-dashed border-lineDefault rounded-[10px] p-10 text-center text-xs text-zinc-500 shadow-none">
        No like targets in this batch.
      </Card>
    );
  }

  const pg = paginateList(likes, page, size);

  return (
    <div className="flex flex-col gap-3">
      {pg.slice.map((l) => {
        const done = l.status === "done";
        const h = String(l.handle || "").replace(/^@/, "");
        const isBusy = busyLikeId === l.id;
        return (
          <article key={l.id}>
            <Card
              className={cn(
                "bg-surface border-line hover:border-lineDefault rounded-[10px] px-5 py-3.5 flex flex-wrap items-center justify-between gap-3 shadow-none transition",
                done && "opacity-60"
              )}
            >
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2.5">
                  <a
                    href={`https://x.com/${h}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-sm font-semibold text-zinc-100 hover:underline"
                  >
                    @{h}
                  </a>
                  <span className="font-mono text-xs text-zinc-500">ID {l.tweet_id}</span>
                  <span
                    className={cn(
                      "inline-flex items-center gap-1.5 text-xs",
                      done ? "text-emerald-400" : "text-zinc-400"
                    )}
                  >
                    {done ? "Done" : "Pending"}
                    <span
                      className={cn(
                        "size-1.5 rounded-full",
                        done ? "bg-emerald-400" : "bg-zinc-500"
                      )}
                    />
                  </span>
                </div>
                {l.why && <p className="text-xs text-zinc-400 mt-1">{l.why}</p>}
              </div>

              <div className="flex items-center gap-2 shrink-0">
                <Button
                  render={<a href={l.tap_link} target="_blank" rel="noopener noreferrer" />}
                  nativeButton={false}
                  size="sm"
                  className="h-8 px-3.5 rounded-md bg-accent hover:bg-accent-hover text-white text-xs font-semibold shadow-none"
                >
                  Like on X
                </Button>
                {onOpenInChrome && (
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    disabled={isBusy}
                    onClick={() => onOpenInChrome(l.tap_link)}
                    className="h-8 px-3 rounded-md bg-elevated hover:bg-hover border-lineDefault text-xs text-zinc-200 hover:text-zinc-100 shadow-none"
                  >
                    Open in Chrome
                  </Button>
                )}
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  disabled={isBusy}
                  onClick={() => onUpdateLike(l.id, done ? "unsent" : "done")}
                  className={cn(
                    "h-8 px-2.5 rounded-md text-xs hover:bg-elevated",
                    done
                      ? "text-emerald-400 hover:text-emerald-300"
                      : "text-zinc-400 hover:text-zinc-100"
                  )}
                >
                  {done ? "Undo" : "Mark Done"}
                </Button>
              </div>
            </Card>
          </article>
        );
      })}

      <PaginationBar
        meta={pg.meta}
        noun="like targets"
        sizeOptions={[5, 10, "all"]}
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
