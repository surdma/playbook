import { useState } from "react";
import type { LikeStatus, LikeTarget } from "../../api/types";
import { PaginationBar, paginateList, type PageSize } from "../../components/PaginationBar";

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
      <div className="space-y-3" aria-label="Loading like targets">
        {[1, 2, 3].map((n) => (
          <div
            key={n}
            className="bg-surface border border-line rounded-[10px] px-5 py-4 h-16 animate-pulse"
          />
        ))}
      </div>
    );
  }

  if (!likes.length) {
    return (
      <div className="bg-surface border border-dashed border-lineDefault rounded-[10px] p-10 text-center text-xs text-zinc-500">
        No like targets in this batch.
      </div>
    );
  }

  const pg = paginateList(likes, page, size);

  return (
    <div className="space-y-3">
      {pg.slice.map((l) => {
        const done = l.status === "done";
        const h = String(l.handle || "").replace(/^@/, "");
        const isBusy = busyLikeId === l.id;
        return (
          <article
            key={l.id}
            className={`bg-surface border border-line hover:border-lineDefault rounded-[10px] px-5 py-3.5 flex flex-wrap items-center justify-between gap-3 transition ${
              done ? "opacity-60" : ""
            }`}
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
                  className={`inline-flex items-center gap-1.5 text-xs ${
                    done ? "text-emerald-400" : "text-zinc-400"
                  }`}
                >
                  {done ? "Done" : "Pending"}
                  <span
                    className={`w-1.5 h-1.5 rounded-full ${
                      done ? "bg-emerald-400" : "bg-zinc-500"
                    }`}
                  />
                </span>
              </div>
              {l.why && <p className="text-xs text-zinc-400 mt-1">{l.why}</p>}
            </div>

            <div className="flex items-center gap-2 shrink-0">
              <a
                href={l.tap_link}
                target="_blank"
                rel="noopener noreferrer"
                className="h-8 px-3.5 rounded-md bg-accent hover:bg-accent-hover text-white text-xs font-semibold inline-flex items-center"
              >
                Like on X
              </a>
              {onOpenInChrome && (
                <button
                  type="button"
                  disabled={isBusy}
                  onClick={() => onOpenInChrome(l.tap_link)}
                  className="h-8 px-3 rounded-md bg-elevated hover:bg-hover border border-lineDefault text-xs text-zinc-200 cursor-pointer disabled:opacity-50"
                >
                  Open in Chrome
                </button>
              )}
              <button
                type="button"
                disabled={isBusy}
                onClick={() => onUpdateLike(l.id, done ? "unsent" : "done")}
                className={`h-8 px-2.5 rounded-md text-xs ${
                  done ? "text-emerald-400" : "text-zinc-400 hover:text-zinc-100"
                } hover:bg-elevated cursor-pointer disabled:opacity-50`}
              >
                {done ? "Undo" : "Mark Done"}
              </button>
            </div>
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
