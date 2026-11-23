import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { Textarea } from "@/components/ui/textarea";
import type { ComposerIntentType, IntentBuildPayload } from "@/api/types";
import { cn } from "@/lib/utils";

const COMP_TYPES: { id: ComposerIntentType; label: string }[] = [
  { id: "reply", label: "Reply" },
  { id: "quote", label: "Quote" },
  { id: "original", label: "Original" },
  { id: "like", label: "Like" },
  { id: "repost", label: "Repost" },
];

export interface ComposerViewProps {
  onBuildIntent: (payload: IntentBuildPayload, useAttachedChrome: boolean) => void;
  isBuilding?: boolean;
}

export function ComposerView({ onBuildIntent, isBuilding = false }: ComposerViewProps) {
  const [compType, setCompType] = useState<ComposerIntentType>("reply");
  const [tweetId, setTweetId] = useState("");
  const [threadUrl, setThreadUrl] = useState("");
  const [text, setText] = useState("");

  const showTweetId = compType === "reply" || compType === "like" || compType === "repost";
  const showThreadUrl = compType === "quote";
  const showText = compType === "reply" || compType === "quote" || compType === "original";

  const trigger = (useAttachedChrome: boolean) => {
    onBuildIntent(
      {
        type: compType,
        text: showText ? text : "",
        tweet_id: showTweetId ? tweetId.trim() || null : null,
        thread_url: showThreadUrl ? threadUrl.trim() || null : null,
      },
      useAttachedChrome
    );
  };

  const clear = () => {
    setTweetId("");
    setThreadUrl("");
    setText("");
  };

  return (
    <Card className="bg-surface border-line rounded-[10px] p-5 sm:p-6 max-w-3xl flex flex-col gap-4 shadow-none">
      <div className="flex flex-col gap-3">
        <div>
          <h2 className="text-sm font-semibold text-zinc-100">Manual X Action Builder</h2>
          <p className="text-xs text-zinc-500 mt-0.5">
            Generate prefilled X intent links and open directly or in your attached @surdma Chrome session.
          </p>
        </div>
        <Separator className="bg-line" />
      </div>

      <div>
        <span className="block text-xs font-medium text-zinc-400 mb-1.5">Action Type</span>
        <div className="inline-flex items-center bg-input border border-line rounded-md p-1 gap-0.5">
          {COMP_TYPES.map((t) => (
            <Button
              key={t.id}
              type="button"
              variant="ghost"
              size="sm"
              onClick={() => setCompType(t.id)}
              className={cn(
                "h-7 px-3 rounded text-xs font-medium",
                compType === t.id
                  ? "bg-elevated hover:bg-elevated text-zinc-100 hover:text-zinc-100"
                  : "text-zinc-400 hover:text-zinc-200 hover:bg-transparent"
              )}
            >
              {t.label}
            </Button>
          ))}
        </div>
      </div>

      {(showTweetId || showThreadUrl) && (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
          {showTweetId && (
            <div className="flex flex-col gap-1">
              <Label htmlFor="compTweetId" className="text-xs font-medium text-zinc-400">
                Target Tweet ID
              </Label>
              <Input
                type="text"
                id="compTweetId"
                value={tweetId}
                onChange={(e) => setTweetId(e.target.value)}
                placeholder="e.g. 2124806688947781738"
                className="h-9 px-3 rounded-md bg-input border-lineDefault focus-visible:border-accent focus-visible:ring-1 focus-visible:ring-accent text-xs font-mono text-zinc-100 placeholder:text-zinc-600 shadow-none"
              />
            </div>
          )}

          {showThreadUrl && (
            <div className="flex flex-col gap-1">
              <Label htmlFor="compThreadUrl" className="text-xs font-medium text-zinc-400">
                Target Thread URL
              </Label>
              <Input
                type="text"
                id="compThreadUrl"
                value={threadUrl}
                onChange={(e) => setThreadUrl(e.target.value)}
                placeholder="https://x.com/handle/status/..."
                className="h-9 px-3 rounded-md bg-input border-lineDefault focus-visible:border-accent focus-visible:ring-1 focus-visible:ring-accent text-xs font-mono text-zinc-100 placeholder:text-zinc-600 shadow-none"
              />
            </div>
          )}
        </div>
      )}

      {showText && (
        <div className="flex flex-col gap-1">
          <Label htmlFor="compText" className="text-xs font-medium text-zinc-400">
            Draft Copy (@surdma voice)
          </Label>
          <div className="relative rounded-md bg-input border border-line focus-within:border-accent/60">
            <Textarea
              id="compText"
              rows={4}
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Write a sharp, direct reply or take..."
              className="w-full bg-transparent px-3.5 pt-3 pb-8 text-sm text-zinc-100 placeholder:text-zinc-600 border-0 focus-visible:ring-0 shadow-none resize-y leading-relaxed"
            />
            <span
              className={cn(
                "absolute bottom-2 right-3 font-mono text-[11px] tabular-nums",
                text.length > 280
                  ? "text-red-400 font-semibold"
                  : text.length >= 260
                    ? "text-amber-400"
                    : "text-zinc-500"
              )}
            >
              {text.length} / 280
            </span>
          </div>
        </div>
      )}

      <div className="flex flex-col gap-3">
        <Separator className="bg-line" />
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Button
              type="button"
              size="sm"
              disabled={isBuilding}
              onClick={() => trigger(false)}
              className="h-8 px-4 rounded-md bg-accent hover:bg-accent-hover text-white text-xs font-semibold shadow-none"
            >
              Open on X
            </Button>
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={isBuilding}
              onClick={() => trigger(true)}
              className="h-8 px-3.5 rounded-md bg-elevated hover:bg-hover border-lineDefault text-zinc-100 hover:text-zinc-100 text-xs font-medium shadow-none"
            >
              Open in Chrome
            </Button>
          </div>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={clear}
            className="h-8 px-2.5 rounded-md text-xs text-zinc-400 hover:text-zinc-100 hover:bg-elevated"
          >
            Clear
          </Button>
        </div>
      </div>
    </Card>
  );
}
