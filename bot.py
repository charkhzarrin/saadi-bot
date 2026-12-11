#!/usr/bin/env python3
"""Saadi poem bot — sends a random complete Saadi poem from Ganjoor to Telegram.

Env:
  BOT_TOKEN  Telegram bot token
  CHAT_ID    target chat id

Modes:
  python bot.py --once                    send one poem and exit
  python bot.py --loop --every 300 --duration 21000
                                          send a poem every `every` seconds,
                                          for `duration` seconds (default 5h50m)
"""

import argparse
import json
import os
import random
import sys
import time
import urllib.parse
import urllib.request

API = "https://api.telegram.org/bot{token}/{method}"
MAX_LEN = 4000

HERE = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(HERE, "data", "saadi.json")


def tg(token, method, payload):
    url = API.format(token=token, method=method)
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.loads(r.read().decode())
    if not body.get("ok"):
        raise RuntimeError(f"telegram {method} failed: {body}")
    return body["result"]


def chunks(text, limit=MAX_LEN):
    """Split on line boundaries so couplets are never torn in half."""
    out, buf = [], ""
    for line in text.split("\n"):
        while len(line) > limit:  # pathological single line
            if buf:
                out.append(buf)
                buf = ""
            out.append(line[:limit])
            line = line[limit:]
        if buf and len(buf) + 1 + len(line) > limit:
            out.append(buf)
            buf = ""
        buf = f"{buf}\n{line}" if buf else line
    if buf:
        out.append(buf)
    return out


def pick(poems, last=None):
    pool = [p for p in poems if p["id"] != last] or poems
    return random.choice(pool)


def send_poem(token, chat_id, poem, token_hint=None):
    header = f"📜 {poem['title']}\n{poem['fullTitle']}"
    body = poem["text"]
    footer = f"\n\n🔗 {poem['url']}"

    full = f"{header}\n\n{body}{footer}"
    parts = chunks(full)
    for i, part in enumerate(parts):
        tg(token, "sendMessage", {
            "chat_id": chat_id,
            "text": part,
            "disable_web_page_preview": True,
            "disable_notification": i > 0,
        })


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--loop", action="store_true")
    ap.add_argument("--every", type=int, default=300)
    ap.add_argument("--duration", type=int, default=21000)
    ap.add_argument("--corpus", default=CORPUS)
    args = ap.parse_args()

    token = os.environ.get("BOT_TOKEN", "").strip()
    chat_id = os.environ.get("CHAT_ID", "").strip()
    if not token or not chat_id:
        sys.exit("BOT_TOKEN and CHAT_ID must be set")

    with open(args.corpus, encoding="utf-8") as f:
        poems = json.load(f)["poems"]
    if not poems:
        sys.exit("corpus is empty")

    if args.once:
        poem = pick(poems)
        send_poem(token, chat_id, poem)
        print(f"sent #{poem['id']}: {poem['title']}")
        return

    if not args.loop:
        ap.error("need --once or --loop")

    started = time.monotonic()
    last_id = None
    while time.monotonic() - started < args.duration:
        slot = time.monotonic()
        try:
            poem = pick(poems, last_id)
            last_id = poem["id"]
            send_poem(token, chat_id, poem)
            print(time.strftime("%H:%M:%S"), f"sent #{poem['id']}: {poem['title']}",
                  flush=True)
        except Exception as e:  # noqa: BLE001 — keep the loop alive
            print(time.strftime("%H:%M:%S"), "error:", e, file=sys.stderr, flush=True)
        elapsed = time.monotonic() - slot
        time.sleep(max(1, args.every - elapsed))


if __name__ == "__main__":
    main()
