import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { AppSettings } from "../../api/types";
import { Sidebar } from "../../app/Sidebar";
import { ComposerView } from "../composer/ComposerView";

const SAMPLE_SETTINGS: AppSettings = {
  account: "surdma",
  user_id: "4143323021",
  mode: "on-demand",
  niche_lock: true,
  browser: {
    tool: "agent-browser",
    session: "auravibe-b225eeac6ef5",
    auto_connect: true,
    pin_tab: true,
    tab_hint: "t4",
    target_url: "https://x.com/home",
    isolated_browser_allowed: false,
  },
  headless_mode: true,
  autonomous_mode: false,
  autonomous_controls: {
    auto_reply: true,
    auto_quote: false,
    auto_like: true,
    auto_original: false,
    stagger_minutes: 12,
  },
};

describe("Composer & Sidebar Runtime Controls (exact 1:1 translation)", () => {
  it("submits Manual X Action Builder payload on Open on X and Open in Chrome", async () => {
    const user = userEvent.setup();
    const onBuildIntent = vi.fn();

    render(<ComposerView onBuildIntent={onBuildIntent} />);

    await user.type(screen.getByLabelText("Target Tweet ID"), "999");
    await user.type(screen.getByLabelText(/draft copy/i), "hello world");
    await user.click(screen.getByRole("button", { name: "Open on X" }));

    expect(onBuildIntent).toHaveBeenCalledWith(
      { type: "reply", text: "hello world", tweet_id: "999", thread_url: null },
      false
    );

    await user.click(screen.getByRole("button", { name: "Open in Chrome" }));
    expect(onBuildIntent).toHaveBeenCalledWith(
      { type: "reply", text: "hello world", tweet_id: "999", thread_url: null },
      true
    );
  });

  it("toggles Autonomous Mode and Headless Snapshot from Sidebar Runtime footer", async () => {
    const user = userEvent.setup();
    const onUpdateSettings = vi.fn();

    render(
      <Sidebar
        batches={[]}
        selectedBatchId={null}
        onSelectBatch={vi.fn()}
        onRefresh={vi.fn()}
        isRefreshing={false}
        activeNav="queue"
        onSelectNav={vi.fn()}
        stats={{
          pendingQueue: 5,
          pendingLikes: 6,
          sparesCount: 2,
          primeCount: 1,
          sentCount: 3,
          batchStatus: "in_progress",
        }}
        settings={SAMPLE_SETTINGS}
        onUpdateSettings={onUpdateSettings}
        isCheckingBrowser={false}
        onCheckBrowser={vi.fn()}
        mobileOpen={false}
        onCloseMobile={vi.fn()}
      />
    );

    await user.click(screen.getByRole("switch", { name: "Autonomous Mode" }));
    expect(onUpdateSettings).toHaveBeenCalledWith({ autonomous_mode: true });

    await user.click(screen.getByRole("switch", { name: "Headless Snapshot" }));
    expect(onUpdateSettings).toHaveBeenCalledWith({ headless_mode: false });
  });
});
