import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { EnrichedItem } from "../../api/types";
import { QueueView } from "./QueueView";

const SAMPLE_ITEMS: EnrichedItem[] = [
  {
    id: 1,
    batch_id: 1,
    n: 1,
    kind: "reply",
    section: "Backend / AI",
    send_at: "11:40",
    tweet_id: "2124806688947781738",
    thread_url: "https://x.com/levelsio/status/2124806688947781738",
    author_handle: "levelsio",
    author_followers: 500000,
    posted_at_lagos: "11:06 WAT",
    posted_at_utc: "2026-11-23T10:06:06Z",
    age_when_found_min: 15,
    age_note: null,
    flag_over_45: false,
    context: "Edge blocking observation",
    text: "blocking tor exit nodes at the edge takes two minutes",
    item_status: "unsent",
    tap_link: "https://x.com/intent/post?in_reply_to=1&text=test",
    verified_on_x: false,
    verified_url: null,
    author_intel: {
      display_name: "Pieter Levels",
      handle: "levelsio",
      cohort: "AI / Dev Leader",
      feed_source: "for_you",
      prior_engaged: false,
      followers: 500000,
    },
    source_tweet: {
      text: "Someone is flooding my blocklist via Tor",
      posted_at_lagos: "11:06 WAT",
      posted_at_utc: "2026-11-23T10:06:06Z",
      url: "https://x.com/levelsio/status/2124806688947781738",
    },
    thread_intel: {
      views: "7K",
      views_num: 7000,
      likes: "45",
      likes_num: 45,
      replies: "10",
      replies_num: 10,
      retweets: "5",
      retweets_num: 5,
      age_min: 15,
      age_when_found_min: 15,
      synced_at_utc: null,
      views_per_min: "467",
      views_per_min_num: 467,
      engagement_rate: "0.9%",
      saturation_label: "Wide Open",
      freshness_label: "Prime",
      quality_score: 88,
      grade: "Prime Window",
      grade_tone: "prime",
      freshness_score: 86,
      openness_score: 84,
      traction_score: 78,
      verdict: "Fresh (15m)",
    },
    draft_variants: [
      {
        label: "Option 1",
        angle: "Primary",
        text: "blocking tor exit nodes at the edge takes two minutes",
        tap_link: "https://x.com/intent/post?in_reply_to=1&text=v1",
      },
      {
        label: "Option 2",
        angle: "Punchy",
        text: "nothing validates a blocklist faster than a tor flood",
        tap_link: "https://x.com/intent/post?in_reply_to=1&text=v2",
      },
    ],
    growth: {
      score: 84,
      grade: "Prime Signal",
      tone: "prime",
      base: 84,
      risk: 0,
      risk_flags: [],
      bot_safety: "Human spacing OK",
      components: { reach: 30, opportunity: 22, freshness: 15, momentum: 13, fit: 4 },
      why: "Reach 30 + Open 22 + Fresh 15 + Momentum 13 + Fit 4 - Risk 0",
    },
  },
  {
    id: 2,
    batch_id: 1,
    n: 2,
    kind: "reply",
    section: "Crypto / Backend",
    send_at: "11:48",
    tweet_id: "2124803678414516461",
    thread_url: "https://x.com/CoinDesk/status/2124803678414516461",
    author_handle: "CoinDesk",
    author_followers: 100000,
    posted_at_lagos: "10:54 WAT",
    posted_at_utc: "2026-11-23T09:54:08Z",
    age_when_found_min: 110,
    age_note: null,
    flag_over_45: true,
    context: "Circuit breaker take",
    text: "thin fiat pairs need circuit breakers",
    item_status: "sent",
    tap_link: "https://x.com/intent/post?in_reply_to=2&text=test",
    verified_on_x: false,
    verified_url: null,
    author_intel: {
      display_name: "CoinDesk",
      handle: "CoinDesk",
      cohort: "Crypto / Web3 Media",
      feed_source: "following",
      prior_engaged: true,
      followers: 100000,
    },
    source_tweet: {
      text: "Kraken CAD pair wicked down",
      posted_at_lagos: "10:54 WAT",
      posted_at_utc: "2026-11-23T09:54:08Z",
      url: "https://x.com/CoinDesk/status/2124803678414516461",
    },
    thread_intel: {
      views: "12K",
      views_num: 12000,
      likes: "20",
      likes_num: 20,
      replies: "90",
      replies_num: 90,
      retweets: "3",
      retweets_num: 3,
      age_min: 110,
      age_when_found_min: 27,
      synced_at_utc: null,
      views_per_min: "109",
      views_per_min_num: 109,
      engagement_rate: "0.9%",
      saturation_label: "Crowded",
      freshness_label: "Stale",
      quality_score: 48,
      grade: "Stale / Risky",
      grade_tone: "stale",
      freshness_score: 28,
      openness_score: 38,
      traction_score: 92,
      verdict: "Aging (110m)",
    },
    draft_variants: [
      {
        label: "Option 1",
        angle: "Primary",
        text: "thin fiat pairs need circuit breakers",
        tap_link: "https://x.com/intent/post?in_reply_to=2&text=v1",
      },
    ],
    growth: {
      score: 32,
      grade: "Low / Risky",
      tone: "stale",
      base: 68,
      risk: 36,
      risk_flags: ["110m stale", "crowded 90 replies"],
      bot_safety: "Tight cadence (8m)",
      components: { reach: 30, opportunity: 4, freshness: 0, momentum: 10, fit: 9 },
      why: "Reach 30 + Open 4 + Fresh 0 + Momentum 10 + Fit 9 - Risk 36",
    },
  },
];

