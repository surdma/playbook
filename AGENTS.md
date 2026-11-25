# AGENTS.md — AuraVibe Playbook (@surdma)

This file captures the standing setup, browser attachment, skill stack, and workflow rules for **AuraVibe** in `C:\Users\olaitan\Dev\auravibe_playbook`. Read this file first in every new session so setup never has to be repeated.

---

## 1. Live X Attachment (`agent-browser`) — MANDATORY

- **NEVER launch or create an isolated Chrome browser.** Always attach to `@surdma`'s already-running Chrome DevTools debug instance via CDP.
- **Mode:** `--auto-connect --pin-tab` (attached directly to your running Chrome instance via CDP)
- **Session:** `auravibe-b225eeac6ef5`
- **Active Tab:** `Home / X` (`https://x.com/home`, tab `t4` — if Chrome restarts and tab indices shift, run `tab` first and select the `https://x.com/home` tab)
- **Verified Account:** **surdma (`@surdma`, user_id `4143323021`)** — live timelines visible (`For you`, `Following`, `Orange Dynasty`, `Crypto Community`, `Unfeathered`, `Tech Founders`)
- **NEVER run `agent-browser close`** against the user's attached Chrome session.

### Canonical `agent-browser` Commands

```powershell
# Verify attachment and list tabs (never spawns an isolated browser)
agent-browser --session auravibe-b225eeac6ef5 --auto-connect tab

# Pin and snapshot the live X Home tab (token-saving headless/snapshot mode)
agent-browser --session auravibe-b225eeac6ef5 --auto-connect --pin-tab snapshot -i -c

# Check current URL and title
agent-browser --session auravibe-b225eeac6ef5 --auto-connect get url
agent-browser --session auravibe-b225eeac6ef5 --auto-connect get title
```

> **Windows Sandbox Note:** `agent-browser` requires local socket access (`C:\Users\olaitan\.agent-browser`) and localhost CDP access to the host Chrome instance, so `agent-browser` commands must run outside the sandbox (`BypassSandbox: true`).

---

## 2. Headless / Token-Saving Rule

- Read runtime settings via `uv run --directory backend auravibe settings get` (stored in SQLite `app_settings`).
- **Default (`headless_mode: true`):** Stay strictly in accessibility-tree snapshot mode (`snapshot -i -c`, `read`, `eval`). **Do NOT take screenshots** or trigger visual overlays.
- **Visual Debug Mode (`headless_mode: false`):** Only capture screenshots or switch to visual inspection when `headless_mode` is explicitly toggled OFF in the dashboard or when the user asks to visualize `agent-browser` actions.

---

## 3. Repository Layout & Agent Handoff

- **Operating Manual:** `docs/playbook.md` (see also `docs/architecture.md`, `docs/agent-workflow.md`, `docs/vps-runbook.md`)
- **Backend (`uv`-managed):** `backend/` (`src/config.py`, `src/domain/`, `src/db/`, `src/repositories/`, `src/services/`, `src/collectors/`, `src/api/`, `src/cli/`, `src/resources/`, `main.py`)
- **Frontend (Vite + React + TS):** `frontend/`
- **Runtime State (gitignored):** `data/auravibe.db` (SQLite WAL), `data/inbox/`, `data/inbox/mentions/`, `data/archive/`, `data/backups/`, `data/logs/`
- **Archived Pre-Restructure Code:** `legacy/` (`dashboard/`, `playbook/`, `auravibe/`, `thebuzter/`, etc.)
- **Aura Agent Definition:** `.agents/agents/aura.md`

### Batch Handoff Contract
Write drafted batch JSON + Markdown report to `data/inbox/`, then import into SQLite:
```powershell
uv run --directory backend auravibe batch import data/inbox/postqueue_YYYY-MM-DD_<slot>.json --report data/inbox/report_YYYY-MM-DD_<slot>.md
```
Importing validates all fields, upserts authors/items/variants/likes, writes `used_ids`, records an audit event, and archives the source files. Importing never triggers posting.

---

## 4. Installed Skills & Routing

