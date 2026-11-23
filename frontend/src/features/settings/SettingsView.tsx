import { ShieldAlert } from "lucide-react";
import { useState } from "react";
import type { AppSettings, SettingsPatchPayload } from "../../api/types";
import { Badge } from "../../components/Badge";
import { Card } from "../../components/Card";
import { Modal } from "../../components/Modal";
import { Skeleton } from "../../components/Skeleton";
import { Toggle } from "../../components/Toggle";

export interface SettingsViewProps {
  settings: AppSettings | undefined;
  isLoading: boolean;
  isSaving: boolean;
  onUpdate: (patch: SettingsPatchPayload) => void;
}

export function SettingsView({
  settings,
  isLoading,
  isSaving,
  onUpdate,
}: SettingsViewProps) {
  const [confirmAutoOpen, setConfirmAutoOpen] = useState(false);

  if (isLoading || !settings) {
    return (
      <Card className="mx-auto max-w-2xl space-y-4 p-5" aria-label="Loading settings">
        <Skeleton className="h-5 w-40" />
        <Skeleton className="h-12 w-full" />
        <Skeleton className="h-12 w-full" />
        <Skeleton className="h-12 w-full" />
      </Card>
    );
  }

  const controls = settings.autonomous_controls;

  const handleAutonomousToggle = (next: boolean) => {
    if (next) {
      setConfirmAutoOpen(true);
    } else {
      onUpdate({ autonomous_mode: false });
    }
  };

  return (
    <section aria-label="Runtime Settings" className="mx-auto max-w-2xl space-y-4">
      <Card className="divide-y divide-obsidian-border-subtle p-5">
        <div className="pb-3">
          <h2 className="text-sm font-semibold text-zinc-100">Core Guardrails</h2>
          <p className="mt-0.5 text-xs text-zinc-400">
            Stored in SQLite (`app_settings`) and shared between the dashboard, CLI, and Aura agent.
          </p>
        </div>

        <Toggle
          id="toggle-headless"
          label="Headless / Token-Saver Mode"
          description="Keep agent-browser in accessibility-tree snapshot mode (no screenshots unless toggled off)."
          checked={settings.headless_mode}
          disabled={isSaving}
          onChange={(next) => onUpdate({ headless_mode: next })}
        />

        <Toggle
          id="toggle-niche-lock"
          label="Strict Niche Lock"
          description="Skip football, celebrity, and gossip crossovers; stay strictly in Backend, AI, Crypto/Payments, and Naija Tech."
          checked={settings.niche_lock}
          disabled={isSaving}
          onChange={(next) => onUpdate({ niche_lock: next })}
        />
      </Card>

      <Card className="divide-y divide-obsidian-border-subtle p-5">
        <div className="flex items-center justify-between pb-3">
          <div>
            <h2 className="text-sm font-semibold text-zinc-100">Autonomous Growth Mode</h2>
            <p className="mt-0.5 text-xs text-zinc-400">
              Requires explicit confirmation. Importing a batch never auto-posts.
            </p>
          </div>
          <Badge tone={settings.autonomous_mode ? "vermilion" : "neutral"}>
            {settings.autonomous_mode ? "Armed" : "Manual Only"}
          </Badge>
        </div>

        <Toggle
          id="toggle-autonomous"
          label="Enable Autonomous Execution"
          description="Allow explicit `auravibe execute` runs to act on queued items within the staggered cadence below."
          checked={settings.autonomous_mode}
          disabled={isSaving}
          accent="vermilion"
          onChange={handleAutonomousToggle}
        />

        <div className="space-y-1 pt-2">
          <Toggle
            id="toggle-auto-reply"
            label="Auto Reply"
            checked={controls.auto_reply}
            disabled={isSaving}
            onChange={(next) => onUpdate({ autonomous_controls: { auto_reply: next } })}
          />
          <Toggle
            id="toggle-auto-quote"
            label="Auto Quote"
            checked={controls.auto_quote}
            disabled={isSaving}
            onChange={(next) => onUpdate({ autonomous_controls: { auto_quote: next } })}
          />
          <Toggle
            id="toggle-auto-like"
            label="Auto Like"
            checked={controls.auto_like}
            disabled={isSaving}
            onChange={(next) => onUpdate({ autonomous_controls: { auto_like: next } })}
          />
          <Toggle
            id="toggle-auto-original"
            label="Auto Original (Keep Off)"
            description="Originals should normally stay manual and require a separate yes."
            checked={controls.auto_original}
            disabled={isSaving}
            onChange={(next) => onUpdate({ autonomous_controls: { auto_original: next } })}
          />
        </div>

        <div className="pt-4">
          <div className="flex items-center justify-between">
            <label htmlFor="stagger-range" className="text-sm font-medium text-zinc-100">
              Human Spacing Stagger
            </label>
            <span className="font-mono text-xs font-medium text-vermilion tabular-nums">
              {controls.stagger_minutes} min
            </span>
          </div>
          <p className="mt-0.5 text-xs text-zinc-400">
            Minimum gap between sends (5–60 min; 12+ min recommended to avoid X bot heuristics).
          </p>
          <input
            id="stagger-range"
            type="range"
            min={5}
            max={60}
            step={1}
            value={controls.stagger_minutes}
            disabled={isSaving}
            onChange={(e) =>
              onUpdate({ autonomous_controls: { stagger_minutes: Number(e.target.value) } })
            }
            className="mt-3 h-2 w-full cursor-pointer accent-vermilion"
          />
        </div>
      </Card>

      <Modal
        open={confirmAutoOpen}
        title="Enable Autonomous Growth Mode?"
        description="This arms AuraVibe to execute approved actions in @surdma's attached Chrome session when explicitly invoked via `auravibe execute`."
        confirmLabel="Arm Autonomous Mode"
        onClose={() => setConfirmAutoOpen(false)}
        onConfirm={() => {
          setConfirmAutoOpen(false);
          onUpdate({ autonomous_mode: true });
        }}
      >
        <div className="flex items-start gap-2.5 rounded-control border border-signal-warn/35 bg-signal-warn/10 p-3 text-xs text-amber-200">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-signal-warn" strokeWidth={1.7} />
          <span>
            Stagger is currently set to{" "}
            <strong className="font-mono">{controls.stagger_minutes}m</strong>. Keep Auto Original
            OFF unless you explicitly approve each original post.
          </span>
        </div>
      </Modal>
    </section>
  );
}
