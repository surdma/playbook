import { useState } from "react";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Separator } from "@/components/ui/separator";
import type { EnrichedItem } from "@/api/types";
import { barFillClass, getInitials } from "@/lib/format";
import { cn } from "@/lib/utils";

export function IntelPane({ item }: { item: EnrichedItem }) {
  const [expanded, setExpanded] = useState(false);

  const ti = item.thread_intel;
  const src = item.source_tweet;
  const ai = item.author_intel;
  if (!ti) return null;

  const handleRaw = String(ai.handle || item.author_handle || "").replace(/^@/, "");
  const displayName = ai.display_name || handleRaw;
  const initials = getInitials(displayName, handleRaw);
  const tweetText =
    src?.text || item.context || "Source post unavailable — open thread to inspect.";
  const isLong = tweetText.length > 260;
  const postedLabel = src?.posted_at_lagos || "";
  const ageLabel = ti.age_min != null ? `${ti.age_min}m old` : "";
  const feedLabel = ai.feed_source ? ai.feed_source.replace(/_/g, " ") : "";

  return (
    <div className="p-3.5 sm:p-4 bg-inset border-b 2xl:border-b-0 2xl:border-r border-line flex flex-col justify-between gap-3">
      {/* Authentic Editorial Target X Post Card */}
      <Card className="rounded-lg bg-canvas border-line shadow-none p-3.5 flex flex-col gap-2.5">
        <div className="flex items-start justify-between gap-2">
          <div className="flex items-center gap-2.5 min-w-0">
            <Avatar className="size-8 rounded-full border border-lineDefault shrink-0">
              <AvatarFallback className="rounded-full bg-elevated font-mono text-[11px] font-semibold text-zinc-200">
                {initials}
              </AvatarFallback>
            </Avatar>
            <div className="min-w-0 leading-tight">
              <div className="flex items-center gap-1.5">
                <a
                  href={`https://x.com/${handleRaw}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-[13px] font-semibold text-zinc-100 hover:underline truncate"
                >
                  {displayName}
                </a>
                <span className="font-mono text-[11px] text-zinc-500 truncate">
                  @{handleRaw}
                </span>
              </div>
              <div className="font-mono text-[10.5px] text-zinc-500 mt-0.5 tabular-nums">
                {[postedLabel, ageLabel].filter(Boolean).join(" · ")}
              </div>
            </div>
          </div>

          {item.thread_url && (
            <Button
              render={
                <a
                  href={item.thread_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  title="Open original thread on X"
                />
              }
              nativeButton={false}
              variant="outline"
              size="sm"
              className="shrink-0 h-7 px-2 rounded-md bg-surface hover:bg-elevated border-line text-[11px] font-medium text-zinc-400 hover:text-zinc-100 shadow-none gap-1 [&_svg]:size-3"
            >
              <span>Thread</span>
              <svg
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />
                <polyline points="15 3 21 3 21 9" />
                <line x1="10" y1="14" x2="21" y2="3" />
              </svg>
            </Button>
          )}
        </div>

        <div>
          <p
            className={cn(
              "text-[14px] leading-[1.6] text-zinc-100 whitespace-pre-line break-words",
              isLong && !expanded && "line-clamp-5"
            )}
          >
            {tweetText}
          </p>
          {isLong && (
            <Button
              type="button"
              variant="link"
              onClick={() => setExpanded((prev) => !prev)}
              className="h-auto p-0 mt-1.5 text-[11.5px] font-medium text-zinc-500 hover:text-zinc-200 hover:no-underline"
            >
              {expanded ? "Collapse" : "Show full post"}
            </Button>
          )}
        </div>

        <Separator className="bg-line/80" />

        {/* Inline X-Style Engagement Telemetry Footer */}
        <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 text-[11.5px] font-mono tabular-nums text-zinc-400">
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5">
            <span className="inline-flex items-center gap-1.5" title="Impressions / Views">
              <svg
                className="size-3.5 text-zinc-500"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z" />
                <circle cx="12" cy="12" r="3" />
              </svg>
              <strong className="text-zinc-200 font-semibold">{ti.views}</strong>
            </span>

            <span className="inline-flex items-center gap-1.5" title="Replies & thread saturation">
              <svg
                className="size-3.5 text-zinc-500"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
              </svg>
              <strong className="text-zinc-200 font-semibold">{ti.replies}</strong>
              <Badge
                variant="secondary"
                className={cn(
                  "font-sans text-[10px] font-medium px-1.5 py-0.5 rounded border-transparent shadow-none",
                  ti.saturation_label === "Wide Open"
                    ? "bg-emerald-500/12 text-emerald-400 hover:bg-emerald-500/12"
                    : ti.saturation_label === "Crowded"
                      ? "bg-amber-500/12 text-amber-400 hover:bg-amber-500/12"
                      : "bg-elevated text-zinc-400 hover:bg-elevated"
                )}
              >
                {ti.saturation_label}
              </Badge>
            </span>

            <span className="inline-flex items-center gap-1.5" title="Likes">
              <svg
                className="size-3.5 text-zinc-500"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z" />
              </svg>
              <span>{ti.likes}</span>
            </span>

            <span className="inline-flex items-center gap-1.5" title="Reposts">
              <svg
                className="size-3.5 text-zinc-500"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="m17 2 4 4-4 4" />
                <path d="M3 11v-1a4 4 0 0 1 4-4h14" />
                <path d="m7 22-4-4 4-4" />
                <path d="M21 13v1a4 4 0 0 1-4 4H3" />
              </svg>
              <span>{ti.retweets}</span>
            </span>
          </div>

          <span className="text-zinc-500" title="Views per minute">
            {ti.views_per_min}/m
          </span>
        </div>
      </Card>

      {/* Thread Quality Strip */}
      <div className="flex flex-col gap-2.5">
        <div className="grid grid-cols-3 gap-3">
          {[
            { label: "Freshness", score: ti.freshness_score },
            { label: "Reply Space", score: ti.openness_score },
            { label: "Traction", score: ti.traction_score },
          ].map((bar) => (
            <div key={bar.label} className="flex flex-col gap-1">
              <div className="flex items-center justify-between text-[11px]">
                <span className="text-zinc-400">{bar.label}</span>
                <span className="font-mono text-zinc-300 tabular-nums">{bar.score}</span>
              </div>
              <Progress
                value={bar.score}
                className="h-1 bg-line"
                indicatorClassName={barFillClass(bar.score)}
              />
            </div>
          ))}
        </div>

        <div className="flex items-center justify-between gap-2 text-xs">
          <p className="text-zinc-400 leading-snug">
            <span
              className={cn(
                "font-medium",
                ti.grade_tone === "prime"
                  ? "text-emerald-400"
                  : ti.grade_tone === "stale"
                    ? "text-red-400"
                    : "text-zinc-200"
              )}
            >
              {ti.grade_tone === "prime"
                ? "Go"
                : ti.grade_tone === "stale"
                  ? "Caution"
                  : "Signal"}
              :
            </span>{" "}
            {ti.verdict}
            {ti.engagement_rate && ti.engagement_rate !== "—"
              ? ` · Eng ${ti.engagement_rate}`
              : ""}
          </p>
          {feedLabel && (
            <span className="font-mono text-[10.5px] text-zinc-500 shrink-0">
              {feedLabel}
            </span>
          )}
        </div>

        {item.growth && (
          <div
            className="flex flex-wrap items-center gap-1.5 pt-0.5"
            title={item.growth.why}
          >
            <Badge
              variant="outline"
              className="px-1.5 py-0.5 rounded bg-elevated border-lineDefault text-[10px] font-mono font-normal text-zinc-400 tabular-nums"
              title="Reach + opening + freshness + momentum + fit, minus risk"
            >
              G{item.growth.score}
            </Badge>
            {item.growth.risk_flags.map((f) => (
              <Badge
                key={f}
                variant="outline"
                className="px-1.5 py-0.5 rounded bg-amber-500/10 border-amber-500/30 text-[10px] font-medium text-amber-300"
              >
                {f}
              </Badge>
            ))}
            <Badge
              variant="outline"
              className={cn(
                "px-1.5 py-0.5 rounded text-[10px] font-medium",
                item.growth.bot_safety === "Human spacing OK"
                  ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300"
                  : "bg-zinc-500/10 border-lineDefault text-zinc-400"
              )}
            >
              {item.growth.bot_safety}
            </Badge>
          </div>
        )}
      </div>
    </div>
  );
}
