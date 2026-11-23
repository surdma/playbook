#!/usr/bin/env python3
"""Fetch top replies for a list of shortlisted X thread URLs via attached Chrome CDP."""
from __future__ import annotations

import base64
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "auravibe_config.json"
AGENT_BROWSER_BIN = shutil.which("agent-browser") or "agent-browser"

EXTRACT_THREAD_JS = r"""
(() => {
  const articles = Array.from(document.querySelectorAll('article[data-testid="tweet"]'));
  return articles.slice(0, 8).map((a, idx) => {
    const userEl = a.querySelector('[data-testid="User-Name"]');
    const textEl = a.querySelector('[data-testid="tweetText"]');
    const metrics = {};
    for (const k of ['reply', 'retweet', 'like']) {
      const el = a.querySelector('[data-testid="' + k + '"]');
      metrics[k] = el ? el.innerText.trim() : '0';
    }
    return {
      index: idx,
      user: userEl ? userEl.innerText.replace(/\n+/g, ' ') : '',
      text: textEl ? textEl.innerText : '',
      metrics
    };
  });
})()
"""


def ab(session: str, *args: str, timeout: int = 25) -> str:
    cmd = [AGENT_BROWSER_BIN, "--session", session, "--auto-connect", "--pin-tab", *args]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, cwd=str(ROOT))
    if proc.returncode != 0:
        raise RuntimeError(f"agent-browser failed ({proc.returncode}): {proc.stderr or proc.stdout}")
    return proc.stdout.strip()


def eval_json(session: str, js: str):
    b64 = base64.b64encode(js.encode("utf-8")).decode("ascii")
    raw = ab(session, "eval", "-b", b64)
    lines = [ln for ln in raw.splitlines() if not ln.startswith("[agent-browser]")]
    joined = "\n".join(lines).strip()
    if not joined:
        return []
    parsed = json.loads(joined)
    if isinstance(parsed, str) and parsed[:1] in ("{", "["):
        try:
            return json.loads(parsed)
        except Exception:
            return parsed
    return parsed


def main() -> int:
    urls = sys.argv[1:]
    if not urls:
        print("Usage: python playbook/fetch_thread_replies.py <url1> <url2> ...")
        return 1
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    session = cfg["browser"]["session"]

    results = {}
    for url in urls:
        try:
            ab(session, "open", url)
            time.sleep(2.4)
            results[url] = eval_json(session, EXTRACT_THREAD_JS)
        except Exception as exc:
            results[url] = {"error": str(exc)}

    ab(session, "open", "https://x.com/home")
    out_path = ROOT / "auravibe" / "thread_replies_live.json"
    out_path.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved replies for {len(results)} threads to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