describe("QueueView", () => {
  it("renders skeleton when loading", () => {
    render(
      <QueueView
        items={[]}
        isLoading={true}
        error={null}
        onRetry={vi.fn()}
        onCopy={vi.fn()}
        hasBatch={true}
      />
    );
    expect(screen.getByLabelText("Loading queue items")).toBeInTheDocument();
  });

  it("renders inline alert with retry on error", async () => {
    const user = userEvent.setup();
    const onRetry = vi.fn();
    render(
      <QueueView
        items={[]}
        isLoading={false}
        error={new Error("Backend unreachable")}
        onRetry={onRetry}
        onCopy={vi.fn()}
        hasBatch={true}
      />
    );
    expect(screen.getByRole("alert")).toHaveTextContent("Backend unreachable");
    await user.click(screen.getByRole("button", { name: /retry/i }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it("renders composed empty state when no batch exists", () => {
    render(
      <QueueView
        items={[]}
        isLoading={false}
        error={null}
        onRetry={vi.fn()}
        onCopy={vi.fn()}
        hasBatch={false}
      />
    );
    expect(screen.getByText(/no batches imported yet/i)).toBeInTheDocument();
  });

  it("sorts by Growth Priority by default, cycles sort, filters, and switches variants", async () => {
    const user = userEvent.setup();
    const onCopy = vi.fn();
    render(
      <QueueView
        items={SAMPLE_ITEMS}
        isLoading={false}
        error={null}
        onRetry={vi.fn()}
        onCopy={onCopy}
        hasBatch={true}
      />
    );

    expect(screen.getByText("Prime Signal")).toBeInTheDocument();
    expect(screen.getByText("110m stale")).toBeInTheDocument();

    // Switch draft variant on item #1
    await user.click(screen.getByRole("tab", { name: "Punchy" }));
    expect(screen.getByLabelText("Draft text for item #1")).toHaveValue(
      "nothing validates a blocklist faster than a tor flood"
    );

    // Filter to unsent only
    await user.click(screen.getByRole("button", { name: "unsent" }));
    expect(screen.getByText("1 / 2 shown")).toBeInTheDocument();

    // Cycle sort button
    const sortBtn = screen.getByRole("button", { name: /sort order: growth priority/i });
    await user.click(sortBtn);
    expect(screen.getByText("Sort: Schedule")).toBeInTheDocument();
  });

  it("wires Mark Sent, Skip, inline edit save, and Open in Chrome callbacks", async () => {
    const user = userEvent.setup();
    const onUpdateStatus = vi.fn();
    const onOpenInChrome = vi.fn();
    render(
      <QueueView
        items={[SAMPLE_ITEMS[0]]}
        isLoading={false}
        error={null}
        onRetry={vi.fn()}
        onCopy={vi.fn()}
        onUpdateStatus={onUpdateStatus}
        onOpenInChrome={onOpenInChrome}
        hasBatch={true}
      />
    );

    // Edit draft text and save
    const editor = screen.getByLabelText("Draft text for item #1");
    await user.clear(editor);
    await user.type(editor, "updated edge blocking reply");
    await user.click(screen.getByRole("button", { name: /save edit/i }));
    expect(onUpdateStatus).toHaveBeenCalledWith(1, "unsent", "updated edge blocking reply");

    // Mark sent
    await user.click(screen.getByRole("button", { name: /mark sent/i }));
    expect(onUpdateStatus).toHaveBeenCalledWith(1, "sent", "updated edge blocking reply");

    // Open in Chrome
    await user.click(screen.getByRole("button", { name: /open in chrome/i }));
    expect(onOpenInChrome).toHaveBeenCalledWith(
      "https://x.com/intent/post?in_reply_to=1&text=v1",
      1
    );
  });
});
