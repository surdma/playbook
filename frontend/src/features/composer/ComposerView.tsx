import { Check, Copy, ExternalLink, Link2, MonitorPlay } from "lucide-react";
import { useState } from "react";
import type { ComposerIntentType, IntentBuildPayload } from "../../api/types";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { cn } from "../../lib/cn";

const INTENT_TYPES: { id: ComposerIntentType; label: string }[] = [
  { id: "reply", label: "Reply" },
  { id: "quote", label: "Quote" },
  { id: "original", label: "Original" },
  { id: "like", label: "Like" },
  { id: "repost", label: "Repost" },
];

export interface ComposerViewProps {
  onBuildIntent: (
    payload: IntentBuildPayload,
    onDone: (tapLink: string) => void
  ) => void;
  onCopy: (text: string) => void;
  onOpenInChrome?: (tapLink: string) => void;
  isBuilding?: boolean;
}

export function ComposerView({
  onBuildIntent,
  onCopy,
  onOpenInChrome,
  isBuilding = false,
}: ComposerViewProps) {
  const [kind, setKind] = useState<ComposerIntentType>("reply");
  const [tweetId, setTweetId] = useState("");
  const [threadUrl, setThreadUrl] = useState("");
  const [text, setText] = useState("");
  const [builtLink, setBuiltLink] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const needsTweetId = kind === "reply" || kind === "like" || kind === "repost";
  const needsThreadUrl = kind === "quote";
  const needsText = kind === "reply" || kind === "quote" || kind === "original";

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onBuildIntent(
      {
        type: kind,
        text: needsText ? text : "",
        tweet_id: needsTweetId ? tweetId.trim() || null : null,
        thread_url: needsThreadUrl ? threadUrl.trim() || null : null,
      },
      (link) => setBuiltLink(link)
    );
  };

  const handleCopy = () => {
    if (!builtLink) return;
    onCopy(builtLink);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1800);
  };

  return (
    <section aria-label="Intent Link Composer" className="mx-auto max-w-2xl space-y-4">
      <Card className="p-5">
        <div className="mb-4">
          <h2 className="text-sm font-semibold text-zinc-100">Ad-Hoc X Intent Composer</h2>
          <p className="mt-0.5 text-xs text-zinc-400">
            Generate URL-encoded X intent links without leaving the desk or calling posting APIs.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="inline-flex flex-wrap rounded-control border border-obsidian-border-subtle bg-obsidian-inset p-0.5">
            {INTENT_TYPES.map((t) => (
              <button
                key={t.id}
                type="button"
                aria-pressed={kind === t.id}
                onClick={() => {
                  setKind(t.id);
                  setBuiltLink(null);
                }}
                className={cn(
                  "min-h-[34px] rounded-tag px-3 py-1 text-xs font-medium transition-colors duration-150 cursor-pointer",
                  "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-vermilion",
                  kind === t.id
                    ? "bg-obsidian-elevated text-zinc-100"
                    : "text-zinc-400 hover:text-zinc-200"
                )}
              >
                {t.label}
              </button>
            ))}
          </div>

          {needsTweetId && (
            <div className="space-y-1.5">
              <label htmlFor="composer-tweet-id" className="block text-xs font-medium text-zinc-300">
                Target Tweet ID *
              </label>
              <input
                id="composer-tweet-id"
                type="text"
                required
                value={tweetId}
                onChange={(e) => setTweetId(e.target.value)}
                placeholder="e.g. 2124806688947781738"
                className="w-full min-h-[40px] rounded-control border border-obsidian-border-default bg-obsidian-input px-3 py-2 font-mono text-xs text-zinc-100 placeholder:text-zinc-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-vermilion"
              />
            </div>
          )}

          {needsThreadUrl && (
            <div className="space-y-1.5">
              <label htmlFor="composer-thread-url" className="block text-xs font-medium text-zinc-300">
                Quoted Post URL *
              </label>
              <input
                id="composer-thread-url"
                type="url"
                required
                value={threadUrl}
                onChange={(e) => setThreadUrl(e.target.value)}
                placeholder="https://x.com/handle/status/..."
                className="w-full min-h-[40px] rounded-control border border-obsidian-border-default bg-obsidian-input px-3 py-2 font-mono text-xs text-zinc-100 placeholder:text-zinc-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-vermilion"
              />
            </div>
          )}

          {needsText && (
            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <label htmlFor="composer-text" className="block text-xs font-medium text-zinc-300">
                  Draft Text
                </label>
                <span
                  className={cn(
                    "font-mono text-xs tabular-nums",
                    text.length > 280 ? "text-signal-danger" : "text-zinc-400"
                  )}
                >
                  {text.length}/280
                </span>
              </div>
              <textarea
                id="composer-text"
                rows={4}
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder="Write in @surdma's voice..."
                className="w-full resize-y rounded-control border border-obsidian-border-default bg-obsidian-input p-3 text-sm leading-relaxed text-zinc-100 placeholder:text-zinc-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-vermilion"
              />
            </div>
          )}

          <div className="flex items-center justify-end">
            <Button type="submit" variant="primary" size="md" disabled={isBuilding}>
              <Link2 className="h-4 w-4" strokeWidth={1.7} />
              <span>{isBuilding ? "Building..." : "Build Intent Link"}</span>
            </Button>
          </div>
        </form>
      </Card>

      {builtLink && (
        <Card className="space-y-3 p-4">
          <div className="text-xs font-medium text-zinc-300">Encoded X Intent URL</div>
          <div className="rounded-control border border-obsidian-border-subtle bg-obsidian-input p-3 font-mono text-xs text-zinc-200 break-all">
            {builtLink}
          </div>
          <div className="flex flex-wrap items-center justify-end gap-2">
            <Button variant="secondary" size="sm" onClick={handleCopy}>
              {copied ? (
                <>
                  <Check className="h-3.5 w-3.5 text-signal-prime" strokeWidth={1.8} />
                  <span>Copied Link</span>
                </>
              ) : (
                <>
                  <Copy className="h-3.5 w-3.5" strokeWidth={1.7} />
                  <span>Copy Link</span>
                </>
              )}
            </Button>
            {onOpenInChrome && (
              <Button variant="secondary" size="sm" onClick={() => onOpenInChrome(builtLink)}>
                <MonitorPlay className="h-3.5 w-3.5" strokeWidth={1.7} />
                <span>Open in Chrome</span>
              </Button>
            )}
            <a
              href={builtLink}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex min-h-[36px] items-center justify-center gap-1.5 rounded-control border border-vermilion bg-vermilion px-3.5 py-1.5 text-xs font-medium text-white hover:bg-vermilion-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-vermilion"
            >
              <span>Open on X</span>
              <ExternalLink className="h-3.5 w-3.5" strokeWidth={1.7} />
            </a>
          </div>
        </Card>
      )}
    </section>
  );
}