### Local Voice, Growth & Browser Skills
- **Browser & Reading:** `agent-browser` (CDP attachment to `@surdma`'s live Chrome), `chrome-devtools`, `twitter-reader`
- **Core Voice & Dynamic Tones:** `x-nigerian-aura` (5 human tones, pick 3 dynamically per thread/mood, reply-to-reply targeting, anti-AI tells), `conversation-ng` (thread/mood/reciprocity judgement), `social-post-ng` (standalone Nigerian-context posts), `humanizer-ng` (final anti-AI pass), `communication-review-ng` (critical draft audit)
- **Hooks, Growth & Algorithm:** `tweet-writer`, `x-writer`, `social`, `x-algorithm`, `twitter-algorithm-optimizer`, `x-twitter-growth`, `wjs-x-increasing-follower`, `Twitter/X Automation`, `x-api`, `twitter`

### Dynamic 5-Tone Drafting & Targeting Contract
- Never use rigid `Primary / Punchy / Builder` labels. For every kept thread, read the OP **and** top replies to gauge the room's mood, decide whether to target the **OP** or a **high-signal reply inside the thread (`reply_to_reply`)**, and dynamically pick **any 3 tones out of 5**:
  1. `Gist & Banter`
  2. `Dry / Deadpan Wit`
  3. `Playful Provocation`
  4. `Raw Field Notes`
  5. `Sharp Vernacular / Pidgin Touch`
- Run `humanizer-ng` as the final pass before importing.

---

## 5. Autonomous vs. Manual Control (`app_settings` in SQLite)

- **`autonomous_mode: false` (Default — Manual):** Scout, score, draft, and import into SQLite (`status: "unsent"`). Never post, reply, quote, like, or repost automatically.
- **`autonomous_mode: true` (Autonomous Growth):** Only explicit `auravibe execute` invocations act via `agent-browser` on `@surdma`'s attached Chrome tab, strictly honoring `auto_reply`, `auto_quote`, `auto_like`, `auto_original` (keep `false` unless explicitly enabled), and `stagger_minutes` (default 12 min).

---

## 6. Running the App Locally

```powershell
# Backend (FastAPI + serves built React app at / and API at /api/v1)
cd backend; uv run fastapi dev

# Frontend HMR dev server (proxies /api -> http://127.0.0.1:8000)
cd frontend; pnpm run dev

# Or both together:
.\scripts\dev.ps1
```

---

## 7. Dashboard UI Design System & Skills (Amended for React)

Whenever designing, extending, or polishing `frontend/`, follow this standing UI contract:

### Required Skills
- **`ui-taste`** — Anti-slop visual craft, single-accent discipline, locked radius scale, full state cycles, and real-state verification.
- **`ui-ux-pro-max`** — Accessibility (WCAG AA contrast, visible focus rings, keyboard nav, `aria-live` toasts, `prefers-reduced-motion`, ≥44px mobile touch targets).
- **`shadcn`** — Base UI (`@base-ui/react`, `style: "base-nova"`) `shadcn/ui` primitives in `frontend/src/components/ui/` managed with `pnpm`.

### Frontend Stack
- **Vite + React 19 + TypeScript + Tailwind CSS v3** (`frontend/tailwind.config.ts`) + **shadcn/ui (Base UI `@base-ui/react`)** + **TanStack Query** + **Lucide React** (1.5px–1.8px stroke icons, zero chrome emojis), managed via **`pnpm`**.
- Base UI `shadcn/ui` primitives (`Button`, `Badge`, `Card`, `Tabs`, `Switch`, `Checkbox`, `Input`, `Textarea`, `Label`, `Progress`, `Separator`, `Skeleton`, `Alert`, `Avatar`, `Select`, `Sheet`, `Sonner`) replace CDN Flowbite widgets while preserving the exact 1:1 layout and Tailwind styles of `legacy/dashboard/index.html`.

### Locked Visual Tokens ("Editorial Signal Desk")
- **One Grey Family (Warm Obsidian):** Canvas `#0C0C0E`, Inset `#101013`, Surface `#131316`, Elevated `#1A1A1F`, Input `#0E0E11`, Hairline Borders `#232329` / `#2B2B33` / `#3A3A45`.
- **One Locked Accent:** Signal Vermilion `#EA580C` (hover `#F97316`, pressed `#C2410C`) — reserved strictly for brand mark, active nav bar, progress fill, Autonomous toggle, and primary X CTAs.
- **Semantic Status Only:** Live/Prime `#22C55E`, Warning/`>45m` `#EAB308`, Danger/Skipped `#EF4444` — always paired with icon/text (never color-only).
- **Typography:** `Inter` (UI sans) + `JetBrains Mono` (`tabular-nums` for scores, timestamps, tweet IDs, char counters).
- **Shape Lock:** Cards `10px`, Controls/Buttons/Inputs `6px`, Tags `4px`, Status dots/Switches `999px`.
