import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { AppSettings } from "../../api/types";
import { ComposerView } from "../composer/ComposerView";
import { SettingsView } from "../settings/SettingsView";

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

describe("Phase 4 views (Composer, Settings)", () => {
  it("builds and displays an encoded X intent link in ComposerView", async () => {
    const user = userEvent.setup();
    const onBuildIntent = vi.fn((_payload, onDone: (link: string) => void) => {
      onDone("https://x.com/intent/post?in_reply_to=999&text=hello%20world");
    });

    render(<ComposerView onBuildIntent={onBuildIntent} onCopy={vi.fn()} />);

    await user.type(screen.getByLabelText(/target tweet id/i), "999");
    await user.type(screen.getByLabelText(/draft text/i), "hello world");
    await user.click(screen.getByRole("button", { name: /build intent link/i }));

    expect(onBuildIntent).toHaveBeenCalledTimes(1);
    expect(
      screen.getByText("https://x.com/intent/post?in_reply_to=999&text=hello%20world")
    ).toBeInTheDocument();
  });

  it("requires explicit confirmation modal before arming Autonomous Growth Mode", async () => {
    const user = userEvent.setup();
    const onUpdate = vi.fn();

    render(
      <SettingsView
        settings={SAMPLE_SETTINGS}
        isLoading={false}
        isSaving={false}
        onUpdate={onUpdate}
      />
    );

    const autoSwitch = screen.getByRole("switch", { name: /enable autonomous execution/i });
    await user.click(autoSwitch);

    // Modal should appear before onUpdate is called
    expect(onUpdate).not.toHaveBeenCalled();
    expect(screen.getByRole("dialog")).toHaveTextContent(/enable autonomous growth mode/i);

    await user.click(screen.getByRole("button", { name: /arm autonomous mode/i }));
    expect(onUpdate).toHaveBeenCalledWith({ autonomous_mode: true });
  });
});
