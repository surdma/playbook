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

- Read `auravibe_config.json` before browser actions.
- **Default (`headless_mode: true`):** Stay strictly in accessibility-tree snapshot mode (`snapshot -i -c`, `read`, `eval`). **Do NOT take screenshots** or trigger visual overlays.
- **Visual Debug Mode (`headless_mode: false`):** Only capture screenshots or switch to visual inspection when `headless_mode` is explicitly toggled OFF in the dashboard or when the user asks to visualize `agent-browser` actions.

---

## 3. On-Demand AuraVibe Setup & Files

- **Operating Manual:** `AURAVIBE_PLAYBOOK.md`
- **Prompts & Schema:**
  - `playbook/SYSTEM_PROMPT.md`
  - `playbook/USER_PROMPT.md`
  - `playbook/seed_accounts.json`
  - `playbook/postqueue.schema.json`
  - `playbook/encode_intent.py`
  - `playbook/score_candidates.py`
  - `playbook/extract_used_ids.py`
- **Output & State Paths:**
  - `auravibe/postqueue_YYYY-MM-DD_<slot>.json`
  - `auravibe/report_YYYY-MM-DD_<slot>.md`
  - `thebuzter/` (inbound replies/mentions)
  - `used_ids.txt` (deduplication list — always check before drafting)
  - `auravibe_config.json` (live toggle state shared with the FastAPI dashboard)
- **Aura Agent Definition:** `.agents/agents/aura.md`

---

## 4. Installed Skills

