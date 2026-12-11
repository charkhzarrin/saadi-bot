#!/usr/bin/env python3
"""Build a local corpus of Saadi poems from the public Ganjoor API.

The bot ships with the corpus bundled, so it never depends on ganjoor.net
being reachable from the machine that runs the bot.

Usage: python3 tools/build_corpus.py [--samples 1500] [--out data/saadi.json]
"""

import argparse
import concurrent.futures
import json
import random
import re
import sys
import time
import urllib.request

API = "https://api.ganjoor.net/api/ganjoor/poem/random?poetId=7"  # 7 = سعدی
BASE = "https://ganjoor.net"

opener = urllib.request.build_opener(urllib.request.ProxyHandler())


def fetch_one(_):
    for attempt in range(4):
        try:
            with opener.open(API, timeout=45) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            if attempt == 3:
                return {"__error__": str(e)}
            time.sleep(1.5 * (attempt + 1))


def clean(text):
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=1500)
    ap.add_argument("--out", default="data/saadi.json")
    args = ap.parse_args()

    print(f"sampling {args.samples} random Saadi poems from Ganjoor ...")
    poems = {}
    errors = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        for p in ex.map(fetch_one, range(args.samples)):
            if "__error__" in p:
                errors += 1
                continue
            body = clean(p.get("plainText"))
            if not body or len(body) < 20:
                continue
            pid = p["id"]
            if pid in poems:
                continue
            poems[pid] = {
                "id": pid,
                "title": clean(p.get("title")),
                "fullTitle": clean(p.get("fullTitle")),
                "url": BASE + (p.get("fullUrl") or ""),
                "text": body,
            }

    items = sorted(poems.values(), key=lambda x: x["id"])
    random.Random(7).shuffle(items)  # stable order, not by id

    cats = {}
    for it in items:
        parts = it["fullTitle"].split("»")
        cat = parts[1].strip() if len(parts) > 1 else "?"
        cats[cat] = cats.get(cat, 0) + 1

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"source": "ganjoor.net", "poet": "سعدی", "poems": items},
                  f, ensure_ascii=False, indent=1)

    print(f"kept {len(items)} unique poems ({errors} fetch errors) -> {args.out}")
    for k, v in sorted(cats.items(), key=lambda kv: -kv[1]):
        print(f"  {v:5d}  {k}")
    total_chars = sum(len(i["text"]) for i in items)
    print(f"total text: {total_chars/1000:.0f}k chars")
    return 0


if __name__ == "__main__":
    sys.exit(main())
