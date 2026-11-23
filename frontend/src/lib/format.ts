import type { GradeTone } from "../api/types";

export function escapeHtml(str: unknown): string {
  return String(str ?? "").replace(/[&<>"']/g, (m) => {
    const map: Record<string, string> = {
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    };
    return map[m] ?? m;
  });
}

export function getInitials(name: string | null | undefined, handle: string | null | undefined): string {
  const clean = String(name || handle || "AV").replace(/^@/, "").trim();
  const parts = clean.split(/[\s_-]+/).filter(Boolean);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  return clean.slice(0, 2).toUpperCase();
}

export function qualityPillClasses(tone: GradeTone | string): string {
  if (tone === "prime") return "bg-emerald-500/12 border-emerald-500/35 text-emerald-300";
  if (tone === "strong") return "bg-elevated border-lineDefault text-zinc-200";
  if (tone === "moderate") return "bg-amber-500/12 border-amber-500/35 text-amber-300";
  return "bg-red-500/12 border-red-500/35 text-red-300";
}

export function barFillClass(score: number): string {
  if (score >= 80) return "bg-emerald-400";
  if (score >= 55) return "bg-zinc-400";
  return "bg-amber-400";
}

export interface DraftChecks {
  len: number;
  words: number;
  under280: boolean;
  noHashtag: boolean;
  noEmDash: boolean;
}

export function getDraftChecks(text: string): DraftChecks {
  const len = text.length;
  const words = text.trim() ? text.trim().split(/\s+/).length : 0;
  return {
    len,
    words,
    under280: len <= 280,
    noHashtag: !/#[A-Za-z0-9_]+/.test(text),
    noEmDash: !/—/.test(text),
  };
}

export function renderMarkdownHtml(md: string): string {
  const lines = md.replace(/\r\n/g, "\n").split("\n");
  const out: string[] = [];
  let inList = false;
  let inTable = false;

  const inline = (s: string) =>
    escapeHtml(s)
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(
        /\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g,
        '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>'
      );

  const close = () => {
    if (inList) {
      out.push("</ul>");
      inList = false;
    }
    if (inTable) {
      out.push("</tbody></table>");
      inTable = false;
    }
  };

  for (const line of lines) {
    const t = line.trim();
    if (!t) {
      close();
      continue;
    }
    if (/^---+$/.test(t)) {
      close();
      out.push("<hr />");
      continue;
    }
    if (t.startsWith("### ")) {
      close();
      out.push(`<h3>${inline(t.slice(4))}</h3>`);
      continue;
    }
    if (t.startsWith("## ")) {
      close();
      out.push(`<h2>${inline(t.slice(3))}</h2>`);
      continue;
    }
    if (t.startsWith("# ")) {
      close();
      out.push(`<h1>${inline(t.slice(2))}</h1>`);
      continue;
    }
    if (t.startsWith("> ")) {
      close();
      out.push(`<blockquote>${inline(t.slice(2))}</blockquote>`);
      continue;
    }
    if (t.startsWith("|") && t.endsWith("|")) {
      const cells = t
        .slice(1, -1)
        .split("|")
        .map((c) => c.trim());
      if (cells.every((c) => /^[-:]+$/.test(c))) continue;
      if (!inTable) {
        if (inList) {
          out.push("</ul>");
          inList = false;
        }
        inTable = true;
        out.push(
          `<table><thead><tr>${cells.map((c) => `<th>${inline(c)}</th>`).join("")}</tr></thead><tbody>`
        );
      } else {
        out.push(`<tr>${cells.map((c) => `<td>${inline(c)}</td>`).join("")}</tr>`);
      }
      continue;
    }
    if (/^[-*]\s+/.test(t)) {
      if (inTable) {
        out.push("</tbody></table>");
        inTable = false;
      }
      if (!inList) {
        out.push("<ul>");
        inList = true;
      }
      out.push(`<li>${inline(t.replace(/^[-*]\s+/, ""))}</li>`);
      continue;
    }
    close();
    out.push(`<p>${inline(t)}</p>`);
  }
  close();
  return out.join("\n");
}