### Local Voice, Growth & Browser Skills
- `agent-browser` — primary CDP browser automation CLI (attached to `@surdma`'s Chrome)
- `chrome-devtools` — secondary DevTools inspection if needed
- `conversation-ng` — natural Nigerian-context replies
- `humanizer-ng` — remove AI writing tells
- `social-post-ng` — natural Nigerian-context public posts
- `tweet-writer` — X/Twitter hooks and thread drafting
- `social` — social strategy & repurposing

### Installed X / Twitter Ecosystem Skills (`skills.sh`)
- `composiohq/awesome-claude-skills@twitter-algorithm-optimizer`
- `affaan-m/ecc@x-api`
- `starchild-ai-agent/official-skills@twitter`
- `daymade/claude-code-skills@twitter-reader`
- `ognjengt/founder-skills@x-writer`

---

## 5. Autonomous vs. Manual Control (`auravibe_config.json`)

- **`autonomous_mode: false` (Default — Manual):**
  - Scout, score, draft, and write `auravibe/postqueue_*.json` + `auravibe/report_*.md` with prefilled X intent tap links (`status: "unsent"`).
  - Never post, reply, quote, like, or repost automatically. The user triggers actions from the FastAPI dashboard or taps links directly.
- **`autonomous_mode: true` (Autonomous Growth):**
  - The Aura agent may execute queued actions directly via `agent-browser` on `@surdma`'s attached Chrome tab, strictly honoring:
    - `autonomous_controls.auto_reply`
    - `autonomous_controls.auto_quote`
    - `autonomous_controls.auto_like`
    - `autonomous_controls.auto_original` (keep `false` unless explicitly enabled by user)
    - `autonomous_controls.stagger_minutes` (default 12 min between sends so activity looks human)
  - Always update item `status` in the postqueue JSON and append sent tweet IDs to `used_ids.txt`.

---

## 6. FastAPI Dashboard

Run the local AuraVibe control panel:

```powershell
python -m uvicorn dashboard.server:app --host 127.0.0.1 --port 8765 --reload
```

Open: `http://127.0.0.1:8765`

Features:
- Displays all AuraVibe `postqueue_*.json` batches and `report_*.md` outputs.
- Enriches queue & spare items with live author intelligence, verbatim source posts, engagement metrics, velocity, saturation, and thread quality scores.
- One-click manual buttons for **Reply**, **Quote**, **Post Original**, **Like**, **Open Thread**, **Copy**, **Mark Sent**, and **Skip**.
- Live toggles for **Autonomous Growth Mode** (with per-action & stagger controls), **Headless / Token-Saver Mode**, and **Niche Lock**.
- Live Chrome DevTools (`@surdma`) connection check and single-item **Open in Chrome** execution.

---

## 7. Dashboard UI Design System, Skills & Component Stack

Whenever designing, extending, or polishing the FastAPI dashboard (`dashboard/index.html` and future templates), follow this standing UI contract:

### Required Skills
- **`ui-taste`** — Anti-slop visual craft, single-accent discipline, shape lock, real-state verification, and image-first design for new surfaces.
- **`ui-ux-pro-max`** — Accessibility (WCAG contrast, focus rings, keyboard nav), touch targets, typography hierarchy, responsive layouts, and UX pre-delivery checks.

### Frontend Stack (FastAPI + CDN)
- **Tailwind CSS v3 Play CDN**: `https://cdn.tailwindcss.com` (`https://v3.tailwindcss.com/docs/installation/play-cdn`) with custom `tailwind.config` tokens.
- **Flowbite (Flask / FastAPI CDN pattern)**: `https://flowbite.com/docs/getting-started/flask/` (`flowbite@2.5.2` CSS + JS via jsDelivr).
- **Rule**: Reuse Flowbite's semantic markup, accessibility attributes, and JS behaviors (drawers, modals, dropdowns, popovers, tooltips, tabs, toasts, toggles, tables), and **always restyle them to AuraVibe's Warm Obsidian + Vermilion tokens** — never leave default Flowbite blue/purple styling.

### Locked Visual Tokens ("Editorial Signal Desk")
- **Layout**: Persistent `248px` Left Sidebar (Brand, Batch Selector, Navigation, Batch Signal summary, Runtime Controls) + Fluid Main Workspace with Split-Body Editorial Decision Dossier Cards.
- **One Grey Family (Warm Obsidian)**: Canvas `#0C0C0E`, Inset `#101013`, Surface `#131316`, Elevated `#1A1A1F`, Input `#0E0E11`, Hairline Borders `#232329` / `#2B2B33` / `#3A3A45`.
- **One Locked Accent**: Signal Vermilion `#EA580C` (hover `#F97316`, pressed `#C2410C`) — reserved strictly for the brand mark, active nav bar, progress fill, Autonomous toggle, and primary X action CTAs.
- **Semantic Status Only**: Live/Prime `#22C55E`, Warning/`>45m` `#EAB308`, Danger/Skipped `#EF4444`.
- **Typography**: `Inter` (UI sans) + `JetBrains Mono` (scores, timestamps, tweet IDs, char counters, `tabular-nums`).
- **Shape Lock**: Cards `10px`, Controls/Buttons/Inputs `6px`, Tags `4px`, Status dots/Switches `999px`. Zero emojis in UI chrome (1.5px–1.8px stroke inline SVG icons only).

### Reusable Flowbite Component Catalogue (Restyle to AuraVibe Taste)
Look up and adapt components from Flowbite docs (`https://flowbite.com/docs/components/...`) before hand-rolling complex UI primitives:
- **Components**: Accordion, Alerts, Avatar, Badge, Banner, Bottom Navigation, Breadcrumb, Buttons, Button Group, Card, Carousel, Chat Bubble, Clipboard, Datepicker, Device Mockups, Drawer, Dropdowns, Footer, Forms, Gallery, Indicators, Jumbotron, KBD, List Group, Mega Menu, Modal, Navbar, Pagination, Popover, Progress, Rating, Sidebar, Skeleton, Speed Dial, Spinner, Stepper, Tables, Tabs, Timeline, Toast, Tooltips, Typography, QR Code, Video.
- **Forms**: Input Field, File Input, Search Input, Number Input, Phone Input, Select, Textarea, Timepicker, Checkbox, Radio, Toggle, Range, Floating Label.
- **Typography**: Headings, Paragraphs, Blockquote, Images, Lists, Links, Text, HR.
- **Plugins**: Charts, Datatables, WYSIWYG.
