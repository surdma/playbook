import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { cn } from "@/lib/utils";

export type PageSize = number | "all";

export interface PaginationMeta {
  page: number;
  size: PageSize;
  total: number;
  totalPages: number;
  startNum: number;
  endNum: number;
}

export function paginateList<T>(
  items: T[],
  page: number,
  size: PageSize
): { slice: T[]; meta: PaginationMeta } {
  const total = items.length;
  const effSize = size === "all" ? Math.max(total, 1) : size;
  const totalPages = Math.max(1, Math.ceil(total / effSize));
  const safePage = Math.max(1, Math.min(page, totalPages));
  const startIdx = (safePage - 1) * effSize;
  const slice = items.slice(startIdx, startIdx + effSize);
  return {
    slice,
    meta: {
      page: safePage,
      size,
      total,
      totalPages,
      startNum: total ? startIdx + 1 : 0,
      endNum: Math.min(startIdx + effSize, total),
    },
  };
}

export interface PaginationBarProps {
  meta: PaginationMeta;
  noun: string;
  sizeOptions: PageSize[];
  compact?: boolean;
  onPageChange: (page: number) => void;
  onSizeChange: (size: PageSize) => void;
}

export function PaginationBar({
  meta,
  noun,
  sizeOptions,
  compact = false,
  onPageChange,
  onSizeChange,
}: PaginationBarProps) {
  if (meta.total === 0) return null;
  if (compact && meta.totalPages <= 1) return null;
  const numericSizes = sizeOptions.filter((v): v is number => typeof v === "number");
  if (!compact && numericSizes.length > 0 && meta.total <= Math.min(...numericSizes)) {
    return null;
  }

  const pageNums: (number | "…")[] = [];
  for (let p = 1; p <= meta.totalPages; p++) {
    if (p === 1 || p === meta.totalPages || Math.abs(p - meta.page) <= 1) {
      pageNums.push(p);
    } else if (pageNums[pageNums.length - 1] !== "…") {
      pageNums.push("…");
    }
  }

  return (
    <nav
      aria-label={`${noun} pagination`}
      className={cn(
        "flex flex-wrap items-center justify-between gap-3 rounded-[10px] bg-surface border border-line",
        compact ? "px-3 py-2" : "px-4 py-2.5"
      )}
    >
      <div className="flex items-center gap-3">
        <span className="font-mono text-xs text-zinc-400 tabular-nums">
          {compact ? (
            `${meta.startNum}–${meta.endNum} of ${meta.total}`
          ) : (
            <>
              Showing <strong className="text-zinc-200 font-semibold">{meta.startNum}–{meta.endNum}</strong> of{" "}
              <strong className="text-zinc-200 font-semibold">{meta.total}</strong> {noun}
            </>
          )}
        </span>

        {!compact && (
          <div className="inline-flex items-center gap-1.5 text-xs text-zinc-500">
            <span>Show</span>
            <Select
              items={sizeOptions.map((opt) => ({
                label: opt === "all" ? "All" : String(opt),
                value: String(opt),
              }))}
              value={String(meta.size)}
              onValueChange={(val) => {
                if (!val) return;
                onSizeChange(val === "all" ? "all" : parseInt(val, 10));
              }}
            >
              <SelectTrigger
                aria-label={`Items per page for ${noun}`}
                className="h-7 w-auto min-w-[58px] pl-2 pr-2 rounded-md bg-input border-lineDefault hover:border-lineStrong text-xs font-mono text-zinc-200 focus:ring-accent shadow-none"
              >
                <SelectValue />
              </SelectTrigger>
              <SelectContent className="bg-elevated border-lineDefault text-zinc-100">
                <SelectGroup>
                  {sizeOptions.map((opt) => (
                    <SelectItem
                      key={String(opt)}
                      value={String(opt)}
                      className="text-xs font-mono focus:bg-hover focus:text-zinc-100"
                    >
                      {opt === "all" ? "All" : opt}
                    </SelectItem>
                  ))}
                </SelectGroup>
              </SelectContent>
            </Select>
          </div>
        )}
      </div>

      <ul className="inline-flex items-center -space-x-px rounded-md overflow-hidden border border-lineDefault">
        <li>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            disabled={meta.page <= 1}
            onClick={() => onPageChange(meta.page - 1)}
            aria-label="Previous page"
            className={cn(
              "h-8 rounded-none bg-surface hover:bg-elevated text-xs font-medium text-zinc-300 hover:text-zinc-100 disabled:opacity-35 border-r border-lineDefault gap-1 [&_svg]:size-3.5",
              compact ? "px-2" : "px-2.5"
            )}
          >
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <polyline points="15 18 9 12 15 6" />
            </svg>
            {!compact && <span>Prev</span>}
          </Button>
        </li>

        {pageNums.map((p, i) =>
          p === "…" ? (
            <li key={`ellipsis-${i}`}>
              <span className="h-8 px-2 bg-surface text-xs text-zinc-500 inline-flex items-center border-r border-lineDefault">
                …
              </span>
            </li>
          ) : (
            <li key={p}>
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={() => onPageChange(p)}
                aria-current={p === meta.page ? "page" : undefined}
                className={cn(
                  "h-8 min-w-[32px] px-2 rounded-none font-mono text-xs tabular-nums border-r border-lineDefault",
                  p === meta.page
                    ? "bg-accent/15 hover:bg-accent/15 text-orange-300 hover:text-orange-300 font-semibold"
                    : "bg-surface text-zinc-400 hover:bg-elevated hover:text-zinc-100"
                )}
              >
                {p}
              </Button>
            </li>
          )
        )}

        <li>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            disabled={meta.page >= meta.totalPages}
            onClick={() => onPageChange(meta.page + 1)}
            aria-label="Next page"
            className={cn(
              "h-8 rounded-none bg-surface hover:bg-elevated text-xs font-medium text-zinc-300 hover:text-zinc-100 disabled:opacity-35 gap-1 [&_svg]:size-3.5",
              compact ? "px-2" : "px-2.5"
            )}
          >
            {!compact && <span>Next</span>}
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <polyline points="9 18 15 12 9 6" />
            </svg>
          </Button>
        </li>
      </ul>
    </nav>
  );
}
