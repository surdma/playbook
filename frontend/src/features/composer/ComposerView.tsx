import { useState } from "react";
import type { ComposerIntentType, IntentBuildPayload } from "../../api/types";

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
    <div className="bg-surface border border-line rounded-[10px] p-5 sm:p-6 max-w-3xl space-y-4">
      <div className="border-b border-line pb-3">
        <h2 className="text-sm font-semibold text-zinc-100">Manual X Action Builder</h2>
        <p className="text-xs text-zinc-500 mt-0.5">
          Generate prefilled X intent links and open directly or in your attached @surdma Chrome session.
        </p>
      </div>

      <div>
        <span className="block text-xs font-medium text-zinc-400 mb-1.5">Action Type</span>
        <div className="inline-flex items-center bg-input border border-line rounded-md p-1 gap-0.5">
          {COMP_TYPES.map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setCompType(t.id)}
              className={`h-7 px-3 rounded text-xs font-medium cursor-pointer ${
                compType === t.id
                  ? "bg-elevated text-zinc-100"
                  : "text-zinc-400 hover:text-zinc-200"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>

      {(showTweetId || showThreadUrl) && (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
          {showTweetId && (
            <div>
              <label htmlFor="compTweetId" className="block text-xs font-medium text-zinc-400 mb-1">
                Target Tweet ID
              </label>
              <input
                type="text"
                id="compTweetId"
                value={tweetId}
                onChange={(e) => setTweetId(e.target.value)}
                placeholder="e.g. 2124806688947781738"
                className="w-full h-9 px-3 rounded-md bg-input border border-lineDefault focus:border-accent focus:ring-1 focus:ring-accent focus:outline-none text-xs font-mono text-zinc-100 placeholder:text-zinc-600"
              />
            </div>
          )}

          {showThreadUrl && (
            <div>
              <label
                htmlFor="compThreadUrl"
                className="block text-xs font-medium text-zinc-400 mb-1"
              >
                Target Thread URL
              </label>
              <input
                type="text"
                id="compThreadUrl"
                value={threadUrl}
                onChange={(e) => setThreadUrl(e.target.value)}
                placeholder="https://x.com/handle/status/..."
                className="w-full h-9 px-3 rounded-md bg-input border border-lineDefault focus:border-accent focus:ring-1 focus:ring-accent focus:outline-none text-xs font-mono text-zinc-100 placeholder:text-zinc-600"
              />
            </div>
          )}
        </div>
      )}

      {showText && (
        <div>
          <label htmlFor="compText" className="block text-xs font-medium text-zinc-400 mb-1">
            Draft Copy (@surdma voice)
          </label>
          <div className="relative rounded-md bg-input border border-line focus-within:border-accent/60">
            <textarea
              id="compText"
              rows={4}
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Write a sharp, direct reply or take..."
              className="w-full bg-transparent px-3.5 pt-3 pb-8 text-sm text-zinc-100 placeholder:text-zinc-600 border-0 focus:ring-0 focus:outline-none resize-y leading-relaxed"
            />
            <span
              className={`absolute bottom-2 right-3 font-mono text-[11px] tabular-nums ${
                text.length > 280
                  ? "text-red-400 font-semibold"
                  : text.length >= 260
                    ? "text-amber-400"
                    : "text-zinc-500"
              }`}
            >
              {text.length} / 280
            </span>
          </div>
        </div>
      )}

      <div className="flex items-center justify-between pt-3 border-t border-line">
        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={isBuilding}
            onClick={() => trigger(false)}
            className="h-8 px-4 rounded-md bg-accent hover:bg-accent-hover text-white text-xs font-semibold transition cursor-pointer disabled:opacity-50"
          >
            Open on X
          </button>
          <button
            type="button"
            disabled={isBuilding}
            onClick={() => trigger(true)}
            className="h-8 px-3.5 rounded-md bg-elevated hover:bg-hover border border-lineDefault text-zinc-100 text-xs font-medium transition cursor-pointer disabled:opacity-50"
          >
            Open in Chrome
          </button>
        </div>
        <button
          type="button"
          onClick={clear}
          className="h-8 px-2.5 rounded-md text-xs text-zinc-400 hover:text-zinc-100 hover:bg-elevated transition cursor-pointer"
        >
          Clear
        </button>
      </div>
    </div>
  );
}
