import { CheckCircle2, ExternalLink, Heart, MonitorPlay } from "lucide-react";
import type { LikeStatus, LikeTarget } from "../../api/types";
import { Badge } from "../../components/Badge";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { Progress } from "../../components/Progress";
import { Skeleton } from "../../components/Skeleton";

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
  if (isLoading) {
    return (
      <div className="space-y-2.5" aria-label="Loading like targets">
        {[0, 1, 2, 3].map((i) => (
          <Card key={i} className="flex items-center justify-between p-4">
            <div className="space-y-2">
              <Skeleton className="h-4 w-36" />
              <Skeleton className="h-3.5 w-64" />
            </div>
            <Skeleton className="h-9 w-28" />
          </Card>
        ))}
      </div>
    );
  }

  if (likes.length === 0) {
    return (
      <Card className="flex flex-col items-center justify-center px-6 py-14 text-center">
        <div className="flex h-11 w-11 items-center justify-center rounded-card border border-obsidian-border-default bg-obsidian-elevated text-zinc-300">
          <Heart className="h-5 w-5" strokeWidth={1.6} />
        </div>
        <h2 className="mt-4 text-base font-semibold text-zinc-100">No like targets in this batch</h2>
        <p className="mt-1.5 max-w-md text-sm text-zinc-400">
          Warm-up like targets for authors in this batch will show up here for one-click engagement.
        </p>
      </Card>
    );
  }

  const doneCount = likes.filter((l) => l.status === "done").length;

  return (
    <section aria-label="Like Targets" className="space-y-4">
      <Card className="space-y-2 p-4">
        <div className="flex items-center justify-between text-xs">
          <span className="font-medium text-zinc-300">Like Targets Progress</span>
          <span className="font-mono text-zinc-400 tabular-nums">
            {doneCount}/{likes.length} done
          </span>
        </div>
        <Progress value={doneCount} max={likes.length} label="Like targets completed" />
      </Card>

      <div className="space-y-2.5">
        {likes.map((like) => {
          const isDone = like.status === "done";
          const isBusy = busyLikeId === like.id;
          return (
            <Card
              key={like.id}
              className="flex flex-col justify-between gap-3 p-4 sm:flex-row sm:items-center"
            >
              <div className="min-w-0 space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-sm font-medium text-zinc-100">
                    @{like.handle}
                  </span>
                  <Badge tone={isDone ? "prime" : "neutral"} className="capitalize">
                    {like.status}
                  </Badge>
                  <span className="font-mono text-[11px] text-zinc-500 tabular-nums">
                    {like.tweet_id}
                  </span>
                </div>
                {like.why && (
                  <p className="text-xs leading-relaxed text-zinc-400">{like.why}</p>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-1.5 shrink-0">
                <Button
                  variant={isDone ? "ghost" : "secondary"}
                  size="sm"
                  disabled={isBusy}
                  onClick={() => onUpdateLike(like.id, isDone ? "unsent" : "done")}
                >
                  <CheckCircle2
                    className={isDone ? "h-3.5 w-3.5 text-signal-prime" : "h-3.5 w-3.5"}
                    strokeWidth={1.7}
                  />
                  <span>{isDone ? "Mark Unsent" : "Mark Done"}</span>
                </Button>

                {onOpenInChrome && (
                  <Button
                    variant="secondary"
                    size="sm"
                    disabled={isBusy}
                    onClick={() => onOpenInChrome(like.tap_link)}
                  >
                    <MonitorPlay className="h-3.5 w-3.5" strokeWidth={1.7} />
                    <span>Chrome</span>
                  </Button>
                )}

                <a
                  href={like.tap_link}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex min-h-[36px] items-center justify-center gap-1.5 rounded-control border border-vermilion bg-vermilion px-3 py-1.5 text-xs font-medium text-white transition-colors duration-150 hover:bg-vermilion-hover active:bg-vermilion-pressed focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-vermilion"
                >
                  <span>Like on X</span>
                  <ExternalLink className="h-3.5 w-3.5" strokeWidth={1.7} />
                </a>
              </div>
            </Card>
          );
        })}
      </div>
    </section>
  );
}
