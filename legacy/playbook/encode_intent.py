#!/usr/bin/env python3
"""Build prefilled X intent (tap) links for AuraVibe drafts.

Canonical formats used in the Nov 2026 queues:

  reply:    https://x.com/intent/post?in_reply_to=<id>&text=<urlencoded>
  quote:    https://x.com/intent/post?text=<urlencoded text + space + tweet url>
  original: https://x.com/intent/post?text=<urlencoded>
  like:     https://x.com/intent/like?tweet_id=<id>
  retweet:  https://x.com/intent/retweet?tweet_id=<id>

Encode the whole text with urllib.parse.quote(..., safe='').
Do not leave raw spaces, commas, apostrophes, or emoji unencoded.
For quotes, put the tweet URL inside the text parameter (after a space).
The older ?text=...&url=... form is less reliable in the mobile app.

This script never posts. It only prints links.
"""
from __future__ import annotations

import argparse
import sys
from urllib.parse import quote


def enc(text: str) -> str:
    return quote(text, safe="")


def reply_link(tweet_id: str, text: str) -> str:
    return f"https://x.com/intent/post?in_reply_to={tweet_id}&text={enc(text)}"


def quote_link(text: str, tweet_url: str) -> str:
    return f"https://x.com/intent/post?text={enc(text + ' ' + tweet_url)}"


def original_link(text: str) -> str:
    return f"https://x.com/intent/post?text={enc(text)}"


def like_link(tweet_id: str) -> str:
    return f"https://x.com/intent/like?tweet_id={tweet_id}"


def retweet_link(tweet_id: str) -> str:
    return f"https://x.com/intent/retweet?tweet_id={tweet_id}"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("reply")
    r.add_argument("tweet_id")
    r.add_argument("text")

    q = sub.add_parser("quote")
    q.add_argument("text")
    q.add_argument("tweet_url")

    o = sub.add_parser("original")
    o.add_argument("text")

    l = sub.add_parser("like")
    l.add_argument("tweet_id")

    t = sub.add_parser("retweet")
    t.add_argument("tweet_id")

    args = p.parse_args(argv)
    if args.cmd == "reply":
        print(reply_link(args.tweet_id, args.text))
    elif args.cmd == "quote":
        print(quote_link(args.text, args.tweet_url))
    elif args.cmd == "original":
        print(original_link(args.text))
    elif args.cmd == "like":
        print(like_link(args.tweet_id))
    elif args.cmd == "retweet":
        print(retweet_link(args.tweet_id))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
