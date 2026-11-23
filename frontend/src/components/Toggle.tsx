import { cn } from "../lib/cn";

export interface ToggleProps {
  id: string;
  label: string;
  description?: string;
  checked: boolean;
  onChange: (next: boolean) => void;
  disabled?: boolean;
  accent?: "vermilion" | "neutral";
}

export function Toggle({
  id,
  label,
  description,
  checked,
  onChange,
  disabled = false,
  accent = "neutral",
}: ToggleProps) {
  return (
    <div className="flex items-start justify-between gap-4 py-2">
      <div className="min-w-0">
        <label htmlFor={id} className="block text-sm font-medium text-zinc-100 cursor-pointer">
          {label}
        </label>
        {description && (
          <p className="mt-0.5 text-xs leading-relaxed text-zinc-400">{description}</p>
        )}
      </div>

      <button
        id={id}
        type="button"
        role="switch"
        aria-checked={checked}
        disabled={disabled}
        onClick={() => onChange(!checked)}
        className={cn(
          "relative mt-0.5 inline-flex h-6 w-11 shrink-0 items-center rounded-pill border transition-colors duration-150 ease-out cursor-pointer",
          "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-vermilion focus-visible:ring-offset-2 focus-visible:ring-offset-obsidian-canvas",
          "disabled:opacity-45 disabled:cursor-not-allowed",
          checked
            ? accent === "vermilion"
              ? "border-vermilion bg-vermilion"
              : "border-signal-prime/70 bg-signal-prime/80"
            : "border-obsidian-border-strong bg-obsidian-input"
        )}
      >
        <span
          aria-hidden="true"
          className={cn(
            "inline-block h-4 w-4 rounded-pill bg-white transition-transform duration-150 ease-out",
            checked ? "translate-x-5" : "translate-x-1"
          )}
        />
      </button>
    </div>
  );
}
